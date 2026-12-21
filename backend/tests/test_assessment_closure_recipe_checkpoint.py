"""Draft checkpoint only: verify source identity and authored Python traces.

These tests are not independent human review, canonical content registration,
or student-service certification.
"""
import json
import subprocess
import sys
from collections import Counter

from scripts import assessment_closure_quant, assessment_closure_programming, assessment_closure_core
from scripts.audit_mission_rollout import (
    assessment_draft_inventory, MANIFESTS, validate_rollout, load_kinetic_intake,
)


def collect():
    rows = []
    for module in (assessment_closure_quant, assessment_closure_programming, assessment_closure_core):
        module.drafts(lambda *row: rows.append(row))
    return rows


def test_draft_recipes_bind_distinct_missing_scopes():
    records = load_kinetic_intake()
    groups = validate_rollout(records, {n: json.loads(p.read_text()) for n, p in MANIFESTS.items()})
    ids = [slug for group in groups.values() for slug in group]
    audit = assessment_draft_inventory(ids, records, groups)
    missing = {r["lesson_scope"]["slug"] for r in audit["review_queue"]
               if not r["distinct_reviewable_candidate_ids"]}
    rows = collect()
    slugs = [row[0] for row in rows]
    assert len(slugs) == len(set(slugs)) == 374
    assert set(slugs) <= missing and len(missing - set(slugs)) == 868
    counts = Counter(records[slug]["domain"] for slug in slugs)
    assert counts["quant"] == 168 and counts["python"] == 64 and len(counts) == 17
    for slug, prompt, answer, wrong, hints, why, level, method, *extra in rows:
        assert len({s.strip().casefold() for s in [answer, *wrong]}) == 4, slug
        assert len(hints) == 2 and len(set(hints)) == 2 and all(hints)
        assert prompt and why and level in {"easy", "medium", "hard"}


def test_authored_python_trace_answers_match_actual_execution():
    traces = [row for row in collect() if row[7] == "python_trace"]
    assert len(traces) == 59
    for slug, _, answer, _, _, _, _, _, code in traces:
        # Only module-owned fixed fixture snippets, never learner or bank input.
        completed = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True,
                                   text=True, timeout=3, check=True)
        assert completed.stdout.strip() == answer, slug
