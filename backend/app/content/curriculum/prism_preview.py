"""Unreleased PRISM teaching adapter; never an independent grader or release source."""
from pathlib import Path
from functools import lru_cache
import re
from app.content.lesson_package import LessonPackage, validate_lesson_package
from app.content.curriculum.prism_models import (
    quantitative_model, valid_arrangements, arithmetic_series_next,
)
from app.services.percentage_engine import scenario, scene, number, diagnose, probe, evaluate_probe, hint, trace, display
from app.content.curriculum.prism_evidence import evidence_frames, evidence_source
from app.content.curriculum.prism_models import evidence_span

PREFIX = "prism-preview."
ROOT = Path(__file__).resolve().parents[1] / "lesson_candidates" / "prism"

@lru_cache(maxsize=64)
def _load(original):
    file = ROOT / (original + ".json")
    if not file.is_file():
        return None
    package = LessonPackage.model_validate_json(file.read_text(encoding="utf-8"))
    if package.schema_version != 1 or package.lesson_id != original or validate_lesson_package(package, skill_ids=set()):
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

def teaching_view(parameters, *, reveal_sequence_next=False, reveal_reasoning_models=False):
    """Only called after a formative response is committed. No user-defined fixtures."""
    p = parameters
    model = p.get("model_inputs", {})
    recipe = p.get("presentation_recipe")
    if recipe == "quantitative_state":
        if not reveal_reasoning_models:
            return {"kind": "evidence", "evidence_frames": [{
                "layout": "relation", "caption": "Commit your prediction before viewing the worked quantitative trace.",
                "cells": [{"label": "Model", "value": model.get("model_name", "Quantitative model")}],
            }]}
        states = quantitative_model(p["model_key"], model)
        contrast = p.get("contrast_inputs")
        return {"kind": "quantitative", "states": states,
                "contrast": quantitative_model(p["model_key"], contrast) if contrast else []}
    if recipe == "constraint_board":
        if not reveal_reasoning_models:
            clues = model.get("constraints", [])
            return {"kind": "evidence", "evidence_frames": [{
                "layout": "relation", "caption": "Commit your predicted arrangement before viewing the solver trace.",
                "cells": [{"label": f"Clue {index + 1}", "value": str(clue)} for index, clue in enumerate(clues)],
            }]}
        boards = valid_arrangements(model["entities"], model["seats"], model["constraints"])
        raw_contrasts = model.get("contrast_cases")
        if not isinstance(raw_contrasts, list):
            legacy = p.get("contrast_inputs")
            raw_contrasts = ([{"label": "Contrast case", **legacy}] if isinstance(legacy, dict) else [])
        contrasts = []
        for item in raw_contrasts[:4]:
            if not isinstance(item, dict):
                continue
            case = {key: item[key] for key in ("entities", "seats", "constraints") if key in item}
            try:
                contrast_boards = valid_arrangements(case["entities"], case["seats"], case["constraints"])
            except (KeyError, TypeError, ValueError):
                continue
            contrasts.append({"label": str(item.get("label", "Contrast case")),
                              "count": len(contrast_boards), "boards": contrast_boards[:8]})
        count = contrasts[0]["count"] if contrasts else None
        return {"kind": "constraint", "count": len(boards), "boards": boards[:8],
                "contrast_count": count, "contrasts": contrasts}
    if p.get("problem_type") == "successive_percentage":
        s = scenario(p["base_value"], p["first_change"], -p["second_change"])
        return {"kind": "percentage", **scene(s, 2)}
    if p.get("problem_type") == "reverse_successive_percentage":
        if not reveal_reasoning_models:
            return {"kind": "evidence", "evidence_frames": [{
                "layout": "relation", "caption": "Commit a prediction before reversing the percentage changes.",
                "cells": [{"label": "Given final quantity", "value": str(p["final_value"])}],
            }]}
        a, b = number(p["first_change"]), number(p["second_change"])
        original = number(p["final_value"]) / ((1+a/100)*(1+b/100))
        return {"kind": "quantitative", "states": [{"label": "Original quantity", "value": str(original)}]}
    if recipe == "reasoning_evidence" and "terms" in model:
        terms = model["terms"]
        next_term = arithmetic_series_next(terms)
        differences = [right - left for left, right in zip(terms, terms[1:])]
        states = [{"label": f"Observed term {index + 1}", "value": str(value)}
                  for index, value in enumerate(terms)]
        states.extend({"label": f"Difference {index + 1} → {index + 2}", "value": str(value)}
                      for index, value in enumerate(differences))
        if reveal_sequence_next:
            states.append({"label": "Next term under the stated constant-difference rule", "value": str(next_term)})
        return {"kind": "quantitative", "states": states}
    return {"kind": "evidence", "evidence_frames": evidence_frames(
        p, reveal_reasoning_models=reveal_reasoning_models
    ), "message": "Compare your reasoning with the authored hint. This response is not automatically graded."}

def _percentage_prediction(step):
    p=step["simulation_parameters"]
    return step.get("title")=="Predict" and p.get("problem_type")=="successive_percentage"

def _percentage_commit(step, payload):
    p=step["simulation_parameters"]
    s=scenario(p["base_value"],p["first_change"],-p["second_change"])
    try:
        answer=number(payload.get("prism_numeric"))
        if not isinstance(payload.get("prism_numeric"),str):
            raise ValueError("numeric response required")
        result=diagnose(s,payload["prism_numeric"])
    except (ValueError,TypeError):
        return None,"prism_numeric_required"
    if result["correct"]:
        return {"committed":True,"view":{**teaching_view(p),"message":"Your numerical prediction matches the model. This is formative only."}},None
    return {"committed":True,"phase":"probe","scenario":s,"answer":str(answer),"candidates":result["candidates"],
            "view":{"kind":"diagnostic","diagnostic":probe(s),"message":"The prediction differs. A short probe can help distinguish the changing-base misconception from other errors."}},None

def _percentage_followup(state, action, payload):
    s=state["scenario"]
    try:
        numeric=number(payload.get("prism_numeric"))
        if not isinstance(payload.get("prism_numeric"),str):
            raise ValueError("numeric response required")
    except (ValueError,TypeError):
        return None,"prism_numeric_required"
    if action=="prism_probe" and state["phase"]=="probe":
        if display(numeric) not in probe(s)["options"]:
            return None,"prism_probe_option_required"
        outcome=evaluate_probe(s,payload["prism_numeric"],state["candidates"])
        fresh=scenario(240,25,10)
        return {**state,"phase":"retest","probe_outcome":outcome,"retest":fresh,
                "view":{"kind":"repair","message":hint(s,2),"probe_outcome":outcome,
                        "retest":{"base":fresh["base"],"rates":fresh["rates"]}}},None
    if action=="prism_retest" and state["phase"]=="retest":
        fresh=state["retest"]; matched=numeric==trace(fresh)[-1]
        return {**state,"phase":"reviewed","view":{"kind":"percentage",**scene(fresh,2),
                "message":("Fresh formative practice matches the model." if matched else "Compare the fresh practice answer with the worked trace.")+" This is not independent evidence or a resolved repair mission."}},None
    return None,"prism_action_not_allowed"

def check_action(step, state, action, payload):
    """Two explicit checkpoints; invalid calls do not consume an attempt."""
    if payload.get("prism_step_id") != step["id"]:
        return None, "prism_stale_step"
    if action == "prism_commit" and state is None:
        response = payload.get("prism_response")
        if not isinstance(response, str) or not response.strip() or len(response) > 1000:
            return None, "prism_response_required"
        parameters=step["simulation_parameters"]
        source=evidence_source(parameters) if parameters.get("presentation_recipe")=="language_evidence" else None
        present=any(key in payload for key in ("prism_evidence_start","prism_evidence_end","prism_evidence_quote"))
        required=bool(source and step.get("title")=="Discover")
        if present or required:
            if not source:
                return None, "prism_evidence_invalid"
            try:
                valid=evidence_span(source,payload.get("prism_evidence_start"),payload.get("prism_evidence_end"),payload.get("prism_evidence_quote"))
            except ValueError:
                valid=False
            if not valid:
                return None, "prism_evidence_invalid"
        options = step.get("options")
        if options and payload.get("selected_option_id") not in {o["id"] for o in options}:
            return None, "prism_choice_required"
        if _percentage_prediction(step):
            return _percentage_commit(step,payload)
        reveal_sequence_next = step.get("title") not in {"Feel", "Discover"}
        return {"committed": True, "view": teaching_view(
            step["simulation_parameters"], reveal_sequence_next=reveal_sequence_next,
            reveal_reasoning_models=reveal_sequence_next,
        )}, None
    if state and state.get("phase") in {"probe","retest"}:
        return _percentage_followup(state,action,payload) if action in {"prism_probe","prism_retest"} else (None,"prism_followup_required")
    if action == "prism_continue" and state and state.get("committed"):
        return state, None
    return None, "prism_action_not_allowed"
