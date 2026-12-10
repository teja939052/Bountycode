"""Versioned repair protocol metadata and deterministic progression.

Only hash-bound, live released questions with explicit human-reviewed mappings
can enter this protocol. Diagnosis is a candidate, not a calibrated probability.
"""
from .cognitive_evidence import mapping_snapshot

PROTOCOL_VERSION="cognitive-repair-v1"

def protocol_item(q):
    m=mapping_snapshot(q)
    raw=q.get("cognitive_protocol")
    if not m or not isinstance(raw,dict) or raw.get("review_status")!="HUMAN_REVIEWED" or raw.get("version")!=PROTOCOL_VERSION:
        return None
    role=raw.get("role")
    if role not in {"diagnostic","intervention","retest"} or q.get("format")!="single":
        return None
    if (q.get("assessment_only") is True)!=(role!="intervention"):
        return None
    target=raw.get("discriminator")
    if not isinstance(target,str) or not target or len(target)>160:
        return None
    if role=="diagnostic":
        choices=raw.get("signals")
        if not isinstance(choices,dict) or not choices or any(
            k not in {str(i) for i in range(len(q["options"]))} or k==str(q["correct_index"]) or v!=target
            for k,v in choices.items()):
            return None
    if role=="intervention" and (not isinstance(q.get("explanation"),str) or not q["explanation"].strip()):
        return None
    return {"role":role,"discriminator":target,"family":m["family"],
            "mapping_version":m["mapping_version"],"signals":raw.get("signals",{}) if role=="diagnostic" else {}}

def next_stage(history):
    """Two separate diagnostic signals, guided intervention, two correct fresh retests.
    Contradictory diagnostic responses remain uncertain. Failed retest requires
    a new intervention; prior successes do not carry forward.
    """
    diagnostics=[h for h in history if h["role"]=="diagnostic"]
    if len(diagnostics)<2:
        target=diagnostics[0]["discriminator"] if diagnostics else None
        return "diagnostic",target
    first,second=diagnostics[:2]
    if (first["family"]==second["family"] or not first.get("signal") or first["signal"]!=second.get("signal")):
        return "uncertain",None
    target=first["signal"]
    tail=history[2:]
    reviews=[i for i,h in enumerate(tail) if h["role"]=="intervention" and h["correct"] is True]
    if not reviews:
        return "intervention",target
    checks=tail[reviews[-1]+1:]
    if any(h["role"]=="retest" and h["correct"] is False for h in checks):
        return "intervention",target
    passed={h["family"] for h in checks if h["role"]=="retest" and h["correct"] is True and h.get("attempt_id")}
    return ("complete" if len(passed)>=2 else "retest"),target

def select_item(items, history, seen_ids, seen_families):
    role,target=next_stage(history)
    if role not in {"diagnostic","intervention","retest"}:
        return None
    options=[]
    for q in items:
        m=protocol_item(q)
        if not m or m["role"]!=role or (target is not None and target!=m["discriminator"]):
            continue
        if q["id"] in seen_ids or m["family"] in seen_families:
            continue
        options.append(q)
    if role=="diagnostic" and target is None:
        # Do not start a route unless an entire distinct-family path exists.
        viable=set()
        for q in options:
            d=protocol_item(q)["discriminator"]
            groups={k:set() for k in ("diagnostic","intervention","retest")}
            for candidate in items:
                m=protocol_item(candidate)
                if m and m["discriminator"]==d and candidate["id"] not in seen_ids and m["family"] not in seen_families:
                    groups[m["role"]].add(m["family"])
            # Require disjoint family pools; ambiguous mappings fail closed.
            if (len(groups["diagnostic"])>=2 and len(groups["intervention"])>=1 and len(groups["retest"])>=2
                and sum(map(len,groups.values()))==len(set.union(*groups.values()))):
                viable.add(d)
        options=[q for q in options if protocol_item(q)["discriminator"] in viable]
    return min(options,key=lambda q:q["id"],default=None)


def validate_history(history):
    """Validate every recorded transition, not merely the final two successes."""
    from datetime import datetime
    used_items,used_families,used_encounters,used_operations=set(),set(),set(),set()
    prefix=[]
    previous=None
    for h in history:
        role,target=next_stage(prefix)
        if role not in {"diagnostic","intervention","retest"} or h.get("role")!=role:
            return False
        if target is not None and h.get("discriminator")!=target:
            return False
        if not all(isinstance(h.get(k),str) and h[k] for k in
                   ("item","family","encounter","operation_id","version","discriminator","at")) or type(h.get("correct")) is not bool:
            return False
        if h.get("signal") is not None and (role!="diagnostic" or h["correct"] or h["signal"]!=h["discriminator"]):
            return False
        if (role=="retest")!=bool(h.get("attempt_id")):
            return False
        try:
            timestamp=datetime.fromisoformat(h["at"])
            if timestamp.utcoffset() is None or (previous is not None and timestamp<previous):
                return False
        except (TypeError,ValueError):
            return False
        for field,used in (("item",used_items),("family",used_families),("encounter",used_encounters),("operation_id",used_operations)):
            if h[field] in used:
                return False
            used.add(h[field])
        previous=timestamp
        prefix.append(h)
    return True
