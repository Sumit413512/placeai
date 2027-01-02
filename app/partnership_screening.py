"""Server-owned resume evidence scoring for partnership screening drafts."""

from __future__ import annotations

import re
from collections import defaultdict
from functools import lru_cache

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app import resume_evidence


VERSION = "partnership-screening-v1"
EVIDENCE_VERSION = "partnership-evidence-v2"
CONTEXT_EVIDENCE_VERSION = "partnership-evidence-v3"
SUPPORTED_EVIDENCE_VERSIONS = {VERSION, EVIDENCE_VERSION, CONTEXT_EVIDENCE_VERSION}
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
_EVIDENCE_ACTION = re.compile(
    resume_evidence.ACTION.pattern + r"|\b(?:architected|authored|documented|normalized|normalised|"
    r"peer[- ]reviewed|reviewed|verified|validated|refactored|shipped)\b", re.I,
)
_ACHIEVEMENT_ACTION = re.compile(r"\b(?:won|placed|awarded|recognized|recognised|ranked|finalist|recipient)\b", re.I)
_ADVANCEMENT = re.compile(r"\b(?:reached|advanced to|qualified for|made it to) (?:the )?(?:finals?|final round)\b", re.I)
_INTENTION = re.compile(r"\b(?:plan(?:s|ned)? to|intend(?:s|ed)? to|hope(?:s|d)? to|would like to|aspire(?:s|d)? to)\b", re.I)
_LOW_STRENGTH = re.compile(r"\b(?:followed a tutorial|watched|observed|shadowed|assisted with a tutorial)\b", re.I)

# Map reviewed equivalents to approved criteria. Expansions are explicit and
# category-scoped. A general term such as "API", "database", or "competition"
# is too broad to act as an equivalent.
_CONCEPTS = {
    ("skills", frozenset({"unit tests", "unit test", "unit testing"})): (
        r"component[- ]level (?:checks|tests|testing)",
        r"isolated (?:function|method|class)[- ]level tests?",
        r"tests? for individual (?:functions|methods|classes)",
    ),
    ("projects", frozenset({"rest api", "rest apis", "restful api", "restful apis"})): (
        r"(?:restful|resource[- ]oriented) (?:https? |web )?(?:endpoints?|interfaces?|apis?)",
    ),
    ("projects", frozenset({"database design", "relational schema design", "data modelling", "data modeling"})): (
        r"relational (?:database )?schemas?",
        r"(?:database|table) schema design",
        r"normaliz(?:ed|ing) (?:relational |database )?tables",
        r"normalis(?:ed|ing) (?:relational |database )?tables",
    ),
    ("experience", frozenset({"code review", "pull request", "pull requests", "merge request", "merge requests"})): (
        r"peer[- ]reviews? (?:of|on) (?:code|changes|merge requests?)",
        r"merge requests?",
        r"reviewed [^.!?;]{0,90}\b(?:proposed |code )changes\b[^.!?;]{0,90}\b(?:merging|merge)\b",
    ),
    ("achievements", frozenset({"hackathon", "hackathons"})): (
        r"(?:rapid|timed|time[- ]boxed) (?:software |coding )?(?:prototype|prototyping) (?:contest|competition)",
        r"(?:timed|time[- ]boxed) (?:coding|software[- ]building) (?:contest|competition|challenge)",
    ),
}
# Keep changes versioned so an existing run always uses its original evidence rules.
_CONTEXT_PATTERNS = {
    "skills": (
        r"pytest checks? for (?:individual )?(?:functions?|methods?|helpers?|classes?) in isolation"
        r"[^.!?;]{0,65}\bdependenc(?:y|ies) mock(?:ed|ing)",
    ),
    "projects": (
        r"(?=[^.!?;]*\bresource URLs?\b)(?=[^.!?;]*\bstateless requests?\b)"
        r"(?=[^.!?;]*\bHTTP (?:verbs?|methods?)\b)JSON endpoints?",
    ),
    "database design": (
        r"entity[- ]relationship (?:diagram|model)[^.!?;]{0,90}\bcardinalit(?:y|ies)\b"
        r"[^.!?;]{0,60}\bprimary keys?\b",
    ),
    "experience": (
        r"peer[- ]reviewed (?:proposed )?code changes",
        r"inspected (?:teammates?|colleagues?)[’']s? (?:code )?patches"
        r"[^.!?;]{0,80}\b(?:requested revisions|suggested changes)\b",
    ),
    "achievements": (
        r"(?:\d{1,2}[- ]hour|time[- ]boxed|timed) team (?:event|challenge)"
        r"[^.!?;]{0,50}\b(?:building|built|delivered) (?:a )?(?:working )?(?:app|software) prototype",
    ),
}
_CONTEXT_ACTION = re.compile(r"\b(?:wrote|drew|inspected)\b", re.I)
_CONTEXT_PRIZE = re.compile(r"\bearned (?:first|second|third) prize\b", re.I)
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


@lru_cache(maxsize=2048)
def _criterion_patterns(criterion: str, key: str, evidence_version: str):
    label, *aliases = criterion.split(" | ")
    terms = [label, *aliases]
    expansions = []
    if evidence_version != VERSION:
        normalized = {term.casefold() for term in terms}
        for (category, identifiers), patterns in _CONCEPTS.items():
            if category == key and normalized & identifiers:
                expansions.extend(patterns)
                if evidence_version == CONTEXT_EVIDENCE_VERSION:
                    group = "database design" if "database design" in identifiers else category
                    expansions.extend(_CONTEXT_PATTERNS.get(group, ()))

    def bounded(options):
        return re.compile(r"(?<![\w+#])(?:" + "|".join(options) + r")(?![\w+#])", re.I)

    return label, bounded(map(re.escape, terms)), bounded(expansions) if expansions else None


def _criterion_result(criterion: str, key: str, sections: dict, sources: tuple[str, ...], evidence_version: str) -> dict:
    label, exact, equivalent = _criterion_patterns(criterion, key, evidence_version)
    enhanced = evidence_version != VERSION
    contextual = evidence_version == CONTEXT_EVIDENCE_VERSION
    best = {"criterion": label, "state": "not_evidenced", "credit": 0.0, "source": None}
    for section in sources:
        for clause, page, line in sections[section]:
            literal = exact.search(clause)
            mapped = not literal and equivalent is not None and equivalent.search(clause)
            if not (literal or mapped) or (enhanced and _INTENTION.search(clause)):
                continue
            action = _EVIDENCE_ACTION if enhanced else resume_evidence.ACTION
            achievement = section == "achievements" and (
                _ACHIEVEMENT_ACTION.search(clause)
                or (enhanced and _ADVANCEMENT.search(clause))
                or (contextual and mapped and _CONTEXT_PRIZE.search(clause))
            )
            strong = (
                section != "skills"
                and (action.search(clause) or achievement or (contextual and mapped and _CONTEXT_ACTION.search(clause)))
                and not resume_evidence.NEGATIVE.search(clause)
                and not (enhanced and _LOW_STRENGTH.search(clause))
            )
            credit = 1.0 if strong else 0.5
            if credit > best["credit"]:
                best.update(state="documented" if strong else "mentioned", credit=credit, source={"section": section, "page": page, "line": line})
                if enhanced:
                    best["match"] = "approved_term" if literal else "reviewed_equivalent"
            if strong:
                return best
    return best


def score_resume(
    rubric: ScreeningRubric, lines: list[dict], *, availability: str = "readable",
    evidence_version: str = EVIDENCE_VERSION,
) -> dict:
    """Score only approved criteria. Keep source locations without retaining resume text."""
    if evidence_version not in SUPPORTED_EVIDENCE_VERSIONS:
        raise ValueError("Unsupported screening evidence version.")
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
            _criterion_result(item, key, sections, sources, evidence_version) if reviewed else
            {"criterion": item.split(" | ")[0], "state": "not_reviewed", "credit": 0.0, "source": None}
            for item in criteria
        ]
        share = weight * 100 / active_weight
        points = sum(result["credit"] for result in results) * share / len(results)
        breakdown.append({"category": key, "label": label, "weight": round(share, 2), "points": round(points, 2), "criteria": results})
    return {
        "rubric_version": VERSION,
        "evidence_version": evidence_version,
        "resume_status": availability,
        "score": round(sum(row["points"] for row in breakdown), 1) if availability == "readable" else None,
        "breakdown": breakdown,
    }
