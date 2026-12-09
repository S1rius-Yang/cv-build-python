# Job Matching

This Python module ranks 25 synthetic entry-level jobs using the skills in
a saved profile. The sample catalog uses the same SQLite database as
profile storage. Each job description begins with “Sample job:”.

## Run the demo and tests

From the repository root, use Python 3.9 or newer. The demo uses a temporary
SQLite database. The storage and matching modules use the standard library.

```sh
python3 -B -m job_matching.demo C++ Git
python3 -B -m job_matching.demo Fortran
python3 -B -m job_matching.demo
python3 -B -m unittest discover -s tests -t . -v
```

With C++ and Git, the first result is C++ Software Engineering Intern at
67%, with Linux missing. Fortran produces no matches. Leaving out skills
produces the empty-skills message.

## Connect to Flask

Use the same database path for `ProfileRepository` and `load_sample_jobs`.
Load the sample jobs once at startup. This initializes the catalog tables
and seeds them if needed. Rerunning initialization keeps the original 25
jobs and their tags.

```python
from dataclasses import asdict
from job_matching.matcher import JobMatcher,load_sample_jobs
from profile_storage.repository import ProfileRepository

db=ProfileRepository("profiles.sqlite3")
jobs=load_sample_jobs("profiles.sqlite3")
m=JobMatcher()

# Use this function in the Flask recommendations handler.
def recommend_for_profile(pid):
    p=db.find(pid)
    if p is None:
        return {"error":"Profile not found"},404
    return asdict(m.match(p["skills"],jobs))
```

A proposed route is `GET /api/profiles/<id>/recommendations`. The result
contains `status` and a list of `recommendations`. Each recommendation
includes the job title, description, a score from 0 to 1, and the matched
and missing skill tags. The UI can show a percentage and a message for
`no_profile_skills` or `no_matching_jobs`.

The matcher trims and ignores case in skill tags. Repeated tags count once.
A job's score is its matched skills divided by its distinct required
skills. Results have positive scores and are ranked from highest score
to lowest. Ties use ascending job ID. The result is limited to five jobs.
