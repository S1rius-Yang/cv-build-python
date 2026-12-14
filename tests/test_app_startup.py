from docx import Document
import pytest

from sqlite_repository import SQLiteProfileRepository


@pytest.fixture
def client(tmp_path, monkeypatch):
    from app import app

    monkeypatch.setitem(app.config, "TESTING", True)
    monkeypatch.setitem(app.config, "PROFILE_REPO", SQLiteProfileRepository(tmp_path/"profiles.db"))
    return app.test_client()


def test_main_routes_render(client):
    assert client.get("/health").json == {"status": "ok"}
    for path in ("/", "/legacy", "/recommendations"):
        page=client.get(path)
        assert page.status_code == 200
        assert b'href="/recommendations"' in page.data


def test_new_profile_appears_on_home_and_in_recommendations(client):
    response=client.post("/api/profiles", json={
        "full_name": "Example Student",
        "email": "student@example.com",
        "skills": ["C++", "Git"],
    })
    assert response.status_code == 201
    pid=response.json["id"]
    assert client.get("/api/profiles").json == [
        {"id": pid, "full_name": "Example Student", "email": "student@example.com"},
    ]
    results=client.get(f"/recommendations?profile_id={pid}")
    assert b"C++ Software Engineering Intern" in results.data
    assert b"67%" in results.data


def test_invalid_profile_cannot_save(client):
    response=client.post("/api/profiles", json={
        "full_name": "Example Student",
        "email": "wrong",
    })
    assert response.status_code == 422
    assert response.json["fields"] == {"email": "Enter a valid email address."}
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
