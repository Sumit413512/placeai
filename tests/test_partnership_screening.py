import pytest
from pydantic import ValidationError

from app.partnership_screening import ScreeningRubric, score_resume


def _lines(*values):
    return [{"page": 1, "line": number, "quote": value} for number, value in enumerate(values, 1)]


def test_role_evidence_rewards_application_over_keyword_lists():
    rubric = ScreeningRubric(
        target_count=20,
        skills=["Python"],
        projects=["REST API | REST APIs"],
        experience=["database migration"],
        achievements=["API hackathon"],
        tools=["PostgreSQL | Postgres"],
    )
    applied = score_resume(rubric, _lines(
        "Projects", "Built REST APIs in Python on Postgres.",
        "Internships", "Implemented a database migration.",
        "Awards and achievements", "Won the API hackathon.",
    ))
    listed = score_resume(rubric, _lines("Technical skills: Python, REST APIs, Postgres, database migration, API hackathon"))
    assert applied["score"] == 100
    assert listed["score"] == 20
    assert [category["points"] for category in applied["breakdown"]] == [30, 30, 20, 10, 10]
    assert applied["breakdown"][1]["criteria"][0]["source"] == {"section": "projects", "page": 1, "line": 2}


def test_identity_and_education_swaps_do_not_change_the_score():
    rubric = ScreeningRubric(target_count=10, skills=["SQL"], projects=["data validation"])
    body = ["Projects", "Implemented data validation in SQL.", "Education"]
    left = score_resume(rubric, _lines("Nisha B. | she/her", *body, "Highly ranked university"))
    right = score_resume(rubric, _lines("Rahul A. | he/him", *body, "Community college"))
    assert left == right
    assert left["score"] == 100


def test_links_and_denied_claims_do_not_earn_points():
    rubric = ScreeningRubric(target_count=10, skills=["SQL"], projects=["data validation"])
    report = score_resume(rubric, _lines("Projects", "No SQL or data validation experience.", "Created an account at https://example.test/SQL", "Skills", "MySQL"))
    assert report["score"] == 0
    assert all(item["criteria"][0]["state"] == "not_evidenced" for item in report["breakdown"])
    unreadable = score_resume(rubric, [], availability="unreadable")
    assert unreadable["score"] is None
    assert unreadable["breakdown"][0]["criteria"][0]["state"] == "not_reviewed"
    assert score_resume(rubric, _lines("Profile", "Built a data validation tool"))["resume_status"] == "sections_unrecognized"


@pytest.mark.parametrize("skills,tools", [(["gender"], []), (["SQL | sql"], []), (["SQL"], ["sql"])])
def test_rubric_rejects_sensitive_or_duplicated_criteria(skills, tools):
    with pytest.raises(ValidationError):
        ScreeningRubric(target_count=10, skills=skills, projects=["data validation"], tools=tools)
