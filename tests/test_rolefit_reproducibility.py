"""RoleFit explanation and audit digest should not depend on input record order."""
from app.rolefit_engine import evidence_snapshot_digest, score_candidate


def test_permuting_equal_strength_evidence_keeps_explanation_and_digest():
    criteria = [{"label": "SQL", "importance": "required", "weight": 1}]
    records = [
        {
            "evidence_class": "independently_assessed",
            "title": "Query review",
            "skill_tags": ["SQL"],
            "verification": "Specific assessment",
            "limitation": "Selected joins only",
        },
        {
            "evidence_class": "independently_assessed",
            "title": "Query review",
            "skill_tags": ["SQL"],
            "verification": "Specific assessment",
            "limitation": "Selected aggregations only",
        },
    ]
    reversed_records = list(reversed(records))
    assert evidence_snapshot_digest(records) == evidence_snapshot_digest(reversed_records)
    assert score_candidate(criteria, records) == score_candidate(criteria, reversed_records)
