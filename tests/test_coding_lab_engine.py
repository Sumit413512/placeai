import pytest
from app.coding_lab_engine import LabError, execute, assess, LESSONS, public_lesson


def test_reference_examples():
    assert execute(LESSONS["python.variables.v1"]["example"])["output"] == [15]
    result = execute(LESSONS["python.loops.v1"]["example"])
    assert result["output"] == [6]
    assert [x["variables"]["i"] for x in result["trace"] if x["event"] == "iteration"] == [0, 1, 2, 3]
    changes = [x for x in result["trace"] if x["line"] == 3]
    assert changes[-1]["before"]["total"] == 3
    assert changes[-1]["variables"]["total"] == 6


@pytest.mark.parametrize("source", [
    "import os", "print(open(1))", "print((1).__class__)", "while 1:\n    print(1)",
    "print(10 ** 999)", "print(1 // 0)", "print(unknown)",
    "for i in range(31):\n    print(i)", "print(1000000 * 1000000)",
    "for i in range(30):\n    for j in range(30):\n        x = 1",
    "x = 'text'", "print(True)", "a = b = 3", "for i in range(1):\n    x = 1\nelse:\n    x = 2",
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
    assert "expected" not in public_lesson("python.variables.v1")
