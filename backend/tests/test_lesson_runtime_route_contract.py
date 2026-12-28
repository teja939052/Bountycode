"""Focused route contract for durable lesson-session resume state."""

from uuid import uuid4

import pytest

import app.routes.lesson_runtime as lesson_runtime_route
from app.services.lesson_runtime import LessonSessionVersionChanged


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


@pytest.mark.asyncio
async def test_start_session_reports_version_conflict_without_claiming_missing_lesson(monkeypatch):
    async def changed_version(*, student_id, lesson_id):
        raise LessonSessionVersionChanged("Lesson version changed; session migration required")

    monkeypatch.setattr(lesson_runtime_route.LESSON_RUNTIME, "start_session", changed_version)
    with pytest.raises(lesson_runtime_route.HTTPException) as exc:
        await lesson_runtime_route.start_session(
            lesson_runtime_route.StartSessionRequest(lesson_id="coding.variables.intro.01"),
            user={"id": str(uuid4())},
        )
    assert exc.value.status_code == 409
    assert "no progress was discarded" in exc.value.detail


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "action,payload",
    [
        ("join", {"join_type": "left", "table": "orders"}),
        ("filter", {"table": "orders", "condition": {"status": "paid"}}),
        ("aggregate", {"table": "orders", "agg_column": "status"}),
        ("submit_query", {"rows": [{"status": "paid", "count": 2}]}),
        ("submit_answer", {"answer": "440"}),
        ("probe", {"probe_answer": 500}),
        ("submit_answer", {"predicted_output": [6]}),
        ("submit_answer", {"visit_order": ["A", "B"]}),
        ("submit_answer", {"avg_waiting_time": 1.5}),
    ],
)
async def test_interact_preserves_domain_action_payload(monkeypatch, action, payload):
    from app.services.lesson_runtime import InteractionResult

    async def submit_interaction(**kwargs):
        assert kwargs["action"] == action
        assert kwargs["action_payload"] == {"submission_id": "domain-action", **payload}
        assert kwargs["requested_step_id"] == "lesson_step_0"
        return InteractionResult(feedback="recorded", current_step_index=1, completed=False), None

    monkeypatch.setattr(lesson_runtime_route.LESSON_RUNTIME, "submit_interaction", submit_interaction)
    response = await lesson_runtime_route.interact(
        session_id=uuid4(),
        req=lesson_runtime_route.InteractRequest(action=action, step_id="lesson_step_0", submission_id="domain-action", **payload),
        user={"id": str(uuid4())},
    )
    assert response.feedback == "recorded"
    assert response.current_step_index == 1
    assert response.completed is False

def test_canonical_java_package_is_adapted_into_backend_runtime(monkeypatch):
    import app.services.lesson_runtime as runtime

    monkeypatch.setattr(runtime, "get_lesson_by_id", lambda _: None)
    monkeypatch.setattr(runtime, "get_lesson_dict", lambda _: None)
    monkeypatch.setattr(runtime, "EXAMPLE_BY_ID", {})
    monkeypatch.setattr(runtime, "lesson_available", lambda raw, lesson_id, preview: True)
    runtime._canonical_package_lesson.cache_clear()

    lesson = runtime._available_runtime_lesson("java.arrays.02")

    assert lesson is not None
    assert lesson["canonical_skill"] == "dsa.arrays"
    assert [step["id"] for step in lesson["steps"]] == [
        "feel", "discover", "predict", "construct", "debug", "debug_repair", "transfer", "retrieve",
    ]
    construct = next(step for step in lesson["steps"] if step["id"] == "construct")
    assert construct["step_type"] == "visual_lab"
    assert construct["widget_id"] == "code_sandbox"
    # The current package has no released independent assessment binding.
    # A formative code lab must not be relabeled as graded evidence.
    assert construct["assessment_ref"] is None
    assert construct["scored"] is False

@pytest.mark.asyncio
async def test_unavailable_grader_returns_retryable_service_error(monkeypatch):
    async def unavailable(**kwargs):
        return None, "lesson_grader_unavailable"

    monkeypatch.setattr(lesson_runtime_route.LESSON_RUNTIME, "submit_interaction", unavailable)
    with pytest.raises(lesson_runtime_route.HTTPException) as exc:
        await lesson_runtime_route.interact(
            session_id=uuid4(),
            req=lesson_runtime_route.InteractRequest(action="run_tests", code="print(1)"),
            user={"id": str(uuid4())},
        )
    assert exc.value.status_code == 503
    assert "no attempt or progress" in exc.value.detail
