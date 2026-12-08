from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from app.services.retrieval_policy import delayed_eligible, targeted_retest_eligible, distractor_diagnosis

NOW = datetime(2026, 12, 6, tzinfo=timezone.utc)
Q = {"id": "new", "family": "new-family", "retest_misconceptions": ["off-by-one"],
     "misconception_by_option": {"1": "off-by-one"}}

def prior(**overrides):
    return SimpleNamespace(**({"question_id": "old", "passed": True,
        "created_at": NOW - timedelta(days=2),
        "attempt_metadata": {"server_graded": True, "trust_status": "TRUSTED", "question_family": "old-family"}} | overrides))

def failure(candidate):
    return SimpleNamespace(evidence_data={"misconception_candidate": candidate})

def test_exact_distractor_only():
    assert distractor_diagnosis(Q, "1", False) == "off-by-one"
    assert distractor_diagnosis(Q, "1", True) is None
    assert distractor_diagnosis(Q, "0", False) is None

def test_due_delayed_independent_retrieval():
    assert delayed_eligible(Q, [prior()], NOW, NOW)
    assert not delayed_eligible(Q, [prior()], NOW + timedelta(seconds=1), NOW)
    assert not delayed_eligible(Q, [prior(created_at=NOW-timedelta(hours=23))], NOW, NOW)
    assert not delayed_eligible(Q, [prior(passed=False)], NOW, NOW)
    assert not delayed_eligible(Q, [], NOW, NOW)

def test_family_novelty_and_reviewed_metadata_required():
    for meta in ({}, {"server_graded":True,"trust_status":"TRUSTED","question_family":"new-family"},
                 {"server_graded":False,"trust_status":"TRUSTED","question_family":"old-family"}):
        rows = [prior(attempt_metadata=meta)]
        assert not delayed_eligible(Q, rows, NOW, NOW)
        assert not targeted_retest_eligible(Q,[failure("off-by-one")],rows)
    assert not delayed_eligible(Q,[prior(question_id="new")],NOW,NOW)
    assert not delayed_eligible({"id":"new"},[prior()],NOW,NOW)

def test_targeted_repair_requires_consistent_reviewed_candidate():
    assert targeted_retest_eligible(Q,[failure("off-by-one")],[prior(passed=False)])
    assert not targeted_retest_eligible(Q,[failure("other")],[prior()])
    assert not targeted_retest_eligible(Q,[failure("off-by-one"),failure(None)],[prior()])
    assert not targeted_retest_eligible(Q,[failure("off-by-one"),failure("other")],[prior()])
    assert not targeted_retest_eligible(Q,[],[prior()])
    assert not targeted_retest_eligible({"id":"new","family":"new-family"},[failure("off-by-one")],[prior()])


def test_unknown_timestamp_never_crashes_or_proves_retention():
    for timestamp in (None, NOW.replace(tzinfo=None), "2026-12-01"):
        assert not delayed_eligible(Q, [prior(created_at=timestamp)], NOW, NOW)
        assert not delayed_eligible(Q, [prior()], timestamp, NOW)
        assert not delayed_eligible(Q, [prior()], NOW, timestamp)
