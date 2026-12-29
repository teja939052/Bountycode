"""Authenticated public question catalog. Grading keys stay server-side."""
import random
from typing import Optional
from pydantic import BaseModel, Field
from app.services import released_practice, released_assessment
from uuid import UUID, NAMESPACE_URL, uuid5
from fastapi import APIRouter, Depends, HTTPException, Query

from app.database import get_session
from app.middleware.auth import get_current_user
from app.services import question_store
from app.services.coding_submission import CodingSubmissionService
from app.services.postgres_learning import PostgresLearningService
from app.services.question_visual_binding import bind_question_visualization

router = APIRouter(prefix="/api/v1/questions", tags=["questions"])


_VISUAL_PROVENANCE_KEYS = (
    "engine",
    "engine_version",
    "source",
    "trace_kind",
    "execution_verified",
    "runtime_state_inferred",
    "answer_key_included",
    "private_tests_included",
)
_VISUAL_SECRET_MARKERS = (
    "answer",
    "correct",
    "expected",
    "solution",
    "hidden",
    "private",
)


def _resolved(value):
    """Make direct route-function calls behave like FastAPI-resolved values."""
    return getattr(value, "default", value)


def _catalog_state(count: int) -> dict:
    """Describe the live release catalog without implying source-bank state."""
    empty = count == 0
    return {
        "authority": "question_store.postgresql_release",
        "trust_status": "TRUSTED",
        "serving_status": "PUBLISHED",
        "status": "empty" if empty else "ready",
        "total": count,
        "message": (
            "No trusted published questions are available."
            if empty else "Trusted published questions only."
        ),
    }


def _visual_candidate(question: dict) -> dict:
    """Build a visual candidate only from the already-safe student DTO."""
    return {
        "domain": question.get("domain") or question.get("topic") or "",
        "pattern": question.get("pattern"),
        "canonical_skill_id": question.get("skill_id") or question.get("canonical_skill_id"),
        "mapping": question.get("mapping") if isinstance(question.get("mapping"), dict) else {},
        "payload": question,
    }


def _safe_visual_provenance(visual: dict) -> dict:
    """Allow only scalar provenance facts; never pass engine payloads through."""
    raw = visual.get("provenance") if isinstance(visual.get("provenance"), dict) else {}
    result = {
        key: raw[key]
        for key in _VISUAL_PROVENANCE_KEYS
        if key in raw and isinstance(raw[key], (str, bool, int, float))
    }
    for key in ("experience_id", "lesson", "concept_ref", "visualization_kind", "mode"):
        value = visual.get(key)
        if isinstance(value, str) and value.strip():
            result[key] = value
    return result


def _safe_visual_summary(question: dict) -> dict:
    """Return a LeetCode-style visual contract without trace inputs or frames."""
    visual = bind_question_visualization(_visual_candidate(question))
    return {
        "available": visual.get("available") is True,
        "status": visual.get("status", "unavailable"),
        "pattern": visual.get("canonical_topic") or visual.get("pattern"),
        "experience_id": visual.get("experience_id"),
        "kind": visual.get("visualization_kind") or visual.get("trace_kind"),
        "step_count": visual.get("step_count") if isinstance(visual.get("step_count"), int) else None,
        "provenance": _safe_visual_provenance(visual),
    }


def _redact_visualization(value):
    """Defensively remove answer/test-bearing keys at the student boundary."""
    if isinstance(value, list):
        return [_redact_visualization(item) for item in value]
    if not isinstance(value, dict):
        return value
    result = {}
    for raw_key, raw_value in value.items():
        key = str(raw_key)
        normalized = key.casefold().replace("_", "").replace("-", "")
        if any(marker in normalized for marker in _VISUAL_SECRET_MARKERS):
            continue
        result[key] = _redact_visualization(raw_value)
    return result


def _student_question(question: dict) -> dict:
    """Add safe student affordances to the question-store public projection."""
    # ``question_store`` already returns its explicit public allowlist.  Keep a
    # second, cheap boundary guard here so a future store DTO cannot accidentally
    # turn this student route into a hidden-answer or private-test read path.
    result = _redact_visualization(dict(question))
    result["visualization"] = _safe_visual_summary(result)
    result["release"] = {
        "authority": "question_store.postgresql_release",
        "trust_status": "TRUSTED",
        "serving_status": "PUBLISHED",
    }
    return result


def _workspace_capabilities(question: dict, visual: dict) -> dict:
    question_type = str(question.get("type", "")).lower()
    is_code = question_type == "coding"
    return {
        "answer_mode": question.get("format", "unknown"),
        "visual": {
            "available": visual.get("available") is True,
            "playback": bool(visual.get("request")) or visual.get("mode") in {"manual", "autoplay"},
            "input_manipulation": bool(visual.get("request", {}).get("input_data"))
            if isinstance(visual.get("request"), dict) else False,
        },
        "compiler": {
            "available": is_code,
            "languages": [question["language"]] if isinstance(question.get("language"), str) else [],
            "run": is_code,
            "submit": is_code,
        },
        "hints": {
            "available": bool(question.get("hint_count", 0)),
            "count": question.get("hint_count", 0),
            "requires_authorized_practice_session": True,
        },
        "diagnosis": True,
        "repair": True,
        "independent_retest": True,
        "revision": True,
    }


@router.get("/browse")
async def browse_questions(
    user=Depends(get_current_user),
    topic: Optional[str] = Query(None),
    difficulty: Optional[str] = Query(None),
    company: Optional[str] = Query(None),
    language: Optional[str] = Query(None),
    type: Optional[str] = Query(None),
    format: Optional[str] = Query(None),
    pattern: Optional[str] = Query(None),
    skill_id: Optional[str] = Query(None),
    search: Optional[str] = Query(None, max_length=120),
    sort: Optional[str] = Query(
        None,
        pattern="^(recommended|difficulty_asc|difficulty_desc|time_asc|time_desc|title)$",
    ),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=100),
):
    topic, difficulty, company, language = map(
        _resolved, (topic, difficulty, company, language)
    )
    type, format, pattern, skill_id = map(
        _resolved, (type, format, pattern, skill_id)
    )
    page, limit = _resolved(page), _resolved(limit)
    search, sort = _resolved(search), _resolved(sort)
    query = {k: v for k, v in {"topic": topic, "difficulty": difficulty,
                              "company": company, "language": language, "type": type,
                              "format": format, "pattern": pattern, "skill_id": skill_id,
                              "search": search, "sort": sort}.items() if v is not None}
    questions = [_student_question(item) for item in await question_store.find(query)]
    total = len(questions)
    return {"questions": questions[(page-1)*limit:page*limit], "total": total,
            "page": page, "pages": (total+limit-1)//limit,
            "catalog": _catalog_state(total)}


@router.get("/random")
async def random_question(
    user=Depends(get_current_user),
    topic: Optional[str] = Query(None),
    difficulty: Optional[str] = Query(None),
    company: Optional[str] = Query(None),
    language: Optional[str] = Query(None),
    type: Optional[str] = Query(None),
    exclude_solved: bool = Query(False),
    session=Depends(get_session),
):
    """Choose one question from the live trusted catalog, never from a bank file."""
    topic, difficulty, company, language, type = map(
        _resolved, (topic, difficulty, company, language, type)
    )
    exclude_solved = _resolved(exclude_solved)
    query = {k: v for k, v in {
        "topic": topic,
        "difficulty": difficulty,
        "company": company,
        "language": language,
        "type": type,
    }.items() if v is not None}
    questions = await question_store.find(query, session=session)

    if exclude_solved and questions:
        from app.repositories.assessments import SolvedProblemRepository

        solved = await SolvedProblemRepository(session).get_solved_problem_ids(
            UUID(str(user["id"])), [item["id"] for item in questions]
        )
        questions = [item for item in questions if item["id"] not in solved]

    if not questions:
        return {
            "question": None,
            "catalog": _catalog_state(0),
            "empty_reason": (
                "No trusted published questions match the selected filters."
            ),
            "filters": query,
        }
    return {
        "question": _student_question(random.choice(questions)),
        "catalog": _catalog_state(len(questions)),
        "filters": query,
    }


class PracticeStart(BaseModel):
    question_id: str = Field(min_length=1, max_length=200)

class PracticeAnswer(BaseModel):
    version: str = Field(min_length=1, max_length=100)
    operation_id: UUID
    option_id: str = Field(min_length=1, max_length=8)

class PracticeHint(BaseModel):
    version: str = Field(min_length=1, max_length=100)
    operation_id: UUID


class WorkspaceHint(BaseModel):
    hint_level: int = Field(default=1, ge=1, le=5)


class WorkspaceAnswer(BaseModel):
    answer: str = Field(min_length=1, max_length=20_000)
    time_taken: Optional[int] = Field(default=None, ge=0, le=86_400)


class SubmitCode(BaseModel):
    code: str = Field(min_length=1, max_length=120000)
    language: str = Field(min_length=1, max_length=32)
    async_mode: bool = False
    idempotency_key: Optional[str] = Field(default=None, max_length=255)


@router.post("/{question_id}/submit")
async def submit_released_code(
    question_id: str,
    payload: SubmitCode,
    user=Depends(get_current_user),
    session=Depends(get_session),
):
    """Server-authoritative submission for a released coding question."""
    result = await CodingSubmissionService(session).submit(
        user_id=str(user["id"]),
        question_id=question_id,
        code=payload.code,
        language=payload.language,
        idempotency_key=payload.idempotency_key,
    )
    await session.commit()
    return result

@router.post("/practice/start")
async def start_released_practice(req: PracticeStart, user=Depends(get_current_user), session=Depends(get_session)):
    result = await released_practice.start(session, UUID(str(user["id"])), req.question_id)
    await session.commit()
    return result

@router.get("/practice/{session_id}")
async def view_released_practice(session_id: UUID, user=Depends(get_current_user), session=Depends(get_session)):
    return await released_practice.view(session, UUID(str(user["id"])), session_id)

@router.post("/practice/{session_id}/answer")
async def answer_released_practice(session_id: UUID, req: PracticeAnswer, user=Depends(get_current_user), session=Depends(get_session)):
    result = await released_practice.answer(session, UUID(str(user["id"])), session_id, req.operation_id, req.option_id, req.version)
    await session.commit()
    return result

@router.post("/practice/{session_id}/hint")
async def hint_released_practice(session_id: UUID, req: PracticeHint, user=Depends(get_current_user), session=Depends(get_session)):
    result = await released_practice.hint(session, UUID(str(user["id"])), session_id, req.operation_id, req.version)
    await session.commit()
    return result

class AssessmentStart(BaseModel):
    skill_id: str = Field(min_length=1, max_length=150)

@router.get("/assessment/catalog")
async def assessment_catalog(user=Depends(get_current_user), session=Depends(get_session)):
    return {"skills": await released_assessment.catalog(session, UUID(str(user["id"])))}

@router.post("/assessment/start")
async def assessment_start(req: AssessmentStart, user=Depends(get_current_user), session=Depends(get_session)):
    result = await released_assessment.start(session, UUID(str(user["id"])), req.skill_id)
    await session.commit()
    return result

@router.get("/assessment/{session_id}")
async def assessment_view(session_id: UUID, user=Depends(get_current_user), session=Depends(get_session)):
    return await released_assessment.view(session, UUID(str(user["id"])), session_id)

@router.post("/assessment/{session_id}/answer")
async def assessment_answer(session_id: UUID, req: PracticeAnswer, user=Depends(get_current_user), session=Depends(get_session)):
    result = await released_assessment.answer(session, UUID(str(user["id"])), session_id, req.operation_id, req.option_id, req.version)
    await session.commit()
    return result

# Static paths must precede the parameterized detail path.
def summarize_topics(items):
    """Aggregate only the question store's released public catalog."""
    result = {}
    for item in items:
        topic = item.get("topic")
        if not isinstance(topic, str) or not topic.strip():
            continue
        entry = result.setdefault(topic, {"topic": topic, "total": 0, "easy": 0, "medium": 0, "hard": 0})
        entry["total"] += 1
        difficulty = str(item.get("difficulty", "")).lower()
        if difficulty in {"easy", "medium", "hard"}:
            entry[difficulty] += 1
    return [result[key] for key in sorted(result, key=str.casefold)]


@router.get("/topics")
async def get_question_topics(user=Depends(get_current_user)):
    return {"topics": summarize_topics(await question_store.load_all_trusted())}

@router.get("/filters")
async def get_question_filters(user=Depends(get_current_user)):
    items = await question_store.load_all_trusted()
    return {"companies": sorted({c for q in items for c in q["companies"]}),
            "topics": sorted({q["topic"] for q in items}),
            "difficulties": sorted({q["difficulty"] for q in items}),
            "types": sorted({q["type"] for q in items}),
            "languages": sorted({q["language"] for q in items if isinstance(q.get("language"), str)}),
            "skills": sorted({q["skill_id"] for q in items if q.get("format") == "single" and q.get("skill_id")})}


@router.get("/{question_id}/workspace")
async def get_question_workspace(question_id: str, user=Depends(get_current_user)):
    """Return the safe student workspace projection for one trusted question.

    The question store owns release filtering and answer/private-test redaction.
    Visual data is generated only from visible, released inputs; hidden tests and
    answer keys never cross this boundary.
    """
    question = await question_store.get_student_question(question_id)
    if question is None:
        raise HTTPException(404, "Question not available")
    visual = bind_question_visualization(_visual_candidate(question))
    safe_question = _student_question(question)
    return {
        "question": safe_question,
        "visualization": _redact_visualization(visual),
        "workspace": {
            "version": "question-workspace-v1",
            "catalog": _catalog_state(1),
            "capabilities": _workspace_capabilities(question, visual),
            "hints": {"available_via": "authorized_practice_session", "answer_disclosure": "restricted"},
            "compiler": {"available": str(question.get("type", "")).lower() == "coding"},
            "independent_assessment": {
                "required_after_repair": True,
                "hints_allowed": False,
                "selection": "canonical_released_assessment",
            },
        },
    }


@router.post("/{question_id}/workspace/hint")
async def get_question_workspace_hint(
    question_id: str,
    req: WorkspaceHint,
    user=Depends(get_current_user),
    session=Depends(get_session),
):
    """Reveal one authored formative hint through an owned practice session.

    The route never serves a solution or answer key.  The deterministic
    operation identity makes retries idempotent while the canonical practice
    service owns hint limits and assessment restrictions.
    """
    user_id = UUID(str(user["id"]))
    started = await released_practice.start(session, user_id, question_id)
    session_id = UUID(str(started["session_id"]))
    version = str(started["question"]["version"])
    operation_id = uuid5(NAMESPACE_URL, f"bountycode:workspace-hint:{user_id}:{question_id}:{req.hint_level}")
    result = await released_practice.hint(session, user_id, session_id, operation_id, version)
    await session.commit()
    hints = result.get("hints") if isinstance(result, dict) else []
    return {
        "hint": hints[-1] if isinstance(hints, list) and hints else None,
        "hint_level": len(hints) if isinstance(hints, list) else 0,
        "hints_remaining": result.get("hints_remaining", 0) if isinstance(result, dict) else 0,
        "session_id": str(session_id),
        "version": version,
    }


@router.post("/{question_id}/workspace/answer")
async def answer_question_workspace(
    question_id: str,
    req: WorkspaceAnswer,
    user=Depends(get_current_user),
    session=Depends(get_session),
):
    """Grade a released single-choice practice response through the canonical writer."""
    started = await released_practice.start(session, UUID(str(user["id"])), question_id)
    question = started.get("question") if isinstance(started, dict) else None
    options = question.get("options") if isinstance(question, dict) else None
    if not isinstance(options, list):
        raise HTTPException(422, "This question requires the compiler workspace")
    answer = req.answer.strip()
    option_id = answer if answer.isdigit() and int(answer) < len(options) else None
    if option_id is None:
        normalized = answer.casefold()
        matches = [
            str(index)
            for index, option in enumerate(options)
            if str(option.get("text", option)).strip().casefold() == normalized
        ]
        if len(matches) == 1:
            option_id = matches[0]
    if option_id is None:
        raise HTTPException(422, "Choose one of the released answer options")
    session_id = UUID(str(started["session_id"]))
    operation_id = uuid5(NAMESPACE_URL, f"bountycode:workspace-answer:{user['id']}:{question_id}:{option_id}")
    result = await released_practice.answer(
        session,
        UUID(str(user["id"])),
        session_id,
        operation_id,
        str(option_id),
        str(question["version"]),
    )
    review = result.get("review") if isinstance(result, dict) else None
    verdict = result.get("result") if isinstance(result, dict) else None
    passed = bool(isinstance(review, dict) and review.get("correct"))
    # Formative MCQs use the same canonical learning writer as coding
    # submissions.  This creates durable attempt evidence for diagnosis and
    # repair while the server-owned practice session remains the source of
    # truth for the answer and hint usage.  Hinted practice is recorded as
    # assisted evidence and cannot silently update mastery.
    released = await question_store.get_grading_question(
        question_id, session=session, version=str(question["version"]), lock=True
    )
    if released is None:
        raise HTTPException(409, "Question release changed; reopen the practice workspace")
    learning = await PostgresLearningService(session).record_activity(
        user_id=UUID(str(user["id"])),
        activity_type="practice",
        score=10 if passed else 0,
        activity_data={
            "skill_id": released.get("skill_id"),
            "question_id": question_id,
            "content_version": str(question["version"]),
            "grading_version": "released-practice-v1",
            "server_graded": True,
            "_bound_encounter": True,
            "submitted_answer": str(option_id),
            "source": "released_practice",
            "idempotency_key": f"released-practice:{session_id}",
            "hints_used": len(result.get("hints", [])) if isinstance(result, dict) and isinstance(result.get("hints"), list) else 0,
            "attempt_number": 1,
            "time_spent_seconds": req.time_taken or 0,
            "verification_version": "released-practice-v1",
            "source_bank": released.get("source"),
        },
        award_reward=False,
        assessment_session_id=session_id,
    )
    await session.commit()
    return {
        "attempt_id": learning.get("event_id"),
        "passed": passed,
        "score": 10 if passed else 0,
        "feedback": (verdict or {}).get("feedback") if isinstance(verdict, dict) else None,
        "status": "formative_practice",
        "practice_session_id": str(session_id),
        "learning": {
            "event_id": learning.get("event_id"),
            "repair_id": learning.get("repair_id"),
            "mastery_after": learning.get("mastery_after"),
            "deduplicated": learning.get("deduplicated", False),
            "evidence_type": "independent" if learning.get("bkt_updated") else "assisted",
        },
    }


@router.get("/{question_id}")
async def get_question_detail(question_id: str, user=Depends(get_current_user)):
    q = await question_store.get_student_question(question_id)
    if q is None:
        raise HTTPException(404, "Question not available")
    return _student_question(q)


@router.get("/{question_id}/solution")
@router.get("/{question_id}/solution/progressive")
async def get_progressive_hints(question_id: str, hint_level: int = Query(1, ge=1, le=5),
                                user=Depends(get_current_user)):
    # Hints require an owned practice encounter and server-recorded hint usage.
    # A direct catalog URL must not bypass assessment assistance restrictions.
    raise HTTPException(409, "Open an authorized practice session to request hints")


@router.get("/{question_id}/solved")
async def check_if_solved(question_id: str, user=Depends(get_current_user), session=Depends(get_session)):
    from app.repositories.assessments import SolvedProblemRepository
    if await question_store.get_student_question(question_id, session=session) is None:
        raise HTTPException(404, "Question not available")
    solved = await SolvedProblemRepository(session).get_solved_problem_ids(UUID(str(user["id"])), [question_id])
    return {"solved": question_id in solved}
