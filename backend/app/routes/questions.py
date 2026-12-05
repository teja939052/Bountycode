"""Authenticated public question catalog. Grading keys stay server-side."""
from typing import Optional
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
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=100),
):
    query = {k: v for k, v in {"topic": topic, "difficulty": difficulty,
                              "company": company, "type": type, "format": format}.items() if v is not None}
    questions = await question_store.find(query)
    total = len(questions)
    return {"questions": questions[(page-1)*limit:page*limit], "total": total,
            "page": page, "pages": (total+limit-1)//limit}


# Static paths must precede the parameterized detail path.
@router.get("/filters")
async def get_question_filters(user=Depends(get_current_user)):
    items = await question_store.load_all_trusted()
    return {"companies": sorted({c for q in items for c in q["companies"]}),
            "topics": sorted({q["topic"] for q in items}),
            "difficulties": sorted({q["difficulty"] for q in items}),
            "types": sorted({q["type"] for q in items})}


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
