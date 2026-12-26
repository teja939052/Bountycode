"""Bounded presentation of the exact Kinetic worked example.

No generated answer, inferred trace, arbitrary execution or learner evidence.
Structured views are used only when literal source material supports them.
Narrative frames quote the existing problem/explanation, not new states.
"""
import ast
from fractions import Fraction
import operator
import re

from app.services.practice_visuals import sequence

VERSION = "source-example-v1"
KINDS = {"source_narrative", "literal_arrays", "checked_arithmetic", "explicit_timeline", "source_pseudocode", "source_clause_sequence"}
_NUMBER = r"[+\-−]?\d{1,8}(?:\.\d{1,6})?"
_ARRAY = re.compile(r"(?i)(?:\b(?:array|list|values|input|start|result|output|gives|giving|displays)\b\s*(?:is\s*|=\s*|:\s*)?|\b[a-z][a-z0-9_]{0,15}\s*=\s*)\[(" + _NUMBER + r"(?:\s*,\s*" + _NUMBER + r"){1,23})\]")
_CALC = re.compile(r"(?<![\w.])(" + _NUMBER + r"(?:\s*[+*/×÷−-]\s*" + _NUMBER + r"){1,12})\s*=\s*(" + _NUMBER + r")(?=$|[\s;,.!?])")
_TIMELINE = re.compile(r"(?i)\btimeline:\s*(\d{1,6}[–—-]\d{1,6}(?:\s*,\s*\d{1,6}[–—-]\d{1,6}){1,11})")
_ASSIGN = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,30}\s*←\s*[^\n]{1,140}$")


def _cell(label, value):
    return {"label": label, "value": value}


def _chunks(text):
    # Preserve every non-whitespace character; split on spaces when possible.
    # The canonical source explanation remains the authority.
    lines = []
    for line in text.strip().splitlines():
        line = line.strip()
        while len(line) > 180:
            cut = line.rfind(" ", 1, 181)
            cut = cut if cut > 0 else 180
            lines.append(line[:cut])
            line = line[cut:].lstrip()
        if line:
            lines.append(line)
    return lines


def _narrative(text, caption):
    chunks = _chunks(text)
    return [{"layout": "passage", "caption": caption,
             "cells": [_cell("Source text" if len(chunks) == 1 else f"Excerpt {i+1}", part)
                       for i, part in enumerate(chunks)]}] if 1 <= len(chunks) <= 12 else []


def _arrays(text):
    # These are literal views of named arrays, not inferred before/after
    # transformations. Never call an interval or arbitrary bracketed prose an array.
    frames = []
    for match in list(_ARRAY.finditer(text))[:8]:
        values = [x.strip() for x in match[1].split(",")]
        frames.append({"layout": "array", "caption": "Literal array in the authored example",
                       "cells": [_cell("Source excerpt", match[0])],
                       "visual": {"kind":"indexed_array", "label":"Source array", "items": values, "changed":[]}})
    return frames


def _fraction_expression(expression):
    """Small arithmetic grammar. Exact fractions; no eval, powers or names."""
    expr = expression.replace("×", "*").replace("÷", "/").replace("−", "-")
    if len(expr) > 160 or not re.fullmatch(r"[\d.+*/\- \t]+", expr):
        raise ValueError("unsupported arithmetic")
    tree = ast.parse(expr.strip(), mode="eval")
    if sum(1 for _ in ast.walk(tree)) > 65:
        raise ValueError("arithmetic budget")
    ops = {ast.Add:operator.add, ast.Sub:operator.sub, ast.Mult:operator.mul, ast.Div:operator.truediv}

    def visit(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            token = ast.get_source_segment(expr.strip(), node)
            value = Fraction(token)
        elif isinstance(node, ast.UnaryOp) and type(node.op) in (ast.UAdd, ast.USub):
            value = visit(node.operand) * (-1 if isinstance(node.op, ast.USub) else 1)
        elif isinstance(node, ast.BinOp) and type(node.op) in ops:
            value = ops[type(node.op)](visit(node.left), visit(node.right))
        else:
            raise ValueError("unsupported arithmetic node")
        if value.numerator.bit_length() > 128 or value.denominator.bit_length() > 128:
            raise ValueError("arithmetic budget")
        return value
    return visit(tree.body)


def _calculations(text):
    frames = []
    for match in list(_CALC.finditer(text))[:8]:
        try:
            if _fraction_expression(match[1]) != Fraction(match[2].replace("−", "-")):
                continue
        except (ValueError, SyntaxError, ZeroDivisionError, OverflowError):
            continue
        frames.append({"layout":"relation", "caption":"Verified arithmetic equality from the authored explanation",
                       "cells":[_cell("Expression",match[1]),_cell("Equals",match[2])]})
    return frames


def _timeline(text):
    match = _TIMELINE.search(text)
    if not match:
        return []
    intervals = [x.strip() for x in match[1].split(",")]
    edges = [tuple(map(int,re.split(r"[–—-]",x))) for x in intervals]
    if any(a>=b for a,b in edges) or any(b!=c for (_,b),(c,_) in zip(edges,edges[1:])):
        return []
    return [{"layout":"timeline","caption":"Intervals explicitly stated in the source",
             "cells":[_cell(f"Interval {i+1}",x) for i,x in enumerate(intervals)]}]


def _pseudocode(text):
    lines = [x.strip() for x in text.splitlines() if x.strip()]
    if not 2 <= len(lines) <= 12 or not all(_ASSIGN.fullmatch(x) or re.fullmatch(r"PRINT\s+.{1,140}",x) for x in lines):
        return []
    return [{"layout":"flow","caption":"Source instruction order (not an execution trace)",
             "cells":[_cell(f"Instruction {i+1}",x) for i,x in enumerate(lines)]}]


def _clauses(text):
    # Exact semicolon-delimited source statements; progressively show the
    # authored clauses without claiming they are temporal execution states.
    pieces = [x.strip() for x in re.split(r"(?<=;)\s*|\n+", text) if x.strip()]
    if not 2 <= len(pieces) <= 6 or any(not 3 <= len(x) <= 180 for x in pieces):
        return []
    return [{"layout":"relation", "caption":"Source clauses in reading order (not an execution trace)",
             "cells":[_cell(f"Clause {i+1}",x) for i,x in enumerate(pieces[:n])]}
            for n in range(1,len(pieces)+1)]


def example_visual(raw):
    """Project only the source's worked example; never practices or assessment."""
    if not isinstance(raw,dict) or not str(raw.get("slug","")).startswith("kinetic.") or raw.get("slug") != raw.get("lesson_id") or not raw.get("planning_id"):
        return None
    example = raw.get("worked_example")
    if not isinstance(example,dict):
        return None
    problem, explanation = example.get("problem"), example.get("explanation")
    if not all(isinstance(x,str) and x.strip() and len(x)<=2000 for x in (problem,explanation)):
        return None
    first,last = _narrative(problem,"Worked example from the lesson source"),_narrative(explanation,"Authored reasoning")
    if not first or not last:
        return None
    kind, before, after = "source_narrative", [], []
    before,after = _arrays(problem),_arrays(explanation)
    if before or after:
        kind = "literal_arrays"
    elif after := _calculations(explanation):
        kind = "checked_arithmetic"
    elif before := _timeline(problem):
        kind = "explicit_timeline"
    elif raw.get("domain") in ("pseudocode","ct") and (before := _pseudocode(problem)):
        kind = "source_pseudocode"
    else:
        before,after = _clauses(problem),_clauses(explanation)
        if before or after:
            kind = "source_clause_sequence"
    frames = sequence(first + before + after + last, limit=20)
    if not frames:
        return None
    return {"version":VERSION, "kind":kind, "frames":frames, "execution_verified":False}


def valid_example_visual(raw):
    return (isinstance(raw,dict) and set(raw)=={"version","kind","frames","execution_verified"}
            and raw.get("version")==VERSION and isinstance(raw.get("kind"),str) and raw["kind"] in KINDS
            and raw.get("execution_verified") is False
            and isinstance(raw.get("frames"),list) and 2<=len(raw["frames"])<=20
            and sequence(raw["frames"],limit=20) is not None)
