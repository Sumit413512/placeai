"""Private Builder Lab discovery, validation, MVP planning and task foundation."""
from datetime import date
import json
from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, StrictBool, field_validator
from sqlalchemy.orm import Session

from app.coding_lab_engine import public_lesson
from app.database import get_db
from app.dependencies import require_student
from app.lab_models import (
    BuilderArchitectureDecisionRequirement,
    BuilderArchitectureDecisionRevision,
    BuilderDiscoveryRevision,
    BuilderEngineeringArtifact,
    BuilderMvpBriefRevision,
    BuilderProject,
    BuilderRequirementRevision,
    BuilderTask,
    BuilderValidationRecord,
    CodingAssessmentAttempt,
    CodingEvidence,
)
from app.models import User
from app.routers.coding_lab import lesson_key, limit, require_labs
from app.study_service import lock_owner

router = APIRouter(prefix="/builder-lab", tags=["Builder Lab"], dependencies=[Depends(require_labs)])


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class ProjectInput(Input):
    request_id: UUID
    title: str = Field(min_length=3, max_length=120)
    problem: str = Field(min_length=10, max_length=2000)


class TaskInput(Input):
    request_id: UUID
    title: str = Field(min_length=2, max_length=160)
    concept_id: str | None = Field(default=None, max_length=80)
    requirement_revision_id: str | None = Field(default=None, max_length=80)


class TaskUpdate(Input):
    completed: StrictBool


class DiscoveryInput(Input):
    request_id: UUID
    customer_segment: str = Field(min_length=3, max_length=240)
    current_alternative: str = Field(min_length=3, max_length=1200)
    riskiest_assumption: str = Field(min_length=5, max_length=1200)
    success_signal: str = Field(min_length=5, max_length=1200)


class ValidationInput(Input):
    request_id: UUID
    method: Literal["interview", "observation", "survey", "usability_test"]
    participant_type: Literal["student", "faculty", "professional", "business_owner", "other"]
    observed_on: date
    finding: str = Field(min_length=5, max_length=1600)
    outcome: Literal["supports", "mixed", "challenges"]

    @field_validator("observed_on")
    @classmethod
    def observed_not_in_future(cls, value: date) -> date:
        if value > date.today():
            raise ValueError("Validation evidence cannot be dated in the future.")
        return value


class MvpBriefInput(Input):
    request_id: UUID
    user_outcome: str = Field(min_length=5, max_length=1200)
    value_proposition: str = Field(min_length=5, max_length=1200)
    must_haves: list[str] = Field(min_length=1, max_length=7)
    non_goals: list[str] = Field(default_factory=list, max_length=7)
    success_measure: str = Field(min_length=5, max_length=1200)
    constraints: list[str] = Field(default_factory=list, max_length=7)

    @field_validator("must_haves", "non_goals", "constraints")
    @classmethod
    def bounded_unique_items(cls, values: list[str]) -> list[str]:
        cleaned = []
        seen = set()
        for item in values:
            if not isinstance(item, str):
                raise ValueError("List items must be text.")
            value = item.strip()
            if len(value) < 2 or len(value) > 240:
                raise ValueError("Each list item must be between 2 and 240 characters.")
            folded = value.casefold()
            if folded in seen:
                raise ValueError("Duplicate list items are not allowed.")
            seen.add(folded)
            cleaned.append(value)
        return cleaned


class RequirementInput(Input):
    request_id: UUID
    source_must_have: str = Field(min_length=2, max_length=240)
    title: str = Field(min_length=3, max_length=160)
    description: str = Field(min_length=5, max_length=1600)
    acceptance_criteria: list[str] = Field(min_length=1, max_length=7)
    priority: Literal["must", "should", "could"]

    @field_validator("acceptance_criteria")
    @classmethod
    def bounded_acceptance_criteria(cls, values: list[str]) -> list[str]:
        cleaned = []
        seen = set()
        for item in values:
            if not isinstance(item, str):
                raise ValueError("Acceptance criteria must be text.")
            value = item.strip()
            if len(value) < 3 or len(value) > 300:
                raise ValueError("Each acceptance criterion must be between 3 and 300 characters.")
            folded = value.casefold()
            if folded in seen:
                raise ValueError("Duplicate acceptance criteria are not allowed.")
            seen.add(folded)
            cleaned.append(value)
        return cleaned


class EngineeringArtifactInput(Input):
    request_id: UUID
    artifact_type: Literal["repository", "pull_request", "test_run", "deployment", "security_review", "documentation"]
    title: str = Field(min_length=3, max_length=160)
    reference_url: str = Field(min_length=9, max_length=1000)
    summary: str = Field(min_length=5, max_length=1600)
    task_id: str | None = Field(default=None, max_length=80)
    requirement_revision_id: str | None = Field(default=None, max_length=80)

    @field_validator("reference_url")
    @classmethod
    def https_reference_only(cls, value: str) -> str:
        value = value.strip()
        if not value.startswith("https://") or any(character.isspace() for character in value):
            raise ValueError("Engineering evidence references must use an HTTPS URL.")
        return value


class ArchitectureDecisionInput(Input):
    request_id: UUID
    decision_type: Literal["architecture", "data", "api", "security"]
    decision: str = Field(min_length=5, max_length=1600)
    rationale: str = Field(min_length=5, max_length=1600)
    alternatives: list[str] = Field(min_length=1, max_length=7)
    risks: list[str] = Field(min_length=1, max_length=7)
    requirement_revision_ids: list[str] = Field(min_length=1, max_length=7)

    @field_validator("alternatives", "risks")
    @classmethod
    def bounded_decision_lists(cls, values: list[str]) -> list[str]:
        cleaned = []
        seen = set()
        for item in values:
            if not isinstance(item, str):
                raise ValueError("Decision list items must be text.")
            value = item.strip()
            if len(value) < 2 or len(value) > 300:
                raise ValueError("Decision list items must be between 2 and 300 characters.")
            folded = value.casefold()
            if folded in seen:
                raise ValueError("Duplicate decision list items are not allowed.")
            seen.add(folded)
            cleaned.append(value)
        return cleaned

    @field_validator("requirement_revision_ids")
    @classmethod
    def unique_requirement_revision_ids(cls, values: list[str]) -> list[str]:
        cleaned = []
        seen = set()
        for item in values:
            value = str(item).strip()
            if not value or len(value) > 80:
                raise ValueError("Requirement revision IDs are invalid.")
            if value in seen:
                raise ValueError("Duplicate requirement references are not allowed.")
            seen.add(value)
            cleaned.append(value)
        return cleaned


def project_data(row):
    return {"id": row.id, "title": row.title, "problem": row.problem}


def task_data(row, requirement=None):
    return {
        "id": row.id,
        "title": row.title,
        "completed": row.completed,
        "concept_id": row.concept_id,
        "concept_title": public_lesson(row.concept_id)["title"] if row.concept_id else None,
        "requirement_revision_id": row.requirement_revision_id,
        "requirement_key": requirement.requirement_key if requirement else None,
        "requirement_title": requirement.title if requirement else None,
    }


def engineering_artifact_data(row, task=None, requirement=None):
    return {
        "id": row.id,
        "artifact_type": row.artifact_type,
        "title": row.title,
        "reference_url": row.reference_url,
        "summary": row.summary,
        "verification_state": row.verification_state,
        "task_id": task.id if task else None,
        "task_title": task.title if task else None,
        "requirement_revision_id": requirement.id if requirement else None,
        "requirement_key": requirement.requirement_key if requirement else None,
        "requirement_title": requirement.title if requirement else None,
        "created_at": row.created_at.isoformat() if row.created_at else None,
    }


def discovery_data(row):
    return {
        "id": row.id,
        "customer_segment": row.customer_segment,
        "current_alternative": row.current_alternative,
        "riskiest_assumption": row.riskiest_assumption,
        "success_signal": row.success_signal,
        "created_at": row.created_at.isoformat() if row.created_at else None,
    }


def validation_data(row, discovery=None):
    return {
        "id": row.id,
        "discovery_revision_id": row.discovery_revision_id,
        "tested_assumption": discovery.riskiest_assumption if discovery else None,
        "method": row.method,
        "participant_type": row.participant_type,
        "observed_on": row.observed_on.isoformat(),
        "finding": row.finding,
        "outcome": row.outcome,
        "created_at": row.created_at.isoformat() if row.created_at else None,
    }


def mvp_brief_data(row, discovery=None):
    return {
        "id": row.id,
        "discovery_revision_id": row.discovery_revision_id,
        "source_assumption": discovery.riskiest_assumption if discovery else None,
        "user_outcome": row.user_outcome,
        "value_proposition": row.value_proposition,
        "must_haves": json.loads(row.must_have_json),
        "non_goals": json.loads(row.non_goals_json),
        "success_measure": row.success_measure,
        "constraints": json.loads(row.constraints_json),
        "created_at": row.created_at.isoformat() if row.created_at else None,
    }


def mvp_brief_state(discovery, briefs, current_validation_rows=None):
    current_validation_rows = current_validation_rows or []
    has_current_validation = bool(current_validation_rows)
    if discovery is None:
        return {
            "state": "discovery_required",
            "message": "Record a discovery brief before planning the MVP.",
            "next_action": "Define the current customer/problem assumption first.",
            "current": None,
            "latest": briefs[0] if briefs else None,
        }
    current = next(
        (item for item in briefs if item.discovery_revision_id == discovery.id),
        None,
    )
    if current is None and not briefs and not has_current_validation:
        return {
            "state": "validation_required",
            "message": "Record real-world validation evidence for the current assumption before planning the MVP.",
            "next_action": "Add one current interview, observation, survey response or usability-test finding.",
            "current": None,
            "latest": None,
        }
    if current is not None:
        newer_evidence = any(
            item.created_at and current.created_at and item.created_at > current.created_at
            for item in current_validation_rows
        )
        if newer_evidence:
            return {
                "state": "brief_review_after_new_evidence",
                "message": "New validation evidence was recorded after the current MVP brief.",
                "next_action": "Review the new finding and save a revised brief before expanding build scope.",
                "current": current,
                "latest": briefs[0] if briefs else current,
            }
        return {
            "state": "brief_current",
            "message": "The MVP brief is linked to the current discovery assumption and current evidence set.",
            "next_action": "Keep scope small and use the success measure to guide the next build/test cycle.",
            "current": current,
            "latest": briefs[0] if briefs else current,
        }
    if briefs:
        if has_current_validation:
            next_action = "Use the new evidence to review scope and save a new MVP brief before expanding build work."
        else:
            next_action = "Record validation evidence for the changed assumption, then revise the MVP brief."
        return {
            "state": "brief_stale_after_discovery_change",
            "message": "The latest MVP brief is based on an earlier discovery assumption.",
            "next_action": next_action,
            "current": None,
            "latest": briefs[0],
        }
    return {
        "state": "brief_needed",
        "message": "No MVP brief exists for the current discovery assumption.",
        "next_action": "Define the smallest testable outcome, must-haves, non-goals and success measure.",
        "current": None,
        "latest": None,
    }


def owned(db, user, project_id):
    row = db.query(BuilderProject).filter_by(id=project_id, owner_id=user.id).first()
    if row is None:
        raise HTTPException(404, "Project not found.")
    return row


def validation_summary(discovery, records, historical_record_count=0):
    counts = {"supports": 0, "mixed": 0, "challenges": 0}
    for row in records:
        counts[row.outcome] += 1
    if discovery is None:
        state = "discovery_missing"
        message = "Define the customer/problem assumption before collecting validation evidence."
        next_action = "Write the current alternative, riskiest assumption and an observable success signal."
    elif not records:
        state = "evidence_needed"
        message = "Current discovery revision has no evidence yet; do not assume demand."
        next_action = "Collect one real-world observation, interview, survey response or usability-test result."
    elif counts["challenges"]:
        state = "evidence_recorded"
        message = "Student-recorded evidence exists for this assumption; it is not independent market validation."
        next_action = "Revise the challenged assumption or run a focused follow-up test before increasing build scope."
    elif counts["mixed"]:
        state = "evidence_recorded"
        message = "Student-recorded evidence exists for this assumption; it is not independent market validation."
        next_action = "Clarify the mixed signal and run another test designed to distinguish competing explanations."
    else:
        state = "evidence_recorded"
        message = "Student-recorded evidence exists for this assumption; it is not independent market validation."
        next_action = "Seek disconfirming evidence before treating the assumption as stronger or increasing build scope."
    return {
        "state": state,
        "record_count": len(records),
        "historical_record_count": historical_record_count,
        "counts": counts,
        "message": message,
        "next_action": next_action,
        "basis": (
            "Student-recorded evidence linked to a specific discovery revision; PlaceAI does not independently "
            "verify participants, demand, market size or product-market fit."
        ),
    }


def requirement_data(row):
    return {
        "id": row.id,
        "requirement_key": row.requirement_key,
        "mvp_brief_revision_id": row.mvp_brief_revision_id,
        "source_must_have": row.source_must_have,
        "title": row.title,
        "description": row.description,
        "acceptance_criteria": json.loads(row.acceptance_criteria_json),
        "priority": row.priority,
        "created_at": row.created_at.isoformat() if row.created_at else None,
    }


def architecture_decision_data(row, requirements):
    return {
        "id": row.id,
        "decision_key": row.decision_key,
        "mvp_brief_revision_id": row.mvp_brief_revision_id,
        "decision_type": row.decision_type,
        "decision": row.decision,
        "rationale": row.rationale,
        "alternatives": json.loads(row.alternatives_json),
        "risks": json.loads(row.risks_json),
        "requirements": [
            {
                "id": item.id,
                "requirement_key": item.requirement_key,
                "title": item.title,
            }
            for item in requirements
        ],
        "created_at": row.created_at.isoformat() if row.created_at else None,
    }


def latest_by_key(rows, key_name):
    result = {}
    for row in rows:
        key = getattr(row, key_name)
        if key not in result:
            result[key] = row
    return result


def current_mvp_context(db, project_id):
    discovery = latest_discovery(db, project_id)
    validation_rows = (
        db.query(BuilderValidationRecord).filter_by(
            project_id=project_id,
            discovery_revision_id=discovery.id,
        ).order_by(
            BuilderValidationRecord.created_at.desc(),
            BuilderValidationRecord.id.desc(),
        ).limit(50).all()
        if discovery else []
    )
    brief_rows = db.query(BuilderMvpBriefRevision).filter_by(project_id=project_id).order_by(
        BuilderMvpBriefRevision.created_at.desc(),
        BuilderMvpBriefRevision.id.desc(),
    ).limit(25).all()
    state = mvp_brief_state(discovery, brief_rows, current_validation_rows=validation_rows)
    return discovery, state


def require_current_mvp_brief(db, project_id):
    _, state = current_mvp_context(db, project_id)
    if state["state"] != "brief_current" or state["current"] is None:
        raise HTTPException(
            409,
            "Review and save a current MVP brief before editing engineering planning.",
        )
    return state["current"]


def validate_requirement_must_have(current_mvp, source_must_have):
    must_haves = json.loads(current_mvp.must_have_json)
    if source_must_have not in must_haves:
        raise HTTPException(
            422,
            "Requirement source must match one must-have from the current MVP brief.",
        )


def current_requirement_revisions(db, project_id, mvp_brief_revision_id):
    rows = db.query(BuilderRequirementRevision).filter_by(project_id=project_id).order_by(
        BuilderRequirementRevision.created_at.desc(),
        BuilderRequirementRevision.id.desc(),
    ).limit(100).all()
    latest = latest_by_key(rows, "requirement_key")
    return [
        item
        for item in latest.values()
        if item.mvp_brief_revision_id == mvp_brief_revision_id
    ]


def requirement_rows_by_ids(db, project_id, revision_ids):
    rows = db.query(BuilderRequirementRevision).filter(
        BuilderRequirementRevision.project_id == project_id,
        BuilderRequirementRevision.id.in_(revision_ids),
    ).all()
    by_id = {item.id: item for item in rows}
    if set(by_id) != set(revision_ids):
        raise HTTPException(422, "One or more requirement revisions do not belong to this project.")
    return [by_id[item] for item in revision_ids]


def validate_current_requirement_ids(db, project_id, mvp_brief_revision_id, revision_ids):
    rows = requirement_rows_by_ids(db, project_id, revision_ids)
    latest = {
        item.requirement_key: item
        for item in current_requirement_revisions(db, project_id, mvp_brief_revision_id)
    }
    for item in rows:
        if item.mvp_brief_revision_id != mvp_brief_revision_id:
            raise HTTPException(409, "Architecture decisions may reference only current MVP requirements.")
        current = latest.get(item.requirement_key)
        if current is None or current.id != item.id:
            raise HTTPException(409, "Architecture decisions may reference only the latest requirement revision.")
    return rows


def decision_requirements(db, decision_ids, project_id):
    result = {item: [] for item in decision_ids}
    if not decision_ids:
        return result
    links = db.query(BuilderArchitectureDecisionRequirement).filter(
        BuilderArchitectureDecisionRequirement.decision_revision_id.in_(decision_ids)
    ).all()
    requirement_ids = {item.requirement_revision_id for item in links}
    requirements = {
        item.id: item
        for item in db.query(BuilderRequirementRevision).filter(
            BuilderRequirementRevision.id.in_(requirement_ids or [""]),
            BuilderRequirementRevision.project_id == project_id,
        ).all()
    }
    for link in links:
        requirement = requirements.get(link.requirement_revision_id)
        if requirement is not None:
            result.setdefault(link.decision_revision_id, []).append(requirement)
    for values in result.values():
        values.sort(key=lambda item: (item.requirement_key, item.id))
    return result


def planning_summary(mvp_state, requirement_rows, current_requirements, decision_rows, current_decisions):
    if mvp_state["state"] != "brief_current":
        return {
            "state": "planning_blocked_by_mvp",
            "message": "Engineering planning is paused until the MVP brief is current.",
            "next_action": mvp_state["next_action"],
            "can_edit": False,
        }
    if not current_requirements:
        if requirement_rows or decision_rows:
            return {
                "state": "planning_stale_after_mvp_change",
                "message": "Earlier requirements or decisions belong to an older MVP brief.",
                "next_action": "Create current requirements from the revised MVP brief before adding architecture decisions.",
                "can_edit": True,
            }
        return {
            "state": "requirements_needed",
            "message": "The current MVP brief has no engineering requirements yet.",
            "next_action": "Write one must-have requirement with observable acceptance criteria.",
            "can_edit": True,
        }
    if not current_decisions:
        return {
            "state": "architecture_needed",
            "message": "Current requirements exist, but architecture/data/API/security decisions are not recorded yet.",
            "next_action": "Record a decision, its rationale, alternatives, risks and the requirements it supports.",
            "can_edit": True,
        }
    return {
        "state": "planning_current",
        "message": "Current requirements and architecture decisions are linked to the active MVP brief.",
        "next_action": "Create implementation tasks linked to the exact requirement revisions they implement.",
        "can_edit": True,
    }


def latest_discovery(db, project_id):
    return db.query(BuilderDiscoveryRevision).filter_by(project_id=project_id).order_by(
        BuilderDiscoveryRevision.created_at.desc(),
        BuilderDiscoveryRevision.id.desc(),
    ).first()


@router.get("/projects")
def projects(user: User = Depends(require_student), db: Session = Depends(get_db)):
    rows = db.query(BuilderProject).filter_by(owner_id=user.id).order_by(
        BuilderProject.created_at.desc()
    ).limit(20).all()
    return {"items": [project_data(row) for row in rows]}


@router.post("/projects", status_code=201)
def create(
    body: ProjectInput,
    request: Request,
    user: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    limit(request, db, user)
    lock_owner(db, user)
    row = db.query(BuilderProject).filter_by(
        owner_id=user.id, request_id=str(body.request_id)
    ).first()
    if row:
        if (row.title, row.problem) != (body.title, body.problem):
            raise HTTPException(409, "Request already belongs to a different project.")
        return project_data(row)
    if db.query(BuilderProject).filter_by(owner_id=user.id).count() >= 20:
        raise HTTPException(409, "Project limit reached.")
    row = BuilderProject(
        owner_id=user.id,
        request_id=str(body.request_id),
        title=body.title,
        problem=body.problem,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return project_data(row)


@router.get("/projects/{project_id}")
def detail(
    project_id: str,
    user: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    row = owned(db, user, project_id)
    tasks = db.query(BuilderTask).filter_by(project_id=row.id).order_by(
        BuilderTask.created_at, BuilderTask.id
    ).all()
    linked = sorted({task.concept_id for task in tasks if task.concept_id})
    passed = {
        concept
        for (concept,) in db.query(CodingEvidence.lesson_id).filter(
            CodingEvidence.user_id == user.id,
            CodingEvidence.kind == "challenge",
            CodingEvidence.correct.is_(True),
            CodingEvidence.lesson_id.in_(linked or [""]),
        ).distinct().all()
    }
    independently_assessed = {
        concept
        for (concept,) in db.query(CodingAssessmentAttempt.concept_id).filter(
            CodingAssessmentAttempt.user_id == user.id,
            CodingAssessmentAttempt.state == "submitted",
            CodingAssessmentAttempt.passed.is_(True),
            CodingAssessmentAttempt.concept_id.in_(linked or [""]),
        ).distinct().all()
    }
    discovery_rows = db.query(BuilderDiscoveryRevision).filter_by(project_id=row.id).order_by(
        BuilderDiscoveryRevision.created_at.desc(),
        BuilderDiscoveryRevision.id.desc(),
    ).limit(25).all()
    discovery = discovery_rows[0] if discovery_rows else None
    discovery_by_id = {item.id: item for item in discovery_rows}

    validation_rows = db.query(BuilderValidationRecord).filter_by(project_id=row.id).order_by(
        BuilderValidationRecord.observed_on.desc(),
        BuilderValidationRecord.created_at.desc(),
        BuilderValidationRecord.id.desc(),
    ).limit(50).all()
    current_validation_rows = (
        [item for item in validation_rows if item.discovery_revision_id == discovery.id]
        if discovery else []
    )
    mvp_brief_rows = db.query(BuilderMvpBriefRevision).filter_by(project_id=row.id).order_by(
        BuilderMvpBriefRevision.created_at.desc(),
        BuilderMvpBriefRevision.id.desc(),
    ).limit(25).all()
    mvp_state = mvp_brief_state(
        discovery,
        mvp_brief_rows,
        current_validation_rows=current_validation_rows,
    )
    mvp_discovery_ids = {item.discovery_revision_id for item in mvp_brief_rows}
    for discovery_id in mvp_discovery_ids:
        if discovery_id not in discovery_by_id:
            historical_discovery = db.get(BuilderDiscoveryRevision, discovery_id)
            if historical_discovery is not None:
                discovery_by_id[discovery_id] = historical_discovery

    current_mvp = mvp_state["current"] if mvp_state["state"] == "brief_current" else None
    requirement_rows = db.query(BuilderRequirementRevision).filter_by(project_id=row.id).order_by(
        BuilderRequirementRevision.created_at.desc(),
        BuilderRequirementRevision.id.desc(),
    ).limit(100).all()
    latest_requirements = latest_by_key(requirement_rows, "requirement_key")
    priority_order = {"must": 0, "should": 1, "could": 2}
    current_requirements = sorted(
        [
            item
            for item in latest_requirements.values()
            if current_mvp is not None and item.mvp_brief_revision_id == current_mvp.id
        ],
        key=lambda item: (priority_order.get(item.priority, 99), item.requirement_key),
    )

    decision_rows = db.query(BuilderArchitectureDecisionRevision).filter_by(project_id=row.id).order_by(
        BuilderArchitectureDecisionRevision.created_at.desc(),
        BuilderArchitectureDecisionRevision.id.desc(),
    ).limit(50).all()
    latest_decisions = latest_by_key(decision_rows, "decision_key")
    latest_decision_candidates = [
        item
        for item in latest_decisions.values()
        if current_mvp is not None and item.mvp_brief_revision_id == current_mvp.id
    ]
    candidate_links = decision_requirements(
        db,
        [item.id for item in latest_decision_candidates],
        row.id,
    )
    current_requirement_ids = {item.id for item in current_requirements}
    current_decisions = sorted(
        [
            item
            for item in latest_decision_candidates
            if candidate_links.get(item.id)
            and all(
                requirement.id in current_requirement_ids
                for requirement in candidate_links.get(item.id, [])
            )
        ],
        key=lambda item: (item.decision_type, item.decision_key),
    )
    displayed_decisions = list(current_decisions)
    current_decision_ids = {item.id for item in current_decisions}
    for item in decision_rows:
        if item.id not in current_decision_ids and len(displayed_decisions) < 20:
            displayed_decisions.append(item)
    requirement_links = decision_requirements(db, [item.id for item in displayed_decisions], row.id)

    requirement_map = {item.id: item for item in requirement_rows}
    for task in tasks:
        if task.requirement_revision_id and task.requirement_revision_id not in requirement_map:
            requirement = db.get(BuilderRequirementRevision, task.requirement_revision_id)
            if requirement is not None:
                requirement_map[requirement.id] = requirement

    planning = planning_summary(
        mvp_state,
        requirement_rows,
        current_requirements,
        decision_rows,
        current_decisions,
    )
    current_decision_ids = {item.id for item in current_decisions}

    engineering_artifact_rows = db.query(BuilderEngineeringArtifact).filter_by(project_id=row.id).order_by(
        BuilderEngineeringArtifact.created_at.desc(),
        BuilderEngineeringArtifact.id.desc(),
    ).limit(100).all()
    artifact_task_map = {item.id: item for item in tasks}
    artifact_requirement_ids = {
        item.requirement_revision_id
        for item in engineering_artifact_rows
        if item.requirement_revision_id
    }
    artifact_requirement_map = {
        item.id: item
        for item in db.query(BuilderRequirementRevision).filter(
            BuilderRequirementRevision.project_id == row.id,
            BuilderRequirementRevision.id.in_(artifact_requirement_ids or [""]),
        ).all()
    }
    artifact_counts = {
        kind: sum(1 for item in engineering_artifact_rows if item.artifact_type == kind)
        for kind in ("repository", "pull_request", "test_run", "deployment", "security_review", "documentation")
    }

    return {
        **project_data(row),
        "tasks": [
            task_data(task, requirement_map.get(task.requirement_revision_id))
            for task in tasks
        ],
        "evidence": {
            "tasks_total": len(tasks),
            "tasks_completed": sum(1 for task in tasks if task.completed),
            "linked_concepts": linked,
            "practiced_concepts": sorted(passed),
            "independently_assessed_concepts": sorted(independently_assessed),
            "basis": (
                "Owner task records, server-checked Coding Lab practice, and "
                "versioned independent assessment evidence."
            ),
        },
        "discovery": {
            "current": discovery_data(discovery) if discovery else None,
            "revision_count": len(discovery_rows),
            "basis": (
                "Append-only student-authored discovery revisions; "
                "PlaceAI does not invent customer evidence."
            ),
        },
        "validation": {
            "records": [
                validation_data(item, discovery_by_id.get(item.discovery_revision_id))
                for item in validation_rows[:20]
            ],
            "summary": validation_summary(
                discovery,
                current_validation_rows,
                historical_record_count=len(validation_rows),
            ),
        },
        "mvp_brief": {
            "state": mvp_state["state"],
            "message": mvp_state["message"],
            "next_action": mvp_state["next_action"],
            "revision_count": len(mvp_brief_rows),
            "can_create": bool(discovery and current_validation_rows),
            "current": (
                mvp_brief_data(
                    mvp_state["current"],
                    discovery_by_id.get(mvp_state["current"].discovery_revision_id),
                )
                if mvp_state["current"] is not None else None
            ),
            "latest": (
                mvp_brief_data(
                    mvp_state["latest"],
                    discovery_by_id.get(mvp_state["latest"].discovery_revision_id),
                )
                if mvp_state["latest"] is not None else None
            ),
            "history": [
                mvp_brief_data(item, discovery_by_id.get(item.discovery_revision_id))
                for item in [
                    row
                    for row in mvp_brief_rows
                    if mvp_state["current"] is None or row.id != mvp_state["current"].id
                ][:10]
            ],
            "basis": (
                "Student-authored planning revisions linked to discovery provenance; "
                "PlaceAI does not infer product-market fit, investor approval or market demand."
            ),
        },
        "engineering_planning": {
            **planning,
            "mvp_brief_revision_id": current_mvp.id if current_mvp else None,
            "requirements": {
                "current": [requirement_data(item) for item in current_requirements],
                "history": [
                    requirement_data(item)
                    for item in requirement_rows
                    if item.id not in current_requirement_ids
                ][:10],
            },
            "architecture_decisions": {
                "current": [
                    architecture_decision_data(item, requirement_links.get(item.id, []))
                    for item in current_decisions
                ],
                "history": [
                    architecture_decision_data(item, requirement_links.get(item.id, []))
                    for item in displayed_decisions
                    if item.id not in current_decision_ids
                ][:10],
            },
            "basis": (
                "Student-authored requirement and engineering-decision revisions linked to the current MVP brief; "
                "PlaceAI does not certify that these decisions are optimal, scalable or mentor-approved."
            ),
        },
        "engineering_evidence": {
            "items": [
                engineering_artifact_data(
                    item,
                    artifact_task_map.get(item.task_id),
                    artifact_requirement_map.get(item.requirement_revision_id),
                )
                for item in engineering_artifact_rows[:30]
            ],
            "counts": artifact_counts,
            "record_count": len(engineering_artifact_rows),
            "verified_count": 0,
            "basis": (
                "Student-recorded external engineering references. PlaceAI has not independently verified "
                "the linked repository, pull request, test run, deployment, security review or documentation."
            ),
        },
    }


@router.post("/projects/{project_id}/discovery", status_code=201)
def add_discovery(
    project_id: str,
    body: DiscoveryInput,
    request: Request,
    user: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    limit(request, db, user)
    lock_owner(db, user)
    project = owned(db, user, project_id)
    request_id = str(body.request_id)
    existing = db.query(BuilderDiscoveryRevision).filter_by(
        project_id=project.id, request_id=request_id
    ).first()
    values = (
        body.customer_segment,
        body.current_alternative,
        body.riskiest_assumption,
        body.success_signal,
    )
    if existing:
        if (
            existing.customer_segment,
            existing.current_alternative,
            existing.riskiest_assumption,
            existing.success_signal,
        ) != values:
            raise HTTPException(409, "Request already belongs to a different discovery revision.")
        return discovery_data(existing)
    if db.query(BuilderDiscoveryRevision).filter_by(project_id=project.id).count() >= 25:
        raise HTTPException(409, "Discovery revision limit reached.")
    row = BuilderDiscoveryRevision(
        project_id=project.id,
        request_id=request_id,
        customer_segment=body.customer_segment,
        current_alternative=body.current_alternative,
        riskiest_assumption=body.riskiest_assumption,
        success_signal=body.success_signal,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return discovery_data(row)


@router.post("/projects/{project_id}/validation-records", status_code=201)
def add_validation(
    project_id: str,
    body: ValidationInput,
    request: Request,
    user: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    limit(request, db, user)
    lock_owner(db, user)
    project = owned(db, user, project_id)
    request_id = str(body.request_id)
    existing = db.query(BuilderValidationRecord).filter_by(
        project_id=project.id, request_id=request_id
    ).first()
    values = (
        body.method,
        body.participant_type,
        body.observed_on,
        body.finding,
        body.outcome,
    )
    if existing:
        if (
            existing.method,
            existing.participant_type,
            existing.observed_on,
            existing.finding,
            existing.outcome,
        ) != values:
            raise HTTPException(409, "Request already belongs to different validation evidence.")
        discovery = db.get(BuilderDiscoveryRevision, existing.discovery_revision_id)
        return validation_data(existing, discovery)

    discovery = latest_discovery(db, project.id)
    if discovery is None:
        raise HTTPException(409, "Record a discovery brief before validation evidence.")
    if db.query(BuilderValidationRecord).filter_by(project_id=project.id).count() >= 50:
        raise HTTPException(409, "Validation evidence limit reached.")
    row = BuilderValidationRecord(
        project_id=project.id,
        discovery_revision_id=discovery.id,
        request_id=request_id,
        method=body.method,
        participant_type=body.participant_type,
        observed_on=body.observed_on,
        finding=body.finding,
        outcome=body.outcome,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return validation_data(row, discovery)


@router.post("/projects/{project_id}/mvp-briefs", status_code=201)
def add_mvp_brief(
    project_id: str,
    body: MvpBriefInput,
    request: Request,
    user: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    limit(request, db, user)
    lock_owner(db, user)
    project = owned(db, user, project_id)
    request_id = str(body.request_id)
    existing = db.query(BuilderMvpBriefRevision).filter_by(
        project_id=project.id, request_id=request_id
    ).first()
    values = (
        body.user_outcome,
        body.value_proposition,
        body.must_haves,
        body.non_goals,
        body.success_measure,
        body.constraints,
    )
    if existing:
        existing_values = (
            existing.user_outcome,
            existing.value_proposition,
            json.loads(existing.must_have_json),
            json.loads(existing.non_goals_json),
            existing.success_measure,
            json.loads(existing.constraints_json),
        )
        if existing_values != values:
            raise HTTPException(409, "Request already belongs to a different MVP brief revision.")
        source = db.get(BuilderDiscoveryRevision, existing.discovery_revision_id)
        return mvp_brief_data(existing, source)

    discovery = latest_discovery(db, project.id)
    if discovery is None:
        raise HTTPException(409, "Record a discovery brief before an MVP brief.")
    has_validation = db.query(BuilderValidationRecord.id).filter_by(
        project_id=project.id,
        discovery_revision_id=discovery.id,
    ).first()
    if has_validation is None:
        raise HTTPException(
            409,
            "Record validation evidence for the current discovery assumption before an MVP brief.",
        )
    if db.query(BuilderMvpBriefRevision).filter_by(project_id=project.id).count() >= 25:
        raise HTTPException(409, "MVP brief revision limit reached.")

    row = BuilderMvpBriefRevision(
        project_id=project.id,
        discovery_revision_id=discovery.id,
        request_id=request_id,
        user_outcome=body.user_outcome,
        value_proposition=body.value_proposition,
        must_have_json=json.dumps(body.must_haves, ensure_ascii=False),
        non_goals_json=json.dumps(body.non_goals, ensure_ascii=False),
        success_measure=body.success_measure,
        constraints_json=json.dumps(body.constraints, ensure_ascii=False),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return mvp_brief_data(row, discovery)


def requirement_payload_matches(row, body):
    return (
        row.source_must_have,
        row.title,
        row.description,
        json.loads(row.acceptance_criteria_json),
        row.priority,
    ) == (
        body.source_must_have,
        body.title,
        body.description,
        body.acceptance_criteria,
        body.priority,
    )


@router.post("/projects/{project_id}/requirements", status_code=201)
def add_requirement(
    project_id: str,
    body: RequirementInput,
    request: Request,
    user: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    limit(request, db, user)
    lock_owner(db, user)
    project = owned(db, user, project_id)
    request_id = str(body.request_id)
    existing = db.query(BuilderRequirementRevision).filter_by(
        project_id=project.id, request_id=request_id
    ).first()
    if existing:
        if not requirement_payload_matches(existing, body):
            raise HTTPException(409, "Request already belongs to a different requirement revision.")
        return requirement_data(existing)

    current_mvp = require_current_mvp_brief(db, project.id)
    validate_requirement_must_have(current_mvp, body.source_must_have)
    if db.query(BuilderRequirementRevision).filter_by(project_id=project.id).count() >= 100:
        raise HTTPException(409, "Requirement revision limit reached.")
    row = BuilderRequirementRevision(
        project_id=project.id,
        mvp_brief_revision_id=current_mvp.id,
        requirement_key="REQ-" + uuid4().hex[:12].upper(),
        request_id=request_id,
        source_must_have=body.source_must_have,
        title=body.title,
        description=body.description,
        acceptance_criteria_json=json.dumps(body.acceptance_criteria, ensure_ascii=False),
        priority=body.priority,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return requirement_data(row)


@router.post("/projects/{project_id}/requirements/{requirement_key}/revisions", status_code=201)
def revise_requirement(
    project_id: str,
    requirement_key: str,
    body: RequirementInput,
    request: Request,
    user: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    limit(request, db, user)
    lock_owner(db, user)
    project = owned(db, user, project_id)
    request_id = str(body.request_id)
    existing = db.query(BuilderRequirementRevision).filter_by(
        project_id=project.id, request_id=request_id
    ).first()
    if existing:
        if existing.requirement_key != requirement_key or not requirement_payload_matches(existing, body):
            raise HTTPException(409, "Request already belongs to a different requirement revision.")
        return requirement_data(existing)

    prior = db.query(BuilderRequirementRevision).filter_by(
        project_id=project.id, requirement_key=requirement_key
    ).first()
    if prior is None:
        raise HTTPException(404, "Requirement not found.")
    current_mvp = require_current_mvp_brief(db, project.id)
    validate_requirement_must_have(current_mvp, body.source_must_have)
    if db.query(BuilderRequirementRevision).filter_by(project_id=project.id).count() >= 100:
        raise HTTPException(409, "Requirement revision limit reached.")
    row = BuilderRequirementRevision(
        project_id=project.id,
        mvp_brief_revision_id=current_mvp.id,
        requirement_key=requirement_key,
        request_id=request_id,
        source_must_have=body.source_must_have,
        title=body.title,
        description=body.description,
        acceptance_criteria_json=json.dumps(body.acceptance_criteria, ensure_ascii=False),
        priority=body.priority,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return requirement_data(row)


def decision_payload_matches(row, body, requirement_ids):
    return (
        row.decision_type,
        row.decision,
        row.rationale,
        json.loads(row.alternatives_json),
        json.loads(row.risks_json),
        sorted(requirement_ids),
    ) == (
        body.decision_type,
        body.decision,
        body.rationale,
        body.alternatives,
        body.risks,
        sorted(body.requirement_revision_ids),
    )


def existing_decision_requirement_ids(db, decision_revision_id, project_id):
    links = db.query(BuilderArchitectureDecisionRequirement).filter_by(
        decision_revision_id=decision_revision_id
    ).all()
    requirement_ids = {item.requirement_revision_id for item in links}
    owned_ids = {
        item.id
        for item in db.query(BuilderRequirementRevision).filter(
            BuilderRequirementRevision.id.in_(requirement_ids or [""]),
            BuilderRequirementRevision.project_id == project_id,
        ).all()
    }
    return [
        item.requirement_revision_id
        for item in links
        if item.requirement_revision_id in owned_ids
    ]


def create_decision_revision(db, project, current_mvp, decision_key, request_id, body):
    requirements = validate_current_requirement_ids(
        db,
        project.id,
        current_mvp.id,
        body.requirement_revision_ids,
    )
    row = BuilderArchitectureDecisionRevision(
        project_id=project.id,
        mvp_brief_revision_id=current_mvp.id,
        decision_key=decision_key,
        request_id=request_id,
        decision_type=body.decision_type,
        decision=body.decision,
        rationale=body.rationale,
        alternatives_json=json.dumps(body.alternatives, ensure_ascii=False),
        risks_json=json.dumps(body.risks, ensure_ascii=False),
    )
    db.add(row)
    db.flush()
    for requirement in requirements:
        db.add(BuilderArchitectureDecisionRequirement(
            decision_revision_id=row.id,
            requirement_revision_id=requirement.id,
        ))
    db.commit()
    db.refresh(row)
    return architecture_decision_data(row, requirements)


@router.post("/projects/{project_id}/architecture-decisions", status_code=201)
def add_architecture_decision(
    project_id: str,
    body: ArchitectureDecisionInput,
    request: Request,
    user: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    limit(request, db, user)
    lock_owner(db, user)
    project = owned(db, user, project_id)
    request_id = str(body.request_id)
    existing = db.query(BuilderArchitectureDecisionRevision).filter_by(
        project_id=project.id, request_id=request_id
    ).first()
    if existing:
        ids = existing_decision_requirement_ids(db, existing.id, project.id)
        if not decision_payload_matches(existing, body, ids):
            raise HTTPException(409, "Request already belongs to a different architecture decision revision.")
        return architecture_decision_data(
            existing,
            requirement_rows_by_ids(db, project.id, ids),
        )

    current_mvp = require_current_mvp_brief(db, project.id)
    if db.query(BuilderArchitectureDecisionRevision).filter_by(project_id=project.id).count() >= 50:
        raise HTTPException(409, "Architecture decision revision limit reached.")
    return create_decision_revision(
        db,
        project,
        current_mvp,
        "ADR-" + uuid4().hex[:12].upper(),
        request_id,
        body,
    )


@router.post("/projects/{project_id}/architecture-decisions/{decision_key}/revisions", status_code=201)
def revise_architecture_decision(
    project_id: str,
    decision_key: str,
    body: ArchitectureDecisionInput,
    request: Request,
    user: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    limit(request, db, user)
    lock_owner(db, user)
    project = owned(db, user, project_id)
    request_id = str(body.request_id)
    existing = db.query(BuilderArchitectureDecisionRevision).filter_by(
        project_id=project.id, request_id=request_id
    ).first()
    if existing:
        ids = existing_decision_requirement_ids(db, existing.id, project.id)
        if existing.decision_key != decision_key or not decision_payload_matches(existing, body, ids):
            raise HTTPException(409, "Request already belongs to a different architecture decision revision.")
        return architecture_decision_data(
            existing,
            requirement_rows_by_ids(db, project.id, ids),
        )

    prior = db.query(BuilderArchitectureDecisionRevision).filter_by(
        project_id=project.id, decision_key=decision_key
    ).first()
    if prior is None:
        raise HTTPException(404, "Architecture decision not found.")
    current_mvp = require_current_mvp_brief(db, project.id)
    if db.query(BuilderArchitectureDecisionRevision).filter_by(project_id=project.id).count() >= 50:
        raise HTTPException(409, "Architecture decision revision limit reached.")
    return create_decision_revision(
        db,
        project,
        current_mvp,
        decision_key,
        request_id,
        body,
    )


def engineering_artifact_payload_matches(row, body):
    return (
        row.artifact_type,
        row.title,
        row.reference_url,
        row.summary,
        row.task_id,
        row.requirement_revision_id,
    ) == (
        body.artifact_type,
        body.title,
        body.reference_url,
        body.summary,
        body.task_id,
        body.requirement_revision_id,
    )


@router.post("/projects/{project_id}/engineering-artifacts", status_code=201)
def add_engineering_artifact(
    project_id: str,
    body: EngineeringArtifactInput,
    request: Request,
    user: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    limit(request, db, user)
    lock_owner(db, user)
    project = owned(db, user, project_id)
    request_id = str(body.request_id)
    existing = db.query(BuilderEngineeringArtifact).filter_by(
        project_id=project.id, request_id=request_id
    ).first()
    if existing:
        if not engineering_artifact_payload_matches(existing, body):
            raise HTTPException(409, "Request already belongs to different engineering evidence.")
        task_row = (
            db.query(BuilderTask).filter_by(project_id=project.id, id=existing.task_id).first()
            if existing.task_id else None
        )
        requirement_row = (
            db.query(BuilderRequirementRevision).filter_by(
                project_id=project.id, id=existing.requirement_revision_id
            ).first()
            if existing.requirement_revision_id else None
        )
        return engineering_artifact_data(existing, task_row, requirement_row)

    require_current_mvp_brief(db, project.id)
    task_row = None
    if body.task_id:
        task_row = db.query(BuilderTask).filter_by(project_id=project.id, id=body.task_id).first()
        if task_row is None:
            raise HTTPException(422, "Task reference does not belong to this project.")

    requirement_row = None
    if body.requirement_revision_id:
        current_mvp = require_current_mvp_brief(db, project.id)
        requirement_row = validate_current_requirement_ids(
            db, project.id, current_mvp.id, [body.requirement_revision_id]
        )[0]

    if (
        task_row is not None
        and task_row.requirement_revision_id
        and requirement_row is not None
        and task_row.requirement_revision_id != requirement_row.id
    ):
        raise HTTPException(422, "Task and requirement references do not match.")

    if db.query(BuilderEngineeringArtifact).filter_by(project_id=project.id).count() >= 100:
        raise HTTPException(409, "Engineering evidence limit reached.")

    row = BuilderEngineeringArtifact(
        project_id=project.id,
        request_id=request_id,
        artifact_type=body.artifact_type,
        title=body.title,
        reference_url=body.reference_url,
        summary=body.summary,
        task_id=task_row.id if task_row else None,
        requirement_revision_id=requirement_row.id if requirement_row else None,
        verification_state="student_recorded",
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return engineering_artifact_data(row, task_row, requirement_row)


@router.post("/projects/{project_id}/tasks", status_code=201)
def task(
    project_id: str,
    body: TaskInput,
    request: Request,
    user: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    limit(request, db, user)
    lock_owner(db, user)
    row = owned(db, user, project_id)
    if body.concept_id is not None:
        lesson_key(body.concept_id)
    existing = db.query(BuilderTask).filter_by(
        project_id=row.id, request_id=str(body.request_id)
    ).first()
    if existing:
        if (
            existing.title,
            existing.concept_id,
            existing.requirement_revision_id,
        ) != (
            body.title,
            body.concept_id,
            body.requirement_revision_id,
        ):
            raise HTTPException(409, "Request already belongs to a different task.")
        requirement = (
            requirement_rows_by_ids(db, row.id, [existing.requirement_revision_id])[0]
            if existing.requirement_revision_id else None
        )
        return task_data(existing, requirement)

    requirement = None
    if body.requirement_revision_id:
        current_mvp = require_current_mvp_brief(db, row.id)
        requirements = validate_current_requirement_ids(
            db,
            row.id,
            current_mvp.id,
            [body.requirement_revision_id],
        )
        requirement = requirements[0]
    if db.query(BuilderTask).filter_by(project_id=row.id).count() >= 100:
        raise HTTPException(409, "Task limit reached.")
    item = BuilderTask(
        project_id=row.id,
        request_id=str(body.request_id),
        title=body.title,
        concept_id=body.concept_id,
        requirement_revision_id=body.requirement_revision_id,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return task_data(item, requirement)


@router.patch("/projects/{project_id}/tasks/{task_id}")
def update(
    project_id: str,
    task_id: str,
    body: TaskUpdate,
    request: Request,
    user: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    limit(request, db, user)
    lock_owner(db, user)
    row = owned(db, user, project_id)
    item = db.query(BuilderTask).filter_by(project_id=row.id, id=task_id).first()
    if not item:
        raise HTTPException(404, "Task not found.")
    item.completed = body.completed
    db.commit()
    requirement = (
        requirement_rows_by_ids(db, row.id, [item.requirement_revision_id])[0]
        if item.requirement_revision_id else None
    )
    return task_data(item, requirement)
