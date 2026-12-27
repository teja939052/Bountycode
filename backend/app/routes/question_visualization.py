"""Student-facing deterministic visual question route."""

from fastapi import APIRouter, HTTPException

from app.services.question_visualization import (
    QuestionVisualization,
    VisualizationError,
    VisualizationRequest,
    build_visualization,
)

router = APIRouter(prefix="/api/v1/question-visualization", tags=["question-visualization"])


@router.post("/generate", response_model=QuestionVisualization)
async def generate_question_visualization(req: VisualizationRequest) -> QuestionVisualization:
    """Return an ordered deterministic trace for a supported canonical pattern."""

    try:
        return build_visualization(req)
    except VisualizationError as exc:
        # Unsupported patterns and invalid parameters are explicit API states;
        # neither is represented as an empty successful visualization.
        raise HTTPException(status_code=422, detail=exc.as_detail()) from exc


# Compatibility name for callers that use the existing visualization route's
# function naming convention.  This is the same registered endpoint.
generate_visualization = generate_question_visualization
