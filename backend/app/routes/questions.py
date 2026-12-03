"""Read-only student question catalog. Grading remains with canonical attempt services."""
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional
from uuid import UUID
from app.middleware.auth import get_current_user
from app.database import get_session
from app.services.released_question_catalog import load_released_questions, public_question

router = APIRouter(prefix="/api/v1/questions", tags=["questions"])

def _companies(row):
    value = row.get("companies", row.get("company", []))
    return [value] if isinstance(value, str) else value if isinstance(value, list) else []

@router.get("/browse")
async def browse_questions(
    user=Depends(get_current_user),
    topic: Optional[str] = Query(None),
    difficulty: Optional[str] = Query(None),
    company: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=100),
):
    rows = await load_released_questions()
    rows = [r for r in rows if (topic is None or r.get("topic") == topic)
            and (difficulty is None or r.get("difficulty") == difficulty)
            and (company is None or company.casefold() in
                 {str(c).casefold() for c in _companies(r)})]
    total = len(rows)
    return {"questions": [public_question(r) for r in rows[(page-1)*limit:page*limit]],
            "total": total, "page": page, "pages": (total+limit-1)//limit}

@router.get("/filters")
async def get_question_filters(user=Depends(get_current_user)):
    rows = await load_released_questions()
    return {"companies": sorted({str(c) for r in rows for c in _companies(r)}),
            "topics": sorted({str(r["topic"]) for r in rows if r.get("topic")}),
            "difficulties": sorted({str(r["difficulty"]) for r in rows if r.get("difficulty")}),
            "types": sorted({str(r["type"]) for r in rows if r.get("type")})}

async def _get(question_id):
    row = next((r for r in await load_released_questions() if r["id"] == question_id), None)
    if row is None:
        raise HTTPException(status_code=404, detail="Released question not found")
    return row

@router.get("/{question_id}")
async def get_question_detail(question_id: str, user=Depends(get_current_user)):
    return public_question(await _get(question_id))

@router.get("/{question_id}/solution")
@router.get("/{question_id}/solution/progressive")
async def get_progressive_hints(question_id: str, hint_level: int = Query(1, ge=1, le=5),
                                user=Depends(get_current_user)):
    await _get(question_id)
    # A hint must be attached to a server-owned encounter and counted as assistance.
    # Legacy GET requests cannot prove that binding.
    raise HTTPException(status_code=409, detail="Request hints within a server-owned practice encounter")

@router.get("/{question_id}/solved")
async def check_if_solved(question_id: str, user=Depends(get_current_user)):
    await _get(question_id)
    from app.repositories.assessments import SolvedProblemRepository
    async with get_session() as session:
        solved = await SolvedProblemRepository(session).get_by_user_and_question(UUID(str(user["id"])), question_id)
    return {"solved": bool(solved)}
