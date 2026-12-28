from scripts.seed_hiring_showcase import (
    CANDIDATE_COUNT,
    DEMO_SCORE_PREFIX,
    build_demo_candidate,
    build_demo_resume_pdf,
    calculate_demo_score,
    demo_outcome_for_rank,
)
from app.models import ApplicationStatus


def test_hundred_synthetic_candidates_have_unique_demo_identities_and_scores():
    candidates = [build_demo_candidate(number) for number in range(1, CANDIDATE_COUNT + 1)]
    assert len(candidates) == 100
    assert len({candidate["email"] for candidate in candidates}) == 100
    assert all(candidate["name"].startswith("Demo Candidate ") for candidate in candidates)
    assert all(candidate["email"].endswith("@placeai.test") for candidate in candidates)

    scores = [calculate_demo_score(candidate)[0] for candidate in candidates]
    assert all(0 <= score <= 100 for score in scores)
    assert len(set(scores)) > 10


def test_synthetic_resume_pdf_is_individually_watermarked():
    candidate = build_demo_candidate(1)
    pdf = build_demo_resume_pdf(candidate)
    assert pdf.startswith(b"%PDF-")
    assert b"SYNTHETIC DEMO - NOT A REAL PERSON" in pdf
    assert b"DEMO DATA ONLY" in pdf


def test_demo_outcomes_have_a_balanced_shortlist_and_rejection_funnel():
    outcomes = [demo_outcome_for_rank(rank)[0] for rank in range(1, 101)]
    assert outcomes.count(ApplicationStatus.hired) == 5
    assert outcomes.count(ApplicationStatus.offered) == 8
    assert outcomes.count(ApplicationStatus.interview) == 12
    assert outcomes.count(ApplicationStatus.shortlisted) == 15
    assert outcomes.count(ApplicationStatus.rejected) == 60
