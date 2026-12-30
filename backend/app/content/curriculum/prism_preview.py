"""Unreleased PRISM teaching adapter; never an independent grader or release source."""
from pathlib import Path
from functools import lru_cache
import re
from app.content.lesson_package import LessonPackage, validate_lesson_package
from app.content.curriculum.prism_models import (
    quantitative_model, valid_arrangements, arithmetic_series_next,
)
from app.services.percentage_engine import scenario, scene, number

PREFIX = "prism-preview."
ROOT = Path(__file__).resolve().parents[1] / "lesson_candidates" / "prism"

@lru_cache(maxsize=64)
def _load(original):
    file = ROOT / (original + ".json")
    if not file.is_file():
        return None
    package = LessonPackage.model_validate_json(file.read_text(encoding="utf-8"))
    if package.lesson_id != original or validate_lesson_package(package, skill_ids=set()):
        return None
    if any(a.scored or a.assessment_ref for a in package.activities):
        return None
    return package

def resolve_preview(slug):
    from app.content.lesson_access import preview_enabled
    from app.content.curriculum_quarantine import is_servable
    if not preview_enabled() or not slug.startswith(PREFIX):
        return None
    original = slug[len(PREFIX):]
    if not re.fullmatch(r"[a-z0-9_.]+", original) or not is_servable(original):
        return None
    package = _load(original)
    if package is None:
        return None
    steps = []
    for i, activity in enumerate(package.activities):
        p = activity.parameters
        steps.append({
            "id": f"{slug}_step_{i}", "title": activity.personalization_metadata.get("golden_stage", activity.id),
            "step_type": "interactive", "instructional_intent": activity.intent,
            "content": activity.objective, "prompt": p.get("question", p.get("prompt", activity.objective)),
            "options": p.get("options"), "hints": activity.hints,
            "simulation_parameters": p, "prism_preview": True,
        })
    return {"id": slug, "slug": slug, "title": package.title,
            "canonical_skill": package.skill_id, "content_version": package.content_version,
            "estimated_minutes": package.estimated_minutes, "steps": steps, "diamonds": 0}

def teaching_view(parameters):
    """Only called after a formative response is committed. No user-defined fixtures."""
    p = parameters
    model = p.get("model_inputs", {})
    recipe = p.get("presentation_recipe")
    if recipe == "quantitative_state":
        states = quantitative_model(p["model_key"], model)
        contrast = p.get("contrast_inputs")
        return {"kind": "quantitative", "states": states,
                "contrast": quantitative_model(p["model_key"], contrast) if contrast else []}
    if recipe == "constraint_board":
        boards = valid_arrangements(model["entities"], model["seats"], model["constraints"])
        contrast = p.get("contrast_inputs")
        count = None
        if contrast:
            count = len(valid_arrangements(contrast["entities"], contrast["seats"], contrast["constraints"]))
        return {"kind": "constraint", "count": len(boards), "boards": boards[:8], "contrast_count": count}
    if p.get("problem_type") == "successive_percentage":
        s = scenario(p["base_value"], p["first_change"], -p["second_change"])
        return {"kind": "percentage", **scene(s, 2)}
    if p.get("problem_type") == "reverse_successive_percentage":
        a, b = number(p["first_change"]), number(p["second_change"])
        original = number(p["final_value"]) / ((1+a/100)*(1+b/100))
        return {"kind": "quantitative", "states": [{"label": "Original quantity", "value": str(original)}]}
    if recipe == "reasoning_evidence" and "terms" in model:
        return {"kind": "quantitative", "states": [{"label": "Next term under constant-difference rule", "value": str(arithmetic_series_next(model["terms"]))}]}
    return {"kind": "reflection", "message": "Compare your reasoning with the authored hint. This response is not automatically graded."}

def check_action(step, state, action, payload):
    """Two explicit checkpoints; invalid calls do not consume an attempt."""
    if payload.get("prism_step_id") != step["id"]:
        return None, "prism_stale_step"
    if action == "prism_commit" and state is None:
        response = payload.get("prism_response")
        if not isinstance(response, str) or not response.strip() or len(response) > 1000:
            return None, "prism_response_required"
        options = step.get("options")
        if options and payload.get("selected_option_id") not in {o["id"] for o in options}:
            return None, "prism_choice_required"
        return {"committed": True, "view": teaching_view(step["simulation_parameters"])}, None
    if action == "prism_continue" and state and state.get("committed"):
        return state, None
    return None, "prism_action_not_allowed"
