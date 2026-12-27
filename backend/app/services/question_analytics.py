"""Read-only projections for question and learning analytics.

This module deliberately does not create an analytics event stream of its own.
The projection reads the existing PostgreSQL learning evidence, coding
submission records, and consented observational telemetry.  LearningAttempt
rows are server-authoritative; AnalyticsEvent rows are never used to infer a
grade, mastery, or diagnosis.

Every metric carries a status.  A metric is either backed by enough persisted
rows to calculate it or is returned as ``insufficient_data``.  In particular,
zero is never used as a stand-in for a missing observation.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from math import isfinite
from statistics import median
from typing import Any, Iterable, Mapping, Sequence
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.assessments import CodingSubmission
from app.models.learning import LearningAttempt
from app.models.operations import AnalyticsEvent


INSUFFICIENT_DATA = "insufficient_data"
READY = "ready"
MIN_ACCURACY_ATTEMPTS = 3
MIN_PACE_SAMPLES = 2
MIN_LATENCY_SAMPLES = 2
MIN_FOUNDER_USERS = 5

_LATENCY_EVENT_TYPES = frozenset(
    {
        "question_latency",
        "question_client_latency",
        "learning_latency",
        "offline_sync_latency",
        "question_event_latency",
    }
)
_SYNC_EVENT_TYPES = frozenset(
    {
        "offline_sync",
        "offline_question_sync",
        "offline_learning_sync",
        "question_offline_sync",
        "question_event_sync",
    }
)
_COMPILER_ERROR_STATUSES = frozenset(
    {"error", "compile_error", "runtime_error", "compiler_error"}
)


def _get(row: Any, key: str, default: Any = None) -> Any:
    if isinstance(row, Mapping):
        return row.get(key, default)
    return getattr(row, key, default)


def _utc(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)
    if isinstance(value, str):
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
        return _utc(parsed)
    return None


def _number(value: Any, *, minimum: float | None = None, maximum: float | None = None) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    if not isfinite(number):
        return None
    if minimum is not None and number < minimum:
        return None
    if maximum is not None and number > maximum:
        return None
    return number


def _round(value: float | None, digits: int = 4) -> float | None:
    return None if value is None else round(float(value), digits)


def _metric(
    status: str,
    *,
    sample_size: int = 0,
    reason: str | None = None,
    definition: str,
    **values: Any,
) -> dict[str, Any]:
    result: dict[str, Any] = {
        "status": status,
        "sample_size": sample_size,
        "definition": definition,
    }
    if reason:
        result["reason"] = reason
    result.update(values)
    return result


def _insufficient(
    definition: str,
    *,
    sample_size: int = 0,
    reason: str = "Not enough persisted observations for this metric.",
    **values: Any,
) -> dict[str, Any]:
    return _metric(
        INSUFFICIENT_DATA,
        sample_size=sample_size,
        reason=reason,
        definition=definition,
        **values,
    )


def _attempt_record(row: Any) -> dict[str, Any] | None:
    question_id = _get(row, "question_id")
    if not isinstance(question_id, str) or not question_id.strip():
        return None
    created_at = _utc(_get(row, "created_at"))
    if created_at is None:
        return None
    metadata = _get(row, "attempt_metadata", {})
    if not isinstance(metadata, Mapping):
        metadata = {}
    score = _number(_get(row, "score"), minimum=0, maximum=10)
    time_spent = _number(metadata.get("time_spent_seconds"), minimum=0)
    if time_spent is None:
        time_spent = _number(_get(row, "time_spent_seconds"), minimum=0)
    diagnosis = metadata.get("diagnosis_codes", metadata.get("misconception_codes", []))
    if not isinstance(diagnosis, (list, tuple, set)):
        diagnosis = [diagnosis] if isinstance(diagnosis, str) else []
    diagnosis_codes = tuple(
        str(code).strip()[:128]
        for code in diagnosis
        if isinstance(code, str) and code.strip()
    )
    repair_id = metadata.get("repair_mission_id") or metadata.get("repair_id")
    if repair_id is not None:
        repair_id = str(repair_id).strip()[:255] or None
    skill_id = _get(row, "skill_id")
    if skill_id is None:
        skill_id = metadata.get("skill_id")
    return {
        "id": str(_get(row, "id", "")),
        "user_id": str(_get(row, "user_id", "")),
        "question_id": question_id.strip(),
        "skill_id": str(skill_id) if skill_id is not None else None,
        "activity_type": str(_get(row, "activity_type", "unknown")),
        "score": score,
        "passed": bool(_get(row, "passed", False)),
        "attempt_number": int(_get(row, "attempt_number", 1) or 1),
        "time_spent_seconds": time_spent,
        "diagnosis_codes": diagnosis_codes,
        "repair_id": repair_id,
        "metadata": dict(metadata),
        "created_at": created_at,
    }


def _submission_record(row: Any) -> dict[str, Any] | None:
    submitted_at = _utc(_get(row, "submitted_at"))
    if submitted_at is None:
        return None
    execution = _get(row, "execution_result", {})
    if not isinstance(execution, Mapping):
        execution = {}
    return {
        "status": str(_get(row, "status", ""))[:50].lower(),
        "score": _number(_get(row, "score"), minimum=0, maximum=100),
        "execution_result": dict(execution),
        "submitted_at": submitted_at,
    }


def _consented_properties(row: Any) -> dict[str, Any] | None:
    properties = _get(row, "properties", {})
    if not isinstance(properties, Mapping):
        return None
    if properties.get("analytics_consent") != "granted":
        return None
    return dict(properties)


def _within(value: datetime, cutoff: datetime, now: datetime) -> bool:
    return cutoff <= value <= now


def _project_attempts(attempts: Sequence[dict[str, Any]]) -> dict[str, Any]:
    n = len(attempts)
    question_ids = {row["question_id"] for row in attempts}
    definition = "Server-persisted LearningAttempt rows in the requested window."
    if not n:
        return _insufficient(definition, count=0, distinct_questions=0)
    by_activity = Counter(row["activity_type"] for row in attempts)
    return _metric(
        READY,
        sample_size=n,
        definition=definition,
        count=n,
        distinct_questions=len(question_ids),
        by_activity_type=dict(sorted(by_activity.items())),
        first_at=attempts[0]["created_at"].isoformat(),
        last_at=attempts[-1]["created_at"].isoformat(),
    )


def _project_accuracy(attempts: Sequence[dict[str, Any]]) -> dict[str, Any]:
    n = len(attempts)
    passed = sum(1 for row in attempts if row["passed"])
    definition = "Passed / server-persisted learning attempts; not inferred from client telemetry."
    if n < MIN_ACCURACY_ATTEMPTS:
        return _insufficient(
            definition,
            sample_size=n,
            reason=f"Accuracy requires at least {MIN_ACCURACY_ATTEMPTS} persisted attempts.",
            attempts=n,
            passed=passed,
            rate=None,
        )
    return _metric(
        READY,
        sample_size=n,
        definition=definition,
        attempts=n,
        passed=passed,
        rate=_round(passed / n),
    )


def _project_pace(attempts: Sequence[dict[str, Any]]) -> dict[str, Any]:
    samples = [row["time_spent_seconds"] for row in attempts if row["time_spent_seconds"] is not None]
    definition = "Mean and median time_spent_seconds from persisted attempts with a non-negative duration."
    if len(samples) < MIN_PACE_SAMPLES:
        return _insufficient(
            definition,
            sample_size=len(samples),
            reason=f"Pace requires at least {MIN_PACE_SAMPLES} persisted duration samples.",
            average_seconds=None,
            median_seconds=None,
        )
    return _metric(
        READY,
        sample_size=len(samples),
        definition=definition,
        average_seconds=_round(sum(samples) / len(samples), 2),
        median_seconds=_round(float(median(samples)), 2),
    )


def _project_retention(attempts: Sequence[dict[str, Any]]) -> dict[str, Any]:
    by_question: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in attempts:
        by_question[row["question_id"]].append(row)
    eligible: list[list[dict[str, Any]]] = []
    for rows in by_question.values():
        rows.sort(key=lambda item: item["created_at"])
        if len({item["created_at"].date() for item in rows}) >= 2:
            eligible.append(rows)
    definition = (
        "A question is retained when its latest persisted attempt is passed after "
        "the same question was attempted on at least two UTC dates."
    )
    if not eligible:
        return _insufficient(definition, eligible_questions=0, retained_questions=0, rate=None)
    retained = sum(1 for rows in eligible if rows[-1]["passed"])
    return _metric(
        READY,
        sample_size=len(eligible),
        definition=definition,
        eligible_questions=len(eligible),
        retained_questions=retained,
        rate=_round(retained / len(eligible)),
    )


def _project_skill_improvement(attempts: Sequence[dict[str, Any]]) -> dict[str, Any]:
    by_skill: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in attempts:
        if row["skill_id"] and row["score"] is not None:
            by_skill[row["skill_id"]].append(row)
    improvements: list[dict[str, Any]] = []
    for skill_id, rows in by_skill.items():
        rows.sort(key=lambda item: item["created_at"])
        if len(rows) < 2:
            continue
        first = rows[0]["score"]
        last = rows[-1]["score"]
        improvements.append(
            {
                "skill_id": skill_id,
                "attempts": len(rows),
                "first_score": first,
                "last_score": last,
                "delta": _round(last - first, 2),
            }
        )
    definition = "Last minus first server-persisted score per skill with at least two scored attempts."
    if not improvements:
        return _insufficient(definition, skills=0, average_delta=None)
    return _metric(
        READY,
        sample_size=len(improvements),
        definition=definition,
        skills=len(improvements),
        average_delta=_round(sum(item["delta"] for item in improvements) / len(improvements), 2),
        by_skill=sorted(improvements, key=lambda item: (item["delta"], item["skill_id"])),
    )


def _project_difficult_questions(attempts: Sequence[dict[str, Any]]) -> dict[str, Any]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in attempts:
        grouped[row["question_id"]].append(row)
    difficult: list[dict[str, Any]] = []
    for question_id, rows in grouped.items():
        if len(rows) < 2:
            continue
        scored = [row["score"] for row in rows if row["score"] is not None]
        accuracy = sum(1 for row in rows if row["passed"]) / len(rows)
        average_score = sum(scored) / len(scored) if scored else None
        if accuracy < 0.5 or (average_score is not None and average_score < 5):
            difficult.append(
                {
                    "question_id": question_id,
                    "attempts": len(rows),
                    "accuracy": _round(accuracy),
                    "average_score": _round(average_score, 2),
                }
            )
    definition = "Question IDs with at least two persisted attempts and observed accuracy below 50% or mean score below 5/10."
    if not difficult:
        return _insufficient(definition, difficult_questions=0, questions_considered=sum(len(v) >= 2 for v in grouped.values()))
    difficult.sort(key=lambda item: (item["accuracy"], -item["attempts"], item["question_id"]))
    return _metric(
        READY,
        sample_size=len(difficult),
        definition=definition,
        difficult_questions=len(difficult),
        questions=difficult[:100],
    )


def _project_misconceptions(attempts: Sequence[dict[str, Any]]) -> dict[str, Any]:
    counts: Counter[str] = Counter()
    question_counts: dict[str, set[str]] = defaultdict(set)
    for row in attempts:
        if row["passed"]:
            continue
        for code in row["diagnosis_codes"]:
            counts[code] += 1
            question_counts[code].add(row["question_id"])
    repeated = [
        {"code": code, "occurrences": count, "questions": len(question_counts[code])}
        for code, count in counts.items()
        if count >= 2
    ]
    repeated.sort(key=lambda item: (-item["occurrences"], item["code"]))
    definition = "Repeated server-persisted diagnosis codes on failed attempts; client labels are not treated as diagnoses."
    if not repeated:
        return _insufficient(definition, repeated_misconceptions=0, observed_codes=len(counts))
    return _metric(
        READY,
        sample_size=sum(item["occurrences"] for item in repeated),
        definition=definition,
        repeated_misconceptions=len(repeated),
        misconceptions=repeated[:100],
    )


def _project_repairs(attempts: Sequence[dict[str, Any]]) -> dict[str, Any]:
    by_repair: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in attempts:
        if row["repair_id"]:
            by_repair[row["repair_id"]].append(row)
    pairs: list[dict[str, Any]] = []
    for repair_id, rows in by_repair.items():
        rows.sort(key=lambda item: item["created_at"])
        scored = [row for row in rows if row["score"] is not None]
        if len(scored) < 2:
            continue
        before, after = scored[0], scored[-1]
        improved = bool(after["passed"] or after["score"] > before["score"])
        pairs.append(
            {
                "repair_id": repair_id,
                "attempts": len(rows),
                "before_score": before["score"],
                "after_score": after["score"],
                "delta": _round(after["score"] - before["score"], 2),
                "improved": improved,
            }
        )
    definition = "Repair effectiveness is measured only for explicit repair-linked persisted attempts with a before/after pair."
    if not pairs:
        return _insufficient(definition, repair_pairs=0, improved_pairs=0, rate=None)
    improved = sum(1 for item in pairs if item["improved"])
    return _metric(
        READY,
        sample_size=len(pairs),
        definition=definition,
        repair_pairs=len(pairs),
        improved_pairs=improved,
        rate=_round(improved / len(pairs)),
        repairs=sorted(pairs, key=lambda item: item["repair_id"])[:100],
    )


def _project_compiler_failures(submissions: Sequence[dict[str, Any]]) -> dict[str, Any]:
    failures = 0
    for submission in submissions:
        execution = submission["execution_result"]
        has_execution_error = any(
            bool(execution.get(key))
            for key in ("error", "compile_error", "runtime_error")
        )
        if submission["status"] in _COMPILER_ERROR_STATUSES or has_execution_error:
            failures += 1
    definition = "Compiler failures are persisted CodingSubmission error states or explicit execution errors; wrong answers are not compiler failures."
    if not submissions:
        return _insufficient(definition, submissions=0, failures=0, rate=None)
    return _metric(
        READY,
        sample_size=len(submissions),
        definition=definition,
        submissions=len(submissions),
        failures=failures,
        rate=_round(failures / len(submissions)),
    )


def _project_latency(events: Sequence[Any]) -> dict[str, Any]:
    samples: list[float] = []
    for row in events:
        properties = _consented_properties(row)
        if properties is None:
            continue
        event_type = str(_get(row, "event_type", ""))
        if event_type not in _LATENCY_EVENT_TYPES and "latency_ms" not in properties:
            continue
        value = _number(properties.get("latency_ms"), minimum=0, maximum=600_000)
        if value is not None:
            samples.append(value)
    definition = "Latency samples from consented persisted analytics_events with latency_ms; not inferred from request timing."
    if len(samples) < MIN_LATENCY_SAMPLES:
        return _insufficient(
            definition,
            sample_size=len(samples),
            reason="Latency requires consented persisted telemetry with at least two valid samples.",
            average_ms=None,
            median_ms=None,
        )
    return _metric(
        READY,
        sample_size=len(samples),
        definition=definition,
        average_ms=_round(sum(samples) / len(samples), 2),
        median_ms=_round(float(median(samples)), 2),
    )


def _project_offline_sync(events: Sequence[Any]) -> dict[str, Any]:
    counts: Counter[str] = Counter()
    last_sync: datetime | None = None
    for row in events:
        properties = _consented_properties(row)
        if properties is None:
            continue
        event_type = str(_get(row, "event_type", ""))
        if event_type not in _SYNC_EVENT_TYPES:
            continue
        state = properties.get("sync_status", properties.get("status"))
        if isinstance(state, str) and state.strip():
            counts[state.strip().lower()[:32]] += 1
        created_at = _utc(_get(row, "created_at"))
        if created_at and (last_sync is None or created_at > last_sync):
            last_sync = created_at
    definition = "Counts of consented persisted sync observations. The server cannot observe events still pending only in a browser queue."
    if not counts:
        return _insufficient(
            definition,
            observed_events=0,
            pending_is_local_only=True,
            reason="No consented persisted sync-state observations are available.",
        )
    return _metric(
        READY,
        sample_size=sum(counts.values()),
        definition=definition,
        observed_events=sum(counts.values()),
        by_status=dict(sorted(counts.items())),
        last_observed_at=last_sync.isoformat() if last_sync else None,
        pending_is_local_only=True,
    )


def _project_content_quality(attempts: Sequence[dict[str, Any]]) -> dict[str, Any]:
    versioned = 0
    server_graded = 0
    source_tagged = 0
    unknown = 0
    for row in attempts:
        metadata = row["metadata"]
        observed = False
        if metadata.get("verification_version") not in (None, "", "unknown"):
            versioned += 1
            observed = True
        if metadata.get("server_graded") is True:
            server_graded += 1
            observed = True
        if metadata.get("source_bank") not in (None, ""):
            source_tagged += 1
            observed = True
        if not observed:
            unknown += 1
    definition = "Observed quality metadata attached to persisted attempts; this is not a content promotion or trust decision."
    if not attempts or versioned + server_graded + source_tagged == 0:
        return _insufficient(
            definition,
            sample_size=len(attempts),
            versioned_attempts=versioned,
            server_graded_attempts=server_graded,
            source_tagged_attempts=source_tagged,
            unknown_attempts=unknown,
            reason="Persisted attempts do not contain enough quality metadata to report coverage.",
        )
    return _metric(
        READY,
        sample_size=len(attempts),
        definition=definition,
        versioned_attempts=versioned,
        server_graded_attempts=server_graded,
        source_tagged_attempts=source_tagged,
        unknown_attempts=unknown,
        quality_is_observational=True,
    )


def project_question_analytics(
    attempts: Iterable[Any],
    *,
    submissions: Iterable[Any] = (),
    analytics_events: Iterable[Any] = (),
    now: datetime | None = None,
    window_days: int = 30,
    subject: str = "student",
    consent_granted: bool = True,
) -> dict[str, Any]:
    """Build a projection from already-loaded persisted rows.

    This pure function is intentionally public so callers and tests can prove
    the exact projection without a live database.  It does not mutate rows or
    write anything to PostgreSQL.
    """
    if type(window_days) is not int or not 1 <= window_days <= 365:
        raise ValueError("window_days must be an integer from 1 to 365")
    current = _utc(now) or datetime.now(timezone.utc)
    cutoff = current - timedelta(days=window_days)
    normalized_attempts = sorted(
        [item for item in (_attempt_record(row) for row in attempts) if item and _within(item["created_at"], cutoff, current)],
        key=lambda item: item["created_at"],
    )
    normalized_submissions = sorted(
        [item for item in (_submission_record(row) for row in submissions) if item and _within(item["submitted_at"], cutoff, current)],
        key=lambda item: item["submitted_at"],
    )
    filtered_events = []
    for row in analytics_events:
        created_at = _utc(_get(row, "created_at"))
        if created_at and _within(created_at, cutoff, current):
            filtered_events.append(row)
    telemetry_events = filtered_events if consent_granted else []

    return {
        "schema_version": "question-analytics.v1",
        "subject": subject,
        "window": {
            "days": window_days,
            "from": cutoff.isoformat(),
            "to": current.isoformat(),
        },
        "source": {
            "attempts": "learning_attempts",
            "submissions": "coding_submissions",
            "telemetry": "analytics_events (consented only)",
            "authoritative_grades": "learning_attempts.passed and learning_attempts.score",
        },
        "privacy": {
            "analytics_consent_granted": bool(consent_granted),
            "telemetry_excluded_without_consent": not consent_granted,
            "client_telemetry_is_not_grading_evidence": True,
            "question_content_included": False,
        },
        "metrics": {
            "attempts": _project_attempts(normalized_attempts),
            "accuracy": _project_accuracy(normalized_attempts),
            "pace": _project_pace(normalized_attempts),
            "retention": _project_retention(normalized_attempts),
            "skill_improvement": _project_skill_improvement(normalized_attempts),
            "difficult_questions": _project_difficult_questions(normalized_attempts),
            "repeated_misconceptions": _project_misconceptions(normalized_attempts),
            "repair_effectiveness": _project_repairs(normalized_attempts),
            "compiler_failures": _project_compiler_failures(normalized_submissions),
            "latency": _project_latency(telemetry_events),
            "offline_sync": _project_offline_sync(telemetry_events),
            "content_quality": _project_content_quality(normalized_attempts),
        },
    }


async def _load_rows(session: AsyncSession, statement: Any) -> list[Any]:
    result = await session.execute(statement)
    return list(result.scalars().all())


async def get_question_analytics(
    session: AsyncSession,
    user_id: str | UUID,
    *,
    now: datetime | None = None,
    window_days: int = 30,
    consent_granted: bool = True,
) -> dict[str, Any]:
    """Read one student's projection from PostgreSQL without committing."""
    if type(window_days) is not int or not 1 <= window_days <= 365:
        raise ValueError("window_days must be an integer from 1 to 365")
    uid = user_id if isinstance(user_id, UUID) else UUID(str(user_id))
    current = _utc(now) or datetime.now(timezone.utc)
    cutoff = current - timedelta(days=window_days)
    attempts = await _load_rows(
        session,
        select(LearningAttempt)
        .where(LearningAttempt.user_id == uid, LearningAttempt.created_at >= cutoff)
        .order_by(LearningAttempt.created_at.asc()),
    )
    submissions = await _load_rows(
        session,
        select(CodingSubmission)
        .where(CodingSubmission.user_id == uid, CodingSubmission.submitted_at >= cutoff)
        .order_by(CodingSubmission.submitted_at.asc()),
    )
    events = await _load_rows(
        session,
        select(AnalyticsEvent)
        .where(AnalyticsEvent.user_id == uid, AnalyticsEvent.created_at >= cutoff)
        .order_by(AnalyticsEvent.created_at.asc()),
    )
    projection = project_question_analytics(
        attempts,
        submissions=submissions,
        analytics_events=events,
        now=current,
        window_days=window_days,
        subject="student",
        consent_granted=consent_granted,
    )
    projection["user_id"] = str(uid)
    return projection


async def get_founder_question_analytics(
    session: AsyncSession,
    *,
    now: datetime | None = None,
    window_days: int = 30,
    consent_granted: bool = True,
) -> dict[str, Any]:
    """Read a privacy-bounded aggregate for an authorized founder/admin."""
    current = _utc(now) or datetime.now(timezone.utc)
    cutoff = current - timedelta(days=window_days)
    attempts = await _load_rows(
        session,
        select(LearningAttempt).where(LearningAttempt.created_at >= cutoff).order_by(LearningAttempt.created_at.asc()),
    )
    user_ids = {str(_get(row, "user_id")) for row in attempts if _get(row, "user_id") is not None}
    if len(user_ids) < MIN_FOUNDER_USERS:
        projection = project_question_analytics(
            [], now=current, window_days=window_days, subject="founder", consent_granted=consent_granted
        )
        projection["privacy"].update(
            {
                "minimum_distinct_students": MIN_FOUNDER_USERS,
                "distinct_students_observed": len(user_ids),
                "cohort_suppressed": True,
            }
        )
        projection["metrics"]["attempts"]["reason"] = (
            f"Founder aggregate is suppressed until {MIN_FOUNDER_USERS} distinct students are present."
        )
        return projection

    submissions = await _load_rows(
        session,
        select(CodingSubmission).where(CodingSubmission.submitted_at >= cutoff),
    )
    events = await _load_rows(
        session,
        select(AnalyticsEvent).where(AnalyticsEvent.created_at >= cutoff),
    )
    projection = project_question_analytics(
        attempts,
        submissions=submissions,
        analytics_events=events,
        now=current,
        window_days=window_days,
        subject="founder",
        consent_granted=consent_granted,
    )
    projection["privacy"].update(
        {
            "minimum_distinct_students": MIN_FOUNDER_USERS,
            "distinct_students_observed": len(user_ids),
            "cohort_suppressed": False,
        }
    )
    return projection
