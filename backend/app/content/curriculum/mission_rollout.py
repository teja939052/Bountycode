"""Source-bound checkpoint index for the existing language curriculum.

A checkpoint is a read-only route to eligible independent questions. It does
not certify a lesson, create an attempt, or assign learner evidence.
"""
from functools import lru_cache
import json
from pathlib import Path

from app.content.curriculum.kinetic_intake import load_kinetic_intake
from app.content.lesson_release import lesson_digest

MANIFEST = Path(__file__).resolve().parents[2] / "data/intake/cresnel_v1/rollout_400_language_checkpoint_01.json"
EXPECTED_COUNTS = {"c": 100, "cpp": 120, "python": 110, "java": 70}


def validate_checkpoint_batch(document, records):
    """Reject duplicates, changed source, mixed domains and incomplete groups."""
    if not isinstance(document, dict) or document.get("schema") != "learning_checkpoint_batch/1" or document.get("status") != "DRAFT_REVIEW_ONLY":
        raise ValueError("Invalid checkpoint manifest")
    groups = document.get("groups")
    if not isinstance(groups, list):
        raise ValueError("Missing checkpoint groups")
    seen, result, counts = set(), {}, {}
    for group in groups:
        if not isinstance(group, dict):
            raise ValueError("Invalid checkpoint group")
        gid, domain, modules = group.get("group_id"), group.get("domain"), group.get("modules")
        if (not isinstance(gid, str) or not gid.startswith("rollout-01-") or gid in result or
                domain not in EXPECTED_COUNTS or not isinstance(modules, list) or len(modules) != 5):
            raise ValueError("Invalid checkpoint group")
        ids = []
        for item in modules:
            if not isinstance(item, dict):
                raise ValueError("Invalid checkpoint module")
            slug = item.get("lesson_id")
            if not isinstance(slug, str) or slug in seen:
                raise ValueError("Duplicate or invalid checkpoint identity")
            raw = records.get(slug)
            if (not isinstance(raw, dict) or raw.get("domain") != domain or raw.get("lesson_id") != slug or
                    item.get("source_sha256") != lesson_digest(raw)):
                raise ValueError(f"Stale or invalid checkpoint source: {slug}")
            seen.add(slug)
            ids.append(slug)
        counts[domain] = counts.get(domain, 0) + len(ids)
        result[gid] = tuple(ids)
    if counts != EXPECTED_COUNTS or len(result) != 80 or len(seen) != 400:
        raise ValueError("Incomplete 400-module checkpoint batch")
    return result


@lru_cache(maxsize=1)
def checkpoint_groups():
    # An invalid draft manifest cannot prevent unrelated existing lessons
    # from working. The explicit audit still raises and reports the defect.
    try:
        return validate_checkpoint_batch(json.loads(MANIFEST.read_text(encoding="utf-8")), load_kinetic_intake())
    except (OSError, ValueError, TypeError, KeyError):
        return {}


def checkpoint_for(lesson_id):
    return next(((gid, ids) for gid, ids in checkpoint_groups().items() if ids[-1] == lesson_id), None)
