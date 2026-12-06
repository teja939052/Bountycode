"""Read-only projection of canonical independent evidence.

The canonical activity service owns writes. This module cannot grant a reward,
schedule a review or accept a client-provided mastery estimate.
"""
from app.services.learning_studio.intelligence_policy import mastery
from sqlalchemy import select
from app.models.learning import LearningAttempt, QuestionEncounter

WEIGHTS = {"easy": 0.75, "medium": 1.0, "hard": 1.5}

def independent_summary(rows):
    """Rows must be ordered oldest first. Ignore unbound and assisted attempts."""
    distinct = {}
    for row in rows:
        meta = row.attempt_metadata or {}
        if (row.evidence_type != "independent" or meta.get("server_graded") is not True
                or meta.get("trust_status") != "TRUSTED" or not row.encounter_id
                or not row.assessment_session_id or row.attempt_number != 1
                or not row.question_id or type(row.passed) is not bool):
            continue
        distinct.setdefault(row.question_id, row)
    correct = sum(r.passed for r in distinct.values())
    weighted = sum(WEIGHTS.get((r.attempt_metadata or {}).get("difficulty"), 1.0)
                   for r in distinct.values() if r.passed)
    # Only dedicated verified transfer/retention routes may populate these.
    transfer = sum(r.passed and (r.attempt_metadata or {}).get("transfer_verified") is True for r in distinct.values())
    delayed = sum(r.passed and (r.attempt_metadata or {}).get("retention_verified") is True for r in distinct.values())
    n = len(distinct)
    return {"distinct_questions": n, "correct": correct, "weighted": weighted,
            "transfer": transfer, "delayed": delayed,
            "level": mastery(n, n, correct, weighted, transfer, delayed),
            "score": round(10 * correct / n) if n else 0,
            "observations": [{"question_id": r.question_id, "correct": r.passed, "server_graded": True}
                             for r in distinct.values()]}

async def independent_rows(session, user_id, skill_id=None):
    stmt = (select(LearningAttempt).join(QuestionEncounter,
        (QuestionEncounter.id == LearningAttempt.encounter_id)
        & (QuestionEncounter.user_id == LearningAttempt.user_id)
        & (QuestionEncounter.assessment_session_id == LearningAttempt.assessment_session_id)
        & (QuestionEncounter.question_id == LearningAttempt.question_id))
        .where(LearningAttempt.user_id == user_id, LearningAttempt.evidence_type == "independent")
        .order_by(LearningAttempt.created_at, LearningAttempt.id))
    if skill_id is not None:
        stmt = stmt.where(LearningAttempt.skill_id == skill_id)
    return (await session.execute(stmt)).scalars().all()
