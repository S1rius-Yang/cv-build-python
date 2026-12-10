from dataclasses import asdict

from flask import Blueprint,current_app,jsonify

from job_matching.matcher import JobMatcher

jobs=Blueprint("jobs",__name__)
m=JobMatcher()


def _match(p):
    return m.match(p.skills,current_app.config["SAMPLE_JOBS"])


@jobs.get("/api/profiles/<int:pid>/recommendations")
def get_recommendations(pid):
    db=current_app.config["PROFILE_REPO"]
    p=db.get(pid)
    if p is None:
        return jsonify(error="Profile not found"),404
    return jsonify(asdict(_match(p)))
