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

- Multi-step form: Personal, Education, Experience, Skills, Cover Letter, Review
- Preview on the review step, PDF preview in a new tab, and download
- Generated `.docx` and `.pdf` files go to `generated/`, which git ignores

## Shared contracts

The profile JSON, the API routes and the document generator interface the
team agreed on are in `docs/`. Start with `docs/profile-json.md`.
