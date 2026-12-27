"""Behavioral regressions for lesson-runtime replay, simulations, and retries."""

from copy import deepcopy
from types import SimpleNamespace
from uuid import uuid4

import pytest

import app.services.lesson_runtime as lesson_runtime_module
from app.services.lesson_runtime import (
    InteractionResult,
    LessonRuntime,
    LessonState,
    SimulationEngine,
    register_simulation_engine,
)


ENGINE_ID = "test_lesson_runtime_retry_engine"


class RetrySimulationEngine(SimulationEngine):
    engine_id = ENGINE_ID
    label = "Retry test simulation"
    subject = "test"

    def initialize(self, parameters, seed):
        return {"parameters": deepcopy(parameters), "count": 0, "seed": seed}

    def allowed_actions(self, state):
        return ["explore", "reset"]

    def transition(self, state, action, action_payload):
        next_state = dict(state)
        if action == "explore":
            next_state["count"] += 1
        elif action == "reset":
            next_state["count"] = 0
        return next_state

    def public_view(self, state):
        return {"count": state["count"], "parameters": state["parameters"]}

    def completion_condition(self, state):
        return False

    def evaluate_submission(self, submission, private_context):
        return InteractionResult(
            correct=False,
            score=0.0,
            feedback="Try again.",
            next_state=LessonState.FEEDBACK,
        )


register_simulation_engine(RetrySimulationEngine())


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


def make_runtime(monkeypatch, lesson, *, max_retries=3):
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
        max_retries_per_step=max_retries,
        completed=False,
    )
    repository = FakeRepository(row)
    monkeypatch.setattr(
        lesson_runtime_module,
        "LearningSessionRepository",
        lambda _session: repository,
    )
    monkeypatch.setattr(
        lesson_runtime_module,
        "_available_runtime_lesson",
        lambda _lesson_id: lesson,
    )
    monkeypatch.setattr(lesson_runtime_module, "is_servable", lambda _lesson_id: True)

    runtime = object.__new__(LessonRuntime)
    runtime._session_factory = FakeSessionFactory()
    return runtime, row, repository, str(session_id), str(user_id)


def simulation_lesson(step_count=1):
    return {
        "id": "dict-simulation-lesson",
        "content_version": "1.0.0",
        "steps": [
            {
                "step_type": "visual_lab",
                "simulation_engine_id": ENGINE_ID,
                "simulation_parameters": {"starting_value": 42},
            }
            for _ in range(step_count)
        ],
    }


@pytest.mark.asyncio
async def test_dict_simulation_parameters_and_state_survive_interactions(monkeypatch):
    lesson = simulation_lesson()
    runtime, row, repository, session_id, user_id = make_runtime(monkeypatch, lesson)
    step_id = f"{lesson['id']}_step_0"

    first, error = await runtime.submit_interaction(
        session_id,
        user_id,
        "explore",
        {"submission_id": "explore-1"},
        requested_step_id=step_id,
    )
    assert error is None
    assert first.next_state == LessonState.ACTING
    assert row.simulation_states[step_id]["parameters"] == {"starting_value": 42}
    assert row.simulation_states[step_id]["count"] == 1

    second, error = await runtime.submit_interaction(
        session_id,
        user_id,
        "explore",
        {"submission_id": "explore-2"},
        requested_step_id=step_id,
    )
    assert error is None
    assert second.next_state == LessonState.ACTING
    assert row.simulation_states[step_id]["count"] == 2
    assert any(update.get("simulation_states", {}).get(step_id) for update in repository.updates)

    view, error = await runtime.get_simulation_public_view(session_id, user_id, step_id)
    assert error is None
    assert view == {"count": 2, "parameters": {"starting_value": 42}}


@pytest.mark.asyncio
async def test_replay_is_bound_to_the_requested_step(monkeypatch):
    lesson = simulation_lesson(step_count=2)
    runtime, row, _repository, session_id, user_id = make_runtime(monkeypatch, lesson)
    first_step = f"{lesson['id']}_step_0"
    second_step = f"{lesson['id']}_step_1"
    payload = {"submission_id": "same-submission", "predicted_value": 7}

    first, error = await runtime.submit_interaction(
        session_id, user_id, "submit_answer", payload, requested_step_id=first_step
    )
    assert error is None
    assert first.correct is False

    replay, error = await runtime.submit_interaction(
        session_id, user_id, "submit_answer", payload, requested_step_id=first_step
    )
    assert error is None
    assert replay.model_dump() == first.model_dump()
    assert len(row.submissions) == 1

    conflict, error = await runtime.submit_interaction(
        session_id, user_id, "submit_answer", payload, requested_step_id=second_step
    )
    assert conflict is None
    assert error == "submission_conflict"
    assert len(row.submissions) == 1


@pytest.mark.asyncio
async def test_exploration_does_not_consume_scored_retry_budget(monkeypatch):
    lesson = simulation_lesson()
    runtime, row, _repository, session_id, user_id = make_runtime(monkeypatch, lesson, max_retries=1)
    step_id = f"{lesson['id']}_step_0"

    for index in range(3):
        result, error = await runtime.submit_interaction(
            session_id,
            user_id,
            "explore",
            {"submission_id": f"explore-{index}"},
            requested_step_id=step_id,
        )
        assert error is None
        assert result.next_state == LessonState.ACTING

    first_answer, error = await runtime.submit_interaction(
        session_id,
        user_id,
        "submit_answer",
        {"submission_id": "answer-1", "predicted_value": 7},
        requested_step_id=step_id,
    )
    assert error is None
    assert first_answer.correct is False
    assert row.submissions[-1]["attempt_number"] == 1
    assert sum(item["is_submission"] for item in row.submissions) == 1

    second_answer, error = await runtime.submit_interaction(
        session_id,
        user_id,
        "submit_answer",
        {"submission_id": "answer-2", "predicted_value": 8},
        requested_step_id=step_id,
    )
    assert second_answer is None
    assert error == "max_retries_exceeded"
