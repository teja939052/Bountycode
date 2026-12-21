"""Verify the 400 existing draft records through canonical runtime boundaries."""
from copy import deepcopy
import json
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest

from app.content.curriculum.kinetic_intake import load_kinetic_intake
from app.content.curriculum.mission_rollout import MANIFEST, checkpoint_groups, checkpoint_for, validate_checkpoint_batch
from app.content.curriculum.registry import get_lesson_dict
from app.content.lesson_access import lesson_available
from app.content.lesson_player_adapter import adapt_for_lesson_player
from app.content.lesson_public import public_lesson_content
from app.scripts.audit_learning_release import private_paths
from app.services.lesson_learning_context import read_five_module_checkpoint
from app.services.lesson_service import get_public_lesson

GROUPS = checkpoint_groups()
IDS = [slug for ids in GROUPS.values() for slug in ids]

def test_400_exact_existing_candidates():
    assert len(GROUPS) == 80
    assert len(IDS) == len(set(IDS)) == 400
    assert all(len(ids) == 5 for ids in GROUPS.values())
    assert all(checkpoint_for(slug) is None for ids in GROUPS.values() for slug in ids[:-1])

@pytest.mark.asyncio
@pytest.mark.parametrize("slug", IDS)
async def test_module_resolves_and_preserves_formative_boundary(slug):
    raw = get_lesson_dict(slug)
    assert raw["slug"] == slug
    assert not lesson_available(raw, slug, preview=False)
    with patch("app.services.lesson_service.preview_enabled", return_value=False):
        assert await get_public_lesson(slug) is None
    with patch("app.services.lesson_service.preview_enabled", return_value=True):
        lesson = await get_public_lesson(slug)
    assert lesson is not None
    assert lesson == adapt_for_lesson_player(raw, slug)
    public = public_lesson_content(lesson)
    assert not list(private_paths(public))
    assert public["skill_id"] == raw["skill_id"]
    assert public["mode"] == "formative" and public["xp_reward"] == 0
    assert public["learning_objectives"]
    assert any(s.get("hints") for s in public["steps"] if s["step_type"] == "practice")
    assert public["assessment"]["questions"]
    assert all("correct_index" not in q and "hints" not in q for q in public["assessment"]["questions"])
    assert any(s["step_id"].endswith(":transfer") for s in public["steps"])

@pytest.mark.asyncio
async def test_every_checkpoint_uses_canonical_release_boundary():
    session = AsyncMock()
    with patch("app.services.released_assessment.catalog", new_callable=AsyncMock) as catalog:
        for gid, ids in GROUPS.items():
            result = await read_five_module_checkpoint(session, uuid4(), ids[-1])
            assert result["group_id"] == gid and result["status"] == "coverage_gap"
            assert [m["lesson_id"] for m in result["modules"]] == list(ids)
            assert all(m["status"] == "unreleased" for m in result["modules"])
        catalog.assert_not_awaited()

@pytest.mark.asyncio
async def test_checkpoint_reuses_eligible_question_resolver():
    gid, ids = next(iter(GROUPS.items()))
    rows = {s: {**get_lesson_dict(s), "trust_status": "TRUSTED", "publication_status": "PUBLISHED"} for s in ids}
    async def eligible(session, uid, *, skill_id, lesson_id):
        assert lesson_id in rows and rows[lesson_id]["skill_id"] == skill_id
        return [{"skill_id": skill_id, "available": 1}]
    with patch("app.content.curriculum.registry.get_lesson_dict", side_effect=rows.get), patch("app.services.released_assessment.completed_concept_checks", new_callable=AsyncMock, return_value={}), patch("app.services.released_assessment.catalog", side_effect=eligible) as catalog:
        result = await read_five_module_checkpoint(AsyncMock(), uuid4(), ids[-1])
        assert result["status"] == "available"
        assert catalog.await_count == 5

def test_changed_source_duplicate_and_missing_group_fail_closed():
    rows = load_kinetic_intake()
    document = json.loads(MANIFEST.read_text())
    for mutation in (
        lambda d: d["groups"][0]["modules"][0].update(source_sha256="0"*64),
        lambda d: d["groups"][0]["modules"].__setitem__(1, d["groups"][0]["modules"][0]),
        lambda d: d["groups"].pop(),
    ):
        altered = deepcopy(document)
        mutation(altered)
        with pytest.raises(ValueError):
            validate_checkpoint_batch(altered, rows)


def test_rollout_audit_distinguishes_registered_content_from_release():
    from scripts.audit_mission_rollout import audit
    report = audit()
    assert report["modules"] == report["registered"] == 400
    assert report["checkpoint_groups"] == 80
    assert report["skills_in_canonical_prerequisite_graph"] == 400
    assert not report["prerequisite_graph_errors"]
    inventory = report["assessment_draft_inventory"]
    assert inventory["structurally_valid_draft_items"] == 242
    assert inventory["modules_with_draft_items"] == 242
    assert len(inventory["modules_without_valid_draft_items"]) == 158
    assert inventory["live_eligible_question_supply"] == "not_verified"
    assert report["domains"] == {"c": 100, "cpp": 120, "python": 110, "java": 70}
    assert report["release_eligible"] == report["production_gate_open"] == 0
    assert report["blockers"]["independent_review_not_recorded"] == 400

@pytest.mark.parametrize("slug", IDS)
def test_each_module_has_canonical_prerequisite_plan(slug):
    from app.content.lesson_access import lesson_skill_id
    from app.services.prerequisite_graph import SKILL_PREREQUISITES, build_prerequisite_plan
    skill = lesson_skill_id(get_lesson_dict(slug))
    assert skill in SKILL_PREREQUISITES
    plan = build_prerequisite_plan(skill)
    assert plan["status"] in {"ready", "prerequisites_unassessed"}
    assert all(item["status"] == "not_assessed" for item in plan["prerequisites"])
    assert all(item["attempts"] == 0 for item in plan["prerequisites"])


@pytest.mark.asyncio
@pytest.mark.parametrize("outcome,availability,expected,passed", [
    ("passed", 0, "completed", 5),
    ("attempted", 0, "coverage_gap", 0),
    ("attempted", 1, "available", 0),
])
async def test_checkpoint_keeps_accepted_outcomes_when_bank_is_exhausted(outcome, availability, expected, passed):
    gid, ids = next(iter(GROUPS.items()))
    rows = {s: {**get_lesson_dict(s), "trust_status": "TRUSTED", "publication_status": "PUBLISHED"} for s in ids}
    async def catalog(session, uid, *, skill_id, lesson_id):
        return [{"skill_id": skill_id, "available": availability}]
    with patch("app.content.curriculum.registry.get_lesson_dict", side_effect=rows.get), \
         patch("app.services.released_assessment.completed_concept_checks", new_callable=AsyncMock, return_value={s:outcome for s in ids}), \
         patch("app.services.released_assessment.catalog", side_effect=catalog) as check:
        result = await read_five_module_checkpoint(AsyncMock(), uuid4(), ids[-1])
    assert result["status"] == expected and result["passed_modules"] == passed
    if outcome == "passed":
        assert all(m["status"] == "passed" for m in result["modules"])
        check.assert_not_awaited()
    elif not availability:
        assert all(m["status"] == "fresh_check_needed" for m in result["modules"])
