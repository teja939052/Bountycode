"""Versioned repair protocol metadata and deterministic progression.

Only hash-bound, live released questions with explicit human-reviewed mappings
can enter this protocol. Diagnosis is a candidate, not a calibrated probability.
"""
from .cognitive_evidence import mapping_snapshot, family_available
from .cognitive_lab import validate_lab
from .question_release import release_identity

PROTOCOL_VERSION="cognitive-repair-v1"
COMPILER_HYPOTHESES=frozenset({"array_bounds","index_initialization"})

def protocol_item(q):
    m=mapping_snapshot(q)
    raw=q.get("cognitive_protocol")
    if "cognitive_check" in q or not m or not isinstance(raw,dict) or raw.get("review_status")!="HUMAN_REVIEWED" or raw.get("version")!=PROTOCOL_VERSION:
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
    compiler=raw.get("compiler_hypotheses")
    if "compiler_hypotheses" in raw and (role!="diagnostic" or not isinstance(compiler,list)
        or not compiler or any(not isinstance(k,str) or k not in COMPILER_HYPOTHESES for k in compiler)
        or len(set(compiler))!=len(compiler)):
        return None
    instruction=raw.get("instruction")
    if instruction is not None and (role!="intervention" or not isinstance(instruction,str) or not instruction.strip() or len(instruction)>4000):
        return None
    lab=raw.get("lab")
    if "lab" in raw and (role!="intervention" or validate_lab(lab) is None):
        return None
    return {"role":role,"discriminator":target,"family":m["family"],
            "mapping_version":m["mapping_version"],"signals":raw.get("signals",{}) if role=="diagnostic" else {},
            **({"compiler_hypotheses":sorted(compiler)} if compiler else {}),
            **({"instruction":instruction} if instruction else {}),
            **({"lab":lab} if lab is not None else {})}

def protocol_binding(q):
    """Pin the exact resolved source, reviewed family, and protocol policy."""
    identity = release_identity(q)
    if not identity:
        return None
    mapping = protocol_item(q)
    if not mapping:
        return None
    return {**identity, "grading_version": PROTOCOL_VERSION,
            "family_mapping": mapping_snapshot(q), "protocol_mapping": mapping}


def current_matches(row, q):
    state = row.simulation_states or {}
    current = state.get("current") or {}
    binding = protocol_binding(q)
    return bool(binding and row.state == "cognitive_repair_protocol"
                and row.lesson_id.startswith("cognitive-repair:")
                and row.content_version == PROTOCOL_VERSION and row.completed is False
                and state.get("skill_id") == binding["skill_id"]
                and current.get("item") == binding["question_id"]
                and current.get("version") == binding["version"]
                and current.get("mapping") == binding["protocol_mapping"]
                and state.get("cognitive_mapping") == binding["family_mapping"]
                and current.get("release_binding") == binding)


def history_item_matches(entry, q, skill):
    binding = protocol_binding(q)
    if not binding or entry.get("release_binding") != binding or binding["skill_id"] != skill:
        return False
    mapping = binding["protocol_mapping"]
    option = entry.get("option")
    return bool(entry.get("item") == binding["question_id"]
                and entry.get("version") == binding["version"]
                and (entry.get("role"), entry.get("family"), entry.get("discriminator"))
                    == (mapping["role"], mapping["family"], mapping["discriminator"])
                and option in {str(i) for i in range(len(q["options"]))}
                and (option == str(q["correct_index"])) is entry.get("correct")
                and mapping["signals"].get(option) == entry.get("signal"))


def verified_retest(row, q, *, encounter_id, option_id, score, grading_version):
    """Recheck the official retest at the canonical evidence boundary."""
    if (not current_matches(row, q) or grading_version != PROTOCOL_VERSION
            or (row.hints_used or {}).get("count", 0) != 0):
        return None
    state = row.simulation_states
    current = state["current"]
    history = (row.step_results or {}).get("history", [])
    if not validate_history(history):
        return None
    stage, target = next_stage(history)
    mapping = current["mapping"]
    if (stage != "retest" or mapping["role"] != stage or mapping["discriminator"] != target
            or current.get("encounter") != str(encounter_id)
            or any(h.get("item") == q["id"] or h.get("family") == mapping["family"] for h in history)
            or option_id not in {str(i) for i in range(len(q["options"]))}
            or score != (10 if option_id == str(q["correct_index"]) else 0)):
        return None
    return protocol_binding(q)


MAX_DIAGNOSTIC_PROBES=8

def diagnostic_state(history):
    """Exact reviewed signals, not probability estimates or inferred intent.

    A non-supporting response prevents that hypothesis being assigned in this
    session. We may investigate other hypotheses rather than guess.
    """
    diagnostics=[h for h in history if h["role"]=="diagnostic"]
    support={}
    screened=set()
    for h in diagnostics:
        target=h["discriminator"]
        if h.get("signal")==target and h.get("correct") is False:
            support.setdefault(target,set()).add(h["family"])
        else:
            screened.add(target)
    candidates=sorted(k for k,v in support.items() if len(v)>=2 and k not in screened)
    pending=sorted(k for k,v in support.items() if len(v)==1 and k not in screened)
    return diagnostics,screened,candidates,pending

def next_stage(history):
    diagnostics,screened,candidates,pending=diagnostic_state(history)
    if len(candidates)>1:
        return "uncertain",None
    if not candidates:
        if len(diagnostics)>=MAX_DIAGNOSTIC_PROBES:
            return "uncertain",None
        return "diagnostic",pending[0] if pending else None
    target=candidates[0]
    tail=history[len(diagnostics):]
    reviews=[i for i,h in enumerate(tail) if h["role"]=="intervention" and h["correct"] is True and h["discriminator"]==target]
    if not reviews:
        return "intervention",target
    checks=tail[reviews[-1]+1:]
    if any(h["role"]=="retest" and h["correct"] is False for h in checks):
        return "intervention",target
    passed={h["family"] for h in checks if h["role"]=="retest" and h["discriminator"]==target and h["correct"] is True and h.get("attempt_id")}
    return ("complete" if len(passed)>=2 else "retest"),target

def select_item(items, history, seen_ids, seen_families, *, preferred=None, compiler_hypotheses=()):
    role,target=next_stage(history)
    if role not in {"diagnostic","intervention","retest"}:
        return None
    diagnostics,screened,_,pending=diagnostic_state(history)
    seen_ids=set(seen_ids)|{h["item"] for h in history if h.get("item")}
    seen_families=set(seen_families)|{h["family"] for h in history}
    available=[]
    for q in items:
        m=protocol_item(q)
        if m and q["id"] not in seen_ids and family_available(q, seen_families):
            available.append((q,m))
    options=[(q,m) for q,m in available if m["role"]==role and (target is None or target==m["discriminator"])]
    if role=="diagnostic":
        # Require a complete remaining pathway. Never consume a diagnostic
        # when no corresponding reviewed intervention or fresh retest exists.
        viable=set()
        for d in {m["discriminator"] for _,m in options}-screened:
            groups={k:set() for k in ("diagnostic","intervention","retest")}
            for _,m in available:
                if m["discriminator"]==d:
                    groups[m["role"]].add(m["family"])
            required=1 if d in pending else 2
            if (len(groups["diagnostic"])>=required and len(groups["intervention"])>=1 and len(groups["retest"])>=2
                and sum(map(len,groups.values()))==len(set.union(*groups.values()))):
                viable.add(d)
        options=[(q,m) for q,m in options if m["discriminator"] in viable]
    if compiler_hypotheses:
        # Compiler evidence may only select the initial reviewed probe. The
        # complete fresh pathway and all subsequent evidence gates are unchanged.
        if history or role!="diagnostic":
            return None
        options=[(q,m) for q,m in options if set(m.get("compiler_hypotheses",())) & set(compiler_hypotheses)]
    # A server-observed distractor may prioritize an initial hypothesis; it is
    # never sufficient to establish diagnosis or reduce the two-probe gate.
    return min(options,key=lambda pair:(pair[1]["discriminator"]!=preferred,
        pair[0].get("estimated_minutes",5),pair[0]["id"]),default=(None,None))[0]

def validate_history(history):
    """Validate every recorded transition, not merely the final two successes."""
    from datetime import datetime
    if not isinstance(history, (list, tuple)) or len(history) > 32 or any(not isinstance(h, dict) for h in history):
        return False
    used_items,used_families,used_encounters,used_operations=set(),set(),set(),set()
    prefix=[]
    previous=None
    for h in history:
        role,target=next_stage(prefix)
        if role not in {"diagnostic","intervention","retest"} or h.get("role")!=role:
            return False
        if target is not None and h.get("discriminator")!=target:
            return False
        if role=="diagnostic" and h.get("discriminator") in diagnostic_state(prefix)[1]:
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


def reviewed_distractor(question, option_id):
    """A reviewed assessment response can choose a probe, never diagnose."""
    if (question.get("format")!="single" or question.get("assessment_only") is not True
        or "cognitive_protocol" in question or question.get("trust_status")!="TRUSTED"
        or question.get("serving_status")!="PUBLISHED"):
        return None
    mapping=mapping_snapshot(question)
    raw=question.get("cognitive_distractors")
    if not mapping or not isinstance(raw,dict) or raw.get("review_status")!="HUMAN_REVIEWED" or raw.get("version")!=mapping["mapping_version"]:
        return None
    choices=raw.get("signals")
    valid={str(i) for i in range(len(question["options"]))}-{str(question["correct_index"])}
    if not isinstance(choices,dict) or any(k not in valid or not isinstance(v,str) or not v.strip() or len(v)>160 for k,v in choices.items()):
        return None
    return choices.get(option_id)
