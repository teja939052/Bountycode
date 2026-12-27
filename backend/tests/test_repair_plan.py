from app.services.diagnosis import build_repair_plan


def test_repair_plan_filters_untrusted_codes_and_requires_independent_retest():
    plan = build_repair_plan(
        diagnosis_codes=["NOT_A_DIAGNOSIS", "EDGE_CASE_FAILURE"],
        score=4,
        time_spent_seconds=91,
        hints_used=0,
        skill_id="dsa.arrays",
    )

    assert plan["primary_diagnosis"] == "EDGE_CASE_FAILURE"
    assert plan["diagnosis_codes"] == ["EDGE_CASE_FAILURE"]
    assert "boundary" in plan["guided_step"].lower()
    assert plan["observed_failure"] == {
        "score": 4.0,
        "time_spent_seconds": 91,
        "hints_used": 0,
    }
    assert plan["retest"] == {
        "required": True,
        "evidence_type": "independent",
        "fresh_question": True,
        "hints_allowed": False,
    }
    assert "question" not in plan and "answer" not in plan


def test_repair_plan_has_an_honest_fallback_without_inventing_mastery():
    plan = build_repair_plan(
        diagnosis_codes=[],
        score=0,
        skill_id="dsa.arrays",
    )

    assert plan["primary_diagnosis"] == "CONCEPT_GAP"
    assert plan["next_action"] == "guided_repair"
    assert plan["observed_failure"]["score"] == 0.0
    assert plan["retest"]["required"] is True
