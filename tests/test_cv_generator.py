import json
import os
import tempfile
import unittest
from unittest import mock

from docx import Document

from documents import CVGenerator
from documents.cv import format_date_range

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def sample_profile():
    with open(os.path.join(ROOT, "docs", "sample_profile.json"), encoding="utf-8") as f:
        return json.load(f)


def generate_lines(profile):
    """Generate the CV (without the slow PDF step) and return its text lines."""
    with tempfile.TemporaryDirectory() as out, \
            mock.patch("documents.base.convert_to_pdf", return_value=False):
        files = CVGenerator().generate(profile, out)
        doc = Document(os.path.join(out, files.docx_name))
        return files, [p.text for p in doc.paragraphs]


class CVGeneratorTest(unittest.TestCase):
    def test_sample_profile_fills_every_section(self):
        files, lines = generate_lines(sample_profile())
        self.assertEqual(files.docx_name, "Alex_Chen_CV.docx")
        self.assertEqual(files.links(), {"docx": "/download/Alex_Chen_CV.docx", "pdf": None})
        self.assertEqual(lines[0], "Alex Chen")
        self.assertEqual(lines[1], "212-555-0147 | alex.chen@example.com")
        self.assertIn("Python, Flask, SQLite, Git", lines)
        self.assertFalse([line for line in lines if "[" in line], "placeholder left in output")

    def test_every_education_and_experience_entry_appears_in_order(self):
        _, lines = generate_lines(sample_profile())
        self.assertEqual(
            [line for line in lines if "\t" in line],
            [
                "New York University\tSep 2023 – Present",
                "Example Community College\tSep 2021 – May 2023",
                "NYU IT\tSep 2024 – Present",
                "Campus Robotics Club\tOct 2023 – Jun 2024",
                "Local Library\tJan 2022 – Dec 2022",
            ],
        )
        self.assertIn("BS in Computer Science", lines)
        self.assertIn("AA in Mathematics", lines)
        for title in ("Student Developer", "Software Lead", "Volunteer Tutor"):
            self.assertIn(title, lines)
        self.assertIn("Tutored high school students in math.", lines)

    def test_empty_lists_remove_their_sections(self):
        _, lines = generate_lines({
            "full_name": "Sam Lee", "email": "sam@example.com", "phone": "",
            "education": [], "experience": [], "skills": [],
        })
        self.assertEqual([line for line in lines if line], ["Sam Lee", "sam@example.com"])

    def test_optional_fields_left_empty(self):
        _, lines = generate_lines({
            "full_name": "Sam Lee", "email": "sam@example.com", "phone": "",
            "education": [{"school": "NYU", "degree": "", "field_of_study": "Math",
                           "start_date": "", "end_date": ""}],
            "experience": [{"organization": "Cafe", "title": "Barista",
                            "start_date": "", "end_date": "2024-05", "description": ""}],
            "skills": ["Python"],
        })
        self.assertEqual(
            [line for line in lines if line],
            ["Sam Lee", "sam@example.com", "EDUCATION", "NYU\t", "Math",
             "WORK & LEADERSHIP EXPERIENCE", "Cafe\tMay 2024", "Barista",
             "TECHNICAL SKILLS", "Python"],
        )

    def test_accepts_a_profile_object(self):
        class Profile:
            def __init__(self, data):
                self.__dict__.update(data)

        _, lines = generate_lines(Profile(sample_profile()))
        self.assertEqual(lines[0], "Alex Chen")

    def test_date_range(self):
        self.assertEqual(format_date_range("2023-09", ""), "Sep 2023 – Present")
        self.assertEqual(format_date_range("2023-09", "2024-01"), "Sep 2023 – Jan 2024")
        self.assertEqual(format_date_range("", ""), "")


if __name__ == "__main__":
    unittest.main()
