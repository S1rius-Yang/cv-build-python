# CVProfile JSON

This is the profile format the frontend, the backend and the document
generators all use.

See `sample_profile.json` for a full example with several education and
experience entries.

| Field | Type | Notes |
| --- | --- | --- |
| `id` | integer | Set by the server. Leave it out when creating. |
| `full_name` | string | Required. |
| `email` | string | Required. |
| `phone` | string | Can be empty. |
| `education` | array | Each entry has `school`, `degree`, `field_of_study`, `start_date`, `end_date`. |
| `experience` | array | Each entry has `organization`, `title`, `start_date`, `end_date`, `description`. |
| `skills` | array of strings | Can be empty. |

- Dates use `YYYY-MM`. An empty `end_date` means the entry is ongoing.
- Lists are always sent as arrays, even when empty.
- Entries keep the order the user typed them in.
- `school`, `organization` and `title` are required in each entry.
- These are the same fields as `ProfileData` in the C++ version
  (`profile-storage/profile_repository.h`), so the storage code can be
  ported without renaming anything.
