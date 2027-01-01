"""Server-owned resume evidence scoring for partnership screening drafts."""

from __future__ import annotations

import re
from collections import defaultdict

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app import resume_evidence


VERSION = "partnership-screening-v1"
BATCH_SIZE = 10
DIMENSIONS = {
    "skills": ("Required skills", 30),
    "projects": ("Relevant projects", 30),
    "experience": ("Relevant experience", 20),
    "achievements": ("Relevant achievements", 10),
    "tools": ("Tools and technologies", 10),
}
_HEADINGS = {
    "skills": re.compile(r"(?:(?:technical|professional|core) )?(?:skills|competencies|technologies|tools|tech stack)(?: and (?:tools|technologies))?"),
    "projects": re.compile(r"(?:(?:academic|personal|technical|selected|relevant|key|college) )?(?:projects?|portfolio|project work)"),
    "experience": re.compile(r"(?:(?:work|professional|relevant|technical|industry|internship) )?(?:experience|internships?|employment|work history)"),
    "achievements": re.compile(r"(?:achievements|awards|honors|honours|accomplishments|awards and achievements|achievements and awards)"),
    "excluded": re.compile(r"(?:education|academics|qualifications|education and training|certifications|certificates|references|additional information|interests|languages|contact|personal details|profile|summary|objective|activities|publications)"),
}
_LINK_OR_CONTACT = re.compile(r"(?:https?://|www\.)\S+|[\w.+-]+@[\w.-]+", re.I)
_CLAUSE = re.compile(r";\s*|[.!?]\s+|\s+but\s+", re.I)
_PROTECTED = re.compile(
    r"\b(?:gender|sex|female|male|women|woman|men|man|pregnan\w*|marital|married|caste|"
    r"religion|ethnicity|race|nationality|disability|age|date of birth|college name|college ranking|"
    r"university ranking|graduation year|surname|postal code|zip code|pin code)\b", re.I,
)


class ScreeningRubric(BaseModel):
    model_config = ConfigDict(extra="forbid")

    target_count: int = Field(ge=1, le=1000, strict=True)
    skills: list[str] = Field(min_length=1, max_length=12)
    projects: list[str] = Field(min_length=1, max_length=12)
    experience: list[str] = Field(default_factory=list, max_length=12)
    achievements: list[str] = Field(default_factory=list, max_length=12)
    tools: list[str] = Field(default_factory=list, max_length=12)

    @field_validator("skills", "projects", "experience", "achievements", "tools")
    @classmethod
    def validate_criteria(cls, values: list[str]) -> list[str]:
        normalized = []
        seen = set()
        for value in values:
            terms = [resume_evidence.normalize(term) for term in value.split("|")]
            if not 1 <= len(terms) <= 6 or any(
                not 2 <= len(term) <= 90 or not any(ch.isalnum() for ch in term)
                or _PROTECTED.search(term) or _LINK_OR_CONTACT.search(term)
                for term in terms
            ):
                raise ValueError("Use job-related criteria and up to five aliases, without personal attributes or contact details.")
            keys = {term.casefold() for term in terms}
            if len(keys) != len(terms) or seen.intersection(keys):
                raise ValueError("Use each criterion or alias once per scoring category.")
            seen.update(keys)
            normalized.append(" | ".join(terms))
        return normalized

    @model_validator(mode="after")
    def validate_independent_tools(self):
        skills = {term.casefold() for criterion in self.skills for term in criterion.split(" | ")}
        tools = {term.casefold() for criterion in self.tools for term in criterion.split(" | ")}
        if skills.intersection(tools):
            raise ValueError("List each skill or tool in one of those two categories.")
        return self


def _evidence_sections(lines: list[dict]) -> dict:
    sections = defaultdict(list)
    section = None
    for row in lines:
        text = _LINK_OR_CONTACT.sub(" ", row["quote"])
        heading, separator, remainder = text.partition(":")
        name = re.sub(r"[\s&]+", " ", heading.replace("&", " and ")).strip().lower()
        recognized = next((key for key, pattern in _HEADINGS.items() if pattern.fullmatch(name)), None)
        if recognized:
            section = recognized
            text = remainder if separator else ""
        if section not in {"skills", "projects", "experience", "achievements"}:
            continue
        for clause in _CLAUSE.split(text):
            if clause.strip() and not resume_evidence.DENIAL.search(clause):
                sections[section].append((clause, row["page"], row["line"]))
    return sections


def _criterion_result(criterion: str, sections: dict, sources: tuple[str, ...]) -> dict:
    label, *aliases = criterion.split(" | ")
    pattern = re.compile(r"(?<![\w+#])(?:" + "|".join(map(re.escape, [label, *aliases])) + r")(?![\w+#])", re.I)
    best = {"criterion": label, "state": "not_evidenced", "credit": 0.0, "source": None}
    for section in sources:
        for clause, page, line in sections[section]:
            if not pattern.search(clause):
                continue
            applied = bool(resume_evidence.ACTION.search(clause))
            achievement = section == "achievements" and bool(re.search(r"\b(?:won|placed|awarded|recognized|recognised|ranked|finalist|recipient)\b", clause, re.I))
            strong = (applied or achievement) and not resume_evidence.NEGATIVE.search(clause) and section != "skills"
            credit = 1.0 if strong else 0.5
            if credit > best["credit"]:
                best.update(state="documented" if strong else "mentioned", credit=credit, source={"section": section, "page": page, "line": line})
            if strong:
                return best
    return best


def score_resume(rubric: ScreeningRubric, lines: list[dict], *, availability: str = "readable") -> dict:
    """Score only approved criteria. Keep source locations without retaining resume text."""
    sections = _evidence_sections(lines)
    if availability == "readable" and not sections:
        availability = "sections_unrecognized"
    active_weight = sum(weight for key, (_, weight) in DIMENSIONS.items() if getattr(rubric, key))
    breakdown = []
    for key, (label, weight) in DIMENSIONS.items():
        criteria = getattr(rubric, key)
        if not criteria:
            continue
        sources = ("projects", "experience", "achievements", "skills") if key in {"skills", "tools"} else (key,)
        reviewed = availability == "readable"
        results = [
            _criterion_result(item, sections, sources) if reviewed else
            {"criterion": item.split(" | ")[0], "state": "not_reviewed", "credit": 0.0, "source": None}
            for item in criteria
        ]
        share = weight * 100 / active_weight
        points = sum(result["credit"] for result in results) * share / len(results)
        breakdown.append({"category": key, "label": label, "weight": round(share, 2), "points": round(points, 2), "criteria": results})
    return {
        "rubric_version": VERSION,
        "resume_status": availability,
        "score": round(sum(row["points"] for row in breakdown), 1) if availability == "readable" else None,
        "breakdown": breakdown,
    }
