# cv-build-python

Python version of the CV Builder course project. A small Flask app that
fills a CV and a cover letter from a multi-step form, saves them as `.docx`
and tries to make a PDF for preview in the browser.

## Setup

You need Python 3.10 or newer.

For the PDF preview you also need one of these (without them you still get
the `.docx`):
- Microsoft Word (Windows or macOS), used by `docx2pdf`
- LibreOffice with `soffice` on your PATH
  - macOS: `brew install --cask libreoffice`
  - Linux: `sudo apt install libreoffice`

Create a virtual environment and install the packages:

```bash
python3 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Run

```bash
python app.py
```

Then open http://127.0.0.1:5000 in your browser.

## Features

- Profiles: the home page lists saved profiles. Create, open, edit and
  delete a profile, with any number of education and experience entries.
- CV: preview the PDF in the browser or download the Word file for a saved
  profile.
- Cover letter: pick a saved profile, add the employer details and your own
  text, then preview the PDF or download the Word file.
- Job recommendations use the skills from a saved profile and rank sample jobs.
- The old multi-step form (CV and cover letter in one go) is still at
  `/legacy`.

Profiles are stored in SQLite under `instance/`. Generated files go in
`generated/`. Git ignores both directories.

## How the parts connect

| Part | Code |
| --- | --- |
| Profile screens | `profile_pages.py`, `templates/profiles.html`, `templates/profile_form.html`, `static/profile_*.js` |
| Profile API and validation | `api.py`, `models.py`, `validator.py` |
| Storage | `sqlite_repository.py`, `profile_storage/` |
| Document generators | `documents/` (`DocumentGenerator`, `CVGenerator`, `CoverLetterGenerator`) |
| Generate routes | `document_routes.py` |
| Download and preview in the browser | `static/documents.js` |
| Job matching | `job_matching/` |

`mock_api.py` is the in-memory mock the screens were first built against.
The app no longer uses it; it is kept with its tests as a reference.

## Tests

```bash
python -m pytest -q
```

## Shared contracts

The profile JSON, the API routes and the document generator interface the
team agreed on are in `docs/`. Start with `docs/profile-json.md`.
