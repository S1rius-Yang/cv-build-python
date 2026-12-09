import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from job_matching.matcher import JobMatcher,load_sample_jobs
from profile_storage.repository import ProfileRepository


def main(skills):
    with TemporaryDirectory() as d:
        path=Path(d)/"demo.sqlite3"
        db=ProfileRepository(path)
        p=db.create({
            "full_name":"Demo Student",
            "email":"student@example.com",
            "skills":skills,
        })
        p=ProfileRepository(path).find(p["id"])
        jobs=load_sample_jobs(path)
        r=JobMatcher().match(p["skills"],jobs)

        print(f"Saved and reopened profile {p['id']} for {p['full_name']}")
        if r.status=="no_profile_skills":
            print("Add at least one skill to get recommendations.")
        elif r.status=="no_matching_jobs":
            print("None of the sample jobs match the profile skills.")

        for j in r.recommendations:
            print(f"\n{j.title} ({j.score:.0%})")
            print(j.description)
            print("Matched:",", ".join(j.matched_skills))
            print("Missing:",", ".join(j.missing_skills) or "none")


if __name__=="__main__":
    main(sys.argv[1:])
