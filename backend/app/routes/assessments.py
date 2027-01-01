"""Authenticated read-only staged role definitions; canonical checks are separate.

Do not convert unreviewed staged definitions into official sessions, scores,
or readiness. The old in-memory grader is not a fallback. Source question and
rubric data remains private pending the canonical release pipeline.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Any, Dict

from app.middleware.auth import get_current_user
from app.services.assessment_engine import AssessmentEngine, engine as assessment_engine

router = APIRouter(prefix="/api/v1/assessments", tags=["assessments"],
                   dependencies=[Depends(get_current_user)])

BLOCKED = "Legacy staged assessments are unavailable pending reviewed canonical grading and persistence."


def get_engine() -> AssessmentEngine:
    return assessment_engine


class StageAnswerBody(BaseModel):
    session_id: str = Field(..., min_length=4, max_length=200)
    answer: Dict[str, Any] = Field(default_factory=dict)


@router.post("/start/{definition_id}", deprecated=True)
async def start_assessment(
    definition_id: str,
    ai_mode: str = Query("prohibited", description="Legacy AI mode"),
):
    raise HTTPException(status_code=503, detail=BLOCKED)


@router.post("/submit/{stage_name}", deprecated=True)
async def submit_stage_answer(stage_name: str, body: StageAnswerBody):
    raise HTTPException(status_code=503, detail=BLOCKED)


@router.get("/report", deprecated=True)
async def get_assessment_report(session_id: str = Query(..., min_length=4, max_length=200)):
    raise HTTPException(status_code=503, detail=BLOCKED)


def _summary(definition):
    return {
        "id": definition.id,
        "role": definition.role,
        "level": definition.level,
        "duration_minutes": definition.duration_minutes,
        "competencies": list(definition.competencies),
        "stages_count": len(definition.stages),
        "available": False,
        "status": "blocked_pending_canonical_review",
    }


@router.get("/definitions")
async def list_definitions(engine: AssessmentEngine = Depends(get_engine)):
    return {"definitions": [_summary(d) for d in engine.definitions.values()]}


@router.get("/definitions/{definition_id}")
async def get_definition(definition_id: str, engine: AssessmentEngine = Depends(get_engine)):
    definition = engine.get_definition(definition_id)
    if not definition:
        raise HTTPException(status_code=404, detail="Assessment definition not found")
    # Metadata-only projection; raw questions and rubrics are not release DTOs.
    return {**_summary(definition), "stages": [
        {key: stage.get(key) for key in ("stage", "type", "points", "allowed_ai_mode")}
        for stage in definition.stages
    ]}
