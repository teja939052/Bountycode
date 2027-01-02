from uuid import uuid4

import pytest

from app.routes import academy_plan


def test_horizon_adapter_preserves_evidence_and_prerequisite_state():
    view = academy_plan._academy_horizon_view({
        "as_of": "2027-01-02",
        "pathway": {"goal": "placements", "weekly_minutes": 180, "target_count": 2},
        "tracker": {
            "summary": {"required": 2, "unmeasured": 1, "developing": 1},
            "domains": [{
                "domain": "python",
                "skills": [
                    {"skill_id": "python.loops", "status": "unmeasured", "independent_count": 0,
                     "inventory_status": "available", "unmet_prerequisites": [],
                     "review_due": False, "repair_open": False},
                    {"skill_id": "python.functions", "status": "developing", "independent_count": 7,
                     "inventory_status": "prerequisite_blocked", "unmet_prerequisites": ["python.loops"],
                     "review_due": True, "repair_open": False},
                ],
            }],
        },
    })

    assert view["target_role"] == "placements"
    assert view["target_company_count"] == 2
    assert view["weekly_minutes"] == 180
    assert [row["skill_level"] for row in view["curriculum"]] == ["not_assessed", "developing"]
    assert view["curriculum"][0]["independent_count"] == 0
    assert "diagnostic_score" not in view["curriculum"][0]
    assert view["curriculum"][1]["prerequisite_status"] == "needs_foundation"
    assert "A spaced retrieval review is due." in view["curriculum"][1]["reason"]


@pytest.mark.asyncio
async def test_academy_plan_delegates_to_canonical_study_horizon(monkeypatch):
    user_id = uuid4()
    calls = []

    async def horizon(user):
        calls.append(user)
        return {"as_of": "2027-01-02", "pathway": {}, "tracker": {"domains": []}}

    monkeypatch.setattr("app.routes.study.get_study_horizon", horizon)
    result = await academy_plan.get_personalized_plan({"id": str(user_id)})

    assert calls == [{"id": str(user_id)}]
    assert result["source"] == "study_horizon"
    assert result["plan"]["curriculum"] == []
    assert result["plan"]["curriculum_summary"] == {}
