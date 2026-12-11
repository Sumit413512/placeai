from __future__ import annotations

import json
import hashlib
import logging
import math
import os
import re
import time
from urllib.parse import urlsplit
from concurrent.futures import ThreadPoolExecutor, as_completed
from difflib import SequenceMatcher
from typing import Any
from datetime import timedelta

import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, model_validator
from sqlalchemy.orm import Session

from app.ai_provider import call_ai_text, call_ai_vision_text, current_ai_model, current_ai_provider
from app.ai_rate_limit import code_execution_guard, student_ai_guard
from app.database import get_db
from app.dependencies import require_institution_admin, require_student
from app.models import AnswerRecording, AssessmentJob, ApprovalStatus, AuditEvent, HRRecording, Job, MockInterview, StudentProfile, User, utcnow
from app import hr_video, assessment_queue, answer_recording, recording_policy, skill_passport
from app.config import get_settings
from fastapi.responses import JSONResponse
from app.placement_access import job_is_visible_to_student
from app.routers.ai import PROMPT_GUARDRAIL, extract_json_from_response
from app.routers.live_interview import module_avatar_available
from app.student_entitlements import require_student_premium_access
from app.trial_demo_access import enforce_trial_demo_start
from app.zensar_practice import is_zensar_practice, company_label, build_questions, VERSION as ZENSAR_VERSION, NOTICE as ZENSAR_NOTICE
from app.assessment_report_email import deliver_completed_report, delivery_status, eligible_recipient

router = APIRouter(prefix="/mock-interview", tags=["Mock Interview Coach"])

LOGGER = logging.getLogger("placeai.mock_interview")


class CodeExecutionPending(RuntimeError):
    pass

FULL_MOCK_QUESTION_COUNT = 50
ASSESSMENT_BLUEPRINT = (
    ("quantitative", "Quantitative Aptitude", 8),
    ("logical", "Logical & Analytical Reasoning", 8),
    ("communication", "Verbal & Communication", 6),
    ("technical", "Technical Assessment · Fundamentals", 8),
    ("programming", "Technical Assessment · Programming & Debugging", 6),
    ("coding", "Technical Assessment · Coding Editor", 2),
    ("resume", "Resume & Project Defence", 4),
    ("behavioral", "Behavioural & HR", 4),
    ("role", "Role / JD / Company", 2),
    ("situational", "Situational & Decision", 2),
)
OBJECTIVE_ASSESSMENT_SECTIONS = frozenset({"quantitative", "logical", "communication", "technical", "programming"})
AUDIO_ASSESSMENT_SECTIONS = frozenset({"resume", "role", "situational"})
SPOKEN_ANSWER_SECONDS_BY_SIZE = {"short": 60, "medium": 90, "long": 120}
SPOKEN_ANSWER_SIZE_ORDER = ("short", "medium", "long")
SPOKEN_COMPLEXITY_MARKERS = (
    "walk through", "step by step", "specific evidence", "evidence of", "trade-off",
    "what did you do", "what would you do", "how would you", "and why",
    "and how", "plan", "verify", "validation", "outcome", "risk",
)


def _spoken_answer_size(*, section: str, difficulty: str, question: str, requested: str = "") -> str:
    """Classify a spoken answer window without trusting arbitrary model-provided seconds.

    AI may suggest short/medium/long, while the server guarantees a floor based on
    section, difficulty and multi-step/evidence cues. This keeps timing predictable,
    auditable and within the recording policy's 45-150 second hard bounds.
    """
    section = str(section or "").strip().lower()
    difficulty = str(difficulty or "medium").strip().lower()
    question_text = str(question or "").strip().lower()
    rank = {"easy": 0, "medium": 1, "hard": 2}.get(difficulty, 1)
    if section in {"resume", "situational"}:
        rank = max(rank, 1)
    marker_hits = sum(marker in question_text for marker in SPOKEN_COMPLEXITY_MARKERS)
    if question_text.count("?") >= 2 or marker_hits >= 2:
        rank = min(2, rank + 1)
    requested = str(requested or "").strip().lower()
    if requested in SPOKEN_ANSWER_SECONDS_BY_SIZE:
        rank = max(rank, SPOKEN_ANSWER_SIZE_ORDER.index(requested))
    return SPOKEN_ANSWER_SIZE_ORDER[rank]


class MockInterviewStartV2(BaseModel):
    model_config = {"extra": "forbid"}

    job_id: str
    focus: str = Field(default="balanced", pattern="^(balanced|technical|behavioral|hr)$")
    question_count: int = Field(default=8, ge=3, le=FULL_MOCK_QUESTION_COUNT)
    difficulty: str = Field(default="mixed", pattern="^(easy|medium|hard|mixed)$")
    mode: str = Field(default="practice", pattern="^(practice|assessment)$")

    @model_validator(mode="after")
    def validate_standardized_assessment(self):
        if self.mode == "assessment":
            if self.question_count != FULL_MOCK_QUESTION_COUNT:
                raise ValueError("Full assessment mode requires exactly 50 primary items")
            if self.focus != "balanced" or self.difficulty != "mixed":
                raise ValueError("Full assessment mode uses the server-standardized balanced/mixed blueprint")
        elif self.question_count > 15:
            raise ValueError("Legacy practice rounds support 3-15 questions")
        return self


class MockInterviewAnswerV2(BaseModel):
    model_config = {"extra": "forbid"}

    question_id: int
    answer: str = Field(min_length=1, max_length=32000)


class MockInterviewCodeRunV2(BaseModel):
    model_config = {"extra": "forbid"}

    interview_id: str
    question_id: int = Field(ge=1, le=FULL_MOCK_QUESTION_COUNT)
    language: str = Field(pattern="^(python|javascript|java|cpp|c)$")
    source_code: str = Field(min_length=1, max_length=20000)
    mode: str = Field(default="run", pattern="^(run|submit)$")


class MockInterviewIntegrityEventV2(BaseModel):
    model_config = {"extra": "forbid"}

    event_type: str = Field(min_length=2, max_length=80)
    detail: str = Field(default="", max_length=1000)
    at: str = Field(default="", max_length=80)
    question: int | None = Field(default=None, ge=1, le=FULL_MOCK_QUESTION_COUNT)
    warning_number: int | None = Field(default=None, ge=1, le=20)
    source: str = Field(default="browser", pattern="^(browser|camera|vision|system|screen|on_device_ml)$")


class MockInterviewEvaluationV2(BaseModel):
    model_config = {"extra": "forbid"}

    interview_id: str
    answers: list[MockInterviewAnswerV2] = Field(min_length=1, max_length=FULL_MOCK_QUESTION_COUNT)
    integrity_events: list[MockInterviewIntegrityEventV2] = Field(default_factory=list, max_length=120)
    integrity_warning_count: int = Field(default=0, ge=0, le=100)
    integrity_auto_submitted: bool = False
    integrity_termination_reason: str | None = Field(default=None, max_length=1000)


class MockInterviewProctorFrameV2(BaseModel):
    model_config = {"extra": "forbid"}

    interview_id: str
    image_data_url: str = Field(min_length=100, max_length=450_000)


class MockInterviewIntegritySignalV2(BaseModel):
    model_config = {"extra": "forbid"}

    interview_id: str
    event: MockInterviewIntegrityEventV2


def _call_interview_ai(prompt: str, *, max_output_tokens: int, fast: bool = False) -> str:
    """Use Luna for generation and Sol for final assessment analysis.

    Final grading is intentionally routed to the flagship reasoning/coding model because
    result accuracy matters more than generation latency. Deterministic answer keys and
    code execution remain authoritative where available.
    """
    return call_ai_text(
        prompt,
        reasoning_effort="none" if fast else "medium",
        max_output_tokens=max_output_tokens,
        model_override="gpt-5.6-luna" if fast else "gpt-5.6-sol",
        timeout_seconds=10 if fast else 55,
        retry_count_per_provider=0 if fast else 1,
    )


def _clamp_score(value: Any) -> int:
    try:
        score = float(value)
    except (TypeError, ValueError, OverflowError):
        return 0
    if not math.isfinite(score):
        return 0
    return max(0, min(100, int(round(score))))


def _profile(user: User, db: Session) -> StudentProfile:
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == user.id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Student profile not found")
    return profile


def _accessible_job(profile: StudentProfile, job_id: str, db: Session) -> Job:
    job = db.query(Job).filter(
        Job.id == job_id,
        Job.is_active.is_(True),
        Job.approval_status == ApprovalStatus.approved,
    ).first()
    if not job or not (job_is_visible_to_student(profile, job, db) or is_zensar_practice(job)):
        raise HTTPException(status_code=404, detail="Job not found")
    return job


def _issued_questions(row: MockInterview) -> list[dict[str, Any]]:
    try:
        questions = json.loads(row.questions_json or "[]")
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=409, detail="Interview question set is unavailable") from exc
    if not isinstance(questions, list) or not questions:
        raise HTTPException(status_code=409, detail="Interview question set is unavailable")
    normalized = []
    for item in questions:
        if not isinstance(item, dict):
            continue
        try:
            question_id = int(item["question_id"])
            question = str(item["question"]).strip()
        except (KeyError, TypeError, ValueError):
            continue
        if question:
            normalized.append({
                "question_id": question_id,
                "question": question,
                "section": str(item.get("section", item.get("category", "interview"))).strip().lower(),
                "category": str(item.get("category", "interview")).strip().lower(),
                "difficulty": str(item.get("difficulty", "mixed")).strip().lower(),
                "answer_type": str(item.get("answer_type", "text")).strip().lower(),
                "response_mode": item.get("response_mode"),
                "narration_enabled": bool(item.get("narration_enabled")),
                "options": [str(x)[:1000] for x in (item.get("options") or [])[:4]],
                "correct_answer": str(item.get("correct_answer", ""))[:1000],
                "coding_spec": item.get("coding_spec") if isinstance(item.get("coding_spec"), dict) else {},
            })
    if not normalized:
        raise HTTPException(status_code=409, detail="Interview question set is unavailable")
    return normalized


def _client_question(item: dict[str, Any]) -> dict[str, Any]:
    payload = {key: value for key, value in item.items() if key not in {"correct_answer", "coding_spec"}}
    if item.get("answer_type") == "code":
        payload["coding_spec"] = _public_coding_spec(
            item.get("coding_spec") if isinstance(item.get("coding_spec"), dict) else {}
        )
    return payload


def _question_norm(value: str) -> str:
    return re.sub(r"[^a-z0-9 ]+", " ", value.casefold()).strip()


def _too_similar(question: str, existing: list[str]) -> bool:
    candidate = _question_norm(question)
    if not candidate:
        return True
    for prior in existing:
        normalized = _question_norm(prior)
        if not normalized:
            continue
        if candidate == normalized or candidate in normalized or normalized in candidate:
            return True
        if SequenceMatcher(None, candidate, normalized).ratio() >= 0.82:
            return True
    return False


def _previous_questions(profile: StudentProfile, job: Job, db: Session) -> list[str]:
    rows = db.query(MockInterview).filter(
        MockInterview.student_id == profile.id,
        MockInterview.job_id == job.id,
    ).order_by(MockInterview.created_at.desc()).limit(20).all()
    questions: list[str] = []
    for row in rows:
        try:
            payload = json.loads(row.questions_json or "[]")
        except json.JSONDecodeError:
            continue
        if not isinstance(payload, list):
            continue
        for item in payload:
            if isinstance(item, dict) and str(item.get("question", "")).strip():
                questions.append(str(item["question"]).strip())
                if len(questions) >= 120:
                    return questions
    return questions


def _candidate_context(
    profile: StudentProfile,
    evidence_context: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    resume_data = profile.resume.ai_parsed_data if profile.resume and profile.resume.ai_parsed_data else {}
    return {
        "degree": profile.degree,
        "branch": profile.branch,
        "skills": profile.skills or [],
        "desired_roles": profile.desired_roles or [],
        "resume_summary": resume_data.get("summary"),
        "experience": resume_data.get("experience", [])[:8],
        "projects_or_resume_skills": resume_data.get("skills", [])[:80],
        "placeai_evidence": list(evidence_context or [])[:3],
    }


def _question_prompt(
    *,
    profile: StudentProfile,
    job: Job,
    focus: str,
    difficulty: str,
    count: int,
    avoid: list[str],
    evidence_context: list[dict[str, Any]] | None = None,
) -> str:
    focus_instruction = {
        "balanced": "Use a balanced mix of role-specific technical, problem-solving, behavioral, situational and HR questions.",
        "technical": "Prioritize role-specific technical reasoning, debugging, architecture, practical implementation and trade-offs.",
        "behavioral": "Prioritize evidence-based teamwork, ownership, conflict, ambiguity, leadership and STAR-style questions.",
        "hr": "Prioritize motivation, role fit, self-awareness, communication, professionalism, career goals and situational judgment.",
    }[focus]
    avoid_text = json.dumps(avoid[-120:], ensure_ascii=False) if avoid else "[]"
    return f"""
{PROMPT_GUARDRAIL}

You are a senior interviewer preparing a realistic campus interview for the exact role below.
{("Generate exactly 48 NEW AI-authored primary assessment items for a standardized full campus-placement mock. PlaceAI injects 2 server-owned executable coding-editor questions separately, so DO NOT generate coding-section items. Use this exact AI-authored section blueprint: quantitative 8; logical 8; communication 6; technical 8; programming 6; resume 4; behavioral 4; role 2; situational 2. Technical, programming and the 2 server-owned coding-editor questions together form the candidate-facing Technical Assessment. Difficulty must progress from foundational to intermediate and then challenging within each section. At least half of technical/programming/resume/role items must directly test the role description, required skills or candidate's relevant experience. Quantitative, logical, communication, technical and programming items MUST be objective multiple-choice questions with exactly four distinct plausible options and exactly one correct answer. Technical and programming must test applied knowledge through MCQs, never essays; coding is tested separately in the executable editor. Resume, behavioral, role and situational items MUST be open-ended spoken-response questions. Do not create typed descriptive or essay answers for the standardized assessment. For every spoken-response item, include expected_answer_size as short, medium or long based on the evidence/reasoning a strong answer needs: short for one focused point, medium for one example plus reasoning, and long for multi-step, scenario or evidence-heavy answers." if count == FULL_MOCK_QUESTION_COUNT else f"Generate exactly {count} NEW role-specific practice interview questions. {focus_instruction} Difficulty: {difficulty}. Prefer applied technical reasoning, debugging, design, behavioral evidence, situational judgment and role fit over trivia.")}
Questions must be concise, non-discriminatory and suitable for campus placement preparation.
Use ONLY facts present in ROLE and CANDIDATE CONTEXT. Do not invent company processes, technologies, projects,
metrics, responsibilities, achievements or candidate experience. If a fact is not provided, ask a generic
role-grounded question instead of assuming it.
PLACEAI_EVIDENCE inside CANDIDATE CONTEXT is private evidence context for contradiction-avoidance only. It does not grant
assessment points or prove broad mastery, employment, employer validation or hiring readiness. Preserve any
simulation or student-recorded limitations exactly and never infer details beyond the supplied fields.
Do NOT cite, paraphrase or build a question around PLACEAI_EVIDENCE yourself; PlaceAI injects exactly one
server-owned evidence-defence question separately when eligible evidence exists.
Do NOT repeat, lightly reword, paraphrase or reuse the concept framing of any prior question in AVOID QUESTIONS.
Do not ask multiple questions that are substantially the same within this new set.

Return ONLY valid JSON.
For a 50-item full assessment use:
{{"questions":[{{"question":"...","section":"quantitative|logical|communication|technical|programming|resume|behavioral|role|situational","category":"...","difficulty":"easy|medium|hard","answer_type":"mcq|audio|video","expected_answer_size":"short|medium|long or empty for non-spoken","options":["A","B","C","D"],"correct_answer":"exact option text or empty for spoken"}}]}}
For legacy practice rounds use:
{{"questions":[{{"question":"...","category":"technical|behavioral|hr|situational|communication","difficulty":"easy|medium|hard"}}]}}

ROLE
Title: {job.title}
Description: {job.description[:7000]}
Required skills: {json.dumps(job.required_skills, ensure_ascii=False)}
Preferred roles: {json.dumps(job.preferred_roles, ensure_ascii=False)}
Experience required: {job.experience_required or 'Entry level / not specified'}

CANDIDATE CONTEXT
{json.dumps(_candidate_context(profile, evidence_context), ensure_ascii=False, indent=2)[:12_000]}

AVOID QUESTIONS FROM PREVIOUS PRACTICE
{avoid_text[:18_000]}
"""


def _order_full_assessment_items(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Keep the 50-item assessment in authoritative blueprint order.

    AI-generated sections and server-injected coding questions may arrive at different
    times. Stable section ordering prevents server-owned coding items from drifting to
    the end of the assessment while preserving the original order within each section.
    """
    order = {key: index for index, (key, _, _) in enumerate(ASSESSMENT_BLUEPRINT)}
    indexed = list(enumerate(items))
    indexed.sort(
        key=lambda pair: (
            order.get(str(pair[1].get("section", "")).strip().lower(), len(order)),
            pair[0],
        )
    )
    return [item for _, item in indexed]


def _apply_standard_assessment_response_contract(questions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Make the 50-item response pattern server-authoritative and textarea-free."""
    if len(questions) != FULL_MOCK_QUESTION_COUNT:
        raise HTTPException(502, "Standardized assessment generation is incomplete")
    counts = {key: 0 for key, _, _ in ASSESSMENT_BLUEPRINT}
    for item in questions:
        section = str(item.get("section", "")).strip().lower()
        if section not in counts:
            raise HTTPException(502, "Standardized assessment contains an unsupported section")
        counts[section] += 1
        if section in OBJECTIVE_ASSESSMENT_SECTIONS:
            options = [str(value).strip() for value in (item.get("options") or [])]
            correct = _resolve_correct_option(options, str(item.get("correct_answer", ""))) if len(options) == 4 else ""
            if len(options) != 4 or len({value.casefold() for value in options}) != 4 or not correct:
                raise HTTPException(502, "Standardized objective question is malformed")
            item["answer_type"] = "mcq"
            item["options"] = options
            item["correct_answer"] = correct
            item.pop("response_mode", None)
            item.pop("expected_answer_size", None)
            item.pop("answer_time_seconds", None)
            item["narration_enabled"] = False
        elif section == "coding":
            item["answer_type"] = "code"
            item["options"] = []
            item["correct_answer"] = ""
            item.pop("response_mode", None)
            item.pop("expected_answer_size", None)
            item.pop("answer_time_seconds", None)
            item["narration_enabled"] = False
        elif section == "behavioral":
            item["answer_type"] = "video"
            item["response_mode"] = "video"
            item["narration_enabled"] = True
            item["answer_time_seconds"] = hr_video.QUESTION_SECONDS
            item["options"] = []
            item["correct_answer"] = ""
            item.pop("expected_answer_size", None)
        elif section in AUDIO_ASSESSMENT_SECTIONS:
            answer_size = _spoken_answer_size(
                section=section,
                difficulty=str(item.get("difficulty", "medium")),
                question=str(item.get("question", "")),
                requested=str(item.get("expected_answer_size", "")),
            )
            item["answer_type"] = "audio"
            item["response_mode"] = "audio"
            item["narration_enabled"] = True
            item["expected_answer_size"] = answer_size
            item["answer_time_seconds"] = SPOKEN_ANSWER_SECONDS_BY_SIZE[answer_size]
            item["options"] = []
            item["correct_answer"] = ""
        else:
            raise HTTPException(502, "Standardized assessment response mode is unsupported")
    expected = {key: count for key, _, count in ASSESSMENT_BLUEPRINT}
    if counts != expected:
        raise HTTPException(502, "Standardized assessment blueprint is incomplete")
    if any(str(item.get("answer_type", "")).lower() == "text" for item in questions):
        raise HTTPException(502, "Descriptive typed answers are not allowed in the standardized assessment")
    return questions


def _difficulty_for(index: int, total: int, requested: str) -> str:
    if requested != "mixed":
        return requested
    ratio = index / max(total, 1)
    if ratio <= 0.34:
        return "easy"
    if ratio <= 0.68:
        return "medium"
    return "hard"



CODE_LANGUAGES: dict[str, dict[str, Any]] = {
    "python": {"label": "Python 3.14", "judge0_id": 113},
    "javascript": {"label": "JavaScript (Node.js 22)", "judge0_id": 102},
    "java": {"label": "Java 17", "judge0_id": 91},
    "cpp": {"label": "C++ (GCC 14)", "judge0_id": 105},
    "c": {"label": "C (GCC 14)", "judge0_id": 103},
}


def _coding_question_bank() -> list[dict[str, Any]]:
    common_starters = {
        "python": "import sys\n\ndef solve():\n    data = sys.stdin.read().strip().split()\n    # Write your solution here\n\nif __name__ == '__main__':\n    solve()\n",
        "javascript": "const fs = require('fs');\nconst input = fs.readFileSync(0, 'utf8').trim();\n// Write your solution here\n",
        "java": "import java.io.*;\nimport java.util.*;\n\npublic class Main {\n    public static void main(String[] args) throws Exception {\n        // Write your solution here\n    }\n}\n",
        "cpp": "#include <bits/stdc++.h>\nusing namespace std;\n\nint main() {\n    ios::sync_with_stdio(false);\n    cin.tie(nullptr);\n    // Write your solution here\n    return 0;\n}\n",
        "c": "#include <stdio.h>\n#include <stdlib.h>\n\nint main(void) {\n    /* Write your solution here */\n    return 0;\n}\n",
    }
    return [
        {
            "question": (
                "Remove duplicates while preserving first occurrence. Input: first line N, second line N integers. "
                "Print the distinct integers in the order of their first appearance, separated by one space. "
                "For N = 0, print an empty line."
            ),
            "section": "coding",
            "category": "coding",
            "difficulty": "medium",
            "answer_type": "code",
            "options": [],
            "correct_answer": "",
            "coding_spec": {
                "problem_key": "stable_unique",
                "allowed_languages": list(CODE_LANGUAGES),
                "starter_code": common_starters,
                "constraints": [
                    "0 <= N <= 100000",
                    "Each value fits in a signed 32-bit integer.",
                    "Preserve the first occurrence of each value.",
                ],
                "sample_tests": [
                    {"input": "5\n1 2 2 3 1\n", "output": "1 2 3"},
                    {"input": "5\n4 4 4 4 4\n", "output": "4"},
                    {"input": "6\n-1 -1 0 2 0 -1\n", "output": "-1 0 2"},
                ],
                "hidden_tests": [
                    {"input": "1\n7\n", "output": "7"},
                    {"input": "7\n3 1 3 2 1 4 2\n", "output": "3 1 2 4"},
                    {"input": "0\n\n", "output": ""},
                    {"input": "8\n10 20 10 30 20 40 50 40\n", "output": "10 20 30 40 50"},
                    {"input": "5\n0 -1 0 -1 2\n", "output": "0 -1 2"},
                    {"input": "6\n5 4 3 2 1 0\n", "output": "5 4 3 2 1 0"},
                    {"input": "9\n1 1 2 2 3 3 4 4 5\n", "output": "1 2 3 4 5"},
                ],
                "time_limit_seconds": 2.0,
                "memory_limit_kb": 128000,
            },
        },
        {
            "question": (
                "Find the length of the longest consecutive integer sequence in an unsorted array. "
                "Input: first line N, second line N integers. Print one integer: the longest sequence length. "
                "Aim for O(N) expected time. For N = 0, print 0."
            ),
            "section": "coding",
            "category": "coding",
            "difficulty": "hard",
            "answer_type": "code",
            "options": [],
            "correct_answer": "",
            "coding_spec": {
                "problem_key": "longest_consecutive",
                "allowed_languages": list(CODE_LANGUAGES),
                "starter_code": common_starters,
                "constraints": [
                    "0 <= N <= 100000",
                    "Values fit in signed 32-bit integers.",
                    "Duplicate values may occur.",
                    "Target expected complexity: O(N).",
                ],
                "sample_tests": [
                    {"input": "6\n100 4 200 1 3 2\n", "output": "4"},
                    {"input": "6\n1 2 0 1 3 4\n", "output": "5"},
                    {"input": "5\n-2 -1 0 1 2\n", "output": "5"},
                ],
                "hidden_tests": [
                    {"input": "0\n\n", "output": "0"},
                    {"input": "1\n5\n", "output": "1"},
                    {"input": "7\n10 5 12 3 55 11 4\n", "output": "3"},
                    {"input": "8\n8 7 6 5 4 3 2 1\n", "output": "8"},
                    {"input": "6\n1 3 5 7 9 11\n", "output": "1"},
                    {"input": "10\n20 21 22 30 31 32 33 40 50 60\n", "output": "4"},
                    {"input": "9\n-5 -4 -3 10 11 12 13 14 100\n", "output": "5"},
                ],
                "time_limit_seconds": 2.0,
                "memory_limit_kb": 128000,
            },
        },
    ]


def _public_coding_spec(spec: dict[str, Any]) -> dict[str, Any]:
    return {
        "problem_key": spec.get("problem_key", ""),
        "allowed_languages": [
            {"key": key, "label": CODE_LANGUAGES[key]["label"]}
            for key in spec.get("allowed_languages", [])
            if key in CODE_LANGUAGES
        ],
        "starter_code": {
            key: value
            for key, value in (spec.get("starter_code") or {}).items()
            if key in CODE_LANGUAGES
        },
        "constraints": [str(x) for x in (spec.get("constraints") or [])[:10]],
        "sample_tests": [
            {"input": str(case.get("input", "")), "output": str(case.get("output", ""))}
            for case in (spec.get("sample_tests") or [])[:5]
        ],
        "test_case_count": len(spec.get("sample_tests") or []) + len(spec.get("hidden_tests") or []),
        "hidden_test_count": len(spec.get("hidden_tests") or []),
    }


def _judge0_base_url() -> str:
    return (os.getenv("JUDGE0_API_URL") or "https://ce.judge0.com").rstrip("/")


def _judge0_headers() -> dict[str, str]:
    headers = {"Content-Type": "application/json"}
    token = (os.getenv("JUDGE0_API_TOKEN") or "").strip()
    if token:
        headers["X-Auth-Token"] = token
    return headers


def _normalized_program_output(value: str) -> str:
    lines = [line.rstrip() for line in (value or "").replace("\r\n", "\n").split("\n")]
    while lines and not lines[-1]:
        lines.pop()
    return "\n".join(lines).strip()


def _judge0_execute_case(
    *,
    language: str,
    source_code: str,
    stdin: str,
    expected_output: str,
    time_limit_seconds: float,
    memory_limit_kb: int,
    checkpoint=None,
) -> dict[str, Any]:
    language_meta = CODE_LANGUAGES.get(language)
    if not language_meta:
        raise ValueError("Unsupported coding language")
    payload = {
        "language_id": language_meta["judge0_id"],
        "source_code": source_code,
        "stdin": stdin,
        "expected_output": expected_output,
        "cpu_time_limit": max(0.5, min(float(time_limit_seconds), 5.0)),
        "wall_time_limit": max(1.0, min(float(time_limit_seconds) * 2.5, 10.0)),
        "memory_limit": max(32000, min(int(memory_limit_kb), 256000)),
    }
    url = f"{_judge0_base_url()}/submissions?base64_encoded=false&wait=false"
    try:
        key = hashlib.sha256(json.dumps([_judge0_base_url(), payload], sort_keys=True).encode()).hexdigest()
        saved = checkpoint.get(key) if checkpoint else {}
        if saved.get('result'):
            return saved['result']
        token = saved.get('token')
        if token:
            data = {'token': token}
        else:
            response = httpx.post(url, headers=_judge0_headers(), json=payload, timeout=15.0)
            response.raise_for_status()
            data = response.json()
            token = data.get("token")
            if token and not re.fullmatch(r'[a-fA-F0-9-]{36}', str(token)):
                raise RuntimeError('Invalid execution receipt')
            if token and checkpoint:
                checkpoint.put(key, {'token': token})
        if token and not isinstance(data.get("status"), dict):
            for _ in range(8):
                time.sleep(0.25)
                poll = httpx.get(
                    f"{_judge0_base_url()}/submissions/{token}?base64_encoded=false",
                    headers=_judge0_headers(),
                    timeout=8.0,
                )
                poll.raise_for_status()
                data = poll.json()
                status_id = int((data.get("status") or {}).get("id", 0) or 0)
                if status_id not in {1, 2}:
                    break
        status_obj = data.get("status") if isinstance(data.get("status"), dict) else {}
        status_id = int(status_obj.get("id", 0) or 0)
        if status_id in {1, 2}:
            raise CodeExecutionPending('The execution provider is still processing this submission')
        if status_id not in {*range(3, 13), 14}:
            raise RuntimeError('The execution provider returned no usable result')
        stdout = str(data.get("stdout") or "")
        stderr = str(data.get("stderr") or "")
        compile_output = str(data.get("compile_output") or "")
        passed = (
            status_id == 3
            and _normalized_program_output(stdout) == _normalized_program_output(expected_output)
        )
        result = {
            "passed": passed,
            "status_id": status_id,
            "status": str(status_obj.get("description") or "Unknown")[:120],
            "stdout": stdout[:4000],
            "stderr": stderr[:4000],
            "compile_output": compile_output[:4000],
            "time": str(data.get("time") or "")[:40],
            "memory": data.get("memory"),
        }
        if checkpoint:
            checkpoint.put(key, {'token': token, 'result': result})
        return result
    except CodeExecutionPending:
        raise
    except Exception as exc:
        LOGGER.warning("Code runner unavailable error_type=%s provider_host=%s status=%s", type(exc).__name__,
                       urlsplit(_judge0_base_url()).hostname,
                       getattr(getattr(exc, 'response', None), 'status_code', None))
        raise RuntimeError("Code execution service is temporarily unavailable") from exc


def _parse_code_answer(answer: str) -> tuple[str, str]:
    try:
        payload = json.loads(answer)
    except json.JSONDecodeError as exc:
        raise ValueError("Coding answer is not valid JSON") from exc
    if not isinstance(payload, dict):
        raise ValueError("Coding answer payload is invalid")
    language = str(payload.get("language", "")).strip().lower()
    source_code = str(payload.get("source_code", ""))
    if language not in CODE_LANGUAGES:
        raise ValueError("Unsupported coding language")
    if not source_code.strip() or len(source_code) > 20000:
        raise ValueError("Source code is missing or too large")
    return language, source_code


def _run_code_tests(
    *,
    item: dict[str, Any],
    language: str,
    source_code: str,
    include_hidden: bool,
    checkpoint=None,
) -> dict[str, Any]:
    spec = item.get("coding_spec") if isinstance(item.get("coding_spec"), dict) else {}
    allowed = spec.get("allowed_languages") or []
    if language not in allowed:
        raise ValueError("Selected language is not allowed for this coding question")
    tests = list(spec.get("sample_tests") or [])
    sample_count = len(tests)
    if include_hidden:
        tests.extend(spec.get("hidden_tests") or [])
    if not tests:
        raise ValueError("Coding question has no test cases")
    results_by_index: dict[int, dict[str, Any]] = {}

    def run_one(index: int, case: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        args = dict(
            language=language,
            source_code=source_code,
            stdin=str(case.get("input", "")),
            expected_output=str(case.get("output", "")),
            time_limit_seconds=float(spec.get("time_limit_seconds", 2.0) or 2.0),
            memory_limit_kb=int(spec.get("memory_limit_kb", 128000) or 128000),
        )
        if checkpoint is not None:
            args['checkpoint'] = checkpoint
        result = _judge0_execute_case(**args)
        return index, {
            "index": index,
            "visibility": "sample" if index <= sample_count else "hidden",
            "passed": bool(result["passed"]),
            "status": result["status"],
            "stdout": result["stdout"] if index <= sample_count else "",
            "stderr": result["stderr"] if index <= sample_count else "",
            "compile_output": result["compile_output"] if index <= sample_count else "",
            "time": result["time"],
            "memory": result["memory"],
        }

    with ThreadPoolExecutor(max_workers=min(3, len(tests))) as executor:
        futures = [
            executor.submit(run_one, index, case)
            for index, case in enumerate(tests, start=1)
        ]
        for future in as_completed(futures):
            index, result = future.result()
            results_by_index[index] = result

    results = [results_by_index[index] for index in sorted(results_by_index)]
    passed = sum(1 for result in results if result["passed"])
    return {
        "language": language,
        "passed": passed,
        "total": len(tests),
        "executed": len(results),
        "sample_count": sample_count,
        "hidden_count": max(0, len(tests) - sample_count),
        "compile_success": not any(result["compile_output"] for result in results),
        "results": results,
    }


def _fallback_questions(
    *,
    profile: StudentProfile,
    job: Job,
    focus: str,
    difficulty: str,
    count: int,
    previous: list[str],
    already: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Fill missing blueprint sections with deterministic, role-grounded items."""

    if count < FULL_MOCK_QUESTION_COUNT:
        existing = [*previous, *(item["question"] for item in (already or []))]
        skills = [str(x).strip() for x in (job.required_skills or []) if str(x).strip()]
        if not skills:
            skills = [str(x).strip() for x in (profile.skills or []) if str(x).strip()]
        skills = skills[:10] or ["the core skills required for this role"]
        pool: list[tuple[str, str]] = []
        for skill in skills:
            pool.extend([
                (f"For the {job.title} role, describe a practical task where you would use {skill}. How would you verify that your solution works correctly?", "technical"),
                (f"Suppose a task involving {skill} is failing in a project relevant to {job.title}. Walk through how you would diagnose the problem, choose a fix, and check for regressions.", "technical"),
            ])
        pool.extend([
            (f"You are given an unfamiliar task in the {job.title} role with incomplete requirements. How would you clarify the problem and plan your first steps?", "situational"),
            ("Tell me about a time you had to learn a technical concept quickly. What did you do and what was the outcome?", "behavioral"),
            (f"Why are you interested in the {job.title} opportunity, based only on the responsibilities and skills you know about it?", "hr"),
        ])
        chosen: list[dict[str, Any]] = []

        def add_question(question: str, category: str) -> None:
            chosen.append({
                "question": question[:2000],
                "section": category if category != "hr" else "behavioral",
                "category": category,
                "difficulty": _difficulty_for(len(chosen) + 1, count, difficulty),
                "answer_type": "text",
                "options": [],
                "correct_answer": "",
            })

        # First preserve the stronger semantic de-duplication contract.
        for question, category in pool:
            if len(chosen) >= count:
                break
            if _too_similar(question, [*existing, *(x["question"] for x in chosen)]):
                continue
            add_question(question, category)

        # A provider outage must never deadlock practice generation after the small
        # reviewed pool has been exhausted or prior sessions cover the same prompts.
        # These continuity prompts are bounded, role-grounded and use exact duplicate
        # protection rather than an unbounded semantic-similarity retry loop.
        continuity = [
            ("What input or boundary case would you test first for a {role} task using {skill}, and why?", "technical"),
            ("Which log, metric or observable signal would you inspect first when a {skill} change behaves unexpectedly in a {role} task?", "technical"),
            ("How would you separate a symptom from the root cause before changing code that uses {skill}?", "technical"),
            ("Describe a safe rollback plan for a {role} change involving {skill}. What would trigger the rollback?", "situational"),
            ("How would you verify data integrity before and after a change involving {skill}?", "technical"),
            ("What security or access-control risk would you review in a {role} task involving {skill}?", "technical"),
            ("How would you investigate a performance regression in a component that uses {skill}?", "technical"),
            ("A reviewer disagrees with your {skill} implementation. How would you compare the alternatives and decide what to change?", "behavioral"),
            ("What would you automate in the test or release process for a recurring {skill} task, and what would remain manual?", "technical"),
            ("How would you explain a {skill} trade-off to a teammate who needs the business impact rather than implementation detail?", "communication"),
            ("You receive incomplete requirements for a {skill} task. Which questions would you ask before implementation?", "situational"),
            ("What failure mode would you deliberately reproduce before claiming a {skill} fix is complete?", "technical"),
            ("How would you review another engineer's {skill} change for correctness and regression risk?", "technical"),
            ("What evidence would convince you that a {skill} change is ready for release in this {role} role?", "technical"),
            ("After shipping a {skill} change, what would you monitor and how would you respond to an unexpected signal?", "situational"),
        ]
        used_norms = {
            _question_norm(text)
            for text in [*existing, *(item["question"] for item in chosen)]
            if _question_norm(text)
        }
        sequence = 0
        max_attempts = max(60, count * 8)
        while len(chosen) < count and sequence < max_attempts:
            template, category = continuity[sequence % len(continuity)]
            skill = skills[sequence % len(skills)]
            checkpoint = len(previous) + sequence + 1
            question = (
                f"Practice checkpoint {checkpoint}: "
                + template.format(role=job.title, skill=skill)
            )
            sequence += 1
            normalized = _question_norm(question)
            if not normalized or normalized in used_norms:
                continue
            used_norms.add(normalized)
            add_question(question, category)

        if len(chosen) != count:
            raise HTTPException(502, "Could not build the complete practice question set")
        return chosen

    existing_items = already or []
    existing_text = [*previous, *(item["question"] for item in existing_items)]
    targets = {key: target for key, _, target in ASSESSMENT_BLUEPRINT}
    section_counts = {key: 0 for key in targets}
    for item in existing_items:
        section = str(item.get("section", "")).strip().lower()
        if section in section_counts:
            section_counts[section] += 1

    skills = [str(x).strip() for x in (job.required_skills or []) if str(x).strip()]
    if not skills:
        skills = [str(x).strip() for x in (profile.skills or []) if str(x).strip()]
    skills = skills[:12] or ["the core skills required for this role"]

    objective = {
        "quantitative": [
            ("A placement test has 80 questions and a candidate attempts 68. What percentage was attempted?", ["75%", "80%", "85%", "90%"], "85%"),
            ("A stipend rises from 20,000 to 23,000. What is the percentage increase?", ["10%", "12%", "15%", "18%"], "15%"),
            ("Five students work for 12 hours at the same rate. How many student-hours of work is that?", ["17", "48", "60", "72"], "60"),
            ("The ratio of technical to HR items is 3:2. If there are 30 technical items, how many HR items are there?", ["12", "18", "20", "24"], "20"),
            ("A score rises from 64 to 80. What is the absolute increase?", ["12", "14", "16", "20"], "16"),
            ("Three of eight candidates clear a round. What percentage is that?", ["27.5%", "32.5%", "37.5%", "42.5%"], "37.5%"),
            ("What is the average of 72, 78, 84 and 86?", ["78", "79", "80", "81"], "80"),
            ("A team completes 3/5 of a task. What percentage remains?", ["20%", "30%", "40%", "60%"], "40%"),
        ],
        "logical": [
            ("All backend engineers in a team know APIs. Which statement must be true?", ["All API engineers are backend engineers", "All backend engineers know APIs", "All backend engineers know SQL", "No API engineer knows SQL"], "All backend engineers know APIs"),
            ("Complete the sequence: 3, 6, 12, 24, ?", ["30", "36", "42", "48"], "48"),
            ("If A is before B and B is before C, which must be true?", ["C is before A", "A is before C", "B is after C", "A and C are simultaneous"], "A is before C"),
            ("A candidate must choose SQL and exactly one of Python or Java. Which combination is valid?", ["Python + Java", "SQL only", "Python + SQL", "Java only"], "Python + SQL"),
            ("Find the odd one out.", ["API", "Database", "Operating System", "Resume"], "Resume"),
            ("If every passed coding test implies technical eligibility and Priya passed coding, what follows?", ["Priya is technically eligible", "Priya is hired", "Priya passed HR", "Nothing follows"], "Priya is technically eligible"),
            ("Arrange from smallest to largest.", ["0.25, 40%, 1/2, 0.75", "40%, 0.25, 1/2, 0.75", "0.25, 1/2, 40%, 0.75", "1/2, 0.25, 40%, 0.75"], "0.25, 40%, 1/2, 0.75"),
            ("If X is greater than Y and Y equals Z, which is true?", ["X < Z", "X = Z", "X > Z", "Cannot compare"], "X > Z"),
        ],
        "communication": [
            ("Choose the most professional sentence.", ["Send me the file ASAP.", "Could you please share the file by 3 PM so I can complete the review?", "Need file now.", "You forgot the file."], "Could you please share the file by 3 PM so I can complete the review?"),
            ("Which response best demonstrates active listening?", ["Changing the topic", "Repeating words without context", "Summarising the concern before responding", "Speaking for longer"], "Summarising the concern before responding"),
            ("Which opening is usually strongest for a concise interview answer?", ["A direct response to the question", "A long personal history", "An unrelated example", "An apology"], "A direct response to the question"),
            ("Which phrase communicates uncertainty most clearly?", ["I definitely know, maybe.", "Based on the information available, my current assumption is…", "Whatever works.", "I guess so."], "Based on the information available, my current assumption is…"),
            ("Which framework is commonly useful for behavioural answers?", ["STAR", "FIFO", "HTTP", "CRUD"], "STAR"),
            ("Which response is clearest when you need clarification?", ["I do not know.", "Could you clarify whether you want the technical approach or the business impact first?", "Anything is fine.", "Skip it."], "Could you clarify whether you want the technical approach or the business impact first?"),
        ],
    }

    # Reviewed baseline knowledge items keep provider outages from changing
    # technical knowledge into essays. Executable coding remains separate.
    objective["technical"] = [
        ("Which SQL clause filters grouped aggregate results?", ["WHERE", "HAVING", "ORDER BY", "LIMIT"], "HAVING"),
        ("Which database constraint uniquely identifies each row?", ["DEFAULT", "CHECK", "PRIMARY KEY", "FOREIGN KEY"], "PRIMARY KEY"),
        ("Which HTTP method is intended to retrieve a resource without changing it?", ["POST", "PATCH", "DELETE", "GET"], "GET"),
        ("Which data structure follows first-in, first-out ordering?", ["Stack", "Queue", "Tree", "Set"], "Queue"),
        ("What is the worst-case time complexity of binary search on a sorted array of n items?", ["O(1)", "O(log n)", "O(n)", "O(n squared)"], "O(log n)"),
        ("Which property of a database transaction means it completes entirely or has no effect?", ["Atomicity", "Durability", "Availability", "Replication"], "Atomicity"),
        ("Which practice best prevents SQL injection when inserting user-supplied values?", ["Concatenating strings", "Hiding error messages", "Using parameterized queries", "Removing spaces"], "Using parameterized queries"),
        ("Which test checks that a change has not broken previously working behavior?", ["Regression test", "Load test", "Usability test", "Smoke alarm"], "Regression test"),
    ]
    objective["programming"] = [
        ("A loop visits each of n items once and performs constant work per item. What is its time complexity?", ["O(1)", "O(log n)", "O(n)", "O(n squared)"], "O(n)"),
        ("An array has n elements and uses zero-based indexing. Which is its final valid index?", ["n", "n - 1", "n + 1", "1"], "n - 1"),
        ("Which condition is essential for a recursive function to terminate?", ["A global variable", "A reachable base case", "A print statement", "Two nested loops"], "A reachable base case"),
        ("A function should reject a negative quantity. Which boundary inputs best exercise that condition?", ["Only 100", "Only 1", "-1, 0 and 1", "Only very large positive values"], "-1, 0 and 1"),
        ("Which debugging step best distinguishes a reproducible defect from an assumption?", ["Rewrite everything", "Create a minimal failing test", "Ignore the logs", "Change several settings together"], "Create a minimal failing test"),
        ("Two workers read and update the same counter simultaneously and an increment is lost. What is this problem called?", ["Syntax error", "Race condition", "Dead code", "Type inference"], "Race condition"),
    ]

    applied_templates = {
        "technical": [
            "For the {role} role, explain a practical use of {skill} and how you would validate the result.",
            "A production task involving {skill} is failing. Describe how you would isolate the cause and verify a safe fix.",
            "Explain one important trade-off you would consider when using {skill} in a real {role} task.",
            "How would you test a feature involving {skill} before release?",
            "Describe a failure mode related to {skill} that a {role} should anticipate.",
            "How would you explain a design decision involving {skill} to a technical reviewer?",
            "What evidence would you collect before changing an implementation that depends on {skill}?",
            "How would you improve the reliability or maintainability of a solution that uses {skill}?",
        ],
        "programming": [
            "Code using {skill} works for normal inputs but fails on edge cases. Describe a disciplined debugging sequence.",
            "How would you review code involving {skill} for correctness, readability and regression risk?",
            "Explain how you would design tests for a function or module using {skill}.",
            "A change involving {skill} makes the system slower. How would you measure and investigate the regression?",
            "How would you handle invalid or unexpected input in an implementation involving {skill}?",
            "Describe how you would refactor a working but difficult-to-maintain implementation involving {skill}.",
        ],
        "coding": [
            "Design an algorithm for a role-relevant data-processing task. Explain the data structure, time complexity, edge cases and tests.",
            "Given a large collection of records with duplicates, describe an efficient approach to identify and remove duplicates while preserving required ordering.",
        ],
        "resume": [
            "Choose one project or skill from your resume that is relevant to {role}. Explain your exact contribution and the evidence of the outcome.",
            "Describe the hardest technical decision in one project on your resume and why you chose that approach.",
            "Pick one resume claim you would expect an interviewer to challenge. Defend it with specific evidence you can personally explain.",
            "Describe one project limitation or mistake from your experience and what you would change now.",
        ],
        "behavioral": [
            "Describe a time you received difficult feedback. What action did you take and what changed afterward?",
            "Give a specific example of a disagreement in a team. How did you help move the work forward?",
            "Describe a time you had to learn something quickly to complete a task. What was your method and result?",
            "Tell me about a mistake you made in a project or assignment. How did you detect, correct and prevent it?",
        ],
        "role": [
            "Based only on the known requirements of the {role} opportunity, which capability would you prioritise in your first 30 days and why?",
            "Which stated requirement of the {role} opportunity best matches your current background, and what evidence supports that match?",
        ],
        "situational": [
            "A deadline is close and you discover a defect that could affect users. What would you do next and how would you communicate the risk?",
            "You receive an ambiguous task in the {role} role. How would you clarify requirements, plan the work and verify completion?",
        ],
    }

    chosen = []
    for section, _, target in ASSESSMENT_BLUEPRINT:
        missing = max(0, target - section_counts.get(section, 0))
        if section == "coding":
            for item in _coding_question_bank()[:missing]:
                chosen.append(item)
            continue
        if section in objective:
            for question, options, correct in objective[section][:missing]:
                chosen.append({
                    "question": question,
                    "section": section,
                    "category": section,
                    "difficulty": _difficulty_for(len(chosen) + 1, FULL_MOCK_QUESTION_COUNT, difficulty),
                    "answer_type": "mcq",
                    "options": options,
                    "correct_answer": correct,
                })
            continue

        templates = applied_templates.get(section, [])
        for index in range(missing):
            template = templates[index % len(templates)]
            skill = skills[index % len(skills)]
            question = template.format(role=job.title, skill=skill)
            if _too_similar(question, [*existing_text, *(item["question"] for item in chosen)]):
                question = f"{question} Focus scenario {index + 1}."
            chosen.append({
                "question": question[:2000],
                "section": section,
                "category": section,
                "difficulty": _difficulty_for(index + 1, max(missing, 1), difficulty),
                "answer_type": "video" if section == "behavioral" else "audio",
                "options": [],
                "correct_answer": "",
            })

    return chosen[:count]


def _generate_unique_questions(
    *,
    profile: StudentProfile,
    job: Job,
    focus: str,
    difficulty: str,
    count: int,
    previous: list[str],
    evidence_context: list[dict[str, Any]] | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Generate one fast AI batch, then fill any gap with a grounded local safety net."""
    started = time.perf_counter()
    if is_zensar_practice(job):
        if count != FULL_MOCK_QUESTION_COUNT:
            raise HTTPException(422, 'Zensar practice uses the full 50-question proctored assessment.')
        base = _fallback_questions(profile=profile, job=job, focus=focus, difficulty=difficulty, count=count, previous=[])
        return build_questions(base), {'generation_mode':'curated_practice','provider':'local','model':ZENSAR_VERSION,'generation_ms':round((time.perf_counter()-started)*1000)}
    accepted: list[dict[str, Any]] = []
    generation_mode = "resilient_fallback"
    provider = "local"
    model = "role-grounded-v1"

    try:
        prompt_count = count if count == FULL_MOCK_QUESTION_COUNT else count + (2 if count >= 5 else 1)
        prompt = _question_prompt(
            profile=profile,
            job=job,
            focus=focus,
            difficulty=difficulty,
            count=prompt_count,
            avoid=previous,
            evidence_context=evidence_context,
        )
        raw = _call_interview_ai(prompt, max_output_tokens=7600 if count == FULL_MOCK_QUESTION_COUNT else 1800, fast=True)
        data = extract_json_from_response(raw)
        source = data.get("questions", []) if isinstance(data, dict) else []
        target_map = {key: target for key, _, target in ASSESSMENT_BLUEPRINT}
        section_counts = {key: 0 for key in target_map}
        if isinstance(source, list):
            for item in source:
                if not isinstance(item, dict):
                    continue
                question = str(item.get("question", "")).strip()
                if not question or _too_similar(question, [*previous, *(x["question"] for x in accepted)]):
                    continue
                category = str(item.get("category", "interview")).strip().lower()
                if count == FULL_MOCK_QUESTION_COUNT:
                    section = str(item.get("section", item.get("category", "technical"))).strip().lower()
                    allowed_sections = {key for key, _, _ in ASSESSMENT_BLUEPRINT}
                    if section not in allowed_sections or section_counts[section] >= target_map[section]:
                        continue
                    # Coding items are generated from a server-owned executable bank so
                    # hidden tests and correctness criteria cannot be hallucinated by AI.
                    if section == "coding":
                        continue
                    category = str(item.get("category", section)).strip().lower() or section
                else:
                    section = category if category in {"technical", "behavioral", "situational", "communication"} else "technical"
                    if category not in {"technical", "behavioral", "hr", "situational", "communication"}:
                        category = "interview"
                q_difficulty = str(item.get("difficulty", difficulty if difficulty != "mixed" else "medium")).strip().lower()
                if q_difficulty not in {"easy", "medium", "hard"}:
                    q_difficulty = _difficulty_for(len(accepted) + 1, count, difficulty)
                options = [str(x).strip()[:1000] for x in (item.get("options") or [])[:4]] if count == FULL_MOCK_QUESTION_COUNT else []
                options = [option for option in options if option]
                raw_correct = str(item.get("correct_answer", ""))[:1000]
                resolved_correct = _resolve_correct_option(options, raw_correct) if len(options) == 4 else ""
                objective_section = count == FULL_MOCK_QUESTION_COUNT and section in {"quantitative", "logical", "communication", "technical", "programming"}

                # Objective sections are contractually MCQ-only. Reject malformed AI items
                # instead of silently degrading them to a text box; deterministic fallback
                # will fill the missing quota with four-option, server-keyed questions.
                if objective_section and (len(options) != 4 or len({option.casefold().strip() for option in options}) != 4 or not resolved_correct):
                    continue

                if count == FULL_MOCK_QUESTION_COUNT:
                    if objective_section:
                        answer_type = "mcq"
                    elif section == "behavioral":
                        answer_type = "video"
                    elif section in AUDIO_ASSESSMENT_SECTIONS:
                        answer_type = "audio"
                    else:
                        continue
                else:
                    answer_type = "text"
                correct_answer = resolved_correct if answer_type == "mcq" else ""
                if answer_type != "mcq":
                    options = []
                accepted.append({
                    "question": question[:2000],
                    "section": section,
                    "category": category,
                    "difficulty": q_difficulty,
                    "answer_type": answer_type,
                    "expected_answer_size": str(item.get("expected_answer_size", "")).strip().lower(),
                    "options": options,
                    "correct_answer": correct_answer,
                })
                if count == FULL_MOCK_QUESTION_COUNT:
                    section_counts[section] += 1
                if len(accepted) >= count:
                    break
        if accepted:
            generation_mode = "ai"
            provider = current_ai_provider()
            model = current_ai_model()
    except Exception as exc:
        LOGGER.warning("Mock interview live AI generation failed; using grounded fallback error_type=%s", type(exc).__name__)

    if len(accepted) < count:
        needed = count - len(accepted)
        fallback_count = count if count == FULL_MOCK_QUESTION_COUNT else needed
        fallback_items = _fallback_questions(
            profile=profile,
            job=job,
            focus=focus,
            difficulty=difficulty,
            count=fallback_count,
            previous=previous,
            already=accepted,
        )
        accepted.extend(fallback_items[:needed])
        generation_mode = "ai_plus_fallback" if provider != "local" else "resilient_fallback"

    ordered = (
        _order_full_assessment_items(accepted[:count])
        if count == FULL_MOCK_QUESTION_COUNT
        else accepted[:count]
    )
    if count == FULL_MOCK_QUESTION_COUNT:
        ordered = _apply_standard_assessment_response_contract(ordered)
    questions = [
        {"question_id": index, **item}
        for index, item in enumerate(ordered, start=1)
    ]
    metadata = {
        "generation_mode": generation_mode,
        "provider": provider,
        "model": model,
        "generation_ms": int((time.perf_counter() - started) * 1000),
        "grounding": (
            "approved opportunity + authorized student profile + bounded supportable PlaceAI evidence"
            if evidence_context else
            "approved opportunity + authorized student profile"
        ),
        "evidence_context_count": len(evidence_context or []),
    }
    LOGGER.info(
        "Mock interview generated mode=%s provider=%s model=%s questions=%s latency_ms=%s",
        generation_mode,
        provider,
        model,
        len(questions),
        metadata["generation_ms"],
    )
    return questions, metadata


def _inject_evidence_defence_question(
    questions: list[dict[str, Any]],
    *,
    job: Job,
    evidence_context: list[dict[str, Any]],
) -> int:
    """Replace one resume-defence item without changing the standardized blueprint."""
    if not evidence_context:
        return 0
    evidence = evidence_context[0]
    evidence_class = evidence.get("evidence_class")
    if evidence_class == "independently_assessed":
        question = (
            f"PlaceAI has a passed independent assessment record for {evidence.get('title', 'a technical concept')} "
            f"(assessment version {evidence.get('assessment_version') or 'recorded'}). Using a fresh example relevant "
            f"to the {job.title} role, explain the concept, the trade-off you would consider, and how you would "
            "verify your implementation. Do not rely on or reconstruct your prior assessment answer."
        )
    elif evidence_class == "simulated_workplace":
        ticket = evidence.get("ticket_id") or "the recorded ticket"
        question = (
            f"PlaceAI records completion of the simulated workplace ticket {ticket} in "
            f"{evidence.get('title', 'a workplace simulation')}. This was simulation, not employment. "
            f"For a fresh {job.title} scenario, explain how you would move from reproducing a similar defect "
            "to a safe fix, then respond to review feedback and verify regressions."
        )
    elif evidence_class == "project_contribution":
        question = (
            f"Your private PlaceAI Builder record shows the task '{evidence.get('title', 'project task')}' "
            f"in the project '{evidence.get('project_title') or 'private project'}'. Explain your actual contribution, "
            "separate what is student-recorded from what is independently verified, and describe what evidence you "
            f"would provide to substantiate the result in a {job.title} interview."
        )
    else:
        return 0

    resume_items = [
        item for item in questions
        if str(item.get("section", "")).strip().lower() == "resume"
    ]
    if not resume_items:
        return 0
    item = resume_items[-1]
    question_id = item.get("question_id")
    difficulty = str(item.get("difficulty", "hard")).strip().lower() or "hard"
    item.clear()
    item.update({
        "question_id": question_id,
        "question": question[:2000],
        "section": "resume",
        "category": "resume",
        "difficulty": difficulty,
        "answer_type": "audio",
        "expected_answer_size": "long",
        "options": [],
        "correct_answer": "",
        "evidence_grounding": {
            "evidence_class": evidence_class,
            "title": evidence.get("title"),
            "verification": evidence.get("verification"),
            "limitation": evidence.get("limitation"),
        },
    })
    return 1


@router.post("/start", dependencies=[Depends(student_ai_guard)])
def start_mock_interview_v2(
    body: MockInterviewStartV2,
    current_user: User = Depends(require_student_premium_access),
    db: Session = Depends(get_db),
):
    profile = _profile(current_user, db)
    job = _accessible_job(profile, body.job_id, db)
    if is_zensar_practice(job) and body.mode != 'assessment':
        raise HTTPException(422, 'Zensar practice requires the standard proctored assessment mode.')
    enforce_trial_demo_start(current_user, profile, job, db)
    previous = _previous_questions(profile, job, db)
    evidence_context = (
        []
        if body.mode != "assessment" or is_zensar_practice(job)
        else skill_passport.interview_evidence_context(db, current_user, limit=3)
    )
    questions, generation = _generate_unique_questions(
        profile=profile,
        job=job,
        focus=body.focus,
        difficulty=body.difficulty,
        count=body.question_count,
        previous=previous,
        evidence_context=evidence_context,
    )
    evidence_question_count = 0
    if body.mode == "assessment":
        evidence_question_count = _inject_evidence_defence_question(
            questions,
            job=job,
            evidence_context=evidence_context,
        )
        _apply_standard_assessment_response_contract(questions)
    interview = MockInterview(
        student_id=profile.id,
        job_id=job.id,
        questions_json=json.dumps(questions),
        answers_json="[]",
        evaluation_json=None,
        overall_score=None,
        overall_feedback=None,
    )
    db.add(interview)
    db.flush()
    if any(q.get("answer_type") == "video" or q.get("response_mode") for q in questions):
        db.add(HRRecording(interview_id=interview.id, expires_at=utcnow() + timedelta(days=hr_video.RETENTION_DAYS)))
    db.commit()
    db.refresh(interview)
    client_questions = [_client_question(item) for item in questions]
    return {
        "interview_id": interview.id,
        "job_id": job.id,
        "job_title": job.title,
        "company_name": company_label(job),
        "practice_notice": ZENSAR_NOTICE if is_zensar_practice(job) else None,
        "module_hr_avatar": body.mode == "assessment" and module_avatar_available(job),
        "focus": body.focus,
        "difficulty": body.difficulty,
        "mode": body.mode,
        "question_count": body.question_count,
        "assessment_blueprint": (
            [{"key": key, "label": label, "count": count} for key, label, count in ASSESSMENT_BLUEPRINT]
            if body.mode == "assessment" else []
        ),
        "questions": client_questions,
        "previous_questions_avoided": len(previous),
        "evidence_questioning": {
            "active": evidence_question_count > 0,
            "question_count": evidence_question_count,
            "records_considered": len(evidence_context),
            "evidence_classes": sorted({item.get("evidence_class") for item in evidence_context if item.get("evidence_class")}),
            "notice": (
                "Private PlaceAI evidence chose one defence question. The evidence record does not add score credit; your answer is evaluated normally."
                if evidence_question_count else
                "No supportable private PlaceAI evidence was used to replace an assessment question."
            ),
        },
        **generation,
    }



_BASELINE_STOPWORDS = {
    "the", "a", "an", "and", "or", "to", "of", "in", "for", "on", "with", "how",
    "what", "why", "would", "you", "your", "this", "that", "is", "are", "be", "as",
    "from", "role", "task", "work", "tell", "describe", "explain", "about",
}


def _evidence_terms(value: str) -> set[str]:
    return {
        token
        for token in re.findall(r"[a-z0-9+#.-]{2,}", (value or "").casefold())
        if token not in _BASELINE_STOPWORDS
    }


def _resilient_baseline_evaluation(
    *,
    issued: list[dict[str, Any]],
    submitted_by_id: dict[int, MockInterviewAnswerV2],
    job: Job,
) -> dict[str, Any]:
    """Return a conservative continuity score when the live evaluator is unavailable.

    This deliberately does NOT claim technical correctness. Scores only reflect observable
    answer completeness, structure, and lexical relevance to the issued question/role.
    """
    role_terms = _evidence_terms(
        " ".join([
            job.title or "",
            job.description or "",
            " ".join(str(x) for x in (job.required_skills or [])),
        ])
    )
    evaluations: list[dict[str, Any]] = []
    all_scores: list[int] = []
    relevance_scores: list[int] = []
    structure_scores: list[int] = []

    for item in issued:
        qid = item["question_id"]
        answer = submitted_by_id[qid].answer.strip()
        words = re.findall(r"\b[\w+#.-]+\b", answer)
        answer_terms = _evidence_terms(answer)
        question_terms = _evidence_terms(item["question"])
        role_hits = len(answer_terms & role_terms)
        question_hits = len(answer_terms & question_terms)
        sentence_count = len([part for part in re.split(r"[.!?]+", answer) if part.strip()])

        failure_reason = _obvious_answer_failure(item, answer)
        completeness = min(28, int(len(words) / 3.5))
        relevance = min(22, role_hits * 5 + question_hits * 3)
        structure = min(14, max(0, sentence_count - 1) * 4)
        if failure_reason:
            baseline = 0
            relevance = 0
            structure = 0
        else:
            baseline = min(72, completeness + relevance + structure)
            if question_hits == 0 and role_hits == 0:
                baseline = min(baseline, 12)
            elif len(words) < 12:
                baseline = min(baseline, 30)

        all_scores.append(baseline)
        relevance_scores.append(min(72, 32 + relevance + min(18, completeness)))
        structure_scores.append(min(72, 30 + structure + min(20, completeness)))

        missing_points: list[str] = []
        if len(words) < 40:
            missing_points.append("Add a more complete explanation with concrete steps or an example.")
        if role_hits == 0:
            missing_points.append("Connect the answer explicitly to the role or one of its stated required skills.")
        if question_hits == 0:
            missing_points.append("Address the specific wording of the question more directly.")
        missing_points.append("Technical correctness was not scored because the live AI evaluator was temporarily unavailable.")

        feedback = (
            failure_reason
            if failure_reason
            else (
                "Continuity-mode feedback: the answer was checked for completeness, structure and relevance to the "
                "issued question and approved role context. Technical correctness requires live AI evaluation."
            )
        )
        evaluations.append({
            "question_id": qid,
            "question": item["question"],
            "answer": answer,
            "score": baseline,
            "feedback": feedback,
            "missing_points": missing_points,
            "key_points": [
                "Answer the exact question first.",
                "Use a concrete example or step-by-step approach.",
                "Tie claims to the role requirements that are actually provided.",
            ],
            "better_answer_outline": "Direct answer → concrete example or method → validation/result → role relevance.",
            "ideal_answer": "",
        })

    overall = round(sum(all_scores) / len(all_scores)) if all_scores else 0
    relevance = round(sum(relevance_scores) / len(relevance_scores)) if relevance_scores else 0
    structure = round(sum(structure_scores) / len(structure_scores)) if structure_scores else 0
    return {
        "overall_score": overall,
        "overall_feedback": (
            "Live AI evaluation was temporarily unavailable. This continuity score measures only observable "
            "completeness, structure and role/question relevance; it does not validate technical correctness."
        ),
        "dimensions": {
            "relevance": relevance,
            "clarity": structure,
            "structure": structure,
            "language_precision": structure,
            "role_knowledge": overall,
            "problem_solving": overall,
            "professionalism": structure,
        },
        "strengths": ["The session was preserved instead of failing when the external AI evaluator was unavailable."],
        "improvements": ["Re-run live AI analysis later for technical-correctness feedback and richer coaching."],
        "weak_topics": [],
        "next_practice_plan": [
            "Strengthen each answer with a concrete example, explicit reasoning and a validation step.",
            "Use live AI analysis when available for technical-correctness and concept-level feedback.",
        ],
        "evaluations": evaluations,
        "disclaimer": (
            "Resilient baseline only: completeness/relevance signal, not a technical-correctness score, "
            "spoken-communication assessment, personality measure, or employability judgment."
        ),
    }



SECTION_LABELS = {key: label for key, label, _ in ASSESSMENT_BLUEPRINT}
SECTION_WEIGHTS = {
    "quantitative": 10,
    "logical": 10,
    "communication": 10,
    "technical": 20,
    "programming": 15,
    "coding": 15,
    "resume": 7,
    "behavioral": 5,
    "role": 5,
    "situational": 3,
}


def _normalized_choice(value: str) -> str:
    return re.sub(r"\s+", " ", (value or "").strip().casefold())


def _resolve_correct_option(options: list[str], raw_answer: str) -> str:
    raw = (raw_answer or "").strip()
    if not raw:
        return ""
    normalized = _normalized_choice(raw)
    for option in options:
        if _normalized_choice(option) == normalized:
            return option
    if len(raw) == 1 and raw.upper() in {"A", "B", "C", "D"}:
        index = ord(raw.upper()) - ord("A")
        if 0 <= index < len(options):
            return options[index]
    return ""


def _objective_evaluation(item: dict[str, Any], answer: str) -> dict[str, Any] | None:
    options = [str(x) for x in (item.get("options") or [])]
    correct = _resolve_correct_option(options, str(item.get("correct_answer", "")))
    if item.get("answer_type") != "mcq" or len(options) != 4 or not correct:
        return None
    is_correct = _normalized_choice(answer) == _normalized_choice(correct)
    return {
        "question_id": item["question_id"],
        "question": item["question"],
        "section": item.get("section") or item.get("category") or "interview",
        "category": item.get("category") or "interview",
        "difficulty": item.get("difficulty") or "mixed",
        "answer_type": "mcq",
        "answer": answer,
        "correct_answer": correct,
        "score": 100 if is_correct else 0,
        "verdict": "correct" if is_correct else "incorrect",
        "grading_method": "system",
        "rubric": {
            "correctness": 100 if is_correct else 0,
            "relevance": 100 if is_correct else 0,
            "reasoning": None,
            "completeness": 100 if is_correct else 0,
            "clarity": None,
        },
        "feedback": "Correct answer." if is_correct else "Incorrect answer.",
        "strengths": ["Selected the correct option."] if is_correct else [],
        "issues": [] if is_correct else ["The selected option does not match the server-side answer key."],
        "missing_points": [],
        "key_points": [f"Correct answer: {correct}"],
        "better_answer_outline": "",
        "ideal_answer": correct,
    }



_OBVIOUS_BAD_ANSWERS = {
    "anything", "test", "testing", "random", "asdf", "qwerty", "abc", "xyz",
    "nothing", "no idea", "idk", "i dont know", "i don't know", "skip", "na", "n/a",
}


def _obvious_answer_failure(item: dict[str, Any], answer: str) -> str | None:
    normalized = re.sub(r"\s+", " ", (answer or "").strip().casefold())
    words = re.findall(r"[a-z0-9+#.-]+", normalized)
    if not normalized:
        return "No substantive response was provided."
    if normalized in _OBVIOUS_BAD_ANSWERS:
        return "The response is a placeholder or explicit non-answer."
    if len(words) <= 2:
        return "The response is too short to address the question."
    # Consonant-only keyboard mashing is not evidence; do not apply this
    # English-specific check to responses containing non-ASCII letters.
    letters = re.sub(r"[^a-z]", "", normalized)
    if len(words) >= 3 and len(letters) >= 8 and not re.search(r"[aeiouy]", letters) and normalized.isascii():
        return "The response contains no meaningful answer to the question."
    if len(words) >= 4 and len(set(words)) / len(words) < 0.35:
        return "The response is predominantly repetitive and does not provide meaningful evidence."
    filler = {"anything", "whatever", "something", "stuff", "things", "random", "test", "okay", "ok"}
    if words and all(word in filler for word in words):
        return "The response contains generic filler rather than an answer to the question."
    return None


def _invalid_text_evaluation(item: dict[str, Any], answer: str, reason: str) -> dict[str, Any]:
    section = item.get("section") or item.get("category") or "interview"
    behavioral = section in {"resume", "behavioral", "role", "situational"}
    verdict = "weak" if behavioral else "insufficient"
    return {
        "question_id": item["question_id"],
        "question": item["question"],
        "section": section,
        "category": item.get("category") or section,
        "difficulty": item.get("difficulty") or "mixed",
        "answer_type": "text",
        "answer": answer,
        "correct_answer": "",
        "score": 0,
        "verdict": verdict,
        "grading_method": "system_relevance_gate",
        "rubric": {
            "correctness": 0,
            "relevance": 0,
            "reasoning": 0,
            "completeness": 0,
            "clarity": 0,
        },
        "feedback": reason + " No communication or clarity credit is awarded when the response does not answer the question.",
        "strengths": [],
        "issues": [reason],
        "missing_points": ["Answer the exact question with relevant reasoning, evidence or an example."],
        "key_points": [],
        "better_answer_outline": "Direct answer → relevant reasoning/evidence → example or validation.",
        "ideal_answer": "",
    }


def _code_review_with_ai(
    *,
    item: dict[str, Any],
    language: str,
    source_code: str,
    execution: dict[str, Any],
) -> dict[str, Any]:
    prompt = f"""
{PROMPT_GUARDRAIL}

You are PlaceAI's senior code reviewer. The execution engine is authoritative for correctness.
Do NOT override, reinterpret or contradict the test-case result. Review only code quality:
algorithmic complexity, data-structure choice, edge cases visible in the code, readability,
maintainability and whether the implementation matches the stated target complexity.

Return ONLY JSON:
{{
  "complexity_analysis":"...",
  "quality_score":0,
  "strengths":["..."],
  "issues":["..."],
  "improvement":"..."
}}

QUESTION
{item["question"]}

LANGUAGE
{language}

EXECUTION SUMMARY
Passed {execution["passed"]} of {execution["total"]} tests.
Compile success: {execution["compile_success"]}

SOURCE CODE
{source_code[:20000]}
"""
    try:
        raw = _call_interview_ai(prompt, max_output_tokens=1800, fast=False)
        data = extract_json_from_response(raw)
        if not isinstance(data, dict):
            raise ValueError("Invalid code-review payload")
        return {
            "complexity_analysis": str(data.get("complexity_analysis", ""))[:3000],
            "quality_score": _clamp_score(data.get("quality_score")),
            "strengths": [str(x)[:800] for x in (data.get("strengths") or [])[:6]],
            "issues": [str(x)[:800] for x in (data.get("issues") or [])[:6]],
            "improvement": str(data.get("improvement", ""))[:3000],
            "provider": current_ai_provider(),
            "model": current_ai_model(),
        }
    except Exception as exc:
        LOGGER.warning("AI code review unavailable error_type=%s", type(exc).__name__)
        return {
            "complexity_analysis": "AI code-quality review was unavailable. Correctness remains based on executed test cases.",
            "quality_score": 0,
            "strengths": [],
            "issues": [],
            "improvement": "Review algorithmic complexity, edge cases and readability before the next attempt.",
            "provider": "unavailable",
            "model": "",
        }


def _coding_evaluation(item: dict[str, Any], answer: str, *, checkpoint=None) -> dict[str, Any]:
    language, source_code = _parse_code_answer(answer)
    execution = _run_code_tests(
        item=item,
        language=language,
        source_code=source_code,
        include_hidden=True,
        checkpoint=checkpoint,
    )
    total = max(1, int(execution["total"]))
    score = round(100 * int(execution["passed"]) / total)
    if execution["passed"] == total and execution["compile_success"]:
        verdict = "correct"
    elif execution["passed"] > 0 and execution["compile_success"]:
        verdict = "partially_correct"
    else:
        verdict = "incorrect"

    review = _code_review_with_ai(
        item=item,
        language=language,
        source_code=source_code,
        execution=execution,
    )
    feedback = (
        f'Code execution: {execution["passed"]}/{execution["total"]} test cases passed. '
        + ("Compilation succeeded." if execution["compile_success"] else "Compilation failed.")
    )
    if review.get("complexity_analysis"):
        feedback += " " + str(review["complexity_analysis"])

    return {
        "question_id": item["question_id"],
        "question": item["question"],
        "section": "coding",
        "category": "coding",
        "difficulty": item.get("difficulty") or "mixed",
        "answer_type": "code",
        "answer": json.dumps({"language": language, "source_code": source_code}),
        "correct_answer": "",
        "score": score,
        "verdict": verdict,
        "grading_method": "code_execution",
        "rubric": {
            "correctness": score,
            "relevance": score,
            "reasoning": review.get("quality_score", 0),
            "completeness": score,
            "clarity": review.get("quality_score", 0),
        },
        "feedback": feedback,
        "strengths": review.get("strengths", []),
        "issues": review.get("issues", []),
        "missing_points": (
            [] if score == 100
            else [f'{execution["total"] - execution["passed"]} test case(s) still fail.']
        ),
        "key_points": [
            f'Language: {CODE_LANGUAGES[language]["label"]}',
            f'Test cases passed: {execution["passed"]}/{execution["total"]}',
            "Correctness score is determined by sandbox execution, not AI opinion.",
        ],
        "better_answer_outline": review.get("improvement", ""),
        "ideal_answer": "",
        "execution": {
            "language": language,
            "passed": execution["passed"],
            "total": execution["total"],
            "sample_count": execution["sample_count"],
            "hidden_count": execution["hidden_count"],
            "compile_success": execution["compile_success"],
            "results": execution["results"],
        },
        "code_review": review,
    }


def _subjective_prompt(
    *,
    profile: StudentProfile,
    job: Job,
    items: list[dict[str, Any]],
) -> str:
    payload = [
        {
            "question_id": item["question_id"],
            "section": item.get("section"),
            "category": item.get("category"),
            "difficulty": item.get("difficulty"),
            "question": item["question"],
            "answer": item["answer"],
        }
        for item in items
    ]
    return f"""
{PROMPT_GUARDRAIL}

You are PlaceAI's senior assessment evaluator. Grade EACH candidate response independently against the exact question.
This is a scoring task, not encouragement. A fluent but irrelevant, fabricated, vague, nonsensical, evasive or technically
wrong answer must receive a low score. Never infer unstated facts. Do not give credit merely for length or vocabulary.

For technical/programming/coding questions use this rubric:
- factual/technical correctness: 45%
- direct relevance to the question: 15%
- reasoning / method / trade-offs: 15%
- completeness and edge cases: 10%
- concrete evidence / validation / examples: 10%
- clarity and precision: 5%

For resume/behavioral/role/situational questions use this rubric:
- direct relevance: 20%
- specific evidence or scenario detail: 25%
- ownership / credibility / consistency: 20%
- reasoning and decision quality: 15%
- structure and completeness: 10%
- role fit / reflection / clarity: 10%

Score 0-100. Use these verdicts only:
- correct: substantively correct and complete enough for the question
- partially_correct: meaningful correct content but material gaps/errors remain
- incorrect: substantively wrong, irrelevant, contradictory or unsupported
- insufficient: too little meaningful evidence to evaluate
- strong: high-quality behavioral/resume/role response with specific credible evidence
- acceptable: adequate behavioral/resume/role response but improvable
- weak: vague/generic behavioral/resume/role response with limited evidence

IMPORTANT:
- First decide whether the response actually answers THIS question. Semantic relevance is a gate, not a bonus.
- Random text, repeated words, placeholders such as "anything", gibberish, generic filler, evasive text, or an unrelated answer
  must score 0-10. Communication quality must NOT rescue an irrelevant response.
- If relevance is below 25/100, overall score must be <=15 and clarity must be <=15.
- For technical/programming responses, if technical correctness is below 25/100, overall score must be <=25.
- A polished but wrong answer is still wrong. A grammatically strong non-answer earns no communication credit.
- Do not reward claims that are not supported by the candidate context or answer.
- The score must reflect the response to THIS question, not an overall impression of the candidate.
- A question may reference a server-grounded prior PlaceAI evidence record. The existence of that record earns ZERO score credit.
  Grade only what the candidate demonstrates in the CURRENT answer; do not assume prior evidence proves the answer is correct.
- Give actionable feedback and an example strong answer/solution, but never invent the candidate's personal experience.
  For behavioral/resume questions, provide a reusable structure/example with explicit placeholders rather than fabricated history.

Return ONLY valid JSON:
{{
  "evaluations": [
    {{
      "question_id": 1,
      "score": 0,
      "verdict": "correct|partially_correct|incorrect|insufficient|strong|acceptable|weak",
      "rubric": {{
        "correctness": 0,
        "relevance": 0,
        "reasoning": 0,
        "completeness": 0,
        "clarity": 0
      }},
      "feedback": "...",
      "strengths": ["..."],
      "issues": ["..."],
      "missing_points": ["..."],
      "key_points": ["..."],
      "better_answer_outline": "...",
      "ideal_answer": "..."
    }}
  ]
}}

ROLE
Title: {job.title}
Description: {job.description[:7000]}
Required skills: {json.dumps(job.required_skills, ensure_ascii=False)}

AUTHORIZED CANDIDATE CONTEXT
{json.dumps(_candidate_context(profile), ensure_ascii=False, indent=2)[:12000]}

RESPONSES TO GRADE
{json.dumps(payload, ensure_ascii=False, indent=2)[:44000]}
"""


def _evaluate_subjective_with_ai(
    *,
    profile: StudentProfile,
    job: Job,
    items: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    if not items:
        return [], {"provider": "system", "model": "answer-key", "batches": 0}

    # One complete pass gives the model the strongest cross-question context while every
    # score remains question-local. If that fails, retry in smaller batches rather than
    # fabricating a lexical "correctness" score.
    batches = [items]
    results: list[dict[str, Any]] = []
    provider = "unknown"
    model = "unknown"
    try:
        raw = _call_interview_ai(
            _subjective_prompt(profile=profile, job=job, items=items),
            max_output_tokens=9000,
            fast=False,
        )
        data = extract_json_from_response(raw)
        source = data.get("evaluations", []) if isinstance(data, dict) else []
        if not isinstance(source, list):
            raise ValueError("AI evaluator returned no evaluations")
        results = [item for item in source if isinstance(item, dict)]
        provider = current_ai_provider()
        model = current_ai_model()
    except Exception as first_exc:
        LOGGER.warning(
            "Full subjective assessment evaluation failed; retrying in batches error_type=%s",
            type(first_exc).__name__,
        )
        results = []
        batches = [items[index:index + 8] for index in range(0, len(items), 8)]
        for batch in batches:
            try:
                raw = _call_interview_ai(
                    _subjective_prompt(profile=profile, job=job, items=batch),
                    max_output_tokens=5200,
                    fast=False,
                )
                data = extract_json_from_response(raw)
                source = data.get("evaluations", []) if isinstance(data, dict) else []
                if not isinstance(source, list):
                    raise ValueError("AI evaluator returned no batch evaluations")
                results.extend(item for item in source if isinstance(item, dict))
                provider = current_ai_provider()
                model = current_ai_model()
            except Exception as batch_exc:
                LOGGER.warning(
                    "Subjective evaluation batch failed error_type=%s question_ids=%s",
                    type(batch_exc).__name__,
                    [item["question_id"] for item in batch],
                )

    normalized: list[dict[str, Any]] = []
    allowed_verdicts = {
        "correct", "partially_correct", "incorrect", "insufficient",
        "strong", "acceptable", "weak",
    }
    by_id = {
        int(item.get("question_id")): item
        for item in results
        if str(item.get("question_id", "")).isdigit()
    }
    for item in items:
        qid = item["question_id"]
        source = by_id.get(qid)
        if not source:
            continue
        verdict = str(source.get("verdict", "insufficient")).strip().lower()
        if verdict not in allowed_verdicts:
            verdict = "insufficient"
        rubric_raw = source.get("rubric") if isinstance(source.get("rubric"), dict) else {}
        rubric = {
            "correctness": _clamp_score(rubric_raw.get("correctness")),
            "relevance": _clamp_score(rubric_raw.get("relevance")),
            "reasoning": _clamp_score(rubric_raw.get("reasoning")),
            "completeness": _clamp_score(rubric_raw.get("completeness")),
            "clarity": _clamp_score(rubric_raw.get("clarity")),
        }
        score = _clamp_score(source.get("score"))
        section = item.get("section") or item.get("category") or "interview"

        # Deterministic post-validation: model fluency can never override semantic failure.
        if rubric["relevance"] < 25:
            score = min(score, 15)
            rubric["clarity"] = min(rubric["clarity"], 15)
            verdict = "weak" if section in {"resume", "behavioral", "role", "situational"} else "incorrect"
        if section in {"technical", "programming"} and rubric["correctness"] < 25:
            score = min(score, 25)
            if verdict in {"correct", "strong", "acceptable"}:
                verdict = "incorrect"
        if verdict in {"incorrect", "insufficient", "weak"}:
            score = min(score, 25)

        normalized.append({
            "question_id": qid,
            "question": item["question"],
            "section": section,
            "category": item.get("category") or "interview",
            "difficulty": item.get("difficulty") or "mixed",
            "answer_type": "text",
            "answer": item["answer"],
            "correct_answer": "",
            "score": score,
            "verdict": verdict,
            "grading_method": "ai",
            "rubric": rubric,
            "feedback": str(source.get("feedback", ""))[:5000],
            "strengths": [str(x)[:1000] for x in (source.get("strengths") or [])[:8]],
            "issues": [str(x)[:1000] for x in (source.get("issues") or [])[:8]],
            "missing_points": [str(x)[:1000] for x in (source.get("missing_points") or [])[:10]],
            "key_points": [str(x)[:1000] for x in (source.get("key_points") or [])[:10]],
            "better_answer_outline": str(source.get("better_answer_outline", ""))[:5000],
            "ideal_answer": str(source.get("ideal_answer", ""))[:7000],
        })
    return normalized, {"provider": provider, "model": model, "batches": len(batches)}


def _verdict_bucket(verdict: str) -> str:
    if verdict in {"correct", "strong"}:
        return "correct"
    if verdict in {"partially_correct", "acceptable"}:
        return "partial"
    if verdict in {"incorrect", "weak"}:
        return "incorrect"
    return "insufficient"


def _build_assessment_result(
    *,
    evaluations: list[dict[str, Any]],
    issued: list[dict[str, Any]],
    ai_meta: dict[str, Any],
) -> dict[str, Any]:
    by_id = {item["question_id"]: item for item in evaluations}
    section_rows = []
    section_scores: dict[str, int] = {}
    total_correct = total_partial = total_incorrect = total_insufficient = 0
    system_graded = ai_graded = code_graded = 0
    coding_tests_passed = coding_tests_total = 0

    for key, label, _ in ASSESSMENT_BLUEPRINT:
        section_evals = [item for item in evaluations if item.get("section") == key]
        if not section_evals:
            continue
        score = round(sum(item["score"] for item in section_evals) / len(section_evals))
        section_scores[key] = score
        counts = {"correct": 0, "partial": 0, "incorrect": 0, "insufficient": 0}
        for item in section_evals:
            counts[_verdict_bucket(item.get("verdict", "insufficient"))] += 1
            if item.get("grading_method") in {"system", "system_relevance_gate"}:
                system_graded += 1
            elif item.get("grading_method") in {"ai", "ai_video", "ai_audio"}:
                ai_graded += 1
            elif item.get("grading_method") == "code_execution":
                code_graded += 1
                execution = item.get("execution") if isinstance(item.get("execution"), dict) else {}
                coding_tests_passed += int(execution.get("passed", 0) or 0)
                coding_tests_total += int(execution.get("total", 0) or 0)
        total_correct += counts["correct"]
        total_partial += counts["partial"]
        total_incorrect += counts["incorrect"]
        total_insufficient += counts["insufficient"]
        section_rows.append({
            "key": key,
            "label": label,
            "score": score,
            "questions": len(section_evals),
            **counts,
        })

    missing_ids = [item["question_id"] for item in issued if item["question_id"] not in by_id]
    analysis_complete = not missing_ids
    raw_score = (
        round(sum(item["score"] for item in evaluations) / len(evaluations))
        if evaluations else 0
    )

    weighted_total = 0.0
    applied_weight = 0
    for section, score in section_scores.items():
        weight = SECTION_WEIGHTS.get(section, 0)
        weighted_total += score * weight
        applied_weight += weight
    readiness_index = (
        round(weighted_total / applied_weight)
        if len(issued) == FULL_MOCK_QUESTION_COUNT and applied_weight
        else raw_score
    )

    strongest = sorted(section_rows, key=lambda row: row["score"], reverse=True)[:3]
    weakest = sorted(section_rows, key=lambda row: row["score"])[:3]
    strengths = [
        f'{row["label"]}: {row["score"]}/100 across {row["questions"]} evaluated item(s).'
        for row in strongest
    ]
    improvements = [
        f'{row["label"]}: {row["score"]}/100 — prioritize this section in the next practice cycle.'
        for row in weakest
    ]
    weak_topics = [row["label"] for row in weakest if row["score"] < 70]
    next_plan = [
        f'Review the {row["label"]} question-level feedback, then complete a targeted drill before the next full mock.'
        for row in weakest
    ]

    objective_items = [item for item in evaluations if item.get("grading_method") == "system"]
    subjective_items = [item for item in evaluations if item.get("grading_method") in {"ai", "ai_video", "ai_audio", "system_relevance_gate"}]
    objective_accuracy = (
        round(100 * sum(item["score"] == 100 for item in objective_items) / len(objective_items))
        if objective_items else None
    )
    subjective_average = (
        round(sum(item["score"] for item in subjective_items) / len(subjective_items))
        if subjective_items else None
    )

    overall_feedback = (
        f'PlaceAI evaluated {len(evaluations)} of {len(issued)} responses question-by-question. '
        f'{total_correct} were correct/strong, {total_partial} partial/acceptable, '
        f'{total_incorrect} incorrect/weak, and {total_insufficient} insufficient.'
    )
    if not analysis_complete:
        overall_feedback += (
            f' {len(missing_ids)} open-ended response(s) could not be AI-evaluated, so the final overall score is withheld.'
        )

    return {
        "analysis_status": "complete" if analysis_complete else "incomplete",
        "overall_score": readiness_index if analysis_complete else None,
        "raw_assessment_score": raw_score if analysis_complete else None,
        "overall_feedback": overall_feedback,
        "score_summary": {
            "total_questions": len(issued),
            "evaluated_questions": len(evaluations),
            "correct": total_correct,
            "partial": total_partial,
            "incorrect": total_incorrect,
            "insufficient": total_insufficient,
            "system_graded": system_graded,
            "ai_graded": ai_graded,
            "code_graded": code_graded,
            "coding_tests_passed": coding_tests_passed,
            "coding_tests_total": coding_tests_total,
            "objective_accuracy": objective_accuracy,
            "subjective_average": subjective_average,
        },
        "section_scores": section_rows,
        "dimensions": {row["key"]: row["score"] for row in section_rows},
        "strengths": strengths,
        "improvements": improvements,
        "weak_topics": weak_topics,
        "next_practice_plan": next_plan,
        "evaluations": sorted(evaluations, key=lambda item: item["question_id"]),
        "missing_evaluation_question_ids": missing_ids,
        "grading": {
            "objective": "server-side answer key",
            "coding": "sandbox compilation/execution against server-owned sample + hidden tests",
            "subjective": "GPT-5.6 Sol question-level rubric with deterministic relevance caps",
            **ai_meta,
        },
        "disclaimer": (
            "Assessment scores reflect performance on this PlaceAI simulation. "
            "Coding correctness is determined by sandbox execution against server-owned tests. "
            "Open-ended answers are AI-evaluated against the issued question with deterministic relevance/correctness caps; "
            "integrity signals are reported separately and require human interpretation."
        ),
    }



def _reconcile_integrity_events(
    *,
    server_events: list[dict[str, Any]],
    client_events: list[dict[str, Any]],
    client_warning_count: int,
    client_auto_submitted: bool,
    client_termination_reason: str | None,
) -> dict[str, Any]:
    """Build the final integrity state from server audit evidence plus client fallback data.

    Server-persisted events are the authoritative minimum. Client events are retained as
    supplemental evidence for transient network failures, but cannot erase server events.
    """
    merged: list[dict[str, Any]] = []
    seen: set[tuple[Any, ...]] = set()

    for raw in [*server_events, *client_events]:
        if not isinstance(raw, dict):
            continue
        event = {
            "event_type": str(raw.get("event_type", ""))[:80],
            "detail": str(raw.get("detail", ""))[:1000],
            "at": str(raw.get("at", ""))[:80],
            "question": raw.get("question"),
            "warning_number": raw.get("warning_number"),
            "source": str(raw.get("source", "system"))[:40],
        }
        key = (
            event["event_type"],
            event["detail"],
            event["at"],
            event["question"],
            event["warning_number"],
            event["source"],
        )
        if key in seen:
            continue
        seen.add(key)
        merged.append(event)

    # Keep the report bounded while preserving the newest evidence.
    if len(merged) > 120:
        merged = merged[-120:]

    warning_numbers = [
        int(event["warning_number"])
        for event in merged
        if isinstance(event.get("warning_number"), int) and int(event["warning_number"]) > 0
    ]
    if warning_numbers:
        warning_count = min(4, max(warning_numbers))
    elif merged:
        warning_count = 0
    else:
        warning_count = min(4, max(0, int(client_warning_count or 0)))

    auto_event = next(
        (event for event in reversed(merged) if event.get("event_type") == "integrity_auto_submit"),
        None,
    )
    auto_submitted = bool(client_auto_submitted or warning_count >= 4 or auto_event)
    termination_reason = (
        str((auto_event or {}).get("detail", "")).strip()
        or str(client_termination_reason or "").strip()
    )

    return {
        "events": merged,
        "warning_count": warning_count,
        "auto_submitted": auto_submitted,
        "termination_reason": termination_reason,
    }


@router.post("/code/run", dependencies=[Depends(code_execution_guard)])
def run_mock_interview_code_v2(
    body: MockInterviewCodeRunV2,
    current_user: User = Depends(require_student_premium_access),
    db: Session = Depends(get_db),
):
    profile = _profile(current_user, db)
    interview = db.query(MockInterview).filter(
        MockInterview.id == body.interview_id,
        MockInterview.student_id == profile.id,
    ).first()
    if not interview:
        raise HTTPException(status_code=404, detail="Mock interview not found")

    issued = _issued_questions(interview)
    item = next((row for row in issued if row["question_id"] == body.question_id), None)
    if not item or item.get("answer_type") != "code":
        raise HTTPException(status_code=404, detail="Coding question not found")

    try:
        execution = _run_code_tests(
            item=item,
            language=body.language,
            source_code=body.source_code,
            include_hidden=body.mode == "submit",
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    public_results = []
    for result in execution["results"]:
        if result["visibility"] == "hidden":
            public_results.append({
                "index": result["index"],
                "visibility": "hidden",
                "passed": result["passed"],
                "status": result["status"],
                "stdout": "",
                "stderr": "",
                "compile_output": "",
                "time": result["time"],
                "memory": result["memory"],
            })
        else:
            public_results.append(result)

    return {
        "question_id": body.question_id,
        "mode": body.mode,
        "language": body.language,
        "compile_success": execution["compile_success"],
        "passed": execution["passed"],
        "total": execution["total"],
        "sample_count": execution["sample_count"],
        "hidden_count": execution["hidden_count"],
        "results": public_results,
    }


@router.post("/proctor-frame")
def analyze_proctor_frame_v2(
    body: MockInterviewProctorFrameV2,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    """Best-effort webcam object/presence analysis. Frames are processed, not persisted."""
    profile = _profile(current_user, db)
    interview = db.query(MockInterview).filter(
        MockInterview.id == body.interview_id,
        MockInterview.student_id == profile.id,
    ).first()
    if not interview:
        raise HTTPException(status_code=404, detail="Mock interview not found")
    if not body.image_data_url.startswith("data:image/jpeg;base64,"):
        raise HTTPException(status_code=422, detail="Proctor frame must be a compressed JPEG data URL")

    if recording_policy.groq_selected():
        raise HTTPException(503, "On-device monitoring is active; remote frame checks are unavailable in this pilot.")
    if os.getenv("VISION_AI_PROVIDER", "").lower() == "groq":
        recording_policy.require(db, interview)

    prompt = """
Analyze this single webcam frame only for assessment-integrity signals.
Return ONLY valid JSON:
{"candidate_visible":true,"person_count":1,"mobile_phone_detected":false,"notes":"..."}

Rules:
- candidate_visible means one person's face/body is visibly present enough to reasonably infer candidate presence.
- person_count is the number of clearly visible people; use 0 if no person is visible.
- mobile_phone_detected is true only if a handheld mobile phone/smartphone is clearly visible.
- If uncertain about a phone, return false.
- Do not infer identity, age, gender, race, emotion, attention, honesty, gaze, disability, or intent.
- Do not identify the person.
"""
    try:
        raw = call_ai_vision_text(prompt, body.image_data_url)
        data = extract_json_from_response(raw)
        if not isinstance(data, dict):
            raise ValueError("Invalid vision response")
        person_count = max(0, min(5, int(data.get("person_count", 0) or 0)))
        return {
            "candidate_visible": bool(data.get("candidate_visible", person_count >= 1)),
            "person_count": person_count,
            "mobile_phone_detected": bool(data.get("mobile_phone_detected", False)),
            "notes": str(data.get("notes", ""))[:500],
            "model": current_ai_model(),
            "provider": current_ai_provider(),
            "stored": False,
        }
    except HTTPException:
        raise
    except Exception as exc:
        LOGGER.warning("Proctor frame analysis unavailable error_type=%s", type(exc).__name__)
        raise HTTPException(status_code=503, detail="Proctor vision analysis is temporarily unavailable") from exc


@router.post("/integrity-event")
def record_integrity_event_v2(
    body: MockInterviewIntegritySignalV2,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    profile = _profile(current_user, db)
    interview = db.query(MockInterview).filter(
        MockInterview.id == body.interview_id,
        MockInterview.student_id == profile.id,
    ).first()
    if not interview:
        raise HTTPException(status_code=404, detail="Mock interview not found")
    event = body.event.model_dump()
    audit = AuditEvent(
        actor_user_id=current_user.id,
        organization_id=profile.organization_id,
        action="mock_interview_integrity_signal",
        entity_type="mock_interview",
        entity_id=interview.id,
    )
    audit.details = event
    db.add(audit)
    db.commit()
    return {"recorded": True}


@router.get("/institution-results")
def institution_mock_interview_results_v2(
    current_user: User = Depends(require_institution_admin),
    db: Session = Depends(get_db),
):
    if not current_user.organization_id:
        raise HTTPException(status_code=403, detail="Institution account is not linked to an organization")
    rows = (
        db.query(MockInterview)
        .join(StudentProfile, MockInterview.student_id == StudentProfile.id)
        .filter(StudentProfile.organization_id == current_user.organization_id)
        .order_by(MockInterview.created_at.desc())
        .limit(250)
        .all()
    )
    output = []
    for row in rows:
        try:
            evaluation = json.loads(row.evaluation_json or "{}")
        except json.JSONDecodeError:
            evaluation = {}
        if row.overall_score is None:
            evaluation = {}
        output.append({
            "interview_id": row.id,
            "student_id": row.student_id,
            "student_name": row.student.full_name if row.student else None,
            "student_college": (
                row.student.institution.name
                if row.student and row.student.institution
                else (row.student.college if row.student else None)
            ),
            "job_id": row.job_id,
            "overall_score": row.overall_score,
            "overall_feedback": row.overall_feedback,
            "integrity_report": evaluation.get("integrity_report", {}),
            "score_summary": evaluation.get("score_summary", {}),
            "section_scores": evaluation.get("section_scores", []),
            "created_at": row.created_at.isoformat() if row.created_at else None,
        })
    return output


@router.post("/evaluate", dependencies=[Depends(student_ai_guard)])
def evaluate_mock_interview_v2(
    body: MockInterviewEvaluationV2,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    if not get_settings().assessment_queue_enabled:
        return evaluate_inline(body, current_user, db)
    profile = _profile(current_user, db)
    interview = db.query(MockInterview).filter_by(id=body.interview_id, student_id=profile.id).with_for_update().first()
    if not interview:
        raise HTTPException(404, "Mock interview not found")
    if interview.overall_score is not None:
        return {"interview_id": interview.id, **json.loads(interview.evaluation_json)}
    issued = _issued_questions(interview)
    ids = [answer.question_id for answer in body.answers]
    if len(ids) != len(set(ids)) or set(ids) != {item["question_id"] for item in issued}:
        raise HTTPException(422, "Answers must match the server-issued interview question set")
    if any(item["answer_type"] == "video" or item.get("response_mode") for item in issued):
        recording, _ = hr_video.owned_recording(db, current_user, interview.id, lock=True)
        if any(item.get("response_mode") for item in issued):
            answer_recording.sealed_answers(db, interview, issued, {item.question_id: item for item in body.answers})
        if recording.submission_json:
            body = MockInterviewEvaluationV2.model_validate_json(recording.submission_json)
        else:
            recording.submission_json = body.model_dump_json()
    return JSONResponse(assessment_queue.enqueue(db, interview, current_user, body), status_code=202,
                        headers={"Retry-After": "10"})


def evaluate_inline(
    body: MockInterviewEvaluationV2,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    profile = _profile(current_user, db)
    interview = db.query(MockInterview).filter(
        MockInterview.id == body.interview_id,
        MockInterview.student_id == profile.id,
    ).first()
    if not interview:
        raise HTTPException(status_code=404, detail="Mock interview not found")
    if interview.overall_score is not None:
        if not db.info.get("assessment_lease") and not hr_video.hr_questions(interview):
            raise HTTPException(status_code=409, detail="This mock interview has already been evaluated")
        return {"interview_id": interview.id, **json.loads(interview.evaluation_json)}

    job = db.query(Job).filter(Job.id == interview.job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Interview role is no longer available")

    issued = _issued_questions(interview)
    expected_by_id = {item["question_id"]: item for item in issued}
    submitted_by_id = {item.question_id: item for item in body.answers}
    if len(submitted_by_id) != len(body.answers):
        raise HTTPException(status_code=422, detail="Duplicate interview answers are not allowed")
    if set(submitted_by_id) != set(expected_by_id):
        raise HTTPException(status_code=422, detail="Answers must match the server-issued interview question set")

    recording = None
    if any(q["answer_type"] == "video" or q.get("response_mode") for q in issued):
        recording, _ = hr_video.owned_recording(db, current_user, interview.id, lock=True)
        if any(q.get("response_mode") for q in issued):
            answer_recording.sealed_answers(db, interview, issued, submitted_by_id)
        db.refresh(interview)
        if interview.overall_score is not None:
            return {"interview_id": interview.id, **json.loads(interview.evaluation_json)}
        if recording.submission_json:
            body = MockInterviewEvaluationV2.model_validate_json(recording.submission_json)
            submitted_by_id = {item.question_id: item for item in body.answers}
        else:
            recording.submission_json = body.model_dump_json()
            # Persist all answers before any external analysis so retries cannot lose them.
            interview.answers_json = json.dumps([item.model_dump() for item in body.answers])
            db.commit()
    lease = hr_video.acquire_lease(db, recording, "evaluation_lease_until", minutes=10) if recording else None
    try:
        return _evaluate_saved_answers(db, current_user, profile, interview, job, issued, submitted_by_id, body, recording)
    finally:
        if recording and lease:
            hr_video.release_lease(db, recording, "evaluation_lease_until", lease)


def _evaluate_saved_answers(db, current_user, profile, interview, job, issued, submitted_by_id, body, recording):
    # Worker sessions retain loaded values across commit. Release the database
    # connection before video/provider/code execution, which may take minutes.
    if db.info.get("assessment_lease"):
        _ = profile.institution
        db.commit()
    video_result = None
    video_by_id = {}
    if recording and recording.started_at and recording.chunk_count:
        video_result = hr_video.analyze_recording(db, recording, interview)
        video_by_id = {item["question_id"]: item for item in video_result["answers"]}
    if any(q.get("response_mode") for q in issued):
        video_by_id.update(answer_recording.analyze(db, interview, issued, submitted_by_id))

    started = time.perf_counter()
    answers_payload: list[dict[str, Any]] = []
    evaluations: list[dict[str, Any]] = []
    subjective_items: list[dict[str, Any]] = []
    coding_deferred = None
    checkpoint = None
    if db.info.get('assessment_lease'):
        from sqlalchemy.orm import sessionmaker
        from app.code_execution_checkpoint import CodeExecutionCheckpoint
        checkpoint = CodeExecutionCheckpoint(sessionmaker(bind=db.get_bind(), expire_on_commit=False), db.info['assessment_lease'])

    for item in issued:
        qid = item["question_id"]
        answer = submitted_by_id[qid].answer.strip()
        answers_payload.append({
            "question_id": qid,
            "question": item["question"],
            "section": item.get("section"),
            "category": item.get("category"),
            "difficulty": item.get("difficulty"),
            "answer_type": item.get("answer_type"),
            "answer": answer,
        })
        if (item["answer_type"] == "video" or item.get("response_mode")) and qid in video_by_id:
            spoken = video_by_id[qid]
            score = round(spoken["answer_correctness"] * 0.7 + spoken["communication_clarity"] * 0.2 + spoken["english_fluency"] * 0.1)
            evaluations.append({
                "question_id": qid, "question": item["question"], "section": item["section"],
                "category": item["category"], "difficulty": item["difficulty"], "answer_type": "audio" if item.get("response_mode") == "audio" else "video",
                "answer": spoken["transcript"], "score": score,
                "verdict": "strong" if score >= 75 else "acceptable" if score >= 55 else "weak" if score >= 20 else "insufficient",
                "grading_method": "ai_audio" if item.get("response_mode") == "audio" else "ai_video", "feedback": spoken["feedback"],
                "recording_url": spoken.get("recording_url"), "response_mode": item.get("response_mode"),
                "recording_size_bytes": spoken.get("size_bytes"), "recording_mime_type": spoken.get("mime_type"),
                "rubric": {key: spoken[key] for key in ("answer_correctness", "communication_clarity", "english_fluency")},
                "strengths": spoken["strengths"], "issues": spoken["improvements"],
                "evidence": spoken["evidence"], "missing_points": [], "key_points": [],
                "better_answer_outline": "", "ideal_answer": "",
            })
            continue
        if item["answer_type"] == "video" or item.get("response_mode"):
            answer = "[No response submitted before assessment ended]"
        if answer.startswith("[No response submitted"):
            evaluations.append({
                "question_id": qid,
                "question": item["question"],
                "section": item.get("section") or item.get("category") or "interview",
                "category": item.get("category") or "interview",
                "difficulty": item.get("difficulty") or "mixed",
                "answer_type": item.get("answer_type") or "text",
                "answer": answer,
                "correct_answer": (
                    str(item.get("correct_answer", ""))
                    if item.get("answer_type") == "mcq"
                    else ""
                ),
                "score": 0,
                "verdict": "insufficient",
                "grading_method": "system",
                "rubric": {
                    "correctness": 0,
                    "relevance": 0,
                    "reasoning": 0,
                    "completeness": 0,
                    "clarity": 0,
                },
                "feedback": "No candidate response was submitted before the question or assessment closed.",
                "strengths": [],
                "issues": ["Question was not answered."],
                "missing_points": ["Submit a substantive response within the allotted time."],
                "key_points": [],
                "better_answer_outline": "",
                "ideal_answer": "",
            })
            continue
        if item.get("answer_type") == "code":
            try:
                evaluations.append(_coding_evaluation(item, answer, checkpoint=checkpoint) if checkpoint else _coding_evaluation(item, answer))
            except ValueError as exc:
                evaluations.append({
                    "question_id": qid,
                    "question": item["question"],
                    "section": "coding",
                    "category": "coding",
                    "difficulty": item.get("difficulty") or "mixed",
                    "answer_type": "code",
                    "answer": answer,
                    "correct_answer": "",
                    "score": 0,
                    "verdict": "incorrect",
                    "grading_method": "code_execution",
                    "rubric": {
                        "correctness": 0,
                        "relevance": 0,
                        "reasoning": 0,
                        "completeness": 0,
                        "clarity": 0,
                    },
                    "feedback": f"Code submission could not be evaluated: {str(exc)[:500]}",
                    "strengths": [],
                    "issues": [str(exc)[:1000]],
                    "missing_points": ["Submit valid source code in one of the allowed languages."],
                    "key_points": [],
                    "better_answer_outline": "",
                    "ideal_answer": "",
                    "execution": {
                        "language": "",
                        "passed": 0,
                        "total": len((item.get("coding_spec") or {}).get("sample_tests") or [])
                            + len((item.get("coding_spec") or {}).get("hidden_tests") or []),
                        "sample_count": len((item.get("coding_spec") or {}).get("sample_tests") or []),
                        "hidden_count": len((item.get("coding_spec") or {}).get("hidden_tests") or []),
                        "compile_success": False,
                        "results": [],
                    },
                })
            except RuntimeError as error:
                LOGGER.warning("Final coding evaluation deferred because execution service is unavailable question_id=%s", qid)
                if not isinstance(error, CodeExecutionPending):
                    coding_deferred = 'CODE_EXECUTION_UNAVAILABLE'
                elif coding_deferred is None:
                    coding_deferred = 'CODE_EXECUTION_PENDING'
            continue

        objective = _objective_evaluation(item, answer)
        if objective is not None:
            evaluations.append(objective)
            continue

        failure_reason = _obvious_answer_failure(item, answer)
        if failure_reason:
            evaluations.append(_invalid_text_evaluation(item, answer, failure_reason))
            continue

        subjective_items.append({**item, "answer": answer})

    if coding_deferred and db.info.get('assessment_lease'):
        raise HTTPException(503, {'code': coding_deferred,
            'message': 'Your answers are saved. Coding execution is still processing; analysis will retry.'})
    if db.info.get("assessment_lease"):
        db.commit()
    subjective_evaluations, ai_meta = _evaluate_subjective_with_ai(
        profile=profile,
        job=job,
        items=subjective_items,
    )
    evaluations.extend(subjective_evaluations)
    result = _build_assessment_result(
        evaluations=evaluations,
        issued=issued,
        ai_meta=ai_meta,
    )

    server_audits = (
        db.query(AuditEvent)
        .filter(
            AuditEvent.actor_user_id == current_user.id,
            AuditEvent.action == "mock_interview_integrity_signal",
            AuditEvent.entity_type == "mock_interview",
            AuditEvent.entity_id == interview.id,
        )
        .order_by(AuditEvent.created_at.asc())
        .all()
    )
    server_integrity_events = [
        audit.details for audit in server_audits if isinstance(audit.details, dict)
    ]
    reconciled_integrity = _reconcile_integrity_events(
        server_events=server_integrity_events,
        client_events=[event.model_dump() for event in body.integrity_events],
        client_warning_count=body.integrity_warning_count,
        client_auto_submitted=body.integrity_auto_submitted,
        client_termination_reason=body.integrity_termination_reason,
    )
    integrity_events = reconciled_integrity["events"]
    integrity_status = (
        "auto_submitted_review_required"
        if reconciled_integrity["auto_submitted"]
        else ("review_required" if integrity_events else "clear")
    )
    integrity_report = {
        "status": integrity_status,
        "warning_count": reconciled_integrity["warning_count"],
        "warning_limit": 4,
        "auto_submitted": reconciled_integrity["auto_submitted"],
        "termination_reason": reconciled_integrity["termination_reason"],
        "events": integrity_events,
        "evidence_basis": "server_reconciled",
        "institution_name": (
            profile.institution.name
            if profile.institution
            else (profile.college or "")
        ),
        "note": (
            "Integrity signals identify events for institutional review and are not, by themselves, "
            "a finding of cheating or misconduct. Server audit evidence cannot be removed by client submission."
        ),
    }
    result["integrity_report"] = integrity_report
    if video_result:
        result["hr_video"] = {"summary": video_result["summary"], "retention_days": hr_video.RETENTION_DAYS,
                              "recording_url": f"/mock-interview/{interview.id}/hr/recording",
                              "size_bytes": recording.size_bytes, "mime_type": recording.mime_type,
                              "rubric_weights": {"answer_correctness": 70, "communication_clarity": 20, "english_fluency": 10}}


    assessment_queue.assert_lease(db)
    db.refresh(interview, attribute_names=['evaluation_json'])
    receipts = json.loads(interview.evaluation_json or '{}').get('_code_execution')
    interview.answers_json = json.dumps(answers_payload)
    saved_evaluation = {"analysis_status": "pending"} if recording and result["analysis_status"] != "complete" else dict(result)
    if receipts and result['analysis_status'] != 'complete':
        saved_evaluation['_code_execution'] = receipts
    interview.evaluation_json = json.dumps(saved_evaluation)
    if result["analysis_status"] == "complete":
        interview.overall_score = result["overall_score"]
        interview.completed_at = interview.completed_at or utcnow()
        interview.overall_feedback = result["overall_feedback"]
    else:
        # Preserve retryability: an incomplete AI analysis must never be persisted as a
        # misleading final numeric score.
        interview.overall_score = None
        interview.overall_feedback = "AI analysis incomplete; retry evaluation for a final score."
    db.commit()
    db.refresh(interview)

    if recording and result["analysis_status"] != "complete":
        raise HTTPException(503, "Your exam is saved. Some answers are still being analyzed; retry to receive all results together.")
    evaluation_ms = int((time.perf_counter() - started) * 1000)
    LOGGER.info(
        "Mock interview evaluated status=%s objective=%s subjective=%s latency_ms=%s provider=%s model=%s",
        result["analysis_status"],
        result["score_summary"]["system_graded"],
        result["score_summary"]["ai_graded"],
        evaluation_ms,
        ai_meta.get("provider"),
        ai_meta.get("model"),
    )
    response = {
        "interview_id": interview.id,
        "job_title": job.title,
        "institution_name": profile.institution.name if profile.institution else (profile.college or ""),
        **result,
        "evaluation_mode": "hybrid_question_level",
        "evaluation_ms": evaluation_ms,
    }
    # Delivery is best-effort and never withholds a completed in-app result. A failed
    # provider attempt remains retryable when the student reopens the saved report.
    response["report_email"] = {
        "eligible": bool(eligible_recipient(db, current_user, job)),
        "status": deliver_completed_report(db, interview, current_user, job, response),
    }
    return response


@router.get("/{interview_id}/result")
def saved_interview_result(
    interview_id: str,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    profile = _profile(current_user, db)
    interview = db.query(MockInterview).filter(
        MockInterview.id == interview_id, MockInterview.student_id == profile.id,
    ).first()
    if not interview:
        raise HTTPException(404, "Mock interview not found")
    recording = db.query(HRRecording).filter(HRRecording.interview_id == interview_id).first()
    queued = db.get(AssessmentJob, interview_id) if get_settings().assessment_queue_enabled else None
    result = None
    if interview.overall_score is not None:
        try:
            evaluation = json.loads(interview.evaluation_json or "null")
        except (ValueError, TypeError):
            evaluation = None
        if not isinstance(evaluation, dict) or evaluation.get("analysis_status", "complete") != "complete":
            raise HTTPException(503, {"code": "SAVED_REPORT_UNAVAILABLE", "message": "Your saved report needs support to recover. Please contact your institution with the assessment reference."})
        result = {**evaluation, "interview_id": interview.id, "analysis_status": "complete"}
    complete = result is not None
    stopped = bool(queued and queued.state == "failed" and not complete)
    spoken_progress = None
    if any(q.get("response_mode") for q in json.loads(interview.questions_json)):
        clips = db.query(AnswerRecording).filter_by(interview_id=interview_id).all()
        recorded = [clip for clip in clips if clip.sealed_at and clip.chunk_count]
        spoken_progress = {"recorded": len(recorded), "analyzed": sum(clip.status == "analyzed" for clip in recorded)}
    job = db.query(Job).filter(Job.id == interview.job_id).first()
    email_eligible = bool(job and eligible_recipient(db, current_user, job))
    email_status = "not_eligible"
    if complete and job and result:
        email_status = deliver_completed_report(db, interview, current_user, job, result)
    elif email_eligible:
        email_status = delivery_status(db, interview.id)
    if result is not None:
        result["report_email"] = {"eligible": email_eligible, "status": email_status}
    from app.assessment_status import result_status
    saved = result_status(interview, queued, submitted=bool(queued or recording and recording.submission_json))
    return {"interview_id": interview.id, **saved,
            "queued": bool(queued), "queue_status": queued.state if queued else None,
            "retry_after_seconds": 10 if not complete and not stopped and saved["status"] != "awaiting_submission" else None,
            "error_code": queued.error_code if queued else None,
            "report_email": {"eligible": email_eligible, "status": email_status},
            "spoken_progress": spoken_progress,
            "requires_recording_consent": bool(recording_policy.groq_selected() and recording
                                                and not complete and not recording_policy.consented(db, interview)),
            "result": result}


@router.post("/{interview_id}/retry", dependencies=[Depends(student_ai_guard)])
def retry_saved_interview(
    interview_id: str,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    if get_settings().assessment_queue_enabled:
        profile = _profile(current_user, db)
        interview = db.query(MockInterview).filter_by(id=interview_id, student_id=profile.id).first()
        if not interview:
            raise HTTPException(404, "Mock interview not found")
        queued = db.query(AssessmentJob).filter_by(interview_id=interview_id).with_for_update().first()
        if not queued:
            recording, _ = hr_video.owned_recording(db, current_user, interview_id, lock=True)
            if not recording.submission_json:
                raise HTTPException(409, "Submit this assessment before requesting analysis")
            body = MockInterviewEvaluationV2.model_validate_json(recording.submission_json)
            return JSONResponse(assessment_queue.enqueue(db, interview, current_user, body), status_code=202)
        if queued.state == "failed":
            # A deliberate student retry may revive a terminal provider failure without
            # changing the immutable submission. Admission limits still apply normally.
            queued.state = "queued"
            queued.attempts = 0
            queued.available_at = utcnow()
            queued.lease_until = None
            queued.lease_token = None
            queued.error_code = None
            db.commit()
        # Repeated retries cannot replace answers or bypass the global admission budget.
        return JSONResponse(assessment_queue.pending(queued), status_code=202)
    recording, _ = hr_video.owned_recording(db, current_user, interview_id)
    if not recording.submission_json:
        raise HTTPException(409, "Submit this assessment before requesting analysis")
    body = MockInterviewEvaluationV2.model_validate_json(recording.submission_json)
    return evaluate_mock_interview_v2(body, current_user, db)
