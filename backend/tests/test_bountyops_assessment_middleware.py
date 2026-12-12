from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.middleware import duplicate_guard


@pytest.mark.parametrize("path", [
    "/api/v1/questions/assessment/start",
    f"/api/v1/questions/assessment/{uuid4()}/answer"
])
def test_assessment_replay_reaches_service(
    monkeypatch, tmp_path, path
):
    monkeypatch.setattr(duplicate_guard, "TESTING", False)
    monkeypatch.setattr(
        duplicate_guard,
        "PERSISTENCE_FILE",
        tmp_path / "hashes.json"
    )

    app = FastAPI()
    calls = []

    @app.post(path)
    async def endpoint():
        calls.append(True)
        return {"accepted": True}

    app.add_middleware(
        duplicate_guard.DuplicateRequestGuard,
        dedup_window_ms=60000
    )

    with TestClient(app) as client:
        for _ in range(2):
            response = client.post(path, json={"value": 1})
            assert response.status_code == 200

    assert len(calls) == 2


@pytest.mark.parametrize("path", [
    "/api/v1/other/write",
    "/api/v1/questions/assessment/not-a-uuid/answer",
    "/api/v1/questions/assessment/start/extra"
])
def test_other_duplicate_protection_preserved(
    monkeypatch, tmp_path, path
):
    monkeypatch.setattr(duplicate_guard, "TESTING", False)
    monkeypatch.setattr(
        duplicate_guard,
        "PERSISTENCE_FILE",
        tmp_path / "hashes.json"
    )

    app = FastAPI()

    @app.post(path)
    async def endpoint():
        return {"accepted": True}

    app.add_middleware(
        duplicate_guard.DuplicateRequestGuard,
        dedup_window_ms=60000
    )

    with TestClient(app) as client:
        assert client.post(path, json={"value": 1}).status_code == 200
        assert client.post(path, json={"value": 1}).status_code == 429
