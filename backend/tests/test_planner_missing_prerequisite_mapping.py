from datetime import date, timedelta

import pytest

from app.services import daily_planner as dp
from app.services.adaptive_action_planner import score_action
from app.services.candidate_catalog import CatalogRecord, build_candidates
from app.services.preparation_schedule import PlanningContext, SkillEvidence, schedule_day
from app.services.prerequisite_graph import SKILL_PREREQUISITES
from app.services.skill_taxonomy import all_canonical_ids
from app.services.study_horizon import curriculum_horizon, curriculum_tracker


# Select a real currently missing canonical graph node, not a fabricated skill.
ROOT = "coding.variables"
MISSING = next((s for s in sorted(all_canonical_ids()) if s not in SKILL_PREREQUISITES),
               next(s for s in sorted(all_canonical_ids()) if s != ROOT))
DAY = date(2027, 1, 1)


@pytest.fixture(autouse=True)
def preserve_missing_mapping_scenario(monkeypatch):
    # Keep this regression useful after the production graph gains all nodes.
    monkeypatch.setattr(dp, "SKILL_PREREQUISITES", {k: v for k, v in SKILL_PREREQUISITES.items() if k != MISSING})


def test_missing_canonical_node_not_treated_as_explicit_root():
    planner = dp.DailyPlanner()
    assert planner._catalog_prerequisite_binding(MISSING) == ((), False)
    assert planner._catalog_prerequisite_binding(ROOT) == ((), True)


def test_catalog_retains_missing_mapping_as_blocked_for_lesson_practice_and_assessment(monkeypatch):
    planner = dp.DailyPlanner()
    lessons = {s: {"lesson_id": s, "skill_id": s, "trust_status": "TRUSTED",
                   "publication_status": "PUBLISHED", "version": "fixture-v1", "estimated_minutes": 10}
               for s in (MISSING, ROOT)}
    # Test fixture only: no source content approval or production release mutation.
    monkeypatch.setattr(dp, "LESSON_SLUGS", list(lessons))
    monkeypatch.setattr(dp, "get_lesson_dict", lessons.get)
    monkeypatch.setattr(dp, "adapt_for_lesson_player", lambda *_: {})
    lesson_records = planner._build_catalog_records([])
    questions = [{"id": "practice:"+s, "version": "fixture-v1", "skill_id": s,
                  "estimated_minutes": 5, "format": "single"} for s in (MISSING, ROOT)]
    checks = [{"skill_id": s, "available": 1} for s in (MISSING, ROOT)]
    records = lesson_records + planner._build_question_records(questions, checks, {MISSING, ROOT}, [], {})
    assert len(records) == 6
    assert {r.kind for r in records if r.skill_id == MISSING and not r.prerequisite_mapping_known} == {"lesson", "practice", "assessment"}
    assert all(r.prerequisite_mapping_known for r in records if r.skill_id == ROOT)
    candidates = build_candidates(records, {MISSING: 5, ROOT: 3})
    assert all(not c.prerequisites_met for c in candidates if c.skill_id == MISSING)
    # Even strong evidence cannot invent a missing source graph mapping.
    context = PlanningContext(DAY, 60, "python", {s: SkillEvidence(.8, 8) for s in (MISSING, ROOT)})
    result = schedule_day(context, candidates, score_action=score_action)
    assert all(m.skill_id != MISSING for m in result.missions)
    assert {result.excluded[c.action_id] for c in candidates if c.skill_id == MISSING} == {"prerequisite_mapping_unknown"}
    assert any(m.skill_id == ROOT for m in result.missions)


def test_authored_prerequisite_without_explicit_graph_node_is_blocked(monkeypatch):
    planner = dp.DailyPlanner()
    lesson = {"lesson_id": "fixture", "skill_id": ROOT, "trust_status": "TRUSTED",
              "publication_status": "PUBLISHED", "version": "fixture-v1", "estimated_minutes": 10,
              "prerequisites": [MISSING]}
    monkeypatch.setattr(dp, "LESSON_SLUGS", ["fixture"])
    monkeypatch.setattr(dp, "get_lesson_dict", lambda _: lesson)
    monkeypatch.setattr(dp, "adapt_for_lesson_player", lambda *_: {})
    record, = planner._build_catalog_records([])
    assert record.prerequisites == (MISSING,)
    assert not record.prerequisite_mapping_known


def test_mapping_gap_keeps_released_inventory_and_mastery_denominator_visible():
    record = CatalogRecord("lesson", "fixture", "v1", MISSING, MISSING.split('.')[0],
                           "lesson", 10, "TRUSTED", "PUBLISHED", True, .9, .9,
                           prerequisite_mapping_known=False)
    args = dict(language="python", required={MISSING}, records=[record], completed=set(), mastery_levels={})
    horizon = curriculum_horizon(today=DAY, deadline=DAY+timedelta(days=2), weekly=[60]*7, **args)
    tracker = curriculum_tracker(**args, skills=[], taught=set(), practiced=set(),
                                 prerequisites=dp.SKILL_PREREQUISITES, due_skills={MISSING}, repair_skills={MISSING})
    row = tracker["domains"][0]["skills"][0]
    assert horizon["required_skills"] == horizon["released_skills"] == horizon["remaining_activities"] == 1
    assert horizon["status"] == "coverage_gap"
    assert horizon["blocked_activities"] == horizon["prerequisite_mapping_blocked_activities"] == 1
    assert row["inventory_status"] == "prerequisite_blocked"
    assert row["prerequisite_mapping_blocked_activities"] == 1
    assert not row["prerequisite_graph_defined"]
    assert row["status"] == "unmeasured" and row["mastery_level"] is None
    assert row["review_due"] and row["repair_open"]
    assert tracker["summary"]["required"] == tracker["summary"]["skills_without_graph_definition"] == 1
