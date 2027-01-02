"""Legacy placement sources cannot bypass the canonical release resolver."""
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.middleware.auth import get_current_user
from app.routes import placement_questions, indian_placement


def test_legacy_question_and_company_mock_sources_fail_closed():
    app = FastAPI()
    app.include_router(placement_questions.router)
    app.include_router(indian_placement.router)
    app.dependency_overrides[get_current_user] = lambda: {"id": "user"}
    client = TestClient(app)
    calls = [
        client.get('/api/v1/placement-questions/random'),
        client.get('/api/v1/placement-questions/by-company/tcs'),
        client.get('/api/v1/placement-questions/stats'),
        client.post('/api/v1/indian-placement/start-mock', json={'company_id': 'tcs'}),
    ]
    assert all(r.status_code == 409 for r in calls)
    assert all('questions' not in r.json() for r in calls)
