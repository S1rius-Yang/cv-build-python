"""Browser screens for profiles. The pages load their data from /api with fetch."""
from flask import Blueprint, render_template

bp = Blueprint("profile_pages", __name__)


@bp.get("/")
def profile_list():
    return render_template("profiles.html", title="Profiles")


@bp.get("/profiles/new")
def profile_new():
    return render_template("profile_form.html", title="New profile", profile_id=None)


@bp.get("/profiles/<int:profile_id>")
def profile_edit(profile_id):
    return render_template("profile_form.html", title="Edit profile", profile_id=profile_id)


@bp.get("/profiles/<int:profile_id>/cv")
def cv_preview(profile_id):
    return render_template("cv_preview.html", title="CV preview", profile_id=profile_id)


@bp.get("/profiles/<int:profile_id>/cover-letter")
def cover_letter(profile_id):
    return render_template("cover_letter.html", title="Cover letter", profile_id=profile_id)
