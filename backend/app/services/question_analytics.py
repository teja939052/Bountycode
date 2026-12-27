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
from datetime import datetime, timedelta, timezone
from math import isfinite
from statistics import median
from typing import Any, Iterable, Mapping, Sequence
from uuid import UUID

from sqlalchemy import Date, Float, and_, case, cast, func, literal, or_, select, true
from sqlalchemy.dialects.postgresql import JSONB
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
_MAX_DETAIL_PAGE_SIZE = 100
_NUMERIC_JSON_PATTERN = r"^-?[0-9]+(?:\.[0-9]+)?$"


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


def _tag(statement: Any, query_name: str) -> Any:
    """Tag a statement so fake-session tests can model the SQL contract."""
    return statement.execution_options(question_analytics_query=query_name)


def _learning_scope(
    user_id: UUID | None,
    *,
    cutoff: datetime,
    current: datetime,
) -> list[Any]:
    conditions: list[Any] = [
        LearningAttempt.created_at >= cutoff,
        LearningAttempt.created_at <= current,
        LearningAttempt.question_id != "",
    ]
    if user_id is not None:
        conditions.append(LearningAttempt.user_id == user_id)
    return conditions


def _submission_scope(
    user_id: UUID | None,
    *,
    cutoff: datetime,
    current: datetime,
) -> list[Any]:
    conditions: list[Any] = [
        CodingSubmission.submitted_at >= cutoff,
        CodingSubmission.submitted_at <= current,
    ]
    if user_id is not None:
        conditions.append(CodingSubmission.user_id == user_id)
    return conditions


def _event_scope(
    user_id: UUID | None,
    *,
    cutoff: datetime,
    current: datetime,
) -> list[Any]:
    conditions: list[Any] = [
        AnalyticsEvent.created_at >= cutoff,
        AnalyticsEvent.created_at <= current,
    ]
    if user_id is not None:
        conditions.append(AnalyticsEvent.user_id == user_id)
    return conditions


def _json_text(column: Any, key: str) -> Any:
    return column[key].as_string()


def _safe_json_number(
    column: Any,
    key: str,
    *,
    minimum: float | None = None,
    maximum: float | None = None,
) -> Any:
    """Return a NULL-safe numeric JSON expression for PostgreSQL JSONB text."""
    value = _json_text(column, key)
    numeric = case(
        (value.op("~")(_NUMERIC_JSON_PATTERN), cast(value, Float)),
        else_=None,
    )
    bounds = [numeric.isnot(None)]
    if minimum is not None:
        bounds.append(numeric >= minimum)
    if maximum is not None:
        bounds.append(numeric <= maximum)
    return case((and_(*bounds), numeric), else_=None)


def _diagnosis_json() -> Any:
    """Normalize the two historical diagnosis metadata keys in SQL."""
    diagnosis = LearningAttempt.attempt_metadata["diagnosis_codes"]
    misconception = LearningAttempt.attempt_metadata["misconception_codes"]
    diagnosis_type = func.jsonb_typeof(diagnosis)
    misconception_type = func.jsonb_typeof(misconception)
    return case(
        (diagnosis_type == "array", diagnosis),
        (diagnosis_type == "string", func.jsonb_build_array(diagnosis)),
        (misconception_type == "array", misconception),
        (misconception_type == "string", func.jsonb_build_array(misconception)),
        else_=cast(literal("[]"), JSONB),
    )


def _repair_id() -> Any:
    repair_mission_id = func.nullif(_json_text(LearningAttempt.attempt_metadata, "repair_mission_id"), "")
    repair_id = func.nullif(_json_text(LearningAttempt.attempt_metadata, "repair_id"), "")
    return func.coalesce(repair_mission_id, repair_id)


def _attempt_summary_statement(
    user_id: UUID | None,
    *,
    cutoff: datetime,
    current: datetime,
) -> Any:
    duration = _safe_json_number(
        LearningAttempt.attempt_metadata,
        "time_spent_seconds",
        minimum=0,
    )
    verification = _json_text(LearningAttempt.attempt_metadata, "verification_version")
    source_bank = _json_text(LearningAttempt.attempt_metadata, "source_bank")
    server_graded = LearningAttempt.attempt_metadata["server_graded"].as_boolean()
    observed_quality = or_(
        and_(verification.isnot(None), verification != "", verification != "unknown"),
        server_graded.is_(True),
        and_(source_bank.isnot(None), source_bank != ""),
    )
    return _tag(
        select(
            func.count(LearningAttempt.id).label("attempt_count"),
            func.count(func.distinct(LearningAttempt.question_id)).label("distinct_questions"),
            func.coalesce(
                func.sum(case((LearningAttempt.passed.is_(True), 1), else_=0)),
                0,
            ).label("passed_count"),
            func.min(LearningAttempt.created_at).label("first_at"),
            func.max(LearningAttempt.created_at).label("last_at"),
            func.count(duration).label("pace_samples"),
            func.avg(duration).label("average_seconds"),
            func.percentile_cont(0.5).within_group(duration).label("median_seconds"),
            func.coalesce(func.sum(case((observed_quality, 1), else_=0)), 0).label("quality_observed"),
            func.coalesce(
                func.sum(
                    case(
                        (
                            and_(
                                verification.isnot(None),
                                verification != "",
                                verification != "unknown",
                            ),
                            1,
                        ),
                        else_=0,
                    )
                ),
                0,
            ).label("versioned_attempts"),
            func.coalesce(func.sum(case((server_graded.is_(True), 1), else_=0)), 0).label(
                "server_graded_attempts"
            ),
            func.coalesce(
                func.sum(case((and_(source_bank.isnot(None), source_bank != ""), 1), else_=0)),
                0,
            ).label("source_tagged_attempts"),
        )
        .where(*_learning_scope(user_id, cutoff=cutoff, current=current)),
        "attempt_summary",
    )


def _activity_breakdown_statement(
    user_id: UUID | None,
    *,
    cutoff: datetime,
    current: datetime,
) -> Any:
    return _tag(
        select(
            LearningAttempt.activity_type.label("activity_type"),
            func.count(LearningAttempt.id).label("count"),
        )
        .where(*_learning_scope(user_id, cutoff=cutoff, current=current))
        .group_by(LearningAttempt.activity_type)
        .order_by(LearningAttempt.activity_type.asc()),
        "activity_breakdown",
    )


def _question_rollup_statement(
    user_id: UUID | None,
    *,
    cutoff: datetime,
    current: datetime,
) -> Any:
    first_rank = func.row_number().over(
        partition_by=(LearningAttempt.user_id, LearningAttempt.question_id),
        order_by=(LearningAttempt.created_at.asc(), LearningAttempt.id.asc()),
    ).label("first_rank")
    last_rank = func.row_number().over(
        partition_by=(LearningAttempt.user_id, LearningAttempt.question_id),
        order_by=(LearningAttempt.created_at.desc(), LearningAttempt.id.desc()),
    ).label("last_rank")
    ranked = (
        select(
            LearningAttempt.user_id.label("user_id"),
            LearningAttempt.question_id.label("question_id"),
            case(
                (
                    and_(LearningAttempt.score >= 0, LearningAttempt.score <= 10),
                    LearningAttempt.score,
                ),
                else_=None,
            ).label("score"),
            LearningAttempt.passed.label("passed"),
            LearningAttempt.created_at.label("created_at"),
            first_rank,
            last_rank,
        )
        .where(*_learning_scope(user_id, cutoff=cutoff, current=current))
        .subquery("question_attempts_ranked")
    )
    active_day = cast(func.timezone("UTC", ranked.c.created_at), Date)
    return (
        select(
            ranked.c.question_id,
            func.count().label("attempts"),
            func.coalesce(func.sum(case((ranked.c.passed.is_(True), 1), else_=0)), 0).label(
                "passed_count"
            ),
            func.avg(ranked.c.score).label("average_score"),
            func.count(func.distinct(active_day)).label("active_days"),
            func.max(
                case(
                    (ranked.c.last_rank == 1, case((ranked.c.passed.is_(True), 1), else_=0)),
                    else_=0,
                )
            ).label("latest_passed"),
        )
        .select_from(ranked)
        .group_by(ranked.c.user_id, ranked.c.question_id)
        .subquery("question_rollup")
    )


def _question_summary_statement(
    user_id: UUID | None,
    *,
    cutoff: datetime,
    current: datetime,
) -> Any:
    rollup = _question_rollup_statement(user_id, cutoff=cutoff, current=current)
    eligible = rollup.c.attempts >= 2
    difficult = and_(
        eligible,
        or_(
            rollup.c.passed_count * 2 < rollup.c.attempts,
            and_(rollup.c.average_score.isnot(None), rollup.c.average_score < 5),
        ),
    )
    return _tag(
        select(
            func.coalesce(func.sum(case((eligible, 1), else_=0)), 0).label("questions_considered"),
            func.coalesce(func.sum(case((difficult, 1), else_=0)), 0).label("difficult_questions"),
            func.coalesce(func.sum(case((rollup.c.active_days >= 2, 1), else_=0)), 0).label(
                "eligible_questions"
            ),
            func.coalesce(
                func.sum(
                    case(
                        (
                            and_(rollup.c.active_days >= 2, rollup.c.latest_passed == 1),
                            1,
                        ),
                        else_=0,
                    )
                ),
                0,
            ).label("retained_questions"),
        )
        .select_from(rollup),
        "question_summary",
    )


def _question_details_statement(
    user_id: UUID | None,
    *,
    cutoff: datetime,
    current: datetime,
    limit: int,
    offset: int,
) -> Any:
    rollup = _question_rollup_statement(user_id, cutoff=cutoff, current=current)
    accuracy = (cast(rollup.c.passed_count, Float) / rollup.c.attempts).label("accuracy")
    difficult = and_(
        rollup.c.attempts >= 2,
        or_(
            rollup.c.passed_count * 2 < rollup.c.attempts,
            and_(rollup.c.average_score.isnot(None), rollup.c.average_score < 5),
        ),
    )
    return _tag(
        select(
            rollup.c.question_id,
            rollup.c.attempts,
            accuracy,
            rollup.c.average_score,
        )
        .where(difficult)
        .order_by(accuracy.asc(), rollup.c.attempts.desc(), rollup.c.question_id.asc())
        .limit(limit)
        .offset(offset),
        "question_details",
    )


def _skill_rollup_statement(
    user_id: UUID | None,
    *,
    cutoff: datetime,
    current: datetime,
) -> Any:
    first_rank = func.row_number().over(
        partition_by=(LearningAttempt.user_id, LearningAttempt.skill_id),
        order_by=(LearningAttempt.created_at.asc(), LearningAttempt.id.asc()),
    ).label("first_rank")
    last_rank = func.row_number().over(
        partition_by=(LearningAttempt.user_id, LearningAttempt.skill_id),
        order_by=(LearningAttempt.created_at.desc(), LearningAttempt.id.desc()),
    ).label("last_rank")
    ranked = (
        select(
            LearningAttempt.user_id.label("user_id"),
            LearningAttempt.skill_id.label("skill_id"),
            LearningAttempt.score.label("score"),
            first_rank,
            last_rank,
        )
        .where(
            *_learning_scope(user_id, cutoff=cutoff, current=current),
            LearningAttempt.skill_id.isnot(None),
            LearningAttempt.score >= 0,
            LearningAttempt.score <= 10,
        )
        .subquery("skill_attempts_ranked")
    )
    return (
        select(
            ranked.c.skill_id,
            func.count().label("attempts"),
            func.max(case((ranked.c.first_rank == 1, ranked.c.score), else_=None)).label("first_score"),
            func.max(case((ranked.c.last_rank == 1, ranked.c.score), else_=None)).label("last_score"),
        )
        .select_from(ranked)
        .group_by(ranked.c.user_id, ranked.c.skill_id)
        .subquery("skill_rollup")
    )


def _skill_summary_statement(
    user_id: UUID | None,
    *,
    cutoff: datetime,
    current: datetime,
) -> Any:
    rollup = _skill_rollup_statement(user_id, cutoff=cutoff, current=current)
    qualified = rollup.c.attempts >= 2
    delta = rollup.c.last_score - rollup.c.first_score
    return _tag(
        select(
            func.coalesce(func.sum(case((qualified, 1), else_=0)), 0).label("skills"),
            func.avg(case((qualified, delta), else_=None)).label("average_delta"),
        ).select_from(rollup),
        "skill_summary",
    )


def _skill_details_statement(
    user_id: UUID | None,
    *,
    cutoff: datetime,
    current: datetime,
    limit: int,
    offset: int,
) -> Any:
    rollup = _skill_rollup_statement(user_id, cutoff=cutoff, current=current)
    delta = (rollup.c.last_score - rollup.c.first_score).label("delta")
    return _tag(
        select(
            rollup.c.skill_id,
            rollup.c.attempts,
            rollup.c.first_score,
            rollup.c.last_score,
            delta,
        )
        .where(rollup.c.attempts >= 2)
        .order_by(delta.asc(), rollup.c.skill_id.asc())
        .limit(limit)
        .offset(offset),
        "skill_details",
    )


def _misconception_rollup_statement(
    user_id: UUID | None,
    *,
    cutoff: datetime,
    current: datetime,
) -> Any:
    diagnosis = func.jsonb_array_elements_text(_diagnosis_json()).table_valued("code").lateral().alias(
        "diagnosis_values"
    )
    codes = (
        select(
            diagnosis.c.code.label("code"),
            LearningAttempt.question_id.label("question_id"),
        )
        .select_from(LearningAttempt)
        .join(diagnosis, true())
        .where(
            *_learning_scope(user_id, cutoff=cutoff, current=current),
            LearningAttempt.passed.is_(False),
            func.trim(diagnosis.c.code) != "",
        )
        .subquery("diagnosis_codes")
    )
    return (
        select(
            codes.c.code,
            func.count().label("occurrences"),
            func.count(func.distinct(codes.c.question_id)).label("questions"),
        )
        .select_from(codes)
        .group_by(codes.c.code)
        .subquery("misconception_rollup")
    )


def _misconception_summary_statement(
    user_id: UUID | None,
    *,
    cutoff: datetime,
    current: datetime,
) -> Any:
    rollup = _misconception_rollup_statement(user_id, cutoff=cutoff, current=current)
    repeated = rollup.c.occurrences >= 2
    return _tag(
        select(
            func.count().label("observed_codes"),
            func.coalesce(func.sum(case((repeated, 1), else_=0)), 0).label("repeated_misconceptions"),
            func.coalesce(func.sum(case((repeated, rollup.c.occurrences), else_=0)), 0).label(
                "repeated_occurrences"
            ),
        ).select_from(rollup),
        "misconception_summary",
    )


def _misconception_details_statement(
    user_id: UUID | None,
    *,
    cutoff: datetime,
    current: datetime,
    limit: int,
    offset: int,
) -> Any:
    rollup = _misconception_rollup_statement(user_id, cutoff=cutoff, current=current)
    return _tag(
        select(rollup.c.code, rollup.c.occurrences, rollup.c.questions)
        .where(rollup.c.occurrences >= 2)
        .order_by(rollup.c.occurrences.desc(), rollup.c.code.asc())
        .limit(limit)
        .offset(offset),
        "misconception_details",
    )


def _repair_rollup_statement(
    user_id: UUID | None,
    *,
    cutoff: datetime,
    current: datetime,
) -> Any:
    repair_id = _repair_id()
    first_rank = func.row_number().over(
        partition_by=repair_id,
        order_by=(LearningAttempt.created_at.asc(), LearningAttempt.id.asc()),
    ).label("first_rank")
    last_rank = func.row_number().over(
        partition_by=repair_id,
        order_by=(LearningAttempt.created_at.desc(), LearningAttempt.id.desc()),
    ).label("last_rank")
    ranked = (
        select(
            repair_id.label("repair_id"),
            LearningAttempt.score.label("score"),
            LearningAttempt.passed.label("passed"),
            first_rank,
            last_rank,
        )
        .where(
            *_learning_scope(user_id, cutoff=cutoff, current=current),
            repair_id.isnot(None),
            LearningAttempt.score >= 0,
            LearningAttempt.score <= 10,
        )
        .subquery("repair_attempts_ranked")
    )
    return (
        select(
            ranked.c.repair_id,
            func.count().label("attempts"),
            func.max(case((ranked.c.first_rank == 1, ranked.c.score), else_=None)).label("before_score"),
            func.max(case((ranked.c.last_rank == 1, ranked.c.score), else_=None)).label("after_score"),
            func.max(
                case(
                    (ranked.c.last_rank == 1, case((ranked.c.passed.is_(True), 1), else_=0)),
                    else_=0,
                )
            ).label("latest_passed"),
        )
        .select_from(ranked)
        .group_by(ranked.c.repair_id)
        .subquery("repair_rollup")
    )


def _repair_summary_statement(
    user_id: UUID | None,
    *,
    cutoff: datetime,
    current: datetime,
) -> Any:
    rollup = _repair_rollup_statement(user_id, cutoff=cutoff, current=current)
    improved = or_(rollup.c.latest_passed == 1, rollup.c.after_score > rollup.c.before_score)
    return _tag(
        select(
            func.count().label("repair_pairs"),
            func.coalesce(func.sum(case((improved, 1), else_=0)), 0).label("improved_pairs"),
        ).select_from(rollup),
        "repair_summary",
    )


def _repair_details_statement(
    user_id: UUID | None,
    *,
    cutoff: datetime,
    current: datetime,
    limit: int,
    offset: int,
) -> Any:
    rollup = _repair_rollup_statement(user_id, cutoff=cutoff, current=current)
    delta = (rollup.c.after_score - rollup.c.before_score).label("delta")
    improved = or_(rollup.c.latest_passed == 1, rollup.c.after_score > rollup.c.before_score).label("improved")
    return _tag(
        select(
            rollup.c.repair_id,
            rollup.c.attempts,
            rollup.c.before_score,
            rollup.c.after_score,
            delta,
            improved,
        )
        .order_by(rollup.c.repair_id.asc())
        .limit(limit)
        .offset(offset),
        "repair_details",
    )


def _submission_summary_statement(
    user_id: UUID | None,
    *,
    cutoff: datetime,
    current: datetime,
) -> Any:
    failure = or_(
        CodingSubmission.status.in_(_COMPILER_ERROR_STATUSES),
        CodingSubmission.execution_result.has_key("error"),
        CodingSubmission.execution_result.has_key("compile_error"),
        CodingSubmission.execution_result.has_key("runtime_error"),
    )
    return _tag(
        select(
            func.count(CodingSubmission.id).label("submissions"),
            func.coalesce(func.sum(case((failure, 1), else_=0)), 0).label("failures"),
        ).where(*_submission_scope(user_id, cutoff=cutoff, current=current)),
        "submission_summary",
    )


def _latency_summary_statement(
    user_id: UUID | None,
    *,
    cutoff: datetime,
    current: datetime,
) -> Any:
    consent = _json_text(AnalyticsEvent.properties, "analytics_consent") == "granted"
    latency = _safe_json_number(
        AnalyticsEvent.properties,
        "latency_ms",
        minimum=0,
        maximum=600_000,
    )
    observed = and_(
        consent,
        or_(
            AnalyticsEvent.event_type.in_(_LATENCY_EVENT_TYPES),
            AnalyticsEvent.properties.has_key("latency_ms"),
        ),
        latency.isnot(None),
        latency <= 600_000,
    )
    return _tag(
        select(
            func.count(latency).label("samples"),
            func.avg(latency).label("average_ms"),
            func.percentile_cont(0.5).within_group(latency).label("median_ms"),
        ).where(*_event_scope(user_id, cutoff=cutoff, current=current), observed),
        "latency_summary",
    )


def _sync_breakdown_statement(
    user_id: UUID | None,
    *,
    cutoff: datetime,
    current: datetime,
) -> Any:
    consent = _json_text(AnalyticsEvent.properties, "analytics_consent") == "granted"
    raw_state = func.coalesce(
        _json_text(AnalyticsEvent.properties, "sync_status"),
        _json_text(AnalyticsEvent.properties, "status"),
    )
    state = func.lower(func.substr(func.nullif(func.trim(raw_state), ""), 1, 32)).label("status")
    return _tag(
        select(
            state,
            func.count(AnalyticsEvent.id).label("observed_events"),
            func.max(AnalyticsEvent.created_at).label("last_observed_at"),
        )
        .where(
            *_event_scope(user_id, cutoff=cutoff, current=current),
            consent,
            AnalyticsEvent.event_type.in_(_SYNC_EVENT_TYPES),
            state.isnot(None),
        )
        .group_by(state)
        .order_by(state.asc()),
        "sync_breakdown",
    )


def _distinct_students_statement(*, cutoff: datetime, current: datetime) -> Any:
    return _tag(
        select(func.count(func.distinct(LearningAttempt.user_id)).label("distinct_students"))
        .where(
            LearningAttempt.created_at >= cutoff,
            LearningAttempt.created_at <= current,
            LearningAttempt.user_id.isnot(None),
        ),
        "distinct_students",
    )


async def _execute_one(session: AsyncSession, statement: Any) -> Mapping[str, Any]:
    result = await session.execute(statement)
    return result.mappings().one()


async def _execute_many(session: AsyncSession, statement: Any) -> list[Mapping[str, Any]]:
    result = await session.execute(statement)
    return list(result.mappings().all())


def _row_value(row: Any, key: str, default: Any = None) -> Any:
    if isinstance(row, Mapping):
        return row.get(key, default)
    mapping = getattr(row, "_mapping", None)
    if mapping is not None:
        return mapping.get(key, default)
    return getattr(row, key, default)


def _int_value(row: Any, key: str) -> int:
    value = _row_value(row, key, 0)
    return int(value or 0)


def _pagination(page: int, page_size: int) -> tuple[int, int]:
    if type(page) is not int or page < 1:
        raise ValueError("detail_page must be an integer >= 1")
    if type(page_size) is not int or not 1 <= page_size <= _MAX_DETAIL_PAGE_SIZE:
        raise ValueError(f"detail_page_size must be an integer from 1 to {_MAX_DETAIL_PAGE_SIZE}")
    return (page - 1) * page_size, page_size


def _timestamp_iso(value: Any) -> str | None:
    timestamp = _utc(value)
    return timestamp.isoformat() if timestamp else None


async def _get_sql_question_analytics(
    session: AsyncSession,
    user_id: UUID | None,
    *,
    current: datetime,
    cutoff: datetime,
    window_days: int,
    subject: str,
    consent_granted: bool,
    detail_page: int,
    detail_page_size: int,
) -> dict[str, Any]:
    offset, limit = _pagination(detail_page, detail_page_size)
    summary = await _execute_one(
        session,
        _attempt_summary_statement(user_id, cutoff=cutoff, current=current),
    )
    activity_rows = await _execute_many(
        session,
        _activity_breakdown_statement(user_id, cutoff=cutoff, current=current),
    )
    question_summary = await _execute_one(
        session,
        _question_summary_statement(user_id, cutoff=cutoff, current=current),
    )
    question_details = await _execute_many(
        session,
        _question_details_statement(
            user_id,
            cutoff=cutoff,
            current=current,
            limit=limit,
            offset=offset,
        ),
    )
    skill_summary = await _execute_one(
        session,
        _skill_summary_statement(user_id, cutoff=cutoff, current=current),
    )
    skill_details = await _execute_many(
        session,
        _skill_details_statement(
            user_id,
            cutoff=cutoff,
            current=current,
            limit=limit,
            offset=offset,
        ),
    )
    misconception_summary = await _execute_one(
        session,
        _misconception_summary_statement(user_id, cutoff=cutoff, current=current),
    )
    misconception_details = await _execute_many(
        session,
        _misconception_details_statement(
            user_id,
            cutoff=cutoff,
            current=current,
            limit=limit,
            offset=offset,
        ),
    )
    repair_summary = await _execute_one(
        session,
        _repair_summary_statement(user_id, cutoff=cutoff, current=current),
    )
    repair_details = await _execute_many(
        session,
        _repair_details_statement(
            user_id,
            cutoff=cutoff,
            current=current,
            limit=limit,
            offset=offset,
        ),
    )
    submission_summary = await _execute_one(
        session,
        _submission_summary_statement(user_id, cutoff=cutoff, current=current),
    )

    n = _int_value(summary, "attempt_count")
    passed = _int_value(summary, "passed_count")
    pace_samples = _int_value(summary, "pace_samples")
    questions_considered = _int_value(question_summary, "questions_considered")
    difficult_count = _int_value(question_summary, "difficult_questions")
    eligible_questions = _int_value(question_summary, "eligible_questions")
    retained_questions = _int_value(question_summary, "retained_questions")
    skills = _int_value(skill_summary, "skills")
    repeated_count = _int_value(misconception_summary, "repeated_misconceptions")
    repair_pairs = _int_value(repair_summary, "repair_pairs")
    submissions = _int_value(submission_summary, "submissions")
    failures = _int_value(submission_summary, "failures")

    attempts_definition = "Server-persisted LearningAttempt rows in the requested window."
    if not n:
        attempts_metric = _insufficient(attempts_definition, count=0, distinct_questions=0)
    else:
        attempts_metric = _metric(
            READY,
            sample_size=n,
            definition=attempts_definition,
            count=n,
            distinct_questions=_int_value(summary, "distinct_questions"),
            by_activity_type={
                str(_row_value(row, "activity_type")): _int_value(row, "count")
                for row in activity_rows
            },
            first_at=_timestamp_iso(_row_value(summary, "first_at")),
            last_at=_timestamp_iso(_row_value(summary, "last_at")),
        )

    accuracy_definition = "Passed / server-persisted learning attempts; not inferred from client telemetry."
    if n < MIN_ACCURACY_ATTEMPTS:
        accuracy_metric = _insufficient(
            accuracy_definition,
            sample_size=n,
            reason=f"Accuracy requires at least {MIN_ACCURACY_ATTEMPTS} persisted attempts.",
            attempts=n,
            passed=passed,
            rate=None,
        )
    else:
        accuracy_metric = _metric(
            READY,
            sample_size=n,
            definition=accuracy_definition,
            attempts=n,
            passed=passed,
            rate=_round(passed / n),
        )

    pace_definition = "Mean and median time_spent_seconds from persisted attempts with a non-negative duration."
    if pace_samples < MIN_PACE_SAMPLES:
        pace_metric = _insufficient(
            pace_definition,
            sample_size=pace_samples,
            reason=f"Pace requires at least {MIN_PACE_SAMPLES} persisted duration samples.",
            average_seconds=None,
            median_seconds=None,
        )
    else:
        pace_metric = _metric(
            READY,
            sample_size=pace_samples,
            definition=pace_definition,
            average_seconds=_round(_row_value(summary, "average_seconds"), 2),
            median_seconds=_round(_row_value(summary, "median_seconds"), 2),
        )

    retention_definition = (
        "A student-question pair is retained when its latest persisted attempt is passed "
        "after the same student attempted that question on at least two UTC dates."
    )
    if not eligible_questions:
        retention_metric = _insufficient(
            retention_definition,
            eligible_questions=0,
            retained_questions=0,
            rate=None,
        )
    else:
        retention_metric = _metric(
            READY,
            sample_size=eligible_questions,
            definition=retention_definition,
            eligible_questions=eligible_questions,
            retained_questions=retained_questions,
            rate=_round(retained_questions / eligible_questions),
        )

    skill_definition = (
        "Last minus first server-persisted score per student-skill pair with at least "
        "two scored attempts."
    )
    if not skills:
        skill_metric = _insufficient(skill_definition, skills=0, average_delta=None)
    else:
        skill_metric = _metric(
            READY,
            sample_size=skills,
            definition=skill_definition,
            skills=skills,
            average_delta=_round(_row_value(skill_summary, "average_delta"), 2),
            by_skill=[
                {
                    "skill_id": str(_row_value(row, "skill_id")),
                    "attempts": _int_value(row, "attempts"),
                    "first_score": _row_value(row, "first_score"),
                    "last_score": _row_value(row, "last_score"),
                    "delta": _round(_row_value(row, "delta"), 2),
                }
                for row in skill_details
            ],
        )

    difficult_definition = (
        "Question IDs with at least two persisted attempts and observed accuracy below 50% or mean score below 5/10."
    )
    if not difficult_count:
        difficult_metric = _insufficient(
            difficult_definition,
            difficult_questions=0,
            questions_considered=questions_considered,
        )
    else:
        difficult_metric = _metric(
            READY,
            sample_size=difficult_count,
            definition=difficult_definition,
            difficult_questions=difficult_count,
            questions=[
                {
                    "question_id": str(_row_value(row, "question_id")),
                    "attempts": _int_value(row, "attempts"),
                    "accuracy": _round(_row_value(row, "accuracy")),
                    "average_score": _round(_row_value(row, "average_score"), 2),
                }
                for row in question_details
            ],
        )

    repeated_definition = "Repeated server-persisted diagnosis codes on failed attempts; client labels are not treated as diagnoses."
    observed_codes = _int_value(misconception_summary, "observed_codes")
    if not repeated_count:
        repeated_metric = _insufficient(
            repeated_definition,
            repeated_misconceptions=0,
            observed_codes=observed_codes,
        )
    else:
        repeated_metric = _metric(
            READY,
            sample_size=_int_value(misconception_summary, "repeated_occurrences"),
            definition=repeated_definition,
            repeated_misconceptions=repeated_count,
            misconceptions=[
                {
                    "code": str(_row_value(row, "code")),
                    "occurrences": _int_value(row, "occurrences"),
                    "questions": _int_value(row, "questions"),
                }
                for row in misconception_details
            ],
        )

    repair_definition = "Repair effectiveness is measured only for explicit repair-linked persisted attempts with a before/after pair."
    if not repair_pairs:
        repair_metric = _insufficient(repair_definition, repair_pairs=0, improved_pairs=0, rate=None)
    else:
        improved_pairs = _int_value(repair_summary, "improved_pairs")
        repair_metric = _metric(
            READY,
            sample_size=repair_pairs,
            definition=repair_definition,
            repair_pairs=repair_pairs,
            improved_pairs=improved_pairs,
            rate=_round(improved_pairs / repair_pairs),
            repairs=[
                {
                    "repair_id": str(_row_value(row, "repair_id")),
                    "attempts": _int_value(row, "attempts"),
                    "before_score": _row_value(row, "before_score"),
                    "after_score": _row_value(row, "after_score"),
                    "delta": _round(_row_value(row, "delta"), 2),
                    "improved": bool(_row_value(row, "improved")),
                }
                for row in repair_details
            ],
        )

    compiler_definition = "Compiler failures are persisted CodingSubmission error states or explicit execution errors; wrong answers are not compiler failures."
    if not submissions:
        compiler_metric = _insufficient(compiler_definition, submissions=0, failures=0, rate=None)
    else:
        compiler_metric = _metric(
            READY,
            sample_size=submissions,
            definition=compiler_definition,
            submissions=submissions,
            failures=failures,
            rate=_round(failures / submissions),
        )

    latency_metric: dict[str, Any]
    offline_metric: dict[str, Any]
    if not consent_granted:
        latency_metric = _project_latency([])
        offline_metric = _project_offline_sync([])
    else:
        latency = await _execute_one(
            session,
            _latency_summary_statement(user_id, cutoff=cutoff, current=current),
        )
        latency_samples = _int_value(latency, "samples")
        latency_definition = "Latency samples from consented persisted analytics_events with latency_ms; not inferred from request timing."
        if latency_samples < MIN_LATENCY_SAMPLES:
            latency_metric = _insufficient(
                latency_definition,
                sample_size=latency_samples,
                reason="Latency requires consented persisted telemetry with at least two valid samples.",
                average_ms=None,
                median_ms=None,
            )
        else:
            latency_metric = _metric(
                READY,
                sample_size=latency_samples,
                definition=latency_definition,
                average_ms=_round(_row_value(latency, "average_ms"), 2),
                median_ms=_round(_row_value(latency, "median_ms"), 2),
            )
        sync_rows = await _execute_many(
            session,
            _sync_breakdown_statement(user_id, cutoff=cutoff, current=current),
        )
        sync_definition = "Counts of consented persisted sync observations. The server cannot observe events still pending only in a browser queue."
        observed_events = sum(_int_value(row, "observed_events") for row in sync_rows)
        if not observed_events:
            offline_metric = _insufficient(
                sync_definition,
                observed_events=0,
                pending_is_local_only=True,
                reason="No consented persisted sync-state observations are available.",
            )
        else:
            last_observed = max(
                (_row_value(row, "last_observed_at") for row in sync_rows),
                default=None,
            )
            offline_metric = _metric(
                READY,
                sample_size=observed_events,
                definition=sync_definition,
                observed_events=observed_events,
                by_status={
                    str(_row_value(row, "status")): _int_value(row, "observed_events")
                    for row in sync_rows
                },
                last_observed_at=_timestamp_iso(last_observed),
                pending_is_local_only=True,
            )

    versioned = _int_value(summary, "versioned_attempts")
    server_graded = _int_value(summary, "server_graded_attempts")
    source_tagged = _int_value(summary, "source_tagged_attempts")
    unknown = max(n - _int_value(summary, "quality_observed"), 0)
    quality_definition = "Observed quality metadata attached to persisted attempts; this is not a content promotion or trust decision."
    if not n or versioned + server_graded + source_tagged == 0:
        quality_metric = _insufficient(
            quality_definition,
            sample_size=n,
            versioned_attempts=versioned,
            server_graded_attempts=server_graded,
            source_tagged_attempts=source_tagged,
            unknown_attempts=unknown,
            reason="Persisted attempts do not contain enough quality metadata to report coverage.",
        )
    else:
        quality_metric = _metric(
            READY,
            sample_size=n,
            definition=quality_definition,
            versioned_attempts=versioned,
            server_graded_attempts=server_graded,
            source_tagged_attempts=source_tagged,
            unknown_attempts=unknown,
            quality_is_observational=True,
        )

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
            "attempts": attempts_metric,
            "accuracy": accuracy_metric,
            "pace": pace_metric,
            "retention": retention_metric,
            "skill_improvement": skill_metric,
            "difficult_questions": difficult_metric,
            "repeated_misconceptions": repeated_metric,
            "repair_effectiveness": repair_metric,
            "compiler_failures": compiler_metric,
            "latency": latency_metric,
            "offline_sync": offline_metric,
            "content_quality": quality_metric,
        },
    }


async def get_question_analytics(
    session: AsyncSession,
    user_id: str | UUID,
    *,
    now: datetime | None = None,
    window_days: int = 30,
    consent_granted: bool = True,
    detail_page: int = 1,
    detail_page_size: int = _MAX_DETAIL_PAGE_SIZE,
) -> dict[str, Any]:
    """Read one student's projection with SQL aggregation and bounded details."""
    if type(window_days) is not int or not 1 <= window_days <= 365:
        raise ValueError("window_days must be an integer from 1 to 365")
    uid = user_id if isinstance(user_id, UUID) else UUID(str(user_id))
    current = _utc(now) or datetime.now(timezone.utc)
    cutoff = current - timedelta(days=window_days)
    projection = await _get_sql_question_analytics(
        session,
        uid,
        current=current,
        cutoff=cutoff,
        window_days=window_days,
        subject="student",
        consent_granted=consent_granted,
        detail_page=detail_page,
        detail_page_size=detail_page_size,
    )
    projection["user_id"] = str(uid)
    return projection


async def get_founder_question_analytics(
    session: AsyncSession,
    *,
    now: datetime | None = None,
    window_days: int = 30,
    consent_granted: bool = True,
    detail_page: int = 1,
    detail_page_size: int = _MAX_DETAIL_PAGE_SIZE,
) -> dict[str, Any]:
    """Read a privacy-bounded SQL aggregate for an authorized founder/admin."""
    if type(window_days) is not int or not 1 <= window_days <= 365:
        raise ValueError("window_days must be an integer from 1 to 365")
    _pagination(detail_page, detail_page_size)
    current = _utc(now) or datetime.now(timezone.utc)
    cutoff = current - timedelta(days=window_days)
    distinct_row = await _execute_one(
        session,
        _distinct_students_statement(cutoff=cutoff, current=current),
    )
    distinct_students = _int_value(distinct_row, "distinct_students")
    if distinct_students < MIN_FOUNDER_USERS:
        projection = project_question_analytics(
            [], now=current, window_days=window_days, subject="founder", consent_granted=consent_granted
        )
        projection["privacy"].update(
            {
                "minimum_distinct_students": MIN_FOUNDER_USERS,
                "distinct_students_observed": distinct_students,
                "cohort_suppressed": True,
            }
        )
        projection["metrics"]["attempts"]["reason"] = (
            f"Founder aggregate is suppressed until {MIN_FOUNDER_USERS} distinct students are present."
        )
        return projection
    projection = await _get_sql_question_analytics(
        session,
        None,
        current=current,
        cutoff=cutoff,
        window_days=window_days,
        subject="founder",
        consent_granted=consent_granted,
        detail_page=detail_page,
        detail_page_size=detail_page_size,
    )
    projection["privacy"].update(
        {
            "minimum_distinct_students": MIN_FOUNDER_USERS,
            "distinct_students_observed": distinct_students,
            "cohort_suppressed": False,
        }
    )
    return projection
