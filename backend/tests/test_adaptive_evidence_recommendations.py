import pytest

from app.services import adaptive_learning


@pytest.mark.asyncio
async def test_recommendations_do_not_label_insufficient_evidence_as_weak(monkeypatch):
    async def skills(user_id):
        return [
            {"skill_id": "coding.variables", "name": "Variables", "status": "insufficient_evidence",
             "mastery_probability": 0.1, "distinct_questions": 1},
            {"skill_id": "dsa.arrays", "name": "Arrays", "status": "developing",
             "mastery_probability": 0.4, "distinct_questions": 3},
        ]
    monkeypatch.setattr(adaptive_learning, "_list_user_skills", skills)

    weak = await adaptive_learning.detect_weak_areas("learner")
    recommendations = await adaptive_learning.generate_personalized_recommendations("learner")

    assert weak["weak_areas"] == ["dsa.arrays"]
    assert recommendations["weak_areas"] == ["dsa.arrays"]
    assert [item["skill_id"] for item in recommendations["recommendations"]] == ["dsa.arrays"]
