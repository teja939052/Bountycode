"""Focused route contract for durable lesson-session resume state."""

from uuid import uuid4

import pytest

import app.routes.lesson_runtime as lesson_runtime_route


@pytest.mark.asyncio
async def test_start_session_returns_persisted_resume_cursor(monkeypatch):
    student_id = str(uuid4())

    async def fake_start_session(*, student_id, lesson_id):
        assert student_id == student_id_value
        assert lesson_id == "java.jvm.architecture.01"
        return {
            "session_id": str(uuid4()),
            "lesson_id": lesson_id,
            "student_id": student_id,
            "version": "1.0.0",
            "current_step_index": 3,
            "state": "presenting",
            "completed": False,
        }

    student_id_value = student_id
    monkeypatch.setattr(lesson_runtime_route.LESSON_RUNTIME, "start_session", fake_start_session)

    response = await lesson_runtime_route.start_session(
        lesson_runtime_route.StartSessionRequest(lesson_id="java.jvm.architecture.01"),
        user={"id": student_id},
    )

    assert response.current_step_index == 3
    assert response.state == "presenting"
    assert response.completed is False
