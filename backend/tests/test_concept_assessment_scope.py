from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4
import json
from pathlib import Path
import pytest
from app.services import concept_assessment_scope as policy
from app.services.question_release import normalize_question, resolve_release
from app.content.curriculum.kinetic_intake import load_kinetic_intake

BANK = Path(__file__).resolve().parents[1] / "app/data/releases/concept_interview_candidates.json"

def test_candidate_bank_exact_scope_and_no_draft_authority():
    data = json.loads(BANK.read_text(encoding="utf-8"))
    assert data["status"] == "UNVERIFIED_UNPUBLISHED"
    intake = load_kinetic_intake()
    seen = set()
    rejected = {}
    for raw in data["questions"]:
        assert raw["id"] not in seen
        seen.add(raw["id"])
        s = raw["lesson_scope"]
        assert policy.lesson_identity(intake[s["slug"]], s["slug"], s["skill_id"]) == s
        assert policy.released_scope(s["slug"], s["skill_id"]) is None
        assert resolve_release(raw, {"trust_status": "UNVERIFIED", "serving_status": "UNPUBLISHED"}) is None
        assert not raw.get("companies")
        try:
            q = normalize_question(raw)
        except ValueError as error:
            rejected[raw["id"]] = str(error)
            # Even hypothetical matching trusted metadata cannot serve a malformed source.
            from app.services.question_release import digest
            binding = raw["candidate_binding"]
            assert resolve_release(raw, {"question_id":raw["id"], "trust_status":"TRUSTED",
                "serving_status":"PUBLISHED", "is_active":True, "content_hash":digest(raw),
                "content_version":binding["version"], "canonical_skill_id":binding["skill_id"],
                "estimated_minutes":binding["estimated_minutes"]}) is None
            continue
        assert policy.matches_scope(q, s)
        assert not policy.matches_scope(q, None)
        assert not policy.matches_scope(q, {**s, "version": "changed"})
    # Keep the known malformed candidate visibly blocked, without permitting
    # untracked new defects or modifying immutable authored source choices.
    assert rejected == {"concept.interview.expand.sql.020.v1": "duplicate option text"}
    assert len(seen) - len(rejected) == 855
    assert len(seen) == len(data["questions"])
    assert len(seen) >= 856

@pytest.mark.asyncio
async def test_pass_is_owned_and_exact(monkeypatch):
    scope = {"slug":"lesson","version":"1","planning_id":"plan","skill_id":"dsa.binary_search"}
    monkeypatch.setattr(policy, "released_scope", lambda *args: scope)
    row = SimpleNamespace(step_results={"formative_pass":True}, simulation_states={"skill_id":scope["skill_id"]})
    session = SimpleNamespace(execute=AsyncMock(return_value=SimpleNamespace(scalar_one_or_none=lambda:row)))
    assert await policy.passed_scope(session, uuid4(), "lesson", scope["skill_id"]) == scope
    row.step_results = {}
    assert await policy.passed_scope(session, uuid4(), "lesson", scope["skill_id"]) is None

def test_cross_concept_session_cannot_be_rebound(monkeypatch):
    s = {"slug":"lesson","version":"1","planning_id":"plan","skill_id":"dsa.binary_search"}
    q = {"skill_id":s["skill_id"],"lesson_scope":s,"assessment_only":True,"format":"single"}
    row = SimpleNamespace(simulation_states={"lesson_scope":s})
    monkeypatch.setattr(policy, "released_scope", lambda *args: s)
    assert policy.session_scope_valid(row,q)
    assert not policy.session_scope_valid(row,{**q,"lesson_scope":{**s,"slug":"other"}})
    assert not policy.matches_scope(q, {"slug":"lesson"})
    monkeypatch.setattr(policy, "released_scope", lambda *args: None)
    assert not policy.session_scope_valid(row,q)

@pytest.mark.asyncio
async def test_bulk_passes_only_current_exact_lesson_scope_in_one_owned_query():
    scopes={slug:{"slug":slug,"version":"2","planning_id":"plan","skill_id":"dsa.binary_search"}
            for slug in ("current","stale","wrong-skill","unpassed","malformed")}
    def row(slug,version="2",skill="dsa.binary_search",passed=True):
        return SimpleNamespace(lesson_id=policy.PREFIX+slug,content_version=version,
            step_results={"formative_pass":passed},simulation_states={"skill_id":skill})
    bad=row("malformed");bad.step_results=["formative_pass"]
    rows=[row("current"),row("stale",version="1"),row("wrong-skill",skill="other"),
          row("unpassed",passed=1),bad,row("unrequested")]
    db=SimpleNamespace(execute=AsyncMock(return_value=SimpleNamespace(scalars=lambda:SimpleNamespace(all=lambda:rows))))
    uid=uuid4()
    assert await policy.passed_scopes(db,uid,scopes)=={"current"}
    db.execute.assert_awaited_once()
    stmt=db.execute.await_args.args[0]
    params=stmt.compile().params
    assert uid in params.values()
    assert set(policy.PREFIX+s for s in scopes) in [set(v) for v in params.values() if isinstance(v,list)]
    assert await policy.passed_scopes(db,uid,{})==set()
    assert db.execute.await_count==1
