"""Reviewed acquisition, transfer and delayed retrieval contracts.

Pure, deterministic policy. A correct check demonstrates performance on that
specific task, not certainty of memory or generalized competence.
"""
from datetime import datetime, timedelta
from .cognitive_evidence import mapping_snapshot

VERSION = "cognitive-check-v1"
DELAYS = (7, 21, 45)
KINDS = ("acquisition", "transfer", "retention")


def _label(v):
    return isinstance(v, str) and 0 < len(v) <= 160 and v == v.strip()


def check_mapping(q):
    raw = q.get("cognitive_check")
    m = mapping_snapshot(q)
    if (not m or not isinstance(raw, dict) or q.get("assessment_only") is not True
            or q.get("format") != "single" or "cognitive_protocol" in q
            or q.get("trust_status") != "TRUSTED" or q.get("serving_status") != "PUBLISHED"
            or q.get("estimated_minutes") != 5
            or raw.get("review_status") != "HUMAN_REVIEWED" or raw.get("version") != VERSION):
        return None
    kind, component, context = (raw.get(k) for k in ("kind", "component", "context"))
    if kind not in KINDS or component not in m["components"] or not _label(context):
        return None
    source = raw.get("source_context")
    delay = raw.get("delay_days")
    if kind == "acquisition":
        if source is not None or delay is not None:
            return None
    elif kind == "transfer":
        if not _label(source) or source == context or delay is not None:
            return None
    elif source != context or type(delay) is not int or delay not in DELAYS:
        return None
    return {"version": VERSION, "kind": kind, "skill_id": q["skill_id"],
            "component": component, "context": context, "source_context": source,
            "delay_days": delay, "family": m["family"], "mapping_version": m["mapping_version"]}


def history_records(rows, *, before=None):
    """Project canonical independent attempts only; no client response flags."""
    result = []
    for row in rows:
        meta = row.attempt_metadata or {}
        m = meta.get("cognitive_check")
        if (row.evidence_type != "independent" or row.attempt_number != 1
            or meta.get("server_graded") is not True or meta.get("trust_status") != "TRUSTED"
            or meta.get("source") != "released_assessment"
            or not row.encounter_id or not row.assessment_session_id
            or not isinstance(m, dict) or m.get("version") != VERSION
            or m.get("kind") not in KINDS or type(row.passed) is not bool
            or not all(_label(m.get(k)) for k in ("component","context","family","skill_id"))
            or row.created_at.utcoffset() is None or (before is not None and row.created_at > before)):
            continue
        result.append({"attempt":str(row.id), "question":row.question_id,
            "at":row.created_at, "correct":row.passed, "mapping":m})
    return sorted(result, key=lambda h: (h["at"],h["attempt"]))


def reservation(q, history, seen_families, now):
    """Return a server-owned reservation basis, or None when not eligible.

    Acquisition requires a new family. A follow-up needs two correct source-
    context acquisition families since the last failed acquisition. A retention
    milestone is measured from the latest acquisition; other study is possible.
    Previously attempted milestone/context is not re-served for the same basis.
    """
    m = check_mapping(q)
    if not m or now.utcoffset() is None or m["family"] in seen_families:
        return None
    basis = {"mapping":m, "reserved_at":now.isoformat(), "anchors":[]}
    if m["kind"] == "acquisition":
        return basis
    relevant = [h for h in history if h["at"] <= now
        and h["mapping"]["skill_id"] == m["skill_id"]
        and h["mapping"]["component"] == m["component"]]
    source = [h for h in relevant if h["mapping"]["kind"] == "acquisition"
        and h["mapping"]["context"] == m["source_context"]]
    distinct = {}
    for h in source:
        if not h["correct"]:
            distinct.clear()
        else:
            distinct[h["mapping"]["family"]] = h
    if len(distinct) < 2:
        return None
    anchors = sorted(distinct.values(), key=lambda h: (h["at"],h["attempt"]))[-2:]
    if m["family"] in {h["mapping"]["family"] for h in anchors}:
        return None
    # A seven-day check does not prove a seven-day absence of all study.
    if m["kind"] == "retention" and now - anchors[-1]["at"] < timedelta(days=m["delay_days"]):
        return None
    key = [h["attempt"] for h in anchors]
    for h in relevant:
        old = h["mapping"]
        if (old["kind"],old["context"],old.get("source_context"),old.get("delay_days")) == (
                m["kind"],m["context"],m["source_context"],m["delay_days"]) and old.get("anchors")==key:
            return None
    return {**basis,"anchors":key,"anchor_at":anchors[-1]["at"].isoformat()}


def revalidate(q, basis, history, other_families):
    if not isinstance(basis, dict):
        return None
    try:
        stamp = datetime.fromisoformat(basis["reserved_at"])
        if stamp.utcoffset() is None:
            return None
    except (TypeError,ValueError,KeyError):
        return None
    expected = reservation(q, history, other_families, stamp)
    if expected is None or expected != basis:
        return None
    return {**expected["mapping"], "anchors":expected["anchors"],
            "reserved_at":expected["reserved_at"], "anchor_at":expected.get("anchor_at")}


def priority(q):
    mapping = check_mapping(q)
    return {"retention":0,"transfer":1,"acquisition":2}.get(mapping["kind"],3) if mapping else 3
