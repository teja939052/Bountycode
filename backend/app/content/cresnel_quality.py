"""Validate source-bound quality enrichment for existing Cresnel stories.

The original intake stays immutable. This enrichment is formative and never
authorizes release, independent grading, or automatic misconception labels.
"""
from hashlib import sha256
import json
from .lesson_release import lesson_digest

JAVA_QUALITY_IDS = (
    "java.jvm.architecture.01", "coding.variables.intro.01", "java.types_objects.01",
    "java.arrays.declaration.01", "java.methods.01",
)
DSA_QUALITY_IDS = (
    "dsa.arrays.traversal.01", "dsa.prefix_sum.01", "dsa.hashing.frequency.01",
    "dsa.sliding_window.max_sum.01", "dsa.binary_search.01",
)
APTITUDE_QUALITY_IDS = (
    "aptitude.percentage.fundamentals.01", "aptitude.profit_loss.01",
    "aptitude.compound_interest.01", "aptitude.combined_work.01", "aptitude.relative_speed.01",
)
QUALITY_IDS = JAVA_QUALITY_IDS + DSA_QUALITY_IDS + APTITUDE_QUALITY_IDS
QUALITY_GROUPS = {
    "java-foundations-01": ("java_foundations_quality_01.json", JAVA_QUALITY_IDS),
    "dsa-patterns-01": ("dsa_patterns_quality_01.json", DSA_QUALITY_IDS),
    "aptitude-foundations-01": ("aptitude_foundations_quality_01.json", APTITUDE_QUALITY_IDS),
}
# Allocation domain is explicit: skill namespaces can cross subject boundaries,
# so neither the lesson slug nor the skill ID is a reliable domain classifier.
QUALITY_GROUP_DOMAINS = {
    "java-foundations-01": "Java",
    "dsa-patterns-01": "DSA",
    "aptitude-foundations-01": "Quantitative aptitude",
}
LAYOUTS = {"array", "flow", "relation", "timeline", "passage"}


def _text(value, maximum):
    return isinstance(value, str) and 0 < len(value.strip()) and len(value) <= maximum


def valid_trace(trace, code):
    if not isinstance(trace, dict) or not _text(code, 20000):
        return False
    if set(trace) != {"version", "provenance", "execution_verified", "title", "source_sha256", "complexity", "frames"}:
        return False
    if (trace["version"] != "practice-walkthrough-v1" or trace["provenance"] != "authored_model"
            or trace["execution_verified"] is not False or not _text(trace["title"], 120)
            or trace["source_sha256"] != sha256(code.encode()).hexdigest()):
        return False
    cost = trace["complexity"]
    if cost is not None and (not isinstance(cost, dict) or set(cost) != {"time", "space", "assumptions"}
                             or not all(_text(v, 240) for v in cost.values())):
        return False
    frames = trace["frames"]
    if not isinstance(frames, list) or not 2 <= len(frames) <= 80:
        return False
    for frame in frames:
        if (not isinstance(frame, dict) or set(frame) != {"source_line", "caption", "layout", "cells"}
                or type(frame["source_line"]) is not int or not 1 <= frame["source_line"] <= len(code.splitlines())
                or frame["layout"] not in LAYOUTS or not _text(frame["caption"], 500)):
            return False
        cells = frame["cells"]
        if (not isinstance(cells, list) or not 1 <= len(cells) <= 12
                or any(not isinstance(c, dict) or set(c) != {"label", "value"}
                       or not _text(c["label"], 80) or not _text(c["value"], 180) for c in cells)
                or len({c["label"] for c in cells}) != len(cells)):
            return False
    return True


def quality_for(root, draft):
    """Return the exact reviewed-source-bound enrichment, or reject changes.

    A malformed/missing enrichment for these explicitly enriched identities must not silently
    fall back to the old content. Other stories retain their own contract.
    """
    slug = draft.get("base_lesson_id")
    if slug not in QUALITY_IDS:
        return None
    group_id, (filename, ids) = next((g, v) for g, v in QUALITY_GROUPS.items() if slug in v[1])
    doc = json.loads((root / "data/intake/cresnel_v1" / filename).read_text(encoding="utf-8"))
    if (doc.get("schema") != "cresnel_quality_enrichment/1"
            or doc.get("status") != "UNVERIFIED_UNPUBLISHED"
            or doc.get("group_id") != group_id
            or set(doc.get("lessons", {})) != set(ids)):
        raise ValueError("Unexpected quality enrichment catalogue")
    item = doc["lessons"][slug]
    if item.get("base_story_sha256") != lesson_digest(draft):
        raise ValueError("Stale story enrichment")
    phases = [s["phase"] for s in draft["scenes"]]
    scenes = item.get("scenes")
    if (not isinstance(scenes, list) or len(scenes) != len(phases)
            or any(not isinstance(s, dict) or set(s) != {"phase", "narration", "hints"}
                   or s["phase"] != p or not _text(s["narration"], 1200)
                   or not isinstance(s["hints"], list) or len(s["hints"]) != 2
                   or not all(_text(h, 240) for h in s["hints"]) or len(set(s["hints"])) != 2
                   for s, p in zip(scenes, phases))):
        raise ValueError("Invalid scene enrichment")
    transfer_code = draft["formative_transfer"].get("code")
    if "transfer_program" in item:
        program = item["transfer_program"]
        if (transfer_code is not None or draft["formative_transfer"].get("scored") is not False
                or not isinstance(program, dict) or set(program) != {"language", "code", "expected_stdout"}
                or program["language"] != draft["example"]["language"]
                or not _text(program["code"], 20000) or not _text(program["expected_stdout"], 2000)):
            raise ValueError("Invalid authored transfer program")
        transfer_code = program["code"]
    if draft["example"].get("language") == "conceptual" and draft["example"].get("code") is None and transfer_code is None:
        if "example_trace" in item or "transfer_trace" in item or "transfer_program" in item:
            raise ValueError("Conceptual enrichment cannot claim executable traces")
        from .cresnel_review import LAB_IDS
        if slug not in LAB_IDS:
            raise ValueError("Conceptual enrichment requires an existing visual lab")
    elif not valid_trace(item.get("example_trace"), draft["example"].get("code")) or not valid_trace(
            item.get("transfer_trace"), transfer_code):
        raise ValueError("Invalid or stale authored trace")
    interview = item.get("interview")
    if (not isinstance(interview, dict) or set(interview) != {"prompt", "reference"}
            or not _text(interview["prompt"], 500) or not _text(interview["reference"], 1200)):
        raise ValueError("Invalid formative interview")
    return item
