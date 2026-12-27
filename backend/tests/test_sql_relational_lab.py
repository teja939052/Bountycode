"""Behavioral coverage for the canonical relational lesson lab."""

from types import SimpleNamespace
from uuid import uuid4

import pytest
from app.models.learning import LearningSession
from tests.pg_release_fixture import release_pg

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


def test_relational_lab_preserves_duplicates_and_uses_sql_null_semantics():
    engine = get_simulation_engine("relational_table_v1")
    state = engine.initialize({
        "tables": [
            {
                "name": "employee",
                "columns": ["name", "dept_id"],
                "rows": [["Ana", 1], ["Ben", 1], ["Cy", None]],
            },
            {
                "name": "dept",
                "columns": ["id", "label"],
                "rows": [[1, "Ops"], [1, "Support"], [None, "Unknown"]],
            },
        ],
        "left_key": "dept_id",
        "right_key": "id",
        "join_kind": "left",
    }, seed=11)

    result = engine.transition(state, "join", {"join_type": "left"})["current_result"]
    assert len(result) == 5  # two employees x two duplicate right-side rows, plus Cy
    assert sum(row["employee.name"] == "Ana" for row in result) == 2
    assert sum(row["employee.name"] == "Ben" for row in result) == 2
    cy = [row for row in result if row["employee.name"] == "Cy"]
    assert cy == [{
        "employee.name": "Cy",
        "employee.dept_id": None,
        "dept.id": None,
        "dept.label": None,
    }]


def test_relational_lab_handles_empty_schemas_and_legacy_join_v1_shape():
    engine = get_simulation_engine("relational_table_v1")
    alias = get_simulation_engine("join_v1")
    assert alias is engine

    empty = engine.initialize({
        "tables": [
            {"name": "employee", "columns": ["id", "dept_id"], "rows": []},
            {"name": "dept", "columns": ["id", "label"], "rows": []},
        ],
        "left_key": "dept_id",
        "right_key": "id",
    }, seed=12)
    empty_join = engine.transition(empty, "join", {})
    assert empty_join["current_result"] == []
    assert engine.public_view(empty_join)["right"] == []

    legacy = alias.initialize({
        "kind": "join",
        "left": [{"name": "Ana", "dept_id": 1}],
        "right": [{"id": 1, "label": "Ops"}],
        "left_key": "dept_id",
        "right_key": "id",
        "join_kind": "inner",
    }, seed=13)
    assert alias.transition(legacy, "join", {})["current_result"][0]["right.label"] == "Ops"


def test_relational_lab_rejects_invalid_input_and_does_not_match_null_filters():
    engine = get_simulation_engine("relational_table_v1")
    with pytest.raises(ValueError, match="at least one table"):
        engine.initialize({"tables": {}}, seed=1)
    with pytest.raises(ValueError, match="rows must be objects"):
        engine.initialize({"tables": {"left": [1], "right": []}}, seed=1)
    with pytest.raises(ValueError, match="join keys"):
        engine.initialize({"tables": {"left": [], "right": []}, "left_key": []}, seed=1)

    state = engine.initialize({
        "tables": {"left": [{"id": None}, {"id": 1}], "right": []},
        "left_key": "id",
    }, seed=2)
    assert engine.transition(state, "filter", {"condition": {"id": None}})["current_result"] == []
    with pytest.raises(ValueError, match="payload"):
        engine.transition(state, "filter", None)
    with pytest.raises(ValueError, match="not available"):
        engine.transition(state, "inspect_table", {"table": "missing"})
    invalid_submission = engine.evaluate_submission({}, {"expected_result": []})
    assert invalid_submission.correct is False


@pytest.mark.integration
@pytest.mark.asyncio
async def test_relational_lab_persists_to_isolated_postgres(release_pg, monkeypatch):
    factory, user_id = release_pg
    lesson_id = f"sql-relational-pg-{uuid4().hex}"
    lesson = {
        "id": lesson_id,
        "content_version": "1.0.0",
        "steps": [{
            "step_type": "interactive",
            "simulation_engine_id": "join_v1",
            "simulation_parameters": PARAMETERS,
        }],
    }
    async with factory.begin() as session:
        db_session = LearningSession(
            user_id=user_id,
            lesson_id=lesson_id,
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
        session.add(db_session)
        await session.flush()
        session_id = db_session.id

    monkeypatch.setattr(lesson_runtime_module, "_available_runtime_lesson", lambda _lesson_id: lesson)
    monkeypatch.setattr(lesson_runtime_module, "is_servable", lambda _lesson_id: True)
    runtime = object.__new__(LessonRuntime)
    runtime._session_factory = factory

    result, error = await runtime.submit_interaction(
        str(session_id),
        str(user_id),
        "join",
        {"submission_id": "sql-pg-join-1", "join_type": "inner"},
        requested_step_id=f"{lesson_id}_step_0",
    )

    assert error is None
    assert result is not None
    async with factory() as session:
        persisted = await session.get(LearningSession, session_id)
        assert persisted is not None
        assert persisted.simulation_states[f"{lesson_id}_step_0"]["current_result"][1]["departments.name"] == "ECE"
        assert persisted.submissions[0]["payload"]["submission_id"] == "sql-pg-join-1"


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
