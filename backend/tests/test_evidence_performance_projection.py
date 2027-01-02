"""Evidence route uses only the authenticated learner's canonical projection."""
import pytest
from app.routes import evidence

@pytest.mark.asyncio
async def test_performance_uses_authenticated_learner_and_marks_unavailable(monkeypatch):
    from app.services import skill_assessment
    calls = []
    async def skills(user_id):
        calls.append(user_id)
        return [{"skill_id": "one", "status": "insufficient_evidence", "distinct_questions": 0}]
    monkeypatch.setattr(skill_assessment, "get_user_skills", skills)
    result = await evidence.my_performance(role="sde", company="example", user={"id": "owner"})
    assert calls == ["owner"]
    assert result["skills"][0]["status"] == "insufficient_evidence"
    assert result["target"] is None and "target" in result["unavailable"]
    assert result["biggest_weakness"] is None

@pytest.mark.asyncio
async def test_performance_empty_evidence_is_not_a_score(monkeypatch):
    from app.services import skill_assessment
    async def skills(user_id):
        return []
    monkeypatch.setattr(skill_assessment, "get_user_skills", skills)
    result = await evidence.my_performance(role="sde", company=None, user={"id": "owner"})
    assert result["status"] == "insufficient_evidence"
    assert result["skills"] == []
    assert result["records"] is None


@pytest.mark.asyncio
async def test_unavailable_report_does_not_fabricate_readiness():
    from fastapi import HTTPException
    with pytest.raises(HTTPException) as raised:
        await evidence.report(role="sde", company="example", user={"id": "owner"})
    assert raised.value.status_code == 503
    assert raised.value.detail == "Preparation report is not available yet"
