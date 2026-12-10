# CV Builder UML

The use-case diagram covers the proposed application. The descriptions and
sequence diagrams cover Sirius's storage and matching work and show how they
fit into the planned browser flow. The profile repository and job matcher are implemented in Python. The
recommendations sequence follows the Flask results page and Abel's SQLite
repository adapter. The save sequence follows the team's profile API.

![CV Builder use-case diagram](use-case-diagram.svg)

## UC1. Save a CV profile

| Item | Description |
| --- | --- |
| Primary actor | Student |
| Goal | Save a new profile or update a saved profile for later use. |
| Preconditions | The profile form is open. For an edit, the student has selected a saved profile. |
| Success postconditions | SQLite contains the contact information, education, experience, and skills. Existing profiles retain their IDs. |
| Failure postconditions | Invalid input is kept in the form. A failed database write leaves the previously saved data intact. |

1. The student enters or edits their contact information, education, experience, and skills.
2. The student selects **Save**. The form sends the profile and the existing ID, if there is one.
3. The backend checks required fields, email format, and date order.
4. The backend calls `create(profile)` or `update(id, profile)`.
5. The repository saves the profile and its related entries in one SQLite transaction.
6. The backend returns the profile ID, and the form confirms that the profile was saved.

**Alternative flows**

- Invalid field. Show field errors and let the student correct the form and try again.
- Missing profile during an edit. Explain that the profile is unavailable and let the student return to the saved profile list.
- Database error. Roll back the write and show a save error.

### Sequence diagram

```mermaid
sequenceDiagram
    actor Student
    participant UI as Profile form
    participant API as Profile backend
    participant Repo as ProfileRepository
    participant DB as SQLite

    Student->>UI: Select Save
    UI->>API: Submit profile and existing ID if editing
    API->>API: Check required fields, email, and dates
    alt Invalid profile
        API-->>UI: Return field errors
        UI-->>Student: Show errors and keep form values
    else Valid profile
        alt New profile
            API->>Repo: create(profile)
        else Existing profile
            API->>Repo: update(id, profile)
        end
        Repo->>DB: Begin write transaction
        alt Profile and entries saved
            Repo->>DB: Commit transaction
            Repo-->>API: Return the saved profile dictionary
            API-->>UI: Return saved profile ID
            UI-->>Student: Confirm save
        else Existing profile ID is missing
            Repo->>DB: Roll back transaction
            Repo-->>API: Return None
            API-->>UI: Return profile unavailable
            UI-->>Student: Show missing-profile message
        else Database write fails
            Repo->>DB: Roll back transaction
            Repo-->>API: Throw database error
            API-->>UI: Return save error
            UI-->>Student: Show save error
        end
    end
```

## UC2. View job recommendations

| Item | Description |
| --- | --- |
| Primary actor | Student |
| Goal | See which sample jobs match the skills in a saved profile. |
| Preconditions | The sample catalog has been loaded and the student has selected a saved profile. |
| Success postconditions | The student sees up to five matching jobs and each job's score, matched skills, and missing skills. The profile stays as saved. |

1. The student opens **Job recommendations** from the site header.
2. The student selects a saved profile and submits the form.
3. The Flask route loads the profile with `SQLiteProfileRepository.get(id)`.
4. The route passes the profile's skills and sample jobs to `JobMatcher.match`.
5. The matcher ranks positive scores and keeps up to five. Ties use ascending job ID.
6. The route renders the job titles, scores, and matched and missing skills.

**Alternative flows**

- Unknown profile. Explain that the profile is unavailable and allow another selection.
- Profile has no skills. Prompt the student to add skills.
- No jobs match. Explain that no sample jobs match the profile's current skills.

### Sequence diagram

```mermaid
sequenceDiagram
    actor Student
    participant Page as Browser and results form
    participant Jobs as jobs Flask blueprint
    participant Repo as SQLiteProfileRepository
    participant Storage as ProfileRepository
    participant Matcher as JobMatcher

    Student->>Page: Open Job recommendations
    Page->>Jobs: GET /recommendations
    Jobs->>Repo: list_all()
    Repo-->>Jobs: Return saved profiles
    Jobs-->>Page: Render profile selector
    Student->>Page: Select a profile and submit
    Page->>Jobs: GET /recommendations?profile_id=id
    Jobs->>Repo: get(id)
    Repo->>Storage: find(id)
    Storage-->>Repo: Return profile dictionary or None
    Repo-->>Jobs: Return CVProfile or None
    alt Profile missing
        Jobs-->>Page: Render profile unavailable with HTTP 404
    else Profile exists
        Jobs->>Matcher: match(profile.skills, jobs)
        Matcher-->>Jobs: Return MatchResult
        Jobs-->>Page: Render scores and skills or empty-state message
    end
```

The JSON endpoint looks up the same profile and calls the same matcher.
It returns the result as JSON.

## Class diagram

The diagram shows the storage and matching classes and the adapter used by
the Flask routes. The storage class reads and writes dictionaries. The
adapter converts them to CVProfile objects, and the matcher uses their skills.

```mermaid
classDiagram
    class ProfileStorage["profile_storage.repository.ProfileRepository"] {
        +database_path: str
        +list() list~dict~
        +find(profile_id: int) Optional~dict~
        +create(profile: dict) dict
        +update(profile_id: int, profile: dict) Optional~dict~
        +remove(profile_id: int) bool
    }
    class RepositoryContract["repository.ProfileRepository"] {
        <<abstract>>
        +list_all() list~CVProfile~
        +get(profile_id: int) Optional~CVProfile~
        +add(profile: CVProfile) CVProfile
        +update(profile: CVProfile) bool
        +delete(profile_id: int) bool
    }
    class SQLiteProfileRepository {
        +storage: ProfileStorage
        +list_all() list~CVProfile~
        +get(profile_id: int) Optional~CVProfile~
        +add(profile: CVProfile) CVProfile
        +update(profile: CVProfile) bool
        +delete(profile_id: int) bool
    }
    class CVProfile {
        +id: Optional~int~
        +full_name: str
        +email: str
        +phone: str
        +education: list
        +experience: list
        +skills: list~str~
        +to_dict() dict
        +from_dict(data: dict) CVProfile
        +from_form(form: MultiDict) CVProfile
    }
    class JobMatcher {
        +match(profile_skills: list~str~, jobs: list~JobPosting~) MatchResult
    }
    class JobPosting {
        +int id
        +str title
        +str description
        +list required_skills
    }
    class MatchResult {
        +str status
    }
    class Recommendation {
        +int job_id
        +str title
        +str description
        +float score
        +list matched_skills
        +list missing_skills
    }

    RepositoryContract <|-- SQLiteProfileRepository
    SQLiteProfileRepository "1" *-- "1" ProfileStorage : storage
    SQLiteProfileRepository ..> CVProfile : converts
    JobMatcher ..> JobPosting : reads
    JobMatcher ..> MatchResult : returns
    MatchResult "1" *-- "0..5" Recommendation : recommendations
```
