import re

from docx import Document
import pytest

from sqlite_repository import SQLiteProfileRepository


@pytest.fixture
def client(tmp_path, monkeypatch):
    from app import app

    monkeypatch.setitem(app.config, "TESTING", True)
    monkeypatch.setitem(app.config, "PROFILE_REPO", SQLiteProfileRepository(tmp_path/"profiles.db"))
    return app.test_client()


def form_token(client):
    page=client.get("/profiles/new")
    assert page.status_code == 200
    return re.search(rb'name="form_token" value="([^"]+)"', page.data)[1].decode()


def test_main_routes_render(client):
    assert client.get("/health").json == {"status": "ok"}
    for path in ("/", "/legacy", "/recommendations"):
        page=client.get(path)
        assert page.status_code == 200
        assert b'href="/recommendations"' in page.data


def test_new_profile_appears_on_home_and_in_recommendations(client):
    response=client.post("/profiles/new", data={
        "form_token": form_token(client),
        "full_name": "Example Student",
        "email": "student@example.com",
        "skills": "C++\nGit",
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b"Example Student" in response.data
    profiles=client.get("/api/profiles").json
    assert len(profiles) == 1
    pid=profiles[0]["id"]
    results=client.get(f"/recommendations?profile_id={pid}")
    assert b"C++ Software Engineering Intern" in results.data
    assert b"67%" in results.data


def test_missing_token_and_invalid_profile_cannot_save(client):
    assert client.post("/profiles/new").status_code == 400
    response=client.post("/profiles/new", data={
        "form_token": form_token(client),
        "full_name": "Example Student",
        "email": "wrong",
    })
    assert response.status_code == 422
    assert b"Enter a valid email address." in response.data
    assert b'value="Example Student"' in response.data
    assert client.get("/api/profiles").json == []


def test_docx_replacement_keeps_text_around_split_placeholder():
    from documents.docx_utils import replace_in_doc_preserve

    doc=Document()
    paragraph=doc.add_paragraph()
    paragraph.add_run("Hello [Na").bold=True
    paragraph.add_run("me]!")
    replace_in_doc_preserve(doc, {"[Name]": "Example Student"})
    assert paragraph.text == "Hello Example Student!"
    assert paragraph.runs[0].bold
