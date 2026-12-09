from models import CVProfile, EducationEntry
from sqlite_repository import SQLiteProfileRepository
from test_repository import check_crud


def test_sqlite_crud(tmp_path):
    check_crud(SQLiteProfileRepository(tmp_path / "test.db"))


def test_data_survives_reopen(tmp_path):
    path = tmp_path / "test.db"
    repo = SQLiteProfileRepository(path)
    saved = repo.add(CVProfile(full_name="Alex", email="a@b.com", education=[EducationEntry(school="NYU")]))
    repo.close()

    loaded = SQLiteProfileRepository(path).get(saved.id)
    assert loaded == saved
