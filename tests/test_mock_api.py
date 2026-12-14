import os
import tempfile
import unittest
from unittest import mock

from flask import Flask

import mock_api

# The mock is no longer part of the running app (app.py uses the real API),
# so the tests give it an app of its own.
app = Flask(__name__)
app.register_blueprint(mock_api.bp, url_prefix="/api")

NEW_PROFILE = {
    "full_name": "Sam Lee",
    "email": "sam@example.com",
    "phone": "",
    "education": [{"school": "NYU", "degree": "BA", "field_of_study": "History",
                   "start_date": "2022-09", "end_date": "2026-05"}],
    "experience": [],
    "skills": ["Writing"],
}


class MockApiTest(unittest.TestCase):
    def setUp(self):
        mock_api.reset()
        self.client = app.test_client()

    def test_starts_with_the_sample_profile(self):
        self.assertEqual(
            self.client.get("/api/profiles").get_json(),
            [{"id": 1, "full_name": "Alex Chen", "email": "alex.chen@example.com"}],
        )
        profile = self.client.get("/api/profiles/1").get_json()
        self.assertEqual(len(profile["education"]), 2)
        self.assertEqual(len(profile["experience"]), 3)

    def test_create_open_edit_delete(self):
        created = self.client.post("/api/profiles", json=NEW_PROFILE)
        self.assertEqual(created.status_code, 201)
        new_id = created.get_json()["id"]
        self.assertEqual(self.client.get(f"/api/profiles/{new_id}").get_json(),
                         {"id": new_id, **NEW_PROFILE})

        edited = {**NEW_PROFILE, "phone": "212-555-0100"}
        updated = self.client.put(f"/api/profiles/{new_id}", json=edited)
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.get_json()["phone"], "212-555-0100")

        deleted = self.client.delete(f"/api/profiles/{new_id}")
        self.assertEqual(deleted.status_code, 204)
        self.assertEqual(deleted.data, b"")
        self.assertEqual(self.client.get(f"/api/profiles/{new_id}").status_code, 404)

    def test_validation_errors_use_field_paths(self):
        bad = {
            "full_name": "", "email": "not-an-email", "phone": "",
            "education": [
                {"school": "NYU", "degree": "", "field_of_study": "",
                 "start_date": "", "end_date": ""},
                {"school": "", "degree": "", "field_of_study": "",
                 "start_date": "2024-09", "end_date": "2023-05"},
            ],
            "experience": [{"organization": "", "title": "", "start_date": "9/2024",
                            "end_date": "", "description": ""}],
            "skills": [],
        }
        response = self.client.post("/api/profiles", json=bad)
        self.assertEqual(response.status_code, 422)
        body = response.get_json()
        self.assertEqual(body["error"], "Validation failed")
        self.assertEqual(set(body["fields"]), {
            "full_name", "email", "education[1].school", "education[1].end_date",
            "experience[0].organization", "experience[0].title", "experience[0].start_date",
        })
        self.assertEqual(len(self.client.get("/api/profiles").get_json()), 1)

    def test_bad_json_and_missing_profile(self):
        response = self.client.post("/api/profiles", data="{not json",
                                    content_type="application/json")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json(), {"error": "Invalid JSON"})
        wrong_type = self.client.post("/api/profiles", json={**NEW_PROFILE, "skills": "Python"})
        self.assertEqual(wrong_type.status_code, 400)
        for method in ("get", "put", "delete"):
            response = getattr(self.client, method)("/api/profiles/99", json=NEW_PROFILE)
            self.assertEqual(response.status_code, 404)
            self.assertEqual(response.get_json(), {"error": "Profile not found"})
        self.assertEqual(self.client.post("/api/profiles/99/cv").status_code, 404)

    def test_generate_cv_returns_links_to_a_real_file(self):
        with tempfile.TemporaryDirectory() as out, \
                mock.patch.dict(app.config, {"GENERATED_DIR": out}), \
                mock.patch("documents.base.convert_to_pdf", return_value=False):
            response = self.client.post("/api/profiles/1/cv")
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.get_json(),
                             {"docx": "/download/Alex_Chen_CV.docx", "pdf": None})
            self.assertTrue(os.path.exists(os.path.join(out, "Alex_Chen_CV.docx")))


if __name__ == "__main__":
    unittest.main()
