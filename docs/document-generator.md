# Document Generator Interface

Rishika owns the base class, Abel writes `CoverLetterGenerator` on top of it.
The code is in the `documents/` package (`documents/base.py` for the base
class, `documents/cv.py` for `CVGenerator`, `documents/docx_utils.py` for the
Word helpers, `documents/cover_letter.py` for `CoverLetterGenerator`). Both
generators work the same way as the old form did: open a `.docx` template from
`docx_templates/`, replace the `[Placeholder]` text, save it to `generated/`,
then try to convert it to PDF (LibreOffice first when it is installed, then
Word through docx2pdf).

```python
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class GeneratedFiles:
    docx_name: str
    pdf_name: str | None  # None when PDF conversion failed

    def links(self) -> dict: ...  # {"docx": "/download/...", "pdf": "/pdfshow/..." or None}


class DocumentGenerator(ABC):
    def generate(self, profile, output_dir) -> GeneratedFiles:
        ...

    @abstractmethod
    def template_path(self) -> str: ...

    @abstractmethod
    def file_suffix(self) -> str: ...

    @abstractmethod
    def placeholders(self, profile) -> dict[str, str]: ...

    def fill_repeating(self, doc, profile) -> None: ...  # optional
```

- Subclasses don't override `generate`. It loads `template_path()`, replaces
  every key from `placeholders()` with `replace_in_doc_preserve` (the text can
  be split across several Word runs), saves
  `{full_name}_{file_suffix()}.docx` (spaces become `_`) and the matching
  `.pdf`.
- `profile` is already checked by the validator. It can be the profile JSON
  as a dict or a `CVProfile` object with the same field names;
  `profile_to_dict(profile)` gives a dict either way.
- `fill_repeating` is an optional hook for sections that repeat per list
  entry. It runs before the placeholders are replaced. Use
  `repeat_block(doc, marker, mappings)` from `docx_utils`.
- A generate route returns `generator.generate(profile, GENERATED_DIR).links()`
  as its JSON body. That is the whole server side of download and preview.
  Both routes are in `document_routes.py`; they load the saved profile and
  run `ProfileValidator` on it first.
- `CVGenerator` uses `docx_templates/CV_profile_template.docx` and suffix
  `CV`. This template only has the fields a profile has. It repeats the
  education block and the experience block once per entry, and drops a
  section whose list is empty. (`CV_template.docx` is the old form's
  template and has fields the profile does not store.)
- `CoverLetterGenerator` uses `docx_templates/Cover_letter_template.docx`
  and suffix `CoverLetter`. It gets a `CoverLetterDetails` object in its
  constructor. `CoverLetterDetails.from_dict(body)` checks the request
  body's shape and `details.validate()` returns the field errors. A line of
  the template that is only a placeholder with no value (the address, the
  recruiter's title) is removed.

## Placeholder keys

Keys include the square brackets, the same as in the templates.

| Key | Value |
| --- | --- |
| `[Name]`, `[Your Name]` | `full_name` |
| `[Email Address]`, `[Your Email Address]` | `email` |
| `[Phone Number]`, `[Your Phone Number]` | `phone` |
| `[University Name]`, `[School Name]` | first education `school` |
| `[Major]` | first education `field_of_study` |
| `[Date]` | today, like `08 Dec 2026` |
| `[Firm Name]`, `[Name of Bank]` | cover letter `company_name` |
| `[Name of Recruiter]` | cover letter `recruiter_name` |
| `[Mr. / Ms.] [Recruiter’s Name]` | `recruiter_salutation` and the last word of `recruiter_name`, or `Hiring Manager` when there is no name |
| `[Title]` | cover letter `recruiter_title` |
| `[Recruiter’s Address]` | cover letter `recruiter_address` |
| `[Position Name]`, `[Investment Banking Analyst / Associate]` | cover letter `position_name` |

The other cover letter keys (`[High-Impact Project]`, `[Summarize Skills]`
and so on) come from the `paragraphs` object in the request, the same
names the Flask form used.

A key with no value is replaced with an empty string so no brackets are
left in the output.

The CV template also has `[Education Dates]`, `[Degree and Major]`,
`[Company Name]`, `[Experience Dates]`, `[Position Title]`,
`[Experience Description]` and `[Technical Skills]`. Dates are shown like
`Sep 2023 – Present`.

## Download and preview in the browser

`static/documents.js` is the shared client side. It works for any generate
route, so the cover letter page can use it as is:

```js
Documents.download("/profiles/3/cv");                         // saves the .docx
Documents.showPreview(box, "/profiles/3/cover-letter", body); // PDF + links in `box`
```

`showPreview` shows the PDF in an iframe with download links for the Word
file and the PDF. When `pdf` is `null` it shows a note and the Word link.
A page that wants to show generate errors itself (the cover letter form puts
them next to its fields) calls `Documents.generate(route, body)` and then
`Documents.render(box, links)`.
