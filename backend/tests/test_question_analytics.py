"""Behavioral tests for the read-only question analytics projection."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from app.services.question_analytics import project_question_analytics


NOW = datetime(2026, 12, 27, 12, 0, tzinfo=timezone.utc)


def attempt(
    question_id,
    when,
    *,
    score,
    passed,
    skill_id="arrays",
    diagnosis_codes=None,
    repair_id=None,
    time_spent_seconds=60,
    verification_version="questions-v1",
):
    metadata = {
        "diagnosis_codes": diagnosis_codes or [],
        "time_spent_seconds": time_spent_seconds,
        "verification_version": verification_version,
        "server_graded": True,
        "source_bank": "human-reviewed",
    }
    if repair_id:
        metadata["repair_mission_id"] = repair_id
    return SimpleNamespace(
        id=f"attempt-{question_id}-{when.isoformat()}",
        user_id="student-1",
        question_id=question_id,
        skill_id=skill_id,
        activity_type="practice",
        score=score,
        passed=passed,
        attempt_number=1,
        attempt_metadata=metadata,
        created_at=when,
    )


def telemetry(event_type, when, **properties):
    properties.setdefault("analytics_consent", "granted")
    return SimpleNamespace(event_type=event_type, properties=properties, created_at=when)


def test_projection_uses_real_attempts_and_exposes_actionable_metrics():
    rows = [
        attempt("q-hard", NOW - timedelta(days=10), score=3, passed=False, diagnosis_codes=["CONCEPT_GAP"], repair_id="repair-1", time_spent_seconds=90),
        attempt("q-hard", NOW - timedelta(days=8), score=5, passed=False, diagnosis_codes=["CONCEPT_GAP"], repair_id="repair-1", time_spent_seconds=70),
        attempt("q-hard", NOW - timedelta(days=1), score=8, passed=True, repair_id="repair-1", time_spent_seconds=50),
        attempt("q-easy", NOW - timedelta(days=4), score=9, passed=True, time_spent_seconds=40),
        attempt("q-easy", NOW - timedelta(days=3), score=10, passed=True, time_spent_seconds=30),
        attempt("q-easy", NOW - timedelta(days=2), score=9, passed=True, time_spent_seconds=35),
    ]
    submissions = [
        SimpleNamespace(
            submitted_at=NOW - timedelta(days=2),
            status="error",
            score=0,
            execution_result={"error": "SyntaxError"},
        ),
        SimpleNamespace(
            submitted_at=NOW - timedelta(days=1),
            status="wrong_answer",
            score=50,
            execution_result={"all_passed": False},
        ),
    ]
    events = [
        telemetry("question_latency", NOW - timedelta(days=1), latency_ms=120),
        telemetry("question_latency", NOW - timedelta(hours=12), latency_ms=180),
        telemetry("offline_sync", NOW - timedelta(hours=3), sync_status="acked"),
    ]

    result = project_question_analytics(rows, submissions=submissions, analytics_events=events, now=NOW)
    metrics = result["metrics"]

    assert result["schema_version"] == "question-analytics.v1"
    assert metrics["attempts"]["count"] == 6
    assert metrics["attempts"]["distinct_questions"] == 2
    assert metrics["accuracy"]["passed"] == 4
    assert metrics["accuracy"]["rate"] == pytest.approx(4 / 6, abs=0.0001)
    assert metrics["pace"]["average_seconds"] == pytest.approx(52.5)
    assert metrics["skill_improvement"]["average_delta"] == pytest.approx(5.0)
    assert metrics["difficult_questions"]["questions"][0]["question_id"] == "q-hard"
    assert metrics["repeated_misconceptions"]["misconceptions"][0]["code"] == "CONCEPT_GAP"
    assert metrics["repair_effectiveness"]["improved_pairs"] == 1
    assert metrics["compiler_failures"]["failures"] == 1
    assert metrics["latency"]["average_ms"] == pytest.approx(150.0)
    assert metrics["offline_sync"]["by_status"] == {"acked": 1}
    assert metrics["content_quality"]["server_graded_attempts"] == 6


def test_missing_observations_are_not_presented_as_zero_metrics():
    result = project_question_analytics([], now=NOW)
    metrics = result["metrics"]

    for name in (
        "accuracy",
        "pace",
        "retention",
        "skill_improvement",
        "difficult_questions",
        "repeated_misconceptions",
        "repair_effectiveness",
        "compiler_failures",
        "latency",
        "offline_sync",
        "content_quality",
    ):
        assert metrics[name]["status"] == "insufficient_data", name
    assert metrics["accuracy"]["rate"] is None
    assert metrics["latency"]["average_ms"] is None


def test_unconsented_telemetry_is_excluded_but_authoritative_learning_remains():
    rows = [
        attempt("q-1", NOW - timedelta(days=1), score=8, passed=True),
        attempt("q-2", NOW - timedelta(hours=12), score=7, passed=True),
        attempt("q-3", NOW - timedelta(hours=6), score=9, passed=True),
    ]
    events = [
        telemetry("question_latency", NOW - timedelta(hours=2), latency_ms=20),
        telemetry("question_latency", NOW - timedelta(hours=1), latency_ms=40),
    ]

    result = project_question_analytics(
        rows,
        analytics_events=events,
        now=NOW,
        consent_granted=False,
    )

    assert result["metrics"]["accuracy"]["rate"] == 1.0
    assert result["metrics"]["latency"]["status"] == "insufficient_data"
    assert result["privacy"]["telemetry_excluded_without_consent"] is True
