"""Onboarding completion must be durable and server-owned."""

from app.routes.onboarding import TARGET_STEP, _apply_payload, _state


def test_target_completion_is_persisted_in_existing_onboarding_document():
    stored = _apply_payload({}, {"step_id": TARGET_STEP, "goal": "placements", "language": "python"})

    assert stored["onboarding_v1"]["completed"] is True
    assert TARGET_STEP in stored["onboarding_v1"]["completed_steps"]
    assert stored["language"] == "python"
    assert _state(stored)["is_complete"] is True


def test_restartable_state_does_not_claim_completion_without_server_record():
    assert _state({}) == {
        "completed_steps": [],
        "overall_progress": 0,
        "is_complete": False,
        "completed": False,
        "current_step": 1,
    }
