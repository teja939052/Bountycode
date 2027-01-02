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

    async def record_practice(user_id, activity, score):
        calls.append((user_id, activity, score))

    monkeypatch.setattr(system_design_tests, "chat_completion", chat_completion)
    monkeypatch.setattr(system_design_tests, "parse_json", lambda _raw: {"score": 6.5})
    monkeypatch.setattr(system_design_tests, "record_practice", record_practice)

    result = await system_design_tests.evaluate_design(
        system_design_tests.TestResult(question_id="fixture", answer="trade-offs", time_taken=60),
        user={"id": "learner-fixture"},
    )
    assert result == {"score": 6.5}
    assert calls == [("learner-fixture", "system_design", 6.5)]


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
