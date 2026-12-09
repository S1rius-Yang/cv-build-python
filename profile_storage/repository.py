import sqlite3
from contextlib import closing
from pathlib import Path


class ProfileRepository:
    def __init__(self,database_path):
        self.database_path=database_path
        sql=Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
        with closing(self._open()) as db:
            db.executescript("BEGIN IMMEDIATE;\n"+sql+"\nCOMMIT;")

    def _open(self):
        db=sqlite3.connect(self.database_path)
        db.row_factory=sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        return db

    def list(self):
        with closing(self._open()) as db:
            rows=db.execute("SELECT id,full_name,email FROM profiles ORDER BY id")
            r=[]
            for row in rows:
                r.append(dict(row))
            return r

    def find(self,profile_id):
        with closing(self._open()) as db,db:
            db.execute("BEGIN")
            return self._read(db,profile_id)

    def create(self,profile):
        p=profile
        with closing(self._open()) as db,db:
            c=db.execute(
                "INSERT INTO profiles (full_name,email,phone) VALUES (?,?,?)",
                (p.get("full_name",""),p.get("email",""),p.get("phone","")),
            )
            pid=c.lastrowid
            self._add(db,pid,p)
            return self._read(db,pid)

    def update(self,profile_id,profile):
        pid=profile_id
        p=profile
        with closing(self._open()) as db,db:
            c=db.execute(
                "UPDATE profiles SET full_name=?,email=?,phone=? WHERE id=?",
                (p.get("full_name",""),p.get("email",""),p.get("phone",""),pid),
            )
            if c.rowcount==0:
                return None

            db.execute("DELETE FROM profile_education WHERE profile_id=?",(pid,))
            db.execute("DELETE FROM profile_experience WHERE profile_id=?",(pid,))
            db.execute("DELETE FROM profile_skills WHERE profile_id=?",(pid,))
            self._add(db,pid,p)
            return self._read(db,pid)

    def remove(self,profile_id):
        with closing(self._open()) as db,db:
            c=db.execute("DELETE FROM profiles WHERE id=?",(profile_id,))
            return c.rowcount>0

    def _read(self,db,pid):
        row=db.execute(
            "SELECT id,full_name,email,phone FROM profiles WHERE id=?",(pid,)
        ).fetchone()
        if row is None:
            return None

        p=dict(row)
        p["education"]=[]
        p["experience"]=[]
        p["skills"]=[]

        rows=db.execute(
            """SELECT school,degree,field_of_study,start_date,end_date
               FROM profile_education WHERE profile_id=? ORDER BY position""",
            (pid,),
        )
        for row in rows:
            p["education"].append(dict(row))

        rows=db.execute(
            """SELECT organization,title,start_date,end_date,description
               FROM profile_experience WHERE profile_id=? ORDER BY position""",
            (pid,),
        )
        for row in rows:
            p["experience"].append(dict(row))

        rows=db.execute(
            "SELECT skill FROM profile_skills WHERE profile_id=? ORDER BY position",(pid,)
        )
        for row in rows:
            p["skills"].append(row["skill"])
        return p

    def _add(self,db,pid,p):
        for i,e in enumerate(p.get("education",[])):
            db.execute(
                """INSERT INTO profile_education
                   (profile_id,position,school,degree,field_of_study,start_date,end_date)
                   VALUES (?,?,?,?,?,?,?)""",
                (pid,i,e.get("school",""),e.get("degree",""),e.get("field_of_study",""),
                 e.get("start_date",""),e.get("end_date","")),
            )

        for i,e in enumerate(p.get("experience",[])):
            db.execute(
                """INSERT INTO profile_experience
                   (profile_id,position,organization,title,start_date,end_date,description)
                   VALUES (?,?,?,?,?,?,?)""",
                (pid,i,e.get("organization",""),e.get("title",""),
                 e.get("start_date",""),e.get("end_date",""),e.get("description","")),
            )

        for i,s in enumerate(p.get("skills",[])):
            db.execute(
                "INSERT INTO profile_skills (profile_id,position,skill) VALUES (?,?,?)",
                (pid,i,s),
            )
