"""Reviewed formative visual metadata; no new grading or release authority.

Only the existing owned released-practice view can call this projection.
The source hash covers the visual metadata. Authored prose still requires
independent review; a structural validator does not prove absence of spoilers.
"""
from copy import deepcopy
import math
import re
from app.services.cognitive_lab import validate_question_lab, text

VERSION = "practice-visual-v1"
SEQUENCE_VERSION = "practice-visual-v2"
LAYOUTS = {"array", "flow", "relation", "timeline", "passage"}

def graphic(raw):
    """Only bounded, declarative geometry supported by the shared renderer."""
    if not isinstance(raw,dict):return None
    def number(x,low,high):
        return type(x) in (int,float) and low<=x<=high and math.isfinite(x)
    kind=raw.get("kind")
    if kind=="coordinates" and set(raw)=={"kind","x","y","extent"} and number(raw["extent"],1,10**9):
        e=raw["extent"]
        if number(raw["x"],-e,e) and number(raw["y"],-e,e):return deepcopy(raw)
    if kind=="clock" and set(raw)=={"kind","hour","minute"}:
        if number(raw["hour"],0,359.999999) and number(raw["minute"],0,359.999999):return deepcopy(raw)
    if kind=="indexed_array" and set(raw)=={"kind","label","items","changed"}:
        items,changed=raw["items"],raw["changed"]
        if (text(raw["label"],32) and isinstance(items,list) and 1<=len(items)<=24
                and all(text(v,40) for v in items) and isinstance(changed,list)
                and all(type(i) is int and 0<=i<len(items) for i in changed)
                and len(set(changed))==len(changed)):return deepcopy(raw)
    if kind=="network" and set(raw)=={"kind","nodes","edges","directed"}:
        nodes,edges=raw["nodes"],raw["edges"]
        if (type(raw["directed"]) is not bool or not isinstance(nodes,list) or not 1<=len(nodes)<=12
                or not isinstance(edges,list) or len(edges)>24):return None
        ids=set()
        for n in nodes:
            if (not isinstance(n,dict) or set(n) not in ({"id","label","x","y"},{"id","label","x","y","status"})
                    or not isinstance(n["id"],str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,40}",n["id"])
                    or n["id"] in ids or not text(n["label"],32)
                    or not number(n["x"],20,340) or not number(n["y"],20,190)
                    or n.get("status","idle") not in ("idle","active","checked","match")):return None
            ids.add(n["id"])
        pairs=set()
        for e in edges:
            if (not isinstance(e,dict) or set(e)!={"from","to"}
                    or not isinstance(e["from"],str) or not isinstance(e["to"],str)
                    or e["from"] not in ids or e["to"] not in ids or (e["from"],e["to"]) in pairs):return None
            pairs.add((e["from"],e["to"]))
        return deepcopy(raw)
    return None

def frame(raw):
    keys={"layout","cells","caption"}
    if not isinstance(raw, dict) or set(raw) not in (keys,keys|{"visual"}):
        return None
    if "visual" in raw and graphic(raw["visual"]) is None:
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

def sequence(raw, *, limit=80):
    """Bound a display sequence; reject unknown fields in every frame."""
    if not isinstance(raw,list) or not 1<=len(raw)<=limit:
        return None
    frames=[frame(value) for value in raw]
    return frames if all(value is not None for value in frames) else None


def validate_visual_bundle(visual, authored, *, expected_status="HUMAN_REVIEWED"):
    """Validate geometry without granting review or release authority.

    V2 preserves all source frames and nullable hint positions. The existing
    V1 projection remains compatible. Solution material never enters the
    public or pre-answer projection, including the new narrative sequence.
    """
    common={"version","review_status","neutral","hints","solution"}
    if not isinstance(visual,dict) or visual.get("review_status")!=expected_status:
        return None
    version=visual.get("version")
    if version==VERSION:
        if set(visual)!=common:return None
    elif version==SEQUENCE_VERSION:
        if set(visual)!=common|{"solution_sequence"}:return None
    else:return None
    raw_hints=visual["hints"]
    if (not isinstance(raw_hints,list) or not isinstance(authored,list)
        or len(raw_hints)!=len(authored) or len(raw_hints)>6
        or any(not isinstance(h,str) or not h.strip() for h in authored)):
        return None
    validator=frame if version==VERSION else lambda value:sequence(value,limit=16)
    neutral=validator(visual["neutral"])
    hints=[validator(h) if h is not None else None for h in raw_hints]
    if not neutral or any(raw is not None and parsed is None for raw,parsed in zip(raw_hints,hints)):
        return None
    solution=None
    if visual["solution"] is not None:
        solution=validate_question_lab(visual["solution"])
        if solution is None:return None
    if version==VERSION:
        return {"neutral":neutral,"hints":hints,"solution":deepcopy(solution)}
    narrative=sequence(visual["solution_sequence"]) if visual["solution_sequence"] is not None else None
    if visual["solution_sequence"] is not None and narrative is None:return None
    return {"neutral":neutral[0],"hints":[h[0] if h else None for h in hints],
            "solution":deepcopy(solution),"neutral_sequence":neutral,
            "hint_sequences":hints,"solution_sequence":narrative}


def practice_visuals(q, *, hints_used, answered, hint_indices=None):
    if not isinstance(q,dict) or type(hints_used) is not int or hints_used < 0:
        return None
    if (q.get("assessment_only") is not False or q.get("format") not in ("single", "code")
            or q.get("trust_status") != "TRUSTED" or q.get("serving_status") != "PUBLISHED"
            or "cognitive_protocol" in q or "cognitive_check" in q):
        return None
    bundle = validate_visual_bundle(q.get("practice_visuals"), q.get("hints"))
    if bundle is None:
        return None
    neutral, hints, solution = bundle["neutral"], bundle["hints"], bundle["solution"]
    # No answer-bearing lab before a persisted accepted formative attempt.
    indices = list(range(len(hints))) if hint_indices is None else hint_indices
    if not isinstance(indices, list) or any(type(i) is not int or not 0 <= i < len(hints) for i in indices):
        return None
    result={"neutral":neutral,"hints":[frame(hints[i]) if hints[i] is not None else None for i in indices[:hints_used]]}
    if "neutral_sequence" in bundle:
        result["neutral_sequence"]=bundle["neutral_sequence"]
        result["hint_sequences"]=[bundle["hint_sequences"][i] for i in indices[:hints_used]]
        if answered is True and bundle["solution_sequence"] is not None:
            result["solution_sequence"]=bundle["solution_sequence"]
    if answered is True and solution is not None:
        result["solution"]=deepcopy(solution)
    return result
