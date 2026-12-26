"""Contract tests for the explainable authenticated student-state projection."""

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

import pytest

from app.services.student_state import (
    _action_code,
    _activity_counts,
    _evidence,
    _goal,
    _misconceptions,
    _readiness_view,
)


def _attempt(*, days_ago=0, passed=True, evidence_type="independent", hints=0, duration=120):
    return SimpleNamespace(
        created_at=datetime.now(timezone.utc) - timedelta(days=days_ago),
        passed=passed,
        evidence_type=evidence_type,
        attempt_metadata={"hints_used": hints, "duration_seconds": duration},
    )


def test_student_state_helpers_explain_authoritative_sources_without_fabrication():
    now = datetime.now(timezone.utc)
    counts = _activity_counts([_attempt(), _attempt(days_ago=8)], now)
    assert counts["attempts"] == 1
    assert counts["previous_window_attempts"] == 1
    assert counts["trend"] == "flat"
    assert counts["minutes"] == 2.0

    evidence = _evidence(
        [_attempt(), _attempt(evidence_type="repair", hints=1)],
        {"distinct_questions": 2, "correct": 1, "transfer": 1, "delayed": 0},
    )
    assert evidence["independent"]["accuracy"] == 0.5
    assert evidence["assisted"] == {"attempts": 1, "hinted_attempts": 1, "source": "learning_attempts_not_counted_as_clean_independent_proof"}

    user = SimpleNamespace(onboarding={"preparation_preferences_v1": {"language": "python", "targets": [{"company_id": "tcs", "role_id": "general", "deadline": "2027-01-01"}]}})
    profile = SimpleNamespace(target_company=None, target_role=None)
    assert _goal(user, profile)["status"] == "set"
    assert _goal(SimpleNamespace(onboarding={}), profile)["status"] == "not_set"
    assert _action_code("assessment") == "PROVE"


def test_student_state_does_not_turn_unknown_or_unverified_data_into_readiness():
    readiness = _readiness_view(
        {"overall_readiness": 88, "readiness_level": "ready", "assessment_coverage": 0.25},
        {"company_id": "tcs"},
    )
    assert readiness["score"] is None
    assert readiness["status"] == "insufficient_evidence"
    assert readiness["uncertainty"]["state"] == "insufficient_evidence"

    diagnostic = SimpleNamespace(misconceptions=[
        {"misconception_id": "ct.off_by_one_loop", "name": "Off-by-one"},
        {"misconception_id": "ct.off_by_one_loop", "name": "Off-by-one"},
    ])
    assert _misconceptions([diagnostic]) == [{
        "misconception_id": "ct.off_by_one_loop", "name": "Off-by-one", "observations": 2,
    }]


@pytest.mark.asyncio
async def test_dashboard_projection_uses_authenticated_owner_and_returns_real_contract(monkeypatch):
    from app.middleware.auth import get_current_user
    from app.routes import personal_dashboard
    from app.services import student_state

    app = FastAPI()
    app.include_router(personal_dashboard.router)
    captured = {}

    async def owned_user():
        return {"id": "owner-a"}

    async def projection(user_id):
        captured["user_id"] = user_id
        return {"contract_version": "student-state-v1", "user_id": user_id, "evidence": {"independent": {"distinct_questions": 3}}}

    app.dependency_overrides[get_current_user] = owned_user
    monkeypatch.setattr(student_state, "build_student_state", projection)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/v1/personal-dashboard/overview?user_id=other-b")
    assert response.status_code == 200
    assert response.json() == {
        "contract_version": "student-state-v1",
        "user_id": "owner-a",
        "evidence": {"independent": {"distinct_questions": 3}},
    }
    assert captured == {"user_id": "owner-a"}
