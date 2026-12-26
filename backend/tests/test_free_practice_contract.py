"""Free interview practice uses authored prompts and a transparent rubric."""

import pytest
from fastapi import HTTPException

from app.routes import free_practice


@pytest.mark.asyncio
async def test_quick_interview_returns_authored_prompts():
    result = await free_practice.quick_interview(job_role="Software Engineer", user={"id": "u"})

    assert len(result["questions"]) == 3
    assert all(item["question_id"] for item in result["questions"])
    assert all("Sample" not in item["question"] for item in result["questions"])


@pytest.mark.asyncio
async def test_quick_evaluate_scores_star_evidence_without_hardcoding():
    result = await free_practice.quick_evaluate(
        question="Tell me about a challenge.",
        answer=(
            "Situation: our release was late. Task: I owned the fix. "
            "Action: I split the work and tested it. Result: we shipped two days early."
        ),
        job_role="Software Engineer",
        user={"id": "u"},
    )

    assert result["score"] > 7
    assert result["quick_feedback"]
    assert result["is_free"] is True


@pytest.mark.asyncio
async def test_quick_evaluate_rejects_empty_answer():
    with pytest.raises(HTTPException) as exc:
        await free_practice.quick_evaluate(
            question="Tell me about a challenge.",
            answer="",
            job_role="Software Engineer",
            user={"id": "u"},
        )
    assert exc.value.status_code == 422
