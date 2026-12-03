"""Shared topic-only video lessons; private enrollments and viewing/practice progress."""
from __future__ import annotations

import json
import hashlib
import unicodedata
from datetime import timedelta
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Response, Request
from pydantic import Field
from sqlalchemy import or_, and_
from sqlalchemy.orm import Session, defer
from sqlalchemy.orm.attributes import flag_modified

from app import lesson_readiness
from app.array_readiness_models import InstitutionLessonReadiness, LessonReadiness
from app.ai_rate_limit import student_ai_guard
from app.database import get_db
from app.dependencies import require_student
from app.learning_content import ContentModel
from app.learning_video_content import VideoRequest
from app.learning_video_media import captions
from app.learning_video_worker import DAILY_LESSON_ADMISSION, MAX_ATTEMPTS
from app.media_delivery import private_media_response
from app.models import (User, VideoCourse, VideoLesson, VideoProgress, VideoEnrollment,
                        VideoViewerProgress, utcnow)
from app.routers.learning_hub import generation_available, wake_worker
from app.study_service import day_row, lock_owner, record_activity, record_video_time

router = APIRouter(prefix="/learning-hub/video", tags=["Video Learning"])
PRIVATE = {"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"}


DEMO_COURSE_ID = "4b5ca09b-837d-417e-942e-649b112cd74f"


def demo_course_filter():
    return and_(VideoCourse.id == DEMO_COURSE_ID, VideoCourse.shared_key.is_not(None),
                VideoCourse.state == "ready", VideoCourse.editorial_status == "approved")


def accessible_courses(db, user):
    enrolled = db.query(VideoEnrollment).filter(
        VideoEnrollment.course_id == VideoCourse.id, VideoEnrollment.user_id == user.id).exists()
    return db.query(VideoCourse).filter(or_(
        and_(VideoCourse.shared_key.is_(None), VideoCourse.user_id == user.id),
        and_(VideoCourse.shared_key.is_not(None), enrolled),
        demo_course_filter(),
    ))


def owner_course(db, course_id, user):
    course = accessible_courses(db, user).filter(VideoCourse.id == course_id).first()
    if not course:
        raise HTTPException(404, "Video course not found")
    return course


def owner_lesson(db, course_id, position, user):
    course = owner_course(db, course_id, user)
    publication = course_data(db, course, user)
    if not publication["course_ready"]:
        raise HTTPException(409, "Your full course is still being prepared and checked. Return to the course overview.")
    lesson = db.query(VideoLesson).options(defer(VideoLesson.video_data)).filter_by(
        course_id=course.id, position=position).first()
    if not lesson:
        raise HTTPException(404, "Video lesson not found")
    return lesson


def progress_data(progress):
    return {"position_seconds": progress.position_seconds if progress else 0,
            "watched_seconds": progress.watched_seconds if progress else 0,
            "video_completed": bool(progress and progress.video_completed),
            "practice_completed": bool(progress and progress.practice_completed)}


def course_data(db, course, user):
    progress_model = VideoViewerProgress if course.shared_key else VideoProgress
    rows = db.query(VideoLesson, progress_model).options(defer(VideoLesson.video_data)).outerjoin(
        progress_model, and_(progress_model.lesson_id == VideoLesson.id,
            progress_model.user_id == user.id) if course.shared_key else progress_model.lesson_id == VideoLesson.id).filter(
        VideoLesson.course_id == course.id).all()
    lessons = {row.position: (row, progress) for row, progress in rows}
    plan = json.loads(course.plan_json)
    result = {"id": course.id, "title": course.title, "status": course.state,
              "preparation_notice": "",
              "retry_available": course.state == "failed" and course.attempts < MAX_ATTEMPTS,
              "error_code": course.error_code, "introduction": plan.get("introduction", ""),
              "prerequisites": plan.get("prerequisites", []), "lessons": [],
              "sources": json.loads(course.sources_json), "created_at": course.created_at.isoformat(),
              "requires_full_preparation": True}
    modules, previous, in_module = [], None, 0
    for position, outline in enumerate(plan.get("lessons", [])):
        # Old flat outlines get neutral two-part sections without changing their
        # media, lesson IDs or student history. New plans have authored subtopics.
        title = outline.get("module_title", "").strip()
        key = title.casefold() if title else f"legacy-{position // 2}"
        if key != previous:
            modules.append({"title": title or f"Module {len(modules)+1}",
                            "number": len(modules)+1, "positions": []})
            in_module = 0
        previous = key
        in_module += 1
        modules[-1]["positions"].append(position)
        row, progress = lessons.get(position, (None, None))
        checks = json.loads(row.content_json) if row and row.state == "ready" else {}
        from app.learning_publication import checks_passed
        quality_checked = checks_passed(checks)
        result["lessons"].append({**outline, "position": position,
            "module_title": modules[-1]["title"], "module_number": len(modules),
            "number": f"{len(modules)}.{in_module}",
            "status": row.state if row else "not_started", "duration_seconds": row.duration_seconds if row else 0,
            "quality_checked": quality_checked,
            "editorial_status": row.editorial_status if row else "generating",
            "retry_available": bool(row and row.state == "failed" and row.attempts < MAX_ATTEMPTS),
            "error_code": row.error_code if row else None,
            "available_at": row.available_at.isoformat() + "Z" if row else None,
            **progress_data(progress)})
    result["videos_completed"] = sum(item["video_completed"] for item in result["lessons"])
    result["practice_completed"] = sum(item["practice_completed"] for item in result["lessons"])
    result["modules"] = modules
    result["ready_parts"] = sum(item["status"] == "ready" for item in result["lessons"])
    # Report which phase is genuinely blocked without suggesting an unfinished
    # course has passed its checks or exposing its unapproved media.
    result["author_waiting_parts"] = sum(
        item["error_code"] == "AUTHOR_CAPACITY" and item["status"] in {"queued", "retrying"}
        for item in result["lessons"])
    result["review_waiting_parts"] = sum(
        item["error_code"] == "REVIEW_CAPACITY" and item["status"] in {"queued", "retrying"}
        for item in result["lessons"])
    result["processing_parts"] = sum(
        item["status"] in {"queued", "running", "retrying"} for item in result["lessons"])
    result["completed_parts"] = sum(item["video_completed"] and item["practice_completed"] for item in result["lessons"])
    result["checked_parts"] = sum(item["status"] == "ready" and item["quality_checked"] for item in result["lessons"])
    result["editorial_status"] = course.editorial_status
    result["course_ready"] = (course.state == "ready" and course.editorial_status == "approved" and bool(result["lessons"])
        and result["ready_parts"] == len(result["lessons"])
        and all(item["editorial_status"] == "approved" for item in result["lessons"])
        and (not result["requires_full_preparation"] or result["checked_parts"] == len(result["lessons"])))
    result["is_demo"] = course.id == DEMO_COURSE_ID and result["course_ready"] and bool(course.shared_key)
    result["course_completed"] = bool(result["lessons"]) and result["completed_parts"] == len(result["lessons"])
    result["completion_percent"] = round(100 * result["completed_parts"] / len(result["lessons"])) if result["lessons"] else 0
    from app import learning_speech
    now = utcnow()
    pending = [row for row, _progress in rows if row.state in {"queued", "retrying"}]
    offline = learning_speech.enabled() and learning_speech.available()
    runnable = any(row.available_at <= now or offline and row.error_code == "NARRATION_CAPACITY" for row in pending)
    running = course.state == "running" or any(row.state == "running" for row, _progress in rows)
    waiting = [row for row in pending if row.available_at > now]
    result["next_retry_at"] = None
    if result["course_ready"]:
        result["preparation_status"] = "ready"
    elif course.state == "failed" or any(item["status"] == "failed" for item in result["lessons"]):
        result["preparation_status"] = "needs_attention"
        result["preparation_notice"] = "This course needs a preparation repair. Your request and saved progress are preserved. Please contact PlaceAI support."
    elif (course.state == "ready" and result["ready_parts"] == len(result["lessons"])
          and result["checked_parts"] == len(result["lessons"])):
        result["preparation_status"] = "awaiting_review"
        result["preparation_notice"] = "Generation and automated checks are complete. A PlaceAI administrator is reviewing this course before release."
    elif any(item["status"] == "ready" and not item["quality_checked"] for item in result["lessons"]):
        result["preparation_status"] = "review_required"
        result["preparation_notice"] = "This saved course needs its quality recheck before learning can begin. Your progress is preserved."
    elif running:
        result["preparation_status"] = "preparing"
        result["preparation_notice"] = "Your course is being prepared and checked in the background. You can leave this page."
    elif waiting and not runnable:
        result["preparation_status"] = "waiting_capacity"
        result["next_retry_at"] = min(row.available_at for row in waiting).isoformat() + "Z"
        if any(row.error_code == "AUTHOR_CAPACITY" for row in waiting):
            result["preparation_notice"] = (
                "The AI lesson-writing provider is rate-limited. Video generation has not"
                " started for those lessons; automatic retry is scheduled. No quality"
                " checks are being skipped.")
        elif any(row.error_code == "REVIEW_CAPACITY" for row in waiting):
            result["preparation_notice"] = (
                "Your produced video is safely checkpointed. The independent audiovisual"
                " quality review is waiting for provider capacity; automatic retry is scheduled.")
        elif any(row.error_code == "NARRATION_CAPACITY" for row in waiting):
            result["preparation_notice"] = (
                "The narration provider is temporarily unavailable. Script work is"
                " saved and speech generation will resume automatically.")
        else:
            result["preparation_notice"] = (
                "Preparation is waiting to retry. Saved lesson work is preserved.")
    else:
        result["preparation_status"] = "queued"
        result["preparation_notice"] = "Your course is queued for background preparation. You can leave this page and return later."
    return result


def budget(db, user, *, lesson=False):
    """Admission is serialized on the account; global reservations prevent queue bursts."""
    since = utcnow() - timedelta(days=1)
    # A single existing runtime row serializes the global budget, including multiple workers.
    from app.models import LearningRuntime
    db.query(LearningRuntime).filter_by(id=1).with_for_update().first()
    if lesson:
        mine = db.query(VideoLesson).join(VideoCourse).filter(VideoCourse.user_id == user.id,
            VideoLesson.created_at >= since).count()
        total = db.query(VideoLesson).filter(VideoLesson.created_at >= since).count()
        from app.learning_video_worker import storage_used, STORAGE_BUDGET
        pending = db.query(VideoLesson).filter(VideoLesson.state.in_(["queued", "running", "retrying"])).count()
        from app.learning_video_media import MAX_VIDEO_BYTES
        if storage_used(db) + (pending + 1) * MAX_VIDEO_BYTES > STORAGE_BUDGET:
            raise HTTPException(503, "Video storage is at capacity. Your saved lessons remain available.")
        if mine >= 8 or total >= DAILY_LESSON_ADMISSION:
            raise HTTPException(429, "Video preparation allowance reached. Continue saved lessons and try tomorrow.")
    elif db.query(VideoCourse).filter(VideoCourse.user_id == user.id,
                                     VideoCourse.created_at >= since).count() >= 3:
        raise HTTPException(429, "You can create three video learning paths per day. Continue a saved course.")
    elif db.query(VideoCourse).filter(VideoCourse.created_at >= since).count() >= 30:
        raise HTTPException(429, "Video learning path preparation is busy. Please try tomorrow.")


def topic_key(topic):
    normalized = " ".join(unicodedata.normalize("NFKC", topic).split()).casefold()
    if len(normalized) < 2:
        raise HTTPException(422, "Enter a topic with at least two characters")
    return normalized, hashlib.sha256(("shared-full-course-v4:concept-animation-hi-en:" + normalized).encode()).hexdigest()


@router.get("")
def library(user: User = Depends(require_student), db: Session = Depends(get_db)):
    rows = accessible_courses(db, user).order_by(
        (VideoCourse.id == DEMO_COURSE_ID).desc(), VideoCourse.created_at.desc()).limit(100).all()
    return {"items": [course_data(db, row, user) for row in rows], "generation_available": generation_available(db)}


@router.post("", status_code=202)
def create(body: VideoRequest, request: Request, tasks: BackgroundTasks,
           user: User = Depends(require_student), db: Session = Depends(get_db)):
    normalized, key = topic_key(body.topic)
    # Rate-limit only possible cache misses, before acquiring transaction locks:
    # the durable limiter commits its own counters.
    if (not db.query(VideoCourse.id).filter_by(shared_key=key).first()
            and not db.query(VideoEnrollment.course_id).filter_by(
                user_id=user.id, request_id=body.request_id).first()):
        # Replayed V3 requests must not consume another AI request quota.
        # The owning enrollment and topic are still verified under lock below.
        student_ai_guard(request, user, db)
    db.query(User).filter_by(id=user.id).with_for_update().one()
    from app.models import LearningRuntime
    db.query(LearningRuntime).filter_by(id=1).with_for_update().one()
    prior = db.query(VideoEnrollment).filter_by(user_id=user.id, request_id=body.request_id).first()
    if prior:
        row = db.get(VideoCourse, prior.course_id)
        # A refresh of an existing V3 request must remain idempotent after
        # the V4 animation cache launches. Only a NEW request ID creates V4.
        # Reusing an ID for a different topic still fails closed.
        legacy_key = hashlib.sha256(
            ("shared-full-course-v3:hinglish:" + normalized).encode()).hexdigest()
        if row.shared_key not in {key, legacy_key}:
            raise HTTPException(409, "This request identifier belongs to another topic")
        return course_data(db, row, user)
    row = db.query(VideoCourse).filter_by(shared_key=key).first()
    if not row:
        if not generation_available(db):
            raise HTTPException(503, "Video research is temporarily unavailable. Saved lessons remain available.")
        budget(db, user)
        row = VideoCourse(user_id=user.id, shared_key=key, request_id=body.request_id,
            title=normalized, input_json=json.dumps({"topic": normalized, "curriculum_version": 4}),
            editorial_status="generating")
        db.add(row); db.flush()
        tasks.add_task(wake_worker)
    enrollment = db.get(VideoEnrollment, (user.id, row.id))
    if not enrollment:
        db.add(VideoEnrollment(user_id=user.id, course_id=row.id, request_id=body.request_id))
    db.commit()
    return course_data(db, row, user)


@router.get("/{course_id}")
def get_course(course_id: str, user: User = Depends(require_student), db: Session = Depends(get_db)):
    return course_data(db, owner_course(db, course_id, user), user)


@router.delete("/{course_id}", status_code=204)
def remove_course(course_id: str, user: User = Depends(require_student),
                  db: Session = Depends(get_db)):
    """Remove only the learner's enrollment; retained media is always reusable."""
    db.query(User).filter_by(id=user.id).with_for_update().one()
    course = owner_course(db, course_id, user)
    if course.id == DEMO_COURSE_ID:
        raise HTTPException(409, "The demo course is available to all students")
    lesson_ids = [identifier for identifier, in db.query(VideoLesson.id).filter_by(course_id=course.id)]
    if lesson_ids:
        db.query(VideoViewerProgress).filter(
            VideoViewerProgress.user_id == user.id,
            VideoViewerProgress.lesson_id.in_(lesson_ids),
        ).delete(synchronize_session=False)
    db.query(VideoEnrollment).filter_by(user_id=user.id, course_id=course.id).delete()
    if course.shared_key is None:
        # Preserve legacy/private source media too. Converting it to the canonical
        # topic key makes a later request by this or another learner a cache hit.
        try:
            source = json.loads(course.input_json or "{}")
        except (TypeError, ValueError):
            source = {}
        _normalized, reusable_key = topic_key(source.get("topic") or course.title)
        collision = db.query(VideoCourse.id).filter(
            VideoCourse.shared_key == reusable_key, VideoCourse.id != course.id).first()
        course.shared_key = (hashlib.sha256(("retained-source:" + course.id).encode()).hexdigest()
                             if collision else reusable_key)
        course.user_id = None
        if lesson_ids:
            # Legacy progress was course-global. It is private learner state, so it
            # is cleared while lessons, narration and encoded media stay intact.
            db.query(VideoProgress).filter(VideoProgress.lesson_id.in_(lesson_ids)).delete(
                synchronize_session=False)
    db.commit()
    return Response(status_code=204)


@router.post("/{course_id}/retry", dependencies=[Depends(student_ai_guard)])
def retry_course(course_id: str, tasks: BackgroundTasks,
                 user: User = Depends(require_student), db: Session = Depends(get_db)):
    db.query(User).filter_by(id=user.id).with_for_update().one()
    course = owner_course(db, course_id, user)
    if course.state != "failed":
        return course_data(db, course, user)
    if course.attempts >= MAX_ATTEMPTS:
        raise HTTPException(409, "Preparation could not finish after retries. Please try a new path later.")
    if not generation_available(db):
        raise HTTPException(503, "Video preparation is temporarily unavailable")
    budget(db, user)
    course.state, course.error_code, course.available_at = "queued", None, utcnow()
    db.commit(); tasks.add_task(wake_worker)
    return course_data(db, course, user)


@router.post("/{course_id}/lessons/{position}", status_code=202)
def prepare(course_id: str, position: int, request: Request, tasks: BackgroundTasks,
            user: User = Depends(require_student), db: Session = Depends(get_db)):
    db.query(User).filter_by(id=user.id).with_for_update().one()
    course = owner_course(db, course_id, user)
    if course.id == DEMO_COURSE_ID:
        return course_data(db, course, user)
    db.query(VideoCourse).filter_by(id=course.id).with_for_update().one()
    lessons = json.loads(course.plan_json).get("lessons", [])
    if course.state != "ready" or not 0 <= position < len(lessons):
        raise HTTPException(409, "Wait for the learning path before preparing a lesson")
    existing = db.query(VideoLesson).options(defer(VideoLesson.video_data)).populate_existing().filter_by(course_id=course.id, position=position).first()
    if existing and existing.state != "failed":
        return course_data(db, course, user)
    if existing and existing.attempts >= MAX_ATTEMPTS:
        raise HTTPException(409, "Lesson preparation could not finish after retries. Please try again with a new course later.")
    if not generation_available(db):
        raise HTTPException(503, "Video preparation is temporarily unavailable")
    student_ai_guard(request, user, db)
    # The limiter committed; reacquire the global course lock and recheck after
    # another student's possible concurrent prepare request.
    db.query(VideoCourse).filter_by(id=course.id).with_for_update().one()
    existing = db.query(VideoLesson).options(defer(VideoLesson.video_data)).populate_existing().filter_by(course_id=course.id, position=position).first()
    if existing and existing.state != "failed":
        return course_data(db, course, user)
    if existing and existing.attempts >= MAX_ATTEMPTS:
        raise HTTPException(409, "Lesson preparation could not finish after retries")
    budget(db, user, lesson=True)
    if existing:
        existing.state, existing.error_code, existing.available_at = "queued", None, utcnow()
        db.commit(); tasks.add_task(wake_worker)
        return course_data(db, course, user)
    row = VideoLesson(course_id=course.id, position=position, title=lessons[position]["title"],
                      editorial_status="generating")
    db.add(row); db.flush()
    if not course.shared_key:
        db.add(VideoProgress(lesson_id=row.id))
    db.commit()
    tasks.add_task(wake_worker)
    return course_data(db, course, user)


def viewer_record(db, row, user, *, lock=False):
    course = db.get(VideoCourse, row.course_id)
    if not course.shared_key:
        query = db.query(VideoProgress).filter_by(lesson_id=row.id)
    else:
        # Account lock serializes the first progress insert across tabs.
        if lock:
            db.query(User).filter_by(id=user.id).with_for_update().one()
        query = db.query(VideoViewerProgress).filter_by(user_id=user.id, lesson_id=row.id)
    record = (query.with_for_update() if lock else query).first()
    if record is None and lock:
        record = (VideoViewerProgress(user_id=user.id, lesson_id=row.id) if course.shared_key
                  else VideoProgress(lesson_id=row.id))
        db.add(record); db.flush()
    return record


@router.get("/{course_id}/lessons/{position}")
def lesson(course_id: str, position: int, user: User = Depends(require_student), db: Session = Depends(get_db)):
    row = owner_lesson(db, course_id, position, user)
    course = db.get(VideoCourse, row.course_id)
    published = row.state == "ready" and row.editorial_status == "approved" and course.editorial_status == "approved"
    content = json.loads(row.content_json) if published else {}
    readiness_available = lesson_readiness.questions(content) is not None
    content.pop("solution", None)
    content["quiz"] = [{"question": q["question"], "options": q["options"]} for q in content.get("quiz", [])]
    return {"title": row.title, "status": "ready" if published else "awaiting_review", "duration_seconds": row.duration_seconds,
            "content": content, "readiness_available": readiness_available,
            **progress_data(viewer_record(db, row, user))}


@router.get("/{course_id}/lessons/{position}/media")
def media(course_id: str, position: int, request: Request,
          user: User = Depends(require_student), db: Session = Depends(get_db)):
    row = owner_lesson(db, course_id, position, user)
    course = db.get(VideoCourse, row.course_id)
    if row.state != "ready" or row.editorial_status != "approved" or course.editorial_status != "approved":
        raise HTTPException(409, "The lesson video is still being prepared")
    data = db.query(VideoLesson.video_data).filter_by(id=row.id).scalar()
    if not data:
        raise HTTPException(404, "Lesson video is unavailable")
    return private_media_response(data, request)


@router.get("/{course_id}/lessons/{position}/captions")
def subtitles(course_id: str, position: int, user: User = Depends(require_student), db: Session = Depends(get_db)):
    row = owner_lesson(db, course_id, position, user)
    course = db.get(VideoCourse, row.course_id)
    if row.state != "ready" or row.editorial_status != "approved" or course.editorial_status != "approved":
        raise HTTPException(409, "Lesson captions are still being prepared")
    return Response(captions(json.loads(row.content_json)), media_type="text/vtt", headers=PRIVATE)


def count_lesson_completion(db, user, record, previously_complete, now):
    if not previously_complete and record.video_completed and record.practice_completed:
        day_row(db, user.id, now).lessons_completed += 1


class Playback(ContentModel):
    position_seconds: float = Field(ge=0, le=600, allow_inf_nan=False)


@router.put("/{course_id}/lessons/{position}/progress")
def progress(course_id: str, position: int, body: Playback,
             user: User = Depends(require_student), db: Session = Depends(get_db)):
    lock_owner(db,user)
    row = owner_lesson(db, course_id, position, user)
    course = db.get(VideoCourse, row.course_id)
    if row.state != "ready" or row.editorial_status != "approved" or course.editorial_status != "approved":
        raise HTTPException(409, "Lesson is not ready")
    record = viewer_record(db, row, user, lock=True)
    now = utcnow()
    endpoint = min(body.position_seconds, row.duration_seconds)
    distance = endpoint - record.position_seconds
    intervals = json.loads(record.coverage_json)
    # A seek saves resume position but never awards watched time. Playback up to 2x is supported.
    allowance = min(30, max(0, (now - record.updated_at).total_seconds()) * 2.5 + 2)
    credited = 0
    if 0 < distance <= allowance:
        intervals.append([record.position_seconds, endpoint])
        credited = record_video_time(db,user,min(distance,max(0,(now-record.updated_at).total_seconds())),now)
    merged = []
    for start, end in sorted(intervals):
        if merged and start <= merged[-1][1] + .25:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    record.coverage_json = json.dumps(merged)
    record.watched_seconds = sum(end - start for start, end in merged)
    record.position_seconds, record.updated_at = endpoint, now
    previously_complete = record.video_completed and record.practice_completed
    record.video_completed = record.video_completed or record.watched_seconds >= row.duration_seconds * .9
    count_lesson_completion(db, user, record, previously_complete, now)
    completed_now = not previously_complete and record.video_completed and record.practice_completed
    if credited or completed_now:
        record_activity(db, user, now, kind='video', title=course.title,
                        detail=f'{row.title}{" · lesson completed" if completed_now else ""}',
                        resource_id=row.id, active_seconds=credited)
    db.commit()
    return progress_data(record)


class Answers(ContentModel):
    answers: list[int] = Field(min_length=3, max_length=3)


@router.post("/{course_id}/lessons/{position}/practice")
def practice(course_id: str, position: int, body: Answers,
             user: User = Depends(require_student), db: Session = Depends(get_db)):
    row = owner_lesson(db, course_id, position, user)
    course = db.get(VideoCourse, row.course_id)
    if row.state != "ready" or row.editorial_status != "approved" or course.editorial_status != "approved":
        raise HTTPException(409, "Lesson is not ready")
    content = json.loads(row.content_json)
    results = []
    for answer, question in zip(body.answers, content["quiz"]):
        if not 0 <= answer < len(question["options"]):
            raise HTTPException(422, "Select one of the available answers")
        results.append({"correct": answer == question["answer"], "answer": question["answer"],
                        "explanation": question["explanation"]})
    lock_owner(db, user)
    record = viewer_record(db, row, user, lock=True)
    previously_complete = record.video_completed and record.practice_completed
    record.practice_completed = record.practice_completed or all(item["correct"] for item in results)
    # This timestamp is the playback clock. A practice submission must not reset
    # it or the next legitimate timeupdate looks like a seek and loses coverage.
    flag_modified(record, "updated_at")
    count_lesson_completion(db, user, record, previously_complete, utcnow())
    if not previously_complete and record.video_completed and record.practice_completed:
        record_activity(db, user, utcnow(), kind='video', title=course.title,
                        detail=f'{row.title} · lesson completed', resource_id=row.id)
    db.commit()
    return {"results": results, "solution": content["solution"], **progress_data(record)}


class ReadinessAnswer(ContentModel):
    step: Literal["diagnostic", "practice", "followup"]
    choice: int = Field(ge=0, strict=True)
    track: str = Field(pattern=r"^[a-f0-9]{64}$")


def readiness_context(db, course_id, position, user):
    lesson_row = owner_lesson(db, course_id, position, user)
    quiz = lesson_readiness.questions(json.loads(lesson_row.content_json))
    if not quiz:
        raise HTTPException(409, "This lesson needs three distinct knowledge checks.")
    revision = lesson_readiness.version(quiz)
    key = (user.id, lesson_row.id, revision)
    org = lesson_readiness.institution(db, user)
    if org and lesson_readiness.roster(db, org.id).filter(User.id == user.id).first():
        assignment = db.get(InstitutionLessonReadiness, (org.id, *key))
        if assignment:
            track = hashlib.sha256(f"{org.id}:{revision}".encode()).hexdigest()
            return quiz, track, key, assignment, org.name
    return quiz, revision, key, db.get(LessonReadiness, key), None


@router.get("/{course_id}/lessons/{position}/readiness")
def get_readiness(course_id: str, position: int, user: User = Depends(require_student),
                  db: Session = Depends(get_db)):
    quiz, track, _, attempt, institution = readiness_context(db, course_id, position, user)
    return {**lesson_readiness.view(quiz, attempt, track), "institution": institution}


@router.post("/{course_id}/lessons/{position}/readiness")
def save_readiness(course_id: str, position: int, body: ReadinessAnswer, user: User = Depends(require_student),
                   db: Session = Depends(get_db)):
    lock_owner(db, user)
    quiz, track, key, attempt, institution = readiness_context(db, course_id, position, user)
    if body.track != track:
        raise HTTPException(409, "This lesson or its assignment changed. Reopen the readiness check to continue.")
    if body.choice >= len(quiz[body.step]["options"]):
        raise HTTPException(422, "Select one of the available answers.")
    state = {**lesson_readiness.view(quiz, attempt, track), "institution": institution}
    field = f"{body.step}_answer"
    if attempt and getattr(attempt, field) == body.choice:
        return state
    if state["step"] != body.step:
        raise HTTPException(409, "This step has already been saved or is out of order.")
    if attempt is None:
        attempt = LessonReadiness(student_id=key[0], lesson_id=key[1], question_version=key[2])
        db.add(attempt)
    setattr(attempt, field, body.choice)
    db.commit()
    return {**lesson_readiness.view(quiz, attempt, track), "institution": institution}
