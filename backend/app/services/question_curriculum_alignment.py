"""Deterministic alignment against the frozen question/curriculum contract.

This module is deliberately an allocation *reader*, not a content generator or
release gate.  It consumes explicit metadata already attached to a candidate
and produces a stable, review-safe report:

* ten frozen curriculum groups with 5,500 formative and 4,500 private
  independent targets;
* explicit instructional depth labels ``D1`` through ``D5``;
* a six-family independence target when family metadata is present.

Missing or ambiguous metadata is never filled from a question's topic,
domain, difficulty, type, company tags, or prose.  Such records remain
blocked.  In particular, this service does not invent canonical skill IDs or
company provenance, and it does not mutate candidates or promote content.
"""

from __future__ import annotations

from collections import Counter, defaultdict
import hashlib
import json
import re
from typing import Any, Iterable, Mapping


SERVICE_VERSION = "question-curriculum-alignment.v1"

FORMATIVE = "formative"
PRIVATE_INDEPENDENT = "private_independent"
PURPOSES = (FORMATIVE, PRIVATE_INDEPENDENT)
DEPTH_LABELS = ("D1", "D2", "D3", "D4", "D5")
INDEPENDENT_FAMILY_TARGET = 6

# These names and counts are the frozen allocation, not a projection of the
# current bank.  Keep ordering explicit: it is part of the deterministic
# report and review queue contract.
CURRICULUM_GROUPS = (
    "programming_languages",
    "computational_thinking_pseudocode",
    "dsa",
    "aptitude",
    "reasoning",
    "verbal_communication",
    "sql_dbms",
    "cs_fundamentals",
    "engineering_projects",
    "interview_hr",
)

CURRICULUM_GROUP_TARGETS: dict[str, dict[str, int]] = {
    "programming_languages": {FORMATIVE: 1_050, PRIVATE_INDEPENDENT: 1_034},
    "computational_thinking_pseudocode": {FORMATIVE: 350, PRIVATE_INDEPENDENT: 534},
    "dsa": {FORMATIVE: 1_500, PRIVATE_INDEPENDENT: 768},
    "aptitude": {FORMATIVE: 800, PRIVATE_INDEPENDENT: 386},
    "reasoning": {FORMATIVE: 650, PRIVATE_INDEPENDENT: 307},
    "verbal_communication": {FORMATIVE: 400, PRIVATE_INDEPENDENT: 245},
    "sql_dbms": {FORMATIVE: 250, PRIVATE_INDEPENDENT: 238},
    "cs_fundamentals": {FORMATIVE: 250, PRIVATE_INDEPENDENT: 430},
    "engineering_projects": {FORMATIVE: 100, PRIVATE_INDEPENDENT: 274},
    "interview_hr": {FORMATIVE: 150, PRIVATE_INDEPENDENT: 284},
}

TARGET_TOTALS = {
    purpose: sum(targets[purpose] for targets in CURRICULUM_GROUP_TARGETS.values())
    for purpose in PURPOSES
}

_GROUP_ALIASES = {
    "programming languages": "programming_languages",
    "programming_languages": "programming_languages",
    "programming": "programming_languages",
    "languages": "programming_languages",
    "computational thinking pseudocode": "computational_thinking_pseudocode",
    "computational_thinking_pseudocode": "computational_thinking_pseudocode",
    "computational thinking": "computational_thinking_pseudocode",
    "pseudocode": "computational_thinking_pseudocode",
    "dsa": "dsa",
    "data structures and algorithms": "dsa",
    "data structures algorithms": "dsa",
    "aptitude": "aptitude",
    "reasoning": "reasoning",
    "verbal communication": "verbal_communication",
    "verbal and communication": "verbal_communication",
    "verbal_communication": "verbal_communication",
    "verbal": "verbal_communication",
    "sql dbms": "sql_dbms",
    "sql and dbms": "sql_dbms",
    "sql_dbms": "sql_dbms",
    "sql": "sql_dbms",
    "database": "sql_dbms",
    "databases": "sql_dbms",
    "cs fundamentals": "cs_fundamentals",
    "cs_fundamentals": "cs_fundamentals",
    "computer science fundamentals": "cs_fundamentals",
    "engineering projects": "engineering_projects",
    "engineering_projects": "engineering_projects",
    "engineering": "engineering_projects",
    "projects": "engineering_projects",
    "interview hr": "interview_hr",
    "interview_hr": "interview_hr",
    "interview": "interview_hr",
    "hr": "interview_hr",
}

_PURPOSE_ALIASES = {
    "formative": FORMATIVE,
    "guided": FORMATIVE,
    "guided formative": FORMATIVE,
    "guided_formative": FORMATIVE,
    "practice": FORMATIVE,
    "formative practice": FORMATIVE,
    "formative_practice": FORMATIVE,
    "private independent": PRIVATE_INDEPENDENT,
    "private_independent": PRIVATE_INDEPENDENT,
    "independent": PRIVATE_INDEPENDENT,
    "independent assessment": PRIVATE_INDEPENDENT,
    "independent_assessment": PRIVATE_INDEPENDENT,
    "private assessment": PRIVATE_INDEPENDENT,
    "private_assessment": PRIVATE_INDEPENDENT,
    "private": PRIVATE_INDEPENDENT,
    "assessment": PRIVATE_INDEPENDENT,
}

_GROUP_FIELDS = (
    "curriculum_group",
    "allocation_group",
    "question_group",
    "group",
    "section",
)
_PURPOSE_FIELDS = (
    "purpose",
    "assessment_purpose",
    "question_purpose",
    "question_mode",
    "assessment_mode",
    "mode",
    "track",
)
_DEPTH_FIELDS = (
    "depth",
    "depth_label",
    "complexity_depth",
    "instructional_depth",
    "problem_depth",
    "level",
)
_FAMILY_FIELDS = (
    "independence_family_id",
    "independent_family_id",
    "question_family_id",
    "family_id",
    "family",
)
_SKILL_FIELDS = ("canonical_skill_id",)
_COMPANY_PROVENANCE_FIELDS = ("company_provenance",)
_INDEPENDENCE_FIELDS = ("is_independent", "independent")


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _token(value: Any) -> str:
    return re.sub(
        r"\s+",
        " ",
        _text(value).replace("&", " and ").replace("-", " ").replace("/", " ").casefold(),
    ).strip()


def _mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _payload(candidate: Mapping[str, Any]) -> Mapping[str, Any]:
    payload = candidate.get("payload")
    return payload if isinstance(payload, Mapping) else candidate


def _metadata_containers(candidate: Mapping[str, Any]) -> tuple[tuple[str, Mapping[str, Any]], ...]:
    """Return only explicit metadata containers, in deterministic precedence order."""

    payload = _payload(candidate)
    containers: list[tuple[str, Mapping[str, Any]]] = [("candidate", candidate)]
    source_identity = candidate.get("source_candidate_identity")
    if isinstance(source_identity, Mapping):
        # Recovery records keep source-owned canonical identifiers here. They
        # are explicit provenance, not guesses from topic or prose, so the
        # alignment report must not discard them.
        containers.append(("source_candidate_identity", source_identity))
    for prefix, root in (("candidate", candidate), ("payload", payload)):
        for name in ("metadata", "curriculum", "allocation", "mapping"):
            value = root.get(name)
            if isinstance(value, Mapping):
                containers.append((f"{prefix}.{name}", value))
    if payload is not candidate:
        containers.append(("payload", payload))
    return tuple(containers)


def _explicit_values(candidate: Mapping[str, Any], fields: tuple[str, ...]) -> list[tuple[str, Any]]:
    values: list[tuple[str, Any]] = []
    for container_name, container in _metadata_containers(candidate):
        for field in fields:
            value = container.get(field)
            if isinstance(value, str):
                if value.strip():
                    values.append((f"{container_name}.{field}", value.strip()))
            elif isinstance(value, bool) and field in _INDEPENDENCE_FIELDS:
                values.append((f"{container_name}.{field}", value))
            elif value is not None and field in _COMPANY_PROVENANCE_FIELDS:
                values.append((f"{container_name}.{field}", value))
    return values


def _resolve_text(
    candidate: Mapping[str, Any],
    fields: tuple[str, ...],
    normalizer,
    *,
    missing_issue: str,
    invalid_issue: str,
    conflict_issue: str,
) -> tuple[Any | None, list[str], str | None]:
    values = _explicit_values(candidate, fields)
    if not values:
        return None, [missing_issue], None
    resolved: list[tuple[str, Any]] = []
    invalid = False
    for source, value in values:
        normalized = normalizer(value)
        if normalized is None:
            invalid = True
        else:
            resolved.append((source, normalized))
    issues: list[str] = []
    if invalid:
        issues.append(invalid_issue)
    unique = {json.dumps(value, sort_keys=True, ensure_ascii=False) for _, value in resolved}
    if len(unique) > 1:
        issues.append(conflict_issue)
    if issues or not resolved:
        return None, sorted(set(issues or [invalid_issue])), None
    return resolved[0][1], [], resolved[0][0]


def _normalise_group(value: Any) -> str | None:
    return _GROUP_ALIASES.get(_token(value))


def _normalise_purpose(value: Any) -> str | None:
    return _PURPOSE_ALIASES.get(_token(value))


def _normalise_depth(value: Any) -> str | None:
    normalized = _text(value).upper()
    return normalized if normalized in DEPTH_LABELS else None


def _normalise_family(value: Any) -> str | None:
    normalized = _text(value)
    return normalized or None


def _normalise_skill(value: Any) -> str | None:
    normalized = _text(value)
    return normalized or None


def _record_identity(candidate: Mapping[str, Any]) -> tuple[str | None, str | None, list[str]]:
    # Recovery candidate IDs and original source-question IDs are separate
    # namespaces. Require consistency *within* a namespace, not equality
    # between the wrapper and its legitimate source payload.
    candidate_values = _explicit_values(candidate, ("candidate_id",))
    question_values = _explicit_values(candidate, ("question_id", "id"))
    candidate_ids = {value for _, value in candidate_values}
    question_ids = {value for _, value in question_values}
    if len(candidate_ids) > 1 or len(question_ids) > 1:
        return None, None, ["record_id_conflict"]
    values = candidate_values or question_values
    if not values:
        return None, None, ["record_id_missing"]
    return values[0][1], values[0][1].casefold(), []


def _record_key(candidate: Any) -> str:
    try:
        serialized = json.dumps(candidate, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str)
    except (TypeError, ValueError):
        serialized = repr(candidate)
    return hashlib.sha256(serialized.encode("utf-8", errors="replace")).hexdigest()


def _resolve_independence_flag(candidate: Mapping[str, Any]) -> tuple[str | None, list[str], str | None]:
    values = _explicit_values(candidate, _INDEPENDENCE_FIELDS)
    if not values:
        return None, [], None
    unique = {value for _, value in values}
    if len(unique) > 1:
        return None, ["independence_flag_conflict"], None
    return (PRIVATE_INDEPENDENT if next(iter(unique)) else FORMATIVE), [], values[0][0]


def _explicit_company_provenance(candidate: Mapping[str, Any]) -> tuple[Any | None, str | None, bool]:
    values = _explicit_values(candidate, _COMPANY_PROVENANCE_FIELDS)
    if not values:
        return None, None, False
    # Provenance is preserved as supplied, but never derived from ``company``
    # or ``companies``.  A conflicting value is represented as absent and is
    # surfaced as a blocked metadata issue by ``classify_candidate``.
    encoded = {json.dumps(value, sort_keys=True, ensure_ascii=False, default=str) for _, value in values}
    if len(encoded) > 1:
        return None, None, True
    return values[0][1], values[0][0], True


def classify_candidate(candidate: Mapping[str, Any]) -> dict[str, Any]:
    """Classify one candidate using explicit metadata only.

    The result is a metadata-only projection.  It never includes question
    text, answers, tests, solutions, or any other content payload.
    """

    if not isinstance(candidate, Mapping):
        return {
            "record_id": None,
            "record_key": _record_key(candidate),
            "group": None,
            "purpose": None,
            "depth": None,
            "family_id": None,
            "canonical_skill_id": None,
            "company_provenance": None,
            "company_provenance_present": False,
            "allocation_key": None,
            "blocked": True,
            "issues": ["candidate_not_mapping"],
        }

    record_id, identity_key, identity_issues = _record_identity(candidate)
    group, group_issues, group_source = _resolve_text(
        candidate,
        _GROUP_FIELDS,
        _normalise_group,
        missing_issue="curriculum_group_missing",
        invalid_issue="curriculum_group_unknown",
        conflict_issue="curriculum_group_conflict",
    )
    purpose, purpose_issues, purpose_source = _resolve_text(
        candidate,
        _PURPOSE_FIELDS,
        _normalise_purpose,
        missing_issue="purpose_missing",
        invalid_issue="purpose_unknown",
        conflict_issue="purpose_conflict",
    )
    independent_purpose, independent_issues, independent_source = _resolve_independence_flag(candidate)
    if independent_purpose:
        if purpose and purpose != independent_purpose:
            purpose_issues.append("purpose_conflicts_with_independence_flag")
            purpose = None
        elif not purpose:
            purpose_issues = [issue for issue in purpose_issues if issue != "purpose_missing"]
            purpose = independent_purpose
            purpose_source = independent_source
    elif not purpose and not independent_issues:
        purpose_issues.append("purpose_missing")
    purpose_issues.extend(independent_issues)

    depth, depth_issues, depth_source = _resolve_text(
        candidate,
        _DEPTH_FIELDS,
        _normalise_depth,
        missing_issue="depth_missing",
        invalid_issue="depth_unknown",
        conflict_issue="depth_conflict",
    )
    family_id, family_issues, family_source = _resolve_text(
        candidate,
        _FAMILY_FIELDS,
        _normalise_family,
        missing_issue="family_metadata_missing",
        invalid_issue="family_metadata_invalid",
        conflict_issue="family_metadata_conflict",
    )
    skill_id, skill_issues, skill_source = _resolve_text(
        candidate,
        _SKILL_FIELDS,
        _normalise_skill,
        missing_issue="canonical_skill_missing",
        invalid_issue="canonical_skill_invalid",
        conflict_issue="canonical_skill_conflict",
    )
    company_provenance, company_source, company_present = _explicit_company_provenance(candidate)
    company_issues = ["company_provenance_conflict"] if company_present and company_provenance is None else []

    # Formative material may lack family metadata; private assessment cannot.
    # The six-family target is based only on non-overlapping private families.
    issues = sorted(
        set(
            identity_issues
            + group_issues
            + purpose_issues
            + depth_issues
            + family_issues
            + skill_issues
            + company_issues
        )
        - {"family_metadata_missing"}
    )
    if purpose == PRIVATE_INDEPENDENT and not family_id:
        issues = sorted(set(issues) | {"private_independent_family_missing"})
    blocked = bool(issues)
    allocation_key = f"{group}:{purpose}:{depth}" if not blocked and group and purpose and depth else None
    return {
        "record_id": record_id,
        "source_question_id": next((v for _, v in _explicit_values(candidate, ("question_id", "id"))), None) if not identity_issues else None,
        "record_key": _record_key(candidate),
        "group": group,
        "purpose": purpose,
        "depth": depth,
        "family_id": family_id,
        "canonical_skill_id": skill_id,
        "company_provenance": company_provenance,
        "company_provenance_present": company_present,
        "allocation_key": allocation_key,
        "blocked": blocked,
        "issues": issues,
        "sources": {
            "record_id": identity_key,
            "group": group_source,
            "purpose": purpose_source,
            "depth": depth_source,
            "family_id": family_source,
            "canonical_skill_id": skill_source,
            "company_provenance": company_source,
        },
    }


classify_question = classify_candidate


def _sort_key(row: Mapping[str, Any]) -> tuple[Any, ...]:
    group = row.get("group")
    purpose = row.get("purpose")
    depth = row.get("depth")
    return (
        CURRICULUM_GROUPS.index(group) if group in CURRICULUM_GROUPS else len(CURRICULUM_GROUPS),
        PURPOSES.index(purpose) if purpose in PURPOSES else len(PURPOSES),
        DEPTH_LABELS.index(depth) if depth in DEPTH_LABELS else len(DEPTH_LABELS),
        str(row.get("record_id") or "").casefold(),
        str(row.get("record_key") or ""),
    )


def _empty_group_report(group: str) -> dict[str, Any]:
    target = CURRICULUM_GROUP_TARGETS[group]
    return {
        "group": group,
        "target": {**target, "total": sum(target.values())},
        "actual": {FORMATIVE: 0, PRIVATE_INDEPENDENT: 0, "total": 0},
        "deficit": {FORMATIVE: target[FORMATIVE], PRIVATE_INDEPENDENT: target[PRIVATE_INDEPENDENT], "total": sum(target.values())},
        "excess": {FORMATIVE: 0, PRIVATE_INDEPENDENT: 0, "total": 0},
        "depth_counts": {depth: 0 for depth in DEPTH_LABELS},
        "blocked_records": 0,
        "family_metadata_present": False,
        "independent_family_count": 0,
        "independent_family_deficit": 0,
        "independent_family_excess": 0,
        "independent_family_counts": {},
        "family_collisions": [],
    }


def align_question_candidates(candidates: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    """Return a deterministic allocation report without changing candidates.

    Counts include only non-blocked records with all required allocation
    metadata.  Unknown/unmapped records are listed in ``blocked_records`` and
    never consume a target slot.  No target is filled synthetically.
    """

    classified = []
    prompt_groups: dict[str, list[int]] = defaultdict(list)
    for candidate in candidates:
        if isinstance(candidate, Mapping):
            payload = _payload(candidate)
            # Exact normalized wording only. This is a review blocker, not an
            # inferred assessment family or a claim of semantic equivalence.
            prompt = _text(payload.get("question") or payload.get("prompt"))
            normalized = " ".join(prompt.casefold().split())
            if normalized:
                prompt_groups[normalized].append(len(classified))
        classified.append(classify_candidate(candidate))

    # Duplicate explicit identities would otherwise inflate a target.  Mark
    # every occurrence blocked rather than selecting one based on input order.
    by_identity: dict[str, list[int]] = defaultdict(list)
    for index, row in enumerate(classified):
        if row.get("record_id"):
            by_identity[str(row["record_id"]).casefold()].append(index)
    for indexes in by_identity.values():
        if len(indexes) > 1:
            for index in indexes:
                row = dict(classified[index])
                row["issues"] = sorted(set(row["issues"]) | {"duplicate_record_id"})
                row["blocked"] = True
                row["allocation_key"] = None
                classified[index] = row

    # Source IDs may repeat under different recovery IDs. Also reserve every
    # explicit formative family (including presently blocked records), so a
    # private check cannot reuse guided material merely by changing its group.
    by_source: dict[str, list[int]] = defaultdict(list)
    for index, row in enumerate(classified):
        if row.get("source_question_id"):
            by_source[str(row["source_question_id"]).casefold()].append(index)
    formative_families = {
        str(row["family_id"]).casefold() for row in classified
        if row.get("purpose") == FORMATIVE and row.get("family_id")
    }
    def block(index: int, reason: str) -> None:
        row = classified[index]
        row["issues"] = sorted(set(row["issues"]) | {reason})
        row["blocked"] = True
        row["allocation_key"] = None

    for indexes in by_source.values():
        if len(indexes) > 1:
            for index in indexes:
                block(index, "duplicate_source_question_id")

    for indexes in prompt_groups.values():
        if len(indexes) > 1:
            for index in indexes:
                block(index, "duplicate_question_prompt")

    for index, row in enumerate(classified):
        if (row.get("purpose") == PRIVATE_INDEPENDENT and row.get("family_id")
                and str(row["family_id"]).casefold() in formative_families):
            block(index, "formative_private_independent_overlap")

    classified.sort(key=_sort_key)
    group_reports = {group: _empty_group_report(group) for group in CURRICULUM_GROUPS}
    valid_rows = [row for row in classified if not row["blocked"]]

    for row in classified:
        group = row.get("group")
        if group in group_reports and row.get("blocked"):
            group_reports[group]["blocked_records"] += 1
    for row in valid_rows:
        group = row["group"]
        purpose = row["purpose"]
        depth = row["depth"]
        report = group_reports[group]
        report["actual"][purpose] += 1
        report["actual"]["total"] += 1
        report["depth_counts"][depth] += 1

    all_family_collisions: list[dict[str, Any]] = []
    for group, report in group_reports.items():
        target = report["target"]
        for purpose in PURPOSES:
            actual = report["actual"][purpose]
            report["deficit"][purpose] = max(target[purpose] - actual, 0)
            report["excess"][purpose] = max(actual - target[purpose], 0)
        report["deficit"]["total"] = sum(report["deficit"][purpose] for purpose in PURPOSES)
        report["excess"]["total"] = sum(report["excess"][purpose] for purpose in PURPOSES)

        group_rows = [row for row in classified if row.get("group") == group]
        report["family_metadata_present"] = any(row.get("family_id") for row in group_rows)
        family_counts: dict[str, Counter[str]] = {
            purpose: Counter(
                str(row["family_id"]).casefold()
                for row in group_rows
                if row.get("purpose") == purpose and row.get("family_id")
            )
            for purpose in PURPOSES
        }
        independent_counts = Counter(
            str(row["family_id"]).casefold() for row in valid_rows
            if row.get("group") == group and row.get("purpose") == PRIVATE_INDEPENDENT and row.get("family_id")
        )
        report["independent_family_counts"] = dict(sorted(independent_counts.items()))
        report["independent_family_count"] = len(independent_counts)
        if report["family_metadata_present"]:
            report["independent_family_deficit"] = max(INDEPENDENT_FAMILY_TARGET - len(independent_counts), 0)
            report["independent_family_excess"] = max(len(independent_counts) - INDEPENDENT_FAMILY_TARGET, 0)

        collision_ids = sorted(set(family_counts[FORMATIVE]) & set(family_counts[PRIVATE_INDEPENDENT]))
        collisions: list[dict[str, Any]] = []
        for family_id in collision_ids:
            collisions.append(
                {
                    "family_id": family_id,
                    "collision_type": "formative_private_independent_overlap",
                    "formative_count": family_counts[FORMATIVE][family_id],
                    "private_independent_count": family_counts[PRIVATE_INDEPENDENT][family_id],
                }
            )
        for family_id, count in sorted(family_counts[PRIVATE_INDEPENDENT].items()):
            if count > 1:
                collisions.append(
                    {
                        "family_id": family_id,
                        "collision_type": "duplicate_private_independent_family",
                        "formative_count": family_counts[FORMATIVE].get(family_id, 0),
                        "private_independent_count": count,
                    }
                )
        report["family_collisions"] = collisions
        all_family_collisions.extend({**collision, "group": group} for collision in collisions)

    actual_totals = {
        purpose: sum(group_reports[group]["actual"][purpose] for group in CURRICULUM_GROUPS)
        for purpose in PURPOSES
    }
    blocked_records = [
        {
            "record_id": row.get("record_id"),
            "record_key": row.get("record_key"),
            "group": row.get("group"),
            "issues": list(row.get("issues", [])),
        }
        for row in classified
        if row.get("blocked")
    ]
    blocked_reasons = Counter(issue for row in blocked_records for issue in row["issues"])
    depth_counts = Counter(row["depth"] for row in valid_rows if row.get("depth"))
    return {
        "service_version": SERVICE_VERSION,
        "contract": {
            "group_count": len(CURRICULUM_GROUPS),
            "groups": list(CURRICULUM_GROUPS),
            "target_totals": dict(TARGET_TOTALS),
            "depth_labels": list(DEPTH_LABELS),
            "independent_family_target": INDEPENDENT_FAMILY_TARGET,
            "depth_targets_defined": False,
        },
        "summary": {
            "processed": len(classified),
            "allocatable": len(valid_rows),
            "blocked": len(blocked_records),
            "actual_totals": actual_totals,
            "target_totals": dict(TARGET_TOTALS),
            "deficit_totals": {purpose: max(TARGET_TOTALS[purpose] - actual_totals[purpose], 0) for purpose in PURPOSES},
            "excess_totals": {purpose: max(actual_totals[purpose] - TARGET_TOTALS[purpose], 0) for purpose in PURPOSES},
            "depth_counts": {depth: depth_counts.get(depth, 0) for depth in DEPTH_LABELS},
            "blocked_reason_counts": dict(sorted(blocked_reasons.items())),
            "family_collision_count": len(all_family_collisions),
        },
        "groups": [group_reports[group] for group in CURRICULUM_GROUPS],
        "family_collisions": all_family_collisions,
        "blocked_records": blocked_records,
        "records": classified,
        "ordering": ["group", "purpose", "depth", "record_id", "record_key"],
        "policy": {
            "metadata_only": True,
            "content_mutated": False,
            "canonical_skill_ids_invented": False,
            "company_provenance_invented": False,
            "unknown_records_blocked": True,
        },
    }


align_candidates = align_question_candidates
build_curriculum_alignment_report = align_question_candidates


__all__ = [
    "SERVICE_VERSION",
    "FORMATIVE",
    "PRIVATE_INDEPENDENT",
    "PURPOSES",
    "DEPTH_LABELS",
    "CURRICULUM_GROUPS",
    "CURRICULUM_GROUP_TARGETS",
    "TARGET_TOTALS",
    "INDEPENDENT_FAMILY_TARGET",
    "classify_candidate",
    "classify_question",
    "align_question_candidates",
    "align_candidates",
    "build_curriculum_alignment_report",
]
