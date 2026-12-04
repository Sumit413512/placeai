"""Versioned deterministic independent-assessment definitions for the Coding Lab."""
from __future__ import annotations

import ast
import hashlib

from app import coding_lab_engine as lab


ASSESSMENT_VERSION = "1"
EVALUATOR_VERSION = "variables-product-v1"
CURRENT_ASSESSMENT_VERSIONS = {"python.variables.v1": ASSESSMENT_VERSION}

ASSESSMENTS = {
    "python.variables.v1": {
        ASSESSMENT_VERSION: {
            "assessment_id": "python.variables.verify.v1",
            "title": "Variables and expressions · independent verification",
            "version": ASSESSMENT_VERSION,
            "evaluator_version": EVALUATOR_VERSION,
            "variants": (
            {
                "id": "cart-total",
                "prompt": (
                    "Use unit_price and units to calculate amount with multiplication, "
                    "then print amount."
                ),
                "starter": "unit_price = 9\nunits = 6\n# Calculate amount, then print it.\n",
                "left": "unit_price",
                "left_value": 9,
                "right": "units",
                "right_value": 6,
                "target": "amount",
                "expected": 54,
            },
            {
                "id": "ticket-total",
                "prompt": (
                    "Use ticket_price and ticket_count to calculate total with multiplication, "
                    "then print total."
                ),
                "starter": "ticket_price = 12\nticket_count = 5\n# Calculate total, then print it.\n",
                "left": "ticket_price",
                "left_value": 12,
                "right": "ticket_count",
                "right_value": 5,
                "target": "total",
                "expected": 60,
            },
            {
                "id": "box-total",
                "prompt": (
                    "Use box_cost and box_count to calculate order_total with multiplication, "
                    "then print order_total."
                ),
                "starter": "box_cost = 8\nbox_count = 7\n# Calculate order_total, then print it.\n",
                "left": "box_cost",
                "left_value": 8,
                "right": "box_count",
                "right_value": 7,
                "target": "order_total",
                "expected": 56,
            },
            ),
        },
    },
}


def definition(concept_id: str, version: str | None = None) -> dict:
    try:
        chosen_version = version or CURRENT_ASSESSMENT_VERSIONS[concept_id]
        return ASSESSMENTS[concept_id][chosen_version]
    except KeyError as exc:
        raise KeyError("Assessment version not found.") from exc


def variant(concept_id: str, variant_id: str, version: str | None = None) -> dict:
    spec = definition(concept_id, version)
    for item in spec["variants"]:
        if item["id"] == variant_id:
            return item
    raise KeyError("Assessment variant not found.")


def choose_variant(concept_id: str, user_id: str, request_id: str) -> dict:
    spec = definition(concept_id)
    digest = hashlib.sha256(f"{user_id}:{request_id}:{concept_id}".encode("utf-8")).digest()
    return spec["variants"][int.from_bytes(digest[:4], "big") % len(spec["variants"])]


def public_task(concept_id: str, variant_id: str, version: str | None = None) -> dict:
    spec = definition(concept_id, version)
    item = variant(concept_id, variant_id, version)
    return {
        "assessment_id": spec["assessment_id"],
        "assessment_version": spec["version"],
        "evaluator_version": spec["evaluator_version"],
        "title": spec["title"],
        "prompt": item["prompt"],
        "starter": item["starter"],
        "evidence_mode": "independent_platform_assessment",
        "assistance_policy": (
            "PlaceAI hints and reference solutions are disabled for this assessment. "
            "This browser session does not claim to prevent use of external tools."
        ),
    }


def _required_product(tree: ast.AST, item: dict) -> bool:
    required = {item["left"], item["right"]}
    for node in ast.walk(tree):
        if not isinstance(node, ast.Assign) or len(node.targets) != 1:
            continue
        target = node.targets[0]
        value = node.value
        if not (isinstance(target, ast.Name) and target.id == item["target"]):
            continue
        if not (isinstance(value, ast.BinOp) and isinstance(value.op, ast.Mult)):
            continue
        operands = []
        for operand in (value.left, value.right):
            if not isinstance(operand, ast.Name):
                break
            operands.append(operand.id)
        if len(operands) == 2 and set(operands) == required:
            return True
    return False


def public_result(passed: bool) -> dict:
    return {
        "passed": passed,
        "feedback": (
            "Independent assessment passed for this specific concept and assessment version."
            if passed else
            "This submitted attempt did not satisfy every assessment check. "
            "Review the task before starting another attempt."
        ),
        "scope": (
            "This evidence verifies this specific PlaceAI task without PlaceAI hints or "
            "reference solutions. Code execution and debugging remained available. It is "
            "not broad Python mastery and does not prove that external tools were unavailable."
        ),
    }


def evaluate(concept_id: str, variant_id: str, source: str, version: str | None = None) -> dict:
    """Evaluate one immutable assessment version without exposing hidden values."""
    item = variant(concept_id, variant_id, version)
    tree = lab.parse(source)
    result = lab.execute(source)
    final = result["trace"][-1]["variables"] if result["trace"] else {}
    output = result["output"]
    checks = {
        "uses_required_inputs": (
            final.get(item["left"]) == item["left_value"]
            and final.get(item["right"]) == item["right_value"]
        ),
        "uses_required_calculation": _required_product(tree, item),
        "produces_required_state": final.get(item["target"]) == item["expected"],
        "prints_required_result": bool(output) and output[-1] == item["expected"],
    }
    passed = all(checks.values())
    return {**public_result(passed), "checks": checks}
