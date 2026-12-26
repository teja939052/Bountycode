"""Immutable source + explicit, hash-bound reviewer approval for Kinetic lessons.

A source draft stays unchanged. An approval is a versioned repository artifact
written only after an actual human review. A missing, changed or invalid
approval fails closed. This module never generates approvals automatically.
"""
from copy import deepcopy
from functools import lru_cache
from pathlib import Path
import hashlib
import json

MANIFEST = Path(__file__).resolve().parents[1] / "data" / "releases" / "lesson_approvals.json"


def lesson_digest(raw):
    return hashlib.sha256(json.dumps(raw, sort_keys=True, ensure_ascii=False,
        separators=(",", ":"), allow_nan=False).encode("utf-8")).hexdigest()


@lru_cache(maxsize=1)
def load_approvals():
    try:
        doc = json.loads(MANIFEST.read_text(encoding="utf-8"))
        if doc.get("schema_version") != 1 or not isinstance(doc.get("approvals"), list):
            return {}
        approvals = {}
        seen = set()
        for row in doc["approvals"]:
            if not isinstance(row, dict) or not isinstance(row.get("lesson_id"), str):
                return {}
            slug = row["lesson_id"]
            if slug in seen:
                return {}  # duplicate approval identity fails closed
            seen.add(slug)
            approvals[slug] = row
        return approvals
    except (OSError, ValueError, TypeError, AttributeError):
        return {}


def approved_projection(raw, slug, approval=None):
    """Return only a copy; no in-place mutation of immutable intake."""
    if not isinstance(raw, dict) or not isinstance(approval, dict):
        return raw
    if raw.get("trust_status") != "UNVERIFIED" or raw.get("publication_status") != "UNPUBLISHED":
        return raw
    if raw.get("lesson_id") != slug or raw.get("slug") != slug:
        return raw
    if raw.get("authoring_schema") == "cresnel-canonical-v1":
        if approval.get("release_kind") != "cresnel-canonical-v1":
            return raw
        if approval.get("source_revision") != raw.get("source_revision"):
            return raw
        if any(not isinstance(approval.get(k), str) or not approval[k].strip()
               for k in ("assessment_evidence", "runtime_evidence")):
            return raw
    elif not slug.startswith("kinetic."):
        return raw
    if approval.get("lesson_id") != slug or approval.get("decision") != "APPROVED":
        return raw
    version = raw.get("content_version") if raw.get("authoring_schema") == "cresnel-canonical-v1" else raw.get("version")
    if approval.get("version") != str(version) or approval.get("skill_id") != raw.get("skill_id"):
        return raw
    if any(not isinstance(approval.get(k), str) or not approval[k].strip()
           for k in ("reviewer", "review_evidence", "reviewed_at")):
        return raw
    if approval.get("source_sha256") != lesson_digest(raw):
        return raw
    out = deepcopy(raw)
    out.update(trust_status="TRUSTED", publication_status="PUBLISHED", review_state="human_reviewed",
               release_source_sha256=approval["source_sha256"])
    return out
