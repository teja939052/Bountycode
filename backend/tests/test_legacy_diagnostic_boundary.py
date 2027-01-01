"""Legacy API aliases must not create a parallel learner or evidence authority."""
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.database import get_session
from app.middleware.auth import get_current_user
from app.routes import academy_diagnostic, adaptive_learning, diagnostic, study


@pytest.fixture
def app():
    app = FastAPI()
    for route in (academy_diagnostic.router, diagnostic.router,
                  adaptive_learning.router, study.router):
        app.include_router(route)

    async def no_db():
        yield object()

    app.dependency_overrides[get_session] = no_db
    return app


def test_legacy_endpoints_require_identity(app):
    client = TestClient(app)
    for prefix, skill_path in (("adaptive", "skills"), ("diagnostic", "skills")):
        for path in (skill_path, "weak-areas", "daily-plan", "learning-path",
                     "readiness", "recommendations"):
            assert client.get(f"/api/v1/{prefix}/{path}").status_code == 401
        assert client.post(f"/api/v1/{prefix}/activity", json={"score": 10}).status_code == 401
    base = "/api/v1/academy/diagnostic"
    assert client.get(base + "/latest").status_code == 401
    assert client.post(base + "/start", json={}).status_code == 401


def test_aliases_share_study_tracker_and_plan_without_fake_weakness(app, monkeypatch):
    uid = str(uuid4())
    app.dependency_overrides[get_current_user] = lambda: {"id": uid}
    rows = [
        {"skill_id": "coding.variables", "status": "unmeasured", "mastery_level": None,
         "independent_count": 0, "repair_open": False, "review_due": False},
        {"skill_id": "coding.input_output", "status": "developing", "mastery_level": 2,
         "independent_count": 6, "repair_open": True, "review_due": True},
    ]
    tracker = {"summary": {"required": 2, "developing": 1, "unmeasured": 1},
               "domains": [{"domain": "coding", "skills": rows}]}
    horizon = {"tracker": tracker}
    plan = {"date": "2027-01-01", "status": "ready", "next_action_id": "real-mission",
            "missions": [{"id": "real-mission", "to": "/lessons/approved-fixture",
                          "estimated_minutes": 15}]}
    horizon_reader = AsyncMock(return_value=horizon)
    plan_reader = AsyncMock(return_value={"success": True, "data": plan})
    monkeypatch.setattr(study, "get_study_horizon", horizon_reader)
    monkeypatch.setattr(study, "get_study_today", plan_reader)
    client = TestClient(app)
    for prefix in ("adaptive", "diagnostic"):
        base = "/api/v1/" + prefix
        skills = client.get(base + "/skills").json()
        assert skills["skills"]["coding.variables"]["score"] is None
        assert skills["skills"]["coding.variables"]["status"] == "unmeasured"
        assert skills["summary"] == tracker["summary"]
        assert skills["data"]["skills"] == skills["skills"]
        weak = client.get(base + "/weak-areas").json()
        assert [r["skill_id"] for r in weak["weak_areas"]] == ["coding.input_output"]
        assert client.get(base + "/daily-plan?force=true").json()["data"] == plan
        assert client.get(base + "/recommendations").json()["recommendations"] == plan["missions"]
        assert client.get(base + "/learning-path").json()["horizon"] == horizon
        readiness = client.get(base + "/readiness").json()
        assert readiness["overall_readiness"] is None
        assert readiness["readiness_level"] == "not_assessed"
        assert readiness["data"] is None
        assert client.get(base + "/readiness?company=tcs").status_code == 422
        assert client.get(base + "/learning-path?company=tcs").status_code == 422
    assert client.get("/api/v1/adaptive/skill-assessment").json()["skills"] == skills["skills"]
    assert all(call.kwargs == {"user": {"id": uid}} for call in horizon_reader.await_args_list)
    assert all(call.kwargs == {"user": {"id": uid}, "budget_minutes": None}
               for call in plan_reader.await_args_list)


def test_activity_rejects_forged_score_and_delegates_owned_reference(app, monkeypatch):
    uid = str(uuid4())
    app.dependency_overrides[get_current_user] = lambda: {"id": uid}
    client = TestClient(app)
    for prefix in ("adaptive", "diagnostic"):
        response = client.post(f"/api/v1/{prefix}/activity", json={"score": 10, "correct": True})
        assert response.status_code == 422
        assert "evidence_id" not in response.json()
    stored = {"success": True, "result": {"passed": False}}
    writer = AsyncMock(return_value=stored)
    monkeypatch.setattr(study, "record_study_activity", writer)
    attempt = str(uuid4())
    for prefix in ("adaptive", "diagnostic"):
        response = client.post(f"/api/v1/{prefix}/activity",
                               json={"attempt_id": attempt, "score": 10})
        assert response.json() == stored
    assert writer.await_count == 2
    assert all(call.args[0].attempt_id == attempt and call.kwargs["user"]["id"] == uid
               for call in writer.await_args_list)


def test_academy_legacy_session_cannot_grade_or_expose_historical_results(app):
    app.dependency_overrides[get_current_user] = lambda: {"id": str(uuid4())}
    client = TestClient(app)
    base = "/api/v1/academy/diagnostic"
    assert client.post(base + "/start", json={}).status_code == 503
    for diag in ("unknown", "another_student_session"):
        result = client.post(f"{base}/{diag}/answer", json={"question_id": "fixture", "answer": "1"})
        assert result.status_code == 503
        assert result.json() == {"detail": academy_diagnostic.BLOCKED}
        assert client.post(f"{base}/{diag}/complete").status_code == 503
    latest = client.get(base + "/latest").json()
    assert latest["result"] is None and latest["status"] == "unavailable"
