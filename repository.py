from abc import ABC, abstractmethod


class ProfileRepository(ABC):
    @abstractmethod
    def list_all(self): ...

    @abstractmethod
    def get(self, profile_id): ...

    @abstractmethod
    def add(self, profile): ...

    @abstractmethod
    def update(self, profile): ...

    @abstractmethod
    def delete(self, profile_id): ...


class InMemoryProfileRepository(ProfileRepository):
    def __init__(self):
        self.profiles = {}
        self.next_id = 1

    def list_all(self):
        return list(self.profiles.values())

    def get(self, profile_id):
        return self.profiles.get(profile_id)

    def add(self, profile):
        profile.id = self.next_id
        self.next_id += 1
        self.profiles[profile.id] = profile
        return profile

    def update(self, profile):
        if profile.id not in self.profiles:
            return False
        self.profiles[profile.id] = profile
        return True

    def delete(self, profile_id):
        return self.profiles.pop(profile_id, None) is not None
