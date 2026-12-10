import json
from pathlib import Path

from werkzeug.datastructures import MultiDict

from models import CVProfile

SAMPLE = json.loads((Path(__file__).parent.parent / "docs" / "sample_profile.json").read_text())


def test_round_trip():
    profile = CVProfile.from_dict(SAMPLE)
    assert profile.education[1].school == "Example Community College"
    assert profile.experience[0].title == "Student Developer"
    assert profile.to_dict() == SAMPLE


def test_from_form():
    form = MultiDict([
        ("first_name", "Alex"), ("last_name", "Chen"), ("email", "a@b.com"),
        ("ed_school[]", "NYU"), ("ed_degree_type[]", "BS"), ("ed_field[]", "CS"),
        ("ed_start[]", "2023/09"), ("ed_end[]", ""),
        ("e_company[]", "NYU IT"), ("e_title[]", "Dev"), ("e_start[]", "2024/09"),
        ("e_end[]", ""), ("e_summary[]", "Tools"),
        ("technical_skills", "Python, Flask"),
    ])
    profile = CVProfile.from_form(form)
    assert profile.full_name == "Alex Chen"
    assert profile.education[0].field_of_study == "CS"
    assert profile.education[0].start_date == "2023-09"
    assert profile.experience[0].organization == "NYU IT"
    assert profile.skills == ["Python", "Flask"]
