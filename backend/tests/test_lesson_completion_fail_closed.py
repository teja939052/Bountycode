from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException

from app.routes import lesson


@pytest.mark.asyncio
async def test_client_score_cannot_complete_lesson_or_emit_completion_event(monkeypatch):
    event = AsyncMock()
    monkeypatch.setattr(lesson, "_service", lambda slug: SimpleNamespace())
    monkeypatch.setattr(lesson, "record_event", event)

    with pytest.raises(HTTPException) as exc:
        await lesson.complete_lesson(
            "variables_basics",
            lesson.CompleteRequest(score=100, time_spent_seconds=1),
            {"id": "learner"},
        )

    assert exc.value.status_code == 503
    assert "owned server-graded assessment encounter" in exc.value.detail
    event.assert_not_awaited()
