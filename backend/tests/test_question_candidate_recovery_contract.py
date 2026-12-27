"""Contract tests for the question-candidate recovery boundary.

These tests call the real recovery service; they do not build fake banks,
patch release services, or manufacture question payloads.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Mapping

import pytest

from app.services.question_release import digest, resolve_release
from app.services.skill_taxonomy import (
    canonical_domain,
    is_canonical,
)


BACKEND_ROOT = Path(__file__).resolve().parents[1]
RUNTIMES = ("c", "cpp", "python", "java")
SOURCE_EVIDENCE_FIELDS = {
    "source_file_sha256",
    "record",
    "occurrences",
    "provenance",
}
RUNTIME_EVIDENCE_FIELDS = {
    "contract_declared",
    "reference_evidence",
    "runtime_evidence",
    "available",
    "reason",
}


@pytest.fixture(scope="module")
def candidate_bank() -> Mapping[str, Any]:
    """Load a small real selection from the candidate recovery service.

    ``pytest.importorskip`` keeps this design review runnable on a checkout
    that has only the recovery ledger. Once the service is present, this
    fixture exercises it against the repository inventory without a mock or a
    placeholder question.
    """

    service = pytest.importorskip(
        "app.services.question_candidate_recovery",
        reason=(
            "candidate recovery service is not present; this file records its "
            "release contract without adding a production implementation"
        ),
    )
    recover = getattr(service, "recover_candidate_bank", None)
    assert callable(recover), "candidate recovery service must expose recover_candidate_bank"

    result = recover(backend_root=BACKEND_ROOT, batch_size=500, limit=10)
    assert isinstance(result, Mapping)
    records = result.get("candidates", result.get("questions"))
    assert isinstance(records, list)
    assert records, "a real candidate selection is required for contract evidence"
    # The current service names this collection ``candidates``. ``questions``
    # remains accepted only as a compatibility spelling for the review API;
    # neither name grants release eligibility.
    result = dict(result)
    result["questions"] = records
    return result


def _selected_records(candidate_bank: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    records = candidate_bank["questions"]
    assert all(isinstance(record, Mapping) for record in records)
    return list(records)


def _candidate_release_metadata(candidate: Mapping[str, Any]) -> dict[str, Any]:
    """Build only the release metadata shape from the candidate's own state.

    This is not a promotion helper.  The candidate state must remain
    untrusted/unpublished, so the canonical resolver must still reject it.
    """

    payload = candidate["payload"]
    mapping = candidate["mapping"]
    return {
        "question_id": payload["id"],
        "trust_status": candidate["trust_status"],
        "serving_status": candidate["serving_status"],
        "is_active": payload["is_active"],
        "content_hash": digest(dict(payload)),
        "content_version": payload.get("version", "candidate-recovery-v1"),
        "canonical_skill_id": mapping.get("canonical_skill_id", ""),
        "estimated_minutes": payload.get("estimated_minutes", 1),
    }


def test_selected_candidates_can_never_cross_the_release_resolver(
    candidate_bank: Mapping[str, Any],
) -> None:
    for candidate in _selected_records(candidate_bank):
        payload = candidate["payload"]
        assert candidate["trust_status"] == "UNVERIFIED"
        assert candidate["serving_status"] in {"UNPUBLISHED", "QUARANTINED"}
        assert payload["is_active"] is False
        assert candidate["release_eligible"] is False

        assert resolve_release(
            dict(payload), _candidate_release_metadata(candidate)
        ) is None


def test_source_evidence_is_retained_without_provenance_promotion(
    candidate_bank: Mapping[str, Any],
) -> None:
    for candidate in _selected_records(candidate_bank):
        evidence = candidate.get("source_evidence")
        assert isinstance(evidence, Mapping)
        assert SOURCE_EVIDENCE_FIELDS <= set(evidence)
        assert re.fullmatch(r"[0-9a-f]{64}", str(evidence["source_file_sha256"]))
        record = evidence["record"]
        assert isinstance(record, Mapping)
        assert isinstance(record["path"], str) and record["path"]
        assert type(record["record_index"]) is int and record["record_index"] >= 0
        assert record["source_file_sha256"] == evidence["source_file_sha256"]
        assert record["content_fingerprint"] is None or re.fullmatch(
            r"[0-9a-f]{64}", str(record["content_fingerprint"])
        )
        assert isinstance(evidence["occurrences"], list) and evidence["occurrences"]

        provenance = evidence["provenance"]
        assert isinstance(provenance, Mapping)
        assert provenance["status"] == "UNVERIFIED"
        assert provenance["promotion_allowed"] is False
        assert candidate["trust_status"] == "UNVERIFIED"
        assert candidate["serving_status"] in {"UNPUBLISHED", "QUARANTINED"}


def test_every_selected_record_has_canonical_skill_domain_and_mapping(
    candidate_bank: Mapping[str, Any],
) -> None:
    for candidate in _selected_records(candidate_bank):
        skill_id = candidate.get("canonical_skill_id")
        assert isinstance(skill_id, str) and is_canonical(skill_id)

        domain = candidate.get("domain")
        assert domain == canonical_domain(skill_id)

        mapping = candidate.get("mapping")
        assert isinstance(mapping, Mapping)
        assert mapping["canonical_skill_id"] == skill_id
        assert mapping["domain"] == domain
        assert isinstance(mapping["mapping_source"], str) and mapping["mapping_source"]
        assert mapping["mapping_conflicts"] == []
        assert candidate["canonical_skill_id"] == skill_id
        assert candidate["domain"] == domain


def test_four_runtime_availability_is_evidence_based_and_complete(
    candidate_bank: Mapping[str, Any],
) -> None:
    for candidate in _selected_records(candidate_bank):
        availability = candidate.get("runtime_availability")
        assert isinstance(availability, Mapping)
        assert set(availability) == set(RUNTIMES)

        for runtime in RUNTIMES:
            report = availability[runtime]
            assert isinstance(report, Mapping)
            assert RUNTIME_EVIDENCE_FIELDS <= set(report)
            assert all(
                type(report[field]) is bool
                for field in (
                    "contract_declared",
                    "reference_evidence",
                    "runtime_evidence",
                    "available",
                )
            )
            assert isinstance(report["reason"], str) and report["reason"].strip()

            evidence_complete = all(
                report[field]
                for field in (
                    "contract_declared",
                    "reference_evidence",
                    "runtime_evidence",
                )
            )
            assert report["available"] is evidence_complete
