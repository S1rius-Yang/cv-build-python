from dataclasses import dataclass, field, asdict


@dataclass
class EducationEntry:
    school: str = ""
    degree: str = ""
    field_of_study: str = ""
    start_date: str = ""
    end_date: str = ""


@dataclass
class ExperienceEntry:
    organization: str = ""
    title: str = ""
    start_date: str = ""
    end_date: str = ""
    description: str = ""


@dataclass
class CVProfile:
    full_name: str = ""
    email: str = ""
    phone: str = ""
    education: list = field(default_factory=list)
    experience: list = field(default_factory=list)
    skills: list = field(default_factory=list)
    id: int | None = None

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, data):
        return cls(
            id=data.get("id"),
            full_name=data.get("full_name", ""),
            email=data.get("email", ""),
            phone=data.get("phone", ""),
            education=[EducationEntry(**e) for e in data.get("education", [])],
            experience=[ExperienceEntry(**e) for e in data.get("experience", [])],
            skills=list(data.get("skills", [])),
        )

    @classmethod
    def from_form(cls, form):
        # old form sends dates as YYYY/MM and lists as name[]
        def rows(prefix, names):
            columns = [form.getlist(f"{prefix}_{n}[]") for n in names]
            return [[v.strip().replace("/", "-") for v in row] for row in zip(*columns)]

        first = form.get("first_name", "").strip()
        last = form.get("last_name", "").strip()
        return cls(
            full_name=f"{first} {last}".strip(),
            email=form.get("email", "").strip(),
            phone=form.get("phone", "").strip(),
            education=[EducationEntry(*r) for r in rows("ed", ["school", "degree_type", "field", "start", "end"])],
            experience=[ExperienceEntry(*r) for r in rows("e", ["company", "title", "start", "end", "summary"])],
            skills=[s.strip() for s in form.get("technical_skills", "").split(",") if s.strip()],
        )
