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


def test_existing_missions_have_complete_source_bound_formative_contract():
    rows = load_candidates()
    assert len(QUALITY_IDS) == len(set(QUALITY_IDS)) == 15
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
        assert row["steps"][2]["hints"] == review["scenes"][2]["hints"]
        public = public_lesson_content(row)
        assert "correct_index" not in str(public)
        assert "assessment_ref" not in str(public)
        if review["example"]["language"] == "conceptual":
            assert row["steps"][3]["cresnel_lab"] is True
            assert "authored_trace" not in row["steps"][3]
            assert "authored_trace" not in row["steps"][5]
            continue
        for step in (row["steps"][3], row["steps"][5]):
            assert valid_trace(step["authored_trace"], step["code"])
            assert step["authored_trace"]["execution_verified"] is False
            assert not valid_trace(step["authored_trace"], step["code"] + " ")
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
    assert report["quality_enriched_modules"] == 15 and report["quality_enriched_groups"] == 3
    assert report["approved_enriched_modules"] == 0
    assert sum(d["remaining_quality_target"] for d in report["domains"]) == 1985
    assert report["resolved_enriched_modules"] == 15
    assert report["issues"] == []


def test_rollout_audit_counts_new_groups_by_explicit_allocation_domain(monkeypatch):
    from scripts import audit_quality_mission_coverage as coverage

    candidates = coverage.load_candidates()
    original = candidates[QUALITY_IDS[0]]
    ids = tuple(f"test.lesson.{i}" for i in range(5))
    for slug in ids:
        candidates[slug] = deepcopy(original)
        candidates[slug]["id"] = slug
    monkeypatch.setattr(coverage, "load_candidates", lambda: candidates)
    monkeypatch.setattr(coverage, "QUALITY_GROUPS", {**QUALITY_GROUPS, "future-c-01": ("future.json", ids)})
    monkeypatch.setattr(coverage, "QUALITY_GROUP_DOMAINS", {**coverage.QUALITY_GROUP_DOMAINS, "future-c-01": "C"})
    report = coverage.audit()
    domains = {row["domain"]: row for row in report["domains"]}
    assert domains["C"]["quality_enriched_existing_modules"] == 5
    assert domains["C"]["remaining_quality_target"] == 95
    assert report["quality_enriched_modules"] == report["resolved_enriched_modules"] == 20


def test_rollout_audit_reports_unresolved_candidate_without_counting_it(monkeypatch):
    from scripts import audit_quality_mission_coverage as coverage

    candidates = coverage.load_candidates()
    missing = QUALITY_IDS[0]
    candidates.pop(missing)
    monkeypatch.setattr(coverage, "load_candidates", lambda: candidates)
    report = coverage.audit()
    java = next(row for row in report["domains"] if row["domain"] == "Java")
    assert report["quality_enriched_modules"] == 15
    assert report["resolved_enriched_modules"] == 14
    assert java["quality_enriched_existing_modules"] == 4
    assert {"group_id": "java-foundations-01", "lesson_id": missing, "issue": "candidate_unresolved"} in report["issues"]
    assert report["approved_enriched_modules"] == 0


def test_rollout_audit_reports_unmapped_group_instead_of_guessing(monkeypatch):
    from scripts import audit_quality_mission_coverage as coverage

    monkeypatch.setattr(coverage, "QUALITY_GROUP_DOMAINS", {"dsa-patterns-01": "DSA"})
    report = coverage.audit()
    assert {"group_id": "java-foundations-01", "issue": "missing_or_unknown_allocation_domain", "domain": None} in report["issues"]
    java = next(row for row in report["domains"] if row["domain"] == "Java")
    assert java["quality_enriched_existing_modules"] == 0
    assert report["resolved_enriched_modules"] == 5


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
