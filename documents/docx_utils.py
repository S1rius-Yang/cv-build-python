"""Word template helpers shared by every document generator."""
import os
import re
import shutil
import signal
import subprocess
import sys
import threading
from copy import deepcopy

from docx.text.paragraph import Paragraph

PDF_TIMEOUT_SECONDS = 90
# Word can only run one conversion at a time.
_pdf_lock = threading.Lock()


def sanitize_filename(name: str) -> str:
    name = re.sub(r"[^\w\s\-\.]", "", name, flags=re.U)
    name = re.sub(r"\s+", "_", name).strip("_")
    return name or "Document"


def replace_in_runs_preserve(paragraph, mapping: dict):
    """Replace every key of `mapping` in the paragraph, keeping run formatting.

    A placeholder can be split across several Word runs, so the search runs on
    the joined text and the result is written back into the first run it
    touched.
    """
    runs = paragraph.runs
    if not runs:
        return

    def _norm(s) -> str:
        if s is None:
            return ""
        return str(s).replace("\r\n", "\n").replace("\r", "\n")

    norm_mapping = {k: _norm(v) for k, v in mapping.items()}

    # full_char_idx -> (run_idx, offset_in_run)
    index_map = []
    for ri, run in enumerate(runs):
        index_map.extend((ri, oi) for oi in range(len(run.text or "")))
    full_text = "".join(r.text or "" for r in runs)
    if not full_text:
        return

    # Non-overlapping matches, longest keys first
    occupied = [False] * len(full_text)
    matches = []  # (start, end, replacement)
    for k in sorted(norm_mapping, key=len, reverse=True):
        if not k:
            continue
        start = 0
        while True:
            pos = full_text.find(k, start)
            if pos == -1:
                break
            end = pos + len(k)
            if any(occupied[pos:end]):
                start = pos + 1
                continue
            matches.append((pos, end, norm_mapping[k]))
            occupied[pos:end] = [True] * len(k)
            start = end

    # Apply right-to-left so earlier offsets stay valid
    for start, end, repl in sorted(matches, reverse=True):
        ri, oi = index_map[start]
        rj, oj = index_map[end - 1]
        if ri == rj:
            t = runs[ri].text
            runs[ri].text = t[:oi] + repl + t[oj + 1:]
        else:
            t_last = runs[rj].text
            runs[ri].text = runs[ri].text[:oi] + repl
            for m in range(ri + 1, rj):
                runs[m].text = ""
            runs[rj].text = t_last[oj + 1:]


def replace_in_doc_preserve(doc, mapping: dict):
    for p in doc.paragraphs:
        replace_in_runs_preserve(p, mapping)
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    replace_in_runs_preserve(p, mapping)


def _remove(element):
    element.getparent().remove(element)


def repeat_block(doc, marker: str, mappings: list[dict]):
    """Repeat a template block once per entry.

    The block starts at the first paragraph containing `marker` and runs to
    the next empty paragraph. Each dict in `mappings` fills one copy, with an
    empty line between copies. A line that ends up empty (an entry with no
    description, say) is dropped. With no entries the whole section goes: the
    heading above the block, the block and the empty line after it.
    """
    paras = doc.paragraphs
    start = next((i for i, p in enumerate(paras) if marker in p.text), None)
    if start is None:
        return
    end = start
    while end < len(paras) and paras[end].text.strip():
        end += 1
    block = paras[start:end]
    blank = paras[end] if end < len(paras) else None

    if not mappings:
        if start > 0:
            _remove(paras[start - 1]._element)
        for p in block:
            _remove(p._element)
        if blank is not None:
            _remove(blank._element)
        return

    originals = [deepcopy(p._element) for p in block]
    parent = block[0]._parent
    anchor = block[-1]._element

    def fill(elements, mapping):
        for el in elements:
            p = Paragraph(el, parent)
            replace_in_runs_preserve(p, mapping)
            if not p.text.strip():
                _remove(el)

    for mapping in mappings[1:]:
        copies = [deepcopy(el) for el in originals]
        if blank is not None:
            copies.insert(0, deepcopy(blank._element))
        for el in copies:
            anchor.addnext(el)
            anchor = el
        fill(copies[1:] if blank is not None else copies, mapping)
    fill([p._element for p in block], mappings[0])


def convert_to_pdf(docx_path: str, pdf_path: str) -> bool:
    """Convert with LibreOffice or Word. False when neither works.

    LibreOffice goes first when it is installed: it runs without a window and
    needs no licence. A Word that is installed but not activated fails, and
    can take a long time to do so.
    """
    with _pdf_lock:
        if os.path.exists(pdf_path):
            os.remove(pdf_path)  # never serve a PDF from an older run
        if _soffice():
            return _try_libreoffice(docx_path, pdf_path) or _try_docx2pdf(docx_path, pdf_path)
        return _try_docx2pdf(docx_path, pdf_path)


def _soffice() -> str | None:
    """Path to LibreOffice's command line program, or None."""
    mac_app = "/Applications/LibreOffice.app/Contents/MacOS/soffice"
    return shutil.which("soffice") or (mac_app if os.path.exists(mac_app) else None)


def _try_docx2pdf(docx_path: str, pdf_path: str) -> bool:
    # In a child process so a stuck Word dialog can't hang the web request.
    code = "import sys; from docx2pdf import convert; convert(sys.argv[1], sys.argv[2])"
    try:
        proc = subprocess.Popen(
            [sys.executable, "-c", code, docx_path, pdf_path],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            start_new_session=(os.name == "posix"),
        )
    except OSError:
        return False
    try:
        proc.wait(timeout=PDF_TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired:
        # Kill the whole group: docx2pdf starts osascript underneath it.
        if os.name == "posix":
            os.killpg(proc.pid, signal.SIGKILL)
        else:
            proc.kill()
        proc.wait()
        return False
    return proc.returncode == 0 and os.path.exists(pdf_path)


def _try_libreoffice(docx_path: str, pdf_path: str) -> bool:
    try:
        subprocess.run(
            [_soffice(), "--headless", "--convert-to", "pdf",
             "--outdir", os.path.dirname(pdf_path), docx_path],
            check=True, capture_output=True, timeout=PDF_TIMEOUT_SECONDS,
        )
        return os.path.exists(pdf_path)
    except Exception:
        return False
