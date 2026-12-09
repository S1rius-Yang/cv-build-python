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
- The old multi-step form (CV and cover letter in one go) is at `/legacy`.
- Generated `.docx` and `.pdf` files go to `generated/`, which git ignores

## Mock API

Until the real backend is merged, `/api` is served by `mock_api.py`. It
follows `docs/api-contract.md`, starts with the profile in
`docs/sample_profile.json` and keeps profiles in memory, so they are gone
when the server restarts. To switch, register the real blueprint in `app.py`
in place of `mock_api.bp`. The pages only talk to `/api`
(`static/api.js`), so nothing else changes.

## Tests

```bash
python -m unittest discover -s tests -t .
```

## Shared contracts

The profile JSON, the API routes and the document generator interface the
team agreed on are in `docs/`. Start with `docs/profile-json.md`.
