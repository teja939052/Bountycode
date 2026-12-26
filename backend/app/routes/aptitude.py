"""Compatibility surface for the retired in-memory aptitude API.

All durable aptitude work lives in ``/api/v1/aptitude-tests``. These aliases
remain registered so old clients receive an explicit migration response rather
than an empty history or a result graded from client-supplied questions.
"""

from fastapi import APIRouter, Depends, HTTPException

from app.middleware.auth import get_current_user
from app.routes.aptitude_tests import CATEGORIES, TEST_CONFIGS

router = APIRouter(prefix="/api/v1/aptitude", tags=["aptitude-compatibility"])


def _retired(endpoint: str) -> None:
    raise HTTPException(
        status_code=410,
        detail={
            "code": "aptitude_endpoint_retired",
            "message": f"{endpoint} moved to the PostgreSQL-backed aptitude-tests API",
            "canonical": "/api/v1/aptitude-tests",
        },
    )


@router.get("/categories")
async def get_categories(user=Depends(get_current_user)):
    return {
        "categories": [
            {
                "id": category_id,
                "name": definition["name"],
                "description": definition["description"],
            }
            for category_id, definition in CATEGORIES.items()
        ]
    }


@router.get("/configurations")
async def get_test_configurations(user=Depends(get_current_user)):
    return {"configurations": TEST_CONFIGS}


@router.post("/start")
async def start_legacy_test(user=Depends(get_current_user)):
    _retired("POST /api/v1/aptitude/start")


@router.post("/answer")
async def submit_legacy_answer(user=Depends(get_current_user)):
    _retired("POST /api/v1/aptitude/answer")


@router.post("/{test_id}/complete")
async def complete_legacy_test(test_id: str, user=Depends(get_current_user)):
    _retired(f"POST /api/v1/aptitude/{test_id}/complete")


@router.get("/history")
async def get_legacy_history(user=Depends(get_current_user)):
    _retired("GET /api/v1/aptitude/history")


@router.get("/stats")
async def get_legacy_stats(user=Depends(get_current_user)):
    _retired("GET /api/v1/aptitude/stats")


@router.get("/quick-{category}")
async def get_legacy_quick_test(category: str, user=Depends(get_current_user)):
    _retired(f"GET /api/v1/aptitude/quick-{category}")
