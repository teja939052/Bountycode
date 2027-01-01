"""The obsolete staged definition engine cannot impersonate official assessment."""
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.database import get_session
from app.middleware.auth import get_current_user
from app.routes import assessments
from app.services.assessment_engine import AssessmentSession, AssessmentUnavailable


@pytest.fixture
def app():
    app = FastAPI()
    app.include_router(assessments.router)

    async def no_database():
        # Missing credentials fail before any database access; no live DB.
        yield object()

    app.dependency_overrides[get_session] = no_database
    return app


def test_all_staged_endpoints_require_authentication(app):
    client = TestClient(app)
    base = "/api/v1/assessments"
    for method, path, kwargs in (
        ("get", "/definitions", {}),
        ("get", "/definitions/sde_intern_mock_oa", {}),
        ("post", "/start/sde_intern_mock_oa", {}),
        ("post", "/submit/mcq", {"json": {"session_id": "fixture", "answer": {"correct": True, "selected": True}}}),
        ("get", "/report?session_id=fixture", {}),
    ):
        response = client.request(method, base + path, **kwargs)
        assert response.status_code == 401


def test_authenticated_staged_metadata_and_no_grading_or_session(app):
    app.dependency_overrides[get_current_user] = lambda: {"id": str(uuid4())}
    client = TestClient(app)
    base = "/api/v1/assessments"
    summary = client.get(base + "/definitions").json()["definitions"]
    assert summary and all(d["available"] is False for d in summary)
    definition = client.get(base + "/definitions/sde_intern_mock_oa").json()
    assert definition["status"] == "blocked_pending_canonical_review"
    assert definition["stages"] and "rubric" not in definition
    assert all(set(stage) == {"stage", "type", "points", "allowed_ai_mode"} for stage in definition["stages"])
    for method, path, kwargs in (
        ("post", "/start/sde_intern_mock_oa", {}),
        ("post", "/submit/mcq", {"json": {"session_id": "fixture", "answer": {"correct": True, "selected": True}}}),
        ("get", "/report?session_id=fixture", {}),
    ):
        response = client.request(method, base + path, **kwargs)
        assert response.status_code == 503
        assert response.json() == {"detail": assessments.BLOCKED}
    assert client.get(base + "/definitions/unknown").status_code == 404


def test_in_process_legacy_engine_cannot_generate_scores_or_readiness():
    engine = assessments.get_engine()
    definition = engine.get_definition("sde_intern_mock_oa")
    assert definition is not None
    for operation in (
        lambda: engine.create_session(definition.id),
        lambda: engine.submit_answer("fixture", "mcq", {"correct": True, "selected": True}),
        lambda: engine.end_session("fixture"),
        lambda: definition.validate_stage("mcq", {"correct": True, "selected": True}),
        lambda: definition._score_stage({"type": "code_execution", "points": 10}, {"code": "pass"}),
        lambda: definition.generate_evidence_report([{"points_earned": 100}]),
        lambda: AssessmentSession(definition).start(),
        lambda: AssessmentSession(definition).submit_stage("mcq", {}),
        lambda: AssessmentSession(definition).get_report(),
    ):
        with pytest.raises(AssessmentUnavailable):
            operation()
