"""Public, formative scene projections for non-numeric PRISM teaching.
No semantic grade, canonical question key, or diagnosis is asserted.
"""
from math import isqrt
from app.content.curriculum.prism_models import arithmetic_series_next

def frame(caption, cells, layout="relation", visual=None):
    result = {"caption":caption, "layout":layout, "cells":[{"label":str(k),"value":str(v)} for k,v in cells]}
    if visual is not None:
        result["visual"]=visual
    return result

def evidence_source(parameters):
    model = parameters.get("model_inputs") or {}
    for k in ("passage","sentence","message"):
        if isinstance(model.get(k), str):
            return model[k]
    stimulus = parameters.get("stimulus")
    return stimulus if isinstance(stimulus,str) and stimulus else None

def evidence_frames(parameters):
    model=parameters.get("model_inputs") or {}
    recipe=parameters.get("presentation_recipe")
    source=evidence_source(parameters)
    if recipe=="language_evidence":
        if model.get("rows") and model.get("columns"):
            return [frame("Read the memo separately from the records.",[("Memo",model["passage"])],"passage"),
                    *[frame("Read one record without assuming missing values.",zip(model["columns"],row),"array") for row in model["rows"]]]
        if "sentences" in model:
            return [frame("Compare sentence links, not a guessed unique ordering.",model["sentences"].items(),"passage"),
                    frame("Test the explicit ordering constraints.",[(f"Constraint {i+1}",c) for i,c in enumerate(model["constraints"])],"flow")]
        if "earlier_event" in model:
            return [frame("Place the earlier event before the past reference.",[("Earlier event",model["earlier_event"]),("Later reference",model["past_reference"])],"timeline")]
        if "head" in model:
            return [frame("Separate the head noun from nearby nouns.",[("Head",model["head"]),("Intervening phrase",model["intervening"]),("Sentence",model["sentence"])],"passage")]
        if source:
            fields=[("Evidence",source)]
            if "target" in model: fields.append(("Target word",model["target"]))
            result=[frame("Inspect the original evidence.",fields,"passage")]
            if model.get("claims"): result += [frame("Check this claim against the source; distinguish stated, contradicted and not established.",[("Source",source),("Claim",claim)],"passage") for claim in model["claims"]]
            if model.get("constraints"): result.append(frame("Preserve the stated requirements.",[(f"Requirement {i+1}",x) for i,x in enumerate(model["constraints"])],"flow"))
            return result
    if recipe=="reasoning_evidence":
        if "terms" in model:
            terms=model["terms"];d=terms[1]-terms[0]
            return [frame("Compare adjacent differences under the stated constant-difference family.",[(f"Term {i+1}",v) for i,v in enumerate(terms)],"array",
                      {"kind":"indexed_array","label":"Observed terms","items":list(map(str,terms)),"changed":[]}),
                    frame("Extend only the specified rule.",[("Difference",d),("Next",arithmetic_series_next(terms))],"flow")]
        if "orientations_degrees" in model:
            directions=["↑","→","↓","←"]
            angles=model["orientations_degrees"]
            return [frame("Track clockwise orientation from up.",[(f"Angle {a}°",directions[(a//90)%4]) for a in angles[:i+1]],"timeline") for i in range(len(angles))]
        if "moves" in model:
            x,y=model.get("start",[0,0]); facing=["north","east","south","west"].index(model["facing"]);distance=0
            points=[(x,y)];out=[]
            for turn,steps in model["moves"]:
                facing=(facing+{"forward":0,"right":1,"left":-1,"back":2}[turn])%4
                dx,dy=[(0,1),(1,0),(0,-1),(-1,0)][facing];x+=dx*steps;y+=dy*steps;distance+=steps;points.append((x,y))
            extent=max(1,*(abs(v) for p in points for v in p))
            for i,(x,y) in enumerate(points):
                out.append(frame("Track position instead of assuming total distance equals displacement.",[("Position",f"({x}, {y})")],"flow",{"kind":"coordinates","x":x,"y":y,"extent":extent}))
            dx,dy=x-points[0][0],y-points[0][1];squared=dx*dx+dy*dy;root=isqrt(squared)
            return out+[frame("Compare accumulated travel and straight-line distance.",[("Travel",distance),("Displacement",root if root*root==squared else f"sqrt({squared})")],"flow")]
        if "observations" in model:
            return [frame("Keep observed facts separate from proposed cause.",[(f"Observation {i+1}",x) for i,x in enumerate(model["observations"])],"relation"),frame("Evaluate the causal interpretation and competing explanations.",[("Claim",model["claim"])],"relation")]
        if "premises" in model:
            return [frame("Treat each premise as a constraint, not a claim of existence.",[(f"Premise {i+1}",x) for i,x in enumerate(model["premises"])],"relation"),frame("Test the query in every permissible model.",[("Query",model["query"]),("Assumption",model["universe_note"])],"relation")]
        if "statements" in model:
            return [frame("Compare each statement independently before combining.",[("Domain",model["domain"]),("Requested variable",model["query"]),*(("Statement "+str(i+1),v) for i,v in enumerate(model["statements"]))],"relation")]
    if source:
        return [frame("Re-read the evidence and compare it with your own explanation.",[("Source",source)],"passage")]
    prompt=parameters.get("question") or parameters.get("prompt")
    options=parameters.get("options")
    if prompt and options:
        return [frame("Review the alternatives using the stated rule.",[("Question",prompt),*((f"Option {i+1}",o["text"]) for i,o in enumerate(options))],"passage")]
    return []
