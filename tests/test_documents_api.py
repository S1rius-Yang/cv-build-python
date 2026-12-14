"""CV and cover letter routes, the profile pages, and the whole flow together.

These run against the real app with a temporary SQLite file and output
folder. The PDF step is switched off because it needs Word or LibreOffice.
"""
import copy
import json
import os

import pytest
from docx import Document

from models import CVProfile
from sqlite_repository import SQLiteProfileRepository

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

LETTER = {
    "company_name": "Example Corp",
    "recruiter_name": "Jordan Smith",
    "recruiter_title": "Hiring Manager",
    "recruiter_salutation": "Ms.",
    "recruiter_address": "1 Main St, New York, NY",
    "position_name": "Software Engineering Intern",
    "paragraphs": {
        "referral_source": "the NYU career fair",
        "past_experience": "worked part-time at NYU IT",
        "project": "a CV builder web app",
        "project_result": "is used by our class",
    },
}


def sample_profile():
    with open(os.path.join(ROOT, "docs", "sample_profile.json"), encoding="utf-8") as f:
        profile = json.load(f)
    del profile["id"]
    return profile


@pytest.fixture
def env(tmp_path, monkeypatch):
    from app import app

    out = tmp_path / "generated"
    monkeypatch.setitem(app.config, "TESTING", True)
    monkeypatch.setitem(app.config, "PROFILE_REPO", SQLiteProfileRepository(tmp_path / "profiles.db"))
    monkeypatch.setitem(app.config, "GENERATED_DIR", str(out))
    monkeypatch.setattr("documents.base.convert_to_pdf", lambda docx, pdf: False)
    return app, tmp_path, out


@pytest.fixture
def client(env):
    return env[0].test_client()


@pytest.fixture
def profile_id(client):
    return client.post("/api/profiles", json=sample_profile()).json["id"]


def lines(out, name):
    return [p.text for p in Document(str(out / name)).paragraphs]


def test_cv_route_generates_a_downloadable_file(client, env, profile_id):
    response = client.post(f"/api/profiles/{profile_id}/cv")
    assert response.status_code == 200
    assert response.json == {"docx": "/download/Alex_Chen_CV.docx", "pdf": None}

    text = lines(env[2], "Alex_Chen_CV.docx")
    assert text[0] == "Alex Chen"
    for expected in ("New York University\tSep 2023 – Present", "Example Community College\tSep 2021 – May 2023",
                     "NYU IT\tSep 2024 – Present", "Local Library\tJan 2022 – Dec 2022",
                     "Python, Flask, SQLite, Git"):
        assert expected in text

    download = client.get(response.json["docx"])
    assert download.status_code == 200
    assert "attachment" in download.headers["Content-Disposition"]
    download.close()


def test_pdf_link_is_served_inline(client, env, profile_id, monkeypatch):
    def fake_convert(docx_path, pdf_path):
        with open(pdf_path, "wb") as f:
            f.write(b"%PDF-1.4\n")
        return True

    monkeypatch.setattr("documents.base.convert_to_pdf", fake_convert)
    links = client.post(f"/api/profiles/{profile_id}/cv").json
    assert links["pdf"] == "/pdfshow/Alex_Chen_CV.pdf"
    preview = client.get(links["pdf"])
    assert preview.status_code == 200
    assert "attachment" not in preview.headers.get("Content-Disposition", "")
    preview.close()


def test_cover_letter_has_the_student_the_employer_and_the_text(client, env, profile_id):
    response = client.post(f"/api/profiles/{profile_id}/cover-letter", json=LETTER)
    assert response.status_code == 200
    assert response.json == {"docx": "/download/Alex_Chen_CoverLetter.docx", "pdf": None}

    text = lines(env[2], "Alex_Chen_CoverLetter.docx")
    body = "\n".join(text)
    # the selected student
    assert text[0] == "Alex Chen"
    assert "212-555-0147" in text and "alex.chen@example.com" in text
    assert "Student at New York University majoring in Computer Science" in body
    # the employer
    for expected in ("Jordan Smith", "Hiring Manager", "Example Corp", "1 Main St, New York, NY",
                     "Dear Ms. Smith,"):
        assert expected in text
    assert "pursuing a Software Engineering Intern position at your firm" in body
    assert "the Software Engineering Intern position at your firm" in body
    # the text the user wrote
    assert "introduced to your firm via the NYU career fair" in body
    assert "I have previously worked part-time at NYU IT." in body
    assert "work on a CV builder web app, which is used by our class." in body
    assert "[" not in body


def test_cover_letter_without_a_recruiter(client, env, profile_id):
    letter = {"company_name": "Example Corp", "position_name": "Analyst"}
    assert client.post(f"/api/profiles/{profile_id}/cover-letter", json=letter).status_code == 200
    text = lines(env[2], "Alex_Chen_CoverLetter.docx")
    assert "Dear Hiring Manager," in text
    # the empty address and recruiter lines are dropped, not left blank
    assert text[:3] == ["Alex Chen", "212-555-0147", "alex.chen@example.com"]


def test_cover_letter_errors(client, profile_id):
    route = f"/api/profiles/{profile_id}/cover-letter"
    response = client.post(route, json={**LETTER, "company_name": " ", "position_name": ""})
    assert response.status_code == 422
    assert response.json == {"error": "Validation failed", "fields": {
        "company_name": "Company name is required.",
        "position_name": "Position is required.",
    }}
    assert client.post(route, data="not json").json == {"error": "Invalid JSON"}
    assert client.post(route, json={**LETTER, "paragraphs": "text"}).status_code == 400
    assert client.post(route, json={**LETTER, "company_name": 3}).status_code == 400


def test_missing_and_invalid_profiles(client, env):
    for route in ("cv", "cover-letter"):
        response = client.post(f"/api/profiles/99/{route}", json=LETTER)
        assert response.status_code == 404
        assert response.json == {"error": "Profile not found"}

    # A profile that got into storage without passing validation.
    bad = env[0].config["PROFILE_REPO"].add(CVProfile(full_name="", email="sam@example.com"))
    for route in ("cv", "cover-letter"):
        response = client.post(f"/api/profiles/{bad.id}/{route}", json=LETTER)
        assert response.status_code == 422
        assert response.json["fields"] == {"full_name": "Full name is required."}


def test_pages_render(client, profile_id):
    home = client.get("/")
    assert home.status_code == 200
    for path in ("/profiles/new", f"/profiles/{profile_id}", f"/profiles/{profile_id}/cv",
                 f"/profiles/{profile_id}/cover-letter"):
        assert client.get(path).status_code == 200, path
    form = client.get(f"/profiles/{profile_id}").data
    assert f'href="/profiles/{profile_id}/cover-letter"'.encode() in form
    assert f'href="/recommendations?profile_id={profile_id}"'.encode() in form


def test_end_to_end(env):
    """The team's end-to-end check from the work breakdown."""
    app, tmp_path, out = env
    client = app.test_client()

    # create a profile with several entries
    created = client.post("/api/profiles", json=sample_profile())
    assert created.status_code == 201
    pid = created.json["id"]

    # restart: a new repository on the same database file
    app.config["PROFILE_REPO"] = SQLiteProfileRepository(tmp_path / "profiles.db")
    client = app.test_client()

    # reopen and edit
    profile = client.get(f"/api/profiles/{pid}").json
    assert profile == {"id": pid, **sample_profile()}
    edited = copy.deepcopy(profile)
    edited["phone"] = "212-555-0199"
    edited["experience"].pop()
    edited["skills"] = ["C++", "Git", "Linux"]
    assert client.put(f"/api/profiles/{pid}", json=edited).status_code == 200
    reopened = client.get(f"/api/profiles/{pid}").json
    assert reopened == edited  # nothing duplicated or left behind

    # both documents reflect the edit
    assert client.post(f"/api/profiles/{pid}/cv").status_code == 200
    cv = lines(out, "Alex_Chen_CV.docx")
    assert "212-555-0199 | alex.chen@example.com" in cv
    assert "C++, Git, Linux" in cv
    assert not [line for line in cv if line.startswith("Local Library")]
    assert client.post(f"/api/profiles/{pid}/cover-letter", json=LETTER).status_code == 200
    assert "212-555-0199" in lines(out, "Alex_Chen_CoverLetter.docx")

    # job recommendations use the updated skills
    matches = client.get(f"/api/profiles/{pid}/recommendations").json
    assert matches["status"] == "matched"
    top = matches["recommendations"][0]
    assert top["title"] == "C++ Software Engineering Intern"
    assert top["score"] == 1 and top["missing_skills"] == []

    # delete, and it is gone from the list
    assert client.delete(f"/api/profiles/{pid}").status_code == 204
    assert client.get("/api/profiles").json == []
    assert client.get(f"/api/profiles/{pid}").status_code == 404
    assert client.post(f"/api/profiles/{pid}/cv").status_code == 404
