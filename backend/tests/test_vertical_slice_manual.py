"""Current formative coding/debug boundary replacing removed worlds endpoints."""
import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from app.middleware.auth import get_current_user
from app.routes import lessons
from app.services import lesson_service


@pytest.mark.asyncio
@pytest.mark.parametrize("step_kind", ["code_lab", "debug"])
async def test_code_or_debug_practice_never_self_certifies(monkeypatch, step_kind):
    raw = {"slug":"fixture-binary-search", "title":"Binary search fixture",
           "domain":"coding", "steps":[{"step_id":"binary", "step_type":step_kind,
                 "solution":"print(3)", "test_cases":[{"input":"3","expected":"3"}]}]}
    monkeypatch.setattr(lesson_service, "preview_enabled", lambda: True)
    monkeypatch.setattr(lesson_service, "get_lesson_dict", lambda slug: raw if slug == raw["slug"] else None)
    monkeypatch.setattr(lessons, "is_servable", lambda slug: slug == raw["slug"])
    async def forbidden(*args, **kwargs):
        pytest.fail("Formative coding cannot mint verified progress")
    monkeypatch.setattr(lesson_service, "_run", forbidden)
    app = FastAPI()
    app.include_router(lessons.router)
    async def owned():
        return {"id":"fixture-student"}
    app.dependency_overrides[get_current_user] = owned
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        public = await client.get("/api/v1/lessons/" + raw["slug"])
        assert public.status_code == 200
        assert "solution" not in public.json()["steps"][0]
        assert "test_cases" not in public.json()["steps"][0]
        result = await client.post("/api/v1/lessons/exercise", json={
            "lesson_id":raw["slug"], "step_id":"binary", "code":"print(3)"})
        assert result.status_code == 200, result.text
        assert result.json()["verified"] is False
        assert result.json()["xp_earned"] == 0
        assert result.json()["lesson_complete"] is False
