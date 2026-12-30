"""Deterministic duplicate resolution for the question release-review queue.

This module is a read-only projection over the existing recovery candidates. It
does not create a question bank, alter a candidate payload, transition trust or
publication state, or write to a database.

Three independent duplicate signals are retained:

* normalized prompt wording;
* the recovery/content fingerprint; and
* the original source question identity.

Signals are joined into connected duplicate components so one candidate cannot
be kept for one duplicate signal and dropped for another. A component's stable
representative is selected only from explicit quality evidence already present
on the candidate: structural score, independent correctness evidence status,
source hash, and finally candidate ID. Input ordering is never a decision
factor.
"""

from __future__ import annotations

from collections import defaultdict
from copy import deepcopy
import hashlib
import json
import math
import re
import unicodedata
from typing import Any, Iterable, Mapping

from app.services.question_bank_audit import content_fingerprint


SERVICE_VERSION = "question-duplicate-resolution.v1"
DEFAULT_TARGET_UNIQUE_COUNT = 10_000

GROUP_NORMALIZED_PROMPT = "normalized_prompt"
GROUP_CONTENT_FINGERPRINT = "content_fingerprint"
GROUP_SOURCE_QUESTION_ID = "source_question_id"
GROUP_TYPES = (
    GROUP_NORMALIZED_PROMPT,
    GROUP_CONTENT_FINGERPRINT,
    GROUP_SOURCE_QUESTION_ID,
)

_PROMPT_FIELDS = ("question", "prompt", "text", "question_text")
_SOURCE_ID_FIELDS = (
    "source_question_id",
    "question_id",
    "source_record_id",
    "source_id",
    "id",
)
_STATUS_RANKS = {
    "passed": 3,
    "pass": 3,
    "verified": 3,
    "independent_verified": 3,
    "success": 3,
    "pending": 2,
    "review_pending": 2,
    "human_review_pending": 2,
    "not_run": 1,
    "missing": 0,
    "unknown": 0,
    "failed": 0,
    "blocked": 0,
    "invalid": 0,
}


def _mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _payload(candidate: Mapping[str, Any]) -> Mapping[str, Any]:
    payload = candidate.get("payload")
    return payload if isinstance(payload, Mapping) else candidate


def _json_key(value: Any) -> str:
    try:
        return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str)
    except (TypeError, ValueError):
        return repr(value)


def _record_key(candidate: Mapping[str, Any]) -> str:
    return hashlib.sha256(_json_key(candidate).encode("utf-8", errors="replace")).hexdigest()


def normalize_prompt(value: Any) -> str | None:
    """Return a conservative, deterministic wording key.

    Case, Unicode compatibility forms, repeated whitespace, and terminal
    punctuation are normalized. Internal punctuation and numbers remain, so
    prompts that differ in an actual operator or constraint are not silently
    merged.
    """

    text = _text(value)
    if not text:
        return None
    text = unicodedata.normalize("NFKC", text).casefold()
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"[.!?。？！]+$", "", text).strip()
    return text or None


def _candidate_id(candidate: Mapping[str, Any], record_key: str) -> str:
    explicit = _text(candidate.get("candidate_id"))
    if explicit:
        return explicit
    payload_id = _text(_payload(candidate).get("id"))
    if payload_id:
        return payload_id
    # This is an internal projection key, not a source identity and is never
    # written back to a bank.
    return f"unidentified:{record_key}"


def _prompt_key(candidate: Mapping[str, Any]) -> str | None:
    payload = _payload(candidate)
    for source in (candidate, payload):
        for field in _PROMPT_FIELDS:
            prompt = normalize_prompt(source.get(field))
            if prompt:
                return prompt
    return None


def _content_key(candidate: Mapping[str, Any]) -> tuple[str | None, str]:
    """Use the recovery fingerprint, deriving one only when absent.

    The declared recovery fingerprint is the canonical identity produced by
    ``question_candidate_recovery``. A derived fingerprint is a safe fallback
    for review fixtures or legacy candidates that do not carry that wrapper
    field. A disagreement is surfaced as metadata, never repaired here.
    """

    payload = _payload(candidate)
    declared_values = (
        candidate.get("fingerprint"),
        candidate.get("content_fingerprint"),
        payload.get("content_fingerprint"),
    )
    declared = next((_text(value) for value in declared_values if _text(value)), "")
    try:
        derived = content_fingerprint(payload)
    except (TypeError, ValueError):
        derived = ""
    if declared:
        return declared, ("declared" if not derived or declared == derived else "declared_conflicts_with_derived")
    return (derived or None), "derived" if derived else "missing"


def _source_identity(candidate: Mapping[str, Any]) -> tuple[str | None, str | None, bool]:
    """Extract the original question identity, never the recovery wrapper ID."""

    payload = _payload(candidate)
    identity = _mapping(candidate.get("source_candidate_identity"))
    source_evidence = _mapping(candidate.get("source_evidence"))
    record = _mapping(source_evidence.get("record"))
    containers = (
        ("candidate.source_candidate_identity", identity),
        ("candidate", candidate),
        ("candidate.source_evidence.record", record),
        ("payload", payload),
    )

    values: list[tuple[str, str]] = []
    for source, container in containers:
        for field in _SOURCE_ID_FIELDS:
            value = _text(container.get(field))
            if value:
                values.append((f"{source}.{field}", value))
    if not values:
        return None, None, False

    # Candidate ID is intentionally not among the fields above. It identifies
    # a recovery wrapper; payload.id/source evidence identify the source item.
    unique = {value.casefold() for _, value in values}
    if len(unique) > 1:
        return None, None, True
    value = values[0][1]
    return value, value.casefold(), False


def _first_path_value(root: Mapping[str, Any], paths: tuple[tuple[str, ...], ...]) -> tuple[Any, str | None]:
    for path in paths:
        current: Any = root
        for part in path:
            if not isinstance(current, Mapping) or part not in current:
                current = None
                break
            current = current[part]
        if current is not None:
            return current, ".".join(path)
    return None, None


def _numeric_score(value: Any) -> float | int | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def _structural_evidence(candidate: Mapping[str, Any]) -> dict[str, Any]:
    payload = _payload(candidate)
    paths = (
        ("structural_score",),
        ("structural", "score"),
        ("structural", "quality_score"),
        ("quality", "structural_score"),
        ("quality", "structural", "score"),
        ("content_completeness", "score"),
        ("quality", "score"),
    )
    for root_name, root in (("candidate", candidate), ("payload", payload)):
        value, path = _first_path_value(root, paths)
        score = _numeric_score(value)
        if score is not None:
            return {
                "score": score,
                "score_source": f"{root_name}.{path}",
                "score_present": True,
            }
    return {"score": None, "score_source": None, "score_present": False}


def _status_from_value(value: Any) -> tuple[str, int] | None:
    status = _text(value).casefold().replace(" ", "_")
    if not status:
        return None
    return status, _STATUS_RANKS.get(status, 0)


def _independent_evidence(candidate: Mapping[str, Any]) -> dict[str, Any]:
    payload = _payload(candidate)
    # These fields explicitly describe independent evidence. Generic runtime
    # status is deliberately ignored unless it also carries the independent
    # correctness flag.
    explicit_paths = (
        ("independent_evidence_status",),
        ("independent_verification_status",),
        ("independent_evidence", "status"),
        ("independent_verification", "status"),
    )
    for root_name, root in (("candidate", candidate), ("payload", payload)):
        value, path = _first_path_value(root, explicit_paths)
        parsed = _status_from_value(value)
        if parsed:
            status, rank = parsed
            return {"status": status, "rank": rank, "source": f"{root_name}.{path}"}

    validation = _mapping(candidate.get("execution_validation"))
    if not validation:
        validation = _mapping(payload.get("execution_validation"))
    if validation.get("independent_correctness_verified") is True:
        parsed = _status_from_value(validation.get("status")) or ("verified", 3)
        return {"status": parsed[0], "rank": parsed[1], "source": "execution_validation.independent_correctness_verified"}
    if validation.get("independent_correctness_verified") is False:
        return {"status": "failed", "rank": 0, "source": "execution_validation.independent_correctness_verified"}
    return {"status": "missing", "rank": 0, "source": None}


def _source_hash(candidate: Mapping[str, Any]) -> tuple[str, str | None]:
    evidence = _mapping(candidate.get("source_evidence"))
    record = _mapping(evidence.get("record"))
    provenance = _mapping(evidence.get("provenance"))
    paths = (
        ("source_hash",),
        ("source_file_sha256",),
        ("source_payload_sha256",),
        ("record_sha256",),
        ("source_evidence", "source_file_sha256"),
        ("source_evidence", "source_payload_sha256"),
        ("source_evidence", "record_sha256"),
        ("source_evidence", "record", "source_file_sha256"),
        ("source_evidence", "provenance", "source_file_sha256"),
        ("source_evidence", "provenance", "source_payload_sha256"),
    )
    roots = (("candidate", candidate), ("candidate.source_evidence", evidence), ("source.record", record), ("source.provenance", provenance))
    for root_name, root in roots:
        relative_paths = paths if root_name == "candidate" else tuple(path[1:] for path in paths if path and path[0] == "source_evidence")
        value, path = _first_path_value(root, relative_paths)
        value_text = _text(value)
        if value_text:
            return value_text, f"{root_name}.{path}"
    return "", None


def _provenance(candidate: Mapping[str, Any], source_question_id: str | None, source_hash: str) -> dict[str, Any]:
    """Copy evidence pointers into the projection; never drop source context."""

    result: dict[str, Any] = {
        "source_question_id": source_question_id,
        "source_hash": source_hash or None,
    }
    for field in (
        "source_evidence",
        "source_candidate_identity",
        "source_bank_path",
        "record_sha256",
        "source_payload_sha256",
        "source_content_fingerprint",
        "source_hash",
        "fingerprint",
    ):
        if field in candidate:
            result[field] = deepcopy(candidate[field])
    return result


def _quality_projection(candidate: Mapping[str, Any]) -> dict[str, Any]:
    structural = _structural_evidence(candidate)
    independent = _independent_evidence(candidate)
    source_hash, source_hash_source = _source_hash(candidate)
    return {
        "structural_score": structural["score"],
        "structural_score_source": structural["score_source"],
        "structural_score_present": structural["score_present"],
        "independent_evidence_status": independent["status"],
        "independent_evidence_rank": independent["rank"],
        "independent_evidence_source": independent["source"],
        "source_hash": source_hash or None,
        "source_hash_source": source_hash_source,
    }


def _quality_sort_key(entry: Mapping[str, Any]) -> tuple[Any, ...]:
    quality = _mapping(entry.get("quality_evidence"))
    score = quality.get("structural_score")
    score_value = float(score) if isinstance(score, (int, float)) and not isinstance(score, bool) else -1.0
    rank = quality.get("independent_evidence_rank")
    rank_value = int(rank) if isinstance(rank, int) and not isinstance(rank, bool) else 0
    source_hash = _text(quality.get("source_hash"))
    candidate_id = _text(entry.get("candidate_id")) or str(entry.get("record_key") or "")
    return (
        -score_value,
        -rank_value,
        0 if source_hash else 1,
        source_hash.casefold(),
        candidate_id.casefold(),
        str(entry.get("record_key") or ""),
    )


def _group_id(group_type: str, key: str) -> str:
    digest = hashlib.sha256(f"{group_type}:{key}".encode("utf-8")).hexdigest()
    return f"{group_type}:{digest}"


class _DisjointSet:
    def __init__(self, count: int) -> None:
        self.parent = list(range(count))

    def find(self, value: int) -> int:
        while self.parent[value] != value:
            self.parent[value] = self.parent[self.parent[value]]
            value = self.parent[value]
        return value

    def union(self, left: int, right: int) -> None:
        left_root = self.find(left)
        right_root = self.find(right)
        if left_root != right_root:
            self.parent[right_root] = left_root


def _validate_target(target_unique_count: int | None, target_count: int | None) -> int | None:
    if target_count is not None:
        if target_unique_count not in (None, DEFAULT_TARGET_UNIQUE_COUNT, target_count):
            raise ValueError("target_count conflicts with target_unique_count")
        target_unique_count = target_count
    if target_unique_count is not None and (type(target_unique_count) is not int or target_unique_count < 0):
        raise ValueError("target_unique_count must be a non-negative integer or None")
    return target_unique_count


def resolve_question_duplicates(
    candidates: Iterable[Mapping[str, Any]],
    *,
    target_unique_count: int | None = DEFAULT_TARGET_UNIQUE_COUNT,
    target_count: int | None = None,
) -> dict[str, Any]:
    """Build a deterministic duplicate-resolution projection.

    The input is materialized only for this report. Candidate mappings and
    payloads are never changed. The output contains IDs, evidence scores and
    provenance pointers, not question payloads, answer keys, or test cases.
    """

    target = _validate_target(target_unique_count, target_count)
    entries: list[dict[str, Any]] = []
    for candidate in candidates:
        if not isinstance(candidate, Mapping):
            # Preserve a deterministic review row for malformed inventory
            # input; it cannot enter a duplicate group or be published here.
            candidate = {"candidate_id": "", "malformed_candidate": True}
        record_key = _record_key(candidate)
        candidate_id = _candidate_id(candidate, record_key)
        prompt = _prompt_key(candidate)
        fingerprint, fingerprint_source = _content_key(candidate)
        source_question_id, source_key, source_conflict = _source_identity(candidate)
        source_hash, _ = _source_hash(candidate)
        entries.append(
            {
                "candidate_id": candidate_id,
                "record_key": record_key,
                "normalized_prompt": prompt,
                "content_fingerprint": fingerprint,
                "content_fingerprint_source": fingerprint_source,
                "source_question_id": source_question_id,
                "source_key": source_key,
                "source_identity_conflict": source_conflict,
                "quality_evidence": _quality_projection(candidate),
                "provenance": _provenance(candidate, source_question_id, source_hash),
            }
        )

    # Stable ordering makes the report independent of input ordering, including
    # the order in which a source inventory was discovered.
    entries.sort(key=lambda row: (_text(row["candidate_id"]).casefold(), row["record_key"]))
    dsu = _DisjointSet(len(entries))
    grouped: dict[tuple[str, str], list[int]] = defaultdict(list)

    for index, entry in enumerate(entries):
        values = (
            (GROUP_NORMALIZED_PROMPT, entry.get("normalized_prompt")),
            (GROUP_CONTENT_FINGERPRINT, entry.get("content_fingerprint")),
            (GROUP_SOURCE_QUESTION_ID, entry.get("source_key") if not entry.get("source_identity_conflict") else None),
        )
        for group_type, key in values:
            if not isinstance(key, str) or not key:
                continue
            group_key = (group_type, key)
            grouped[group_key].append(index)

    duplicate_group_specs = []
    for group_key in sorted(grouped, key=lambda item: (GROUP_TYPES.index(item[0]), item[1])):
        indexes = grouped[group_key]
        if len(indexes) < 2:
            continue
        for other in indexes[1:]:
            dsu.union(indexes[0], other)
        duplicate_group_specs.append((group_key, tuple(indexes)))

    components: dict[int, list[int]] = defaultdict(list)
    for index in range(len(entries)):
        components[dsu.find(index)].append(index)
    duplicate_components = {
        root: indexes for root, indexes in components.items() if len(indexes) > 1
    }

    representative_by_root: dict[int, int] = {}
    for root, indexes in duplicate_components.items():
        representative_by_root[root] = min(indexes, key=lambda index: _quality_sort_key(entries[index]))

    entry_root = {index: dsu.find(index) for index in range(len(entries))}
    grouped_indexes = {index for _, indexes in duplicate_group_specs for index in indexes}
    decisions: list[dict[str, Any]] = []
    for index, entry in enumerate(entries):
        root = entry_root[index]
        grouped_duplicate = root in duplicate_components
        representative = representative_by_root.get(root, index)
        keep = index == representative
        if grouped_duplicate:
            decision = "KEEP_REPRESENTATIVE" if keep else "DROP_DUPLICATE"
        else:
            decision = "KEEP_UNGROUPED"
        reasons = []
        if index in grouped_indexes:
            reasons = [
                group_key[0]
                for group_key, indexes in duplicate_group_specs
                if index in indexes
            ]
        decisions.append(
            {
                "candidate_id": entry["candidate_id"],
                "record_key": entry["record_key"],
                "decision": decision,
                "keep": keep,
                "representative_candidate_id": entries[representative]["candidate_id"],
                    "duplicate_reasons": sorted(set(reasons), key=GROUP_TYPES.index),
                "quality_evidence": deepcopy(entry["quality_evidence"]),
                "provenance": deepcopy(entry["provenance"]),
            }
        )

    decisions.sort(key=lambda row: (_text(row["candidate_id"]).casefold(), row["record_key"]))
    decision_by_key = {(row["candidate_id"], row["record_key"]): row for row in decisions}

    duplicate_groups: list[dict[str, Any]] = []
    for (group_type, key), indexes in duplicate_group_specs:
        root = entry_root[indexes[0]]
        representative = entries[representative_by_root[root]]
        members = []
        for index in sorted(indexes, key=lambda item: (_text(entries[item]["candidate_id"]).casefold(), entries[item]["record_key"])):
            entry = entries[index]
            decision = decision_by_key[(entry["candidate_id"], entry["record_key"])]
            members.append(
                {
                    "candidate_id": entry["candidate_id"],
                    "record_key": entry["record_key"],
                    "decision": decision["decision"],
                    "keep": decision["keep"],
                    "provenance": deepcopy(entry["provenance"]),
                }
            )
        duplicate_groups.append(
            {
                "group_id": _group_id(group_type, key),
                "group_type": group_type,
                "key": key,
                "member_count": len(members),
                "member_candidate_ids": [member["candidate_id"] for member in members],
                "representative_candidate_id": representative["candidate_id"],
                "members": members,
            }
        )

    components_projection: list[dict[str, Any]] = []
    for root, indexes in sorted(
        duplicate_components.items(),
        key=lambda item: (_text(entries[representative_by_root[item[0]]]["candidate_id"]).casefold(), entries[representative_by_root[item[0]]]["record_key"]),
    ):
        member_ids = sorted(
            (entries[index]["candidate_id"] for index in indexes),
            key=str.casefold,
        )
        component_groups = sorted(
            (
                _group_id(group_type, key)
                for (group_type, key), group_indexes in duplicate_group_specs
                if any(index in indexes for index in group_indexes)
            )
        )
        representative = entries[representative_by_root[root]]
        components_projection.append(
            {
                "component_id": f"duplicate-component:{hashlib.sha256('|'.join(member_ids).encode('utf-8')).hexdigest()}",
                "member_count": len(indexes),
                "member_candidate_ids": member_ids,
                "group_ids": component_groups,
                "representative_candidate_id": representative["candidate_id"],
                "selection_order": [
                    "structural_score_desc",
                    "independent_evidence_rank_desc",
                    "source_hash_asc",
                    "candidate_id_asc",
                ],
            }
        )

    processed = len(entries)
    unique_after_resolution = processed - sum(len(indexes) - 1 for indexes in duplicate_components.values())
    unique_prompt_count = len({entry["normalized_prompt"] for entry in entries if entry["normalized_prompt"]})
    unique_fingerprint_count = len({entry["content_fingerprint"] for entry in entries if entry["content_fingerprint"]})
    unique_source_count = len({entry["source_key"] for entry in entries if entry["source_key"] and not entry["source_identity_conflict"]})
    dropped = processed - unique_after_resolution
    target_deficit = max(target - unique_after_resolution, 0) if target is not None else None
    excess = max(unique_after_resolution - target, 0) if target is not None else None
    group_counts = {
        group_type: {
            "groups": sum(1 for group in duplicate_groups if group["group_type"] == group_type),
            "records_in_groups": sum(group["member_count"] for group in duplicate_groups if group["group_type"] == group_type),
            "duplicate_reductions": sum(group["member_count"] - 1 for group in duplicate_groups if group["group_type"] == group_type),
        }
        for group_type in GROUP_TYPES
    }

    return {
        "service_version": SERVICE_VERSION,
        "summary": {
            "processed": processed,
            "unique_after_resolution": unique_after_resolution,
            "unique_count": unique_after_resolution,
            "unique_normalized_prompts": unique_prompt_count,
            "unique_content_fingerprints": unique_fingerprint_count,
            "unique_source_question_ids": unique_source_count,
            "duplicate_group_count": len(duplicate_groups),
            "duplicate_component_count": len(duplicate_components),
            "duplicate_records_dropped": dropped,
            "representatives_kept": unique_after_resolution,
            "target_unique_count": target,
            "unique_question_deficit": target_deficit,
            "unique_question_excess": excess,
            "group_counts": group_counts,
        },
        "unique_counts": {
            "records_processed": processed,
            "after_resolution": unique_after_resolution,
            "normalized_prompts": unique_prompt_count,
            "content_fingerprints": unique_fingerprint_count,
            "source_question_ids": unique_source_count,
        },
        "deficits": {
            "target_unique_questions": target,
            "available_unique_questions": unique_after_resolution,
            "unique_question_deficit": target_deficit,
            "unique_question_excess": excess,
            "duplicate_records_to_review": dropped,
        },
        "duplicate_groups": duplicate_groups,
        "duplicate_components": components_projection,
        "records": decisions,
        "policy": {
            "review_projection_only": True,
            "content_mutated": False,
            "bank_modified": False,
            "trust_transition_performed": False,
            "publication_transition_performed": False,
            "question_payloads_emitted": False,
            "answers_emitted": False,
            "private_tests_emitted": False,
            "provenance_preserved": True,
            "representative_selection": "explicit_structural_score_then_independent_evidence_then_source_hash_then_candidate_id",
            "input_order_affects_selection": False,
        },
    }


resolve_duplicates = resolve_question_duplicates
build_duplicate_resolution_projection = resolve_question_duplicates


__all__ = [
    "SERVICE_VERSION",
    "DEFAULT_TARGET_UNIQUE_COUNT",
    "GROUP_NORMALIZED_PROMPT",
    "GROUP_CONTENT_FINGERPRINT",
    "GROUP_SOURCE_QUESTION_ID",
    "normalize_prompt",
    "resolve_question_duplicates",
    "resolve_duplicates",
    "build_duplicate_resolution_projection",
]
