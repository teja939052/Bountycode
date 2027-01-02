from app.routes.academy_plan import _academy_horizon_view


def test_academy_view_maps_canonical_horizon_without_inventing_diagnostic_scores():
    horizon = {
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
    }

    result = _academy_horizon_view(horizon)

    assert result["target_role"] == "placements"
    assert result["target_company_count"] == 2
    assert result["weekly_minutes"] == 180
    assert [row["skill_level"] for row in result["curriculum"]] == ["not_assessed", "developing"]
    assert result["curriculum"][0]["independent_count"] == 0
    assert "diagnostic_score" not in result["curriculum"][0]
    assert result["curriculum"][1]["prerequisite_status"] == "needs_foundation"
    assert "A spaced retrieval review is due." in result["curriculum"][1]["reason"]
