from app.services.cognitive_tutoring import PracticeProfile, practice_mix

import pytest


def profile(**overrides):
    data = dict(taught=False, guided_success=False, fresh_independent_families=0,
                delayed_correct_families=0, transfer_correct_families=0,
                unresolved_gap=False, due_review=False, placement_target=False)
    data.update(overrides)
    return PracticeProfile(**data)


def test_completion_alone_does_not_unlock_placement_phase():
    result = practice_mix(profile(taught=True, placement_target=True), 60)
    assert result["phase"] == "apply"
    assert result["authoritative"] is False
    assert result["minutes"] == {"instruction": 12, "application": 33, "review_and_repair": 15}


def test_transfer_and_delayed_retrieval_are_distinct():
    assert practice_mix(profile(fresh_independent_families=3), 30)["focus"] == "novel_family_transfer"
    assert practice_mix(profile(fresh_independent_families=3, transfer_correct_families=1), 30)["focus"] == "schedule_delayed_retrieval"


def test_placement_phase_requires_transfer_and_delayed_evidence():
    p = profile(fresh_independent_families=3, transfer_correct_families=1,
                delayed_correct_families=1, placement_target=True)
    assert practice_mix(p, 60)["phase"] == "placement"


def test_due_review_and_repair_override_focus():
    p = dict(fresh_independent_families=3, transfer_correct_families=1,
             delayed_correct_families=1, placement_target=True, due_review=True)
    assert practice_mix(profile(**p), 30)["focus"] == "due_delayed_retrieval"
    assert practice_mix(profile(**p, unresolved_gap=True), 30)["focus"] == "diagnose_and_repair"


@pytest.mark.parametrize("budget", [0, 1, 2, 7, 15, 30, 60, 720])
def test_allocation_preserves_budget(budget):
    assert sum(practice_mix(profile(), budget)["minutes"].values()) == budget


@pytest.mark.parametrize("budget", [-1, True, 721, 0.5])
def test_invalid_budget_rejected(budget):
    with pytest.raises(ValueError):
        practice_mix(profile(), budget)


def test_invalid_evidence_rejected():
    with pytest.raises(ValueError):
        profile(fresh_independent_families=0, transfer_correct_families=1)
