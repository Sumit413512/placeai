"""Deterministic first PlaceAI Virtual Company software-engineering scenario."""
from __future__ import annotations

import ast

from app import coding_lab_engine as lab


SCENARIO_ID = "northstar.cart-service.cart-214"
SCENARIO_VERSION = "1"
EVALUATOR_VERSION = "cart-214-v1"
TICKET_ID = "CART-214"
MAX_WORKSPACE_SOURCE = 1100

CURRENT_SCENARIO_VERSIONS = {SCENARIO_ID: SCENARIO_VERSION}

BROKEN_SOURCE = """unit_price = 25

def line_total(quantity):
    return unit_price + quantity

print(line_total(3))"""

REVIEW_REQUEST = (
    "Reviewer change request: negative quantities must never create a negative subtotal. "
    "Clamp quantity to zero before calculating the subtotal, then resubmit."
)

SCENARIOS = {
    SCENARIO_ID: {
        SCENARIO_VERSION: {
            "id": SCENARIO_ID,
            "version": SCENARIO_VERSION,
            "evaluator_version": EVALUATOR_VERSION,
            "simulated": True,
            "company": "Northstar Commerce",
            "role": "Junior Backend Developer",
            "department": "Software Engineering",
            "project": "Cart Service",
            "ticket_id": TICKET_ID,
            "title": "Fix incorrect cart line totals",
            "onboarding": (
                "You are joining a simulated backend team. Cart Service owns deterministic line-total "
                "calculation for checkout. This environment is educational and is not employment."
            ),
            "architecture": (
                "The training replica exposes one bounded Python function, line_total(quantity). "
                "The unit price is supplied by service state and the function returns one integer subtotal."
            ),
            "ticket": (
                "A line priced at 25 with quantity 3 should total 75. The current implementation is wrong. "
                "Reproduce the defect, repair the calculation, run your patch, and submit it for review."
            ),
            "broken_source": BROKEN_SOURCE,
            "review_request": REVIEW_REQUEST,
        },
    },
}

PUBLIC_FIELDS = {
    "id", "version", "simulated", "company", "role", "department",
    "project", "ticket_id", "title", "onboarding", "architecture", "ticket",
}


class ScenarioError(ValueError):
    pass


def definition(scenario_id: str = SCENARIO_ID, version: str | None = None) -> dict:
    try:
        chosen_version = version or CURRENT_SCENARIO_VERSIONS[scenario_id]
        return SCENARIOS[scenario_id][chosen_version]
    except KeyError as exc:
        raise ScenarioError("Simulation scenario version not found.") from exc


def public_scenario(scenario_id: str = SCENARIO_ID, version: str | None = None) -> dict:
    spec = definition(scenario_id, version)
    return {key: spec[key] for key in PUBLIC_FIELDS}


def reproduce(scenario_id: str = SCENARIO_ID, version: str | None = None) -> dict:
    spec = definition(scenario_id, version)
    result = lab.execute(spec["broken_source"])
    actual = result["output"][-1]
    return {
        "actual": actual,
        "required": 75,
        "bug_reproduced": actual != 75,
        "trace": result["trace"],
        "message": "Bug reproduced: the current line-total implementation violates the ticket requirement.",
    }


def run(source: str) -> dict:
    return lab.execute(source)


def _function(tree: ast.AST) -> ast.FunctionDef | None:
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == "line_total":
            return node
    return None


def _required_contract(tree: ast.AST) -> bool:
    function = _function(tree)
    return bool(
        function
        and len(function.args.args) == 1
        and function.args.args[0].arg == "quantity"
    )


def _uses_required_product(tree: ast.AST) -> bool:
    function = _function(tree)
    if not function:
        return False
    for node in ast.walk(function):
        if not isinstance(node, ast.BinOp) or not isinstance(node.op, ast.Mult):
            continue
        names = []
        for operand in (node.left, node.right):
            if isinstance(operand, ast.Name):
                names.append(operand.id)
        if len(names) == 2 and set(names) == {"unit_price", "quantity"}:
            return True
    return False


def _has_negative_guard(tree: ast.AST) -> bool:
    function = _function(tree)
    if not function:
        return False
    for node in ast.walk(function):
        if not isinstance(node, ast.If) or not isinstance(node.test, ast.Compare):
            continue
        test = node.test
        if len(test.ops) != 1 or len(test.comparators) != 1:
            continue
        if not isinstance(test.left, ast.Name) or test.left.id != "quantity":
            continue
        comparator = test.comparators[0]
        if not isinstance(comparator, ast.Constant) or comparator.value != 0:
            continue
        if not isinstance(test.ops[0], (ast.Lt, ast.LtE)):
            continue
        if any(
            isinstance(item, ast.Assign)
            and len(item.targets) == 1
            and isinstance(item.targets[0], ast.Name)
            and item.targets[0].id == "quantity"
            and isinstance(item.value, ast.Constant)
            and item.value.value == 0
            for item in node.body
        ):
            return True
    return False


def _hidden_outputs(source: str, calls: list[tuple[int, int]]) -> list[int]:
    suffix = []
    for unit_price, quantity in calls:
        suffix.append(f"unit_price = {unit_price}")
        suffix.append(f"print(line_total({quantity}))")
    combined = source.rstrip() + "\n" + "\n".join(suffix)
    result = lab.execute(combined)
    return result["output"][-len(calls):]


def evaluate_initial_patch(
    source: str,
    scenario_id: str = SCENARIO_ID,
    version: str | None = None,
) -> dict:
    definition(scenario_id, version)
    tree = lab.parse(source)
    behavior = _hidden_outputs(source, [(7, 4), (11, 5)]) == [28, 55]
    checks = {
        "function_contract": _required_contract(tree),
        "required_calculation": _uses_required_product(tree),
        "hidden_behavior": behavior,
    }
    passed = all(checks.values())
    return {
        "passed": passed,
        "checks": checks,
        "feedback": (
            "Functional patch passed the ticket checks and is ready for code review."
            if passed else
            "The patch does not yet satisfy the function contract, required calculation, and hidden behavior checks."
        ),
        "review_request": definition(scenario_id, version)["review_request"] if passed else None,
    }


def evaluate_review_patch(
    source: str,
    scenario_id: str = SCENARIO_ID,
    version: str | None = None,
) -> dict:
    definition(scenario_id, version)
    tree = lab.parse(source)
    behavior = _hidden_outputs(source, [(7, 4), (7, 0), (7, -3), (11, 5)]) == [28, 0, 0, 55]
    checks = {
        "function_contract": _required_contract(tree),
        "required_calculation": _uses_required_product(tree),
        "negative_quantity_guard": _has_negative_guard(tree),
        "hidden_behavior": behavior,
    }
    passed = all(checks.values())
    return {
        "passed": passed,
        "checks": checks,
        "feedback": (
            "Review patch passed. CART-214 is complete in this simulated workplace."
            if passed else
            "The review patch does not yet satisfy the guard, calculation, and hidden behavior checks."
        ),
    }


def public_result(result: dict) -> dict:
    return {key: value for key, value in result.items() if key != "checks"}


def replay_result(
    outcome: str,
    scenario_id: str = SCENARIO_ID,
    version: str | None = None,
) -> dict:
    """Return a stored outcome without re-running historical hidden evaluators."""
    spec = definition(scenario_id, version)
    if outcome == "initial_passed":
        return {
            "passed": True,
            "feedback": "Functional patch passed the ticket checks and is ready for code review.",
            "review_request": spec["review_request"],
        }
    if outcome == "initial_failed":
        return {
            "passed": False,
            "feedback": (
                "The patch does not yet satisfy the function contract, required calculation, "
                "and hidden behavior checks."
            ),
            "review_request": None,
        }
    if outcome == "review_passed":
        return {
            "passed": True,
            "feedback": "Review patch passed. CART-214 is complete in this simulated workplace.",
        }
    if outcome == "review_failed":
        return {
            "passed": False,
            "feedback": (
                "The review patch does not yet satisfy the guard, calculation, "
                "and hidden behavior checks."
            ),
        }
    raise ScenarioError("Unknown stored simulation outcome.")
