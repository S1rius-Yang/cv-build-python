# CV Builder UML

The use-case diagram covers the whole application. The descriptions and
sequence diagrams below cover saving a profile, job recommendations, and
generating the CV and the cover letter. Every participant in a sequence
diagram is a class or module in the code, and every message is a call the
code makes. The class diagram lists every class with its attributes and
methods as implemented.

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
4. The backend calls `add(profile)` or `update(profile)` on `SQLiteProfileRepository`, which calls `create(profile)` or `update(id, profile)` on the storage class.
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
    participant UI as Profile form (profile_form.js)
    participant API as api blueprint
    participant Profile as CVProfile
    participant Validator as ProfileValidator
    participant Repo as SQLiteProfileRepository
    participant Storage as ProfileRepository (profile_storage)
    participant DB as SQLite

    Student->>UI: Select Save
    alt New profile
        UI->>API: POST /api/profiles
    else Existing profile
        UI->>API: PUT /api/profiles/id
    end
    API->>Profile: from_dict(data)
    Profile-->>API: Return CVProfile
    API->>Validator: validate(profile)
    Validator-->>API: Return field errors
    alt Invalid profile
        API-->>UI: Return 422 with field errors
        UI-->>Student: Show errors next to the fields and keep form values
    else Valid profile
        alt New profile
            API->>Repo: add(profile)
            Repo->>Profile: to_dict()
            Repo->>Storage: create(profile)
        else Existing profile
            API->>Repo: update(profile)
            Repo->>Profile: to_dict()
            Repo->>Storage: update(profile_id, profile)
        end
        Storage->>DB: Begin write transaction
        alt Profile and entries saved
            Storage->>DB: Commit transaction
            Storage-->>Repo: Return the saved profile dictionary
            Repo-->>API: Return the CVProfile with its ID, or True for an update
            API->>Profile: to_dict()
            API-->>UI: Return saved profile with its ID
            UI-->>Student: Confirm save
        else Existing profile ID is missing
            Storage->>DB: Roll back transaction
            Storage-->>Repo: Return None
            Repo-->>API: Return False
            API-->>UI: Return 404 Profile not found
            UI-->>Student: Show missing-profile message
        else Database write fails
            Storage->>DB: Roll back transaction
            Storage-->>Repo: Raise database error
            API-->>UI: Return 500 Server error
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

## UC3. Generate a CV

| Item | Description |
| --- | --- |
| Primary actor | Student |
| Goal | Preview the CV as a PDF or download it as a Word file for a saved profile. |
| Preconditions | The student has selected a saved profile. |
| Success postconditions | A `.docx` (and a `.pdf` when a converter is installed) built from the saved profile is in `generated/`. The profile stays as saved. |

1. The student selects **Preview CV** or **Download CV** for a saved profile.
2. The page posts to the CV generate route with the profile ID.
3. The route loads the profile with `SQLiteProfileRepository.get(id)` and checks it with `ProfileValidator.validate`.
4. The route calls `CVGenerator.generate(profile, output_dir)`. The generator fills the template, repeating the education and experience blocks once per entry, saves the Word file and converts it to PDF.
5. The route returns `GeneratedFiles.links()`. The page shows the PDF or starts the Word download.

**Alternative flows**

- Unknown profile. Return 404 and explain that the profile is unavailable.
- Saved profile fails validation. Return 422 and ask the student to edit and save the profile first.
- No PDF converter. Return the Word link with no PDF link, and show a note with the Word download.

### Sequence diagram

```mermaid
sequenceDiagram
    actor Student
    participant Page as CV preview page (documents.js)
    participant Routes as document_routes blueprint
    participant Repo as SQLiteProfileRepository
    participant Storage as ProfileRepository (profile_storage)
    participant Validator as ProfileValidator
    participant Gen as CVGenerator
    participant Files as GeneratedFiles

    Student->>Page: Select Preview CV or Download CV
    Page->>Routes: POST /api/profiles/id/cv
    Routes->>Repo: get(profile_id)
    Repo->>Storage: find(profile_id)
    Storage-->>Repo: Return profile dictionary or None
    Repo-->>Routes: Return CVProfile or None
    alt Profile missing
        Routes-->>Page: Return 404 Profile not found
        Page-->>Student: Show profile unavailable
    else Profile exists
        Routes->>Validator: validate(profile)
        Validator-->>Routes: Return field errors
        alt Invalid profile
            Routes-->>Page: Return 422 with field errors
            Page-->>Student: Ask to edit and save the profile first
        else Valid profile
            Routes->>Gen: generate(profile, output_dir)
            Gen->>Gen: template_path()
            Gen->>Gen: fill_repeating(doc, profile)
            Gen->>Gen: placeholders(profile)
            Gen->>Gen: file_suffix()
            Gen->>Files: Create with docx_name and pdf_name
            Gen-->>Routes: Return GeneratedFiles
            Routes->>Files: links()
            Files-->>Routes: Return docx and pdf links
            Routes-->>Page: Return the links as JSON
            Page-->>Student: Show the PDF preview or download the Word file
        end
    end
```

## UC4. Generate a cover letter

| Item | Description |
| --- | --- |
| Primary actor | Student |
| Goal | Preview or download a cover letter that combines a saved profile with employer details and the student's own text. |
| Preconditions | The student has selected a saved profile and opened its cover letter form. |
| Success postconditions | A `.docx` (and a `.pdf` when a converter is installed) with the student's details, the employer details and the entered text is in `generated/`. The profile stays as saved. |

1. The student enters the employer details and their own text, then selects **Preview cover letter** or **Download Word**.
2. The form posts the details to the cover letter generate route with the profile ID.
3. The route loads the profile with `SQLiteProfileRepository.get(id)` and checks it with `ProfileValidator.validate`.
4. The route builds `CoverLetterDetails.from_dict(body)` and calls `validate()` on it.
5. The route calls `CoverLetterGenerator(details).generate(profile, output_dir)`.
6. The route returns `GeneratedFiles.links()`. The page shows the PDF under the form or starts the Word download.

**Alternative flows**

- Unknown profile. Return 404 and explain that the profile is unavailable.
- Missing company name or position. Return 422 and show the errors next to those fields, keeping what the student typed.
- Saved profile fails validation. Return 422 and ask the student to edit and save the profile first.

### Sequence diagram

```mermaid
sequenceDiagram
    actor Student
    participant Form as Cover letter form (cover_letter.js)
    participant Routes as document_routes blueprint
    participant Repo as SQLiteProfileRepository
    participant Validator as ProfileValidator
    participant Details as CoverLetterDetails
    participant Gen as CoverLetterGenerator
    participant Files as GeneratedFiles

    Student->>Form: Enter employer details and text, select Preview
    Form->>Routes: POST /api/profiles/id/cover-letter
    Routes->>Repo: get(profile_id)
    Repo-->>Routes: Return CVProfile or None
    alt Profile missing
        Routes-->>Form: Return 404 Profile not found
        Form-->>Student: Show profile unavailable
    else Profile exists
        Routes->>Validator: validate(profile)
        Validator-->>Routes: Return field errors
        Routes->>Details: from_dict(body)
        Details-->>Routes: Return CoverLetterDetails
        Routes->>Details: validate()
        Details-->>Routes: Return field errors
        alt Any field errors
            Routes-->>Form: Return 422 with field errors
            Form-->>Student: Show errors next to the fields and keep form values
        else Valid
            Routes->>Gen: Create with details
            Routes->>Gen: generate(profile, output_dir)
            Gen->>Gen: template_path()
            Gen->>Gen: fill_repeating(doc, profile)
            Gen->>Gen: placeholders(profile)
            Gen->>Details: greeting()
            Details-->>Gen: Return the greeting
            Gen->>Gen: file_suffix()
            Gen->>Files: Create with docx_name and pdf_name
            Gen-->>Routes: Return GeneratedFiles
            Routes->>Files: links()
            Files-->>Routes: Return docx and pdf links
            Routes-->>Form: Return the links as JSON
            Form-->>Student: Show the PDF preview or download the Word file
        end
    end
```

## Class diagram

The diagram shows every class in the application. The storage class reads
and writes dictionaries. The adapter converts them to CVProfile objects. The
validator, the matcher and both document generators work on those objects.

```mermaid
classDiagram
    class ProfileStorage["profile_storage.repository.ProfileRepository"] {
        +database_path: str
        +list() list~dict~
        +find(profile_id: int) Optional~dict~
        +create(profile: dict) dict
        +update(profile_id: int, profile: dict) Optional~dict~
        +remove(profile_id: int) bool
        -_open() Connection
        -_read(db, pid: int) Optional~dict~
        -_add(db, pid: int, p: dict)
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
    class InMemoryProfileRepository {
        +profiles: dict
        +next_id: int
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
        +education: list~EducationEntry~
        +experience: list~ExperienceEntry~
        +skills: list~str~
        +to_dict() dict
        +from_dict(data: dict) CVProfile
        +from_form(form: MultiDict) CVProfile
    }
    class EducationEntry {
        +school: str
        +degree: str
        +field_of_study: str
        +start_date: str
        +end_date: str
    }
    class ExperienceEntry {
        +organization: str
        +title: str
        +start_date: str
        +end_date: str
        +description: str
    }
    class ProfileValidator {
        +validate(profile: CVProfile) dict
        -_check_entry(errors: dict, path: str, entry, required: list)
    }
    class DocumentGenerator {
        <<abstract>>
        +generate(profile, output_dir: str) GeneratedFiles
        +template_path() str
        +file_suffix() str
        +placeholders(profile) dict
        +fill_repeating(doc, profile)
    }
    class CVGenerator {
        +template_path() str
        +file_suffix() str
        +placeholders(profile) dict
        +fill_repeating(doc, profile)
    }
    class CoverLetterGenerator {
        +details: CoverLetterDetails
        +template_path() str
        +file_suffix() str
        +placeholders(profile) dict
        +fill_repeating(doc, profile)
    }
    class CoverLetterDetails {
        +company_name: str
        +position_name: str
        +recruiter_name: str
        +recruiter_title: str
        +recruiter_salutation: str
        +recruiter_address: str
        +paragraphs: dict
        +from_dict(body: dict) CoverLetterDetails
        +validate() dict
        +greeting() str
    }
    class GeneratedFiles {
        +docx_name: str
        +pdf_name: Optional~str~
        +links() dict
    }
    class JobMatcher {
        +match(profile_skills: list~str~, jobs: list~JobPosting~) MatchResult
    }
    class JobPosting {
        +id: int
        +title: str
        +description: str
        +required_skills: list~str~
    }
    class MatchResult {
        +status: str
        +recommendations: list~Recommendation~
    }
    class Recommendation {
        +job_id: int
        +title: str
        +description: str
        +score: float
        +matched_skills: list~str~
        +missing_skills: list~str~
    }

    RepositoryContract <|-- SQLiteProfileRepository
    RepositoryContract <|-- InMemoryProfileRepository
    SQLiteProfileRepository "1" *-- "1" ProfileStorage : storage
    SQLiteProfileRepository ..> CVProfile : converts
    CVProfile "1" *-- "0..*" EducationEntry : education
    CVProfile "1" *-- "0..*" ExperienceEntry : experience
    ProfileValidator ..> CVProfile : checks
    DocumentGenerator <|-- CVGenerator
    DocumentGenerator <|-- CoverLetterGenerator
    DocumentGenerator ..> CVProfile : reads
    DocumentGenerator ..> GeneratedFiles : returns
    CoverLetterGenerator "1" o-- "1" CoverLetterDetails : details
    JobMatcher ..> JobPosting : reads
    JobMatcher ..> MatchResult : returns
    MatchResult "1" *-- "0..5" Recommendation : recommendations
```
