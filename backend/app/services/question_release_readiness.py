"""Deterministic release-readiness gates for the materialized question bank.

This module is an operational hand-off to human content review.  It evaluates
the committed correction bank without mutating a question, changing trust
state, writing a database row, or making a question servable.

The only automated transition represented here is ``AUTOMATED_CHECKED``.  A
record reaches that state only when all applicable gates have current,
content-bound evidence:

* structural/release schema checks from :mod:`question_candidate_quality`,
* independent correctness or runtime execution evidence,
* an available concept-specific visual binding,
* complete canonical curriculum mapping, and
* contract-preserving compiler evidence for coding and SQL questions.

The output deliberately contains evidence summaries and remediation queues,
not question payloads, answers, expected outputs, or private tests.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from copy import deepcopy
import hashlib
import json
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from app.services.question_candidate_quality import validate_candidate
from app.services.question_mapping_registry import derive_canonical_mappings
from app.services.question_curriculum_alignment import align_question_candidates
from app.services.question_duplicate_resolution import resolve_question_duplicates
from app.services.question_materialized_bank import (
    DEFAULT_BANK_DIR, EXPECTED_MATERIALIZED_COUNT, load_materialized_candidates,
)
from app.services.question_independent_verifier import (
    SERVICE_VERSION as INDEPENDENT_VERIFIER_VERSION, verify_independent_answer,
)
from app.services.question_visual_binding import bind_question_visualization


SERVICE_VERSION = "question-release-readiness.v1"
ARTIFACT_VERSION = "question-release-readiness-artifact.v1"
DEFAULT_COMPILER_EVIDENCE = Path("docs/research/question_execution_certification_v2.json")
DEFAULT_INDEPENDENT_EVIDENCE = Path("docs/research/question_independent_verification_v2.json")

_MAPPING_ISSUES = frozenset({"invalid_skill_mapping", "missing_mapping"})
_COMPILER_TYPES = frozenset({"coding", "sql"})
_PASS_STATUS = "passed"


def _backend_root(root: str | Path | None) -> Path:
    return Path(root).resolve() if root is not None else Path(__file__).resolve().parents[2]


def _content_digest(payload: Mapping[str, Any]) -> str:
    """Hash the exact current payload to bind execution evidence to content."""

    try:
        encoded = json.dumps(
            dict(payload),
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError):
        return ""
    return hashlib.sha256(encoded).hexdigest()


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _payload(candidate: Mapping[str, Any]) -> Mapping[str, Any]:
    payload = candidate.get("payload")
    return payload if isinstance(payload, Mapping) else {}


def _compiler_applicable(candidate: Mapping[str, Any]) -> bool:
    payload = _payload(candidate)
    question_type = _text(payload.get("type") or payload.get("question_type")).lower()
    domain = _text(candidate.get("domain")).lower()
    return question_type in _COMPILER_TYPES or domain in _COMPILER_TYPES


def load_compiler_evidence(path: str | Path | None, root: str | Path | None = None) -> dict[str, dict[str, Any]]:
    """Load external evidence summaries keyed by candidate identity.

    Evidence is not trusted merely because it is present.  The evaluator below
    requires a current payload digest in every accepted evidence row.  Older
    certification artifacts without that binding remain remediation evidence.
    """

    if path is None:
        path = DEFAULT_COMPILER_EVIDENCE
    evidence_path = Path(path)
    if not evidence_path.is_absolute():
        evidence_path = (_backend_root(root) / evidence_path).resolve()
    if not evidence_path.is_file():
        return {}
    packet = json.loads(evidence_path.read_text(encoding="utf-8"))
    records = packet.get("records") if isinstance(packet, Mapping) else None
    if not isinstance(records, list):
        return {}
    result: dict[str, dict[str, Any]] = {}
    for row in records:
        if not isinstance(row, Mapping):
            continue
        candidate_id = _text(row.get("candidate_id"))
        if candidate_id:
            result[candidate_id] = dict(row)
    return result


def load_independent_evidence(path: str | Path | None, root: str | Path | None = None) -> dict[str, dict[str, Any]]:
    """Load deterministic non-compiler evidence without trusting its presence.

    The independent verifier emits the same content-bound case envelope used
    by the execution gate.  This loader deliberately keeps blocked records in
    the map so the evaluator can report their reason rather than silently
    treating an absent row as a pass.
    """

    if path is None:
        path = DEFAULT_INDEPENDENT_EVIDENCE
    evidence_path = Path(path)
    if not evidence_path.is_absolute():
        evidence_path = (_backend_root(root) / evidence_path).resolve()
    if not evidence_path.is_file():
        raise ValueError("independent evidence file missing; regenerate with run_question_independent_verification")
    packet = json.loads(evidence_path.read_text(encoding="utf-8"))
    if not isinstance(packet, Mapping) or packet.get("service_version") != INDEPENDENT_VERIFIER_VERSION:
        raise ValueError("outdated independent evidence; regenerate with current verifier")
    records = packet.get("records")
    if not isinstance(records, list):
        raise ValueError("independent evidence records missing")
    result: dict[str, dict[str, Any]] = {}
    for row in records:
        candidate_id = _text(_mapping(row).get("candidate_id"))
        if not candidate_id or candidate_id in result:
            raise ValueError("duplicate or missing independent evidence candidate identity")
        if row.get("verifier_version") != INDEPENDENT_VERIFIER_VERSION:
            raise ValueError("outdated independent evidence row")
        result[candidate_id] = dict(row)
    return result


def _evidence_candidates(candidate: Mapping[str, Any], external: Mapping[str, Any] | None) -> list[dict[str, Any]]:
    values: list[dict[str, Any]] = []
    for key in ("compiler_evidence", "execution_validation", "answer_verification"):
        value = candidate.get(key)
        if isinstance(value, Mapping):
            values.append(dict(value))
    production_review = _mapping(candidate.get("production_review"))
    for key in ("compiler", "execution"):
        value = production_review.get(key)
        if isinstance(value, Mapping):
            values.append(dict(value))
    if isinstance(external, Mapping):
        rows = external.get("evidence_rows")
        if isinstance(rows, list):
            values.extend(dict(row) for row in rows if isinstance(row, Mapping))
        else:
            values.append(dict(external))
    return values


def _bound_evidence(
    candidate: Mapping[str, Any],
    evidence: Mapping[str, Any],
    current_digest: str,
) -> tuple[bool, str]:
    candidate_id = _text(candidate.get("candidate_id"))
    evidence_id = _text(evidence.get("candidate_id"))
    question_id = _text(_payload(candidate).get("id"))
    evidence_question_id = _text(evidence.get("question_id"))
    if evidence_id and evidence_id != candidate_id:
        return False, "evidence_candidate_mismatch"
    if evidence_question_id and evidence_question_id != question_id:
        return False, "evidence_question_mismatch"
    digest_keys = (
        "content_sha256",
        "content_digest",
        "payload_sha256",
        "current_payload_sha256",
        "candidate_content_sha256",
    )
    for key in digest_keys:
        if _text(evidence.get(key)):
            if evidence.get(key) == current_digest:
                return True, "content_digest_match"
            return False, "content_digest_mismatch"
    record_digest = _text(evidence.get("candidate_record_sha256"))
    candidate_record_digest = _text(candidate.get("record_sha256"))
    if record_digest and candidate_record_digest and record_digest == candidate_record_digest:
        return True, "candidate_record_digest_match"
    return False, "evidence_not_bound_to_current_content"


def _case_evidence_passes(evidence: Mapping[str, Any]) -> tuple[bool, str]:
    if _text(evidence.get("status")).lower() != _PASS_STATUS:
        return False, "execution_status_not_passed"
    if evidence.get("independent_correctness_verified") is not True:
        return False, "independent_correctness_not_verified"
    checked = evidence.get("cases_checked")
    passed = evidence.get("cases_passed")
    if type(checked) is not int or checked <= 0:
        return False, "no_cases_checked"
    if type(passed) is not int or passed != checked:
        return False, "case_counts_not_all_passed"
    case_results = evidence.get("case_results")
    if not isinstance(case_results, list) or len(case_results) != checked:
        return False, "per_case_results_missing"
    if any(_text(_mapping(case).get("status")).lower() != _PASS_STATUS for case in case_results):
        return False, "per_case_result_failed"
    return True, "all_bound_cases_passed"


def _select_passing_evidence(
    candidate: Mapping[str, Any],
    evidence_rows: Sequence[Mapping[str, Any]],
    current_digest: str,
) -> tuple[dict[str, Any] | None, list[str]]:
    reasons: list[str] = []
    for evidence in evidence_rows:
        if "verifier_version" in evidence:
            if evidence.get("verifier_version") != INDEPENDENT_VERIFIER_VERSION:
                reasons.append("outdated_independent_verifier")
                continue
            if evidence != verify_independent_answer(candidate):
                reasons.append("independent_evidence_replay_mismatch")
                continue
        bound, binding_reason = _bound_evidence(candidate, evidence, current_digest)
        if not bound:
            reasons.append(binding_reason)
            continue
        passed, evidence_reason = _case_evidence_passes(evidence)
        if passed:
            return dict(evidence), []
        reasons.append(_text(evidence.get("blocked_reason")) or evidence_reason)
    return None, sorted(set(reasons)) or ["execution_evidence_missing"]


def _structural_gate(validation: Mapping[str, Any]) -> dict[str, Any]:
    structural = _mapping(validation.get("structural"))
    quality_structure = _mapping(structural.get("quality_structure"))
    release_schema = _mapping(structural.get("release_schema"))
    issues = validation.get("issues") if isinstance(validation.get("issues"), list) else []
    blocking_issues = [
        _text(_mapping(issue).get("code"))
        for issue in issues
        if _text(_mapping(issue).get("code")) not in _MAPPING_ISSUES
    ]
    passed = (
        quality_structure.get("all_required_present") is True
        and release_schema.get("passed") is True
        and not blocking_issues
    )
    return {
        "passed": passed,
        "required_fields_complete": quality_structure.get("all_required_present") is True,
        "release_schema_passed": release_schema.get("passed") is True,
        "blocking_reasons": sorted(set(blocking_issues)),
    }


def _mapping_gate(
    candidate: Mapping[str, Any],
    validation: Mapping[str, Any],
    canonical_mapping: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    # ``validate_candidate`` remains the structural review signal.  Release
    # readiness uses the shared registry adapter so source identity mappings
    # are not lost merely because they are outside the payload wrapper.
    mapping = canonical_mapping or derive_canonical_mappings(candidate)
    domain = _text(candidate.get("domain"))
    mapped_domain = _text(mapping.get("canonical_domain"))
    required = (
        "canonical_skill_id",
        "concept_id_present",
        "pattern_present",
        "lesson_present",
        "assessment_family_present",
        "assessment_reference_present",
    )
    presence = {
        "canonical_skill_id": bool(_text(mapping.get("canonical_skill_id"))),
        "concept_id_present": bool(_text(mapping.get("concept_id"))),
        "pattern_present": bool(_text(mapping.get("pattern"))),
        "lesson_present": bool(mapping.get("lesson_registry_match") is True),
        "assessment_family_present": bool(_text(mapping.get("assessment_family"))),
        "assessment_reference_present": bool(mapping.get("assessment_reference_valid") is True),
    }
    missing = [key for key in required if not presence[key]]
    missing.extend(
        issue for issue in mapping.get("issues", [])
        if issue in {
            "canonical_domain_conflicts_with_candidate_domain",
            "assessment_reference_not_in_canonical_registry",
            "lesson_slug_not_in_canonical_registry",
        }
    )
    if mapped_domain and domain and mapped_domain != domain:
        missing.append("canonical_domain_matches_candidate_domain")
    missing = sorted(set(missing))
    passed = not missing and presence["canonical_skill_id"]
    return {
        "passed": passed,
        "canonical_skill_id": mapping.get("canonical_skill_id"),
        "canonical_domain": mapped_domain or None,
        "concept_id": mapping.get("concept_id"),
        "pattern": mapping.get("pattern"),
        "lesson_slug": mapping.get("lesson_slug"),
        "lesson_registry_match": mapping.get("lesson_registry_match") is True,
        "assessment_family": mapping.get("assessment_family"),
        "assessment_family_source": mapping.get("assessment_family_source"),
        "assessment_reference": mapping.get("assessment_reference"),
        "assessment_reference_valid": mapping.get("assessment_reference_valid") is True,
        "mapping_sources": deepcopy(_mapping(mapping.get("sources"))),
        "mapping_issues": list(mapping.get("issues", [])),
        "missing": missing,
    }


def _visual_gate(candidate: Mapping[str, Any]) -> tuple[dict[str, Any], Mapping[str, Any]]:
    try:
        binding = bind_question_visualization(candidate)
    except Exception as exc:  # deterministic fail-closed boundary
        return {
            "passed": False,
            "available": False,
            "reason": "visual_resolver_error",
            "error_type": type(exc).__name__,
        }, {}
    binding = dict(binding) if isinstance(binding, Mapping) else {}
    steps = binding.get("steps")
    step_count = len(steps) if isinstance(steps, list) else int(binding.get("step_count", 0) or 0)
    provenance = _mapping(binding.get("provenance"))
    passed = bool(binding.get("available") is True and step_count > 0 and (_text(binding.get("engine")) or _text(binding.get("adapter"))))
    return {
        "passed": passed,
        "available": binding.get("available") is True,
        "experience_id": binding.get("experience_id") or binding.get("canonical_topic"),
        "engine": binding.get("engine") or binding.get("adapter"),
        "trace_kind": binding.get("trace_kind") or provenance.get("trace_kind"),
        "step_count": step_count,
        "execution_verified": provenance.get("execution_verified") is True,
        "reason": None if passed else "visual_binding_unavailable_or_empty",
    }, binding


def _execution_gate(
    candidate: Mapping[str, Any],
    evidence_rows: Sequence[Mapping[str, Any]],
    current_digest: str,
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    selected, reasons = _select_passing_evidence(candidate, evidence_rows, current_digest)
    passed = selected is not None
    return {
        "passed": passed,
        "evidence_status": _text(selected.get("status")).lower() if selected else "missing_or_invalid",
        "reason": "content_bound_execution_passed" if passed else (reasons[0] if reasons else "execution_evidence_missing"),
        "evidence_reasons": [] if passed else reasons,
        "cases_checked": selected.get("cases_checked", 0) if selected else 0,
        "cases_passed": selected.get("cases_passed", 0) if selected else 0,
    }, selected


def _compiler_gate(
    candidate: Mapping[str, Any],
    evidence_rows: Sequence[Mapping[str, Any]],
    current_digest: str,
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    if not _compiler_applicable(candidate):
        return {"passed": True, "applicable": False, "reason": "not_applicable"}, None
    gate, selected = _execution_gate(candidate, evidence_rows, current_digest)
    gate = {
        "passed": gate["passed"],
        "applicable": True,
        "evidence_status": gate["evidence_status"],
        "reason": gate["reason"],
        "evidence_reasons": gate["evidence_reasons"],
        "cases_checked": gate["cases_checked"],
        "cases_passed": gate["cases_passed"],
        "contract_kind": _mapping(selected.get("contract")).get("kind") if selected else None,
    }
    return gate, selected


def _safe_provenance(candidate: Mapping[str, Any], bank_path: str, current_digest: str) -> dict[str, Any]:
    source = _mapping(candidate.get("source_evidence"))
    return {
        "bank_path": bank_path,
        "candidate_id": candidate.get("candidate_id"),
        "question_id": _payload(candidate).get("id"),
        "fingerprint": candidate.get("fingerprint"),
        "record_sha256": candidate.get("record_sha256"),
        "source_payload_sha256": candidate.get("source_payload_sha256"),
        "current_payload_sha256": current_digest,
        "source_evidence": deepcopy(dict(source)),
    }


def _review_actions(failed_gates: Sequence[str], reasons: Sequence[str]) -> list[str]:
    actions: list[str] = []
    if "structural" in failed_gates:
        actions.append("repair_and_revalidate_structural_content")
    if "execution" in failed_gates:
        actions.append("attach_independent_content_bound_correctness_evidence")
    if "visual" in failed_gates:
        actions.append("bind_a_concept_specific_deterministic_visual")
    if "mapping" in failed_gates:
        actions.append("assign_reviewed_canonical_skill_concept_lesson_and_assessment_mapping")
    if "compiler" in failed_gates:
        actions.append("run_contract_preserving_compiler_matrix_and_bind_current_payload_digest")
    if not actions:
        actions.append("human_review_before_trust_transition")
    return sorted(set(actions))


def evaluate_candidate(
    candidate: Mapping[str, Any],
    *,
    bank_path: str,
    external_evidence: Mapping[str, Any] | None = None,
    curriculum_alignment: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Evaluate one candidate and return an evidence-only readiness record."""

    payload = _payload(candidate)
    current_digest = _content_digest(payload)
    validation = validate_candidate(candidate)
    structural = _structural_gate(validation)
    canonical_mapping = derive_canonical_mappings(candidate)
    mapping = _mapping_gate(candidate, validation, canonical_mapping)
    # Bank-wide duplicate/independent-family evidence must participate in the
    # canonical mapping gate, not merely appear in a separate research report.
    if curriculum_alignment is not None:
        curriculum_issues = list(curriculum_alignment.get("issues", []))
        eligible = curriculum_alignment.get("blocked") is False
        mapping["curriculum_alignment"] = {
            "passed": eligible,
            "group": curriculum_alignment.get("group"),
            "purpose": curriculum_alignment.get("purpose"),
            "depth": curriculum_alignment.get("depth"),
            "issues": curriculum_issues,
        }
        if not eligible:
            mapping["passed"] = False
            mapping["missing"] = sorted(set(mapping["missing"]) | set(curriculum_issues or ["curriculum_alignment_missing"]))
    visual, visual_binding = _visual_gate(candidate)
    evidence_rows = _evidence_candidates(candidate, external_evidence)
    execution, selected_execution = _execution_gate(candidate, evidence_rows, current_digest)
    compiler, selected_compiler = _compiler_gate(candidate, evidence_rows, current_digest)

    gates = {
        "structural": structural,
        "execution": execution,
        "visual": visual,
        "mapping": mapping,
        "compiler": compiler,
    }
    failed_gates = [name for name, gate in gates.items() if gate.get("passed") is not True]
    status = "AUTOMATED_CHECKED" if not failed_gates else "UNVERIFIED"
    reasons = []
    for name in failed_gates:
        gate = gates[name]
        reasons.extend(str(reason) for reason in gate.get("blocking_reasons", []))
        reasons.extend(str(reason) for reason in gate.get("missing", []))
        reasons.extend(str(reason) for reason in gate.get("evidence_reasons", []))
        if gate.get("reason"):
            reasons.append(str(gate["reason"]))
    reasons = sorted(set(reason for reason in reasons if reason))
    return {
        "candidate_id": candidate.get("candidate_id"),
        "question_id": payload.get("id"),
        "domain": candidate.get("domain"),
        "fingerprint": candidate.get("fingerprint"),
        "status": status,
        "trust_status": status,
        "serving_status": "QUARANTINED",
        "release_eligible": False,
        "promotion_allowed": False,
        "provenance": _safe_provenance(candidate, bank_path, current_digest),
        "gates": gates,
        "evidence": {
            "selected_execution": bool(selected_execution),
            "selected_compiler": bool(selected_compiler),
            "visual_binding_available": bool(visual_binding.get("available")),
        },
        "remediation": {
            "failed_gates": failed_gates,
            "reason_codes": reasons,
            "actions": _review_actions(failed_gates, reasons),
        },
    }


def process_candidates(
    candidates: Iterable[Mapping[str, Any]],
    *,
    bank_paths: Mapping[str, str] | None = None,
    external_evidence: Mapping[str, Mapping[str, Any]] | None = None,
    curriculum_alignment: Mapping[str, Mapping[str, Any]] | None = None,
) -> dict[str, Any]:
    """Process every supplied candidate; no limit and no payload mutation."""

    records: list[dict[str, Any]] = []
    queue_by_gate: dict[str, list[dict[str, Any]]] = defaultdict(list)
    queue_by_reason: dict[str, list[dict[str, Any]]] = defaultdict(list)
    status_counts: Counter[str] = Counter()
    domain_counts: Counter[str] = Counter()
    status_by_domain: dict[str, Counter[str]] = defaultdict(Counter)
    gate_counts: dict[str, Counter[str]] = {
        name: Counter() for name in ("structural", "execution", "visual", "mapping", "compiler")
    }
    provenance_preserved = 0

    for candidate in candidates:
        domain = _text(candidate.get("domain")) or "unknown"
        bank_path = (bank_paths or {}).get(domain, f"{domain}.json")
        candidate_id = _text(candidate.get("candidate_id"))
        external = (external_evidence or {}).get(candidate_id)
        allocation = (
            curriculum_alignment.get(candidate_id, {"blocked": True, "issues": ["curriculum_alignment_missing"]})
            if curriculum_alignment is not None else None
        )
        record = evaluate_candidate(candidate, bank_path=bank_path, external_evidence=external, curriculum_alignment=allocation)
        records.append(record)
        status = record["status"]
        status_counts[status] += 1
        domain_counts[domain] += 1
        status_by_domain[domain][status] += 1
        if record.get("provenance", {}).get("source_evidence") is not None:
            provenance_preserved += 1
        queue_item = {
            "candidate_id": record["candidate_id"],
            "question_id": record["question_id"],
            "domain": domain,
            "failed_gates": record["remediation"]["failed_gates"],
            "reason_codes": record["remediation"]["reason_codes"],
            "actions": record["remediation"]["actions"],
            "status": status,
            "trust_status": record["trust_status"],
            "serving_status": record["serving_status"],
        }
        if status != "AUTOMATED_CHECKED":
            for gate in record["remediation"]["failed_gates"]:
                queue_by_gate[gate].append(queue_item)
            for reason in record["remediation"]["reason_codes"]:
                queue_by_reason[reason].append(queue_item)
        for name, gate in record["gates"].items():
            gate_counts[name]["pass" if gate.get("passed") is True else "fail"] += 1
            if gate.get("applicable") is False:
                gate_counts[name]["not_applicable"] += 1

    human_review_count = len(records)
    return {
        "artifact_version": ARTIFACT_VERSION,
        "service_version": SERVICE_VERSION,
        "processed": len(records),
        "policy": {
            "database_accessed": False,
            "llm_used": False,
            "payloads_emitted": False,
            "answers_emitted": False,
            "private_tests_emitted": False,
            "promotion_allowed": False,
            "release_eligible": False,
            "serving_status": "QUARANTINED",
            "human_review_required": True,
            "trust_transition_performed": False,
            "allowed_automated_state": "AUTOMATED_CHECKED",
        },
        "summary": {
            "processed": len(records),
            "status_counts": dict(sorted(status_counts.items())),
            "trust_status_counts": dict(sorted(Counter(record["trust_status"] for record in records).items())),
            "serving_status_counts": dict(sorted(Counter(record["serving_status"] for record in records).items())),
            "domain_counts": dict(sorted(domain_counts.items())),
            "status_by_domain": {
                domain: dict(sorted(counts.items())) for domain, counts in sorted(status_by_domain.items())
            },
            "gate_counts": {name: dict(sorted(counts.items())) for name, counts in sorted(gate_counts.items())},
            "automated_checked": status_counts.get("AUTOMATED_CHECKED", 0),
            "unverified": status_counts.get("UNVERIFIED", 0),
            "quarantined": len(records),
            "human_review_required": human_review_count,
            "provenance_preserved": provenance_preserved,
            "promotion_allowed": 0,
            "release_eligible": 0,
            "remediation_queue_counts": {
                "by_gate": {name: len(rows) for name, rows in sorted(queue_by_gate.items())},
                "by_reason": {name: len(rows) for name, rows in sorted(queue_by_reason.items())},
            },
        },
        "remediation_queues": {
            "by_gate": {name: rows for name, rows in sorted(queue_by_gate.items())},
            "by_reason": {name: rows for name, rows in sorted(queue_by_reason.items())},
        },
        "records": records,
    }


def process_materialized_bank(
    root: str | Path | None = None,
    *,
    compiler_evidence_path: str | Path | None = None,
    independent_evidence_path: str | Path | None = None,
) -> dict[str, Any]:
    """Run the readiness gates across the complete committed 10,000 bank."""

    bank, candidates = load_materialized_candidates(root)
    if len(candidates) != EXPECTED_MATERIALIZED_COUNT:
        raise ValueError(
            f"release-readiness requires exactly {EXPECTED_MATERIALIZED_COUNT} materialized candidates; got {len(candidates)}"
        )
    compiler_evidence = load_compiler_evidence(compiler_evidence_path, root)
    # Replay the current deterministic verifier by default. Evidence cannot
    # silently go stale after a change in payload or verification semantics.
    if independent_evidence_path is None:
        independent_evidence = {
            row["candidate_id"]: row for row in map(verify_independent_answer, candidates)
        }
    else:
        independent_evidence = load_independent_evidence(independent_evidence_path, root)
        if set(independent_evidence) != {candidate["candidate_id"] for candidate in candidates}:
            raise ValueError("independent evidence must cover the complete materialized bank")
    evidence: dict[str, dict[str, Any]] = {}
    for candidate_id in sorted(set(compiler_evidence) | set(independent_evidence)):
        rows: list[dict[str, Any]] = []
        if candidate_id in compiler_evidence:
            rows.append(compiler_evidence[candidate_id])
        if candidate_id in independent_evidence:
            rows.append(independent_evidence[candidate_id])
        evidence[candidate_id] = {"evidence_rows": rows}
    bank_paths = {domain: data["path"] for domain, data in bank["file_evidence"].items()}
    curriculum = align_question_candidates(candidates)
    duplicates = resolve_question_duplicates(candidates, target_unique_count=EXPECTED_MATERIALIZED_COUNT)
    duplicate_by_id = {
        row.get("candidate_id"): row
        for row in duplicates.get("records", [])
        if _text(row.get("candidate_id"))
    }
    # Keep the curriculum projection conservative: a non-representative
    # duplicate cannot consume an allocation slot even when its other fields
    # look complete. The selected representative remains subject to every
    # independent content and review gate.
    for row in curriculum.get("records", []):
        decision = duplicate_by_id.get(row.get("record_id"))
        if not isinstance(decision, Mapping):
            continue
        row["duplicate_resolution"] = {
            "keep": decision.get("keep") is True,
            "decision": decision.get("decision"),
            "representative_candidate_id": decision.get("representative_candidate_id"),
        }
        if decision.get("keep") is not True:
            row["blocked"] = True
            row["allocation_key"] = None
            row["issues"] = sorted(set(row.get("issues", [])) | {"duplicate_non_representative"})
    curriculum["summary"]["duplicate_resolution"] = duplicates.get("summary", {})
    alignment_by_id = {row["record_id"]: row for row in curriculum["records"] if row.get("record_id")}
    artifact = process_candidates(
        candidates, bank_paths=bank_paths, external_evidence=evidence,
        curriculum_alignment=alignment_by_id,
    )
    artifact["summary"]["curriculum_alignment"] = curriculum["summary"]
    artifact["summary"]["duplicate_resolution"] = duplicates.get("summary", {})
    artifact["content"] = {
        "bank_version": bank["bank_version"],
        "manifest_path": bank["manifest_path"],
        "manifest_sha256": bank["manifest_sha256"],
        "materialized_count": len(candidates),
        "file_evidence": bank["file_evidence"],
        "compiler_evidence_path": str(compiler_evidence_path or DEFAULT_COMPILER_EVIDENCE),
        "compiler_evidence_rows_loaded": len(compiler_evidence),
        "independent_evidence_path": str(independent_evidence_path) if independent_evidence_path else None,
        "independent_verifier_version": INDEPENDENT_VERIFIER_VERSION,
        "independent_evidence_rows_loaded": len(independent_evidence),
    }
    return artifact


__all__ = [
    "ARTIFACT_VERSION",
    "EXPECTED_MATERIALIZED_COUNT",
    "SERVICE_VERSION",
    "evaluate_candidate",
    "load_compiler_evidence",
    "load_independent_evidence",
    "load_materialized_candidates",
    "process_candidates",
    "process_materialized_bank",
]
