"""Validate extracted Python reference contracts without changing the question bank.

This is an audit tool, not a publisher. It executes only the reference code from
the trusted source file, records mismatches, and performs a negative comparison
check. Generated contracts remain UNVERIFIED until human review and the normal
content trust pipeline promote them.
"""
import json
import os
import subprocess
import sys
from pathlib import Path


OUTPUT_LIMIT = 64 * 1024
TIMEOUT_SECONDS = 2
WORKER = r'''
import json, sys
payload = json.load(sys.stdin)
namespace = {"__name__": "__contract_reference__"}
try:
    exec(payload["code"], namespace, namespace)
    function = namespace.get(payload["name"])
    if function is None and "Solution" in namespace:
        function = getattr(namespace["Solution"](), payload["name"])
    actual = function(*payload["args"])
    print(json.dumps({"ok": True, "actual": actual}, separators=(",", ":")))
except Exception as error:
    print(json.dumps({"ok": False, "error": type(error).__name__ + ": " + str(error)}))
'''


def same(actual, expected):
    if isinstance(actual, bool) or isinstance(expected, bool):
        return type(actual) is type(expected) and actual == expected
    if isinstance(actual, (int, float)) and isinstance(expected, (int, float)):
        if isinstance(actual, float) or isinstance(expected, float):
            return abs(actual - expected) <= 1e-9 * max(1.0, abs(actual), abs(expected))
        return type(actual) is type(expected) and actual == expected
    if isinstance(actual, list) and isinstance(expected, list):
        return len(actual) == len(expected) and all(same(a, e) for a, e in zip(actual, expected))
    if isinstance(actual, str) or isinstance(expected, str):
        return type(actual) is type(expected) and actual == expected
    return type(actual) is type(expected) and actual == expected


def run_isolated(code, name, args):
    payload = json.dumps({"code": code, "name": name, "args": args})
    safe_env = {"PATH": os.environ.get("PATH", ""), "PYTHONIOENCODING": "utf-8"}
    try:
        result = subprocess.run(
            [sys.executable, "-I", "-c", WORKER],
            input=payload,
            text=True,
            capture_output=True,
            timeout=TIMEOUT_SECONDS,
            cwd=Path.cwd(),
            env=safe_env,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "TIMEOUT"}
    if len(result.stdout) > OUTPUT_LIMIT or len(result.stderr) > OUTPUT_LIMIT:
        return {"ok": False, "error": "OUTPUT_LIMIT"}
    try:
        return json.loads(result.stdout.strip().splitlines()[-1])
    except (json.JSONDecodeError, IndexError):
        return {"ok": False, "error": "WORKER_PROTOCOL_ERROR"}


def main():
    source = Path(sys.argv[1] if len(sys.argv) > 1 else "backend/app/data/verified_question_bank.json")
    audit = Path(sys.argv[2] if len(sys.argv) > 2 else "compiler-browser/verification/question-contract-audit.json")
    questions = {q.get("id"): q for q in json.loads(source.read_text(encoding="utf-8"))}
    report = json.loads(audit.read_text(encoding="utf-8"))
    checked = passed = failed = negative_rejected = 0
    details = []
    for item in report["questions"]:
        if item["status"] != "CANDIDATE_SHAPE_VALIDATED":
            continue
        question = questions[item["question_id"]]
        solution = question.get("solution") or {}
        if solution.get("language") != "python":
            continue
        checked += 1
        case_results = []
        for case in question.get("test_cases", []):
            raw = case.get("input")
            parsed = json.loads(raw) if isinstance(raw, str) else raw
            arity = item.get("signature", {}).get("arity")
            if not isinstance(arity, int):
                failed += 1
                case_results.append({"ok": False, "error": "REFERENCE_SIGNATURE_UNAVAILABLE"})
                continue
            args = [parsed] if arity == 1 else parsed
            expected = case.get("expected")
            try:
                execution = run_isolated(solution["code"], question["function_name"], args)
                ok = bool(execution.get("ok")) and same(execution.get("actual"), expected)
                if ok:
                    passed += 1
                else:
                    failed += 1
                # This checks the comparator rejects a deliberately altered result;
                # it does not claim to execute a generated wrong program.
                if isinstance(expected, bool):
                    altered = not expected
                elif isinstance(expected, (int, float)):
                    altered = expected + 1
                elif isinstance(expected, str):
                    altered = expected + "__wrong__"
                elif isinstance(expected, list):
                    altered = expected + [object()]
                else:
                    altered = object()
                if altered is not None and execution.get("ok") and not same(execution.get("actual"), altered):
                    negative_rejected += 1
                case_results.append({"ok": ok})
            except Exception as error:
                failed += 1
                case_results.append({"ok": False, "error": str(error)})
        details.append({"question_id": item["question_id"], "status": "REFERENCE_CHECKED", "cases": case_results})
    questions_all_cases_passed = sum(
        1 for detail in details
        if detail.get("status") == "REFERENCE_CHECKED"
        and detail.get("cases")
        and all(case.get("ok") for case in detail["cases"])
    )
    output = {
        "source": str(source),
        "policy": "Reference evidence only; no generated contract is promoted.",
        "questions_checked": checked,
        "questions_all_cases_passed": questions_all_cases_passed,
        "test_cases_passed": passed,
        "test_cases_failed": failed,
        "negative_comparator_checks_rejected": negative_rejected,
        "details": details,
    }
    print(json.dumps({k: v for k, v in output.items() if k != "details"}))
    Path("compiler-browser/verification/question-contract-validation.json").write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    # A mismatch is review evidence, not a pipeline crash. The report keeps
    # failed cases quarantined for human inspection while the audit remains
    # usable over a mixed-quality bank.
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
