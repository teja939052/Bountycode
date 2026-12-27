"""Offline verification for the new reviewed-candidate workflow.

Run from backend: python -m scripts.verify_coding_v1_candidates
Use --execute-authored to additionally run the checked-in Python reference
programs locally. This is for operator-controlled source only, not submissions,
and is not a production sandbox or a human-review attestation.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from app.services.question_release import digest, normalize_question
from app.services.skill_taxonomy import is_canonical

ROOT = Path(__file__).resolve().parents[1] / "app/data/releases"
CODING = ROOT / "coding_v1_review_candidates.json"
RESERVED = ROOT / "reserved_v1_review_candidates.json"


def validate_bank(path, reserved):
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("release_status") != "UNVERIFIED_UNPUBLISHED":
        raise ValueError("Expected draft bank")
    questions = data["questions"]
    ids, prompts = set(), set()
    for raw in questions:
        q = normalize_question(raw)
        prompt = " ".join(q["question"].casefold().split())
        if q["id"] in ids or prompt in prompts:
            raise ValueError("Duplicate question: " + q["id"])
        ids.add(q["id"])
        prompts.add(prompt)
        if (q.get("assessment_only") is not reserved
                or q.get("review_state") != "unverified"
                or q.get("companies") != []
                or not is_canonical(q["skill_id"])
                or q.get("candidate_binding", {}).get("skill_id") != q["skill_id"]):
            raise ValueError("Invalid candidate boundary: " + q["id"])
        if reserved:
            if q["format"] != "single" or "cognitive_mapping" in q or "cognitive_check" in q:
                raise ValueError("Unreviewed reserved item cannot claim reviewed evidence")
        else:
            if q["format"] != "code" or q.get("language") != "python" or q.get("execution_contract") != "stdin_stdout":
                raise ValueError("Unexpected code contract")
            if len(q["visible_test_cases"]) < 2 or len(q["hidden_test_cases"]) < 4:
                raise ValueError("Insufficient fixtures")
            tests = q["visible_test_cases"] + q["hidden_test_cases"]
            if len({t["input"] for t in tests}) != len(tests):
                raise ValueError("Duplicate fixture inputs")
            for case in tests:
                if set(case) != {"input", "expected"} or any(not isinstance(v, str) for v in case.values()):
                    raise ValueError("Invalid fixture")
            compile(q["reference_solution"], q["id"], "exec")
    return questions


def execute_reference(raw):
    results = []
    with tempfile.TemporaryDirectory() as directory:
        program = Path(directory) / "reference.py"
        program.write_text(raw["reference_solution"], encoding="utf-8")
        for i, case in enumerate(raw["visible_test_cases"] + raw["hidden_test_cases"]):
            try:
                proc = subprocess.run([sys.executable, "-I", str(program)],
                                      input=case["input"], capture_output=True, text=True,
                                      cwd=directory, timeout=3, check=False)
                passed = proc.returncode == 0 and proc.stdout.rstrip() == case["expected"].rstrip()
            except subprocess.TimeoutExpired:
                passed = False
            results.append({"case": i, "passed": passed})
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute-authored", action="store_true")
    args = parser.parse_args()
    coding = validate_bank(CODING, False)
    reserved = validate_bank(RESERVED, True)
    ids = [q["id"] for q in coding + reserved]
    if len(set(ids)) != len(ids):
        raise SystemExit("Cross-bank ID collision")
    report = {"coding": len(coding), "reserved": len(reserved), "published": 0,
              "fixture_count": sum(len(q["visible_test_cases"]) + len(q["hidden_test_cases"]) for q in coding),
              "execution_requested": args.execute_authored, "executed": 0, "failed": 0,
              "content": [{"id": q["id"], "sha256": digest(q)} for q in coding + reserved]}
    if args.execute_authored:
        for q in coding:
            results = execute_reference(q)
            report["executed"] += len(results)
            report["failed"] += sum(not r["passed"] for r in results)
    print(json.dumps(report, indent=2))
    if report["failed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
