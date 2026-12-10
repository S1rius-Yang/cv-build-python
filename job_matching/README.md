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

## Use it in Flask

Open **Job recommendations** in the site header, select a saved profile,
and show its recommendations. The JSON route is
`GET /api/profiles/<id>/recommendations`. Both use the same
`PROFILE_REPO` as the profile API. The app loads the sample jobs into
`SAMPLE_JOBS` at startup from the profile database. Running the seed again
keeps the original 25 jobs and their tags.

The result includes `status` and a list of `recommendations`. Each
recommendation includes the title, description, score, matched skills, and
missing skills. The page shows a percentage and messages for empty skills
and no matches.

The matcher trims and ignores case in skill tags. Repeated tags count once.
A job's score is its matched skills divided by its distinct required
skills. Results have positive scores and are ranked from highest score
to lowest. Ties use ascending job ID. The result is limited to five jobs.
