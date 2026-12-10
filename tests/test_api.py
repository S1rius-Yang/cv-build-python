import pytest
from flask import Flask

from api import api
from repository import InMemoryProfileRepository

ALEX = {"full_name": "Alex Chen", "email": "alex@example.com", "education": [], "experience": [], "skills": []}


@pytest.fixture
def client():
    app = Flask(__name__)
    app.config["PROFILE_REPO"] = InMemoryProfileRepository()
    app.register_blueprint(api)
    return app.test_client()


def test_crud(client):
    res = client.post("/api/profiles", json=ALEX)
    assert res.status_code == 201
    profile_id = res.get_json()["id"]

    assert client.get("/api/profiles").get_json() == [{"id": profile_id, "full_name": "Alex Chen", "email": "alex@example.com"}]
    assert client.get(f"/api/profiles/{profile_id}").get_json()["email"] == "alex@example.com"

    res = client.put(f"/api/profiles/{profile_id}", json={**ALEX, "phone": "212-555-0147"})
    assert res.status_code == 200
    assert res.get_json()["phone"] == "212-555-0147"

    assert client.delete(f"/api/profiles/{profile_id}").status_code == 204
    assert client.get(f"/api/profiles/{profile_id}").status_code == 404


def test_errors(client):
    res = client.post("/api/profiles", json={**ALEX, "email": "bad"})
    assert res.status_code == 422
    assert res.get_json() == {"error": "Validation failed", "fields": {"email": "Enter a valid email address."}}

    assert client.post("/api/profiles", data="not json").get_json() == {"error": "Invalid JSON"}
    assert client.post("/api/profiles", json={**ALEX, "education": [{"bad_key": 1}]}).status_code == 400

    res = client.put("/api/profiles/99", json=ALEX)
    assert res.status_code == 404
    assert res.get_json() == {"error": "Profile not found"}
    assert client.delete("/api/profiles/99").status_code == 404
