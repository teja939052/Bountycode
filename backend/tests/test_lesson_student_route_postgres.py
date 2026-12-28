"""Exercise authored lesson HTTP actions against the migrated local schema."""

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.routes import lesson_runtime as routes
from app.services import lesson_runtime as runtime
from tests.pg_release_fixture import canonical_release_pg


@pytest.mark.integration
@pytest.mark.asyncio
async def test_variables_student_route_resumes_trace_and_preserves_unavailable_assessment(
    canonical_release_pg, monkeypatch
):
    factory, student = canonical_release_pg
    monkeypatch.setattr(routes.LESSON_RUNTIME, "_session_factory", factory)
    monkeypatch.setattr(runtime, "preview_enabled", lambda: True)
    app = FastAPI()
    app.include_router(routes.router)
    app.dependency_overrides[routes.get_current_user] = lambda: {"id": str(student)}
    slug = "coding.variables.intro.01"
    prefix = "/api/v1/lesson-runtime"

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://lesson.test") as client:
        async def resume():
            response = await client.post(f"{prefix}/session", json={"lesson_id": slug})
            assert response.status_code == 200, response.text
            return response.json()

        initial = await resume()
        sid = initial["session_id"]
        assert initial["current_step_index"] == 0
        assert initial["version"] == "8"

        async def act(index, action, operation, **fields):
            return await client.post(f"{prefix}/{sid}/interact", json={
                "step_id": f"{slug}_step_{index}", "action": action,
                "submission_id": operation, **fields,
            })

        choice = await act(0, "select_option", "feel-choice", selected_option_id="copy")
        assert choice.status_code == 200, choice.text
        assert choice.json()["correct"] is None
        advance = await act(0, "continue", "feel-continue")
        assert advance.json()["current_step_index"] == 1, advance.text

        for index, output in [(1, [18, 10]), (2, [9, 5])]:
            view_url = f"{prefix}/{sid}/view/{slug}_step_{index}"
            first = await act(index, "step_forward", f"trace-{index}-0")
            replay = await act(index, "step_forward", f"trace-{index}-0")
            assert first.status_code == 200, first.text
            assert first.json() == replay.json()
            resumed = await resume()
            assert resumed["session_id"] == sid and resumed["current_step_index"] == index
            view = await client.get(view_url)
            assert view.json()["view"]["step"] == 1
            for step in range(1, 12):
                result = await act(index, "step_forward", f"trace-{index}-{step}")
                assert result.status_code == 200, result.text
                if result.json()["current_step_index"] == index + 1:
                    break
            final = await client.get(view_url)
            assert final.json()["view"]["status"] == "halted"
            assert final.json()["view"]["output"] == output

        for attempt in range(4):
            result = await act(3, "run_tests", f"unavailable-{attempt}", code="print(18)\nprint(10)")
            assert result.status_code == 503, result.text
        assert (await resume())["current_step_index"] == 3
