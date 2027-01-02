import pytest
from pydantic import ValidationError

from app.partnership_screening import CONTEXT_EVIDENCE_VERSION, EVIDENCE_VERSION, VERSION, ScreeningRubric, score_resume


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


def test_equivalent_evidence_keeps_the_approved_rubric_and_page_reference():
    rubric = ScreeningRubric(target_count=20, skills=["unit testing"], projects=["REST APIs", "database design"],
                             experience=["code review"], achievements=["hackathon"])
    evidence = _lines(
        "Projects", "Shipped RESTful web interfaces and authored tests for individual functions.",
        "Designed a relational schema for course reservations.",
        "Work experience", "Peer-reviewed merge requests for the payments module.",
        "Achievements", "Qualified for the final round of a timed software-building contest.",
    )
    result = score_resume(rubric, evidence)
    assert result["score"] == 100
    assert result["evidence_version"] == EVIDENCE_VERSION
    project = result["breakdown"][1]["criteria"][0]
    assert project["criterion"] == "REST APIs" and project["match"] == "reviewed_equivalent"
    assert project["source"] == {"section": "projects", "page": 1, "line": 2}
    old = score_resume(rubric, evidence, evidence_version=VERSION)
    assert old["score"] < result["score"] and old["evidence_version"] == VERSION


def test_equivalents_require_specific_evidence_and_do_not_credit_plans_or_denials():
    rubric = ScreeningRubric(target_count=20, skills=["unit testing"], projects=["REST API", "database design"],
                             experience=["code review"], achievements=["hackathon"])
    result = score_resume(rubric, _lines(
        "Projects", "Built an HTTP endpoint and used a database.",
        "Planned to build RESTful endpoints and a relational schema.",
        "Never wrote tests for individual methods.",
        "Experience", "Reviewed proposed marketing changes and gave feedback.",
        "Achievements", "Reached the final round of an essay contest.",
    ))
    assert result["score"] == 0
    assert all(item["source"] is None for category in result["breakdown"] for item in category["criteria"])


def test_mentions_and_tutorials_receive_partial_credit_only():
    rubric = ScreeningRubric(target_count=20, skills=["unit tests"], projects=["REST APIs"])
    result = score_resume(rubric, _lines(
        "Skills: component-level checks", "Projects",
        "Followed a tutorial and built RESTful web endpoints.",
    ))
    assert result["score"] == 50
    assert all(item["state"] == "mentioned" for category in result["breakdown"] for item in category["criteria"])


@pytest.mark.parametrize(("category", "heading", "criterion", "evidence", "near_miss"), [
    ("skills", "Projects", "unit testing",
     "Wrote pytest checks for helpers in isolation with all dependencies mocked.",
     "Wrote pytest checks for the entire checkout flow with a shared database."),
    ("projects", "Projects", "REST API",
     "Implemented JSON endpoints with resource URLs and stateless requests using standard HTTP verbs.",
     "Implemented JSON endpoints with resource URLs and long-lived session state."),
    ("projects", "Projects", "database design",
     "Drew an entity-relationship diagram and specified cardinality and primary keys before building PostgreSQL tables.",
     "Drew an entity-relationship diagram from a course slide."),
    ("experience", "Experience", "code review",
     "Peer-reviewed proposed code changes across two services.",
     "Peer-reviewed proposed marketing changes for a launch."),
    ("experience", "Experience", "code review",
     "Inspected teammates’ patches line by line and requested revisions before integration.",
     "Inspected teammates’ patches without making review comments."),
    ("achievements", "Achievements", "hackathon",
     "Earned first prize in a 24-hour team event building a working app prototype.",
     "Earned first prize in a 24-hour team event performing a play."),
])
def test_context_evidence_recovers_known_misses_without_adding_credit_to_near_misses(
    category, heading, criterion, evidence, near_miss,
):
    rubric = ScreeningRubric.model_validate({
        "target_count": 10, "skills": ["Python"], "projects": ["API documentation"], category: [criterion],
    })

    def evidence_for(text, version):
        result = score_resume(rubric, _lines(heading, text, "Built a schedule tracker."), evidence_version=version)
        return next(row for row in result["breakdown"] if row["category"] == category)["criteria"][0]

    assert evidence_for(evidence, EVIDENCE_VERSION)["state"] == "not_evidenced"
    result = evidence_for(evidence, CONTEXT_EVIDENCE_VERSION)
    assert result["state"] == "documented"
    assert result["match"] == "reviewed_equivalent"
    assert result["source"]["line"] == 2
    assert evidence_for(near_miss, CONTEXT_EVIDENCE_VERSION)["state"] == "not_evidenced"
    assert evidence_for("Observed a colleague who " + evidence.lower(), CONTEXT_EVIDENCE_VERSION)["state"] != "documented"
