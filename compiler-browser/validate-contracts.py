"""Validate extracted Python reference contracts without changing the question bank.

This is an audit tool, not a publisher. It executes only the reference code from
the trusted source file, records mismatches, and performs a negative comparison
check. Generated contracts remain UNVERIFIED until human review and the normal
content trust pipeline promote them.
"""
import json
import inspect
import sys
from pathlib import Path


def same(actual, expected):
    return actual == expected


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
        namespace = {"__name__": "__contract_reference__"}
        try:
            exec(solution["code"], namespace, namespace)
            function = namespace[question["function_name"]]
        except Exception as error:
            failed += 1
            details.append({"question_id": item["question_id"], "status": "REFERENCE_LOAD_FAILED", "error": str(error)})
            continue
        checked += 1
        case_results = []
        for case in question.get("test_cases", []):
            raw = case.get("input")
            parsed = json.loads(raw) if isinstance(raw, str) else raw
            arity = len(inspect.signature(function).parameters)
            args = [parsed] if arity == 1 else parsed
            expected = case.get("expected")
            try:
                actual = function(*args)
                ok = same(actual, expected)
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
                if altered is not None and not same(actual, altered):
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
