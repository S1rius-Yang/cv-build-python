from models import CVProfile
from profile_storage.repository import ProfileRepository as ProfileStorage
from repository import ProfileRepository


class SQLiteProfileRepository(ProfileRepository):
    def __init__(self, path):
        self.storage = ProfileStorage(path)

    def list_all(self):
        return [self.get(row["id"]) for row in self.storage.list()]

    def get(self, profile_id):
        data = self.storage.find(profile_id)
        return CVProfile.from_dict(data) if data else None

    def add(self, profile):
        profile.id = self.storage.create(profile.to_dict())["id"]
        return profile

    def update(self, profile):
        return self.storage.update(profile.id, profile.to_dict()) is not None

    def delete(self, profile_id):
        return self.storage.remove(profile_id)
