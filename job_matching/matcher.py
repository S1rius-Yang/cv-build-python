import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path


@dataclass
class JobPosting:
    id:int
    title:str
    description:str
    required_skills:list[str]


@dataclass
class Recommendation:
    job_id:int
    title:str
    description:str
    score:float
    matched_skills:list[str]
    missing_skills:list[str]


@dataclass
class MatchResult:
    status:str
    recommendations:list[Recommendation]


class JobMatcher:
    def match(self,profile_skills,jobs):
        tags=set()
        for s in profile_skills:
            t=s.strip().casefold()
            if t:
                tags.add(t)
        if not tags:
            return MatchResult("no_profile_skills",[])

        r=[]
        for j in jobs:
            seen=set()
            yes=[]
            no=[]
            for s in j.required_skills:
                s=s.strip()
                t=s.casefold()
                if not t or t in seen:
                    continue
                seen.add(t)
                if t in tags:
                    yes.append(s)
                else:
                    no.append(s)

            if yes:
                score=len(yes)/len(seen)
                r.append(Recommendation(j.id,j.title,j.description,score,yes,no))

        if not r:
            return MatchResult("no_matching_jobs",[])

        top=[]
        for _ in range(min(5,len(r))):
            best=0
            for i in range(1,len(r)):
                a=r[i]
                b=r[best]
                if a.score>b.score or (a.score==b.score and a.job_id<b.job_id):
                    best=i
            top.append(r.pop(best))
        return MatchResult("matched",top)


def load_sample_jobs(database_path):
    sql=Path(__file__).with_name("sample_jobs.sql").read_text(encoding="utf-8")
    with closing(sqlite3.connect(database_path)) as db:
        db.executescript(sql)
        rows=db.execute("""
            SELECT j.id,j.title,j.description,s.skill
            FROM sample_jobs AS j
            LEFT JOIN sample_job_skills AS s ON s.job_id=j.id
            ORDER BY j.id,s.skill COLLATE NOCASE
        """)
        jobs=[]
        for jid,title,desc,s in rows:
            if not jobs or jobs[-1].id!=jid:
                jobs.append(JobPosting(jid,title,desc,[]))
            if s is not None:
                jobs[-1].required_skills.append(s)
        return jobs
