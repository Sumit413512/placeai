"""Bounded educational Python-subset interpreter. Never executes Python bytecode.

Only explicit integer operations and statements below are implemented. No host
objects, imports, attributes, filesystem, arbitrary calls or networking exist.
The trace records interpreter state, not CPython memory.
"""
import ast
import operator

MAX_SOURCE = 1500
MAX_NODES = 120
MAX_STEPS = 120
MAX_INT = 1_000_000
MAX_OUTPUT = 30
MAX_NAMES = 16
OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
       ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod}
COMPARE = {ast.Eq: operator.eq, ast.NotEq: operator.ne, ast.Lt: operator.lt,
           ast.LtE: operator.le, ast.Gt: operator.gt, ast.GtE: operator.ge}


class LabError(ValueError):
    pass


def integer(value):
    if type(value) is not int or abs(value) > MAX_INT:
        raise LabError("Only bounded integers are supported in this lesson.")
    return value


def identifier(node):
    if not isinstance(node, ast.Name) or not node.id.isascii() or len(node.id) > 24:
        raise LabError("Use a simple variable name.")
    if node.id.startswith("_") or node.id in {"print", "range"}:
        raise LabError("This variable name is reserved.")
    return node.id


def parse(source):
    if not isinstance(source, str) or not source.strip() or len(source) > MAX_SOURCE:
        raise LabError("Enter between 1 and 1,500 characters of code.")
    try:
        tree = ast.parse(source, mode="exec")
    except (SyntaxError, ValueError, RecursionError):
        raise LabError("Syntax error: check indentation, operators and brackets.") from None
    if sum(1 for _ in ast.walk(tree)) > MAX_NODES:
        raise LabError("This example exceeds the supported program size.")
    allowed = (ast.Module, ast.Assign, ast.Name, ast.Load, ast.Store, ast.Constant,
               ast.BinOp, ast.UnaryOp, ast.USub, ast.UAdd, ast.Expr, ast.Call,
               ast.For, ast.If, ast.Compare, *OPS, *COMPARE)
    for node in ast.walk(tree):
        if not isinstance(node, allowed):
            raise LabError("Unsupported syntax in this restricted Python lesson.")
        if isinstance(node, ast.Constant):
            integer(node.value)
        if isinstance(node, ast.Call):
            if (not isinstance(node.func, ast.Name) or node.func.id not in {"print", "range"}
                    or len(node.args) != 1 or node.keywords):
                raise LabError("Only print(value) and range(stop) are supported.")
        if isinstance(node, ast.Assign):
            if len(node.targets) != 1:
                raise LabError("Assign one variable at a time.")
            identifier(node.targets[0])
        if isinstance(node, ast.For):
            identifier(node.target)
            if (node.orelse or not isinstance(node.iter, ast.Call)
                    or not isinstance(node.iter.func, ast.Name) or node.iter.func.id != "range"):
                raise LabError("Use for variable in range(stop).")
        if isinstance(node, ast.Compare) and len(node.ops) != 1:
            raise LabError("Use one comparison at a time.")
    return tree


def execute(source):
    tree = parse(source)
    values, output, trace = {}, [], []

    def record(node, event, before):
        if len(trace) >= MAX_STEPS:
            raise LabError("Step limit reached. Try a smaller loop.")
        trace.append({"line": node.lineno, "event": event, "before": before,
                      "variables": dict(values), "output": list(output)})

    def store(name, value):
        if name not in values and len(values) >= MAX_NAMES:
            raise LabError("Too many variables.")
        values[name] = integer(value)

    def expr(node):
        if isinstance(node, ast.Constant):
            return integer(node.value)
        if isinstance(node, ast.Name):
            name = identifier(node)
            if name not in values:
                raise LabError("Variable is not defined: " + name)
            return values[name]
        if isinstance(node, ast.UnaryOp):
            value = expr(node.operand)
            return integer(-value if isinstance(node.op, ast.USub) else value)
        if isinstance(node, ast.BinOp):
            a, b = expr(node.left), expr(node.right)
            try:
                return integer(OPS[type(node.op)](a, b))
            except ZeroDivisionError:
                raise LabError("Cannot divide by zero.") from None
        raise LabError("Use an integer expression.")

    def block(nodes):
        for node in nodes:
            before = dict(values)
            if isinstance(node, ast.Assign):
                store(identifier(node.targets[0]), expr(node.value))
                record(node, "assignment", before)
            elif isinstance(node, ast.Expr):
                if not isinstance(node.value, ast.Call) or node.value.func.id != "print":
                    raise LabError("Use print(value) to show output.")
                if len(output) >= MAX_OUTPUT:
                    raise LabError("Output limit reached.")
                output.append(expr(node.value.args[0]))
                record(node, "print", before)
            elif isinstance(node, ast.For):
                stop = expr(node.iter.args[0])
                if not 0 <= stop <= 30:
                    raise LabError("Use range(0) through range(30).")
                for item in range(stop):
                    before = dict(values)
                    store(identifier(node.target), item)
                    record(node, "iteration", before)
                    block(node.body)
                record(node, "loop finished", dict(values))
            elif isinstance(node, ast.If):
                cond = node.test
                if not isinstance(cond, ast.Compare):
                    raise LabError("Use a comparison in the condition.")
                truth = COMPARE[type(cond.ops[0])](expr(cond.left), expr(cond.comparators[0]))
                record(node, "condition true" if truth else "condition false", before)
                block(node.body if truth else node.orelse)
            else:
                raise LabError("Unsupported statement.")

    block(tree.body)
    return {"output": output, "trace": trace}


LESSONS = {
    "python.variables.v1": {
        "title": "Variables and expressions",
        "explanation": "A variable is a name bound to a value. Assignment evaluates the right side before updating the name.",
        "hinglish": "Variable ek naam hai jo value ko refer karta hai. Assignment mein pehle right side calculate hoti hai, phir variable update hota hai.",
        "example": "price = 5\nquantity = 3\ntotal = price * quantity\nprint(total)",
        "debug": "price = 5\nquantity = 3\ntotal = price + quantity\nprint(total)",
        "challenge": "Calculate the total for 4 items costing 7 each. Set variables price and quantity, multiply them into total, then print total.",
        "starter": "price = 7\nquantity = 4\ntotal = price + quantity\nprint(total)",
        "hint": "Multiplication uses *. Inspect the value of total before print.",
        "expected": [28], "required": {"price": 7, "quantity": 4, "total": 28},
        "prerequisites": [],
    },
    "python.loops.v1": {
        "title": "Loops and running totals",
        "explanation": "range(stop) produces integers from zero up to, but not including, stop. The loop body executes once for each integer.",
        "hinglish": "range(stop) zero se stop ke pehle tak integers deta hai. Loop body har integer ke liye ek baar execute hoti hai.",
        "example": "total = 0\nfor i in range(4):\n    total = total + i\nprint(total)",
        "debug": "total = 0\nfor i in range(4):\n    total = i\nprint(total)",
        "challenge": "Use a for loop to add the integers from 0 through 5. Store the sum in total and print it.",
        "starter": "total = 0\nfor i in range(6):\n    total = i\nprint(total)",
        "hint": "Each iteration must add i to the previous total, not replace it.",
        "expected": [15], "required": {"total": 15},
        "prerequisites": ["python.variables.v1"],
    },
    "python.conditions.v1": {
        "title": "Conditions and decisions",
        "explanation": "A condition evaluates to true or false. Only the matching branch runs, so the trace shows the decision before its statements.",
        "hinglish": "Condition true ya false evaluate hoti hai. Sirf matching branch run hoti hai, isliye trace pehle decision aur phir statements dikhata hai.",
        "example": "score = 72\nif score >= 60:\n    result = 1\nelse:\n    result = 0\nprint(result)",
        "debug": "score = 72\nif score < 60:\n    result = 1\nelse:\n    result = 0\nprint(result)",
        "challenge": "Set temperature to 32. If it is greater than 30, set warning to 1; otherwise set warning to 0. Print warning.",
        "starter": "temperature = 32\nif temperature < 30:\n    warning = 1\nelse:\n    warning = 0\nprint(warning)",
        "hint": "Compare temperature with 30 using > so the hot-weather branch runs.",
        "expected": [1], "required": {"temperature": 32, "warning": 1},
        "required_events": {"condition true": 1},
        "prerequisites": ["python.variables.v1"],
    },
}


def public_lesson(key):
    return {"id": key, **{k: v for k, v in LESSONS[key].items()
                         if k not in {"expected", "required", "required_events"}}}


def hint(key, level):
    lesson = LESSONS[key]
    levels = {
        1: "What value should change after the important expression or decision runs? Inspect that trace step.",
        2: lesson["explanation"],
        3: lesson["hint"],
        4: "Compare your code with this intentionally incomplete direction: " + lesson["starter"].splitlines()[0],
        5: "Verified reference approach:\n" + _reference_solution(key),
    }
    return levels[level]


def _reference_solution(key):
    if key == "python.variables.v1":
        return "price = 7\nquantity = 4\ntotal = price * quantity\nprint(total)"
    if key == "python.loops.v1":
        return "total = 0\nfor i in range(6):\n    total = total + i\nprint(total)"
    if key == "python.conditions.v1":
        return "temperature = 32\nif temperature > 30:\n    warning = 1\nelse:\n    warning = 0\nprint(warning)"
    raise LabError("Lesson not found.")


def assess(key, source):
    lesson = LESSONS[key]
    result = execute(source)
    last = result["trace"][-1]["variables"] if result["trace"] else {}
    correct = result["output"] == lesson["expected"] and all(
        last.get(name) == value for name, value in lesson["required"].items())
    required_events = lesson.get("required_events", {})
    correct = correct and all(sum(x["event"] == event for x in result["trace"]) == count
                              for event, count in required_events.items())
    if key == "python.loops.v1":
        correct = correct and sum(x["event"] == "iteration" for x in result["trace"]) == 6
    if key == "python.variables.v1":
        correct = correct and any(x["event"] == "assignment" and x["variables"].get("total") == 28
                                  for x in result["trace"])
    return {**result, "passed": correct,
            "feedback": "This exercise passed its checks. It is practice evidence, not full skill mastery."
            if correct else "Check the output and variable values against the requirements."}
