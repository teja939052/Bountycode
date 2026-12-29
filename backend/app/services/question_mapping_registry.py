"""Fail-closed question mappings assembled from existing registries.

This is a release-review adapter, not a content authoring system.  It reads
explicit fields already attached to a candidate, normalizes skill IDs through
the canonical taxonomy, verifies lesson slugs against the canonical lesson
registry, and reuses the existing assessment-family policy.  It never derives
an answer, provenance claim, human-review decision, or publication state.
"""

from __future__ import annotations

from functools import lru_cache
import json
from pathlib import Path
from typing import Any, Mapping

from app.content.curriculum.registry import LESSON_REGISTRY
from app.services.question_candidate_recovery import assessment_family_for_question_type
from app.services.skill_taxonomy import canonical_domain, canonical_skill_id, is_canonical


SERVICE_VERSION = "question-mapping-registry.v1"

_SKILL_FIELDS = ("canonical_skill_id", "skill_id", "skill")
_CONCEPT_FIELDS = ("concept_id",)
_PATTERN_FIELDS = ("pattern",)
_LESSON_FIELDS = ("lesson_slug",)
_ASSESSMENT_FAMILY_FIELDS = ("assessment_family",)
_ASSESSMENT_REFERENCE_FIELDS = (
    "assessment_id",
    "assessment_ref",
    "independent_assessment_id",
    "independent_assessment_ref",
)


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _payload(candidate: Mapping[str, Any]) -> Mapping[str, Any]:
    payload = candidate.get("payload")
    return payload if isinstance(payload, Mapping) else candidate


def _containers(candidate: Mapping[str, Any]) -> tuple[tuple[str, Mapping[str, Any]], ...]:
    payload = _payload(candidate)
    identity = _mapping(candidate.get("source_candidate_identity"))
    wrapper_mapping = _mapping(candidate.get("mapping"))
    payload_mapping = _mapping(payload.get("mapping"))
    # The order is intentional: canonical wrapper/source identity fields are
    # preferred over historical payload aliases, but all explicit conflicts
    # are retained and reported below.
    return (
        ("candidate", candidate),
        ("candidate.mapping", wrapper_mapping),
        ("source_candidate_identity", identity),
        ("payload", payload),
        ("payload.mapping", payload_mapping),
    )


def _explicit_values(candidate: Mapping[str, Any], fields: tuple[str, ...]) -> list[tuple[str, str]]:
    values: list[tuple[str, str]] = []
    for container_name, container in _containers(candidate):
        for field in fields:
            value = _text(container.get(field))
            if value:
                values.append((f"{container_name}.{field}", value))
    return values


def _unique_values(values: list[tuple[str, str]]) -> tuple[str | None, list[str]]:
    unique = sorted({value for _, value in values})
    if len(unique) > 1:
        return None, ["conflicting_explicit_mapping_values"]
    return (unique[0] if unique else None), []


def _resolve_skill(candidate: Mapping[str, Any]) -> tuple[str | None, list[str], str | None]:
    values = _explicit_values(candidate, _SKILL_FIELDS)
    valid: list[tuple[str, str]] = []
    for source, value in values:
        resolved = canonical_skill_id(value)
        if resolved and is_canonical(resolved):
            valid.append((source, resolved))
    unique = sorted({value for _, value in valid})
    if len(unique) > 1:
        return None, ["conflicting_explicit_skill_mapping"], None
    if not unique:
        return None, ["canonical_skill_missing_or_invalid"], None
    return unique[0], [], valid[0][0]


@lru_cache(maxsize=1)
def _assessment_definition_ids() -> frozenset[str]:
    """Return IDs from the committed assessment registry only."""

    path = Path(__file__).resolve().parents[2] / "app" / "data" / "assessment_definitions.json"
    try:
        packet = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, TypeError, ValueError):
        return frozenset()
    definitions = packet.get("assessment_definitions") if isinstance(packet, Mapping) else None
    if not isinstance(definitions, Mapping):
        return frozenset()
    ids = set()
    for key, definition in definitions.items():
        if isinstance(key, str) and key.strip():
            ids.add(key.strip())
        if isinstance(definition, Mapping) and _text(definition.get("id")):
            ids.add(_text(definition["id"]))
    return frozenset(ids)


def _resolve_scalar(
    candidate: Mapping[str, Any],
    fields: tuple[str, ...],
    *,
    issue_code: str,
) -> tuple[str | None, list[str], str | None]:
    values = _explicit_values(candidate, fields)
    value, issues = _unique_values(values)
    return value, ([issue_code] if issues else []), (values[0][0] if value and values else None)


def derive_canonical_mappings(candidate: Mapping[str, Any]) -> dict[str, Any]:
    """Return safe mapping evidence without mutating or promoting a candidate.

    A field is considered present only when it is explicit in the candidate or
    validated by a committed registry.  In particular, a topic string is never
    treated as a lesson, concept, or independent-assessment reference.
    """

    if not isinstance(candidate, Mapping):
        raise TypeError("candidate must be a mapping")

    payload = _payload(candidate)
    kind = _text(payload.get("type") or payload.get("question_type")).lower()
    issues: set[str] = set()

    skill_id, skill_issues, skill_source = _resolve_skill(candidate)
    issues.update(skill_issues)
    domain = canonical_domain(skill_id) if skill_id else None
    candidate_domain = _text(candidate.get("domain")).lower()
    if domain and candidate_domain and domain != candidate_domain:
        issues.add("canonical_domain_conflicts_with_candidate_domain")

    concept_id, concept_issues, concept_source = _resolve_scalar(
        candidate, _CONCEPT_FIELDS, issue_code="concept_id_conflict"
    )
    issues.update(concept_issues)
    if not concept_id:
        issues.add("concept_id_missing")

    pattern, pattern_issues, pattern_source = _resolve_scalar(
        candidate, _PATTERN_FIELDS, issue_code="pattern_conflict"
    )
    issues.update(pattern_issues)
    if not pattern:
        issues.add("pattern_missing")

    lesson_slug, lesson_issues, lesson_source = _resolve_scalar(
        candidate, _LESSON_FIELDS, issue_code="lesson_slug_conflict"
    )
    issues.update(lesson_issues)
    lesson_registry_match = bool(lesson_slug and lesson_slug in LESSON_REGISTRY)
    if not lesson_slug:
        issues.add("lesson_slug_missing")
    elif not lesson_registry_match:
        issues.add("lesson_slug_not_in_canonical_registry")

    assessment_family, family_issues, family_source = _resolve_scalar(
        candidate, _ASSESSMENT_FAMILY_FIELDS, issue_code="assessment_family_conflict"
    )
    issues.update(family_issues)
    if not assessment_family:
        assessment_family = assessment_family_for_question_type(kind)
        family_source = "question_type_policy"
    assessment_reference, reference_issues, reference_source = _resolve_scalar(
        candidate, _ASSESSMENT_REFERENCE_FIELDS, issue_code="assessment_reference_conflict"
    )
    issues.update(reference_issues)
    assessment_reference_valid = bool(
        assessment_reference and assessment_reference in _assessment_definition_ids()
    )
    if not assessment_reference:
        issues.add("independent_assessment_reference_missing")
    elif not assessment_reference_valid:
        issues.add("assessment_reference_not_in_canonical_registry")

    mapping_complete = not issues
    return {
        "service_version": SERVICE_VERSION,
        "canonical_skill_id": skill_id,
        "canonical_domain": domain,
        "candidate_domain": candidate_domain or None,
        "concept_id": concept_id,
        "pattern": pattern,
        "lesson_slug": lesson_slug,
        "lesson_registry_match": lesson_registry_match,
        "assessment_family": assessment_family,
        "assessment_family_source": family_source,
        "assessment_reference": assessment_reference,
        "assessment_reference_valid": assessment_reference_valid,
        "mapping_complete": mapping_complete,
        "sources": {
            "canonical_skill_id": skill_source,
            "concept_id": concept_source,
            "pattern": pattern_source,
            "lesson_slug": lesson_source,
            "assessment_family": family_source,
            "assessment_reference": reference_source,
        },
        "issues": sorted(issues),
    }


__all__ = ["SERVICE_VERSION", "derive_canonical_mappings"]
