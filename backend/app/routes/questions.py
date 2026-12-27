"""Authenticated public question catalog. Grading keys stay server-side."""
from typing import Optional
from pydantic import BaseModel, Field
from app.services import released_practice, released_assessment
from uuid import UUID, NAMESPACE_URL, uuid5
from fastapi import APIRouter, Depends, HTTPException, Query

from app.database import get_session
from app.middleware.auth import get_current_user
from app.services import question_store
from app.services.coding_submission import CodingSubmissionService
from app.services.question_visual_binding import bind_question_visualization

router = APIRouter(prefix="/api/v1/questions", tags=["questions"])


@router.get("/browse")
async def browse_questions(
    user=Depends(get_current_user),
    topic: Optional[str] = Query(None),
    difficulty: Optional[str] = Query(None),
    company: Optional[str] = Query(None),
    type: Optional[str] = Query(None),
    format: Optional[str] = Query(None),
    pattern: Optional[str] = Query(None),
    skill_id: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=100),
):
    query = {k: v for k, v in {"topic": topic, "difficulty": difficulty,
                              "company": company, "type": type, "format": format, "pattern": pattern, "skill_id": skill_id}.items() if v is not None}
    questions = await question_store.find(query)
    total = len(questions)
    return {"questions": questions[(page-1)*limit:page*limit], "total": total,
            "page": page, "pages": (total+limit-1)//limit}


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
    candidate = {
        "domain": question.get("domain") or question.get("topic") or "",
        "pattern": question.get("pattern"),
        "canonical_skill_id": question.get("skill_id") or question.get("canonical_skill_id"),
        "mapping": question.get("mapping") if isinstance(question.get("mapping"), dict) else {},
        "payload": question,
    }
    visual = bind_question_visualization(candidate)
    return {
        "question": question,
        "visualization": visual,
        "workspace": {
            "version": "question-workspace-v1",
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
    await session.commit()
    review = result.get("review") if isinstance(result, dict) else None
    verdict = result.get("result") if isinstance(result, dict) else None
    return {
        "attempt_id": None,
        "passed": bool(isinstance(review, dict) and review.get("correct")),
        "score": 10 if isinstance(review, dict) and review.get("correct") else 0,
        "feedback": (verdict or {}).get("feedback") if isinstance(verdict, dict) else None,
        "status": "formative_practice",
        "practice_session_id": str(session_id),
    }


@router.get("/{question_id}")
async def get_question_detail(question_id: str, user=Depends(get_current_user)):
    q = await question_store.get_student_question(question_id)
    if q is None:
        raise HTTPException(404, "Question not available")
    return q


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
