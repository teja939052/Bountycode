"""Projection of owned accepted assessment sessions, not a second evidence ledger."""
from collections import defaultdict
from datetime import datetime, timedelta
from .cognitive_models import Observation, chronological
from .question_release import exact_choice_family
import re


def mapping_snapshot(question):
    """Only explicit versioned mapping metadata from a resolved release.

    Missing metadata is normal for legacy items. Source metadata does not
    by itself prove diagnostic validity; reviewed mappings still need calibration.
    """
    m = question.get("cognitive_mapping")
    if not isinstance(m,dict) or m.get("review_status")!="HUMAN_REVIEWED":
        return None
    skill = question.get("skill_id")
    if not isinstance(skill, str) or not skill:
        return None
    family,version,components = m.get("family"),m.get("version"),m.get("components")
    if not all(isinstance(v,str) and 0<len(v)<=200 and v == v.strip() for v in (family,version)):
        return None
    if not isinstance(components,list) or not components or len(components)>32 or any(
            not isinstance(c,str) or not c.startswith(skill+".") or len(c)>200 for c in components):
        return None
    if len(set(components))!=len(components):
        return None
    return {"family":family,"mapping_version":version,"components":components}


def from_sessions(rows, learner):
    """Only accepted reserved assessments. Ignore ungraded/formative observations."""
    result=[]
    for row in rows:
        if str(row.user_id)==str(learner) and row.state=="cognitive_repair_protocol":
            for step in repair_events(row):
                if step['role']=='retest' and step.get('attempt_id'):
                    result.append(Observation(str(learner),step['skill'],step['item'],step['version'],step['attempt_id'],step['timestamp'],step['correct'],step['family'],0))
            continue
        if (str(row.user_id)!=str(learner) or row.state!="independent_assessment"
            or row.completed is not True or row.completed_at is None
            or not row.lesson_id.startswith("released-assessment:")):
            continue
        state=row.simulation_states or {}
        verdict=(row.step_results or {}).get("result") or {}
        skill=state.get("skill_id")
        if not isinstance(skill,str) or not skill or verdict.get("status")!="accepted" or type(verdict.get("correct")) is not bool or not verdict.get("attempt_id"):
            continue
        if (row.hints_used or {}).get("count",0)!=0:
            continue
        m=state.get("cognitive_mapping") or {}
        family=m.get("family") if isinstance(m,dict) else None
        family=family if isinstance(family,str) and family.strip() else None
        result.append(Observation(str(learner),skill,row.lesson_id.removeprefix("released-assessment:"),
            row.content_version,str(verdict["attempt_id"]),row.completed_at,verdict["correct"],family,0))
    return chronological(result)


def evidence_coverage(observations, *, history_truncated=False):
    """Descriptive evidence only; not acquisition, retention or transfer certification."""
    rows=chronological(observations)
    groups=defaultdict(list)
    for row in rows:
        groups[row.skill].append(row)
    summary=[]
    for skill,items in sorted(groups.items()):
        previous=None
        delayed=0
        for row in items:
            if previous is not None and row.at-previous>=timedelta(days=7):
                delayed+=1
            previous=row.at
        summary.append({"skill_id":skill,"checks":len(items),
            "correct":sum(r.correct for r in items),
            "distinct_items":len({r.item for r in items}),
            "mapped_checks":sum(r.family is not None for r in items),
            "observed_families":len({r.family for r in items if r.family is not None}),
            "checks_after_7_day_gap":delayed})
    return {"status":"descriptive_only","history_truncated":history_truncated,
            "checks":len(rows),"skills_with_checks":len(groups),
            "mapped_checks":sum(r.family is not None for r in rows),
            "unmapped_checks":sum(r.family is None for r in rows),
            "skills":summary,
            "limitations":["Question families are only counted where versioned mappings exist.",
            "A gap between assessments does not prove absence of other study.",
            "Observed families do not certify transfer or mastery.",
            "No experimental model is used to assign student activities."]}


def record_exposure(state, question):
    """Store reviewed family exposure when the released item is shown, not only answered."""
    snapshot=mapping_snapshot(question)
    state=dict(state or {})
    families=observed_families([state])
    fingerprints=observed_choice_fingerprints([state])
    if fingerprint := exact_choice_family(question):
        fingerprints.add(fingerprint)
    # Store only SHA-256 fingerprints; do not expose prompts or choices.
    state["seen_choice_fingerprints"]=sorted(fingerprints)
    if snapshot is None:
        state.pop("cognitive_mapping",None)
        state["seen_cognitive_families"]=sorted(families)
        return state
    families.add(snapshot["family"])
    return {**state,"cognitive_mapping":snapshot,"seen_cognitive_families":sorted(families)}


def observed_families(states):
    families=set()
    for state in states:
        if not isinstance(state,dict):
            continue
        mapping=state.get("cognitive_mapping")
        if isinstance(mapping,dict) and isinstance(mapping.get("family"),str) and mapping["family"]:
            families.add(mapping["family"])
        history=state.get("seen_cognitive_families")
        if isinstance(history,list):
            families.update(f for f in history if isinstance(f,str) and f)
    return families


def observed_choice_fingerprints(states):
    fingerprints=set()
    for state in states:
        if not isinstance(state,dict):
            continue
        values=state.get("seen_choice_fingerprints")
        if isinstance(values,list):
            fingerprints.update(v for v in values if isinstance(v,str) and re.fullmatch(r"[0-9a-f]{64}",v))
    return fingerprints


def observed_exposure_keys(states):
    """Reviewed family strings plus independently namespaced exact-choice keys."""
    states=list(states)
    return observed_families(states) | {("exact-choice",f) for f in observed_choice_fingerprints(states)}


def exposure_keys(question):
    mapping=mapping_snapshot(question)
    keys={mapping["family"]} if mapping else set()
    if fingerprint := exact_choice_family(question):
        keys.add(("exact-choice",fingerprint))
    return keys


def family_available(question, seen):
    return not exposure_keys(question).intersection(seen)


def repair_events(row):
    """Read server-owned protocol events, even before the whole mission completes."""
    if row.state!="cognitive_repair_protocol" or not row.lesson_id.startswith("cognitive-repair:"):
        return []
    skill=(row.simulation_states or {}).get("skill_id")
    if not isinstance(skill,str) or not skill:
        return []
    result=[]
    seen=set()
    for step in (row.step_results or {}).get("history",[]):
        if not isinstance(step,dict) or step.get("role") not in {"diagnostic","intervention","retest"} or type(step.get("correct")) is not bool:
            continue
        if not all(isinstance(step.get(k),str) and step[k] for k in ("item","version","family","encounter","at")):
            continue
        if step["encounter"] in seen or (step["role"]=="retest" and not isinstance(step.get("attempt_id"),str)):
            continue
        try:
            stamp=datetime.fromisoformat(step["at"])
            if stamp.utcoffset() is None:
                continue
        except (ValueError,TypeError):
            continue
        seen.add(step["encounter"])
        estimate=step.get("estimated_minutes",5)
        result.append({**step,"skill":skill,"timestamp":stamp,
            "estimated_minutes":estimate if type(estimate) is int and 1<=estimate<=120 else 5})
    return result
