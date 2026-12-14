import os
from dataclasses import dataclass, field
from datetime import datetime

from .base import DOCX_TPL_DIR, DocumentGenerator, profile_to_dict

# Top-level keys of the cover letter request body (docs/api-contract.md).
EMPLOYER_FIELDS = (
    "company_name", "position_name", "recruiter_name", "recruiter_title",
    "recruiter_salutation", "recruiter_address",
)
REQUIRED_FIELDS = {
    "company_name": "Company name is required.",
    "position_name": "Position is required.",
}
# Key in the request's `paragraphs` object -> placeholder in the template.
PARAGRAPH_KEYS = {
    "cl_year": "[Year]",
    "referral_source": "[Friend / Contact at Firm / Presentation]",
    "firm_impression": "[Your Culture / Working Environment / Bank-Specific Info.]",
    "past_experience": "[Completed Internships In… / Worked Full-Time In…]",
    "experience_theme": "[Working on Transactions / Leading Teams and Managing Projects"
                        " / Performing Quantitative Analysis]",
    "gained_skills": "[Go Into Anything Relevant to Banking, Such As Analytical / Leadership"
                     " / Teamwork / Finance / Accounting]",
    "other_skills": "[Any Other Relevant Skills]",
    "project": "[High-Impact Project]",
    "project_result": "[Describe Results]",
    "background_summary": "[Summarize Internships / Work Experience]",
    "skill_summary": "[Summarize Skills]",
    "firm_track_record": "[Transactions / Clients]",
    "signature": "[Signature]",
}


class InvalidCoverLetter(Exception):
    """The request body is not the shape the contract describes (400)."""


@dataclass
class CoverLetterDetails:
    """The employer details and the user's own text for one cover letter."""
    company_name: str = ""
    position_name: str = ""
    recruiter_name: str = ""
    recruiter_title: str = ""
    recruiter_salutation: str = ""
    recruiter_address: str = ""
    paragraphs: dict = field(default_factory=dict)

    @classmethod
    def from_dict(cls, body) -> "CoverLetterDetails":
        """Keep the known fields as stripped strings, or raise InvalidCoverLetter."""
        if not isinstance(body, dict):
            raise InvalidCoverLetter
        paragraphs = body.get("paragraphs", {})
        if not isinstance(paragraphs, dict):
            raise InvalidCoverLetter

        def text(source, key):
            value = source.get(key, "")
            if not isinstance(value, str):
                raise InvalidCoverLetter
            return value.strip()

        return cls(
            **{key: text(body, key) for key in EMPLOYER_FIELDS},
            paragraphs={key: text(paragraphs, key) for key in PARAGRAPH_KEYS},
        )

    def validate(self) -> dict:
        """Field name -> message, the same format ProfileValidator uses."""
        return {
            key: message for key, message in REQUIRED_FIELDS.items()
            if not getattr(self, key)
        }

    def greeting(self) -> str:
        """Who the letter opens to: 'Ms. Smith', or 'Hiring Manager' with no name."""
        if not self.recruiter_name:
            return "Hiring Manager"
        return f"{self.recruiter_salutation} {self.recruiter_name.split()[-1]}".strip()


def _with_article(noun: str) -> str:
    if not noun:
        return ""
    return f"{'an' if noun[0].lower() in 'aeiou' else 'a'} {noun}"


class CoverLetterGenerator(DocumentGenerator):
    def __init__(self, details: CoverLetterDetails):
        self.details = details

    def template_path(self) -> str:
        return os.path.join(DOCX_TPL_DIR, "Cover_letter_template.docx")

    def file_suffix(self) -> str:
        return "CoverLetter"

    def placeholders(self, profile) -> dict[str, str]:
        p = profile_to_dict(profile)
        d = self.details
        education = (p.get("education") or [{}])[0]
        if not isinstance(education, dict):
            education = profile_to_dict(education)

        mapping = {
            "[Your Name]": p.get("full_name") or "",
            "[Your Address]": "",  # the profile does not store an address
            "[Your Phone Number]": p.get("phone") or "",
            "[Phone Number]": p.get("phone") or "",
            "[Your Email Address]": p.get("email") or "",
            "[Email Address]": p.get("email") or "",
            "[School Name]": education.get("school") or "",
            "[Major]": education.get("field_of_study") or "",
            "[Date]": datetime.today().strftime("%d %b %Y"),
            "[Name of Recruiter]": d.recruiter_name,
            "[Title]": d.recruiter_title,
            "[Name of Bank]": d.company_name,
            "[Firm Name]": d.company_name,
            "[Recruiter’s Address]": d.recruiter_address,
            # One key for the whole greeting so a missing name still reads well.
            "[Mr. / Ms.] [Recruiter’s Name]": d.greeting(),
            # The template says "an [...] position"; pick the article to match.
            "an [Investment Banking Analyst / Associate]": _with_article(d.position_name),
            "[Investment Banking Analyst / Associate]": d.position_name,
            "[Position Name]": d.position_name,
        }
        for key, placeholder in PARAGRAPH_KEYS.items():
            mapping[placeholder] = d.paragraphs[key]
        return mapping

    def fill_repeating(self, doc, profile) -> None:
        # A line that is only a placeholder with no value (the address, the
        # recruiter's title) is dropped instead of being left empty.
        mapping = self.placeholders(profile)
        for paragraph in doc.paragraphs:
            key = paragraph.text.strip()
            if key in mapping and not mapping[key]:
                paragraph._element.getparent().remove(paragraph._element)
