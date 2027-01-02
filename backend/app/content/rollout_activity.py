"""Bind only explicitly implemented formative labs to their exact source revision.

This is a presentation mapping, not an approval or publication record.
"""
from functools import lru_cache
import json
import re
from pathlib import Path
from app.content.lesson_release import lesson_digest

MANIFEST = Path(__file__).resolve().parents[1] / "data/intake/cresnel_v1/rollout_activity_bindings_v1.json"


@lru_cache(maxsize=1)
def _bindings():
    try:
        document = json.loads(MANIFEST.read_text(encoding="utf-8"))
        if document["schema"] != "rollout-activity-bindings/1" or document["status"] != "IMPLEMENTED_BROWSER_UNVERIFIED":
            return {}
        rows = document["bindings"]
        if not isinstance(rows, dict):
            return {}
        for slug, row in rows.items():
            if (not isinstance(slug, str) or not isinstance(row, dict)
                    or set(row) != {"model_id", "source_sha256", "version", "skill_id"}
                    or any(not isinstance(value, str) or not value for value in row.values())
                    or not re.fullmatch(r"rollout-(quant|reasoning|sql|dbms|os|cn|oop|verbal|hr)-[0-9]{3}", row["model_id"])
                    or not re.fullmatch(r"[a-f0-9]{64}", row["source_sha256"])):
                return {}
        models = [row["model_id"] for row in rows.values()]
        if len(set(models)) != len(models):
            return {}
        return rows
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return {}


def activity_model(raw, slug):
    if not isinstance(raw, dict) or raw.get("slug") != slug or raw.get("lesson_id") != slug:
        return None
    row = _bindings().get(slug)
    if not row or not isinstance(raw.get("activity_design"), dict) or raw["activity_design"].get("status") != "SPEC_ONLY":
        return None
    if raw.get("version") != row["version"] or raw.get("skill_id") != row["skill_id"]:
        return None
    # The approved projection is a copy with release metadata appended by the
    # canonical resolver. Reconstruct the original draft before hashing.
    if raw.get("release_source_sha256"):
        source = dict(raw)
        source.pop("release_source_sha256")
        source.update(trust_status="UNVERIFIED", publication_status="UNPUBLISHED", review_state="unverified")
    else:
        source = raw
    if lesson_digest(source) != row["source_sha256"]:
        return None
    return row["model_id"]
