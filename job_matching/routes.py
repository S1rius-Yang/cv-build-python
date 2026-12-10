from dataclasses import asdict

from flask import Blueprint,current_app,jsonify,render_template,request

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


@jobs.get("/recommendations")
def show_recommendations():
    db=current_app.config["PROFILE_REPO"]
    profiles=[]
    for p in db.list_all():
        if p is not None:
            profiles.append(p)

    args=request.args
    pid=args.get("profile_id",type=int)
    p=None
    r=None
    msg=""
    code=200
    if "profile_id" in args:
        if pid is None:
            msg="Choose a valid profile."
            code=400
        else:
            p=db.get(pid)
            if p is None:
                msg="Profile not found. Choose another saved profile."
                code=404
            else:
                r=_match(p)

    return render_template(
        "job_recommendations.html",profiles=profiles,p=p,r=r,msg=msg,
    ),code
