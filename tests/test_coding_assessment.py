import pytest

from app import coding_assessment
from app import coding_lab_engine as lab


def test_public_assessment_task_hides_evaluator_answers_and_variant_is_deterministic():
    first = coding_assessment.choose_variant("python.variables.v1", "student-a", "request-a")
    second = coding_assessment.choose_variant("python.variables.v1", "student-a", "request-a")
    assert first["id"] == second["id"]

    public = coding_assessment.public_task("python.variables.v1", first["id"])
    assert public["evidence_mode"] == "independent_platform_assessment"
    assert "external tools" in public["assistance_policy"].lower()
    for hidden in ("expected", "required", "checks", "solution"):
        assert hidden not in public
    assert "expected" not in public["task"] if "task" in public else True


def test_independent_assessment_requires_the_actual_calculation_not_output_spoofing():
    correct = (
        "unit_price = 9\n"
        "units = 6\n"
        "amount = unit_price * units\n"
        "print(amount)"
    )
    passed = coding_assessment.evaluate("python.variables.v1", "cart-total", correct)
    assert passed["passed"]
    assert all(passed["checks"].values())

    hardcoded = (
        "unit_price = 9\n"
        "units = 6\n"
        "amount = 54\n"
        "print(amount)"
    )
    failed = coding_assessment.evaluate("python.variables.v1", "cart-total", hardcoded)
    assert not failed["passed"]
    assert not failed["checks"]["uses_required_calculation"]
    assert failed["checks"]["produces_required_state"]
    assert failed["checks"]["prints_required_result"]


def test_independent_assessment_keeps_the_existing_bounded_interpreter_contract():
    with pytest.raises(lab.LabError):
        coding_assessment.evaluate(
            "python.variables.v1",
            "cart-total",
            "import os\nunit_price = 9\nunits = 6\namount = unit_price * units\nprint(amount)",
        )


def test_historical_assessment_version_is_explicit_and_not_implicitly_replaced(monkeypatch):
    current = coding_assessment.public_task("python.variables.v1", "cart-total", "1")
    assert current["assessment_version"] == "1"
    monkeypatch.setitem(coding_assessment.CURRENT_ASSESSMENT_VERSIONS, "python.variables.v1", "future")
    with pytest.raises(KeyError):
        coding_assessment.public_task("python.variables.v1", "cart-total")
    # Stored version-1 evidence remains resolvable even if the current pointer changes.
    historical = coding_assessment.public_task("python.variables.v1", "cart-total", "1")
    assert historical["assessment_version"] == "1"
