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


@pytest.mark.asyncio
async def test_advancing_responses_replay_exact_authoritative_state(monkeypatch):
    lesson = {
        "id": "transition-replay",
        "content_version": "1.0.0",
        "steps": [{"step_type": "explain"}, {"step_type": "explain"}],
    }
    runtime, row, repo, session_id, student_id = make_runtime(monkeypatch, lesson)
    for index, expected in enumerate((LessonState.PRESENTING, LessonState.COMPLETED)):
        step_id = f"{lesson['id']}_step_{index}"
        payload = {"submission_id": f"continue-{index}"}
        first, error = await runtime.submit_interaction(session_id, student_id, "continue", payload, requested_step_id=step_id)
        assert error is None
        assert first.next_state == expected
        assert row.step_results[step_id]["next_state"] == expected
        updates = len(repo.updates)
        replay, error = await runtime.submit_interaction(session_id, student_id, "continue", payload, requested_step_id=step_id)
        assert error is None
        assert replay == first
        assert len(repo.updates) == updates
        assert row.current_step_index == index + 1


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "engine_id,params,answer",
    [
        ("bfs_v1", {"graph": {"A": ["B","C"], "B": ["A"], "C": [], "D": []}, "start": "A"}, {"visit_order": ["A", "B", "C"]}),
        ("round_robin_v1", {"processes": [["p1", 0, 4], ["p2", 1, 2]], "quantum": 2}, {"avg_waiting_time": 1.5}),
        ("programming_state_v1", {"program": [{"op": "print", "expression": {"kind": "literal", "value": 6}}, {"op": "halt"}]}, {"predicted_output": [6]}),
    ],
)
async def test_domain_runtime_persists_deterministic_steps_and_scores_trusted_inputs(monkeypatch, engine_id, params, answer):
    lesson = {"id": "domain-lab", "content_version": "1.0.0", "steps": [{
        "step_type": "visual_lab", "simulation_engine_id": engine_id, "simulation_parameters": params,
    }]}
    runtime, row, _, session_id, student_id = make_runtime(monkeypatch, lesson)
    step_id = f"{lesson['id']}_step_0"
    # Omitted answers must not match default grading keys.
    result, error = await runtime.submit_interaction(session_id, student_id, "submit_answer", {})
    assert error is None and result.correct is not True
    assert row.current_step_index == 0
    before, error = await runtime.get_simulation_public_view(session_id, student_id, step_id)
    assert error is None
    assert "parameters" not in before and "history" not in before
    for action in ("step_forward", "step_backward"):
        result, error = await runtime.submit_interaction(session_id, student_id, action, {"seed": 88})
        assert error is None and result.next_state == LessonState.ACTING
    after, error = await runtime.get_simulation_public_view(session_id, student_id, step_id)
    assert error is None and before == after
    result, error = await runtime.submit_interaction(session_id, student_id, "submit_answer", answer)
    assert error is None and result.correct is True and row.completed


@pytest.mark.asyncio
async def test_percentage_submission_uses_persisted_scenario_and_diagnostic_state(monkeypatch):
    lesson = {"id": "percentage-lab", "content_version": "1.0.0", "steps": [{
        "step_type": "visual_lab", "simulation_engine_id": "percentage_v1",
        "simulation_parameters": {"base": 500, "up": 10, "down": 20},
    }]}
    runtime, row, _, session_id, student_id = make_runtime(monkeypatch, lesson, max_retries=4)
    step_id = f"{lesson['id']}_step_0"
    wrong, error = await runtime.submit_interaction(session_id, student_id, "submit_answer", {"answer": 960})
    assert error is None and wrong.correct is False
    assert row.simulation_states[step_id]["diagnosis"]["correct"] is False
    invalid, error = await runtime.submit_interaction(session_id, student_id, "submit_answer", {"answer": "abc"})
    assert error is None and invalid.correct is not True
    right, error = await runtime.submit_interaction(session_id, student_id, "submit_answer", {"answer": 440})
    assert error is None and right.correct is True
    assert row.simulation_states[step_id]["diagnosis"]["correct"] is True
    assert row.completed


@pytest.mark.asyncio
async def test_initial_public_view_persists_only_trusted_owned_state(monkeypatch):
    lesson = simulation_lesson()
    runtime, row, repo, session_id, student_id = make_runtime(monkeypatch, lesson)
    step_id = f"{lesson['id']}_step_0"
    view, error = await runtime.get_simulation_public_view(session_id, str(uuid4()), step_id)
    assert view is None and error == "session_ownership_mismatch"
    view, error = await runtime.get_simulation_public_view(session_id, student_id, "other_lesson_step_0")
    assert view is None and error == "invalid_step_id"
    assert not repo.updates
    view, error = await runtime.get_simulation_public_view(session_id, student_id, step_id)
    assert error is None and view == {"count": 0, "parameters": {"starting_value": 42}}
    assert row.simulation_states[step_id]["count"] == 0
    assert not row.submissions
    assert len(repo.updates) == 1
    again, error = await runtime.get_simulation_public_view(session_id, student_id, step_id)
    assert error is None and again == view and len(repo.updates) == 1


@pytest.mark.asyncio
async def test_authored_choice_with_optional_simulation_uses_explicit_choice_key(monkeypatch):
    lesson = {"id": "program-choice", "content_version": "1.0.0", "steps": [{
        "step_type": "predict_output",
        "simulation_engine_id": "programming_state_v1",
        # This step has no separate simulation parameters, only an authored keyed choice.
        "options": [{"id": "a", "text": "2", "correct": True}, {"id": "b", "text": "3", "correct": False}],
    }]}
    runtime, row, _, session_id, student_id = make_runtime(monkeypatch, lesson)
    wrong, error = await runtime.submit_interaction(session_id, student_id, "select_option", {"selected_option_id": "b"})
    assert error is None and wrong.correct is False
    right, error = await runtime.submit_interaction(session_id, student_id, "select_option", {"selected_option_id": "a"})
    assert error is None and right.correct is True and row.completed
    assert row.simulation_states == {}
