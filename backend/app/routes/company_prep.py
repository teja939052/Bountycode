"""Company blueprint and released practice catalog views."""
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional
from app.middleware.auth import get_current_user
from app.data.company_blueprints import company_blueprints
from app.services.released_question_catalog import load_released_questions, public_question
from app.services.readiness_engine import calculate_target_readiness_for_company

router = APIRouter(prefix="/api/v1/company-prep", tags=["company-prep"])
BLUEPRINTS = company_blueprints.get("company_blueprints", {})

def _resolve(company):
    for key, bp in BLUEPRINTS.items():
        if company.casefold() in {key.casefold(), str(bp.get("name", "")).casefold()}:
            return key, bp
    raise HTTPException(status_code=404, detail="Company blueprint not found")

@router.get("/blueprints")
async def list_blueprints():
    return {"blueprints": [{**bp, "id": key} for key, bp in BLUEPRINTS.items()]}

@router.get("/blueprints/{company_name}")
async def get_blueprint(company_name: str):
    key, bp = _resolve(company_name)
    return {**bp, "id": key}

@router.get("/{company}/questions")
async def company_questions(company: str, difficulty: Optional[str] = Query(None),
                            limit: int = Query(50, ge=1, le=100), user=Depends(get_current_user)):
    key, bp = _resolve(company)
    names = {key.casefold(), str(bp.get("name", "")).casefold()}
    rows = []
    for q in await load_released_questions():
        companies = q.get("companies", q.get("company", []))
        if isinstance(companies, str):
            companies = [companies]
        if not isinstance(companies, list):
            continue
        if names.intersection(str(c).casefold() for c in companies) and (difficulty is None or q.get("difficulty") == difficulty):
            rows.append(public_question(q))
    return {"company": key, "questions": rows[:limit], "count": len(rows), "difficulty": difficulty}

@router.get("/{company}/readiness")
async def company_readiness(company: str, role: str = "sde", user=Depends(get_current_user)):
    key, bp = _resolve(company)
    result = await calculate_target_readiness_for_company(str(user["id"]), key, role)
    return {"company": key, "blueprint": bp.get("name", key), **result}

@router.post("/{company}/start-assessment")
async def start_company_assessment(company: str, user=Depends(get_current_user)):
    _resolve(company)
    raise HTTPException(status_code=409, detail="Use the canonical OA session start endpoint; no assessment was created")
