import pytest

from models import CVProfile
from repository import InMemoryProfileRepository, ProfileRepository


def test_base_class_is_abstract():
    with pytest.raises(TypeError):
        ProfileRepository()


def check_crud(repo):
    first = repo.add(CVProfile(full_name="Alex", email="a@b.com"))
    second = repo.add(CVProfile(full_name="Sam", email="s@b.com"))
    assert first.id != second.id
    assert [p.full_name for p in repo.list_all()] == ["Alex", "Sam"]

    first.full_name = "Alex Chen"
    assert repo.update(first)
    assert repo.get(first.id).full_name == "Alex Chen"
    assert not repo.update(CVProfile(id=999))

    assert repo.delete(first.id)
    assert not repo.delete(first.id)
    assert repo.get(first.id) is None


def test_in_memory_crud():
    check_crud(InMemoryProfileRepository())
