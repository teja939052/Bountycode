"""Mock OA observations cannot fabricate verified repair assignments."""
import pytest
from app.routes.oa import _next_missions, _run_diagnosis_and_repair


@pytest.mark.asyncio
async def test_scorecard_is_descriptive_and_never_claims_a_verified_mission():
    result = await _run_diagnosis_and_repair("fixture", {}, {}, [
        {"topic": "Arrays", "score": 0},
        {"topic": "Arrays", "score": 100},
        {"topic": "SQL", "score": 0},
        {"topic": "Java", "score": 100},
    ])
    diagnosis = result["diagnosis"]
    assert diagnosis["status"] == "descriptive_only"
    assert diagnosis["repair_status"] == "unavailable_no_verified_binding"
    assert diagnosis["verified_retest_enabled"] is False
    assert diagnosis["topic_review_priorities"] == [
        {"topic": "SQL", "sub_topic": "", "correct": 0, "total": 1, "pct": 0.0, "limited_sample": True},
        {"topic": "Arrays", "sub_topic": "", "correct": 1, "total": 2, "pct": 50.0, "limited_sample": False},
    ]
    assert result["repair_missions"] == []
    assert "retest_condition" not in diagnosis and "repair_chain" not in diagnosis


def test_no_available_mission_routes_to_today_not_a_fake_retest(monkeypatch):
    monkeypatch.setattr("app.routes.oa._trusted_count", lambda **kwargs: 0)
    assert _next_missions([("coding", 40)], {"arrays": [60]}) == [
        {"title": "Review today’s study plan", "to": "/prepare?area=today", "action": "review_plan"}
    ]
