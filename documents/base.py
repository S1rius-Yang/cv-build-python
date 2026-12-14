"""Shared interface for the CV and cover letter generators.

See docs/document-generator.md for the contract.
"""
import dataclasses
import os
from abc import ABC, abstractmethod
from dataclasses import dataclass

from docx import Document

from .docx_utils import convert_to_pdf, replace_in_doc_preserve, sanitize_filename

DOCX_TPL_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docx_templates"
)


@dataclass
class GeneratedFiles:
    docx_name: str
    pdf_name: str | None  # None when PDF conversion failed

    def links(self) -> dict:
        """The JSON body both generate routes return (docs/api-contract.md)."""
        return {
            "docx": f"/download/{self.docx_name}",
            "pdf": f"/pdfshow/{self.pdf_name}" if self.pdf_name else None,
        }


def profile_to_dict(profile) -> dict:
    """Accept the profile as a dict (the API JSON) or as a CVProfile object."""
    if isinstance(profile, dict):
        return profile
    if hasattr(profile, "to_dict"):
        return profile.to_dict()
    if dataclasses.is_dataclass(profile):
        return dataclasses.asdict(profile)
    return dict(vars(profile))


class DocumentGenerator(ABC):
    def generate(self, profile, output_dir) -> GeneratedFiles:
        """Fill the template for `profile` and save .docx (and .pdf) in `output_dir`.

        Subclasses don't override this.
        """
        doc = Document(self.template_path())
        self.fill_repeating(doc, profile)
        mapping = {k: v or "" for k, v in self.placeholders(profile).items()}
        replace_in_doc_preserve(doc, mapping)

        os.makedirs(output_dir, exist_ok=True)
        name = sanitize_filename(profile_to_dict(profile).get("full_name") or "")
        stem = f"{name}_{self.file_suffix()}"
        docx_path = os.path.join(output_dir, f"{stem}.docx")
        pdf_path = os.path.join(output_dir, f"{stem}.pdf")
        doc.save(docx_path)
        pdf_ok = convert_to_pdf(docx_path, pdf_path)
        return GeneratedFiles(f"{stem}.docx", f"{stem}.pdf" if pdf_ok else None)

    @abstractmethod
    def template_path(self) -> str: ...

    @abstractmethod
    def file_suffix(self) -> str: ...

    @abstractmethod
    def placeholders(self, profile) -> dict[str, str]: ...

    def fill_repeating(self, doc, profile) -> None:
        """Optional hook for sections that repeat per list entry.

        Runs before `placeholders()` is applied. Use `repeat_block` from
        docx_utils. The default does nothing.
        """
