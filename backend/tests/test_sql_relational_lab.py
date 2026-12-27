"""Behavioral coverage for the canonical relational lesson lab."""

from types import SimpleNamespace
from uuid import uuid4

import pytest

import app.services.lesson_runtime as lesson_runtime_module
from app.services.lesson_runtime import LessonRuntime, LessonState, get_simulation_engine


PARAMETERS = {
    "tables": {
        "students": [
            {"id": 1, "name": "Arun", "dept_id": 1},
            {"id": 2, "name": "Priya", "dept_id": 2},
            {"id": 3, "name": "Ravi", "dept_id": 3},
        ],
        "departments": [
            {"id": 1, "name": "CSE"},
            {"id": 2, "name": "ECE"},
        ],
    },
    "operation": "inner_join",
    "on_column": "dept_id",
}


class FakeSession:
    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False

    async def commit(self):
        return None


class FakeSessionFactory:
    def __call__(self):
        return FakeSession()


class FakeRepository:
    def __init__(self, row):
        self.row = row
        self.updates = []

    async def get_by_id_for_update(self, _session_id):
        return self.row

    async def get_by_id(self, _session_id):
        return self.row

    async def update(self, _session_id, updates):
        self.updates.append(updates)
        for key, value in updates.items():
            setattr(self.row, key, value)
        return self.row


def test_relational_table_engine_executes_inner_and_left_join_results():
    engine = get_simulation_engine("relational_table_v1")
    assert engine is not None

    state = engine.initialize(PARAMETERS, seed=7)
    assert engine.public_view(state)["current_result"] == []

    inner = engine.transition(state, "join", {"join_type": "inner"})
    inner_view = engine.public_view(inner)
    assert inner_view["current_result"] == [
        {
            "students.id": 1,
            "students.name": "Arun",
            "students.dept_id": 1,
            "departments.id": 1,
            "departments.name": "CSE",
        },
        {
            "students.id": 2,
            "students.name": "Priya",
            "students.dept_id": 2,
            "departments.id": 2,
            "departments.name": "ECE",
        },
    ]
    assert inner_view["query_executed"] is True
    assert all("Ravi" not in row.values() for row in inner_view["current_result"])

    left = engine.transition(state, "join", {"join_type": "left"})
    left_view = engine.public_view(left)
    assert len(left_view["current_result"]) == 3
    assert left_view["current_result"][-1]["departments.id"] is None

    reset = engine.transition(inner, "reset", {})
    assert engine.public_view(reset)["current_result"] == []
    assert engine.public_view(reset)["operation_history"] == []


@pytest.mark.asyncio
async def test_runtime_persists_server_evaluated_sql_lab_result(monkeypatch):
    lesson = {
        "id": "sql-relational-runtime-test",
        "content_version": "1.0.0",
        "steps": [{
            "step_type": "interactive",
            "simulation_engine_id": "relational_table_v1",
            "simulation_parameters": PARAMETERS,
        }],
    }
    session_id = uuid4()
    user_id = uuid4()
    row = SimpleNamespace(
        id=session_id,
        user_id=user_id,
        lesson_id=lesson["id"],
        content_version=lesson["content_version"],
        current_step_index=0,
        state=LessonState.PRESENTING.value,
        step_results={},
        submissions=[],
        hints_used={},
        simulation_states={},
        max_retries_per_step=3,
        completed=False,
    )
    repository = FakeRepository(row)
    monkeypatch.setattr(
        lesson_runtime_module,
        "LearningSessionRepository",
        lambda _session: repository,
    )
    monkeypatch.setattr(lesson_runtime_module, "_available_runtime_lesson", lambda _lesson_id: lesson)
    monkeypatch.setattr(lesson_runtime_module, "is_servable", lambda _lesson_id: True)

    runtime = object.__new__(LessonRuntime)
    runtime._session_factory = FakeSessionFactory()
    step_id = f"{lesson['id']}_step_0"

    result, error = await runtime.submit_interaction(
        str(session_id),
        str(user_id),
        "join",
        {"submission_id": "sql-join-1", "join_type": "inner"},
        requested_step_id=step_id,
    )

    assert error is None
    assert result is not None
    assert result.next_state == LessonState.ACTING
    persisted = row.simulation_states[step_id]
    assert persisted["current_result"][0]["students.name"] == "Arun"
    assert persisted["current_result"][1]["departments.name"] == "ECE"
    assert any(step_id in update.get("simulation_states", {}) for update in repository.updates)

    view, error = await runtime.get_simulation_public_view(str(session_id), str(user_id), step_id)
    assert error is None
    assert view["current_result"] == persisted["current_result"]
    assert view["operation_history"] == [{"action": "join", "detail": "INNER JOIN students with departments"}]
