"""Legacy aptitude endpoints must never grade client-selected keys or leak answers."""
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.database import get_session
from app.middleware.auth import get_current_user
from app.routes import aptitude, aptitude_tests


def test_legacy_aptitude_entry_and_grading_paths_fail_closed():
    app = FastAPI()
    app.include_router(aptitude.router)
    app.include_router(aptitude_tests.router)
    app.dependency_overrides[get_current_user] = lambda: {"id": str(uuid4())}
    async def no_db():
        raise AssertionError("disabled routes must not acquire a database session")
        yield
    app.dependency_overrides[get_session] = no_db
    client = TestClient(app)
    fake_id = str(uuid4())
    calls = [
        ("post", "/api/v1/aptitude/start", {"json": {"category": "quantitative"}}),
        ("post", "/api/v1/aptitude/answer", {"json": {"test_id": fake_id, "question_index": 0, "answer": "A"}}),
        ("post", f"/api/v1/aptitude/{fake_id}/complete", {"json": {"test_id": fake_id,
            "answers": {"0": "A"}, "questions": [{"question": "Q", "options": ["A"], "correct_index": 0}]}}),
        ("get", "/api/v1/aptitude/quick-quantitative", {}),
        ("get", "/api/v1/aptitude/history", {}),
        ("get", "/api/v1/aptitude/stats", {}),
        ("get", "/api/v1/aptitude-tests/history", {}),
        ("get", "/api/v1/aptitude-tests/stats", {}),
        ("get", "/api/v1/aptitude-tests/leaderboard", {}),
        ("get", "/api/v1/aptitude-tests/leaderboard/my-rank", {}),
        ("post", "/api/v1/aptitude-tests/start", {}),
        ("post", f"/api/v1/aptitude-tests/{fake_id}/answer?question_index=0&answer=A", {}),
        ("post", f"/api/v1/aptitude-tests/{fake_id}/complete", {}),
    ]
    for method, path, kwargs in calls:
        result = getattr(client, method)(path, **kwargs)
        assert result.status_code == 409, (path, result.text)
        assert "correct_answer" not in result.text and "score" not in result.text


def test_legacy_aptitude_actions_require_authentication():
    app = FastAPI()
    app.include_router(aptitude.router)
    app.include_router(aptitude_tests.router)
    async def no_db():
        yield object()
    app.dependency_overrides[get_session] = no_db
    client = TestClient(app)
    assert client.post('/api/v1/aptitude/start', json={'category': 'quantitative'}).status_code == 401
    assert client.post('/api/v1/aptitude-tests/start').status_code == 401
