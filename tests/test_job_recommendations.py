from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from flask import Blueprint,Flask

from api import api
from job_matching.matcher import load_sample_jobs
from job_matching.routes import jobs
from sqlite_repository import SQLiteProfileRepository


class JobFlowTests(unittest.TestCase):
    def setUp(self):
        d=TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path=Path(d.name)/"profiles.db"
        self.app=Flask("recommendations_test",template_folder=str(Path.cwd()/"templates"))
        self.app.config["PROFILE_REPO"]=SQLiteProfileRepository(self.path)
        self.app.config["SAMPLE_JOBS"]=load_sample_jobs(self.path)
        self.app.register_blueprint(api)
        self.app.register_blueprint(jobs)

        bp=Blueprint("profile_pages",__name__)
        bp.add_url_rule("/","profile_list",lambda:"Profiles")
        self.app.register_blueprint(bp)
        self.c=self.app.test_client()

    def save(self,skills):
        r=self.c.post("/api/profiles",json={
            "full_name":"Example Student",
            "email":"test@example.com",
            "skills":skills,
        })
        self.assertEqual(r.status_code,201)
        return r.get_json()["id"]

    def test_saved_skills_used_by_the_api(self):
        pid=self.save(["C++","Git"])
        self.app.config["PROFILE_REPO"]=SQLiteProfileRepository(self.path)
        url=f"/api/profiles/{pid}/recommendations"
        r=self.c.get(url)
        self.assertEqual(r.status_code,200)
        data=r.get_json()
        self.assertEqual(data["status"],"matched")
        j=data["recommendations"][0]
        self.assertEqual(j["title"],"C++ Software Engineering Intern")
        self.assertEqual(j["score"],2/3)
        self.assertEqual(j["matched_skills"],["C++","Git"])
        self.assertEqual(j["missing_skills"],["Linux"])
        r=self.c.delete(f"/api/profiles/{pid}")
        self.assertEqual(r.status_code,204)
        self.assertEqual(self.c.get(url).status_code,404)

    def test_empty_unmatched_and_missing_profiles(self):
        for tags,status in [([],"no_profile_skills"),(["Fortran"],"no_matching_jobs")]:
            pid=self.save(tags)
            r=self.c.get(f"/api/profiles/{pid}/recommendations")
            self.assertEqual(r.get_json(),{"status":status,"recommendations":[]})
        r=self.c.get("/api/profiles/999/recommendations")
        self.assertEqual(r.status_code,404)
        self.assertEqual(r.get_json(),{"error":"Profile not found"})

    def test_results_page(self):
        r=self.c.get("/recommendations")
        self.assertIn(b"Create a profile",r.data)
        pid=self.save(["C++","Git"])
        r=self.c.get(f"/recommendations?profile_id={pid}")
        self.assertEqual(r.status_code,200)
        for msg in [b"Example Student",b"C++ Software Engineering Intern",
                    b"67%",b"Matched skills",b"Missing skills",b"Linux"]:
            self.assertIn(msg,r.data)

    def test_page_messages_and_bad_ids(self):
        for tags,msg in [
            ([],b"Add at least one skill"),
            (["Fortran"],b"None of the sample jobs match"),
        ]:
            pid=self.save(tags)
            r=self.c.get(f"/recommendations?profile_id={pid}")
            self.assertEqual(r.status_code,200)
            self.assertIn(msg,r.data)
        self.assertEqual(self.c.get("/recommendations?profile_id=999").status_code,404)
        self.assertEqual(self.c.get("/recommendations?profile_id=no").status_code,400)
