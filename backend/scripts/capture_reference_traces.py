"""Operator-only recording of checked-in Python reference executions.

This is NOT a sandbox for learner submissions. Never import or invoke it from
a web endpoint. Run from backend with a trusted repository checkout:
python -m scripts.capture_reference_traces --output /tmp/bc-reference-traces.json
Only visible fixtures are recorded; results are private review artifacts.
"""
from __future__ import annotations
import argparse
import ast
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
from contextlib import redirect_stdout

BANK = Path(__file__).resolve().parents[1] / "app/data/releases/coding_v1_review_candidates.json"
MAX_EVENTS = 180
MAX_SOURCE = 20000
MAX_OUTPUT = 8192
MAX_LOCALS = 16
MAX_ITEMS = 16
FILENAME = "<bountycode-reference>"


def digest(value):
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def bounded_value(value, depth=0):
    """Exact builtins only: never call arbitrary repr or serialization hooks."""
    kind = type(value)
    if value is None or kind is bool:
        return value
    if kind is int:
        return value if value.bit_length() <= 128 else "<large integer>"
    if kind is str:
        return value[:180] + ("…" if len(value) > 180 else "")
    if depth >= 2:
        return "<nested value>"
    if kind in (list, tuple):
        return [bounded_value(v, depth + 1) for v in value[:MAX_ITEMS]] + (
            ["<more items>"] if len(value) > MAX_ITEMS else [])
    if kind is dict:
        from itertools import islice
        return {"entries": [[bounded_value(k, depth + 1), bounded_value(v, depth + 1)]
                            for k, v in islice(value.items(), MAX_ITEMS)],
                "truncated": len(value) > MAX_ITEMS}
    return "<unsupported value>"


class TraceLimit(Exception):
    pass


class BoundedOutput(io.StringIO):
    def write(self, s):
        if self.tell() + len(s) > MAX_OUTPUT:
            raise TraceLimit("output limit")
        return super().write(s)


def capture_checked_in_reference(code, stdin):
    """Child process only. Execute an operator-selected checked-in fixture."""
    if not isinstance(code, str) or not code.strip() or len(code) > MAX_SOURCE:
        raise ValueError("Invalid reference source")
    if not isinstance(stdin, str) or len(stdin) > MAX_OUTPUT:
        raise ValueError("Invalid fixture input")
    tree = ast.parse(code, filename=FILENAME)
    landmarks = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.stmt):
            landmarks.setdefault(node.lineno, []).append(type(node).__name__)
    events = []
    output = BoundedOutput()
    old_stdin = sys.stdin
    def record(frame, event, arg):
        if frame.f_code.co_filename != FILENAME:
            return None
        if event in ("line", "return", "call", "exception"):
            if len(events) >= MAX_EVENTS:
                raise TraceLimit("trace event limit")
            names = sorted(k for k in frame.f_locals if not k.startswith("__"))[:MAX_LOCALS]
            events.append({"event": event, "line": frame.f_lineno,
                           "function": frame.f_code.co_name,
                           "ast_nodes": landmarks.get(frame.f_lineno, []),
                           "locals": {k: bounded_value(frame.f_locals[k]) for k in names}})
        return record
    status = "completed"
    try:
        sys.stdin = io.StringIO(stdin)
        with redirect_stdout(output):
            sys.settrace(record)
            # Only the fixed bank, selected by the offline operator, reaches this code.
            exec(compile(tree, FILENAME, "exec"), {"__name__": "__main__"})
    except TraceLimit:
        status = "trace_limit"
    except Exception as exc:
        status = "reference_error:" + type(exc).__name__
    finally:
        sys.settrace(None)
        sys.stdin = old_stdin
    return {"status": status, "stdout": output.getvalue(), "events": events,
            "snapshot_semantics": "line events capture state before the line executes"}


def load_bank():
    document = json.loads(BANK.read_text(encoding="utf-8"))
    if document.get("release_status") != "UNVERIFIED_UNPUBLISHED":
        raise ValueError("Unexpected reference bank")
    return document["questions"]


def capture_child(question_id, index):
    # Resolve again from fixed repository source. No submitted code arguments.
    matches = [q for q in load_bank() if q["id"] == question_id]
    if len(matches) != 1:
        raise ValueError("Unknown reference question")
    q = matches[0]
    if q.get("language") != "python" or q.get("assessment_only") is not False:
        raise ValueError("Unsupported reference contract")
    if not 0 <= index < len(q["visible_test_cases"]):
        raise ValueError("Only visible fixtures can be recorded")
    case = q["visible_test_cases"][index]
    result = capture_checked_in_reference(q["reference_solution"], case["input"])
    return {**result, "question_id": question_id, "case_index": index,
            "source_sha256": digest(q["reference_solution"]),
            "fixture_sha256": digest(case),
            "fixture_matches": result["status"] == "completed" and
                result["stdout"].rstrip() == case["expected"].rstrip(),
            "source": "offline_reference_execution", "runtime": sys.version.split()[0],
            "independent_mastery": False, "publication_certified": False}


def collect():
    records = []
    for q in load_bank():
        for index in range(len(q["visible_test_cases"])):
            proc = subprocess.run([sys.executable, "-I", str(Path(__file__).resolve()),
                                   "--child", q["id"], str(index)],
                                  capture_output=True, text=True, timeout=5, check=False)
            if proc.returncode != 0 or len(proc.stdout) > 2_000_000:
                raise RuntimeError("Reference trace process failed: " + q["id"])
            result = json.loads(proc.stdout)
            if result["question_id"] != q["id"] or result["case_index"] != index:
                raise ValueError("Reference trace identity mismatch")
            records.append(result)
    return {"schema": "reference-execution-trace-v1", "records": records,
            "publication_certified": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--child", nargs=2, metavar=("QUESTION_ID", "CASE_INDEX"))
    args = parser.parse_args()
    if args.child:
        print(json.dumps(capture_child(args.child[0], int(args.child[1])), allow_nan=False))
        return
    if not args.output:
        parser.error("--output is required")
    report = collect()
    # Exclusive create prevents accidental overwrite of prior evidence.
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2, allow_nan=False)
    count = sum(r["fixture_matches"] for r in report["records"])
    print(f"{count}/{len(report['records'])} visible reference fixtures matched")
    if count != len(report["records"]):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
