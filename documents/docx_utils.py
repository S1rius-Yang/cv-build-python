"""Formatting helpers restored from the team's Flask prototype in PR #1."""

import re

from docx import Document


def sanitize_filename(name: str) -> str:
    name = re.sub(r"[^\w\s\-\.]", "", name, flags=re.U)
    name = re.sub(r"\s+", "_", name).strip("_")
    return name or "Document"


def replace_in_runs_preserve(paragraph, mapping: dict):
    runs = paragraph.runs
    if not runs:
        return

    # 0) Normalize replacement values first
    def _norm(s: str) -> str:
        if s is None:
            return ""
        # normalize CRLF and CR to LF
        return str(s).replace("\r\n", "\n").replace("\r", "\n")

    norm_mapping = {k: _norm(v) for k, v in mapping.items()}

    # 1) Build full string and index map: full_char_idx -> (run_idx, offset_in_run)
    run_texts = [r.text or "" for r in runs]
    index_map = []
    full_pieces = []
    for ri, t in enumerate(run_texts):
        full_pieces.append(t)
        index_map.extend((ri, oi) for oi in range(len(t)))
    full_text = "".join(full_pieces)
    if not full_text:
        return

    # 2) Find non-overlapping matches (longest keys first)
    keys = sorted(norm_mapping.keys(), key=len, reverse=True)
    occupied = [False] * len(full_text)
    matches = []  # (start, end, replacement)

    for k in keys:
        if not k:
            continue
        klen = len(k)
        start = 0
        repl = norm_mapping[k]
        while True:
            pos = full_text.find(k, start)
            if pos == -1:
                break
            end = pos + klen
            if any(occupied[pos:end]):
                start = pos + 1
                continue
            matches.append((pos, end, repl))
            for i in range(pos, end):
                occupied[i] = True
            start = end  # continue after this match

    if not matches:
        return

    # 3) Apply matches right-to-left
    for start, end, repl in sorted(matches, key=lambda x: x[0], reverse=True):
        ri, oi = index_map[start]
        rj, oj = index_map[end - 1]

        if ri == rj:
            # single-run replacement
            t = runs[ri].text
            runs[ri].text = t[:oi] + repl + t[oj + 1:]
        else:
            # span multiple runs:
            # first run = prefix + replacement
            # middle runs = cleared
            # last run = suffix
            t_first = runs[ri].text
            t_last = runs[rj].text

            runs[ri].text = t_first[:oi] + repl
            for m in range(ri + 1, rj):
                runs[m].text = ""
            runs[rj].text = t_last[oj + 1:]


def replace_in_doc_preserve(doc: Document, mapping: dict):
    for p in doc.paragraphs:
        replace_in_runs_preserve(p, mapping)
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    replace_in_runs_preserve(p, mapping)
