"""Owner-private Skill Passport aggregation from existing PlaceAI evidence sources."""
from __future__ import annotations

from datetime import datetime, timezone
import re

from sqlalchemy.orm import Session

from app import coding_assessment
from app import coding_lab_engine as lab
from app import virtual_company_engine as simulation
from app.lab_models import BuilderProject, BuilderTask, CodingAssessmentAttempt, CodingEvidence
from app.models import StudentProfile, User
from app.virtual_company_models import VirtualCompanySession


VERSION = "placeai-skill-passport-1"

EVIDENCE_CLASSES = [
    {
        "id": "independently_assessed",
        "label": "Independently assessed",
        "meaning": "Passed a specific versioned PlaceAI assessment.",
        "verification": "versioned_placeai_assessment",
    },
    {
        "id": "simulated_workplace",
        "label": "Simulated workplace application",
        "meaning": "Completed a versioned PlaceAI simulated workplace scenario.",
        "verification": "placeai_simulated_application",
    },
    {
        "id": "practice_observed",
        "label": "Practice observed",
        "meaning": "Completed a server-checked PlaceAI practice challenge.",
        "verification": "server_observed_practice",
    },
    {
        "id": "project_contribution",
        "label": "Project contribution",
        "meaning": "Recorded completion of a task in the student's private Builder project.",
        "verification": "student_recorded_contribution",
    },
    {
        "id": "self_reported",
        "label": "Self-reported",
        "meaning": "Skill listed by the student on their profile.",
        "verification": "none",
    },
]

CLASS_ORDER = {item["id"]: index for index, item in enumerate(EVIDENCE_CLASSES)}
SCENARIO_CONCEPTS = {
    simulation.SCENARIO_ID: {"python.variables.v1"},
}


def iso(value) -> str | None:
    if value is None:
        return None
    return value.isoformat() + ("Z" if value.tzinfo is None else "")


def concept_title(concept_id: str) -> str:
    try:
        return lab.public_lesson(concept_id)["title"]
    except (KeyError, lab.LabError):
        return concept_id


def _self_reported(profile: StudentProfile | None) -> list[dict]:
    if not profile:
        return []
    seen, items = set(), []
    for raw in (profile.skills or []):
        label = " ".join(str(raw or "").split())
        key = label.casefold()
        if not label or key in seen:
            continue
        seen.add(key)
        items.append({
            "evidence_class": "self_reported",
            "title": label,
            "claim": f"{label} is listed on the student's PlaceAI profile.",
            "source": {"type": "student_profile"},
            "limitations": ["Self-reported only; PlaceAI has not verified this skill from this record."],
        })
    return items


def _practice(db: Session, user: User) -> list[dict]:
    rows = db.query(CodingEvidence).filter(
        CodingEvidence.user_id == user.id,
        CodingEvidence.kind == "challenge",
        CodingEvidence.correct.is_(True),
    ).order_by(CodingEvidence.created_at, CodingEvidence.id).all()
    grouped: dict[str, dict] = {}
    seen = set()
    for row in rows:
        signature = (row.lesson_id, row.payload_digest)
        if signature in seen:
            continue
        seen.add(signature)
        entry = grouped.setdefault(row.lesson_id, {
            "count": 0,
            "first": row.created_at,
            "last": row.created_at,
        })
        entry["count"] += 1
        entry["last"] = row.created_at
    items = []
    for concept_id, data in sorted(grouped.items()):
        available = concept_id in lab.LESSONS
        source = {
            "type": "coding_lab_challenge",
            "concept_id": concept_id,
            "unique_successful_submissions": data["count"],
            "first_observed_at": iso(data["first"]),
            "last_observed_at": iso(data["last"]),
            "source_status": "available" if available else "unavailable",
        }
        if available:
            claim = f"Completed server-checked PlaceAI practice for {concept_title(concept_id)}."
            limitations = [
                "This is assisted practice evidence, not an independent assessment or broad skill mastery."
            ]
        else:
            claim = (
                "A historical successful PlaceAI practice record exists, but its "
                "lesson definition is unavailable."
            )
            limitations = [
                "PlaceAI cannot safely reconstruct the unavailable historical practice context.",
                "This record must not be treated as current practice evidence or broad skill mastery.",
            ]
        items.append({
            "evidence_class": "practice_observed",
            "title": concept_title(concept_id),
            "claim": claim,
            "source": source,
            "limitations": limitations,
        })
    return items


def _assessments(db: Session, user: User) -> list[dict]:
    rows = db.query(CodingAssessmentAttempt).filter_by(
        user_id=user.id,
        state="submitted",
        passed=True,
    ).order_by(CodingAssessmentAttempt.submitted_at, CodingAssessmentAttempt.id).all()
    latest: dict[tuple[str, str, str, str], CodingAssessmentAttempt] = {}
    for row in rows:
        key = (row.concept_id, row.assessment_id, row.assessment_version, row.evaluator_version)
        latest[key] = row
    items = []
    for key, row in sorted(latest.items(), key=lambda pair: pair[0]):
        title = concept_title(row.concept_id)
        source = {
            "type": "coding_lab_assessment",
            "source_id": row.id,
            "concept_id": row.concept_id,
            "assessment_id": row.assessment_id,
            "assessment_version": row.assessment_version,
            "evaluator_version": row.evaluator_version,
            "submission_digest": row.submission_digest,
            "submitted_at": iso(row.submitted_at),
        }
        try:
            spec = coding_assessment.definition(row.concept_id, row.assessment_version)
        except KeyError:
            source["source_status"] = "unavailable"
            items.append({
                "evidence_class": "independently_assessed",
                "title": title,
                "claim": (
                    "A historical passed PlaceAI assessment record exists, but its "
                    "versioned assessment definition is unavailable."
                ),
                "source": source,
                "limitations": [
                    "PlaceAI cannot safely reconstruct the unavailable historical assessment context.",
                    "This record must not be treated as current independent competency evidence or broad skill mastery.",
                ],
            })
            continue
        if (
            spec["assessment_id"] != row.assessment_id
            or spec["evaluator_version"] != row.evaluator_version
        ):
            source["source_status"] = "provenance_mismatch"
            items.append({
                "evidence_class": "independently_assessed",
                "title": title,
                "claim": (
                    "A historical passed PlaceAI assessment record exists, but its "
                    "stored provenance does not match the registered assessment definition."
                ),
                "source": source,
                "limitations": [
                    "PlaceAI detected an assessment provenance mismatch and will not upgrade this record into current verified evidence.",
                    "This record must not be treated as broad skill mastery.",
                ],
            })
            continue
        source["source_status"] = "available"
        items.append({
            "evidence_class": "independently_assessed",
            "title": title,
            "claim": (
                f"Passed PlaceAI assessment {row.assessment_id} version {row.assessment_version} "
                f"for {title}."
            ),
            "source": source,
            "limitations": [
                "This verifies this specific PlaceAI assessment, not broad Python mastery.",
                "The PlaceAI assessment interface disabled PlaceAI hints/reference solutions; external tool use is not claimed to be prevented.",
            ],
        })
    return items


def _simulations(db: Session, user: User) -> list[dict]:
    rows = db.query(VirtualCompanySession).filter_by(
        user_id=user.id,
        state="completed",
    ).order_by(VirtualCompanySession.completed_at, VirtualCompanySession.id).all()
    items = []
    for row in rows:
        try:
            spec = simulation.definition(row.scenario_id, row.scenario_version)
        except simulation.ScenarioError:
            items.append({
                "evidence_class": "simulated_workplace",
                "title": row.scenario_id,
                "claim": "A historical PlaceAI simulation completion exists, but its scenario definition is unavailable.",
                "source": {
                    "type": "virtual_company_session",
                    "source_id": row.id,
                    "scenario_id": row.scenario_id,
                    "scenario_version": row.scenario_version,
                    "source_status": "unavailable",
                    "completed_at": iso(row.completed_at),
                },
                "limitations": [
                    "PlaceAI cannot safely reconstruct unavailable historical scenario context.",
                    "This record is not employment history.",
                ],
            })
            continue
        items.append({
            "evidence_class": "simulated_workplace",
            "title": f"{spec['role']} · {spec['ticket_id']}",
            "claim": (
                f"Completed the {spec['ticket_id']} task in the simulated {spec['company']} "
                f"{spec['project']} workplace scenario."
            ),
            "source": {
                "type": "virtual_company_session",
                "source_id": row.id,
                "scenario_id": row.scenario_id,
                "scenario_version": row.scenario_version,
                "evaluator_version": spec["evaluator_version"],
                "ticket_id": spec["ticket_id"],
                "initial_patch_digest": row.initial_submission_digest,
                "final_patch_digest": row.final_submission_digest,
                "completed_at": iso(row.completed_at),
                "source_status": "available",
            },
            "limitations": [
                "This is PlaceAI simulated workplace evidence, not employment history or employer validation."
            ],
        })
    return items


def _builder(db: Session, user: User) -> list[dict]:
    rows = db.query(BuilderTask, BuilderProject).join(
        BuilderProject,
        BuilderTask.project_id == BuilderProject.id,
    ).filter(
        BuilderProject.owner_id == user.id,
        BuilderTask.completed.is_(True),
    ).order_by(BuilderTask.created_at, BuilderTask.id).all()
    return [{
        "evidence_class": "project_contribution",
        "title": task.title,
        "claim": f"Recorded completion of '{task.title}' in private project '{project.title}'.",
        "source": {
            "type": "builder_task",
            "source_id": task.id,
            "project_id": project.id,
            "project_title": project.title,
            "concept_id": task.concept_id,
            "concept_title": concept_title(task.concept_id) if task.concept_id else None,
            "task_created_at": iso(task.created_at),
        },
        "limitations": [
            "This is a student-owned project contribution record, not independent skill verification or employment.",
            "The current Builder schema records task creation time, not a distinct completion timestamp."
        ],
    } for task, project in rows]


def _recommendations(items: list[dict]) -> list[dict]:
    practice = {
        item["source"]["concept_id"]
        for item in items
        if item["evidence_class"] == "practice_observed"
        and item["source"].get("source_status", "available") == "available"
    }
    assessed = {
        item["source"]["concept_id"]
        for item in items
        if item["evidence_class"] == "independently_assessed"
        and item["source"].get("source_status") == "available"
    }
    simulations = {
        item["source"]["scenario_id"]
        for item in items
        if item["evidence_class"] == "simulated_workplace"
        and item["source"].get("source_status") == "available"
    }
    self_reported = {
        item["title"].casefold()
        for item in items
        if item["evidence_class"] == "self_reported"
    }
    recommendations = []

    if "python" in self_reported and "python.variables.v1" not in practice:
        recommendations.append({
            "type": "practice",
            "title": "Turn your Python profile claim into observed practice",
            "description": "Start the supported Variables and expressions Coding Lab challenge.",
            "target_view": "coding-lab",
            "concept_id": "python.variables.v1",
        })

    for concept_id in sorted(practice - assessed):
        if concept_id in coding_assessment.ASSESSMENTS:
            recommendations.append({
                "type": "independent_assessment",
                "title": f"Verify {concept_title(concept_id)} independently",
                "description": "A PlaceAI independent assessment exists for this practiced concept.",
                "target_view": "coding-lab",
                "concept_id": concept_id,
            })

    for scenario_id, concepts in SCENARIO_CONCEPTS.items():
        if assessed.intersection(concepts) and scenario_id not in simulations:
            recommendations.append({
                "type": "simulated_application",
                "title": "Apply verified evidence in a simulated engineering task",
                "description": (
                    "An available Virtual Company scenario is explicitly mapped to evidence you have already passed."
                ),
                "target_view": "virtual-company",
                "scenario_id": scenario_id,
            })

    if not recommendations:
        recommendations.append({
            "type": "none",
            "title": "No stronger PlaceAI evidence step is currently available",
            "description": (
                "Your passport only recommends stronger evidence paths that PlaceAI currently implements and can verify."
            ),
            "target_view": None,
        })
    return recommendations[:3]


def interview_evidence_context(db: Session, user: User, limit: int = 3) -> list[dict]:
    """Return a small interview-safe view of currently supportable private evidence.

    This is context for questioning only. It intentionally excludes source IDs,
    digests, raw code, documents, degraded history and any universal score.
    """
    limit = max(0, min(int(limit), 6))
    if limit == 0:
        return []

    candidates = [
        *_assessments(db, user),
        *_simulations(db, user),
        *_builder(db, user),
    ]
    context: list[dict] = []
    for item in candidates:
        source = item.get("source") or {}
        if source.get("source_status", "available") != "available":
            continue
        evidence_class = item.get("evidence_class")
        if evidence_class == "independently_assessed":
            context.append({
                "evidence_class": evidence_class,
                "title": item["title"],
                "assessment_version": source.get("assessment_version"),
                "verification": "specific_placeai_assessment",
                "limitation": "One specific PlaceAI assessment; not broad skill mastery.",
            })
        elif evidence_class == "simulated_workplace":
            context.append({
                "evidence_class": evidence_class,
                "title": item["title"],
                "ticket_id": source.get("ticket_id"),
                "scenario_version": source.get("scenario_version"),
                "verification": "placeai_simulation",
                "limitation": "Simulated workplace evidence; not employment history.",
            })
        elif evidence_class == "project_contribution":
            context.append({
                "evidence_class": evidence_class,
                "title": item["title"],
                "project_title": source.get("project_title"),
                "concept_title": source.get("concept_title"),
                "verification": "student_recorded_contribution",
                "limitation": "Student-recorded Builder contribution; not independent skill verification.",
            })
        if len(context) >= limit:
            break
    return context



_RESUME_TAG_STOPWORDS = {
    "and", "the", "with", "for", "from", "skill", "skills", "experience",
    "knowledge", "project", "projects", "software", "engineering", "engineer",
    "development", "developer", "role", "work", "working", "using", "use",
}


def _resume_terms(value: str | None) -> set[str]:
    return {
        token
        for token in re.findall(r"[a-z0-9+#]+", str(value or "").casefold())
        if len(token) >= 2 and token not in _RESUME_TAG_STOPWORDS
    }


def _concept_resume_tags(concept_id: str | None) -> set[str]:
    """Return only explicit, deterministic tags supported by the concept identity."""
    if not concept_id:
        return set()
    concept_id = str(concept_id).strip().casefold()
    tags = _resume_terms(concept_title(concept_id))
    if concept_id.startswith("python."):
        tags.add("python")
    return tags


def _resume_alignment_records(db: Session, user: User) -> list[dict]:
    records: list[dict] = []

    for item in _assessments(db, user):
        source = item.get("source") or {}
        if source.get("source_status") != "available":
            continue
        tags = _concept_resume_tags(source.get("concept_id"))
        if not tags:
            continue
        records.append({
            "evidence_class": "independently_assessed",
            "title": item["title"],
            "verification": "specific_placeai_assessment",
            "limitation": "Specific PlaceAI assessment evidence; not broad skill mastery.",
            "tags": tags,
        })

    for item in _simulations(db, user):
        source = item.get("source") or {}
        if source.get("source_status") != "available":
            continue
        tags: set[str] = set()
        for concept_id in SCENARIO_CONCEPTS.get(source.get("scenario_id"), set()):
            tags.update(_concept_resume_tags(concept_id))
        if not tags:
            continue
        records.append({
            "evidence_class": "simulated_workplace",
            "title": item["title"],
            "ticket_id": source.get("ticket_id"),
            "verification": "placeai_simulation",
            "limitation": "Simulated workplace evidence; not employment history or employer validation.",
            "tags": tags,
        })

    for item in _builder(db, user):
        source = item.get("source") or {}
        tags = _concept_resume_tags(source.get("concept_id"))
        if not tags:
            continue
        records.append({
            "evidence_class": "project_contribution",
            "title": item["title"],
            "project_title": source.get("project_title"),
            "verification": "student_recorded_contribution",
            "limitation": "Student-recorded Builder contribution; not independent skill verification.",
            "tags": tags,
        })

    return records


def roadmap_evidence_snapshot(db: Session, user: User, limit: int = 12) -> dict:
    """Return a bounded, non-scoring evidence snapshot for Career Roadmap starting-point context."""
    limit = max(0, min(int(limit), 20))
    records: list[dict] = []

    def add_record(*, evidence_class: str, title: str, verification: str, limitation: str, tags: set[str]) -> None:
        if not tags or len(records) >= limit:
            return
        records.append({
            "evidence_class": evidence_class,
            "title": title,
            "verification": verification,
            "limitation": limitation,
            "skill_tags": sorted(tags),
        })

    for item in _assessments(db, user):
        source = item.get("source") or {}
        if source.get("source_status") != "available":
            continue
        add_record(
            evidence_class="independently_assessed",
            title=item["title"],
            verification="specific_placeai_assessment",
            limitation="Specific PlaceAI assessment evidence; not broad skill mastery.",
            tags=_concept_resume_tags(source.get("concept_id")),
        )

    for item in _simulations(db, user):
        source = item.get("source") or {}
        if source.get("source_status") != "available":
            continue
        tags: set[str] = set()
        for concept_id in SCENARIO_CONCEPTS.get(source.get("scenario_id"), set()):
            tags.update(_concept_resume_tags(concept_id))
        add_record(
            evidence_class="simulated_workplace",
            title=item["title"],
            verification="placeai_simulation",
            limitation="Simulated workplace evidence; not employment history or employer validation.",
            tags=tags,
        )

    for item in _practice(db, user):
        source = item.get("source") or {}
        if source.get("source_status") != "available":
            continue
        add_record(
            evidence_class="practice_observed",
            title=item["title"],
            verification="server_observed_practice",
            limitation="Assisted server-observed practice; not an independent assessment or broad mastery.",
            tags=_concept_resume_tags(source.get("concept_id")),
        )

    for item in _builder(db, user):
        source = item.get("source") or {}
        add_record(
            evidence_class="project_contribution",
            title=item["title"],
            verification="student_recorded_contribution",
            limitation="Student-recorded Builder contribution; not independent skill verification.",
            tags=_concept_resume_tags(source.get("concept_id")),
        )

    counts = {
        "independently_assessed": 0,
        "simulated_workplace": 0,
        "practice_observed": 0,
        "project_contribution": 0,
    }
    skill_tags: set[str] = set()
    for record in records:
        counts[record["evidence_class"]] += 1
        skill_tags.update(record["skill_tags"])

    return {
        "version": "placeai-roadmap-evidence-1",
        "supportable_record_count": len(records),
        "counts": counts,
        "skill_tags": sorted(skill_tags),
        "items": records,
        "note": (
            "This snapshot is separate from self-reported current skills. Related PlaceAI evidence does not "
            "create a mastery, employability or hiring-readiness score, and lack of PlaceAI evidence does not "
            "mean the student lacks a skill."
        ),
    }


def resume_evidence_alignment(
    db: Session,
    user: User,
    requirements: list[dict] | None,
    *,
    target_role: str | None = None,
) -> dict:
    """Map selected resume requirements to related private PlaceAI evidence.

    The result is deliberately categorical and separate from document/ATS scoring.
    """
    records = _resume_alignment_records(db, user)
    rows = []
    for raw in requirements or []:
        label = " ".join(str((raw or {}).get("label") or "").split())[:100]
        if len(label) < 2:
            continue
        priority = "preferred" if (raw or {}).get("priority") == "preferred" else "required"
        requirement_terms = _resume_terms(label)
        matched = []
        for record in records:
            matched_terms = sorted(requirement_terms & record["tags"])
            if not matched_terms:
                continue
            safe = {
                key: value
                for key, value in record.items()
                if key != "tags" and value is not None
            }
            safe["matched_terms"] = matched_terms
            matched.append(safe)

        matched.sort(
            key=lambda item: (
                0 if item["evidence_class"] == "independently_assessed"
                else 1 if item["evidence_class"] == "simulated_workplace"
                else 2,
                item["title"].casefold(),
            )
        )
        has_stronger = any(
            item["evidence_class"] in {"independently_assessed", "simulated_workplace"}
            for item in matched
        )
        has_project = any(item["evidence_class"] == "project_contribution" for item in matched)
        status = (
            "independent_or_simulated"
            if has_stronger else
            "student_recorded_project"
            if has_project else
            "no_supportable_placeai_evidence"
        )
        rows.append({
            "label": label,
            "priority": priority,
            "status": status,
            "evidence": matched[:3],
            "note": (
                "Related PlaceAI evidence exists for part of this requirement; it does not prove the full requirement."
                if matched else
                "No currently supportable PlaceAI evidence is mapped to this requirement."
            ),
        })

    return {
        "version": "placeai-resume-passport-alignment-1",
        "target_role": " ".join(str(target_role or "").split())[:160],
        "requirements": rows,
        "stronger_evidence_requirement_count": sum(
            row["status"] == "independent_or_simulated" for row in rows
        ),
        "student_recorded_requirement_count": sum(
            row["status"] == "student_recorded_project" for row in rows
        ),
        "total_requirements": len(rows),
        "ats_score_effect": "none",
        "note": (
            "PlaceAI evidence alignment is separate from ATS/document scoring. "
            "Evidence does not add resume points, prove broad mastery, or create a hiring recommendation."
        ),
    }


def build_passport(db: Session, user: User) -> dict:
    profile = user.student_profile or db.query(StudentProfile).filter_by(user_id=user.id).first()
    items = [
        *_assessments(db, user),
        *_simulations(db, user),
        *_practice(db, user),
        *_builder(db, user),
        *_self_reported(profile),
    ]
    items.sort(key=lambda item: (CLASS_ORDER[item["evidence_class"]], item["title"].casefold()))
    counts = {item["id"]: 0 for item in EVIDENCE_CLASSES}
    record_counts = {item["id"]: 0 for item in EVIDENCE_CLASSES}
    for item in items:
        evidence_class = item["evidence_class"]
        record_counts[evidence_class] += 1
        if item["source"].get("source_status", "available") == "available":
            counts[evidence_class] += 1
    return {
        "version": VERSION,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "student": {
            "name": (profile.full_name if profile else None) or user.username,
            "degree": profile.degree if profile else None,
            "branch": profile.branch if profile else None,
        },
        "evidence_classes": EVIDENCE_CLASSES,
        "counts": counts,
        "record_counts": record_counts,
        "items": items,
        "recommendations": _recommendations(items),
        "limitations": [
            "This private passport is an evidence index, not a mastery, employability or hiring score.",
            "Summary counts include only records whose current source provenance can be supported; historical source warnings remain visible separately.",
            "Self-reported skills and Builder task completion are not verified competencies.",
            "Simulated workplace records are not employment history.",
            "Public sharing, QR credentials and employer/government recognition are not enabled in this slice.",
        ],
        "public_sharing": False,
    }



ROLEFIT_CONCEPT_TAGS = {
    "python.variables.v1": {"python variables"},
    "python.loops.v1": {"python loops"},
    "python.conditions.v1": {"python conditions"},
    "python.functions.v1": {"python functions"},
}


def rolefit_evidence_snapshot(db: Session, user: User) -> dict:
    """Return a recruiter-safe, supportable evidence snapshot for RoleFit.

    Authorization is deliberately handled by the RoleFit recruiter API. This
    service function strips raw source IDs, digests, code and private project
    data and exposes only evidence class, bounded title, explicit skill tags,
    verification meaning and limitation.
    """
    profile = user.student_profile or db.query(StudentProfile).filter_by(user_id=user.id).first()
    records: list[dict] = []

    def add(
        *,
        evidence_class: str,
        title: str,
        tags: set[str] | list[str],
        verification: str,
        limitation: str,
    ) -> None:
        cleaned = sorted({" ".join(str(tag or "").split()) for tag in tags if str(tag or "").strip()})
        if not cleaned:
            return
        records.append({
            "evidence_class": evidence_class,
            "title": " ".join(str(title or "").split())[:200],
            "skill_tags": cleaned,
            "verification": verification,
            "limitation": limitation,
        })

    for item in _assessments(db, user):
        source = item.get("source") or {}
        if source.get("source_status") != "available":
            continue
        add(
            evidence_class="independently_assessed",
            title=item["title"],
            tags=ROLEFIT_CONCEPT_TAGS.get(source.get("concept_id"), set()),
            verification="specific_placeai_assessment",
            limitation="Specific versioned PlaceAI assessment evidence; not broad skill mastery.",
        )

    for item in _simulations(db, user):
        source = item.get("source") or {}
        if source.get("source_status") != "available":
            continue
        tags: set[str] = set()
        for concept_id in SCENARIO_CONCEPTS.get(source.get("scenario_id"), set()):
            tags.update(ROLEFIT_CONCEPT_TAGS.get(concept_id, set()))
        add(
            evidence_class="simulated_workplace",
            title=item["title"],
            tags=tags,
            verification="placeai_simulation",
            limitation="PlaceAI simulated workplace evidence; not employment history or employer validation.",
        )

    for item in _practice(db, user):
        source = item.get("source") or {}
        if source.get("source_status", "available") != "available":
            continue
        add(
            evidence_class="practice_observed",
            title=item["title"],
            tags=ROLEFIT_CONCEPT_TAGS.get(source.get("concept_id"), set()),
            verification="server_observed_practice",
            limitation="Assisted server-observed PlaceAI practice; not an independent assessment.",
        )

    for item in _builder(db, user):
        source = item.get("source") or {}
        concept_id = source.get("concept_id")
        if not concept_id or concept_id not in lab.LESSONS:
            continue
        add(
            evidence_class="project_contribution",
            title="Student-recorded concept task",
            tags=ROLEFIT_CONCEPT_TAGS.get(concept_id, set()),
            verification="student_recorded_contribution",
            limitation="Student-recorded Builder contribution; not independent skill verification or employment.",
        )

    for item in _self_reported(profile):
        add(
            evidence_class="self_reported",
            title=item["title"],
            tags=[item["title"]],
            verification="none",
            limitation="Self-reported profile skill; PlaceAI has not independently verified this claim.",
        )

    records.sort(key=lambda item: (
        CLASS_ORDER.get(item["evidence_class"], 99),
        item["title"].casefold(),
    ))
    return {
        "version": "placeai-rolefit-evidence-1",
        "items": records,
        "note": (
            "This recruiter-safe snapshot contains only supportable, bounded evidence. "
            "Missing PlaceAI evidence does not mean the student lacks a skill."
        ),
    }
