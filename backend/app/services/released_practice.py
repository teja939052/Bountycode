"""Owned formative practice over the existing release resolver and session table.

This path deliberately does not call the independent evidence or reward writer.
A reviewed independent encounter is a separate capability.
"""
from datetime import datetime, timezone
from uuid import UUID
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from app.models.learning import LearningSession
from app.models.identity import User
from app.services.question_store import get_grading_question
from app.services.question_release import public_question
from app.services.cognitive_evidence import record_exposure
from app.services.practice_visuals import practice_visuals
from app.services.practice_walkthrough import practice_review

PREFIX = "released-practice:"
STATE = "formative_practice"

def lesson_key(question_id: str) -> str:
    return PREFIX + question_id

def _question_id(row):
    if not row.lesson_id.startswith(PREFIX) or row.state != STATE:
        raise HTTPException(404, "Practice session not found")
    return row.lesson_id[len(PREFIX):]

def _eligible(q):
    if q is None or q.get("format") != "single" or q.get("assessment_only") is True:
        raise HTTPException(404, "Released multiple-choice practice is unavailable")
    return q

def _view(row, q):
    public = public_question(q)
    used = int((row.hints_used or {}).get("count", 0))
    hints = [h for h in q.get("hints", []) if isinstance(h, str) and h.strip()] if isinstance(q.get("hints"), list) else []
    result = (row.step_results or {}).get("verdict")
    visual = practice_visuals(q, hints_used=used, answered=row.completed is True and isinstance(result,dict) and result.get("status")=="accepted")
    review = practice_review(q, row)
    return {
        **({"review":review} if review is not None else {}),
        **({"visuals":visual} if visual is not None else {}),
        "session_id": str(row.id), "question": {
            "id": q["id"], "version": q["version"], "encounter_id": str(row.id),
            "prompt": public["question"], "format": "single",
            "options": [{"id": str(i), "text": text} for i, text in enumerate(public["options"])],
        },
        "hints": hints[:used], "hints_remaining": max(0, len(hints)-used),
        "result": result, "mode": "formative", "verified_completion": False,
    }

async def _owned(session, user_id: UUID, session_id: UUID):
    row = (await session.execute(select(LearningSession).where(
        LearningSession.id == session_id, LearningSession.user_id == user_id,
        LearningSession.state == STATE,
    ).with_for_update())).scalar_one_or_none()
    if row is None:
        raise HTTPException(404, "Practice session not found")
    q = _eligible(await get_grading_question(_question_id(row), session=session,
                                            version=row.content_version, lock=True))
    return row, q

async def start(session, user_id: UUID, question_id: str):
    # Serialize newly served practice-family exposure with independent reservations.
    if (await session.execute(select(User.id).where(User.id == user_id).with_for_update())).scalar_one_or_none() is None:
        raise HTTPException(404, "User not found")
    q = _eligible(await get_grading_question(question_id, session=session))
    key = lesson_key(question_id)
    await session.execute(insert(LearningSession).values(
        user_id=user_id, lesson_id=key, content_version=q["version"], state=STATE,
        current_step_index=0, step_results={}, submissions=[], hints_used={}, simulation_states={},
        max_retries_per_step=1, completed=False,
    ).on_conflict_do_nothing(index_elements=["user_id", "lesson_id"]))
    row = (await session.execute(select(LearningSession).where(
        LearningSession.user_id == user_id, LearningSession.lesson_id == key
    ).with_for_update())).scalar_one()
    if row.state != STATE:
        raise HTTPException(409, "Conflicting session type")
    # Same row -> release lock order as answer/hint. Never grade a stale version.
    q = _eligible(await get_grading_question(question_id, session=session, lock=True))
    if row.content_version != q["version"]:
        # A new release invalidates old teaching state, not recorded evidence.
        row.content_version = q["version"]
        row.step_results = {}
        row.submissions = []
        row.hints_used = {}
        row.completed = False
        row.completed_at = None
    row.simulation_states = record_exposure(row.simulation_states, q)
    await session.flush()
    return _view(row, q)

async def view(session, user_id: UUID, session_id: UUID):
    row, q = await _owned(session, user_id, session_id)
    return _view(row, q)

def choice_verdict(q, option_id: str):
    options = q.get("options")
    key = q.get("correct_index")
    if not isinstance(options, list) or type(key) is not int or not 0 <= key < len(options):
        raise HTTPException(503, "Question grading key is unavailable")
    allowed = {str(i) for i in range(len(options))}
    if option_id not in allowed:
        raise HTTPException(422, "Invalid choice")
    correct = option_id == str(key)
    return {"status": "accepted", "correct": correct, "can_retry": False,
            "feedback": (q.get("explanation") if correct and isinstance(q.get("explanation"), str)
                         else "Correct." if correct else (q.get("explanation") if isinstance(q.get("explanation"),str) and q["explanation"].strip() else "Not quite. Review the underlying concept before your next practice question."))}

async def answer(session, user_id: UUID, session_id: UUID, operation_id: UUID, option_id: str, version: str):
    row, q = await _owned(session, user_id, session_id)
    if q["version"] != version:
        raise HTTPException(409, "Reload the changed question release")
    previous = (row.step_results or {}).get("submission")
    if previous:
        if previous["operation_id"] == str(operation_id) and previous["option_id"] == option_id:
            return _view(row, q)
        raise HTTPException(409, "This practice question already has an answer")
    if str(operation_id) in (row.hints_used or {}).get("operations", []):
        raise HTTPException(409, "Operation ID already used for a hint")
    verdict = choice_verdict(q, option_id)
    row.step_results = {"submission":{"operation_id":str(operation_id),"option_id":option_id},
                        "verdict":verdict}
    row.completed = True
    row.completed_at = datetime.now(timezone.utc)
    await session.flush()
    return _view(row, q)

async def hint(session, user_id: UUID, session_id: UUID, operation_id: UUID, version: str):
    row, q = await _owned(session, user_id, session_id)
    if q["version"] != version:
        raise HTTPException(409, "Reload the changed question release")
    state = dict(row.hints_used or {})
    operations = list(state.get("operations", []))
    if str(operation_id) in operations:
        return _view(row, q)
    if row.completed:
        raise HTTPException(409, "Practice question already answered")
    current = _view(row, q)
    if current["hints_remaining"] <= 0:
        raise HTTPException(409, "No more authored hints")
    row.hints_used = {"count":int(state.get("count", 0))+1,
                      "operations":operations+[str(operation_id)]}
    await session.flush()
    return _view(row, q)
