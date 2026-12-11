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
    for raw in data["questions"]:
        assert raw["id"] not in seen
        seen.add(raw["id"])
        q = normalize_question(raw)
        s = raw["lesson_scope"]
        assert policy.lesson_identity(intake[s["slug"]], s["slug"], s["skill_id"]) == s
        assert policy.matches_scope(q, s)
        assert not policy.matches_scope(q, None)
        assert not policy.matches_scope(q, {**s, "version": "changed"})
        assert policy.released_scope(s["slug"], s["skill_id"]) is None
        assert resolve_release(raw, {"trust_status": "UNVERIFIED", "serving_status": "UNPUBLISHED"}) is None
        assert not raw.get("companies")
    assert len(seen) == len(data["questions"])
    assert len(seen) >= 757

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
