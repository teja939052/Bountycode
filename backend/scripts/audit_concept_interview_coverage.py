"""Audit candidate coverage against the locked plan, not raw bank size.

Run from backend: python -m scripts.audit_concept_interview_coverage
Add --require-complete only for the final content completeness gate.
No publication, database writes, or claim of independent semantic review.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
from app.content.curriculum.kinetic_intake import INTAKE, load_kinetic_intake
from app.services.question_release import normalize_question
from app.services.concept_assessment_scope import lesson_identity, matches_scope

BANK = Path(__file__).resolve().parents[1] / "app/data/releases/concept_interview_candidates.json"

def locked_units(plan):
    units = {}
    def walk(node):
        if isinstance(node, dict):
            if node.get("status") == "DRAFT_AUTHORED" and node.get("draft_lesson_id") and node.get("planning_id"):
                slug, pid = node["draft_lesson_id"], node["planning_id"]
                if slug in units and units[slug] != pid:
                    raise ValueError("Conflicting plan identity: " + slug)
                units[slug] = pid
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)
    walk(plan)
    target = plan["lock"]["target_learning_units"]
    if len(units) != target or len(set(units.values())) != target:
        raise ValueError("Locked plan identity count differs from target")
    return units

def prompt_key(value):
    return " ".join(value.casefold().split()) if isinstance(value, str) else ""

def audit(plan, lessons, bank):
    locked = locked_units(plan)
    issues, ids, prompts, covered = [], set(), set(), set()
    for raw in bank["questions"]:
        qid = raw.get("id", "<missing>")
        if qid in ids:
            issues.append({"id":qid,"error":"duplicate question ID"})
        ids.add(qid)
        try:
            q = normalize_question(raw)
        except (TypeError, ValueError) as error:
            issues.append({"id":qid,"error":str(error)})
            continue
        scope = raw.get("lesson_scope")
        slug = scope.get("slug") if isinstance(scope, dict) else None
        row = lessons.get(slug)
        if (not row or slug not in locked or locked[slug] != row["planning_id"]
                or lesson_identity(row, slug, q.get("skill_id")) != scope
                or not matches_scope(q, scope)):
            issues.append({"id":qid,"error":"invalid locked lesson binding"})
            continue
        key = prompt_key(q["question"])
        teaching = [row.get("worked_example", {}).get("problem")]
        for field in ("assessment", "interactive_practice"):
            entries = row.get(field, [])
            if isinstance(entries, dict):
                entries = entries.get("questions", [])
            if isinstance(entries, list):
                teaching.extend(item.get("question") for item in entries if isinstance(item, dict))
        if key in prompts or key in {prompt_key(p) for p in teaching}:
            issues.append({"id":qid,"error":"repeated prompt or teaching exposure"})
            continue
        prompts.add(key)
        if not isinstance(raw.get("explanation"), str) or not raw["explanation"].strip():
            issues.append({"id":qid,"error":"missing explanation"})
            continue
        covered.add(slug)
    missing = sorted(set(locked)-covered)
    return {"status":"candidate_coverage_only","target":len(locked),"covered":len(covered),
            "missing":len(missing),"candidate_count":len(bank["questions"]),
            "covered_by_domain":dict(sorted(Counter(lessons[s]["domain"] for s in covered).items())),
            "missing_by_domain":dict(sorted(Counter(lessons[s]["domain"] for s in missing).items())),
            "missing_lesson_ids":missing,"issues":issues}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--require-complete", action="store_true")
    args = parser.parse_args()
    plan = json.loads((INTAKE/"kinetic_curriculum_v2_plan.json").read_text(encoding="utf-8"))
    bank = json.loads(BANK.read_text(encoding="utf-8"))
    result = audit(plan, load_kinetic_intake(), bank)
    print(json.dumps(result, indent=2))
    return 1 if result["issues"] or (args.require_complete and result["missing"]) else 0

if __name__ == "__main__":
    raise SystemExit(main())
