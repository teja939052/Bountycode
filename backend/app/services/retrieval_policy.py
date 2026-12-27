"""Release-bound delayed retrieval and exact distractor diagnosis.

No AI inference of a misconception; unknown or ambiguous content stays unknown.
A delayed check needs a due card and reviewed family metadata. All policies are
advisory until the canonical evidence writer accepts the bound graded attempt.
"""
from datetime import datetime, timedelta
import re

_KEY = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,149}$")


def key(value):
    return value if isinstance(value, str) and _KEY.fullmatch(value) else None


def family(question):
    return key(question.get("family"))


def distractor_diagnosis(question, option_id, correct):
    if correct:
        return None
    mapping = question.get("misconception_by_option")
    if not isinstance(mapping, dict):
        return None
    # Only an explicit reviewed mapping for this exact option is a candidate.
    return key(mapping.get(str(option_id)))


def _aware_timestamp(value):
    return isinstance(value, datetime) and value.tzinfo is not None and value.utcoffset() is not None


def delayed_eligible(question, prior, due_at, now):
    """Require a novel reviewed family and at least one successful prior
    independent observation >=24 hours earlier. Missing family metadata
    cannot demonstrate novelty. Never equate a due card with retention."""
    candidate_family = family(question)
    if (not candidate_family or not _aware_timestamp(due_at) or not _aware_timestamp(now)
            or due_at > now or not prior):
        return False
    earlier_pass = False
    for row in prior:
        meta = row.attempt_metadata or {}
        if (meta.get("server_graded") is not True or meta.get("trust_status") != "TRUSTED"
                or not key(meta.get("question_family")) or meta["question_family"] == candidate_family
                or row.question_id == question.get("id")):
            return False
        if not _aware_timestamp(row.created_at):
            return False  # Unknown timing cannot establish independent retention.
        if row.passed is True and row.created_at <= now - timedelta(hours=24):
            earlier_pass = True
    return earlier_pass


def targeted_retest_eligible(question, failures, prior):
    """Every linked failure must identify the same reviewed candidate.
    A different question family must explicitly target it. A generic correct
    answer is not proof of repair, nor is a missing or ambiguous mapping.
    """
    candidate_family = family(question)
    if not candidate_family or not failures or not prior:
        return False
    candidates = {key((e.evidence_data or {}).get("misconception_candidate")) for e in failures}
    targets = question.get("retest_misconceptions")
    if None in candidates or len(candidates) != 1 or not isinstance(targets, list):
        return False
    if next(iter(candidates)) not in targets:
        return False
    return all(
        (r.attempt_metadata or {}).get("server_graded") is True
        and (r.attempt_metadata or {}).get("trust_status") == "TRUSTED"
        and key((r.attempt_metadata or {}).get("question_family")) is not None
        and (r.attempt_metadata or {}).get("question_family") != candidate_family
        and r.question_id != question.get("id")
        for r in prior
    )


async def linked_failures(session, uid, mission):
    """Read server-owned independent failed evidence attached to this mission."""
    from sqlalchemy import select
    from app.models.learning import LearningEvidence, LearningAttempt
    return (await session.execute(select(LearningEvidence).join(
        LearningAttempt, LearningEvidence.attempt_id == LearningAttempt.id
    ).where(LearningEvidence.user_id == uid, LearningAttempt.user_id == uid,
            LearningAttempt.skill_id == mission.skill_id,
            LearningAttempt.evidence_type == "independent", LearningAttempt.passed.is_(False),
            LearningEvidence.evidence_data["repair_id"].astext == str(mission.id))
    )).scalars().all()
