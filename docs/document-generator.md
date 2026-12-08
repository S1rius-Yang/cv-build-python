# Document Generator Interface

Rishika owns the base class, Abel writes `CoverLetterGenerator` on top of it.
Both work the same way as `app.py` does now: open a `.docx` template from
`docx_templates/`, replace the `[Placeholder]` text, save it to `generated/`,
then try to convert it to PDF (docx2pdf first, then LibreOffice).

```python
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class GeneratedFiles:
    docx_name: str
    pdf_name: str | None  # None when PDF conversion failed


class DocumentGenerator(ABC):
    def generate(self, profile, output_dir) -> GeneratedFiles:
        ...

    @abstractmethod
    def template_path(self) -> str: ...

    @abstractmethod
    def file_suffix(self) -> str: ...

    @abstractmethod
    def placeholders(self, profile) -> dict[str, str]: ...
```

- Subclasses don't override `generate`. It loads `template_path()`, replaces
  every key from `placeholders()` with `replace_in_doc_preserve` (the text can
  be split across several Word runs), saves
  `{First}_{Last}_{file_suffix()}.docx` and the matching `.pdf`.
- `profile` is a `CVProfile` object, already checked by the validator.
- `CVGenerator` uses `docx_templates/CV_template.docx` and suffix `CV`. It also
  repeats the experience block for every experience entry, like
  `materialize_experiences` in `app.py`.
- `CoverLetterGenerator` uses `docx_templates/Cover_letter_template.docx`
  and suffix `CoverLetter`. It gets the cover letter request body in its
  constructor.

## Placeholder keys

Keys include the square brackets, the same as in the templates.

| Key | Value |
| --- | --- |
| `[Name]`, `[Your Name]` | `full_name` |
| `[Email Address]`, `[Your Email Address]` | `email` |
| `[Phone Number]`, `[Your Phone Number]` | `phone` |
| `[University Name]`, `[School Name]` | first education `school` |
| `[Major]` | first education `field_of_study` |
| `[Graduation Date]` | first education `end_date` |
| `[Date]` | today, like `08 Dec 2026` |
| `[Firm Name]`, `[Name of Bank]` | cover letter `company_name` |
| `[Name of Recruiter]` | cover letter `recruiter_name` |
| `[Recruiter’s Name]` | last word of `recruiter_name` |
| `[Mr. / Ms.]` | cover letter `recruiter_salutation` |
| `[Title]` | cover letter `recruiter_title` |
| `[Recruiter’s Address]` | cover letter `recruiter_address` |
| `[Position Name]` | cover letter `position_name` |

The other cover letter keys (`[High-Impact Project]`, `[Summarize Skills]`
and so on) come from the `paragraphs` object in the request, the same
names the Flask form used.

A key with no value is replaced with an empty string so no brackets are
left in the output.
