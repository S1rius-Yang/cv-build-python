# API Contract

Profile JSON is described in `profile-json.md`. The routes live in a Flask
blueprint registered under `/api`.

## Routes

All bodies are JSON (`Content-Type: application/json`).

| Request | Success | Body |
| --- | --- | --- |
| `GET /api/profiles` | `200` | List of `{ "id", "full_name", "email" }` |
| `GET /api/profiles/<id>` | `200` | Full profile with `id` |
| `POST /api/profiles` | `201` | Saved profile with its new `id` |
| `PUT /api/profiles/<id>` | `200` | Updated profile. The request sends the full profile. |
| `DELETE /api/profiles/<id>` | `204` | Empty |
| `POST /api/profiles/<id>/cv` | `200` | Generated file links, see below |
| `POST /api/profiles/<id>/cover-letter` | `200` | Generated file links, see below |
| `GET /api/profiles/<id>/recommendations` | `200` | Match status and up to five job recommendations. |

The files are served by the routes the Flask app already has:
`/download/<file>` for the Word file and `/pdfshow/<file>` for the PDF preview.

The cover letter request body has the employer info and the user's own text.
The keys in `paragraphs` are the same names the old form used.

```json
{
  "company_name": "Example Corp",
  "recruiter_name": "Jordan Smith",
  "recruiter_title": "Hiring Manager",
  "recruiter_salutation": "Mr.",
  "recruiter_address": "1 Main St, New York, NY",
  "position_name": "Software Engineering Intern",
  "paragraphs": {
    "referral_source": "the NYU career fair",
    "past_experience": "worked part-time at NYU IT",
    "project": "a CV builder web app",
    "project_result": "it is used by our class"
  }
}
```

`company_name` and `position_name` are required; a missing one returns `422`
with that key in `fields`. Everything else can be left out. The keys
`paragraphs` accepts are `cl_year`, `referral_source`, `firm_impression`,
`past_experience`, `experience_theme`, `gained_skills`, `other_skills`,
`project`, `project_result`, `background_summary`, `skill_summary`,
`firm_track_record` and `signature`. A value that is not a string returns
`400`.

Both generate routes return:

```json
{
  "docx": "/download/Alex_Chen_CV.docx",
  "pdf": "/pdfshow/Alex_Chen_CV.pdf"
}
```

`pdf` is `null` when the PDF conversion did not work (no Word or LibreOffice
on the machine). The `.docx` is still there.

## Job recommendations

The profile ID is the same one used by the profile and document routes.
The response has a `status` and a `recommendations` array. The status
is `matched`, `no_profile_skills`, or `no_matching_jobs`.

```json
{
  "status": "matched",
  "recommendations": [
    {
      "job_id": 1,
      "title": "C++ Software Engineering Intern",
      "description": "Sample job: Fix small desktop application bugs and extend existing unit tests.",
      "score": 0.6666666666666666,
      "matched_skills": ["C++", "Git"],
      "missing_skills": ["Linux"]
    }
  ]
}
```

Both empty states return `200` and an empty array. A missing profile
returns `404`. The score is a fraction from 0 to 1.

## Errors

Every error returns a JSON body.

| Status | When | Body |
| --- | --- | --- |
| `400` | Body is not valid JSON or a field has the wrong type | `{ "error": "Invalid JSON" }` |
| `404` | No profile with that `id` | `{ "error": "Profile not found" }` |
| `422` | Validation failed | `{ "error": "Validation failed", "fields": { ... } }` |
| `500` | Database or file error | `{ "error": "Server error" }` |

For `422`, `fields` maps a field path to a message. Entries in a list use
their index:

```json
{
  "error": "Validation failed",
  "fields": {
    "email": "Enter a valid email address.",
    "education[1].end_date": "End date must be after start date."
  }
}
```

The same check runs before generating the CV or the cover letter, so a
generate route can also return `422`.
