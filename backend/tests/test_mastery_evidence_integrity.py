"""Original mastery invariants, migrated from removed Mongo activity contracts.

The current canonical reader is independent_summary and the BKT estimator;
there is no client-owned mastery activity writer or Mongo skill cache.
"""
from types import SimpleNamespace
from uuid import uuid4
import pytest
from app.routes import adaptive_learning as routes
from app.content.curriculum_manifest import CURRICULUM_MANIFEST
from app.services.evidence_aggregate import independent_summary
from app.services.learner_state_engine import estimate_skill_state


def attempt(qid, **patch):
    args=dict(question_id=qid,passed=True,evidence_type="independent",encounter_id=uuid4(),
              assessment_session_id=uuid4(),attempt_number=1,
              attempt_metadata={"server_graded":True,"trust_status":"TRUSTED","difficulty":"medium"})
    args.update(patch)
    return SimpleNamespace(**args)


@pytest.mark.parametrize("patch",[
    {"evidence_type":"assisted"},{"evidence_type":"formative"},
    {"encounter_id":None},{"assessment_session_id":None},{"attempt_number":2},
    {"attempt_metadata":{"server_graded":False,"trust_status":"TRUSTED"}},
    {"attempt_metadata":{"server_graded":True,"trust_status":"UNVERIFIED"}},
    {"passed":"true"},
])
def test_only_bound_independent_server_graded_evidence_counts(patch):
    assert independent_summary([attempt("q",**patch)])["distinct_questions"]==0


def test_repeated_questions_and_families_do_not_inflate_mastery():
    mapping={"family":"same","mapping_version":"v1"}
    rows=[attempt("a",attempt_metadata={"server_graded":True,"trust_status":"TRUSTED","cognitive_mapping_snapshot":mapping}),
          attempt("b",attempt_metadata={"server_graded":True,"trust_status":"TRUSTED","cognitive_mapping_snapshot":mapping}),
          attempt("a")]
    summary=independent_summary(rows)
    assert summary["distinct_questions"]==1
    assert estimate_skill_state("coding.variables",summary["observations"])["status"]=="insufficient_evidence"


def test_correct_answers_alone_do_not_certify_transfer_mastery():
    assert independent_summary([attempt(str(i)) for i in range(20)])["level"]==4
    assert independent_summary([])["score"]==0


@pytest.mark.asyncio
async def test_public_activity_cannot_claim_grading_or_fake_persistence():
    result=await routes.record_activity({"activity_type":"assessment","server_graded":True,
          "score":100,"skill_id":"skills.$set.score"},{"id":"learner"})
    assert result["recorded"] is False and result["mastery_updated"] is False
    assert result["xp_earned"]==0 and "evidence_id" not in result


@pytest.mark.asyncio
async def test_skill_projection_uses_canonical_evidence_and_keeps_unknown_separate(monkeypatch):
    skill=CURRICULUM_MANIFEST.domains[0].topics[0].atomic_skills[0]
    async def states(uid):
        assert uid=="learner"
        return [{"name":skill.id,"status":"developing","mastery_probability":0.45,
                 "mastery_level":"level_1","distinct_questions":4}]
    monkeypatch.setattr(routes.skill_assessment,"get_user_skills",states)
    result=await routes.get_skill_assessment({"id":"learner"})
    assert result["skills"][skill.id]["score"]==45
    assert result["assessed_skills"]==1
    assert (await routes.get_weak_areas({"id":"learner"}))["count"]==1
    assert all(not s["assessed"] for k,s in result["skills"].items() if k!=skill.id)


@pytest.mark.asyncio
async def test_no_evidence_does_not_make_every_domain_weak(monkeypatch):
    async def states(uid):return []
    monkeypatch.setattr(routes.skill_assessment,"get_user_skills",states)
    assert (await routes.get_skill_assessment({"id":"learner"}))["assessed_skills"]==0
    assert (await routes.get_weak_areas({"id":"learner"}))["weak_areas"]==[]


@pytest.mark.asyncio
async def test_compatibility_today_delegates_to_canonical_planner(monkeypatch):
    async def plan(uid):
        assert uid=="learner"
        return {"status":"no_released_content","missions":[],"date":"2026-12-21","scheduled_minutes":0}
    monkeypatch.setattr(routes.daily_planner,"get_daily_plan",plan)
    result=await routes.get_daily_plan(user={"id":"learner"})
    assert result["missions"]==[] and result["status"]=="no_released_content"
    assert result["total_estimated_minutes"]==0


@pytest.mark.asyncio
async def test_high_bkt_probability_does_not_mark_transfer_mastery_complete(monkeypatch):
    skill=CURRICULUM_MANIFEST.domains[0].topics[0].atomic_skills[0]
    async def states(uid):
        return [{"name":skill.id,"status":"mastered","mastery_probability":0.98,
                 "mastery_level":"level_4","distinct_questions":20}]
    monkeypatch.setattr(routes.skill_assessment,"get_user_skills",states)
    result=await routes.get_skill_assessment({"id":"learner"})
    assert result["skills"][skill.id]["mastery_verified"] is False
    path=await routes.get_learning_path(user={"id":"learner"})
    assert next(s for s in path["path"] if s["skill_id"]==skill.id)["status"]=="in_progress"
