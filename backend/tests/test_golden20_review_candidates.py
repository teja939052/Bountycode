"""Validate Golden 20 candidate boundaries and one evidence-backed slice.

These checks certify only observable repository/runtime evidence.  They do not
promote content, establish human review, or replace the PostgreSQL release
round-trip required for an independent assessment.
"""
import json
from pathlib import Path

import pytest

from app.content.lesson_package import LessonPackage, validate_lesson_package
from app.services.diagnosis import build_repair_plan
from app.services.question_release import digest, normalize_question, resolve_release
from app.services.skill_taxonomy import is_canonical
from app.services.cognitive_evidence import mapping_snapshot
from app.services.lesson_runtime import get_simulation_engine
from app.services.skill_taxonomy import all_canonical_ids

ROOT = Path(__file__).resolve().parents[1]
PACKAGES = ROOT / "app/content/lesson_packages"

# This is deliberately a small certification slice, not a claim about every
# candidate.  Each package below has a real canonical engine and an independent
# expected observation that is not copied from the package's answer fields.
GOLDEN20_EVIDENCE_SLICE = {
    "c.loops.for.01": {
        "engine": "programming_state_v1",
        "activity": "predict",
        "expected_output": [0, 1, 2],
    },
    "dsa.binary_search.01": {
        "engine": "array_algorithm_v1",
        "activity": "model",
        "expected_found_index": 5,
    },
    "python.aliasing.mutation.01": {
        "engine": "python_reference_v1",
        "activity": "predict",
        "expected_names": {
            "a": {"type": "list", "value": [99, 2, 3]},
            "b": {"type": "list", "value": [99, 2, 3]},
        },
    },
}


def _load_package(lesson_id: str) -> LessonPackage:
    return LessonPackage.model_validate_json(
        (PACKAGES / f"{lesson_id}.json").read_text(encoding="utf-8")
    )


def _private_intake_refs() -> set[str]:
    path = ROOT / "app/data/intake/experience_v1/private_assessments.json"
    return {
        row["assessment_ref"]
        for row in json.loads(path.read_text(encoding="utf-8"))
        if isinstance(row, dict) and isinstance(row.get("assessment_ref"), str)
    }

def test_golden_candidates_are_distinct_unreviewed_reserved_items():
    items = json.loads((ROOT/"app/data/releases/golden20_review_candidates.json").read_text())["questions"]
    assert len(items) == 38
    assert len({q["id"] for q in items}) == len(items)
    assert len({q["question"] for q in items}) == len(items)
    assert len({q["family"] for q in items}) == len(items)
    assert len({q["skill_id"] for q in items}) == 18
    for q in items:
        assert is_canonical(q["skill_id"])
        assert q["assessment_only"] is True
        assert q["review_state"] == "unverified"
        assert "cognitive_mapping" not in q and mapping_snapshot(q) is None
        assert "cognitive_check" not in q and "cognitive_protocol" not in q
        assert normalize_question(q)["format"] == "single"
        assert resolve_release(q, {"question_id":q["id"],"trust_status":"UNVERIFIED",
          "serving_status":"UNPUBLISHED","is_active":True,"content_hash":digest(q)}) is None


def test_candidate_option_integrity_and_proposed_bindings():
    """Structural validation only; answer correctness still needs independent review."""
    items = json.loads((ROOT/"app/data/releases/golden20_review_candidates.json").read_text())["questions"]
    intake = ROOT/"app/data/intake/cresnel_v1"
    lessons = {
        row["base_lesson_id"]
        for filename in ("batch_001_java.json", "batch_002_golden_cross_domain.json")
        for row in json.loads((intake/filename).read_text())["lessons"]
    }
    assert len({" ".join(q["question"].split()).casefold() for q in items}) == len(items)
    for q in items:
        options = q["options"]
        assert isinstance(options, list) and 2 <= len(options) <= 6
        assert all(isinstance(o, str) and o.strip() for o in options)
        assert len({" ".join(o.split()).casefold() for o in options}) == len(options)
        assert type(q["correct_index"]) is int and 0 <= q["correct_index"] < len(options)
        assert isinstance(q["explanation"], str) and q["explanation"].strip()
        assert q["proposed_lesson_id"] in lessons
        assert q["candidate_binding"]["skill_id"] == q["skill_id"]
        assert q["proposed_mapping"]["family"] == q["family"]
        assert q["proposed_mapping"]["review_status"] == "UNREVIEWED"


def test_golden20_slice_uses_real_packages_and_keeps_assessments_private():
    """The selected packages are executable contracts, not embedded answer keys."""
    candidates = json.loads(
        (ROOT / "app/data/releases/golden20_review_candidates.json").read_text(
            encoding="utf-8"
        )
    )["questions"]
    by_lesson = {
        row["proposed_lesson_id"]: row for row in candidates
    }
    installed_skills = set(all_canonical_ids())
    checked_in_private_refs = _private_intake_refs()

    for lesson_id, evidence in GOLDEN20_EVIDENCE_SLICE.items():
        package = _load_package(lesson_id)
        assert package.lesson_id == lesson_id
        assert not validate_lesson_package(
            package,
            skill_ids=installed_skills,
            prerequisite_skills=installed_skills,
        )
        assert lesson_id in by_lesson
        assert by_lesson[lesson_id]["review_state"] == "unverified"

        activity = next(
            activity for activity in package.activities if activity.id == evidence["activity"]
        )
        assert activity.simulation_engine_id == evidence["engine"]

        scored = [activity for activity in package.activities if activity.scored]
        assert len(scored) == 1
        assert scored[0].assessment_ref
        assert scored[0].parameters == {}
        assert scored[0].assessment_ref not in checked_in_private_refs

        raw = json.loads((PACKAGES / f"{lesson_id}.json").read_text(encoding="utf-8"))
        assert "assessment" not in raw
        assert all(
            key not in scored[0]
            for key in ("correct_index", "expected_answer", "correct_order")
        )


@pytest.mark.parametrize("lesson_id", sorted(GOLDEN20_EVIDENCE_SLICE))
def test_golden20_slice_replays_observed_runtime_evidence(lesson_id: str):
    """Replay the package activity and assert an independently known outcome."""
    evidence = GOLDEN20_EVIDENCE_SLICE[lesson_id]
    package = _load_package(lesson_id)
    activity = next(
        activity for activity in package.activities if activity.id == evidence["activity"]
    )
    engine = get_simulation_engine(evidence["engine"])
    state = engine.initialize(activity.parameters, seed=123)

    if evidence["engine"] == "programming_state_v1":
        for _ in range(64):
            if engine.public_view(state)["status"] == "halted":
                break
            state = engine.transition(state, "step_forward", {})
        view = engine.public_view(state)
        assert view["status"] == "halted"
        assert view["output"] == evidence["expected_output"]
        assert engine.completion_condition(state)
    elif evidence["engine"] == "array_algorithm_v1":
        state = engine.transition(state, "compare", {})
        view = engine.public_view(state)
        assert view["status"] == "found"
        assert view["found_index"] == evidence["expected_found_index"]
        assert view["current_value"] == 23
        assert engine.completion_condition(state)
    else:
        state = engine.transition(
            state,
            "mutate_object",
            {"object_id": "list1", "value": [99, 2, 3]},
        )
        view = engine.public_view(state)
        assert view["names"] == evidence["expected_names"]
        assert view["object_count"] == 1
        assert view["error"] is None


def test_golden20_slice_repair_contract_requires_independent_retest():
    """A failed slice attempt yields a repair action, never fabricated mastery."""
    plan = build_repair_plan(
        diagnosis_codes=["EDGE_CASE_FAILURE"],
        score=0,
        time_spent_seconds=91,
        hints_used=0,
        skill_id="coding.for_loops",
    )

    assert plan["next_action"] == "guided_repair"
    assert plan["observed_failure"]["score"] == 0.0
    assert plan["retest"] == {
        "required": True,
        "evidence_type": "independent",
        "fresh_question": True,
        "hints_allowed": False,
    }
    assert "mastery" not in plan
    assert "answer" not in plan
