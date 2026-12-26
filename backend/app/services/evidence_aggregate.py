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
    seen_questions, seen_families = set(), set()
    unmapped = 0
    for row in rows:
        meta = row.attempt_metadata or {}
        if (row.evidence_type != "independent" or meta.get("server_graded") is not True
                or meta.get("trust_status") != "TRUSTED" or not row.encounter_id
                or not row.assessment_session_id or row.attempt_number != 1
                or not row.question_id or type(row.passed) is not bool):
            continue
        if row.question_id in seen_questions:
            continue
        seen_questions.add(row.question_id)
        # New attempts carry the exact server-resolved mapping snapshot.
        # Existing structured context checks also carry reviewed family identity.
        mapping = meta.get("cognitive_mapping_snapshot")
        if not isinstance(mapping, dict):
            mapping = meta.get("cognitive_check")
        family = mapping.get("family") if isinstance(mapping, dict) else None
        version = mapping.get("mapping_version") if isinstance(mapping, dict) else None
        if isinstance(family, str) and family.strip() and isinstance(version, str) and version.strip():
            if family in seen_families:
                continue
            seen_families.add(family)
        else:
            # Legacy unmapped independent questions retain their existing
            # per-item treatment; they do not establish reviewed family coverage.
            unmapped += 1
        distinct[row.question_id] = row
    correct = sum(r.passed for r in distinct.values())
    weighted = sum(WEIGHTS.get((r.attempt_metadata or {}).get("difficulty"), 1.0)
                   for r in distinct.values() if r.passed)
    # Require structured canonical proof, not legacy/client booleans alone.
    # Repeated variants of one context or milestone do not multiply mastery credit.
    transfer_contexts, retention_milestones = set(), set()
    from app.services.cognitive_checks import VERSION, DELAYS
    for r in distinct.values():
        meta = r.attempt_metadata or {}
        check = meta.get("cognitive_check")
        if (not r.passed or meta.get("source") != "released_assessment"
            or not isinstance(check, dict) or check.get("version") != VERSION
            or not isinstance(check.get("anchors"), list) or len(check["anchors"]) != 2
            or not all(isinstance(a,str) and a for a in check["anchors"])
            or check["anchors"][0] == check["anchors"][1]
            or not all(isinstance(check.get(k),str) and check[k] for k in
                       ("component","context","source_context","family","anchor_at","reserved_at"))):
            continue
        if (check.get("kind") == "transfer" and meta.get("transfer_verified") is True
            and check["source_context"] != check["context"]):
            transfer_contexts.add((check["component"],check["context"]))
        if (check.get("kind") == "retention" and meta.get("retention_verified") is True
            and check["source_context"] == check["context"] and type(check.get("delay_days")) is int
            and check["delay_days"] in DELAYS):
            retention_milestones.add((check["component"],check["context"],check["delay_days"]))
    transfer = len(transfer_contexts)
    delayed = len(retention_milestones)
    n = len(distinct)
    return {"distinct_questions": n, "distinct_question_ids": len(seen_questions),
            "mapped_families": len(seen_families), "unmapped_evidence": unmapped,
            "correct": correct, "weighted": weighted,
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
