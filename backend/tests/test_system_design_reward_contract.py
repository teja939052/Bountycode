"""System-design evaluator output must fit the canonical 0–10 reward contract."""
import pytest
from fastapi import HTTPException

from app.routes import system_design_tests


@pytest.mark.asyncio
async def test_system_design_evaluation_uses_bounded_formative_reward_score(monkeypatch):
    calls = []

    async def chat_completion(**kwargs):
        instruction = kwargs["messages"][0]["content"]
        assert "0 to 10" in instruction
        assert "not mastery evidence" in instruction
        return "evaluation"

    async def record_practice(user_id, activity, score, **kwargs):
        calls.append((user_id, activity, score, kwargs))

    monkeypatch.setattr(system_design_tests, "chat_completion", chat_completion)
    monkeypatch.setattr(system_design_tests, "parse_json", lambda _raw: {"score": 6.5})
    monkeypatch.setattr(system_design_tests, "record_practice", record_practice)

    result = await system_design_tests.evaluate_design(
        system_design_tests.TestResult(question_id="fixture", answer="trade-offs", time_taken=60),
        user={"id": "learner-fixture"},
    )
    assert result == {"score": 6.5}
    assert len(calls) == 1
    user_id, activity, score, kwargs = calls[0]
    assert (user_id, activity, score) == ("learner-fixture", "system_design", 6.5)
    assert kwargs["metadata"] == {
        "question_id": "fixture", "time_taken_seconds": 60,
        "source": "system_design_tests",
    }
    assert kwargs["idempotency_key"].startswith("system-design:")
    assert len(kwargs["idempotency_key"]) == len("system-design:") + 64


@pytest.mark.asyncio
@pytest.mark.parametrize("parsed", [
    None, [], {"score": True}, {"score": -0.1}, {"score": 10.1},
    {"score": float("nan")}, {"score": "7"},
])
async def test_system_design_invalid_evaluator_output_never_records_reward(monkeypatch, parsed):
    rewards = []

    async def chat_completion(**kwargs):
        return "evaluation"

    async def record_practice(*args, **kwargs):
        rewards.append((args, kwargs))

    monkeypatch.setattr(system_design_tests, "chat_completion", chat_completion)
    monkeypatch.setattr(system_design_tests, "parse_json", lambda _raw: parsed)
    monkeypatch.setattr(system_design_tests, "record_practice", record_practice)

    with pytest.raises(HTTPException) as error:
        await system_design_tests.evaluate_design(
            system_design_tests.TestResult(question_id="fixture", answer="trade-offs", time_taken=60),
            user={"id": "learner-fixture"},
        )
    assert error.value.status_code == 502
    assert rewards == []


@pytest.mark.asyncio
async def test_system_design_reward_key_is_repeat_stable_and_answer_content_is_not_stored(monkeypatch):
    keys = []

    async def chat_completion(**kwargs):
        return "evaluation"

    async def record_practice(user_id, activity, score, **kwargs):
        keys.append(kwargs["idempotency_key"])
        assert "answer" not in kwargs["metadata"]

    monkeypatch.setattr(system_design_tests, "chat_completion", chat_completion)
    monkeypatch.setattr(system_design_tests, "parse_json", lambda _raw: {"score": 5})
    monkeypatch.setattr(system_design_tests, "record_practice", record_practice)

    for answer in ("trade-offs", "trade-offs", "revised trade-offs"):
        await system_design_tests.evaluate_design(
            system_design_tests.TestResult(question_id="fixture", answer=answer, time_taken=60),
            user={"id": "learner-fixture"},
        )

    assert keys[0] == keys[1]
    assert keys[1] != keys[2]
