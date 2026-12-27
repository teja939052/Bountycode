"""Question-to-mastery orchestration over persisted learning evidence.

This module is deliberately a coordinator, not another grader or mastery
engine.  It reads an already persisted :class:`LearningAttempt`, derives
deterministic signals from the server-owned failure fields, delegates repair
plan construction/mission reuse to the existing services, and exposes the
server-owned retest gate.

No client-supplied diagnosis is trusted as truth, no question content is
written to PostgreSQL, and this service never writes rewards or mastery.
"""
from __future__ import annotations

from dataclasses import asdict
from datetime import datetime
from typing import Any, Awaitable, Callable, Iterable, Optional
from uuid import UUID

from app.models.learning_event import ALL_DIAGNOSIS_CODES
from app.repositories.learning import (
    LearnerSkillStateRepository,
    LearningAttemptRepository,
    LearningEvidenceRepository,
    RepairMissionRepository,
    ReviewCardRepository,
    SkillRepository,
)
from app.services.diagnosis import (
    build_repair_plan,
    diagnose_question_failure,
)
from app.services.misconception_intelligence import (
    build_repair_plan as build_misconception_repair_plan,
    diagnose_misconceptions,
)


RepairCreator = Callable[..., Awaitable[Any]]
QuestionSelector = Callable[..., Awaitable[Any]]


def _as_uuid(value: Any) -> Optional[UUID]:
    if isinstance(value, UUID):
        return value
    try:
        return UUID(str(value)) if value else None
    except (TypeError, ValueError, AttributeError):
        return None


def _string(value: Any) -> Optional[str]:
    if value is None:
        return None
    value = str(value).strip()
    return value or None


def _mapping(value: Any) -> dict:
    return dict(value) if isinstance(value, dict) else {}


def _first(mapping_values: Iterable[dict], *keys: str, default: Any = None) -> Any:
    for mapping in mapping_values:
        for key in keys:
            if key in mapping and mapping[key] is not None:
                return mapping[key]
    return default


def _valid_codes(values: Any) -> list[str]:
    if not isinstance(values, (list, tuple, set)):
        return []
    return [str(value) for value in values if str(value) in ALL_DIAGNOSIS_CODES]


def _merge_codes(*groups: Iterable[str]) -> list[str]:
    merged: list[str] = []
    for group in groups:
        for code in group:
            if code in ALL_DIAGNOSIS_CODES and code not in merged:
                merged.append(code)
    return merged[:4]


def _subject_for(skill_name: Optional[str], question: dict, q_type: Optional[str]) -> Optional[str]:
    explicit = _string(question.get("subject"))
    if explicit:
        return explicit.lower()

    label = (skill_name or "").lower()
    if label.startswith("aptitude."):
        return "aptitude"
    if label.startswith("dsa."):
        return "dsa"
    if label.startswith("sql."):
        return "sql"
    if label.startswith("ct.") or "computational_thinking" in label:
        return "computational_thinking"
    if q_type and (q_type == "coding" or "code" in q_type):
        return "programming"
    return None


def _question_type(question: dict, metadata: dict, skill_name: Optional[str]) -> Optional[str]:
    value = _first((metadata, question), "q_type", "question_type", "type", "format")
    if value is not None:
        return str(value).strip().lower() or None
    if skill_name and any(token in skill_name.lower() for token in ("code", "program", "dsa")):
        return "coding"
    return None


def _iso(value: Any) -> Optional[str]:
    if isinstance(value, datetime):
        return value.isoformat()
    return _string(value)


_VISUAL_INPUT_ORDER = {
    "dsa.sliding_window": ("array", "k"),
    "dsa.two_pointers": ("array", "target"),
    "dsa.binary_search": ("array", "target"),
    "dsa.bubble_sort": ("array",),
    "dsa.prefix_sum": ("array", "left", "right"),
    "dsa.hashing": ("array", "target"),
    "dsa.monotonic_stack": ("array",),
    "dsa.kadane": ("array",),
    "dsa.selection_sort": ("array",),
    "dsa.merge_sort": ("array",),
    "dsa.quick_sort": ("array",),
    "ct.iteration": ("array",),
    "programming.loops": ("limit", "inclusive"),
    "pseudocode.loops": ("outer", "inner", "increment"),
    "aptitude.percentages": ("base", "up", "down"),
    "aptitude.ratio": ("first_ratio", "second_ratio", "value_per_part"),
    "aptitude.percent_of": ("base", "percent"),
    "aptitude.ratio_larger_share": ("first_ratio", "second_ratio", "total"),
    "aptitude.average_of": ("array",),
    "aptitude.distance": ("speed", "hours"),
}

# These labels are written by server-owned compiler/assessment boundaries.
# They are deliberately narrower than generic ``error``/``failed`` text:
# syntax errors, runtime errors and student timeouts remain diagnosable
# learning evidence, while judge/network/content failures do not reduce skill.
_INFRASTRUCTURE_FAILURE_LABELS = frozenset({
    "compiler_unavailable",
    "executor_unavailable",
    "grader_unavailable",
    "judge_unavailable",
    "network_error",
    "service_unavailable",
    "upstream_timeout",
    "rate_limited",
    "offline",
    "api_error",
})
_CONTENT_FAILURE_LABELS = frozenset({
    "broken_question",
    "invalid_question",
    "invalid_test_case",
    "ambiguous_question",
    "missing_expected_output",
    "content_contract_invalid",
})


def _failure_exclusion(metadata: dict, evidence_data: dict, fields: dict) -> tuple[str, str] | None:
    """Classify persisted non-student failures before diagnosis or repair.

    Only server-owned classifications are trusted.  Free-form error messages
    are never enough to label a student failure as infrastructure or content.
    """

    if metadata.get("infrastructure_failure") is True or evidence_data.get("infrastructure_failure") is True:
        return "infrastructure_failure", "Compiler, network, or grading infrastructure failed; no student mistake was recorded."
    if metadata.get("grading_valid") is False or evidence_data.get("grading_valid") is False:
        return "invalid_grading_evidence", "The grader did not produce valid authoritative evidence; mastery is unchanged."
    if metadata.get("question_valid") is False or evidence_data.get("question_valid") is False:
        return "question_content_invalid", "The released question or its test contract is invalid; no student mistake was recorded."

    labels = []
    for value in (
        metadata.get("failure_category"),
        evidence_data.get("failure_category"),
        metadata.get("error_type"),
        evidence_data.get("error_type"),
        fields.get("error_type"),
    ):
        normalized = _string(value)
        if normalized:
            labels.append(normalized.lower().replace("-", "_").replace(" ", "_"))
    if any(label in _INFRASTRUCTURE_FAILURE_LABELS for label in labels):
        return "infrastructure_failure", "Compiler, network, or grading infrastructure failed; no student mistake was recorded."
    if any(label in _CONTENT_FAILURE_LABELS for label in labels):
        return "question_content_invalid", "The released question or its test contract is invalid; no student mistake was recorded."
    return None


def _visualization_spec(question: dict) -> tuple[Any, Optional[str]]:
    """Resolve an engine from an explicit released-question tag only.

    Question text, diagnosis prose, and broad topics are intentionally not
    used here.  A visualization is safe only when the released content names a
    canonical pattern that the deterministic visualization service recognizes.
    """

    from app.services.question_visualization import VisualizationError, resolve_engine

    candidates = (
        question.get("visualization_pattern"),
        question.get("pattern"),
        question.get("skill_id"),
    )
    saw_candidate = False
    for candidate in candidates:
        value = _string(candidate)
        if not value:
            continue
        saw_candidate = True
        try:
            return resolve_engine(None, value), None
        except VisualizationError:
            continue
    if saw_candidate:
        return None, "The released question has no registered deterministic visualization engine."
    return None, "The released question has no explicit deterministic visualization pattern."


def _visualization_input(raw: Any, spec: Any) -> Optional[dict[str, Any]]:
    """Project one structured released example into the engine's input DTO.

    Stringified inputs, solution text, hidden cases, and engine defaults are
    rejected.  This keeps the request bound to values that were actually
    published with the question.
    """

    order = _VISUAL_INPUT_ORDER.get(spec.canonical_topic)
    if order is None:
        return None
    if isinstance(raw, dict):
        values = {key: raw[key] for key in order if key in raw}
        if set(values) != set(order):
            return None
    elif isinstance(raw, list) and len(raw) == len(order):
        values = dict(zip(order, raw))
    else:
        return None

    for key, value in values.items():
        if key == "array":
            min_length = 2 if spec.adapter == "learning_studio_patterns" else 1
            max_length = 10 if spec.adapter == "learning_studio_patterns" else 32
            if (
                not isinstance(value, list)
                or not min_length <= len(value) <= max_length
                or any(type(item) is not int for item in value)
            ):
                return None
            if spec.adapter == "learning_studio_patterns" and any(
                item < -30 or item > 30 for item in value
            ):
                return None
        elif key == "inclusive":
            if type(value) is not bool:
                return None
        elif key == "percent":
            if type(value) is not int or not 0 <= value <= 100:
                return None
        elif key == "total":
            if type(value) is not int or not 1 <= value <= 1_000_000:
                return None
        elif key == "speed":
            if type(value) is not int or not 0 <= value <= 1_000:
                return None
        elif key == "hours":
            if type(value) is not int or not 0 <= value <= 100:
                return None
        elif type(value) is not int:
            return None

    if "target" in values and not -100_000 <= values["target"] <= 100_000:
        return None
    if "k" in values and not 1 <= values["k"] <= len(values["array"]):
        return None
    if "left" in values and not 0 <= values["left"] < len(values["array"]):
        return None
    if "right" in values and not 0 <= values["right"] < len(values["array"]):
        return None
    if "left" in values and "right" in values and values["right"] < values["left"]:
        return None
    if "limit" in values and not 0 <= values["limit"] <= 50:
        return None
    if "base" in values and not 1 <= values["base"] <= 1_000_000:
        return None
    for key in ("up", "down"):
        if key in values and not 0 <= values[key] <= 100:
            return None
    for key in ("first_ratio", "second_ratio", "value_per_part"):
        if key in values and not 1 <= values[key] <= (12 if key != "value_per_part" else 100):
            return None
    for key in ("outer", "inner"):
        if key in values and not 1 <= values[key] <= 8:
            return None
    if "increment" in values and not 1 <= values["increment"] <= 5:
        return None
    return values


def _released_visual_input(question: dict, spec: Any) -> tuple[Optional[dict[str, Any]], Optional[str]]:
    explicit = question.get("visualization_input")
    if explicit is not None:
        projected = _visualization_input(explicit, spec)
        if projected is not None:
            return projected, "released_question.visualization_input"
        return None, "The released visualization input is not valid for its deterministic engine."

    examples = question.get("examples")
    if isinstance(examples, list):
        for index, example in enumerate(examples):
            if not isinstance(example, dict) or "input" not in example:
                continue
            projected = _visualization_input(example["input"], spec)
            if projected is not None:
                return projected, f"released_question.examples[{index}]"

    visible_cases = question.get("test_cases")
    if isinstance(visible_cases, list):
        for index, case in enumerate(visible_cases):
            if not isinstance(case, dict) or case.get("hidden") is True or "input" not in case:
                continue
            projected = _visualization_input(case["input"], spec)
            if projected is not None:
                return projected, f"released_question.test_cases[{index}]"

    return None, "The released question has no structured visible input for this engine."


def _visualization_context(
    attempt_id: str,
    question_id: str,
    question: dict,
    failure_fields: dict,
    diagnosis_codes: Iterable[str] = (),
    misconceptions: Iterable[dict] = (),
) -> dict[str, Any]:
    observed_failure = {
        key: failure_fields[key]
        for key in (
            "score",
            "passed",
            "passed_count",
            "total",
            "all_passed",
            "error_type",
            "time_spent_seconds",
        )
        if failure_fields.get(key) is not None
    }
    observed_misconceptions = []
    for item in misconceptions:
        if not isinstance(item, dict):
            continue
        safe = {
            key: item[key]
            for key in ("misconception_id", "code", "name")
            if item.get(key) is not None
        }
        if safe:
            observed_misconceptions.append(safe)
    return {
        "attempt_id": attempt_id,
        "question_id": question_id,
        "content_version": _string(question.get("version")),
        "diagnosis_codes": list(diagnosis_codes),
        "misconceptions": observed_misconceptions,
        "observed_failure": observed_failure,
    }


def _visualization_projection(
    attempt_id: str,
    question_id: str,
    question: dict,
    failure_fields: dict,
    diagnosis_codes: Iterable[str] = (),
    misconceptions: Iterable[dict] = (),
) -> dict[str, Any]:
    context = _visualization_context(
        attempt_id, question_id, question, failure_fields, diagnosis_codes, misconceptions
    )
    if not question or _string(question.get("id")) not in {None, question_id}:
        return {
            "status": "unavailable",
            "question_id": question_id,
            "request": None,
            "context": context,
            "reason": "The trusted released question is unavailable or no longer matches this attempt.",
        }
    if not _string(question.get("version")):
        return {
            "status": "unavailable",
            "question_id": question_id,
            "request": None,
            "context": context,
            "reason": "The trusted released question has no content version binding.",
        }

    spec, reason = _visualization_spec(question)
    if spec is None:
        return {
            "status": "unsupported",
            "question_id": question_id,
            "content_version": question["version"],
            "request": None,
            "context": context,
            "reason": reason,
        }
    input_data, source = _released_visual_input(question, spec)
    if input_data is None or source is None:
        return {
            "status": "unsupported",
            "question_id": question_id,
            "content_version": question["version"],
            "request": None,
            "context": context,
            "reason": reason or "The released question has no structured visible input for this engine.",
        }
    request = {
        "topic": spec.canonical_topic,
        "pattern": spec.canonical_topic,
        "input_data": input_data,
        "speed": 1.0,
        "playback": {"mode": "manual", "start_step": 0, "loop": False},
    }
    return {
        "status": "available",
        "question_id": question_id,
        "content_version": question["version"],
        "binding": {"question_id": question_id, "content_version": question["version"], "input_source": source},
        "request": request,
        "context": context,
        "reason": "Bound to the released question input and observed failure context.",
    }


class QuestionIntelligenceService:
    """Read an incorrect attempt and coordinate its canonical repair loop.

    Repository and engine arguments are injectable so the behavioral contract
    can be tested with in-memory repositories without a live database.  The
    route uses the real PostgreSQL repositories and existing repair/question
    selection services by default.
    """

    def __init__(
        self,
        session: Any,
        *,
        attempt_repo: Any = None,
        evidence_repo: Any = None,
        skill_repo: Any = None,
        mission_repo: Any = None,
        review_card_repo: Any = None,
        skill_state_repo: Any = None,
        repair_creator: Optional[RepairCreator] = None,
        question_selector: Optional[QuestionSelector] = None,
        question_getter: Optional[Callable[..., Awaitable[Optional[dict]]]] = None,
    ) -> None:
        self.session = session
        self.attempt_repo = attempt_repo or LearningAttemptRepository(session)
        self.evidence_repo = evidence_repo or LearningEvidenceRepository(session)
        self.skill_repo = skill_repo or SkillRepository(session)
        self.mission_repo = mission_repo or RepairMissionRepository(session)
        self.review_card_repo = review_card_repo or ReviewCardRepository(session)
        self.skill_state_repo = skill_state_repo or LearnerSkillStateRepository(session)
        self.repair_creator = repair_creator
        self.question_selector = question_selector
        self.question_getter = question_getter

    async def analyze_incorrect_attempt(self, user_id: str | UUID, attempt_id: str | UUID) -> dict:
        """Return a deterministic diagnosis/repair/retest projection.

        The operation is idempotent: it only reads the attempt/evidence and
        reuses the existing open repair mission for the skill.  When a mission
        is absent, the existing ``repair_service.create_repair_mission``
        function is called; that function is itself an idempotent reuse/create
        boundary.  No reward or mastery writer is called here.
        """
        uid = _as_uuid(user_id)
        aid = _as_uuid(attempt_id)
        if uid is None or aid is None:
            return self._invalid_evidence(str(user_id), str(attempt_id), "invalid_identity")

        attempt = await self.attempt_repo.get_by_id(aid)
        if attempt is None or _as_uuid(getattr(attempt, "user_id", None)) != uid:
            return self._not_found(str(uid), str(aid))

        if getattr(attempt, "passed", None) is True:
            return {
                "user_id": str(uid),
                "attempt_id": str(aid),
                "status": "not_incorrect",
                "reason": "Question intelligence only accepts incorrect attempts.",
                "diagnosis": {"status": "not_applicable", "codes": [], "misconceptions": []},
                "repair": {"status": "not_created", "mission_id": None, "plan": None},
                "retest": {"required": False, "status": "not_required"},
                "mastery": {"advance_allowed": True, "gate": "not_applicable"},
            }

        evidence_rows = await self.evidence_repo.get_by_attempt(aid)
        evidence = evidence_rows[0] if evidence_rows else None
        metadata = _mapping(getattr(attempt, "attempt_metadata", None))
        evidence_data = _mapping(getattr(evidence, "evidence_data", None))
        source_data = (metadata, evidence_data)

        failure_fields = {
            "score": getattr(attempt, "score", None),
            "passed": getattr(attempt, "passed", None),
            "time_spent_seconds": _first(source_data, "time_spent_seconds", "time_spent", default=None),
            "hints_used": _first(source_data, "hints_used", "hint_count", default=None),
            "attempt_number": _first(source_data, "attempt_number", default=getattr(attempt, "attempt_number", None)),
            "error_message": _first(source_data, "error_message", "failure_reason", "error", default=None),
            "error_type": _first(source_data, "error_type", "failure_type", default=None),
            "passed_count": _first(source_data, "passed_count", default=None),
            "total": _first(source_data, "total", "total_cases", "total_count", default=None),
            "all_passed": _first(source_data, "all_passed", default=None),
            "failure_category": _first(source_data, "failure_category", "failure_classification", default=None),
            "grading_valid": _first(source_data, "grading_valid", default=None),
            "question_valid": _first(source_data, "question_valid", default=None),
        }

        question = await self._question_for_attempt(attempt, metadata)
        skill = await self._skill_for_attempt(attempt)
        skill_name = _string(getattr(skill, "name", None)) or _string(getattr(attempt, "skill_id", None))
        q_type = _question_type(question, metadata, skill_name)
        subject = _subject_for(skill_name, question, q_type)
        question_id = _string(getattr(attempt, "question_id", None)) or ""
        visualization = _visualization_projection(
            str(aid), question_id, question, failure_fields
        )

        excluded_failure = _failure_exclusion(metadata, evidence_data, failure_fields)
        if excluded_failure is not None:
            classification, exclusion_reason = excluded_failure
            return self._insufficient(
                str(uid),
                str(aid),
                reason=classification,
                failure_fields=failure_fields,
                subject=subject,
                evidence_type=_string(getattr(attempt, "evidence_type", None)),
                visualization=visualization,
                failure_classification=classification,
                exclusion_reason=exclusion_reason,
            )

        insufficient_reason = self._evidence_problem(attempt, evidence, metadata, failure_fields, skill)
        if insufficient_reason is not None:
            return self._insufficient(
                str(uid),
                str(aid),
                reason=insufficient_reason,
                failure_fields=failure_fields,
                subject=subject,
                evidence_type=_string(getattr(attempt, "evidence_type", None)),
                visualization=visualization,
            )

        score = float(getattr(attempt, "score", 0) or 0)
        time_spent = self._nonnegative_int(failure_fields["time_spent_seconds"])
        hints_used = self._nonnegative_int(failure_fields["hints_used"])
        diagnostic_metadata = {
            "all_passed": failure_fields["all_passed"] is True,
            "passed_count": self._int_or_zero(failure_fields["passed_count"]),
            "total": self._int_or_zero(failure_fields["total"]),
            "time_pressure": failure_fields["error_type"] in {"timeout", "time_limit", "timed_out"},
            "time_spent": time_spent,
            "hints_used": hints_used,
        }
        diagnosis = diagnose_question_failure(
            score,
            _string(_first(source_data, "answer_text", "answer", default="")) or "",
            q_type or "unknown",
            {},
            metadata=diagnostic_metadata,
        )
        computed_codes = _valid_codes(diagnosis.get("codes"))
        # Older canonical attempts persist server-derived codes.  They are
        # retained as corroborating evidence, but invalid/client-shaped labels
        # never enter the orchestration.
        recorded_codes = _merge_codes(
            _valid_codes(metadata.get("diagnosis_codes")),
            _valid_codes(evidence_data.get("diagnosis_codes")),
        )
        codes = _merge_codes(computed_codes, recorded_codes)

        activity_context = {
            "error_message": _string(failure_fields["error_message"]) or "",
            "error_type": _string(failure_fields["error_type"]),
            "score": score,
            "passed": False,
            "hints_used": hints_used,
            "time_spent_seconds": time_spent,
        }
        misconception_matches = (
            diagnose_misconceptions(codes, activity_context, subject)
            if subject else []
        )
        visualization = _visualization_projection(
            str(aid), question_id, question, failure_fields, codes, misconception_matches
        )
        plan = build_repair_plan(
            diagnosis_codes=codes,
            score=score,
            time_spent_seconds=time_spent,
            hints_used=hints_used,
            skill_id=skill_name,
        )
        if misconception_matches:
            primary = misconception_matches[0]
            steps = build_misconception_repair_plan(
                primary,
                {
                    "attempt_id": str(aid),
                    "skill_id": skill_name,
                    "diagnosis_codes": codes,
                    "observed_failure": failure_fields,
                },
            )
            plan["misconception"] = primary
            plan["steps"] = [asdict(step) for step in steps]

        mission = await self._ensure_mission(uid, attempt, evidence, skill, skill_name)
        mission_id = self._mission_id(mission)
        retest = await self._retest_projection(uid, mission_id, skill_name)
        mastery = await self._mastery_projection(uid, skill, retest)
        srs = await self._srs_projection(uid, skill, skill_name)

        return {
            "user_id": str(uid),
            "attempt_id": str(aid),
            "status": "repair_pending",
            "evidence": {
                "quality": "trusted_independent_failure",
                "server_graded": True,
                "trust_status": "TRUSTED",
                "evidence_type": "independent",
                "failure_fields": failure_fields,
            },
            "diagnosis": {
                "status": "observed",
                "source": "deterministic_failure_fields",
                "subject": subject or "unknown",
                "question_type": q_type or "unknown",
                "codes": codes,
                "computed_codes": computed_codes,
                "recorded_codes": recorded_codes,
                "reason": diagnosis.get("reason"),
                "misconceptions": misconception_matches,
            },
            "visualization": visualization,
            "repair": {
                "status": "open" if mission_id else "plan_ready",
                "mission_id": mission_id,
                "plan": plan,
                "engine": "diagnosis + repair_service",
            },
            "retest": retest,
            "mastery": mastery,
            "srs": srs,
        }

    async def _question_for_attempt(self, attempt: Any, metadata: dict) -> dict:
        if self.question_getter is None:
            from app.services.question_store import get_grading_question

            getter = get_grading_question
        else:
            getter = self.question_getter
        question_id = _string(getattr(attempt, "question_id", None))
        if not question_id:
            return {}
        version = _string(metadata.get("content_version"))
        try:
            result = await getter(
                question_id,
                session=self.session,
                version=version,
                allow_reserved=True,
            )
        except TypeError:
            # Small fake getters used by behavior tests may only accept the
            # question identity; production always takes the guarded path.
            result = await getter(question_id)
        except Exception:
            # A revoked/missing release does not erase persisted failure
            # evidence.  It simply leaves question-specific signals unknown.
            return {}
        return result if isinstance(result, dict) else {}

    async def _skill_for_attempt(self, attempt: Any) -> Any:
        value = getattr(attempt, "skill_id", None)
        skill_uuid = _as_uuid(value)
        if skill_uuid is not None:
            skill = await self.skill_repo.get_by_id(skill_uuid)
            if skill is not None:
                return skill
        if value is not None and hasattr(self.skill_repo, "get_by_name"):
            return await self.skill_repo.get_by_name(str(value))
        return None

    @staticmethod
    def _evidence_problem(
        attempt: Any,
        evidence: Any,
        metadata: dict,
        fields: dict,
        skill: Any,
    ) -> Optional[str]:
        if getattr(attempt, "passed", None) is not False:
            return "attempt_outcome_is_not_a_confirmed_failure"
        if evidence is None:
            return "learning_evidence_not_persisted"
        if _string(getattr(attempt, "evidence_type", None)) != "independent":
            return "failure_is_not_independent_evidence"
        if metadata.get("server_graded") is not True:
            return "server_grading_provenance_is_unknown"
        if metadata.get("trust_status") != "TRUSTED":
            return "question_release_is_not_trusted"
        if skill is None:
            return "canonical_skill_is_unknown"
        if fields["hints_used"] is not None and (
            not isinstance(fields["hints_used"], int) or fields["hints_used"] < 0
        ):
            return "hint_evidence_is_invalid"
        if fields["attempt_number"] is not None and (
            not isinstance(fields["attempt_number"], int) or fields["attempt_number"] < 1
        ):
            return "attempt_number_is_invalid"
        try:
            if float(getattr(attempt, "score", 0) or 0) >= 7:
                return "score_and_passed_fields_conflict"
        except (TypeError, ValueError):
            return "score_is_unknown"
        if fields["hints_used"] not in (None, 0):
            return "independent_attempt_contains_hint_evidence"
        if fields["attempt_number"] not in (None, 1):
            return "independent_attempt_number_is_not_fresh"
        return None

    async def _ensure_mission(
        self,
        uid: UUID,
        attempt: Any,
        evidence: Any,
        skill: Any,
        skill_name: Optional[str],
    ) -> Any:
        metadata = _mapping(getattr(attempt, "attempt_metadata", None))
        evidence_data = _mapping(getattr(evidence, "evidence_data", None))
        referenced_id = _first((metadata, evidence_data), "repair_mission_id", "repair_id")
        if referenced_id:
            mission = await self._owned_mission(_as_uuid(referenced_id), uid, skill)
            if mission is not None:
                return mission

        skill_uuid = _as_uuid(getattr(skill, "id", None))
        if skill_uuid is not None and hasattr(self.mission_repo, "get_open_by_user_and_skill"):
            existing = await self.mission_repo.get_open_by_user_and_skill(uid, skill_uuid)
            if existing is not None:
                return existing

        if not skill_name:
            return None
        creator = self.repair_creator
        if creator is None:
            from app.services.repair_service import create_repair_mission

            creator = create_repair_mission
        try:
            return await creator(str(uid), [skill_name], source="question_intelligence")
        except Exception:
            # The diagnosis/plan remains useful if mission persistence is
            # temporarily unavailable.  Do not fabricate a mission ID.
            return None

    async def _owned_mission(self, mission_id: Optional[UUID], uid: UUID, skill: Any) -> Any:
        if mission_id is None or not hasattr(self.mission_repo, "get_by_id"):
            return None
        mission = await self.mission_repo.get_by_id(mission_id)
        if mission is None:
            return None
        if _as_uuid(getattr(mission, "user_id", None)) != uid:
            return None
        skill_id = _as_uuid(getattr(skill, "id", None))
        if skill_id is not None and _as_uuid(getattr(mission, "skill_id", None)) != skill_id:
            return None
        if _string(getattr(mission, "status", None)) not in {"open", "in_progress"}:
            return None
        return mission

    @staticmethod
    def _mission_id(mission: Any) -> Optional[str]:
        if mission is None:
            return None
        value = getattr(mission, "id", None)
        if value is None and isinstance(mission, dict):
            value = mission.get("mission_id") or mission.get("id")
        return _string(value)

    async def _retest_projection(self, uid: UUID, mission_id: Optional[str], skill_name: Optional[str]) -> dict:
        result = {
            "required": True,
            "status": "blocked" if not mission_id else "unknown",
            "independent": True,
            "fresh_question": True,
            "hints_allowed": False,
            "selection_source": "released_assessment",
            "available": None,
            "start_endpoint": (
                f"/api/v1/repair/missions/{mission_id}/follow-up" if mission_id else None
            ),
            "gate": "mastery_requires_a_fresh_independent_retest",
        }
        if not mission_id:
            result["reason"] = "Open repair mission is required before a retest can start."
            return result
        if not skill_name:
            result["reason"] = "Canonical skill is unknown; retest selection is unavailable."
            return result
        selector = self.question_selector
        if selector is None:
            from app.services.released_assessment import catalog

            selector = catalog
        try:
            catalog_result = await selector(self.session, uid, skill_name)
            available = self._catalog_count(catalog_result)
            result["available"] = available
            result["status"] = "ready" if available > 0 else "blocked"
            result["reason"] = (
                "A fresh released assessment question is available."
                if available > 0
                else "No unused released assessment question is currently available for this skill."
            )
        except Exception:
            result["reason"] = "Retest availability could not be verified from the canonical selector."
        return result

    @staticmethod
    def _catalog_count(value: Any) -> int:
        if isinstance(value, dict):
            if isinstance(value.get("available"), int):
                return max(0, value["available"])
            return 1
        if not isinstance(value, list):
            return 0
        count = 0
        for row in value:
            if isinstance(row, dict) and isinstance(row.get("available"), int):
                count += max(0, row["available"])
            else:
                count += 1
        return count

    async def _mastery_projection(self, uid: UUID, skill: Any, retest: dict) -> dict:
        state = None
        skill_id = _as_uuid(getattr(skill, "id", None))
        if skill_id is not None and hasattr(self.skill_state_repo, "get_by_user_and_skill"):
            state = await self.skill_state_repo.get_by_user_and_skill(uid, skill_id)
        return {
            "advance_allowed": False,
            "gate": "independent_retest",
            "required_evidence_type": "independent",
            "fresh_question_required": True,
            "hints_allowed": False,
            "current_level": _string(getattr(state, "mastery_level", None)) if state else None,
            "current_score": getattr(state, "score", None) if state else None,
            "reason": "Mastery must not advance from this failure until the independent retest passes.",
            "retest_status": retest["status"],
        }

    async def _srs_projection(self, uid: UUID, skill: Any, skill_name: Optional[str]) -> dict:
        problem_id = _string(getattr(skill, "id", None)) or skill_name
        if not problem_id or not hasattr(self.review_card_repo, "get_by_user_and_problem"):
            return {"status": "unknown", "read_only": True, "card_id": None, "next_review": None}
        try:
            card = await self.review_card_repo.get_by_user_and_problem(uid, problem_id)
        except Exception:
            return {"status": "unknown", "read_only": True, "card_id": None, "next_review": None}
        if card is None:
            return {"status": "not_scheduled", "read_only": True, "card_id": None, "next_review": None}
        return {
            "status": "scheduled",
            "read_only": True,
            "card_id": _string(getattr(card, "id", None)),
            "next_review": _iso(getattr(card, "next_review", None)),
        }

    @staticmethod
    def _nonnegative_int(value: Any) -> int:
        try:
            return max(0, int(value or 0))
        except (TypeError, ValueError):
            return 0

    @staticmethod
    def _positive_int(value: Any, default: int = 1) -> int:
        try:
            value = int(value)
            return value if value > 0 else default
        except (TypeError, ValueError):
            return default

    @staticmethod
    def _int_or_zero(value: Any) -> int:
        try:
            return max(0, int(value or 0))
        except (TypeError, ValueError):
            return 0

    @staticmethod
    def _not_found(user_id: str, attempt_id: str) -> dict:
        return {
            "user_id": user_id,
            "attempt_id": attempt_id,
            "status": "not_found",
            "reason": "Attempt was not found for this user.",
        }

    @staticmethod
    def _invalid_evidence(user_id: str, attempt_id: str, reason: str) -> dict:
        return {
            "user_id": user_id,
            "attempt_id": attempt_id,
            "status": "insufficient_evidence",
            "reason": reason,
            "diagnosis": {"status": "unknown", "codes": [], "misconceptions": []},
            "repair": {"status": "not_created", "mission_id": None, "plan": None},
            "retest": {"required": True, "status": "blocked", "independent": True},
            "mastery": {"advance_allowed": False, "gate": "independent_retest"},
        }

    @staticmethod
    def _insufficient(
        user_id: str,
        attempt_id: str,
        *,
        reason: str,
        failure_fields: dict,
        subject: Optional[str],
        evidence_type: Optional[str],
        visualization: Optional[dict] = None,
        failure_classification: Optional[str] = None,
        exclusion_reason: Optional[str] = None,
    ) -> dict:
        evidence_projection = {
            "quality": "insufficient",
            "server_graded": None,
            "trust_status": None,
            "evidence_type": evidence_type,
            "failure_fields": failure_fields,
        }
        if failure_classification:
            evidence_projection["failure_classification"] = failure_classification
        return {
            "user_id": user_id,
            "attempt_id": attempt_id,
            "status": "insufficient_evidence",
            "reason": reason,
            "evidence": {
                **evidence_projection,
            },
            "diagnosis": {
                "status": "unknown",
                "source": "persisted_evidence_guard",
                "subject": subject or "unknown",
                "codes": [],
                "misconceptions": [],
                "reason": exclusion_reason or "No deterministic diagnosis was asserted because the persisted evidence is insufficient.",
            },
            "visualization": visualization or {
                "status": "unavailable",
                "request": None,
                "reason": "Visualization requires a trusted, independently diagnosed attempt.",
            },
            "repair": {"status": "not_created", "mission_id": None, "plan": None},
            "retest": {
                "required": True,
                "status": "blocked",
                "independent": True,
                "fresh_question": True,
                "hints_allowed": False,
                "gate": "mastery_requires_a_fresh_independent_retest",
            },
            "mastery": {
                "advance_allowed": False,
                "gate": "independent_retest",
                "reason": "Insufficient evidence cannot advance mastery.",
            },
            "srs": {"status": "unknown", "read_only": True},
        }


async def analyze_incorrect_attempt(session: Any, user_id: str | UUID, attempt_id: str | UUID) -> dict:
    """Convenience entry point used by the route and behavioral tests."""
    return await QuestionIntelligenceService(session).analyze_incorrect_attempt(user_id, attempt_id)
