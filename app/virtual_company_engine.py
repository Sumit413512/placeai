"""Deterministic first Virtual Company scenario.

This module defines a clearly simulated software-engineering workplace. Authoritative
state transitions and evaluation are deterministic; generative AI is not involved.
"""
from __future__ import annotations

import hashlib

from app import coding_lab_engine as lab


SCENARIOS = {
    "software.checkout-bug.v1": {
        "scenario_id": "software.checkout-bug.v1",
        "version": "1",
        "company": "PlaceAI Practice Company",
        "product": "CartFlow",
        "role": "Junior Software Engineer",
        "ticket_id": "SIM-ENG-101",
        "title": "Checkout total is higher than expected after discount",
        "summary": (
            "A checkout calculation is producing the wrong total for a reported order. "
            "Reproduce the defect, inspect the implementation, repair it, pass hidden tests, "
            "then identify the root cause during review."
        ),
        "simulation_notice": (
            "This is a PlaceAI simulated professional experience. It is not employment "
            "history and must not be represented as work for a real employer."
        ),
        "onboarding": {
            "product_context": (
                "CartFlow is a simulated checkout service used only inside PlaceAI. "
                "The current ticket concerns one small pricing helper."
            ),
            "engineering_expectation": (
                "Reproduce the reported behavior before changing code. Keep the existing "
                "function name and parameter contract, then verify the fix with tests."
            ),
        },
        "bug_report": {
            "reported_input": 120,
            "reported_actual": 130,
            "reported_expected": 110,
        },
        "buggy_source": (
            "def checkout(total):\n"
            "    discount = 10\n"
            "    final = total + discount\n"
            "    return final\n"
            "price = checkout(120)\n"
            "print(price)"
        ),
        "hidden_tests": ((175, 165), (80, 70)),
        "root_cause_options": (
            {"id": "added_discount", "label": "The discount was added instead of subtracted."},
            {"id": "wrong_parameter", "label": "The checkout function received the wrong parameter."},
            {"id": "missing_output", "label": "The program failed because it did not print a result."},
        ),
        "correct_root_cause": "added_discount",
    },
}


def scenario(key: str) -> dict:
    try:
        return SCENARIOS[key]
    except KeyError as exc:
        raise KeyError("Simulation scenario not found.") from exc


def catalog_scenario(key: str) -> dict:
    item = scenario(key)
    return {
        field: item[field]
        for field in (
            "scenario_id", "version", "company", "product", "role", "ticket_id",
            "title", "summary", "simulation_notice",
        )
    }


def public_scenario(key: str, state: str = "onboarding") -> dict:
    item = scenario(key)
    result = {**catalog_scenario(key), "onboarding": item["onboarding"]}
    if state in {"reproducing", "implementing", "review", "completed"}:
        result["bug_report"] = item["bug_report"]
    if state in {"implementing", "review", "completed"}:
        result["buggy_source"] = item["buggy_source"]
    if state in {"review", "completed"}:
        result["root_cause_options"] = item["root_cause_options"]
    return result


def reproduce(key: str) -> dict:
    item = scenario(key)
    result = lab.execute(item["buggy_source"])
    actual = result["output"][-1] if result["output"] else None
    expected = item["bug_report"]["reported_expected"]
    return {
        "reproduced": actual == item["bug_report"]["reported_actual"] and actual != expected,
        "actual": actual,
        "expected": expected,
        "trace": result["trace"],
        "message": (
            "Defect reproduced. The current implementation produces the reported incorrect result."
            if actual == item["bug_report"]["reported_actual"] and actual != expected
            else "The server-owned defect did not reproduce as expected."
        ),
    }


def run_candidate(source: str) -> dict:
    return lab.execute(source)


def _digest(source: str) -> str:
    return hashlib.sha256(source.encode("utf-8")).hexdigest()


def evaluate_fix(key: str, source: str) -> dict:
    """Evaluate the submitted fix with visible and server-owned hidden cases."""
    item = scenario(key)
    visible = lab.execute(source)
    visible_output = visible["output"][-1] if visible["output"] else None
    visible_passed = visible_output == item["bug_report"]["reported_expected"]

    hidden_lines = []
    for index, (value, _) in enumerate(item["hidden_tests"], start=1):
        hidden_lines.extend([
            f"hidden_{index} = checkout({value})",
            f"print(hidden_{index})",
        ])
    hidden_result = lab.execute(source + "\n" + "\n".join(hidden_lines))
    count = len(item["hidden_tests"])
    hidden_outputs = hidden_result["output"][-count:] if len(hidden_result["output"]) >= count else []
    hidden_pass_count = sum(
        actual == expected
        for actual, (_, expected) in zip(hidden_outputs, item["hidden_tests"])
    )
    hidden_passed = len(hidden_outputs) == count and hidden_pass_count == count
    passed = visible_passed and hidden_passed
    return {
        "passed": passed,
        "visible_test": {
            "input": item["bug_report"]["reported_input"],
            "expected": item["bug_report"]["reported_expected"],
            "actual": visible_output,
            "passed": visible_passed,
        },
        "hidden_tests": {"total": count, "passed": hidden_pass_count},
        "source_digest": _digest(source),
        "message": (
            "Visible and hidden checkout tests passed. The fix is ready for code review."
            if passed else
            "The fix has not passed every required test yet."
        ),
    }


def review_options(key: str) -> tuple[dict, ...]:
    return scenario(key)["root_cause_options"]


def evaluate_review(key: str, root_cause_id: str) -> dict:
    correct = root_cause_id == scenario(key)["correct_root_cause"]
    return {
        "correct": correct,
        "message": (
            "Root cause confirmed. The simulated ticket can be completed."
            if correct else
            "That root cause does not match the defect demonstrated by the code change."
        ),
    }
