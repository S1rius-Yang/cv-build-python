from models import CVProfile, EducationEntry, ExperienceEntry
from validator import ProfileValidator

validator = ProfileValidator()


def make_profile(**kwargs):
    data = {"full_name": "Alex Chen", "email": "alex@example.com"}
    data.update(kwargs)
    return CVProfile(**data)


def test_valid_profile():
    assert validator.validate(make_profile()) == {}


def test_required_fields_and_email():
    assert validator.validate(make_profile(full_name="", email="")) == {
        "full_name": "Full name is required.",
        "email": "Email is required.",
    }
    assert validator.validate(make_profile(email="not-an-email")) == {"email": "Enter a valid email address."}


def test_entries():
    profile = make_profile(
        education=[EducationEntry(school="NYU"), EducationEntry(school="CC", start_date="2023-05", end_date="2021-09")],
        experience=[ExperienceEntry(organization="", title="Dev", start_date="2024/09")],
    )
    assert validator.validate(profile) == {
        "education[1].end_date": "End date must be after start date.",
        "experience[0].organization": "Organization is required.",
        "experience[0].start_date": "Use the YYYY-MM format.",
    }
