"""
Indian Company Placement Mock Tests.
Company-specific aptitude, coding, and HR rounds matching real campus placement patterns.
"""
from datetime import datetime, timezone, timedelta
import random
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from app.middleware.auth import get_current_user
from app.data.indian_companies import (
    INDIAN_COMPANIES, get_all_companies, get_company_detail, get_company_mock_sections
)

router = APIRouter(prefix="/api/v1/indian-placement", tags=["indian-placement"])


@router.get("/companies")
async def list_indian_companies():
    """List all supported Indian companies with placement patterns."""
    return {"companies": get_all_companies()}


@router.get("/{company_id}")
async def get_company(company_id: str):
    """Get detailed company info including exam pattern, HR questions, tips, coding patterns."""
    detail = get_company_detail(company_id)
    if not detail:
        raise HTTPException(status_code=404, detail="Company not found")
    return detail


@router.get("/{company_id}/mock-config")
async def get_mock_config(company_id: str):
    """Get mock test configuration (sections, questions, time limits)."""
    sections = get_company_mock_sections(company_id)
    if not sections:
        raise HTTPException(status_code=404, detail="No mock test available for this company")
    company = INDIAN_COMPANIES.get(company_id.lower())
    return {
        "company": company["name"],
        "exam_pattern": company["exam_pattern"],
        "sections": sections,
    }


@router.get("/{company_id}/hr-questions")
async def get_hr_questions(company_id: str):
    """Get pattern-relevant HR/behavioral questions for this company (pattern alignment, never historically-asked claims)."""
    company = INDIAN_COMPANIES.get(company_id.lower())
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")
    return {
        "company": company["name"],
        "hr_questions": company.get("hr_questions", []),
        "tips": company.get("tips", []),
    }


@router.get("/{company_id}/coding-patterns")
async def get_coding_patterns(company_id: str):
    """Get pattern-relevant coding patterns for this company (pattern alignment, never historically-asked claims)."""
    company = INDIAN_COMPANIES.get(company_id.lower())
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")
    return {
        "company": company["name"],
        "coding_patterns": company.get("coding_patterns", []),
        "focus_areas": company.get("focus_areas", []),
    }


class StartPlacementTestRequest(BaseModel):
    company_id: str
    section_name: Optional[str] = None  # If None, start full mock


@router.post("/start-mock")
async def start_placement_mock(req: StartPlacementTestRequest, user=Depends(get_current_user)):
    """Start a company-specific placement mock test.
    Pulls verified questions from the in-memory canonical bank matching the
    company's pattern. Thin sections serve fewer real questions — no padding.
    """
    raise HTTPException(status_code=409, detail="Company mock tests are unavailable pending release review. Use released practice or assessments.")
