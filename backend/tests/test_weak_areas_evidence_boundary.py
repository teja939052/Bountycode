import pytest

from app.services import skill_assessment


@pytest.mark.asyncio
async def test_weak_areas_require_sufficient_independent_evidence(monkeypatch):
    async def skills(user_id):
        return [
            {"skill_id": "coding.variables", "mastery_probability": 0.1,
             "distinct_questions": 1, "status": "insufficient_evidence"},
            {"skill_id": "dsa.arrays", "mastery_probability": 0.4,
             "distinct_questions": 3, "status": "developing"},
            {"skill_id": "aptitude.quantitative", "mastery_probability": 0.9,
             "distinct_questions": 4, "status": "mastered"},
        ]

    monkeypatch.setattr(skill_assessment, "get_user_skills", skills)
    result = await skill_assessment.get_weak_areas("learner")
    assert result["count"] == 1
    assert result["weak_areas"][0]["skill_id"] == "dsa.arrays"
