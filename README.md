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

- The homepage lists saved profiles and lets you create a profile with contact
  information and skills. The profile API also supports editing and deleting
  profiles and saving education and experience entries.
- Job recommendations use the skills from a saved profile and rank sample jobs.
- The CV and cover letter form at `/legacy` generates Word downloads and can
  show PDF previews with a converter installed.

Profiles are stored in SQLite under `instance/`. Generated files go in
`generated/`. Git ignores both directories.

## Tests

```bash
python -m pytest -q
```

## Shared contracts

The profile JSON, the API routes and the document generator interface the
team agreed on are in `docs/`. Start with `docs/profile-json.md`.
