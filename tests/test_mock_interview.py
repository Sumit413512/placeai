from __future__ import annotations

import json
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.app import app
from app.routers.mock_interview import MockInterviewStart
from app.routers import mock_interview_v2
from app.routers.mock_interview_v2 import MockInterviewStartV2

client = TestClient(app)


def test_mock_interview_page_and_api_surface_exist():
    page = client.get("/mock-interview")
    assert page.status_code == 200
    assert "Mock Interview Coach" in page.text
    assert "/static/mock-interview.css" in page.text
    assert "/static/mock-interview.js" in page.text

    paths = client.get("/openapi.json").json()["paths"]
    assert "/mock-interview/jobs" in paths
    assert "/mock-interview/start" in paths
    assert "/mock-interview/evaluate" in paths
    assert "/mock-interview/history" in paths


def test_mock_interview_api_requires_student_authentication():
    response = client.get("/mock-interview/jobs")
    assert response.status_code in {401, 403}


def test_mock_interview_configuration_is_bounded():
    valid = MockInterviewStart(job_id="job-1", focus="hr", question_count=8)
    assert valid.focus == "hr"
    assert valid.question_count == 8

    with pytest.raises(ValidationError):
        MockInterviewStart(job_id="job-1", focus="invalid", question_count=5)
    with pytest.raises(ValidationError):
        MockInterviewStart(job_id="job-1", focus="technical", question_count=9)


def _demo_profile():
    return SimpleNamespace(
        resume=None,
        degree="B.Tech",
        branch="Computer Science",
        skills=["Python", "SQL", "FastAPI"],
        desired_roles=["Software Engineer"],
    )


def _demo_job():
    return SimpleNamespace(
        title="Software Engineer Intern",
        description="Build backend APIs and work with relational databases.",
        required_skills=["Python", "SQL", "FastAPI"],
        preferred_roles=["Software Engineer"],
        experience_required="Fresher",
    )


def test_mock_interview_generation_uses_grounded_fallback_when_ai_fails(monkeypatch):
    def fail_ai(*args, **kwargs):
        raise RuntimeError("provider down")

    monkeypatch.setattr(mock_interview_v2, "_call_interview_ai", fail_ai)
    questions, meta = mock_interview_v2._generate_unique_questions(
        profile=_demo_profile(),
        job=_demo_job(),
        focus="balanced",
        difficulty="mixed",
        count=5,
        previous=[],
    )
    assert len(questions) == 5
    assert [item["question_id"] for item in questions] == [1, 2, 3, 4, 5]
    assert meta["generation_mode"] == "resilient_fallback"
    assert meta["provider"] == "local"
    assert meta["model"] == "role-grounded-v1"
    joined = " ".join(item["question"] for item in questions)
    assert "Software Engineer Intern" in joined
    assert any(skill in joined for skill in ["Python", "SQL", "FastAPI"])


def test_mock_interview_generation_prefers_single_fast_ai_batch(monkeypatch):
    payload = {
        "questions": [
            {"question": "How would you debug a failing Python API request?", "category": "technical", "difficulty": "easy"},
            {"question": "How would you design a SQL query for a reporting requirement?", "category": "technical", "difficulty": "medium"},
            {"question": "Describe a time you incorporated feedback into your work.", "category": "behavioral", "difficulty": "medium"},
            {"question": "How would you clarify an ambiguous backend requirement?", "category": "situational", "difficulty": "hard"},
            {"question": "Why does this Software Engineer Intern role interest you?", "category": "hr", "difficulty": "easy"},
        ]
    }
    calls = []

    def fake_ai(prompt, *, max_output_tokens, fast=False):
        calls.append((max_output_tokens, fast))
        return json.dumps(payload)

    monkeypatch.setattr(mock_interview_v2, "_call_interview_ai", fake_ai)
    monkeypatch.setattr(mock_interview_v2, "current_ai_provider", lambda: "openai")
    monkeypatch.setattr(mock_interview_v2, "current_ai_model", lambda: "gpt-5.6-luna")
    questions, meta = mock_interview_v2._generate_unique_questions(
        profile=_demo_profile(),
        job=_demo_job(),
        focus="balanced",
        difficulty="mixed",
        count=5,
        previous=[],
    )
    assert len(questions) == 5
    assert calls == [(1800, True)]
    assert meta["generation_mode"] == "ai"
    assert meta["provider"] == "openai"
    assert meta["model"] == "gpt-5.6-luna"


def test_resilient_baseline_evaluation_is_conservative_and_explicit():
    job = _demo_job()
    issued = [
        {"question_id": 1, "question": "How would you debug a failing Python API?", "category": "technical", "difficulty": "medium"},
        {"question_id": 2, "question": "Describe how you would validate a SQL change.", "category": "technical", "difficulty": "medium"},
    ]
    submitted = {
        1: mock_interview_v2.MockInterviewAnswerV2(
            question_id=1,
            answer="I would reproduce the Python API issue, inspect logs, isolate the failing input, fix the cause, add tests, and verify the API response and regression cases.",
        ),
        2: mock_interview_v2.MockInterviewAnswerV2(
            question_id=2,
            answer="I would run the SQL in a safe environment, compare expected and actual rows, inspect the query plan if needed, and verify edge cases before release.",
        ),
    }
    result = mock_interview_v2._resilient_baseline_evaluation(
        issued=issued,
        submitted_by_id=submitted,
        job=job,
    )
    assert 0 < result["overall_score"] <= 72
    assert len(result["evaluations"]) == 2
    assert "does not validate technical correctness" in result["overall_feedback"]
    assert "Resilient baseline only" in result["disclaimer"]
    assert all(item["ideal_answer"] == "" for item in result["evaluations"])


def test_full_mock_v2_is_server_standardized_at_fifty_items():
    legacy = MockInterviewStartV2(job_id="job-1")
    assert legacy.mode == "practice"
    assert legacy.question_count == 8

    valid = MockInterviewStartV2(
        job_id="job-1", question_count=50, mode="assessment",
        focus="balanced", difficulty="mixed"
    )
    assert valid.question_count == 50
    assert valid.mode == "assessment"

    with pytest.raises(ValidationError):
        MockInterviewStartV2(job_id="job-1", question_count=15, mode="assessment")
    with pytest.raises(ValidationError):
        MockInterviewStartV2(job_id="job-1", question_count=50, mode="practice")


def test_full_mock_blueprint_totals_fifty_and_has_market_sections():
    blueprint = mock_interview_v2.ASSESSMENT_BLUEPRINT
    assert sum(count for _, _, count in blueprint) == 50
    keys = {key for key, _, _ in blueprint}
    assert keys == {
        "quantitative", "logical", "communication", "technical", "programming",
        "coding", "resume", "behavioral", "role", "situational"
    }


def test_objective_question_scoring_is_exact_and_transparent():
    item = {
        "question_id": 1,
        "question": "What is 2 + 2?",
        "section": "quantitative",
        "category": "quantitative",
        "difficulty": "easy",
        "answer_type": "mcq",
        "options": ["2", "3", "4", "5"],
        "correct_answer": "4",
    }
    correct = mock_interview_v2._objective_evaluation(item, "4")
    wrong = mock_interview_v2._objective_evaluation(item, "5")
    assert correct["score"] == 100
    assert correct["verdict"] == "correct"
    assert correct["grading_method"] == "system"
    assert wrong["score"] == 0
    assert wrong["verdict"] == "incorrect"
    assert wrong["correct_answer"] == "4"


def test_assessment_result_is_withheld_if_any_question_is_not_evaluated():
    issued = [
        {"question_id": 1, "section": "quantitative"},
        {"question_id": 2, "section": "technical"},
    ]
    evaluations = [
        {
            "question_id": 1,
            "section": "quantitative",
            "score": 100,
            "verdict": "correct",
            "grading_method": "system",
        }
    ]
    result = mock_interview_v2._build_assessment_result(
        evaluations=evaluations,
        issued=issued,
        ai_meta={"provider": "test", "model": "test", "batches": 1},
    )
    assert result["analysis_status"] == "incomplete"
    assert result["overall_score"] is None
    assert result["missing_evaluation_question_ids"] == [2]


def test_complete_result_is_derived_from_question_scores_not_ai_overall_impression():
    issued = [
        {"question_id": 1, "section": "quantitative"},
        {"question_id": 2, "section": "technical"},
    ]
    evaluations = [
        {
            "question_id": 1,
            "section": "quantitative",
            "score": 100,
            "verdict": "correct",
            "grading_method": "system",
        },
        {
            "question_id": 2,
            "section": "technical",
            "score": 0,
            "verdict": "incorrect",
            "grading_method": "ai",
        },
    ]
    result = mock_interview_v2._build_assessment_result(
        evaluations=evaluations,
        issued=issued,
        ai_meta={"provider": "test", "model": "test", "batches": 1},
    )
    assert result["analysis_status"] == "complete"
    assert result["raw_assessment_score"] == 50
    assert result["score_summary"]["correct"] == 1
    assert result["score_summary"]["incorrect"] == 1
    assert result["overall_score"] != 82


def test_integrity_models_accept_warning_timeline_and_auto_submit():
    event = mock_interview_v2.MockInterviewIntegrityEventV2(
        event_type="fullscreen_exit",
        detail="Secure full-screen mode was exited.",
        at="2026-09-21T10:00:00Z",
        question=7,
        warning_number=1,
        source="browser",
    )
    payload = mock_interview_v2.MockInterviewEvaluationV2(
        interview_id="interview-1",
        answers=[mock_interview_v2.MockInterviewAnswerV2(question_id=1, answer="Answer")],
        integrity_events=[event],
        integrity_warning_count=4,
        integrity_auto_submitted=True,
        integrity_termination_reason="Warning limit reached",
    )
    assert payload.integrity_warning_count == 4
    assert payload.integrity_auto_submitted is True
    assert payload.integrity_events[0].event_type == "fullscreen_exit"


def test_proctor_and_institution_routes_are_exposed():
    paths = client.get("/openapi.json").json()["paths"]
    assert "/mock-interview/proctor-frame" in paths
    assert "/mock-interview/integrity-event" in paths
    assert "/mock-interview/institution-results" in paths


def test_proctor_frame_requires_student_authentication():
    response = client.post(
        "/mock-interview/proctor-frame",
        json={"interview_id": "missing", "image_data_url": "data:image/jpeg;base64," + ("A" * 200)},
    )
    assert response.status_code in {401, 403}


def test_institution_results_requires_institution_authentication():
    response = client.get("/mock-interview/institution-results")
    assert response.status_code in {401, 403}


@pytest.mark.parametrize("section", ["quantitative", "technical", "programming"])
def test_full_mock_rejects_malformed_objective_ai_items_and_falls_back_to_valid_mcq(monkeypatch, section):
    payload = {
        "questions": [
            {
                "question": "Malformed aptitude item with no selectable options",
                "section": section,
                "category": section,
                "difficulty": "easy",
                "answer_type": "mcq",
                "options": [],
                "correct_answer": "",
            }
        ]
    }

    def fake_ai(prompt, *, max_output_tokens, fast=False):
        return json.dumps(payload)

    monkeypatch.setattr(mock_interview_v2, "_call_interview_ai", fake_ai)
    questions, _ = mock_interview_v2._generate_unique_questions(
        profile=_demo_profile(),
        job=_demo_job(),
        focus="balanced",
        difficulty="mixed",
        count=50,
        previous=[],
    )

    assert len(questions) == 50
    objective = [
        item for item in questions
        if item["section"] in {"quantitative", "logical", "communication", "technical", "programming"}
    ]
    assert len(objective) == 36
    assert all(item["answer_type"] == "mcq" for item in objective)
    assert all(len(item["options"]) == 4 for item in objective)
    assert all(item["correct_answer"] in item["options"] for item in objective)


def test_screenshot_keyboard_mashing_receives_zero_without_ai_credit():
    item = {"question_id": 1, "question": "Explain your contribution to a project.", "section": "resume"}
    for answer in ["VKJX VKJS KL LKVDX VL KSVKLNLK", ",XV ,LXVKL LK"]:
        reason = mock_interview_v2._obvious_answer_failure(item, answer)
        assert reason
        result = mock_interview_v2._invalid_text_evaluation(item, answer, reason)
        assert result["score"] == 0
        assert all(score == 0 for score in result["rubric"].values())
    assert mock_interview_v2._obvious_answer_failure(item, "I built a SQL reporting pipeline and verified row counts against source records.") is None


def test_integrity_event_model_accepts_on_device_and_screen_sources():
    on_device = mock_interview_v2.MockInterviewIntegrityEventV2(
        event_type="mobile_phone_detected",
        detail="Phone detected",
        source="on_device_ml",
    )
    screen = mock_interview_v2.MockInterviewIntegrityEventV2(
        event_type="screen_share_stopped",
        detail="Screen sharing stopped",
        source="screen",
    )
    assert on_device.source == "on_device_ml"
    assert screen.source == "screen"


def test_mock_assessment_security_headers_are_scoped_to_assessment_only():
    assessment = client.get("/mock-interview")
    assert assessment.status_code == 200
    permissions = assessment.headers.get("permissions-policy", "")
    csp = assessment.headers.get("content-security-policy", "")
    assert 'camera=(self "https://tavus.daily.co")' in permissions
    assert 'microphone=(self "https://tavus.daily.co")' in permissions
    assert "display-capture=(self)" in permissions
    assert "https://cdn.jsdelivr.net" in csp
    assert "https://storage.googleapis.com" in csp
    assert "frame-src https://tavus.daily.co;" in csp
    assert "https://pagead2.googlesyndication.com" not in csp

    home = client.get("/")
    home_permissions = home.headers.get("permissions-policy", "")
    home_csp = home.headers.get("content-security-policy", "")
    assert "camera=()" in home_permissions
    assert "microphone=()" in home_permissions
    assert "https://cdn.jsdelivr.net" not in home_csp
    assert "https://storage.googleapis.com" not in home_csp
    assert "https://tavus.daily.co" not in home_permissions
    assert "https://tavus.daily.co" not in home_csp


def test_mock_assessment_html_is_never_cached_across_releases():
    response = client.get("/mock-interview")
    assert response.status_code == 200
    assert response.headers.get("cache-control") == "no-store"
    assert response.headers.get("pragma") == "no-cache"


def test_server_integrity_evidence_cannot_be_erased_by_clean_client_submission():
    server_events = [
        {
            "event_type": "fullscreen_exit",
            "detail": "Secure full-screen mode was exited.",
            "at": "2026-09-21T10:00:00Z",
            "question": 7,
            "warning_number": 1,
            "source": "browser",
        },
        {
            "event_type": "integrity_auto_submit",
            "detail": "Integrity warning limit reached.",
            "at": "2026-09-21T10:02:00Z",
            "question": 8,
            "warning_number": 4,
            "source": "system",
        },
    ]
    result = mock_interview_v2._reconcile_integrity_events(
        server_events=server_events,
        client_events=[],
        client_warning_count=0,
        client_auto_submitted=False,
        client_termination_reason=None,
    )
    assert result["warning_count"] == 4
    assert result["auto_submitted"] is True
    assert result["termination_reason"] == "Integrity warning limit reached."
    assert len(result["events"]) == 2


def test_integrity_reconciliation_deduplicates_client_copy_and_keeps_client_fallback():
    event = {
        "event_type": "mobile_phone_detected",
        "detail": "A mobile phone was detected.",
        "at": "2026-09-21T10:00:00Z",
        "question": 3,
        "warning_number": 2,
        "source": "on_device_ml",
    }
    result = mock_interview_v2._reconcile_integrity_events(
        server_events=[event],
        client_events=[event],
        client_warning_count=2,
        client_auto_submitted=False,
        client_termination_reason=None,
    )
    assert result["warning_count"] == 2
    assert result["auto_submitted"] is False
    assert result["events"] == [event]


def test_obvious_non_answer_scores_zero_before_ai():
    item = {
        "question_id": 7,
        "question": "Explain how you would debug a failing API and validate the fix.",
        "section": "technical",
        "category": "technical",
        "difficulty": "medium",
        "answer_type": "text",
    }
    reason = mock_interview_v2._obvious_answer_failure(item, "anything")
    assert reason
    result = mock_interview_v2._invalid_text_evaluation(item, "anything", reason)
    assert result["score"] == 0
    assert result["rubric"]["relevance"] == 0
    assert result["rubric"]["clarity"] == 0
    assert result["verdict"] == "insufficient"


def test_subjective_post_validation_caps_irrelevant_ai_score(monkeypatch):
    item = {
        "question_id": 1,
        "question": "Explain database indexing trade-offs.",
        "section": "technical",
        "category": "technical",
        "difficulty": "medium",
        "answer": "I enjoy football and music in my free time.",
    }
    payload = {
        "evaluations": [{
            "question_id": 1,
            "score": 68,
            "verdict": "partially_correct",
            "rubric": {
                "correctness": 10,
                "relevance": 5,
                "reasoning": 50,
                "completeness": 50,
                "clarity": 80,
            },
            "feedback": "Fluent but unrelated.",
            "strengths": [],
            "issues": ["Unrelated"],
            "missing_points": [],
            "key_points": [],
            "better_answer_outline": "",
            "ideal_answer": "",
        }]
    }
    monkeypatch.setattr(mock_interview_v2, "_call_interview_ai", lambda *args, **kwargs: json.dumps(payload))
    monkeypatch.setattr(mock_interview_v2, "current_ai_provider", lambda: "openai")
    monkeypatch.setattr(mock_interview_v2, "current_ai_model", lambda: "gpt-5.6-sol")
    profile = _demo_profile()
    job = _demo_job()
    evaluations, meta = mock_interview_v2._evaluate_subjective_with_ai(
        profile=profile, job=job, items=[item]
    )
    assert evaluations[0]["score"] <= 15
    assert evaluations[0]["rubric"]["clarity"] <= 15
    assert evaluations[0]["verdict"] == "incorrect"
    assert meta["model"] == "gpt-5.6-sol"


def test_coding_bank_has_server_owned_hidden_tests_and_five_languages():
    bank = mock_interview_v2._coding_question_bank()
    assert len(bank) == 2
    for item in bank:
        assert item["answer_type"] == "code"
        spec = item["coding_spec"]
        assert set(spec["allowed_languages"]) == {"python", "javascript", "java", "cpp", "c"}
        assert len(spec["sample_tests"]) >= 2
        assert len(spec["sample_tests"]) + len(spec["hidden_tests"]) >= 8
        public = mock_interview_v2._public_coding_spec(spec)
        assert "hidden_tests" not in public
        assert public["hidden_test_count"] == len(spec["hidden_tests"])


def test_coding_evaluation_score_is_derived_from_executed_tests(monkeypatch):
    item = {"question_id": 41, **mock_interview_v2._coding_question_bank()[0]}
    outcomes = [True] * 8 + [False] * 2
    counter = {"i": 0}

    def fake_execute(**kwargs):
        index = counter["i"]
        counter["i"] += 1
        passed = outcomes[index]
        return {
            "passed": passed,
            "status_id": 3 if passed else 4,
            "status": "Accepted" if passed else "Wrong Answer",
            "stdout": kwargs["expected_output"] if passed else "wrong",
            "stderr": "",
            "compile_output": "",
            "time": "0.01",
            "memory": 1024,
        }

    monkeypatch.setattr(mock_interview_v2, "_judge0_execute_case", fake_execute)
    monkeypatch.setattr(
        mock_interview_v2,
        "_code_review_with_ai",
        lambda **kwargs: {
            "complexity_analysis": "Review only.",
            "quality_score": 80,
            "strengths": [],
            "issues": [],
            "improvement": "",
            "provider": "test",
            "model": "gpt-5.6-sol",
        },
    )
    answer = json.dumps({"language": "python", "source_code": "print('x')"})
    result = mock_interview_v2._coding_evaluation(item, answer)
    assert result["score"] == 80
    assert result["verdict"] == "partially_correct"
    assert result["grading_method"] == "code_execution"
    assert result["execution"]["passed"] == 8
    assert result["execution"]["total"] == 10
    assert "AI opinion" in result["key_points"][2]


def test_code_run_route_is_exposed():
    paths = client.get("/openapi.json").json()["paths"]
    assert "/mock-interview/code/run" in paths


def test_technical_assessment_labels_include_executable_coding_subsection():
    labels = {key: label for key, label, _ in mock_interview_v2.ASSESSMENT_BLUEPRINT}
    assert labels["technical"] == "Technical Assessment · Fundamentals"
    assert labels["programming"] == "Technical Assessment · Programming & Debugging"
    assert labels["coding"] == "Technical Assessment · Coding Editor"
    assert sum(count for _, _, count in mock_interview_v2.ASSESSMENT_BLUEPRINT) == 50


def test_full_assessment_orders_server_coding_inside_technical_flow():
    items = []
    serial = 1
    for section, _, count in reversed(mock_interview_v2.ASSESSMENT_BLUEPRINT):
        for _ in range(count):
            items.append({
                "question": f"{section}-{serial}",
                "section": section,
                "category": section,
                "difficulty": "medium",
                "answer_type": "code" if section == "coding" else "text",
                "options": [],
                "correct_answer": "",
            })
            serial += 1

    ordered = mock_interview_v2._order_full_assessment_items(items)
    sections = [item["section"] for item in ordered]

    assert len(ordered) == 50
    assert sections[:8] == ["quantitative"] * 8
    assert sections[22:30] == ["technical"] * 8
    assert sections[30:36] == ["programming"] * 6
    assert sections[36:38] == ["coding"] * 2
    assert sections[38:42] == ["resume"] * 4
    assert sections[-2:] == ["situational"] * 2


def test_full_assessment_ordering_is_stable_within_each_section():
    items = [
        {"section": "coding", "question": "coding-a"},
        {"section": "technical", "question": "technical-a"},
        {"section": "coding", "question": "coding-b"},
        {"section": "technical", "question": "technical-b"},
    ]
    ordered = mock_interview_v2._order_full_assessment_items(items)
    assert [item["question"] for item in ordered] == [
        "technical-a", "technical-b", "coding-a", "coding-b"
    ]


def _blueprint_questions_for_evidence_injection():
    questions = []
    qid = 1
    for section, _, count in mock_interview_v2.ASSESSMENT_BLUEPRINT:
        for index in range(count):
            questions.append({
                "question_id": qid,
                "question": f"{section} baseline {index + 1}",
                "section": section,
                "category": section,
                "difficulty": "medium",
                "answer_type": "audio" if section in {"resume", "role", "situational"} else (
                    "video" if section == "behavioral" else ("code" if section == "coding" else "mcq")
                ),
                "options": [],
                "correct_answer": "",
            })
            qid += 1
    return questions


@pytest.mark.parametrize(
    "evidence,required_text",
    [
        ({
            "evidence_class": "independently_assessed",
            "title": "Variables and expressions",
            "assessment_version": "1",
            "verification": "specific_placeai_assessment",
            "limitation": "One specific PlaceAI assessment; not broad skill mastery.",
        }, "passed independent assessment record"),
        ({
            "evidence_class": "simulated_workplace",
            "title": "Junior Backend Developer · CART-214",
            "ticket_id": "CART-214",
            "scenario_version": "1",
            "verification": "placeai_simulation",
            "limitation": "Simulated workplace evidence; not employment history.",
        }, "simulation, not employment"),
        ({
            "evidence_class": "project_contribution",
            "title": "Calculate total",
            "project_title": "Campus expense tracker",
            "concept_title": "Variables and expressions",
            "verification": "student_recorded_contribution",
            "limitation": "Student-recorded Builder contribution; not independent skill verification.",
        }, "student-recorded"),
    ],
)
def test_evidence_defence_replaces_one_resume_item_without_changing_blueprint(evidence, required_text):
    questions = _blueprint_questions_for_evidence_injection()
    before_ids = [item["question_id"] for item in questions]
    expected_resume_slot = [item for item in questions if item["section"] == "resume"][-1]
    expected_resume_id = expected_resume_slot["question_id"]
    expected_resume_difficulty = expected_resume_slot["difficulty"]
    before_counts = {
        section: sum(item["section"] == section for item in questions)
        for section, _, _ in mock_interview_v2.ASSESSMENT_BLUEPRINT
    }

    injected = mock_interview_v2._inject_evidence_defence_question(
        questions,
        job=_demo_job(),
        evidence_context=[evidence],
    )

    assert injected == 1
    assert len(questions) == 50
    assert [item["question_id"] for item in questions] == before_ids
    assert {
        section: sum(item["section"] == section for item in questions)
        for section, _, _ in mock_interview_v2.ASSESSMENT_BLUEPRINT
    } == before_counts
    assert sum(item["section"] == "resume" for item in questions) == 4
    grounded = [item for item in questions if item.get("evidence_grounding")]
    assert len(grounded) == 1
    assert grounded[0]["answer_type"] == "audio"
    assert grounded[0]["section"] == "resume"
    assert grounded[0]["question_id"] == expected_resume_id
    assert grounded[0]["difficulty"] == expected_resume_difficulty
    assert required_text.lower() in grounded[0]["question"].lower()
    assert "score" not in grounded[0]
    assert set(grounded[0]["evidence_grounding"]) == {
        "evidence_class", "title", "verification", "limitation"
    }


def test_evidence_defence_does_nothing_without_supportable_context():
    questions = _blueprint_questions_for_evidence_injection()
    original = json.loads(json.dumps(questions))
    assert mock_interview_v2._inject_evidence_defence_question(
        questions, job=_demo_job(), evidence_context=[]
    ) == 0
    assert questions == original


def test_question_generation_prompt_receives_only_bounded_evidence_context():
    evidence = [{
        "evidence_class": "independently_assessed",
        "title": "Variables and expressions",
        "assessment_version": "1",
        "verification": "specific_placeai_assessment",
        "limitation": "One specific PlaceAI assessment; not broad skill mastery.",
    }]
    prompt = mock_interview_v2._question_prompt(
        profile=_demo_profile(),
        job=_demo_job(),
        focus="balanced",
        difficulty="mixed",
        count=50,
        avoid=[],
        evidence_context=evidence,
    )
    assert '"placeai_evidence"' in prompt
    assert "Variables and expressions" in prompt
    assert "does not grant" in prompt
    assert "not broad skill mastery" in prompt
    assert "Do NOT cite, paraphrase or build a question around PLACEAI_EVIDENCE" in prompt
    for forbidden in ("submission_digest", "source_id", "workspace_source", "initial_patch_digest"):
        assert forbidden not in prompt


def test_evidence_context_is_metadata_only_when_ai_generation_falls_back(monkeypatch):
    monkeypatch.setattr(
        mock_interview_v2, "_call_interview_ai",
        lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("provider down")),
    )
    evidence = [{
        "evidence_class": "project_contribution",
        "title": "Calculate total",
        "project_title": "Campus expense tracker",
        "verification": "student_recorded_contribution",
        "limitation": "Student-recorded Builder contribution; not independent skill verification.",
    }]
    questions, meta = mock_interview_v2._generate_unique_questions(
        profile=_demo_profile(),
        job=_demo_job(),
        focus="balanced",
        difficulty="mixed",
        count=5,
        previous=[],
        evidence_context=evidence,
    )
    assert len(questions) == 5
    assert meta["evidence_context_count"] == 1
    assert "bounded supportable PlaceAI evidence" in meta["grounding"]
    # Practice generation remains ordinary in this slice; deterministic defence
    # injection is reserved for the standardized assessment start path.
    assert not any(item.get("evidence_grounding") for item in questions)


def test_subjective_grading_explicitly_gives_prior_evidence_zero_credit():
    item = {
        "question_id": 1,
        "question": (
            "PlaceAI has a passed independent assessment record for Variables and expressions. "
            "Using a fresh example, explain the concept and how you would verify it."
        ),
        "answer": "I would use variables to calculate a total and test normal and boundary inputs.",
        "section": "resume",
        "category": "resume",
        "difficulty": "hard",
        "evidence_grounding": {
            "evidence_class": "independently_assessed",
            "verification": "specific_placeai_assessment",
        },
    }
    prompt = mock_interview_v2._subjective_prompt(
        profile=_demo_profile(),
        job=_demo_job(),
        items=[item],
    )
    assert "earns ZERO score credit" in prompt
    assert "Grade only what the candidate demonstrates in the CURRENT answer" in prompt
    # Internal grounding metadata is not passed to the subjective evaluator.
    assert "specific_placeai_assessment" not in prompt


def test_practice_fallback_is_bounded_when_ai_is_down_and_skill_pool_is_small(monkeypatch):
    profile = _demo_profile()
    profile.skills = ["Python"]
    job = _demo_job()
    job.required_skills = ["Python"]

    monkeypatch.setattr(
        mock_interview_v2,
        "_call_interview_ai",
        lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("provider down")),
    )
    questions, meta = mock_interview_v2._generate_unique_questions(
        profile=profile,
        job=job,
        focus="balanced",
        difficulty="mixed",
        count=15,
        previous=[],
    )

    assert len(questions) == 15
    assert meta["generation_mode"] == "resilient_fallback"
    normalized = [mock_interview_v2._question_norm(item["question"]) for item in questions]
    assert len(set(normalized)) == 15
    assert any("Practice checkpoint" in item["question"] for item in questions)
