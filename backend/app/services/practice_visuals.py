"""Reviewed formative visual metadata; no new grading or release authority.

Only the existing owned released-practice view can call this projection.
The source hash covers the visual metadata. Authored prose still requires
independent review; a structural validator does not prove absence of spoilers.
"""
from copy import deepcopy
from app.services.cognitive_lab import validate_lab, text

VERSION = "practice-visual-v1"
LAYOUTS = {"array", "flow", "relation", "timeline", "passage"}

def frame(raw):
    if not isinstance(raw, dict) or set(raw) != {"layout", "cells", "caption"}:
        return None
    if not isinstance(raw["layout"], str) or raw["layout"] not in LAYOUTS or not text(raw["caption"], 500):
        return None
    cells = raw["cells"]
    if not isinstance(cells,list) or not 1 <= len(cells) <= 12:
        return None
    if any(not isinstance(c,dict) or set(c)!={"label","value"} or not text(c["label"],80)
           or not text(c["value"],180) for c in cells):
        return None
    if len({c["label"] for c in cells}) != len(cells):
        return None
    return deepcopy(raw)

def validate_visual_bundle(q):
    """Private, structural review-tool validation; does not authorize serving.

    May contain answer-bearing material. Never return this from an API or
    publish it to the CDN. The release/attempt boundary remains below.
    """
    if not isinstance(q, dict):
        return None
    visual = q.get("practice_visuals")
    if (not isinstance(visual,dict) or set(visual)!={"version","review_status","neutral","hints","solution"}
            or visual["version"]!=VERSION or visual["review_status"]!="HUMAN_REVIEWED"):
        return None
    neutral = frame(visual["neutral"])
    hints = visual["hints"]
    authored = q.get("hints")
    if (not neutral or not isinstance(hints,list) or not isinstance(authored,list)
            or len(hints)!=len(authored) or len(hints)>6
            or any(not isinstance(h,str) or not h.strip() for h in authored)
            or any(h is not None and frame(h) is None for h in hints)):
        return None
    # A reviewed frame-only question may use the separate post-answer
    # walkthrough contract. Do not invent a second interactive scenario.
    # Malformed non-null labs still invalidate the visual bundle.
    solution = None
    if visual["solution"] is not None:
        solution = validate_lab(visual["solution"])
        if solution is None:
            return None
    return {"neutral": neutral, "hints": deepcopy(hints), "solution": solution}


def practice_visuals(q, *, hints_used, answered):
    if not isinstance(q,dict) or type(hints_used) is not int or hints_used < 0:
        return None
    if (q.get("assessment_only") is not False or q.get("format") != "single"
            or q.get("trust_status") != "TRUSTED" or q.get("serving_status") != "PUBLISHED"
            or "cognitive_protocol" in q or "cognitive_check" in q):
        return None
    bundle = validate_visual_bundle(q)
    if bundle is None:
        return None
    neutral, hints, solution = bundle["neutral"], bundle["hints"], bundle["solution"]
    # No answer-bearing lab before a persisted accepted formative attempt.
    result={"neutral":neutral,"hints":[frame(h) if h is not None else None for h in hints[:max(0,hints_used)]]}
    if answered is True and solution is not None:
        result["solution"]=deepcopy(solution)
    return result
