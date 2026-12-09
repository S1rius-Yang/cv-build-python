import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from job_matching.matcher import JobMatcher,JobPosting,load_sample_jobs
from profile_storage.repository import ProfileRepository


class StorageTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path=Path(d.name)/"test.sqlite3"
        self.db=ProfileRepository(self.path)
        self.p={
            "full_name":"O'Neil 杨",
            "email":"student@example.com",
            "phone":"",
            "education":[{"school":"NYU"},{"school":"Example College"}],
            "experience":[{"organization":"Campus Lab","description":"Line 1\nLine 2"}],
            "skills":["C++","Git"],
        }

    def test_crud_and_reopen(self):
        self.assertEqual(self.db.list(),[])
        p=self.db.create(self.p)
        pid=p["id"]
        self.assertEqual(self.db.list(),[{
            "id":pid,"full_name":"O'Neil 杨","email":"student@example.com",
        }])

        db=ProfileRepository(self.path)
        self.assertEqual(db.find(pid),p)
        self.assertEqual(p["education"][0]["school"],"NYU")
        self.assertEqual(p["education"][1]["school"],"Example College")

        p=dict(self.p,education=[],experience=[],skills=["SQLite"])
        for _ in range(2):
            self.assertEqual(db.update(pid,p)["skills"],["SQLite"])
        self.assertEqual(db.find(pid)["education"],[])
        self.assertTrue(db.remove(pid))
        self.assertFalse(db.remove(pid))
        self.assertIsNone(db.update(pid,p))
        self.assertIsNone(db.find(pid))

        with closing(sqlite3.connect(self.path)) as db:
            for t in ("profile_education","profile_experience","profile_skills"):
                n=db.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
                self.assertEqual(n,0)

    def test_failed_write_rolls_back(self):
        p=self.db.create(self.p)
        pid=p["id"]
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("""
                CREATE TRIGGER reject_skill BEFORE INSERT ON profile_skills
                WHEN NEW.skill='reject'
                BEGIN SELECT RAISE(ABORT,'test failure'); END
            """)

        bad=dict(self.p,full_name="Changed",skills=["Git","reject"])
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.update(pid,bad)
        self.assertEqual(self.db.find(pid),p)
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.create(bad)
        self.assertEqual(len(self.db.list()),1)

    def test_saved_profile_matches_catalog(self):
        p=self.db.create(self.p)
        jobs=load_sample_jobs(self.path)
        self.assertEqual(len(jobs),25)
        self.assertEqual(len(load_sample_jobs(self.path)),25)
        for j in jobs:
            self.assertTrue(j.description.startswith("Sample job: "))

        p=self.db.find(p["id"])
        r=JobMatcher().match(p["skills"],jobs)
        j=r.recommendations[0]
        self.assertEqual((r.status,j.job_id,j.score),("matched",1,2/3))
        self.assertEqual(j.missing_skills,["Linux"])


class MatchTests(unittest.TestCase):
    def test_normalize_rank_limit_and_explain(self):
        jobs=[
            JobPosting(8,"Partial","",["SQL","Excel"," R "]),
            JobPosting(4,"Full","",["Git","C++"]),
            JobPosting(6,"Full","",[" Git ","git"," "]),
            JobPosting(3,"Half","",["C++","Git","Linux","Python"]),
            JobPosting(2,"Full","",["C++","SQL"]),
            JobPosting(1,"Half","",["SQL","Linux"]),
            JobPosting(5,"Unmatched","",["Fortran"]),
        ]
        r=JobMatcher().match(["GIT ","sql"," c++","git"],jobs)
        ids=[]
        for j in r.recommendations:
            ids.append(j.job_id)
        self.assertEqual(ids,[2,4,6,1,3])
        self.assertEqual(r.recommendations[2].matched_skills,["Git"])
        self.assertEqual(r.recommendations[-1].missing_skills,["Linux","Python"])

    def test_empty_and_unmatched(self):
        jobs=[JobPosting(1,"Sample","",["Linux"])]
        m=JobMatcher()
        self.assertEqual(m.match([" "],jobs).status,"no_profile_skills")
        r=m.match(["Fortran"],jobs)
        self.assertEqual((r.status,r.recommendations),("no_matching_jobs",[]))


if __name__=="__main__":
    unittest.main()
