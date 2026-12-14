"""Generate routes for the CV and the cover letter (docs/api-contract.md).

Both load the saved profile, run the same validation the profile API uses,
and return the links from the shared generator interface.
"""
from flask import Blueprint, current_app, jsonify, request

from api import repo, validator
from documents import CVGenerator, CoverLetterGenerator
from documents.cover_letter import CoverLetterDetails, InvalidCoverLetter

bp = Blueprint("document_routes", __name__, url_prefix="/api")


def _error(status, message, **extra):
    return jsonify(error=message, **extra), status


def _load_profile(profile_id):
    """(profile, None) for a saved, valid profile, or (None, error response)."""
    profile = repo().get(profile_id)
    if profile is None:
        return None, _error(404, "Profile not found")
    errors = validator.validate(profile)
    if errors:
        return None, _error(422, "Validation failed", fields=errors)
    return profile, None


def _generate(generator, profile):
    try:
        files = generator.generate(profile, current_app.config["GENERATED_DIR"])
    except Exception:
        current_app.logger.exception("Document generation failed")
        return _error(500, "Server error")
    return jsonify(files.links())


@bp.post("/profiles/<int:profile_id>/cv")
def generate_cv(profile_id):
    profile, error = _load_profile(profile_id)
    if error:
        return error
    return _generate(CVGenerator(), profile)


@bp.post("/profiles/<int:profile_id>/cover-letter")
def generate_cover_letter(profile_id):
    profile, error = _load_profile(profile_id)
    if error:
        return error
    try:
        details = CoverLetterDetails.from_dict(request.get_json(silent=True))
    except InvalidCoverLetter:
        return _error(400, "Invalid JSON")
    errors = details.validate()
    if errors:
        return _error(422, "Validation failed", fields=errors)
    return _generate(CoverLetterGenerator(details), profile)
