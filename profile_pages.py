from secrets import compare_digest, token_hex

from flask import Blueprint, abort, redirect, render_template, request, session, url_for

from api import repo, validator
from models import CVProfile


bp=Blueprint("profile_pages", __name__)


@bp.get("/")
def profile_list():
    profiles=[p for p in repo().list_all() if p is not None]
    return render_template("profile_list.html", profiles=profiles)


@bp.route("/profiles/new", methods=["GET", "POST"])
def new_profile():
    if request.method == "GET":
        if "profile_form_token" not in session:
            session["profile_form_token"]=token_hex(32)
        return render_template("profile_new.html", profile=CVProfile(), errors={})

    token=session.get("profile_form_token")
    submitted=request.form.get("form_token", "")
    if not token or not compare_digest(token.encode(), submitted.encode()):
        abort(400)

    form=request.form
    skills=[s.strip() for s in form.get("skills", "").splitlines() if s.strip()]
    profile=CVProfile(
        full_name=form.get("full_name", "").strip(),
        email=form.get("email", "").strip(),
        phone=form.get("phone", "").strip(),
        skills=skills,
    )
    errors=validator.validate(profile)
    if errors:
        return render_template("profile_new.html", profile=profile, errors=errors), 422

    repo().add(profile)
    return redirect(url_for("profile_pages.profile_list"))
