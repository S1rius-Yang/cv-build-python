"""In-memory stand-in for the profile API in docs/api-contract.md.

The browser screens and the CV generator were built against this before the
real backend existed. The running app now uses api.py and document_routes.py;
this file is kept as the reference mock and is only used by its own tests.
Profiles start from docs/sample_profile.json and live in memory.
"""
import copy
import json
import os
import re

from flask import Blueprint, current_app, jsonify, request

from documents import CVGenerator

bp = Blueprint("mock_api", __name__)

_SAMPLE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "docs", "sample_profile.json")
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_MONTH = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")

_STRING_FIELDS = ("full_name", "email", "phone")
_ENTRY_FIELDS = {
    "education": ("school", "degree", "field_of_study", "start_date", "end_date"),
    "experience": ("organization", "title", "start_date", "end_date", "description"),
}
_REQUIRED = {
    "education": {"school": "School is required."},
    "experience": {"organization": "Organization is required.", "title": "Title is required."},
}

_profiles: dict[int, dict] = {}
_next_id = 1


def reset(seed: bool = True):
    """Back to the starting state (used by the tests)."""
    global _next_id
    _profiles.clear()
    _next_id = 1
    if seed:
        with open(_SAMPLE, encoding="utf-8") as f:
            sample = json.load(f)
        _profiles[sample["id"]] = sample
        _next_id = sample["id"] + 1


reset()


class BadRequest(Exception):
    pass


def _clean(body) -> dict:
    """Keep the known fields with the right types, or raise BadRequest."""
    if not isinstance(body, dict):
        raise BadRequest
    profile = {}
    for field in _STRING_FIELDS:
        value = body.get(field, "")
        if not isinstance(value, str):
            raise BadRequest
        profile[field] = value.strip()
    for name, fields in _ENTRY_FIELDS.items():
        entries = body.get(name, [])
        if not isinstance(entries, list):
            raise BadRequest
        profile[name] = []
        for entry in entries:
            if not isinstance(entry, dict):
                raise BadRequest
            item = {}
            for field in fields:
                value = entry.get(field, "")
                if not isinstance(value, str):
                    raise BadRequest
                item[field] = value.strip()
            profile[name].append(item)
    skills = body.get("skills", [])
    if not isinstance(skills, list) or not all(isinstance(s, str) for s in skills):
        raise BadRequest
    profile["skills"] = [s.strip() for s in skills if s.strip()]
    return profile


def _validate(profile: dict) -> dict:
    """Field path -> message, in the format the contract gives for 422."""
    errors = {}
    if not profile["full_name"]:
        errors["full_name"] = "Full name is required."
    if not profile["email"]:
        errors["email"] = "Email is required."
    elif not _EMAIL.match(profile["email"]):
        errors["email"] = "Enter a valid email address."
    for name, required in _REQUIRED.items():
        for i, entry in enumerate(profile[name]):
            for field, message in required.items():
                if not entry[field]:
                    errors[f"{name}[{i}].{field}"] = message
            dates_ok = True
            for field in ("start_date", "end_date"):
                if entry[field] and not _MONTH.match(entry[field]):
                    errors[f"{name}[{i}].{field}"] = "Use the format YYYY-MM."
                    dates_ok = False
            if dates_ok and entry["start_date"] and entry["end_date"] \
                    and entry["end_date"] < entry["start_date"]:
                errors[f"{name}[{i}].end_date"] = "End date must be after start date."
    return errors


def _error(status: int, message: str, **extra):
    return jsonify({"error": message, **extra}), status


def _read_profile():
    """(profile, None) from the request body, or (None, error response)."""
    try:
        profile = _clean(request.get_json(silent=True))
    except BadRequest:
        return None, _error(400, "Invalid JSON")
    errors = _validate(profile)
    if errors:
        return None, _error(422, "Validation failed", fields=errors)
    return profile, None


@bp.get("/profiles")
def list_profiles():
    return jsonify([
        {"id": p["id"], "full_name": p["full_name"], "email": p["email"]}
        for p in _profiles.values()
    ])


@bp.get("/profiles/<int:profile_id>")
def get_profile(profile_id):
    if profile_id not in _profiles:
        return _error(404, "Profile not found")
    return jsonify(_profiles[profile_id])


@bp.post("/profiles")
def create_profile():
    global _next_id
    profile, error = _read_profile()
    if error:
        return error
    saved = {"id": _next_id, **profile}
    _profiles[_next_id] = saved
    _next_id += 1
    return jsonify(saved), 201


@bp.put("/profiles/<int:profile_id>")
def update_profile(profile_id):
    if profile_id not in _profiles:
        return _error(404, "Profile not found")
    profile, error = _read_profile()
    if error:
        return error
    _profiles[profile_id] = {"id": profile_id, **profile}
    return jsonify(_profiles[profile_id])


@bp.delete("/profiles/<int:profile_id>")
def delete_profile(profile_id):
    if profile_id not in _profiles:
        return _error(404, "Profile not found")
    del _profiles[profile_id]
    return "", 204


@bp.post("/profiles/<int:profile_id>/cv")
def generate_cv(profile_id):
    if profile_id not in _profiles:
        return _error(404, "Profile not found")
    profile = copy.deepcopy(_profiles[profile_id])
    errors = _validate(_clean(profile))
    if errors:
        return _error(422, "Validation failed", fields=errors)
    try:
        files = CVGenerator().generate(profile, current_app.config["GENERATED_DIR"])
    except Exception:
        current_app.logger.exception("CV generation failed")
        return _error(500, "Server error")
    return jsonify(files.links())
