"""Read-only adapter for the owned assessment and canonical activity writer."""
from datetime import datetime, timezone
from sqlalchemy import select
from app.models.learning import LearningSession, LearningAttempt, QuestionEncounter
from app.services.cognitive_checks import history_records, revalidate
from app.services.cognitive_evidence import observed_families


async def history(session, uid, skill_id=None):
    # Restrict the query to context-bearing independent attempts. Preserve the
    # same ownership/encounter join as the canonical evidence aggregator.
    stmt = (select(LearningAttempt).join(QuestionEncounter,
        (QuestionEncounter.id == LearningAttempt.encounter_id)
        & (QuestionEncounter.user_id == LearningAttempt.user_id)
        & (QuestionEncounter.assessment_session_id == LearningAttempt.assessment_session_id)
        & (QuestionEncounter.question_id == LearningAttempt.question_id))
        .where(LearningAttempt.user_id == uid,
            LearningAttempt.evidence_type == "independent",
            LearningAttempt.attempt_metadata.has_key("cognitive_check"))
        .order_by(LearningAttempt.created_at, LearningAttempt.id))
    if skill_id is not None:
        stmt = stmt.where(LearningAttempt.skill_id == skill_id)
    return history_records((await session.execute(stmt)).scalars().all())


async def verified_check(session, uid, skill_uuid, q, assessment_session_id,
                         encounter_id, submitted_answer, score):
    """Only the canonical writer calls this; never accept a client proof flag."""
    row = (await session.execute(select(LearningSession).where(
        LearningSession.id == assessment_session_id,
        LearningSession.user_id == uid,
        LearningSession.state == "independent_assessment",
        LearningSession.lesson_id == "released-assessment:" + q["id"],
        LearningSession.content_version == q["version"],
        LearningSession.completed.is_(False),
    ).with_for_update())).scalar_one_or_none()
    if row is None:
        return None
    state = row.simulation_states or {}
    if (state.get("skill_id") != q["skill_id"]
        or state.get("encounter_id") != str(encounter_id)
        or state.get("repair_mission_id") is not None
        or (row.hints_used or {}).get("count", 0) != 0
        or (row.step_results or {}).get("submission") is not None
        or not isinstance(submitted_answer, str)
        or submitted_answer not in {str(i) for i in range(len(q["options"]))}
        or score != (10 if submitted_answer == str(q["correct_index"]) else 0)):
        return None
    states = (await session.execute(select(LearningSession.simulation_states).where(
        LearningSession.user_id == uid, LearningSession.id != row.id))).scalars().all()
    proof = revalidate(q, state.get("cognitive_check_basis"),
        await history(session, uid, skill_uuid), observed_families(states),
        now=datetime.now(timezone.utc))
    if proof is None:
        return None
    # Reservation timestamp cannot lie in the future.
    if datetime.fromisoformat(proof["reserved_at"]) > datetime.now(timezone.utc):
        return None
    return proof
