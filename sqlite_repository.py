import json
import sqlite3

from models import CVProfile
from repository import ProfileRepository


class SQLiteProfileRepository(ProfileRepository):
    def __init__(self, path):
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.execute("CREATE TABLE IF NOT EXISTS profiles (id INTEGER PRIMARY KEY AUTOINCREMENT, data TEXT NOT NULL)")
        self.conn.commit()

    def to_profile(self, row):
        profile = CVProfile.from_dict(json.loads(row[1]))
        profile.id = row[0]
        return profile

    def list_all(self):
        rows = self.conn.execute("SELECT id, data FROM profiles ORDER BY id")
        return [self.to_profile(row) for row in rows]

    def get(self, profile_id):
        row = self.conn.execute("SELECT id, data FROM profiles WHERE id = ?", (profile_id,)).fetchone()
        return self.to_profile(row) if row else None

    def add(self, profile):
        cur = self.conn.execute("INSERT INTO profiles (data) VALUES (?)", (json.dumps(profile.to_dict()),))
        self.conn.commit()
        profile.id = cur.lastrowid
        return profile

    def update(self, profile):
        cur = self.conn.execute("UPDATE profiles SET data = ? WHERE id = ?", (json.dumps(profile.to_dict()), profile.id))
        self.conn.commit()
        return cur.rowcount > 0

    def delete(self, profile_id):
        cur = self.conn.execute("DELETE FROM profiles WHERE id = ?", (profile_id,))
        self.conn.commit()
        return cur.rowcount > 0

    def close(self):
        self.conn.close()
