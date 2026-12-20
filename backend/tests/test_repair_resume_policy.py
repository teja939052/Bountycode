"""Pure regression coverage for the same stage gate used by planner and resume."""
from app.services.cognitive_repair_runtime import current_stage_matches, valid_repair_history


def test_new_repair_only_accepts_diagnostic_mapping():
    assert current_stage_matches([], {"role":"diagnostic", "discriminator":"alias"})
    assert not current_stage_matches([], {"role":"intervention", "discriminator":"alias"})
    assert not current_stage_matches([], {"role":"retest", "discriminator":"alias"})
    assert not current_stage_matches([], None)


def test_corrupt_legacy_history_fails_closed():
    assert not valid_repair_history([None])
    assert not valid_repair_history([{"role":"diagnostic"}])
    assert not current_stage_matches([None], {"role":"diagnostic", "discriminator":"alias"})


def test_current_snapshot_requires_all_binding_fields():
    from app.services.cognitive_repair_runtime import current_snapshot_valid
    good={"item":"q","version":"v","encounter":"e","mapping":{"role":"diagnostic"}}
    assert current_snapshot_valid(good)
    for key in good:
        assert not current_snapshot_valid({k:v for k,v in good.items() if k!=key})
    assert not current_snapshot_valid(None)
    assert not current_snapshot_valid({**good,"mapping":[]})
