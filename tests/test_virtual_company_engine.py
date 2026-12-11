import pytest

from app import virtual_company_engine as company
from app.coding_lab_engine import LabError


def test_public_scenario_hides_authoritative_evaluator_data():
    item = company.public_scenario("software.checkout-bug.v1")
    assert item["role"] == "Junior Software Engineer"
    assert item["ticket_id"] == "SIM-ENG-101"
    assert "simulated professional experience" in item["simulation_notice"]
    assert "hidden_tests" not in item
    assert "correct_root_cause" not in item


def test_server_owned_bug_reproduces_before_the_fix():
    result = company.reproduce("software.checkout-bug.v1")
    assert result["reproduced"]
    assert result["actual"] == 130
    assert result["expected"] == 110
    assert result["trace"]


def test_fix_must_generalize_beyond_the_visible_example():
    correct = (
        "def checkout(total):\n"
        "    discount = 10\n"
        "    final = total - discount\n"
        "    return final\n"
        "price = checkout(120)\n"
        "print(price)"
    )
    result = company.evaluate_fix("software.checkout-bug.v1", correct)
    assert result["passed"]
    assert result["visible_test"]["passed"]
    assert result["hidden_tests"] == {"total": 2, "passed": 2}

    hardcoded = (
        "def checkout(total):\n"
        "    return 110\n"
        "price = checkout(120)\n"
        "print(price)"
    )
    failed = company.evaluate_fix("software.checkout-bug.v1", hardcoded)
    assert not failed["passed"]
    assert failed["visible_test"]["passed"]
    assert failed["hidden_tests"]["passed"] == 0


def test_simulation_uses_the_existing_bounded_code_engine():
    with pytest.raises(LabError):
        company.evaluate_fix(
            "software.checkout-bug.v1",
            "import os\ndef checkout(total):\n    return total\nprint(checkout(120))",
        )


def test_review_is_objective_and_versioned_scenario_is_stable():
    options = company.review_options("software.checkout-bug.v1")
    assert {item["id"] for item in options} == {"added_discount", "wrong_parameter", "missing_output"}
    assert company.evaluate_review("software.checkout-bug.v1", "added_discount")["correct"]
    assert not company.evaluate_review("software.checkout-bug.v1", "missing_output")["correct"]
