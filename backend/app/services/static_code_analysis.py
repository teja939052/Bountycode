"""Bounded, non-executing Python source structure for formative review.

The parser identifies lexical statements, not runtime events, variable values,
reachability, complexity, grading or correctness. Never compile or execute code.
"""
import ast

MAX_SOURCE = 20_000
MAX_LINES = 500
MAX_NODES = 4_000
MAX_EVENTS = 200

DESCRIPTIONS = {
    "Assign": "Assignment statement: identifies a binding or write in source.",
    "AnnAssign": "Annotated assignment: a declared annotation and possible write.",
    "AugAssign": "Augmented assignment: a read/modify/write expression.",
    "If": "Conditional statement: runtime conditions decide which branch runs.",
    "For": "For loop: iteration depends on the iterable at runtime.",
    "AsyncFor": "Async for loop: iteration depends on the asynchronous iterable.",
    "While": "While loop: the condition controls iteration at runtime.",
    "FunctionDef": "Function definition: its body runs only when called.",
    "AsyncFunctionDef": "Async function definition: its body requires execution.",
    "ClassDef": "Class definition: describes a class body.",
    "Return": "Return statement: leaves a function when reached.",
    "Break": "Break statement: exits the nearest loop if reached.",
    "Continue": "Continue statement: advances the nearest loop if reached.",
    "Try": "Exception-handling structure: actual paths depend on execution.",
    "TryStar": "Exception-group handling structure.",
    "With": "Context manager statement.",
    "AsyncWith": "Asynchronous context manager statement.",
    "Import": "Import statement: modules are not imported by this analysis.",
    "ImportFrom": "Import statement: modules are not imported by this analysis.",
    "Expr": "Expression statement: its value and effects have not been evaluated.",
    "Raise": "Raise statement: an exception would be raised if reached.",
    "Match": "Pattern matching statement: the selected case is unknown.",
}


def _failure(message, diagnostic=None):
    return {"success": False, "source": "unavailable", "language": "python",
            "execution_verified": False, "trace_kind": "unavailable",
            "steps": [], "error": message, **({"diagnostic": diagnostic} if diagnostic else {})}


def analyze_python_structure(code):
    if not isinstance(code, str) or not code.strip():
        return _failure("Enter Python source to inspect its structure.")
    if len(code) > MAX_SOURCE or code.count("\n") + 1 > MAX_LINES:
        return _failure("Source exceeds the static analysis size limit.")
    try:
        tree = ast.parse(code, mode="exec")
    except SyntaxError as exc:
        line = exc.lineno if isinstance(exc.lineno, int) else None
        return _failure("Python syntax could not be parsed.",
                        {"kind": "syntax", "line": line, "column": exc.offset if isinstance(exc.offset, int) and exc.offset > 0 else None, "message": str(exc.msg)[:240]})
    except (ValueError, RecursionError, MemoryError, UnicodeError):
        return _failure("Source cannot be parsed within analysis limits.")

    # Iterative lexical traversal retains the nearest containing statement.
    # Neither statement ancestry nor source order is a runtime call stack.
    nodes = []
    pending = [(tree, None, 0)]
    count = 0
    while pending:
        node, parent, depth = pending.pop()
        count += 1
        if count > MAX_NODES:
            return _failure("Source structure exceeds the node limit.")
        if isinstance(node, ast.stmt) and isinstance(getattr(node, "lineno", None), int):
            nodes.append((node, parent, depth))
            parent, depth = node, depth + 1
        pending.extend((child, parent, depth) for child in reversed(list(ast.iter_child_nodes(node))))
    nodes.sort(key=lambda entry: (entry[0].lineno, entry[0].col_offset))
    if not nodes:
        return _failure("No statements were found.")
    steps = []
    node_ids = {id(node): i for i, (node, _, _) in enumerate(nodes[:MAX_EVENTS], 1)}
    for i, (node, parent, depth) in enumerate(nodes[:MAX_EVENTS], 1):
        kind = type(node).__name__
        steps.append({"step": i, "line": node.lineno, "node_type": kind,
                      "source_structure": {"node_id": i, "parent_id": node_ids.get(id(parent)), "depth": depth,
                          "end_line": node.end_lineno or node.lineno,
                          "parent_line": parent.lineno if parent is not None else None,
                          "parent_kind": type(parent).__name__ if parent is not None else None},
                      "action": kind,
                      "explanation": DESCRIPTIONS.get(kind, "Source statement; runtime behavior is unknown."),
                      "variables": {}})
    return {"success": True, "source": "static_ast", "trace_kind": "static",
            "language": "python", "execution_verified": False, "steps": steps,
            "truncated": len(nodes) > MAX_EVENTS,
            "message": "Static Python structure in source order, not execution order."}
