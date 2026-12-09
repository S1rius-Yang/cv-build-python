# Profile Storage

`ProfileRepository` stores CV profiles in SQLite using the Python standard
library. It keeps the table layout from the C++ version, so an existing
profile database can be opened with the Python version. Set the path to a
writable SQLite file and reuse the repository from the Flask app.

```python
from profile_storage.repository import ProfileRepository

db=ProfileRepository("profiles.sqlite3")
p=db.create({
    "full_name":"Alex Chen",
    "email":"alex.chen@example.com",
    "skills":["Python","Git"],
})
p=db.find(p["id"])
```

| Repository method | Return value |
| --- | --- |
| `list()` | List of dictionaries with `id`, `full_name`, and `email`. |
| `create(profile)` | Full saved profile dictionary with its generated `id`. |
| `find(profile_id)` | Full saved profile dictionary, or `None` for an unknown ID. |
| `update(profile_id, profile)` | Full saved profile dictionary, or `None` for an unknown ID. Pass the complete profile. |
| `remove(profile_id)` | `True` if the profile was deleted, otherwise `False`. |

The full profile dictionary uses the fields from the team's profile JSON
contract. The Flask routes check required fields, email, and date order
before calling the repository. The repository keeps the given order of
education, experience, and skills. Creates and updates run in a single
transaction, and deleting a profile also deletes its related entries.
Database errors raise `sqlite3.Error` for the backend to handle.

Run `python3 -B -m unittest discover -s tests -t . -v` from the repository root.
