import re

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
DATE_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


class ProfileValidator:
    def validate(self, profile):
        errors = {}
        if not profile.full_name.strip():
            errors["full_name"] = "Full name is required."
        if not profile.email.strip():
            errors["email"] = "Email is required."
        elif not EMAIL_RE.match(profile.email):
            errors["email"] = "Enter a valid email address."

        for i, entry in enumerate(profile.education):
            self._check_entry(errors, f"education[{i}]", entry, ["school"])
        for i, entry in enumerate(profile.experience):
            self._check_entry(errors, f"experience[{i}]", entry, ["organization", "title"])
        return errors

    def _check_entry(self, errors, path, entry, required):
        for name in required:
            if not getattr(entry, name).strip():
                errors[f"{path}.{name}"] = f"{name.capitalize()} is required."
        for name in ["start_date", "end_date"]:
            value = getattr(entry, name)
            if value and not DATE_RE.match(value):
                errors[f"{path}.{name}"] = "Use the YYYY-MM format."
        if f"{path}.end_date" not in errors and entry.start_date and entry.end_date and entry.end_date < entry.start_date:
            errors[f"{path}.end_date"] = "End date must be after start date."
