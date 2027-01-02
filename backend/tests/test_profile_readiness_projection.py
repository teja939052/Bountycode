import pytest

from app.routes import profile_stats


@pytest.mark.asyncio
async def test_profile_readiness_keeps_no_evidence_as_unknown(monkeypatch):
    async def readiness(user_id):
        return {"user_id": user_id, "overall_readiness": 0, "readiness_level": "not_assessed",
                "distinct_skills": 0, "skills": []}

    monkeypatch.setattr("app.services.skill_assessment.get_readiness_score", readiness)
    result = await profile_stats.readiness_score({"id": "user-1"})
    assert result["score"] is None
    assert result["status"] == "not_assessed"


@pytest.mark.asyncio
async def test_profile_readiness_projects_assessed_canonical_score(monkeypatch):
    async def readiness(user_id):
        return {"user_id": user_id, "overall_readiness": 68.5, "readiness_level": "developing",
                "distinct_skills": 4, "assessed_skills": 2, "skills": []}

    monkeypatch.setattr("app.services.skill_assessment.get_readiness_score", readiness)
    result = await profile_stats.readiness_score({"id": "user-1"})
    assert result == {"score": 68.5, "status": "assessed", "readiness_level": "developing",
                      "assessed_skills": 2, "distinct_skills": 4}
