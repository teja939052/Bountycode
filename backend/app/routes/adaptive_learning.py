"""Legacy adaptive URLs are aliases of canonical diagnostic/Study handlers."""
from fastapi import APIRouter
from app.routes import diagnostic

router = APIRouter(prefix="/api/v1/adaptive", tags=["adaptive"])

for path, handler in (
    ("/skills", diagnostic.get_skill_assessment),
    ("/skill-assessment", diagnostic.get_skill_assessment),
    ("/weak-areas", diagnostic.get_weak_areas),
    ("/daily-plan", diagnostic.get_daily_plan),
    ("/recommendations", diagnostic.get_recommendations),
    ("/learning-path", diagnostic.get_learning_path),
    ("/readiness", diagnostic.get_readiness),
):
    router.add_api_route(path, handler, methods=["GET"])
router.add_api_route("/activity", diagnostic.record_activity, methods=["POST"])
