from copy import deepcopy
from unittest.mock import AsyncMock, patch
from uuid import uuid4
import pytest

from app.content.cresnel_catalogue import load_candidates
from app.content.cresnel_quality import QUALITY_IDS, QUALITY_GROUPS, valid_trace
from app.content.cresnel_review import load_review
from app.content.lesson_public import public_lesson_content
from app.content.lesson_release import approved_projection
from app.services.lesson_learning_context import read_five_module_checkpoint
from scripts.audit_quality_mission_coverage import audit


def test_ten_existing_missions_have_complete_source_bound_formative_contract():
    rows = load_candidates()
    assert len(QUALITY_IDS) == len(set(QUALITY_IDS)) == 10
    for slug in QUALITY_IDS:
        row, review = rows[slug], load_review(slug)
        assert row["publication_status"] == "UNPUBLISHED"
        assert row["trust_status"] == "UNVERIFIED"
        assert approved_projection(row, slug) is row
        assert row["xp_reward"] == 0 and row["mode"] == "formative"
        assert len(row["steps"]) == 7
        assert all(len(s["hints"]) == 2 for s in row["steps"])
        assert all(len(s["hints"]) == 2 for s in review["scenes"])
        assert row["steps"][-1]["interview_practice"]["prompt"]
        for step in (row["steps"][3], row["steps"][5]):
            assert valid_trace(step["authored_trace"], step["code"])
            assert step["authored_trace"]["execution_verified"] is False
            assert not valid_trace(step["authored_trace"], step["code"] + " ")
        public = public_lesson_content(row)
        assert "correct_index" not in str(public)
        assert "assessment_ref" not in str(public)
        assert "authored_trace" in public["steps"][3]
        assert "authored_trace" in public["steps"][5]


def test_invalid_trace_rejected():
    story = load_review(QUALITY_IDS[0])
    trace = story["example"]["authored_trace"]
    code = story["example"]["code"]
    for modify in (lambda v: v.update(execution_verified=True),
                   lambda v: v["frames"][0].update(source_line=0),
                   lambda v: v["frames"][0]["cells"].append(v["frames"][0]["cells"][0]),
                   lambda v: v["frames"][0].update(extra="not allowed")):
        invalid = deepcopy(trace)
        modify(invalid)
        assert not valid_trace(invalid, code)


def test_plan_has_400_five_module_checkpoints_without_promoting_records():
    report = audit()
    assert report["target_modules"] == 2000 and report["target_checkpoints"] == 400
    assert report["quality_enriched_modules"] == 10 and report["quality_enriched_groups"] == 2
    assert report["approved_enriched_modules"] == 0
    assert sum(d["remaining_quality_target"] for d in report["domains"]) == 1990


@pytest.mark.asyncio
async def test_checkpoint_only_last_module_and_never_invents_released_supply():
    session = AsyncMock()
    for group_id, (_, ids) in QUALITY_GROUPS.items():
        assert await read_five_module_checkpoint(session, uuid4(), ids[0]) is None
        with patch("app.content.curriculum.registry.get_lesson_dict", side_effect=lambda slug: load_candidates()[slug]), patch(
                "app.services.released_assessment.catalog", new_callable=AsyncMock) as catalog:
            result = await read_five_module_checkpoint(session, uuid4(), ids[-1])
            assert result["group_id"] == group_id and result["status"] == "coverage_gap"
            assert len(result["modules"]) == 5 and all(x["status"] == "unreleased" for x in result["modules"])
            catalog.assert_not_awaited()
