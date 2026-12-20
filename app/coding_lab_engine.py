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
MAX_FUNCTIONS = 4
MAX_CALL_DEPTH = 4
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


def function_name(name):
    if (not isinstance(name, str) or not name.isascii() or not name.isidentifier()
            or len(name) > 24 or name.startswith("_") or name in {"print", "range"}):
        raise LabError("Use a simple function name.")
    return name


def parse(source):
    if not isinstance(source, str) or not source.strip() or len(source) > MAX_SOURCE:
        raise LabError("Enter between 1 and 1,500 characters of code.")
    try:
        tree = ast.parse(source, mode="exec")
    except (SyntaxError, ValueError, RecursionError):
        raise LabError("Syntax error: check indentation, operators and brackets.") from None
    if sum(1 for _ in ast.walk(tree)) > MAX_NODES:
        raise LabError("This example exceeds the supported program size.")
    top_functions = [node for node in tree.body if isinstance(node, ast.FunctionDef)]
    top_function_ids = {id(node) for node in top_functions}
    if len(top_functions) > MAX_FUNCTIONS or len({node.name for node in top_functions}) != len(top_functions):
        raise LabError("Use up to four uniquely named functions.")
    allowed = (ast.Module, ast.Assign, ast.Name, ast.Load, ast.Store, ast.Constant,
               ast.BinOp, ast.UnaryOp, ast.USub, ast.UAdd, ast.Expr, ast.Call,
               ast.For, ast.If, ast.Compare, ast.FunctionDef, ast.arguments,
               ast.arg, ast.Return, *OPS, *COMPARE)
    for node in ast.walk(tree):
        if not isinstance(node, allowed):
            raise LabError("Unsupported syntax in this restricted Python lesson.")
        if isinstance(node, ast.Constant):
            integer(node.value)
        if isinstance(node, ast.Call):
            if (not isinstance(node.func, ast.Name) or len(node.args) != 1 or node.keywords):
                raise LabError("Use one positional argument in supported calls.")
            if node.func.id not in {"print", "range"}:
                function_name(node.func.id)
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
        if isinstance(node, ast.FunctionDef):
            if id(node) not in top_function_ids:
                raise LabError("Define functions only at the top level.")
            function_name(node.name)
            args = node.args
            if (len(args.args) != 1 or args.posonlyargs or args.kwonlyargs or args.vararg
                    or args.kwarg or args.defaults or args.kw_defaults or node.decorator_list
                    or node.returns or node.type_comment):
                raise LabError("Define a function with one plain parameter.")
            function_name(args.args[0].arg)
            if (not node.body or not isinstance(node.body[-1], ast.Return)
                    or any(isinstance(item, (ast.FunctionDef, ast.For)) for item in node.body)
                    or sum(isinstance(item, ast.Return) for item in ast.walk(node)) != 1):
                raise LabError("A function must finish with one return statement.")
    if any(isinstance(node, ast.Return) for node in tree.body):
        raise LabError("Return must be inside a function.")
    return tree


class _ReturnValue(Exception):
    def __init__(self, value):
        self.value = value


def execute(source):
    tree = parse(source)
    values, output, trace, functions, frames = {}, [], [], {}, []

    def visible_values():
        return {**values, **(frames[-1]["locals"] if frames else {})}

    def stack_snapshot():
        return [{"name": frame["name"], "locals": dict(frame["locals"])} for frame in frames]

    def record(node, event, before):
        if len(trace) >= MAX_STEPS:
            raise LabError("Step limit reached. Try a smaller loop.")
        trace.append({"line": node.lineno, "event": event, "before": before,
                      "variables": visible_values(), "output": list(output),
                      "stack": stack_snapshot()})

    def store(name, value):
        scope = frames[-1]["locals"] if frames else values
        if name not in scope and len(scope) >= MAX_NAMES:
            raise LabError("Too many variables.")
        scope[name] = integer(value)

    def lookup(name):
        if frames and name in frames[-1]["locals"]:
            return frames[-1]["locals"][name]
        if name in values:
            return values[name]
        raise LabError("Variable is not defined: " + name)

    def call(node):
        name = function_name(node.func.id)
        if name not in functions:
            raise LabError("Function is not defined: " + name)
        if len(frames) >= MAX_CALL_DEPTH or any(frame["name"] == name for frame in frames):
            raise LabError("Recursive or deeply nested calls are not supported in this lesson.")
        argument = expr(node.args[0])
        definition = functions[name]
        before = visible_values()
        frames.append({"name": name, "locals": {definition.args.args[0].arg: argument}})
        record(node, "call " + name, before)
        try:
            block(definition.body)
        except _ReturnValue as result:
            value = integer(result.value)
        else:
            raise LabError("Function did not return a value.")
        record(definition.body[-1], "return " + name, visible_values())
        frames.pop()
        return value

    def expr(node):
        if isinstance(node, ast.Constant):
            return integer(node.value)
        if isinstance(node, ast.Name):
            name = identifier(node)
            return lookup(name)
        if isinstance(node, ast.UnaryOp):
            value = expr(node.operand)
            return integer(-value if isinstance(node.op, ast.USub) else value)
        if isinstance(node, ast.BinOp):
            a, b = expr(node.left), expr(node.right)
            try:
                return integer(OPS[type(node.op)](a, b))
            except ZeroDivisionError:
                raise LabError("Cannot divide by zero.") from None
        if isinstance(node, ast.Call):
            return call(node)
        raise LabError("Use an integer expression.")

    def block(nodes):
        for node in nodes:
            before = visible_values()
            if isinstance(node, ast.Assign):
                store(identifier(node.targets[0]), expr(node.value))
                record(node, "assignment", before)
            elif isinstance(node, ast.FunctionDef):
                if frames:
                    raise LabError("Nested functions are not supported.")
                functions[node.name] = node
                record(node, "function defined", before)
            elif isinstance(node, ast.Return):
                if not frames:
                    raise LabError("Return must be inside a function.")
                raise _ReturnValue(expr(node.value))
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
                    before = visible_values()
                    store(identifier(node.target), item)
                    record(node, "iteration", before)
                    block(node.body)
                record(node, "loop finished", visible_values())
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
    "python.functions.v1": {
        "title": "Functions and parameters",
        "explanation": "A function groups reusable steps. The argument becomes a local parameter, and return sends one verified value back to the caller.",
        "hinglish": "Function reusable steps ka group hai. Argument local parameter banta hai, aur return verified value caller ko wapas deta hai.",
        "example": "def double(number):\n    result = number * 2\n    return result\nanswer = double(6)\nprint(answer)",
        "debug": "def double(number):\n    result = number + 2\n    return result\nanswer = double(6)\nprint(answer)",
        "challenge": "Create increase(score) with one parameter. Add 5, return the updated value, call it with 10, store it in result and print result.",
        "starter": "def increase(score):\n    updated = score + 2\n    return updated\nresult = increase(10)\nprint(result)",
        "hint": "Inside increase, add 5 to score and return that updated value.",
        "expected": [15], "required": {"result": 15},
        "required_events": {"call increase": 1, "return increase": 1},
        "prerequisites": ["python.variables.v1", "python.loops.v1", "python.conditions.v1"],
    },
}


def public_lesson(key):
    return {"id": key, **{k: v for k, v in LESSONS[key].items()
                         if k not in {"expected", "required", "required_events", "hint"}}}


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
    if key == "python.functions.v1":
        return "def increase(score):\n    updated = score + 5\n    return updated\nresult = increase(10)\nprint(result)"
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
