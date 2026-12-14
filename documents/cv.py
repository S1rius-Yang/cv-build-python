import os
from datetime import datetime

from .base import DOCX_TPL_DIR, DocumentGenerator, profile_to_dict
from .docx_utils import repeat_block


def format_month(value: str) -> str:
    """'2023-09' -> 'Sep 2023'. Anything else is shown as typed."""
    try:
        return datetime.strptime(value, "%Y-%m").strftime("%b %Y")
    except (TypeError, ValueError):
        return value or ""


def format_date_range(start: str, end: str) -> str:
    """An empty end date means the entry is ongoing."""
    if not start and not end:
        return ""
    if not start:
        return format_month(end)
    return f"{format_month(start)} – {format_month(end) if end else 'Present'}"


class CVGenerator(DocumentGenerator):
    def template_path(self) -> str:
        return os.path.join(DOCX_TPL_DIR, "CV_profile_template.docx")

    def file_suffix(self) -> str:
        return "CV"

    def placeholders(self, profile) -> dict[str, str]:
        p = profile_to_dict(profile)
        phone, email = p.get("phone") or "", p.get("email") or ""
        return {
            "[Name]": p.get("full_name") or "",
            # The whole contact line is one key so an empty phone leaves no " | ".
            "[Phone Number] | [Email Address]": " | ".join(x for x in (phone, email) if x),
            "[Phone Number]": phone,
            "[Email Address]": email,
            "[Technical Skills]": ", ".join(p.get("skills") or []),
        }

    def fill_repeating(self, doc, profile) -> None:
        p = profile_to_dict(profile)
        repeat_block(doc, "[University Name]", [
            {
                "[University Name]": e.get("school") or "",
                "[Education Dates]": format_date_range(e.get("start_date"), e.get("end_date")),
                "[Degree and Major]": " in ".join(
                    x for x in (e.get("degree"), e.get("field_of_study")) if x
                ),
            }
            for e in p.get("education") or []
        ])
        repeat_block(doc, "[Company Name]", [
            {
                "[Company Name]": e.get("organization") or "",
                "[Experience Dates]": format_date_range(e.get("start_date"), e.get("end_date")),
                "[Position Title]": e.get("title") or "",
                "[Experience Description]": e.get("description") or "",
            }
            for e in p.get("experience") or []
        ])
        if not p.get("skills"):
            repeat_block(doc, "[Technical Skills]", [])
