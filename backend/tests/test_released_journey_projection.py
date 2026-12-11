from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4
import pytest
from app.routes import lessons
from app.content import lesson_access


@pytest.mark.asyncio
async def test_journey_projects_only_current_owned_formative_passes(monkeypatch):
    uid = uuid4()
    records = [
        {"id": "current", "version": "2"},
        {"id": "stale", "version": "2"},
        {"id": "draft", "version": "1"},
        {"id": "wrong-skill", "version": "1"},
    ]
    monkeypatch.setattr(lessons, "list_lessons", AsyncMock(return_value=records + [records[0]]))
    monkeypatch.setattr(lessons, "_catalog_item", AsyncMock(side_effect=lambda r: {
        "id": r["id"], "title": r["id"], "released": r["id"] != "draft"}))
    monkeypatch.setattr(lessons, "get_lesson_dict", lambda slug: next(r for r in records if r["id"] == slug))
    monkeypatch.setattr(lesson_access, "lesson_skill_id", lambda raw: "dsa.binary_search")
    def row(slug, version, skill="dsa.binary_search"):
        return SimpleNamespace(lesson_id="formative-lesson:" + slug, content_version=version,
            step_results={"formative_pass": True}, simulation_states={"skill_id": skill})
    rows = [row("current", "2"), row("stale", "1"), row("draft", "1"),
            row("wrong-skill", "1", "python.variables")]
    session = SimpleNamespace(execute=AsyncMock(return_value=SimpleNamespace(all=lambda: rows)))
    data = await lessons.released_journey(user={"id": str(uid)}, session=session)
    assert {l["id"]: l["formative_passed"] for l in data["lessons"]} == {
        "current": True, "stale": False, "wrong-skill": False}
    assert len(data["lessons"]) == 3
    assert all(l["skill_id"] == "dsa.binary_search" for l in data["lessons"])
    session.execute.assert_awaited_once()
