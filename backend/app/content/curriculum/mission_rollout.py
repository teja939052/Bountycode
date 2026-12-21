"""Source-bound checkpoint index for the existing placement curriculum.

A checkpoint is a read-only route to eligible independent questions. It does
not certify a lesson, create an attempt, or assign learner evidence.
"""
from functools import lru_cache
import json
from pathlib import Path

from app.content.curriculum.kinetic_intake import load_kinetic_intake
from app.content.lesson_release import lesson_digest

MANIFEST = Path(__file__).resolve().parents[2] / "data/intake/cresnel_v1/rollout_400_language_checkpoint_01.json"
MANIFESTS = {
    1: MANIFEST,
    2: MANIFEST.with_name("rollout_400_java_dsa_checkpoint_02.json"),
    3: MANIFEST.with_name("rollout_400_foundations_checkpoint_03.json"),
    4: MANIFEST.with_name("rollout_400_systems_checkpoint_04.json"),
    5: MANIFEST.with_name("rollout_partial_placement_checkpoint_05.json"),
}
EXPECTED_COUNTS = {1: {"c": 100, "cpp": 120, "python": 110, "java": 70},
                   2: {"java": 50, "dsa": 350},
                   3: {"ct": 90, "pseudocode": 90, "dsa": 50, "quant": 80, "verbal": 90},
                   4: {"sql": 75, "dbms": 55, "os": 60, "cn": 60, "oop": 60, "git_se": 60, "quant": 30},
                   # Explicit partial intake, not a completed 400-module batch.
                   5: {"quant": 65, "reasoning": 115, "interview": 75}}


def validate_checkpoint_batch(document, records, *, batch=1):
    """Reject duplicates, changed source, mixed domains and incomplete groups."""
    if not isinstance(document, dict) or document.get("schema") != "learning_checkpoint_batch/1" or document.get("status") != "DRAFT_REVIEW_ONLY":
        raise ValueError("Invalid checkpoint manifest")
    expected = EXPECTED_COUNTS.get(batch)
    if expected is None:
        raise ValueError("Unknown checkpoint batch")
    groups = document.get("groups")
    if not isinstance(groups, list):
        raise ValueError("Missing checkpoint groups")
    seen, result, counts = set(), {}, {}
    for group in groups:
        if not isinstance(group, dict):
            raise ValueError("Invalid checkpoint group")
        gid, domain, modules = group.get("group_id"), group.get("domain"), group.get("modules")
        if (not isinstance(gid, str) or not gid.startswith(f"rollout-{batch:02d}-") or gid in result or
                domain not in expected or not isinstance(modules, list) or len(modules) != 5):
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
    expected_total = sum(expected.values())
    if counts != expected or len(result) != expected_total // 5 or len(seen) != expected_total:
        raise ValueError("Incomplete checkpoint batch")
    return result


def validate_rollout(records, documents):
    """Reject cross-batch duplicate lesson identities before exposing checkpoints."""
    result, seen = {}, set()
    for batch, document in sorted(documents.items()):
        groups = validate_checkpoint_batch(document, records, batch=batch)
        ids = {slug for group in groups.values() for slug in group}
        if seen & ids or result.keys() & groups.keys():
            raise ValueError("Duplicate checkpoint identity across batches")
        seen.update(ids)
        result.update(groups)
    return result


@lru_cache(maxsize=1)
def _all_checkpoint_groups():
    try:
        return validate_rollout(load_kinetic_intake(),
            {batch: json.loads(path.read_text(encoding="utf-8")) for batch, path in MANIFESTS.items()})
    except (OSError, ValueError, TypeError, KeyError):
        return {}


def checkpoint_groups(batch=None):
    # Never expose a mutable cached index, or partially accept a stale manifest.
    groups = _all_checkpoint_groups()
    return {gid: ids for gid, ids in groups.items()
            if batch is None or gid.startswith(f"rollout-{batch:02d}-")}


def checkpoint_for(lesson_id):
    return next(((gid, ids) for gid, ids in _all_checkpoint_groups().items() if ids[-1] == lesson_id), None)
