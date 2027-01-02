"""Durable, snapshot-based candidate ranking task handler."""
from __future__ import annotations

import json
import logging

from fastapi import HTTPException
from sqlalchemy.orm import joinedload

from app import processing_queue, resume_evidence
from app.ai_provider import call_ai_text, current_ai_model, current_ai_provider
from app.models import (
    Application,
    ApplicationStatus,
    CandidateRankingResult,
    CandidateRankingRun,
    Job,
    ProcessingJob,
    StudentProfile,
    utcnow,
)
from app.processing_worker import ProcessingTaskError, register_handler
from app.partnership_hiring import agreement_recorded
from app.partnership_screening import SUPPORTED_EVIDENCE_VERSIONS, VERSION as SCREENING_VERSION, ScreeningRubric, score_resume
from app.routers.ai import _build_candidate_ranking_prompt, _parse_candidate_ranking_response
from app.storage import read_file_bytes

LOGGER = logging.getLogger("placeai.ranking")


def _record_run_failure(db, run_id: str, error: ProcessingTaskError) -> None:
    """Keep recruiter-visible run state aligned with the durable task's retry state."""
    lease = db.info.get("processing_lease")
    if not lease:
        return
    try:
        db.rollback()
        run = (
            db.query(CandidateRankingRun)
            .filter(CandidateRankingRun.id == run_id)
            .with_for_update()
            .one_or_none()
        )
        queue_job = (
            db.query(ProcessingJob)
            .filter(ProcessingJob.id == lease[0])
            .one_or_none()
        )
        if run is None or queue_job is None or run.status in ("completed", "failed", "cancelled"):
            return

        # Refuse to update run state from an expired or superseded worker.
        processing_queue.assert_lease(db)
        now = utcnow()
        terminal = not error.retryable or queue_job.attempts >= queue_job.max_attempts
        run.status = "failed" if terminal else "retrying"
        run.error_code = error.code
        run.completed_at = now if terminal else None
        run.updated_at = now
        db.commit()
    except Exception as persistence_error:
        db.rollback()
        LOGGER.warning(
            "Candidate ranking failure state unavailable error_type=%s",
            type(persistence_error).__name__,
        )


def _score_partnership_batch(db, applications: list[Application], rubric: ScreeningRubric, evidence_version: str) -> list:
    results = []
    for application in applications:
        resume = application.student.resume if application.student else None
        lines = []
        availability = "missing"
        if resume:
            raw = read_file_bytes(db, resume.filepath)
            availability = "unreadable"
            if raw:
                try:
                    lines, _ = resume_evidence.extract_lines(raw)
                    availability = "readable"
                except HTTPException:
                    pass
        report = score_resume(rubric, lines, availability=availability, evidence_version=evidence_version)
        results.append((application.id, report["score"], json.dumps(report, separators=(",", ":"))))
    return results


def handle_candidate_ranking_batch(db, resource_id: str | None, payload: dict) -> None:
    if not isinstance(resource_id, str) or not resource_id:
        raise ProcessingTaskError("RANKING_RUN_REFERENCE_INVALID", retryable=False)
    run = db.get(CandidateRankingRun, resource_id)
    if run is None:
        raise ProcessingTaskError("RANKING_RUN_NOT_FOUND", retryable=False)
    if run.status in ("completed", "failed", "cancelled"):
        return

    try:
        offset = payload.get("offset")
        batch_size = payload.get("batch_size")
        if (
            not isinstance(offset, int)
            or isinstance(offset, bool)
            or not isinstance(batch_size, int)
            or isinstance(batch_size, bool)
            or batch_size != run.batch_size
            or offset < 0
        ):
            raise ProcessingTaskError("RANKING_BATCH_PAYLOAD_INVALID", retryable=False)
        if offset < run.next_offset:
            return
        if offset != run.next_offset:
            raise ProcessingTaskError("RANKING_BATCH_SEQUENCE_INVALID", retryable=False)

        local_screening = run.prompt_version == SCREENING_VERSION
        rubric = None
        evidence_version = SCREENING_VERSION
        try:
            snapshot = json.loads(run.applicant_snapshot_json)
            if local_screening:
                rubric = ScreeningRubric.model_validate(snapshot["rubric"])
                evidence_version = snapshot.get("evidence_version", SCREENING_VERSION)
                if evidence_version not in SUPPORTED_EVIDENCE_VERSIONS:
                    raise ValueError("Invalid screening evidence version.")
                snapshot = snapshot["applicants"]
        except (TypeError, ValueError, KeyError) as exc:
            raise ProcessingTaskError("RANKING_SNAPSHOT_INVALID", retryable=False) from exc
        if (
            not isinstance(snapshot, list)
            or len(snapshot) != run.total_applicants
            or any(not isinstance(item, str) for item in snapshot)
        ):
            raise ProcessingTaskError("RANKING_SNAPSHOT_INVALID", retryable=False)

        end_offset = min(offset + batch_size, run.total_applicants)
        batch_ids = snapshot[offset:end_offset]
        batch_query = (
            db.query(Application)
            .options(joinedload(Application.student).joinedload(StudentProfile.resume))
            .filter(Application.job_id == run.job_id, Application.id.in_(batch_ids))
        )
        if local_screening:
            batch_query = batch_query.filter(Application.status != ApplicationStatus.withdrawn)
        rows = batch_query.all() if batch_ids else []
        by_id = {row.id: row for row in rows}
        applications = [by_id[item] for item in batch_ids if item in by_id]
        normalized = []
        application_ids_by_ref = {}
        if applications:
            job = db.query(Job).filter(Job.id == run.job_id).one_or_none()
            if job is None:
                raise ProcessingTaskError("RANKING_JOB_NOT_FOUND", retryable=False)
            if local_screening:
                if not job.partnership_hiring or not agreement_recorded(job.recruiter):
                    raise ProcessingTaskError("PARTNERSHIP_SCREENING_UNAVAILABLE", retryable=False)
                normalized = _score_partnership_batch(db, applications, rubric, evidence_version)
                application_ids_by_ref = {application.id: application.id for application in applications}
            elif job.partnership_hiring:
                raise ProcessingTaskError("PARTNERSHIP_SCREENING_ADMIN_REQUIRED", retryable=False)
        if applications and not local_screening:
            application_by_ref, prompt = _build_candidate_ranking_prompt(job, applications)
            if not application_by_ref or not prompt:
                raise ProcessingTaskError("RANKING_CANDIDATE_EVIDENCE_UNAVAILABLE", retryable=False)
            application_ids_by_ref = {ref: application.id for ref, application in application_by_ref.items()}
            # Keep the snapshot references and prompt in memory while the provider runs.
            db.rollback()
            try:
                raw = call_ai_text(
                    prompt,
                    max_output_tokens=6000,
                    timeout_seconds=45,
                    retry_count_per_provider=1,
                )
                normalized = _parse_candidate_ranking_response(raw, application_ids_by_ref)
            except (HTTPException, ValueError, TypeError) as exc:
                LOGGER.warning("Candidate ranking provider response invalid error_type=%s", type(exc).__name__)
                raise ProcessingTaskError("AI_RANKING_PROVIDER_UNAVAILABLE", retryable=True) from exc
            except Exception as exc:
                LOGGER.warning("Candidate ranking provider failed error_type=%s", type(exc).__name__)
                raise ProcessingTaskError("AI_RANKING_PROVIDER_UNAVAILABLE", retryable=True) from exc

        run = (
            db.query(CandidateRankingRun)
            .filter(CandidateRankingRun.id == resource_id)
            .populate_existing()
            .with_for_update()
            .one_or_none()
        )
        if not run or run.status in ("completed", "failed", "cancelled") or run.next_offset > offset:
            return
        if run.next_offset != offset:
            raise ProcessingTaskError("RANKING_BATCH_SEQUENCE_INVALID", retryable=False)
        processing_queue.assert_lease(db)

        positions = {application_id: offset + index for index, application_id in enumerate(batch_ids)}
        still_present_query = db.query(Application.id).filter(Application.job_id == run.job_id, Application.id.in_(batch_ids))
        if local_screening:
            still_present_query = still_present_query.filter(Application.status != ApplicationStatus.withdrawn)
        still_present = {row.id for row in still_present_query} if normalized else set()
        results = [
            CandidateRankingResult(
                run_id=run.id,
                application_id=application_ids_by_ref[ref],
                snapshot_position=positions[application_ids_by_ref[ref]],
                score=score if score is not None else 0,
                reasoning=reasoning,
            )
            for ref, score, reasoning in normalized
            if application_ids_by_ref[ref] in still_present
        ]
        db.add_all(results)

        now = utcnow()
        run.status = "running"
        run.started_at = run.started_at or now
        run.processed_applicants = end_offset
        run.scored_applicants += sum(score is not None and application_ids_by_ref[ref] in still_present for ref, score, _ in normalized)
        run.next_offset = end_offset
        if not local_screening:
            run.provider_name = current_ai_provider() or run.provider_name
            run.model_name = current_ai_model() or run.model_name
        run.error_code = None
        run.updated_at = now

        if end_offset < run.total_applicants:
            next_task = processing_queue.enqueue(
                db,
                task_type="candidate_ranking_batch",
                idempotency_key=f"{run.id}:{end_offset}",
                resource_id=run.id,
                owner_user_id=run.requested_by_user_id,
                payload={"offset": end_offset, "batch_size": run.batch_size},
            )
            run.processing_job_id = next_task.id
        else:
            # Only invalidate previous scores for applicants in this run's immutable
            # snapshot. Applicants who joined after the snapshot must keep their state.
            if snapshot and not local_screening:
                db.query(Application).filter(
                    Application.job_id == run.job_id,
                    Application.id.in_(snapshot),
                ).update(
                    {
                        Application.ai_match_score: None,
                        Application.ai_match_reasoning: None,
                    },
                    synchronize_session=False,
                )
                db.flush()
                result_rows = db.query(CandidateRankingResult).filter(CandidateRankingResult.run_id == run.id).all()
                db.bulk_update_mappings(
                    Application,
                    [
                        {"id": row.application_id, "ai_match_score": row.score, "ai_match_reasoning": row.reasoning}
                        for row in result_rows
                    ],
                )
            run.status = "completed"
            run.completed_at = now
            run.processing_job_id = db.info.get("processing_lease", (None, None))[0]

        db.commit()
    except ProcessingTaskError as error:
        _record_run_failure(db, resource_id, error)
        raise
    except Exception:
        _record_run_failure(
            db,
            resource_id,
            ProcessingTaskError("RANKING_WORKER_ERROR", retryable=True),
        )
        raise


def register_candidate_ranking_handler() -> None:
    register_handler("candidate_ranking_batch", handle_candidate_ranking_batch)
