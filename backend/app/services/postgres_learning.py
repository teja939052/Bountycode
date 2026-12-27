"""PostgreSQL-based Learning service — replaces Motor-based learning event persistence.

Mirrors study_engine.record_activity but uses SQLAlchemy async repositories.
All writes go through repositories; record_activity() owns the complete
activity transaction lifecycle. No Motor fallback.
"""

from datetime import datetime, timezone
from typing import Optional, Dict, Any, List
from uuid import UUID, uuid4
import hashlib
import json
import logging
import math

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import update, select, insert

from app.database import AsyncSession
from app.repositories.learning import (
    LearningAttemptRepository,
    LearningEvidenceRepository,
    LearnerSkillStateRepository,
    ReviewCardRepository,
    RepairMissionRepository,
    RemediationAttemptRepository,
    SkillRepository,
    MasterySnapshotRepository,
)
from app.repositories.gamification import (
    GamificationProfileRepository,
    XPEventLedgerRepository,
)
from app.repositories.identity import UserRepository
from app.models.learning import (
    LearningAttempt,
    LearningEvidence,
    LearnerSkillState,
    ReviewCard,
    RepairMission,
    RemediationAttempt,
    QuestionEncounter,
    BKTObservation,
)
from app.models.identity import User
from app.services.postgres_gamification import PostgresGamificationService

logger = logging.getLogger(__name__)


def _canonical_json(payload: Dict[str, Any]) -> str:
    """Canonical JSON serialization for idempotency fingerprinting.

    RFC 8785-compatible: sorted keys, no whitespace, UTF-8, numbers as-is.
    """
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _normalize_payload_value(v: Any) -> Any:
    """Normalize values for canonical JSON fingerprinting.

    RFC 8785: -0.0 serializes as 0.0. Numbers like 1, 1.0, 1e0 are equivalent.
    """
    if isinstance(v, float):
        if v == 0.0:
            return 0.0  # -0.0 → 0.0
        return v
    if isinstance(v, dict):
        return {k: _normalize_payload_value(vv) for k, vv in v.items()}
    if isinstance(v, list):
        return [_normalize_payload_value(item) for item in v]
    return v


def _compute_fingerprint(payload: Dict[str, Any]) -> str:
    """SHA-256 fingerprint over the canonical serialized payload."""
    normalized = _normalize_payload_value(payload)
    canonical = _canonical_json(normalized)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class _DedupResult(Exception):
    """Internal signal to return a deduplicated result outside the transaction block.

    Raised inside `async with session.begin():` when a concurrent insert
    collides on the idempotency key with the same fingerprint. Caught outside
    the transaction block so the session is never asked to commit an already
    rolled-back transaction.
    """

    def __init__(self, result: Dict[str, Any]):
        super().__init__("deduplicated")
        self.result = result


class PostgresLearningService:
    """PostgreSQL-backed learning service.

    Provides the canonical learning event persistence flow:
      1. Idempotency check (by client idempotency_key + server fingerprint)
      2. Create learning attempt
      3. Create learning evidence
      4. Update learner skill state (mastery)
      5. Update SRS review card
      6. Open repair mission on failure
      7. Award XP via gamification (single writer, shared transaction)

    record_activity() owns the complete activity transaction lifecycle.
    All operations use the injected AsyncSession. No Motor fallback.
    """

    def __init__(self, session: AsyncSession):
        self.session = session
        self.attempt_repo = LearningAttemptRepository(session)
        self.evidence_repo = LearningEvidenceRepository(session)
        self.skill_state_repo = LearnerSkillStateRepository(session)
        self.review_card_repo = ReviewCardRepository(session)
        self.repair_repo = RepairMissionRepository(session)
        self.remediation_repo = RemediationAttemptRepository(session)
        self.skill_repo = SkillRepository(session)
        self.gamification_repo = GamificationProfileRepository(session)
        self.xp_ledger_repo = XPEventLedgerRepository(session)
        self.user_repo = UserRepository(session)

    # ================================================================================
    # RECORD ACTIVITY — canonical learning event persistence
    # ================================================================================

    async def record_activity(
        self,
        user_id: UUID,
        activity_type: str,
        score: float,
        activity_data: Dict[str, Any],
        award_reward: bool = True,
        session: Optional[AsyncSession] = None,
        encounter_id: Optional[UUID] = None,
        assessment_session_id: Optional[UUID] = None,
    ) -> Dict[str, Any]:
        """Record a learning activity with full fan-out.

        record_activity() owns the complete activity transaction lifecycle.
        All writes (attempt, evidence, learner-state, SRS, repair, reward)
        occur within a single database transaction. record_practice() shares
        this session and never commits independently.

        Args:
            user_id: PostgreSQL UUID of the user.
            activity_type: learn | review | practice | challenge | repair | retest | ...
            score: 0-10 pedagogical score (server-validated).
            activity_data: Activity context (skill_id, question_id,
                idempotency_key, submitted_answer, content_version,
                grading_version, language, etc.).
            award_reward: Whether to award XP/diamonds via gamification.
            session: Optional AsyncSession (defaults to self.session).
            encounter_id: Server-generated encounter ID for BKT tracking.

        Returns:
            Dict with recorded, activity_type, skill_id, passed, score,
            diamonds, mastery_before, mastery_after, diagnosis_codes,
            repair_id, event_id, fingerprint.

        Raises:
            HTTPException(409): If session already has an active transaction,
                or same idempotency_key with different fingerprint.
        """
        if session is None:
            session = self.session
        if session is not self.session:
            raise ValueError("Canonical activity must use the injected transaction")
        if isinstance(score, bool) or not isinstance(score, (int, float)) or not math.isfinite(score) or not 0 <= score <= 10:
            raise HTTPException(422, "Activity score must be between 0 and 10")
        supplied_session_id = assessment_session_id
        # Transaction ownership is managed by the get_session() dependency
        # (commit/rollback on exit). No pre-check here.

        # -- Extract and validate inputs (server-owned) --
        idempotency_key = activity_data.get("idempotency_key")
        skill_id_str = activity_data.get("skill_id")
        question_id = activity_data.get("question_id")
        content_version = activity_data.get("content_version", "unknown")
        grading_version = activity_data.get("grading_version", "unknown")
        language = activity_data.get("language", "python")
        submitted_answer = activity_data.get("submitted_answer", "")
        source = activity_data.get("source", "postgres_learning_engine")
        repair_mission_id = activity_data.get("repair_mission_id")
        role = activity_data.get("role")
        company = activity_data.get("company")
        hints_used = int(activity_data.get("hints_used", 0))
        attempt_number = int(activity_data.get("attempt_number", 1))
        time_spent = int(activity_data.get("time_spent_seconds", 0))

        if not isinstance(question_id, str) or not question_id.strip():
            raise HTTPException(422, "A concrete question identity is required")
        if hints_used < 0 or attempt_number < 1 or time_spent < 0:
            raise HTTPException(422, "Invalid activity metadata")
        if encounter_id is not None and supplied_session_id is None:
            raise HTTPException(422, "Encounter requires an assessment session")

        # -- Server-owned assessment session — never from client --
        # assessment_session_id is provided by the server-authorized session
        # lifecycle (route handler), never invented by the client.
        # If not provided, generate a new one for a fresh authorized session.
        if assessment_session_id is None:
            assessment_session_id = uuid4()

        # -- Server-side fingerprint (grading-relevant inputs only) --
        fingerprint_payload = {
            "user_id": str(user_id),
            "question_id": question_id,
            "activity_type": activity_type,
            "content_version": content_version,
            "grading_version": grading_version,
            "language": language,
            "submitted_answer": str(submitted_answer),
        }
        fingerprint = _compute_fingerprint(fingerprint_payload)

        # Serialize all canonical writes for this learner, including first skill-state creation.
        await session.execute(select(User.id).where(User.id == user_id).with_for_update())
        # -- Idempotency: check by idempotency_key directly --
        if idempotency_key:
            existing = await self.attempt_repo.get_by_idempotency_key(user_id, idempotency_key)
            if existing:
                existing_meta = existing.attempt_metadata or {}
                existing_fingerprint = existing_meta.get("fingerprint")
                if existing_fingerprint == fingerprint:
                    if supplied_session_id is not None and existing.assessment_session_id != supplied_session_id:
                        raise HTTPException(409, "Idempotency key belongs to a different assessment session")
                    if encounter_id is not None and existing.encounter_id != encounter_id:
                        raise HTTPException(409, "Idempotency key belongs to a different encounter")
                    # Same key + same fingerprint → return original result
                    logger.info("Idempotent replay: user=%s key=%s", user_id, idempotency_key)
                    return {
                        "recorded": False,
                        "deduplicated": True,
                        "activity_type": existing.activity_type,
                        "skill_id": str(existing.skill_id) if existing.skill_id else None,
                        "passed": existing.passed,
                        "score": float(existing.score),
                        "diamonds": 0,
                        "xp_awarded": 0,
                        "xp": 0,
                        "xp_applied": False,
                        "mastery_before": None,
                        "mastery_after": None,
                        "diagnosis_codes": list(existing_meta.get("diagnosis_codes", activity_data.get("diagnosis_codes", []))),
                        "repair_id": existing_meta.get("repair_mission_id") if existing.passed is False else None,
                        "repair_plan": existing_meta.get("repair_plan"),
                        "event_id": str(existing.id),
                        "fingerprint": fingerprint,
                    }
                else:
                    # Same key + different fingerprint → 409 Conflict
                    raise HTTPException(
                        status_code=409,
                        detail="Idempotency key reused with different fingerprint",
                    )

        # -- Encounter lookup/create (server-owned, idempotent) --
        encounter_result = await session.execute(
            select(QuestionEncounter).where(
                QuestionEncounter.user_id == user_id,
                QuestionEncounter.assessment_session_id == assessment_session_id,
                QuestionEncounter.question_id == question_id,
            )
        )
        encounter = encounter_result.scalar_one_or_none()

        if encounter_id is not None and (encounter is None or encounter.id != encounter_id):
            raise HTTPException(409, "Encounter does not belong to this user, session and question")
        if encounter is None:
            # No existing encounter — create one server-side; flush to get ID
            encounter = QuestionEncounter(
                user_id=user_id,
                assessment_session_id=assessment_session_id,
                question_id=question_id,
            )
            session.add(encounter)
            await session.flush()
            encounter_id_obj = encounter.id
        # Only a bound, server-graded encounter may affect measured learner state.
        # Detached legacy events remain audit records, not independent proof.
        activity_data = {**activity_data,
                         "_bound_encounter": encounter_id is not None and supplied_session_id is not None and bool(idempotency_key)}
        # encounter_id_obj will be set inside _run_activity_transaction from encounter.id

        # -- Single transaction: all writes commit or roll back together ──
        try:
            return await self._run_activity_transaction(
                session=session,
                user_id=user_id,
                activity_type=activity_type,
                score=score,
                activity_data=activity_data,
                award_reward=award_reward,
                skill_id_str=skill_id_str,
                question_id=question_id,
                content_version=content_version,
                grading_version=grading_version,
                language=language,
                submitted_answer=submitted_answer,
                source=source,
                repair_mission_id=repair_mission_id,
                role=role,
                company=company,
                hints_used=hints_used,
                attempt_number=attempt_number,
                time_spent=time_spent,
                idempotency_key=idempotency_key,
                fingerprint=fingerprint,
                encounter=encounter,
                assessment_session_id=assessment_session_id,
            )
        except IntegrityError:
            # Transaction is in aborted state — rollback before any new query.
            await session.rollback()
            # Re-read idempotency key in fresh transaction state.
            if idempotency_key:
                existing = await self.attempt_repo.get_by_idempotency_key(
                    user_id, idempotency_key
                )
                if existing:
                    existing_meta = existing.attempt_metadata or {}
                    existing_fingerprint = existing_meta.get("fingerprint")
                    if existing_fingerprint == fingerprint:
                        # Same key + same fingerprint → return original committed result
                        logger.info(
                            "Concurrent duplicate: user=%s key=%s", user_id, idempotency_key
                        )
                        return {
                            "recorded": False,
                            "deduplicated": True,
                            "activity_type": existing.activity_type if existing.activity_type else "practice",
                            "skill_id": str(existing.skill_id) if existing.skill_id else None,
                            "passed": bool(existing.passed) if existing.passed is not None else False,
                            "score": float(existing.score) if existing.score is not None else 0.0,
                            "diamonds": 0,
                            "xp_awarded": 0,
                            "xp": 0,
                            "xp_applied": False,
                            "mastery_before": None,
                            "mastery_after": None,
                            "diagnosis_codes": list(existing_meta.get("diagnosis_codes", [])),
                            "repair_id": existing_meta.get("repair_mission_id") if existing.passed is False else None,
                            "repair_plan": existing_meta.get("repair_plan"),
                            "event_id": str(existing.id),
                            "fingerprint": fingerprint,
                            "encounter_id": str(existing.encounter_id) if existing.encounter_id else None,
                            "assessment_session_id": str(existing.assessment_session_id) if existing.assessment_session_id else None,
                            "bkt_updated": False,
                        }
                    else:
                        # Same key + different fingerprint → 409 Conflict
                        raise HTTPException(
                            status_code=409,
                            detail="Idempotency key reused with different fingerprint",
                        )
            raise  # Re-raise unrelated IntegrityErrors

    async def _run_activity_transaction(
        self,
        session: AsyncSession,
        user_id: UUID,
        activity_type: str,
        score: float,
        activity_data: Dict[str, Any],
        award_reward: bool,
        skill_id_str: Optional[str],
        question_id: Optional[str],
        content_version: str,
        grading_version: str,
        language: str,
        submitted_answer: str,
        source: str,
        repair_mission_id: Optional[str],
        role: Optional[str],
        company: Optional[str],
        hints_used: int,
        attempt_number: int,
        time_spent: int,
        idempotency_key: Optional[str],
        fingerprint: str,
        encounter: Optional[QuestionEncounter],
        assessment_session_id: UUID,
    ) -> Dict[str, Any]:
        """Execute all activity writes within a single database transaction.

        All writes (attempt, evidence, learner-state, SRS, repair, reward)
        occur within this transaction. If an IntegrityError occurs (e.g.
        concurrent insert on the idempotency key), it propagates to the
        caller for rollback + re-read handling.
        """
        # Transaction is managed by get_session() dependency; SQLAlchemy
        # auto-begins on first SQL execution and commit/rollback happens
        # on dependency exit. No explicit session.begin() here to avoid
        # "transaction already begun" errors.

        # -- Encounter lookup/create (server-owned, idempotent) --
        encounter_id_obj = None
        existing_bkt = None

        if encounter is None:
            encounter_result = await session.execute(
                select(QuestionEncounter).where(
                    QuestionEncounter.user_id == user_id,
                    QuestionEncounter.assessment_session_id == assessment_session_id,
                    QuestionEncounter.question_id == question_id,
                )
            )
            encounter = encounter_result.scalar_one_or_none()

            if encounter is None:
                encounter = QuestionEncounter(
                    user_id=user_id,
                    assessment_session_id=assessment_session_id,
                    question_id=question_id,
                )
                session.add(encounter)
                await session.flush()
                encounter_id_obj = encounter.id
            else:
                encounter_id_obj = encounter.id
        else:
            encounter_id_obj = encounter.id

            # -- BKT observation lookup (one per encounter) --
            bkt_result = await session.execute(
                select(BKTObservation).where(
                    BKTObservation.user_id == user_id,
                    BKTObservation.encounter_id == encounter_id_obj,
                )
            )
            existing_bkt = bkt_result.scalar_one_or_none()

            # 1. Resolve skill_id to UUID
            skill_uuid = None
            skill_exists = False
            if skill_id_str:
                try:
                    parsed_uuid = UUID(str(skill_id_str))
                    skill = await self.skill_repo.get_by_id(parsed_uuid)
                    if skill:
                        skill_uuid = parsed_uuid
                        skill_exists = True
                    else:
                        skill_uuid = None
                except (ValueError, AttributeError):
                    skill = await self.skill_repo.get_by_name(str(skill_id_str))
                    if skill:
                        skill_uuid = skill.id
                        skill_exists = True

            # A caller-provided trust label is not a release authorization.
            eligible = False
            context_check = None
            repair_mission = None
            if repair_mission_id is not None:
                if source != "released_assessment" or activity_type != "assessment":
                    raise HTTPException(422, "Repair retests must use the released assessment route")
                try:
                    repair_uuid = UUID(str(repair_mission_id))
                except (TypeError, ValueError) as exc:
                    raise HTTPException(422, "Invalid repair mission") from exc
                repair_mission = (
                    await session.execute(
                        select(RepairMission)
                        .where(
                            RepairMission.id == repair_uuid,
                            RepairMission.user_id == user_id,
                            RepairMission.status.in_(["open", "in_progress"]),
                        )
                        .with_for_update()
                    )
                ).scalar_one_or_none()
                if repair_mission is None:
                    raise HTTPException(409, "Repair mission is no longer open")
                if skill_uuid is not None and repair_mission.skill_id != skill_uuid:
                    raise HTTPException(409, "Repair mission does not match the assessed skill")
            if skill_exists and activity_data.get("_bound_encounter") is True and activity_data.get("server_graded") is True:
                from app.services.question_store import get_grading_question
                released = await get_grading_question(question_id, session=session, version=content_version, lock=True, allow_reserved=activity_type == "assessment", allow_protocol=source == "cognitive_repair_retest" and activity_type == "assessment", allow_cognitive_check=source == "released_assessment" and activity_type == "assessment")
                eligible = bool(released and released.get("skill_id") == skill.name)
                if released and "cognitive_protocol" in released:
                    from app.models.learning import LearningSession
                    from app.services.cognitive_protocol import protocol_item
                    protocol_row = (await session.execute(select(LearningSession).where(
                        LearningSession.id == assessment_session_id, LearningSession.user_id == user_id,
                        LearningSession.state == "cognitive_repair_protocol"))).scalar_one_or_none()
                    current = (protocol_row.simulation_states or {}).get("current", {}) if protocol_row else {}
                    mapping = protocol_item(released)
                    eligible = bool(eligible and mapping and mapping["role"] == "retest"
                        and current.get("item") == question_id and current.get("version") == content_version
                        and current.get("encounter") == str(encounter_id_obj) and current.get("mapping") == mapping
                        and (str(submitted_answer) == str(released["correct_index"])) == (score >= 7))
                if released and "cognitive_check" in released:
                    from app.services.cognitive_check_runtime import verified_check
                    context_check = await verified_check(session,user_id,skill_uuid,released,
                        assessment_session_id,encounter_id_obj,submitted_answer,score) if eligible else None
                    eligible = bool(eligible and context_check is not None)
            independent = eligible and hints_used == 0 and attempt_number == 1 and existing_bkt is None

            # Preserve server-resolved family identity in the canonical attempt.
            family_snapshot = None
            if independent:
                from app.services.cognitive_evidence import mapping_snapshot
                family_snapshot = mapping_snapshot(released)

            # 2. Determine diagnosis codes (server-computed on failure)
            passed = score >= 7
            diagnosis_codes = list(activity_data.get("diagnosis_codes", []))
            if not passed and skill_uuid and not diagnosis_codes:
                try:
                    from app.services.diagnosis import diagnose_question_failure
                    diag = diagnose_question_failure(
                        score, "", "mcq", {},
                        metadata={
                            "all_passed": False,
                            "passed_count": 0,
                            "total": 1,
                            "time_spent": time_spent,
                            "hints_used": hints_used,
                        },
                    )
                    if isinstance(diag, dict):
                        diagnosis_codes = diag.get("codes", []) or diagnosis_codes
                except Exception as exc:
                    logger.warning("Auto-diagnosis failed for %s: %s", user_id, exc)

            # A repair plan is a projection of the accepted independent
            # failure.  It is deliberately created before the mission write so
            # the same server-observed evidence is returned, persisted, and
            # shown in the repair obligation.
            repair_plan = None
            if independent and not passed and skill_uuid:
                from app.services.diagnosis import build_repair_plan
                repair_plan = build_repair_plan(
                    diagnosis_codes=diagnosis_codes,
                    score=score,
                    time_spent_seconds=time_spent,
                    hints_used=hints_used,
                    skill_id=skill_id_str,
                )

            # 3. Create attempt record
            evidence_type = ("independent" if independent else "assisted") if eligible else "unverified"
            attempt = await self.attempt_repo.create({
                "user_id": user_id,
                "skill_id": skill_uuid,
                "question_id": question_id or "",
                "activity_type": activity_type,
                "score": int(score),
                "evidence_type": evidence_type,
                "passing_score": 7,
                "max_attempts": 3,
                "attempt_number": attempt_number,
                "passed": passed,
                "idempotency_key": idempotency_key,
                "assessment_session_id": assessment_session_id,
                "encounter_id": encounter_id_obj,
                "attempt_metadata": {
                    "idempotency_key": idempotency_key,
                    "fingerprint": fingerprint,
                    "source": source,
                    "role": role,
                    "company": company,
                    "content_version": content_version,
                    "grading_version": grading_version,
                    "difficulty": released.get("difficulty") if eligible else None,
                    "trust_status": "TRUSTED" if eligible else "UNVERIFIED",
                    "server_graded": eligible,
                    **({"cognitive_mapping_snapshot": family_snapshot} if family_snapshot is not None else {}),
                    **({"cognitive_check":context_check,
                        "transfer_verified":bool(passed and context_check["kind"]=="transfer"),
                        "retention_verified":bool(passed and context_check["kind"]=="retention")}
                        if independent and context_check is not None else {}),
                    "verification_version": activity_data.get("verification_version"),
                    "source_bank": activity_data.get("source_bank"),
                    "diagnosis_codes": diagnosis_codes,
                    "assessment_session_id": str(assessment_session_id),
                    "encounter_id": str(encounter_id_obj)
                    if encounter_id_obj
                    else None,
                    "repair_mission_id": str(repair_mission.id) if repair_mission else None,
                    "repair_plan": repair_plan,
                },
            })

            # 4. Persist learning evidence
            evidence = await self.evidence_repo.create({
                "attempt_id": attempt.id,
                "user_id": user_id,
                "skill_id": skill_uuid,
                "evidence_data": {
                    "passed": passed,
                    "score": score,
                    "time_spent_seconds": time_spent,
                    "hints_used": hints_used,
                    "attempt_number": attempt_number,
                    "diagnosis_codes": diagnosis_codes,
                    "repair_id": str(repair_mission.id) if repair_mission else None,
                    "question_id": question_id,
                    "repair_plan": repair_plan,
                },
                "evidence_type": evidence_type,
            })

            # 5. BKT mastery update — only on FIRST encounter of this question in session
            mastery_before = None
            mastery_after = None
            bkt_updated = False
            if independent and existing_bkt is None:
                existing_state = await self.skill_state_repo.get_by_user_and_skill(
                    user_id, skill_uuid
                )
                mastery_before = existing_state.mastery_level if existing_state else None

                from app.services.evidence_aggregate import independent_rows, independent_summary
                summary = independent_summary(await independent_rows(session, user_id, skill_uuid))
                mastery_after = f"level_{summary['level']}"
                await self.skill_state_repo.create_or_update(
                    user_id=user_id, skill_id=skill_uuid, score=10 * summary["score"],
                    mastery_level=mastery_after, total_attempts=summary["distinct_questions"],
                )
                bkt_updated = True

                # Record BKT observation (one per encounter)
                await session.execute(
                    insert(BKTObservation).values(
                        user_id=user_id,
                        encounter_id=encounter_id_obj,
                        skill_id=skill_uuid,
                        score=int(score),
                        mastery_level=mastery_after,
                        evidence_count=summary["distinct_questions"],
                        score_at_snapshot=int(score),
                    )
                )

                # Record mastery snapshot
                snapshot_repo = MasterySnapshotRepository(session)
                await snapshot_repo.create({
                    "user_id": user_id,
                    "skill_id": skill_uuid,
                    "mastery_level": mastery_after,
                    "evidence_count": summary["distinct_questions"],
                    "score_at_snapshot": int(score),
                })

            # 6. SRS card update
            if independent:
                try:
                    from app.services.spaced_repetition import (
                        SpacedRepetitionEngine,
                        ReviewGrade,
                    )
                    prob_id = (
                        str(skill_uuid) if skill_uuid else activity_data.get("competency_id", "")
                    )
                    if prob_id:
                        existing_card = await self.review_card_repo.get_by_user_and_problem(
                            user_id, prob_id
                        )
                        engine = SpacedRepetitionEngine()
                        grade = ReviewGrade.GOOD if passed else ReviewGrade.AGAIN
                        if existing_card:
                            state = engine.create_new_card(
                                concept_id=prob_id, user_id=str(user_id)
                            )
                            state.interval = existing_card.interval
                            state.repetitions = existing_card.repetitions
                            state.ease_factor = min(5.0, max(1.3, existing_card.ease_factor / 1000.0))
                            state.next_review = existing_card.next_review
                        else:
                            state = engine.create_new_card(
                                concept_id=prob_id, user_id=str(user_id)
                            )
                        state = engine.review(state, grade)
                        await self.review_card_repo.create_or_update(
                            user_id=user_id,
                            problem_id=prob_id,
                            next_review=state.next_review,
                            difficulty=state.difficulty
                            if hasattr(state, "difficulty")
                            else "medium",
                            interval=state.interval,
                            repetitions=state.repetitions,
                            ease_factor=round(state.ease_factor * 1000),
                        )
                except Exception as exc:
                    logger.exception("SRS write failed for %s", user_id)
                    raise

            # 7. Repair mission on failure
            repair_id = None
            if independent and not passed and skill_uuid:
                if not diagnosis_codes:
                    try:
                        from app.services.diagnosis import diagnose_question_failure
                        diag = diagnose_question_failure(
                            score, "", "mcq", {},
                            metadata={
                                "all_passed": False,
                                "passed_count": 0,
                                "total": 1,
                                "time_spent": time_spent,
                                "hints_used": hints_used,
                            },
                        )
                        if isinstance(diag, dict):
                            diagnosis_codes = diag.get("codes", []) or diagnosis_codes
                    except Exception as exc:
                        logger.warning("Auto-diagnosis failed for %s: %s", user_id, exc)

                try:
                    existing_mission = await self.repair_repo.get_open_by_user_and_skill(
                        user_id, skill_uuid
                    )
                    if repair_plan is not None:
                        mission_title = (
                            f"Repair: {skill_id_str} — "
                            f"{repair_plan['primary_diagnosis']}"
                        )
                        mission_description = repair_plan["summary"]
                    else:
                        mission_title = f"Repair: {skill_id_str}"
                        mission_description = "Auto-generated repair mission from failed activity"
                    if existing_mission:
                        repair_id = existing_mission.id
                        # Keep the existing mission identity, but refresh its
                        # actionable description from the latest accepted
                        # failure instead of leaving a generic obligation.
                        if repair_plan is not None:
                            existing_mission.title = mission_title
                            existing_mission.description = mission_description
                    else:
                        mission = await self.repair_repo.create({
                            "user_id": user_id,
                            "skill_id": skill_uuid,
                            "title": mission_title,
                            "description": mission_description,
                            "status": "open",
                            "tier": "repair",
                            "estimated_minutes": 15,
                        })
                        repair_id = mission.id
                    # Link every failed independent attempt to the owned
                    # mission, including failures against an existing mission.
                    await session.execute(
                        update(LearningEvidence)
                        .where(LearningEvidence.id == evidence.id)
                        .values(evidence_data={
                            **evidence.evidence_data,
                            "repair_id": str(repair_id),
                        })
                    )
                    attempt.attempt_metadata = {
                        **(attempt.attempt_metadata or {}),
                        "repair_mission_id": str(repair_id),
                        "repair_plan": repair_plan,
                    }
                except Exception as exc:
                    logger.exception("Repair write failed for %s", user_id)
                    raise

            # A normal released-assessment repair follow-up is server-owned by
            # the mission ID carried in the session state. Only a fresh,
            # server-graded independent pass may close it. Cognitive repair
            # protocol missions still use close_cognitive_repair(), which has
            # its own stronger multi-step proof.
            repair_resolved = False
            if repair_mission is not None and independent and passed:
                repair_mission.status = "completed"
                repair_mission.completed_at = datetime.now(timezone.utc)
                repair_resolved = True

            # 8. Gamification / XP — shares this session, never commits independently
            diamonds = 0
            xp_awarded = 0
            if award_reward and independent:
                try:
                    gamification_service = PostgresGamificationService(session)
                    prac_result = await gamification_service.record_practice(
                        user_id,
                        activity_type=activity_type,
                        score=score,
                        metadata={
                            "skill_id": skill_id_str,
                            "time_spent": time_spent,
                            "passed": passed,
                            "question_id": question_id,
                            "source": source,
                            "idempotency_key": idempotency_key,
                            "encounter_id": str(encounter_id_obj)
                            if encounter_id_obj
                            else None,
                        },
                        role=role or "sde",
                        idempotency_key=idempotency_key,
                    )
                    if isinstance(prac_result, dict):
                        xp_awarded = int(prac_result.get("xp_gained", 0) or 0)
                        diamonds = xp_awarded
                except Exception as exc:
                    logger.exception("Reward write failed for %s", user_id)
                    raise

        return {
            "recorded": True,
            "deduplicated": False,
            "activity_type": activity_type,
            "skill_id": skill_id_str,
            "passed": passed,
            "score": score,
            "diamonds": diamonds,
            "xp_awarded": xp_awarded,
            "xp_applied": xp_awarded > 0,
            "mastery_before": mastery_before,
            "mastery_after": mastery_after,
            "diagnosis_codes": diagnosis_codes,
            "repair_id": str(repair_id) if repair_id else None,
            "repair_plan": repair_plan,
            "repair_resolved": repair_resolved,
            "event_id": str(attempt.id),
            "fingerprint": fingerprint,
            "encounter_id": str(encounter_id_obj) if encounter_id_obj else None,
            "assessment_session_id": str(assessment_session_id),
            "bkt_updated": bkt_updated,
        }

    # ================================================================================
    # DUE REVIEWS — SRS cards due now
    # ================================================================================

    async def close_cognitive_repair(self, user_id, mission_id, session_id):
        """Canonical repair closure. Re-read owned durable evidence in the same transaction."""
        from app.models.learning import LearningSession, Skill
        from app.services.cognitive_protocol import next_stage, validate_history, PROTOCOL_VERSION
        from app.services.cognitive_tutoring import RetestProof, evaluate_repair
        from app.services.question_store import get_grading_question
        from app.services.cognitive_protocol import protocol_item
        await self.session.execute(select(User.id).where(User.id == user_id).with_for_update())
        pair=(await self.session.execute(select(RepairMission,Skill.name).join(Skill,Skill.id==RepairMission.skill_id).where(
            RepairMission.id==mission_id,RepairMission.user_id==user_id,
            RepairMission.status.in_(["open","in_progress"])).with_for_update(of=RepairMission))).one_or_none()
        if pair is None:
            raise HTTPException(409,"Open owned repair required")
        mission,skill=pair
        row=(await self.session.execute(select(LearningSession).where(LearningSession.id==session_id,
            LearningSession.user_id==user_id,LearningSession.state=="cognitive_repair_protocol",
            LearningSession.lesson_id=="cognitive-repair:"+str(mission_id),
            LearningSession.content_version==PROTOCOL_VERSION).with_for_update())).scalar_one_or_none()
        if row is None:
            raise HTTPException(409,"Owned protocol required")
        history=(row.step_results or {}).get("history",[])
        if not validate_history(history):
            raise HTTPException(409,"Repair history failed validation")
        stage,target=next_stage(history)
        if stage!="complete":
            raise HTTPException(409,"Repair proof incomplete")
        review_index=max(i for i,h in enumerate(history) if h["role"]=="intervention" and h["correct"] is True)
        # Revalidate the content versions, role, family and discriminator for the complete route.
        for h in history:
            q=await get_grading_question(h["item"],session=self.session,version=h["version"],
                lock=True,allow_reserved=True,allow_protocol=True)
            m=protocol_item(q) if q else None
            if not m or q["skill_id"]!=skill or (m["role"],m["family"],m["discriminator"])!=(h["role"],h["family"],h["discriminator"]):
                raise HTTPException(409,"Repair proof release changed")
            if (h["option"] == str(q["correct_index"])) != h["correct"] or m["signals"].get(h["option"]) != h.get("signal"):
                raise HTTPException(409,"Repair proof response mismatch")
        proofs=[]
        for h in history[review_index+1:]:
            if h["role"]!="retest" or not h.get("attempt_id"):
                continue
            attempt=(await self.session.execute(select(LearningAttempt).where(
                LearningAttempt.id==UUID(h["attempt_id"]),LearningAttempt.user_id==user_id,
                LearningAttempt.skill_id==mission.skill_id,LearningAttempt.assessment_session_id==row.id,
                LearningAttempt.encounter_id==UUID(h["encounter"]),LearningAttempt.question_id==h["item"],
                LearningAttempt.evidence_type=="independent",LearningAttempt.attempt_number==1
            ))).scalar_one_or_none()
            meta=attempt.attempt_metadata or {} if attempt else {}
            if not attempt or meta.get("server_graded") is not True or meta.get("source")!="cognitive_repair_retest" or meta.get("content_version")!=h["version"]:
                raise HTTPException(409,"Canonical retest evidence missing")
            proofs.append(RetestProof(str(user_id),str(mission_id),skill,h["discriminator"],
                h["item"],h["family"],h["version"],str(attempt.id),datetime.fromisoformat(h["at"]),
                attempt.passed,0,True,True))
        result=evaluate_repair(learner=str(user_id),mission=str(mission_id),skill=skill,discriminator=target,
            reviewed_at=datetime.fromisoformat(history[review_index]["at"]),
            exposed_items={h["item"] for h in history[:review_index+1]},
            exposed_families={h["family"] for h in history[:review_index+1]},proofs=proofs)
        if result["status"]!="candidate_resolution":
            raise HTTPException(409,"Independent repair proof incomplete")
        mission.status="completed"
        mission.completed_at=datetime.now(timezone.utc)
        await self.session.flush()

    async def get_due_reviews(self, user_id: UUID, limit: int = 5) -> List[Dict[str, Any]]:
        """Get due spaced-repetition cards for a user."""
        cards = await self.review_card_repo.get_due_cards(user_id, limit=limit)
        return [
            {
                "id": str(card.id),
                "problem_id": card.problem_id,
                "difficulty": card.difficulty,
                "interval": card.interval,
                "repetitions": card.repetitions,
                "next_review": card.next_review.isoformat() if card.next_review else None,
                "ease_factor": card.ease_factor / 1000.0,
            }
            for card in cards
        ]

    # ================================================================================
    # WEAK SKILLS — for practice task generation
    # ===============================================================================

    async def get_weak_skills(self, user_id: UUID, threshold: float = 70.0) -> List[Dict[str, Any]]:
        """Get skills below threshold for practice task generation."""
        states = await self.skill_state_repo.get_weak_skills(user_id, threshold)
        return [
            {
                "skill_id": str(state.skill_id),
                "score": state.score,
                "mastery_level": state.mastery_level,
                "total_attempts": state.total_attempts,
            }
            for state in states
        ]

    # ================================================================================
    # EMIT LEARNING EVENT — lightweight event without full fan-out
    # ================================================================================

    async def emit_learning_event(
        self,
        user_id: UUID,
        activity_type: str,
        score: float,
        passed: bool,
        activity_data: Dict[str, Any],
    ) -> Optional[UUID]:
        """Persist a learning event without the full mastery/SRS/gamification fan-out.

        Used by OA, interview, question submission routes that produce
        evidence but don't need the full recalculation.
        """
        try:
            skill_id_str = activity_data.get("skill_id")
            skill_uuid = None
            if skill_id_str:
                try:
                    skill_uuid = UUID(str(skill_id_str))
                except (ValueError, AttributeError):
                    skill = await self.skill_repo.get_by_name(str(skill_id_str))
                    if skill:
                        skill_uuid = skill.id

            attempt = await self.attempt_repo.create({
                "user_id": user_id,
                "skill_id": skill_uuid,
                "question_id": activity_data.get("question_id", ""),
                "activity_type": activity_type,
                "score": int(score),
                "evidence_type": "assisted" if activity_data.get("hints_used", 0) > 0 else "independent",
                "passed": passed,
                "idempotency_key": activity_data.get("idempotency_key"),
                "attempt_metadata": activity_data.get("metadata", {}),
            })

            await self.evidence_repo.create({
                "attempt_id": attempt.id,
                "user_id": user_id,
                "skill_id": skill_uuid,
                "evidence_data": {
                    "passed": passed,
                    "score": score,
                    "time_spent_seconds": activity_data.get("time_spent_seconds", 0),
                    "hints_used": activity_data.get("hints_used", 0),
                    "attempt_number": activity_data.get("attempt_number", 1),
                },
                "evidence_type": "assisted" if activity_data.get("hints_used", 0) > 0 else "independent",
            })

            return attempt.id
        except Exception as exc:
            logger.error("emit_learning_event failed for %s: %s", user_id, exc)
            return None


async def postgres_learning_service_stub(user_id: str) -> dict:
    """Stub for PostgresLearningService."""
    return {"user_id": user_id}
