"""Public, formative scene projections for non-numeric PRISM teaching.
No semantic grade, canonical question key, or diagnosis is asserted.
"""
from itertools import permutations
from itertools import product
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

def _membership_worlds(model):
    """Return bounded witnesses for a small, explicitly authored syllogism."""
    if not isinstance(model, dict):
        return []
    premises = model.get("premise_rules")
    query = model.get("query_rule")
    if not isinstance(premises, list) or not 1 <= len(premises) <= 5 or not isinstance(query, dict):
        return []
    rules = premises + [query]
    names = set()
    for rule in rules:
        if not isinstance(rule, dict) or set(rule) != {"kind", "left", "right"}:
            return []
        if rule["kind"] not in {"all", "some", "no"}:
            return []
        if any(not isinstance(rule[key], str) or not rule[key].isidentifier() for key in ("left", "right")):
            return []
        names.update((rule["left"], rule["right"]))
    if not 2 <= len(names) <= 4 or query["kind"] != "some":
        return []

    def holds(rule, world):
        joint = [rule["left"] in membership and rule["right"] in membership for membership in world]
        if rule["kind"] == "all":
            return all(rule["left"] not in membership or rule["right"] in membership for membership in world)
        return any(joint) if rule["kind"] == "some" else not any(joint)

    name_order = sorted(names)
    patterns = [frozenset(name for bit, name in enumerate(name_order) if mask & (1 << bit))
                for mask in range(1, 1 << len(name_order))]
    witnesses = {}
    for size in range(1, 5):
        for world in product(patterns, repeat=size):
            if all(holds(rule, world) for rule in premises):
                result = holds(query, world)
                if result not in witnesses:
                    witnesses[result] = world
                if False in witnesses and True in witnesses:
                    return [(name_order, witnesses[False], False), (name_order, witnesses[True], True)]
    return [(name_order, world, result) for result, world in sorted(witnesses.items())]


def _sufficiency_frames(model, statements):
    """Project exact positive-integer witnesses for the small authored form."""
    spec = model.get("sufficiency_model")
    if not isinstance(spec, dict) or spec.get("domain") != "positive_integers":
        return []
    variables, query, rules = spec.get("variables"), spec.get("query"), spec.get("statements")
    if (not isinstance(variables, list) or len(variables) != 2 or len(set(variables)) != 2
            or any(not isinstance(name, str) or not name.isidentifier() for name in variables)
            or query not in variables or not isinstance(rules, list) or len(rules) != len(statements)
            or not 2 <= len(rules) <= 4):
        return []
    for rule in rules:
        if not isinstance(rule, dict):
            return []
        if rule.get("kind") == "sum_equals":
            if (rule.get("left") not in variables or rule.get("right") not in variables
                    or type(rule.get("total")) is not int or not 2 <= rule["total"] <= 100):
                return []
        elif rule.get("kind") == "equals":
            if (rule.get("variable") not in variables or type(rule.get("value")) is not int
                    or not 1 <= rule["value"] <= 100):
                return []
        else:
            return []
    bound = max(12, *(rule.get("total", rule.get("value", 0)) for rule in rules)) + 1
    frames = []
    groups = [([i], f"Statement {i + 1} alone") for i in range(len(rules))]
    groups.append((list(range(len(rules))), "Statements together"))
    for selected, label in groups:
        selected_rules = [rules[i] for i in selected]
        witnesses = {}
        for values in product(range(1, bound + 1), repeat=2):
            assignment = dict(zip(variables, values))
            def satisfies(rule):
                if rule["kind"] == "sum_equals":
                    return assignment[rule["left"]] + assignment[rule["right"]] == rule["total"]
                return assignment[rule["variable"]] == rule["value"]
            if all(satisfies(rule) for rule in selected_rules):
                witnesses.setdefault(assignment[query], assignment)
        query_bounded = any(rule["kind"] == "sum_equals" and query in (rule["left"], rule["right"])
                            for rule in selected_rules) or any(
                                rule["kind"] == "equals" and rule["variable"] == query
                                for rule in selected_rules)
        if not witnesses:
            conclusion = "No positive-integer assignment satisfies this statement set."
            shown = []
        elif len(witnesses) > 1:
            conclusion = "Insufficient: distinct queried values satisfy the statements."
            shown = list(witnesses.values())[:8]
        elif query_bounded:
            conclusion = "Sufficient: these constraints fix the queried value."
            shown = list(witnesses.values())
        else:
            conclusion = "Insufficient: these are examples; the queried value is not bounded by this statement set."
            shown = list(witnesses.values())
        rows = [[str(assignment[name]) for name in variables] for assignment in shown]
        table = {"kind": "table", "label": f"{label} witnesses", "headers": variables, "rows": rows,
                 "stage": "All rows satisfy the displayed statement(s)."}
        frames.append(frame(label + ": compare all possible queried values.",
            [("Statement set", "; ".join(statements[i] for i in selected)), ("Query", query),
             ("Conclusion", conclusion), ("Witness count shown", len(shown))], "relation", table))
    return frames

def evidence_frames(parameters, *, reveal_reasoning_models=False):
    model=parameters.get("model_inputs") or {}
    recipe=parameters.get("presentation_recipe")
    source=evidence_source(parameters)
    if recipe=="language_evidence":
        if model.get("rows") and model.get("columns"):
            frames=[frame("Read the memo separately from the records.",[("Memo",model["passage"])],"passage"),
                    *[frame("Read one record without assuming missing values.",zip(model["columns"],row),"array") for row in model["rows"]]]
            analysis=model.get("decision_trace")
            if (reveal_reasoning_models and isinstance(analysis,dict)
                    and isinstance(analysis.get("rows"),list) and len(analysis["rows"])<=12
                    and isinstance(analysis.get("summary"),str) and analysis["summary"]):
                for item in analysis["rows"]:
                    if (not isinstance(item,dict) or set(item)!={"order","deadline","parts","interpretation"}
                            or any(not isinstance(item[key],str) or not item[key] for key in item)):
                        continue
                    frames.append(frame("Cross-reference the instruction and this record.",
                        [("Order",item["order"]),("Deadline",item["deadline"]),("Parts",item["parts"]),
                         ("Interpretation",item["interpretation"])],"array"))
                frames.append(frame("Check whether the evidence selects a unique action.",[("Conclusion",analysis["summary"])],"relation"))
            return frames
        if "sentences" in model:
            frames=[frame("Compare sentence links, not a guessed unique ordering.",model["sentences"].items(),"passage"),
                    frame("Test the explicit ordering constraints.",[(f"Constraint {i+1}",c) for i,c in enumerate(model["constraints"])],"flow")]
            spec=model.get("ordering_model")
            if not isinstance(spec,dict) or not reveal_reasoning_models:
                return frames
            ids=spec.get("sentence_ids"); edges=spec.get("must_precede")
            if (not isinstance(ids,list) or not 2<=len(ids)<=7 or len(set(ids))!=len(ids)
                    or any(not isinstance(value,str) or value not in model["sentences"] for value in ids)
                    or not isinstance(edges,list) or len(edges)>20):
                return frames
            if any(not isinstance(edge,list) or len(edge)!=2 or edge[0] not in ids or edge[1] not in ids or edge[0]==edge[1] for edge in edges):
                return frames
            orders=[order for order in permutations(ids)
                    if all(order.index(left)<order.index(right) for left,right in edges)]
            for index,order in enumerate(orders[:24],1):
                frames.append(frame(
                    f"Constraint-compatible candidate {index}; review whether the discourse remains coherent.",
                    [("Sentence order"," → ".join(order)),("Constraint check","All named precedence constraints hold; this does not prove semantic coherence.")],
                    "timeline",{"kind":"indexed_array","label":"Candidate sentence order","items":list(order),"changed":[]}))
            return frames
        if "earlier_event" in model:
            frames=[frame("Place the earlier event before the past reference.",[("Earlier event",model["earlier_event"]),("Later reference",model["past_reference"])],"timeline")]
            spec=model.get("tense_model")
            if reveal_reasoning_models and isinstance(spec,dict):
                earlier=spec.get("earlier_event"); later=spec.get("later_event"); form=spec.get("correct_form")
                prefix=spec.get("sentence_prefix"); suffix=spec.get("sentence_suffix")
                if all(isinstance(value,str) and value for value in (earlier,later,form,prefix,suffix)):
                    frames.append(frame("Order the two events before selecting the tense.",
                        [("Earlier completed event",earlier),("Reference event",later),
                         ("Tense form",form),("Completed sentence",f"{prefix} {form} {suffix}")],"timeline",
                        {"kind":"indexed_array","label":"Event order","items":[earlier,later],"changed":[]}))
            return frames
        if "head" in model:
            frames=[frame("Separate the head noun from nearby nouns.",[("Head",model["head"]),("Intervening phrase",model["intervening"]),("Sentence",model["sentence"])],"passage")]
            spec=model.get("agreement_model")
            if not reveal_reasoning_models or not isinstance(spec,dict):
                return frames
            def agreement_case(case,label):
                head=case.get("head"); number=case.get("head_number"); phrase=case.get("intervening_phrase")
                nearest=case.get("nearest_noun"); correct=case.get("correct_form"); competing=case.get("competing_form"); predicate=case.get("predicate")
                if (not all(isinstance(value,str) and value for value in (head,number,phrase,nearest,correct,competing,predicate))
                        or number not in {"singular","plural"}):
                    return None
                sentence=f"The {head} {phrase} {correct} {predicate}."
                bare=f"The {head} {correct} {predicate}."
                return frame(label,[("Subject head",f"{head} ({number})"),("Intervening phrase",phrase),
                    ("Remove the phrase temporarily",bare),("Nearest noun",nearest),("Agreeing form",correct),
                    ("Competing form",competing),("Completed sentence",sentence)],"passage")
            primary=agreement_case(spec,"Test the head noun, not the nearest noun.")
            contrast=agreement_case(spec.get("contrast",{}),"Change the head number and compare.")
            return frames+[item for item in (primary,contrast) if item is not None]
        if source:
            fields=[("Evidence",source)]
            if "target" in model: fields.append(("Target word",model["target"]))
            result=[frame("Inspect the original evidence.",fields,"passage")]
            annotations=model.get("evidence_annotations")
            if reveal_reasoning_models and isinstance(annotations,list) and len(annotations)<=12:
                for item in annotations:
                    required={"claim","status","evidence"}
                    if (not isinstance(item,dict) or not required.issubset(item) or set(item)-required-{"rationale"}
                            or any(not isinstance(item[key],str) or not item[key] for key in required)
                            or item["evidence"] not in source
                            or ("rationale" in item and (not isinstance(item["rationale"],str) or not item["rationale"]))):
                        continue
                    cells=[("Claim",item["claim"]),("Exact source span",item["evidence"]),("Evidence status",item["status"])]
                    if "rationale" in item: cells.append(("Reasoning",item["rationale"]))
                    result.append(frame("Compare the exact source span with the claim; preserve what the text does and does not establish.",cells,"passage"))
            elif not isinstance(annotations,list) and model.get("claims"):
                result += [frame("Check this claim against the source; distinguish stated, contradicted and not established.",[("Source",source),("Claim",claim)],"passage") for claim in model["claims"]]
            if model.get("constraints"): result.append(frame("Preserve the stated requirements.",[(f"Requirement {i+1}",x) for i,x in enumerate(model["constraints"])],"flow"))
            contrast=model.get("contrast_model")
            if (reveal_reasoning_models and isinstance(contrast,dict)
                    and set(contrast)=={"replacement","sentence","effect"}
                    and all(isinstance(contrast[key],str) and contrast[key] for key in contrast)):
                result.append(frame("Change one word and check whether the context still constrains meaning.",
                    [("Replacement",contrast["replacement"]),("Counterfactual sentence",contrast["sentence"]),
                     ("Effect on clue",contrast["effect"])],"passage"))
            examples=model.get("response_examples")
            if reveal_reasoning_models and isinstance(examples,list) and len(examples)<=8:
                for item in examples:
                    if (isinstance(item,dict) and set(item)=={"label","text","review"}
                            and all(isinstance(item[key],str) and item[key] for key in item)):
                        result.append(frame(item["label"],[("Draft reply",item["text"]),("Review against request",item["review"])],"passage"))
            return result
    if recipe=="reasoning_evidence":
        if "terms" in model:
            terms=model["terms"];d=terms[1]-terms[0]
            return [frame("Compare adjacent differences under the stated constant-difference family.",[(f"Term {i+1}",v) for i,v in enumerate(terms)],"array",
                      {"kind":"indexed_array","label":"Observed terms","items":list(map(str,terms)),"changed":[]}),
                    frame("Extend only the specified rule.",[("Difference",d),("Next",arithmetic_series_next(terms))],"flow")]
        if "orientation_model" in model:
            spec=model["orientation_model"]
            start=spec.get("start_degrees") if isinstance(spec,dict) else None
            turn=spec.get("rotation_degrees") if isinstance(spec,dict) else None
            count=spec.get("turns") if isinstance(spec,dict) else None
            if (type(start) is not int or start not in (0,90,180,270) or type(turn) is not int
                    or turn not in (0,90,180,270) or type(count) is not int or not 0<=count<=12
                    or spec.get("direction")!="clockwise"):
                return []
            direction_names={0:"up",90:"right",180:"down",270:"left"}
            if not reveal_reasoning_models:
                return [frame("Commit an orientation prediction before revealing the compass trace.",
                              [("Starting orientation",f"{direction_names[start]} ({start}°)"),
                               ("Rotation",f"clockwise {turn}°"),("Turns",count)],"relation")]
            angles=[(start+turn*i)%360 for i in range(count+1)]
            frames=[frame("Start" if i==0 else f"After clockwise turn {i}",
                          [("Orientation",direction_names[angle]),("Clockwise angle",f"{angle}°")],"timeline",
                          {"kind":"compass","label":model.get("shape","Arrow"),"orientation_degrees":angle})
                    for i,angle in enumerate(angles)]
            if spec.get("compare_vertical_reflection") is True:
                rotated=angles[-1]
                reflected=(360-start)%360
                frames += [frame("Rotate the starting arrow clockwise.",[("Orientation",direction_names[rotated])],"timeline",
                                 {"kind":"compass","label":"Clockwise rotation","orientation_degrees":rotated}),
                           frame("Reflect the starting arrow across the vertical axis.",[("Orientation",direction_names[reflected])],"timeline",
                                 {"kind":"compass","label":"Vertical reflection","orientation_degrees":reflected})]
            return frames
        if "orientations_degrees" in model:
            if not reveal_reasoning_models:
                return [frame("Commit a direction prediction before revealing the compass trace.",
                              [("Given angles",model["orientations_degrees"]),("Rotation rule",model.get("rotation","unspecified"))],"relation")]
            directions=["↑","→","↓","←"]
            angles=model["orientations_degrees"]
            return [frame("Track clockwise orientation from up.",[(f"Angle {a}°",directions[(a//90)%4]) for a in angles[:i+1]],"timeline") for i in range(len(angles))]
        if "moves" in model:
            if not reveal_reasoning_models:
                return [frame("Commit a path prediction before the coordinate trace.",
                              [("Starting point", model.get("start", [0, 0])),
                               ("Initial facing", model.get("facing", "unspecified")),
                               ("Moves", model["moves"])], "relation")]
            x,y=model.get("start",[0,0]); facing=["north","east","south","west"].index(model["facing"]);distance=0
            points=[(x,y)];out=[];unit=model.get("unit", "units")
            if not isinstance(unit,str) or not unit or len(unit)>12: unit="units"
            for turn,steps in model["moves"]:
                facing=(facing+{"forward":0,"right":1,"left":-1,"back":2}[turn])%4
                dx,dy=[(0,1),(1,0),(0,-1),(-1,0)][facing];x+=dx*steps;y+=dy*steps;distance+=steps;points.append((x,y))
            extent=max(1,*(abs(v) for p in points for v in p))
            for i,(x,y) in enumerate(points):
                out.append(frame("Track position instead of assuming total distance equals displacement.",[("Position",f"({x} {unit}, {y} {unit})")],"flow",{"kind":"coordinates","x":x,"y":y,"extent":extent}))
            dx,dy=x-points[0][0],y-points[0][1];squared=dx*dx+dy*dy;root=isqrt(squared)
            displacement=root if root*root==squared else f"sqrt({squared})"
            return out+[frame("Compare accumulated travel and straight-line distance.",[("Travel",f"{distance} {unit}"),("Displacement",f"{displacement} {unit}")],"flow")]
        if "observations" in model:
            facts = frame("Keep observed facts separate from the proposed cause.",
                          [(f"Observation {i+1}",x) for i,x in enumerate(model["observations"])] +
                          [("Claim to evaluate",model["claim"])], "relation")
            variables = model.get("causal_variables")
            if not isinstance(variables, dict) or set(variables) != {"treatment", "confounder", "outcome"}:
                return [facts, frame("Compare the claim with plausible alternative explanations.",[("Reminder","Association alone does not identify a causal effect.")],"relation")]
            if not reveal_reasoning_models:
                return [facts]
            labels = [variables[key] for key in ("treatment", "confounder", "outcome")]
            if any(not isinstance(label,str) or not label.strip() or len(label)>80 for label in labels):
                return [facts]
            nodes = [
                {"id":"treatment","label":labels[0],"x":55,"y":105},
                {"id":"confounder","label":labels[1],"x":180,"y":40},
                {"id":"outcome","label":labels[2],"x":305,"y":105},
            ]
            first_edges = [{"from":"confounder","to":"treatment"},{"from":"confounder","to":"outcome"},{"from":"treatment","to":"outcome"}]
            second_edges = first_edges[:2]
            return [facts,
                frame("One compatible explanation includes a treatment effect and a confounder.",
                    [("Relationships",f"{labels[1]} is associated with {labels[0]} and {labels[2]}; {labels[0]} may also affect {labels[2]}.")],
                    "relation",{"kind":"network","label":"Possible direct effect plus confounding","nodes":nodes,"edges":first_edges,"directed":True}),
                frame("An alternative has experience explain the association without a direct treatment effect.",
                    [("Relationships",f"{labels[1]} is associated with {labels[0]} and {labels[2]}; no {labels[0]} → {labels[2]} edge is asserted.")],
                    "relation",{"kind":"network","label":"Confounding-only alternative","nodes":nodes,"edges":second_edges,"directed":True})]
        if "premises" in model:
            frames = [frame("Treat each premise as a constraint, not a claim of existence.",[(f"Premise {i+1}",x) for i,x in enumerate(model["premises"])],"relation"),frame("Commit whether the premises force the query before exploring example worlds.",[("Query",model["query"]),("Assumption",model["universe_note"])],"relation")]
            syllogism = model.get("membership_model")
            if not reveal_reasoning_models or not isinstance(syllogism, dict):
                return frames
            for index, (world_names, world, query_holds) in enumerate(_membership_worlds(syllogism), 1):
                rows = [[f"Object {i+1}", *["yes" if name in membership else "no" for name in world_names]]
                        for i, membership in enumerate(world)]
                table = {"kind": "table", "label": f"Finite membership model {index}",
                         "headers": ["Object", *world_names], "rows": rows,
                         "stage": "Example only; check each premise and query against this membership table."}
                frames.append(frame(
                    f"Example world {index}: the query is {'satisfied' if query_holds else 'not satisfied'}.",
                    [("Premises", "; ".join(model["premises"])), ("Query", model["query"]),
                     ("Query holds in this world", "yes" if query_holds else "no")],
                    "relation", table,
                ))
            return frames
        if "statements" in model:
            if "sufficiency_model" in model:
                if reveal_reasoning_models:
                    projected = _sufficiency_frames(model, model["statements"])
                    if projected:
                        return projected
                return [frame("Commit which statements fix the queried value before comparing witnesses.",
                              [("Domain",model["domain"]),("Requested variable",model["query"]),
                               *(("Statement "+str(i+1),v) for i,v in enumerate(model["statements"]))],"relation")]
            return [frame("Compare each statement independently before combining.",
                          [("Domain",model["domain"]),("Requested variable",model["query"]),
                           *(("Statement "+str(i+1),v) for i,v in enumerate(model["statements"]))],"relation")]
    if source:
        return [frame("Re-read the evidence and compare it with your own explanation.",[("Source",source)],"passage")]
    prompt=parameters.get("question") or parameters.get("prompt")
    options=parameters.get("options")
    if prompt and options:
        return [frame("Review the alternatives using the stated rule.",[("Question",prompt),*((f"Option {i+1}",o["text"]) for i,o in enumerate(options))],"passage")]
    return []
