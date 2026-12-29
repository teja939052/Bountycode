"""Authenticated public question catalog. Grading keys stay server-side."""
from typing import Optional, Literal
from pydantic import BaseModel, Field
from app.services import released_practice, released_assessment
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query

from app.database import get_session
from app.middleware.auth import get_current_user
from app.services import question_store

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
    domain: Optional[Literal["aptitude", "reasoning", "verbal"]] = None,
    order: Literal["catalog", "curriculum"] = "catalog",
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=100),
):
    query = {k: v for k, v in {"topic": topic, "difficulty": difficulty,
                              "company": company, "type": type, "format": format, "pattern": pattern, "skill_id": skill_id, "domain": domain}.items() if v is not None}
    questions = await question_store.find(query)
    if order == "curriculum":
        from app.services.curriculum_sequence import load_curriculum_sequence
        sequence = await load_curriculum_sequence()
        questions = sorted(questions, key=lambda q: (sequence.get(q.get("skill_id"), {}).get("rank", 999999), q["id"]))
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
async def get_question_filters(user=Depends(get_current_user), domain: Optional[Literal["aptitude", "reasoning", "verbal"]] = None):
    items = await question_store.find({"domain": domain, "format": "single"}) if domain else await question_store.load_all_trusted()
    return {"companies": sorted({c for q in items for c in q["companies"]}),
            "topics": sorted({q["topic"] for q in items}),
            "difficulties": sorted({q["difficulty"] for q in items}),
            "types": sorted({q["type"] for q in items})}


@router.get("/subject/{domain}")
async def get_subject_catalog(domain: Literal["aptitude", "reasoning", "verbal"], user=Depends(get_current_user)):
    from app.services.subject_catalog import summarize_subject
    from app.services.curriculum_sequence import load_curriculum_sequence
    return summarize_subject(domain, await question_store.find({"domain": domain, "format": "single"}), await load_curriculum_sequence())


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
