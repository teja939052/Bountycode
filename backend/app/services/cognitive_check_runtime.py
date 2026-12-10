"""Read-only adapter for the owned assessment and canonical activity writer."""
from datetime import datetime, timezone
from sqlalchemy import select
from app.models.learning import LearningSession
from app.services.cognitive_checks import history_records, revalidate
from app.services.cognitive_evidence import observed_families
from app.services.evidence_aggregate import independent_rows


async def history(session, uid, skill_id=None):
    # independent_rows joins the canonical encounter to the attempt.
    return history_records(await independent_rows(session, uid, skill_id))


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
        await history(session, uid, skill_uuid), observed_families(states))
    if proof is None:
        return None
    # Reservation timestamp cannot lie in the future.
    if datetime.fromisoformat(proof["reserved_at"]) > datetime.now(timezone.utc):
        return None
    return proof
