import pytest
from app.coding_lab_engine import LabError, execute, assess, hint, LESSONS, public_lesson


def test_reference_examples():
    assert execute(LESSONS["python.variables.v1"]["example"])["output"] == [15]
    result = execute(LESSONS["python.loops.v1"]["example"])
    assert result["output"] == [6]
    assert [x["variables"]["i"] for x in result["trace"] if x["event"] == "iteration"] == [0, 1, 2, 3]
    changes = [x for x in result["trace"] if x["line"] == 3]
    assert changes[-1]["before"]["total"] == 3
    assert changes[-1]["variables"]["total"] == 6
    condition = execute(LESSONS["python.conditions.v1"]["example"])
    assert condition["output"] == [1]
    assert any(step["event"] == "condition true" for step in condition["trace"])
    function = execute(LESSONS["python.functions.v1"]["example"])
    assert function["output"] == [12]
    call = next(step for step in function["trace"] if step["event"] == "call double")
    assert call["stack"] == [{"name": "double", "locals": {"number": 6}}]
    assert any(step["event"] == "return double" for step in function["trace"])


@pytest.mark.parametrize("source", [
    "import os", "print(open(1))", "print((1).__class__)", "while 1:\n    print(1)",
    "print(10 ** 999)", "print(1 // 0)", "print(unknown)",
    "for i in range(31):\n    print(i)", "print(1000000 * 1000000)",
    "for i in range(30):\n    for j in range(30):\n        x = 1",
    "x = 'text'", "print(True)", "a = b = 3", "for i in range(1):\n    x = 1\nelse:\n    x = 2",
    "def bad(a, b):\n    return a\nprint(bad(1, 2))",
    "def recurse(value):\n    return recurse(value)\nprint(recurse(1))",
    "def no_return(value):\n    changed = value + 1\nprint(no_return(1))",
    "def nested(value):\n    def hidden(item):\n        return item\n    return value\nprint(nested(1))",
    "def same(value):\n    return value\ndef same(value):\n    return value\nprint(same(1))",
    "if 1 == 1:\n    def hidden(value):\n        return value\nprint(hidden(1))",
])
def test_rejected_or_bounded(source):
    with pytest.raises(LabError):
        execute(source)


def test_condition_trace():
    result = execute("x = 2\nif x > 1:\n    print(x)\nelse:\n    print(0)")
    assert result["output"] == [2]
    assert result["trace"][1]["event"] == "condition true"


def test_challenge():
    assert not assess("python.variables.v1", LESSONS["python.variables.v1"]["starter"])["passed"]
    assert assess("python.variables.v1", "price = 7\nquantity = 4\ntotal = price * quantity\nprint(total)")["passed"]
    assert not assess("python.loops.v1", "print(15)")["passed"]
    assert assess("python.loops.v1", "total = 0\nfor i in range(6):\n    total = total + i\nprint(total)")["passed"]
    condition = "temperature = 32\nif temperature > 30:\n    warning = 1\nelse:\n    warning = 0\nprint(warning)"
    assert assess("python.conditions.v1", condition)["passed"]
    assert not assess("python.conditions.v1", "warning = 1\nprint(warning)")["passed"]
    function = "def increase(score):\n    updated = score + 5\n    return updated\nresult = increase(10)\nprint(result)"
    assert assess("python.functions.v1", function)["passed"]
    assert not assess("python.functions.v1", "result = 15\nprint(result)")["passed"]
    assert "expected" not in public_lesson("python.variables.v1")
    assert "required_events" not in public_lesson("python.conditions.v1")


def test_progressive_hints_are_deterministic_and_levelled():
    assert "What value" in hint("python.variables.v1", 1)
    assert hint("python.variables.v1", 3) == LESSONS["python.variables.v1"]["hint"]
    assert "price = 7" in hint("python.variables.v1", 5)
    assert "def increase" in hint("python.functions.v1", 5)
