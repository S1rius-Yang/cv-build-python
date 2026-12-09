from flask import Blueprint, abort, current_app, jsonify, make_response, request

from models import CVProfile
from validator import ProfileValidator

api = Blueprint("api", __name__, url_prefix="/api")
validator = ProfileValidator()


def repo():
    return current_app.config["PROFILE_REPO"]


def read_profile():
    try:
        profile = CVProfile.from_dict(request.get_json(silent=True))
        errors = validator.validate(profile)
    except (TypeError, AttributeError):
        abort(400)
    if errors:
        abort(make_response(jsonify(error="Validation failed", fields=errors), 422))
    return profile


@api.get("/profiles")
def list_profiles():
    return jsonify([{"id": p.id, "full_name": p.full_name, "email": p.email} for p in repo().list_all()])


@api.get("/profiles/<int:profile_id>")
def get_profile(profile_id):
    profile = repo().get(profile_id)
    if profile is None:
        abort(404)
    return jsonify(profile.to_dict())


@api.post("/profiles")
def create_profile():
    profile = repo().add(read_profile())
    return jsonify(profile.to_dict()), 201


@api.put("/profiles/<int:profile_id>")
def update_profile(profile_id):
    profile = read_profile()
    profile.id = profile_id
    if not repo().update(profile):
        abort(404)
    return jsonify(profile.to_dict())


@api.delete("/profiles/<int:profile_id>")
def delete_profile(profile_id):
    if not repo().delete(profile_id):
        abort(404)
    return "", 204


@api.errorhandler(400)
def bad_request(e):
    return jsonify(error="Invalid JSON"), 400


@api.errorhandler(404)
def not_found(e):
    return jsonify(error="Profile not found"), 404


@api.errorhandler(500)
def server_error(e):
    return jsonify(error="Server error"), 500
