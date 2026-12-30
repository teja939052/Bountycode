"""Contract tests for the review-only question publication hand-off.

These tests intentionally use local dictionaries.  The publication queue must
remain safe even when every automated artifact reports success: it is a review
artifact, not a serving or promotion path.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from typing import Any

from app.services.question_publication_queue import build_publication_queue


def _payload_digest(payload: Mapping[str, Any]) -> str:
    encoded = json.dumps(
        dict(payload),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _candidate() -> dict[str, Any]:
    payload = {
        "id": "review-contract-code-001",
        "type": "coding",
        "question": "Return the value 42 from the submitted function.",
        "correct_answer": "42",
        "expected_output": "42",
        "private_test": [{"input": "secret-input", "expected": "42"}],
    }
    return {
        "candidate_id": "candidate:review-contract-code-001",
        "domain": "coding",
        "record_sha256": "fixture-record-sha256",
        "source_payload_sha256": "fixture-source-payload-sha256",
        "source_bank_path": "app/data/fixture.json",
        "trust_status": "AUTOMATED_CHECKED",
        "serving_status": "QUARANTINED",
        "canonical_skill_id": "coding.variables",
        "mapping": {
            "canonical_skill_id": "coding.variables",
            "concept_id": "coding.variables",
            "pattern": "variables",
            "lesson_slug": "variables_state",
            "assessment_id": "sde_intern_mock_oa",
        },
        "payload": payload,
    }


def _automated_artifacts(candidate_id: str) -> tuple[dict[str, Any], ...]:
    return (
        {
            "records": [
                {
                    "candidate_id": candidate_id,
                    "record_state": "AUTOMATED_CHECKED",
                    "human_review_required": False,
                }
            ]
        },
        {
            "records": [
                {
                    "candidate_id": candidate_id,
                    "status": "QUESTION_BOUND_VERIFIED",
                }
            ]
        },
        {
            "records": [{"candidate_id": candidate_id, "status": "passed"}]
        },
    )


def _queue_artifact() -> tuple[dict[str, Any], dict[str, Any]]:
    candidate = _candidate()
    content, visual, compiler = _automated_artifacts(candidate["candidate_id"])
    artifact = build_publication_queue(
        [candidate],
        content_artifact=content,
        visual_artifact=visual,
        compiler_artifact=compiler,
        expected_count=1,
    )
    return candidate, artifact


def _mapping_keys(value: Any) -> set[str]:
    """Return keys recursively, without inspecting values as content fields."""

    keys: set[str] = set()
    if isinstance(value, Mapping):
        keys.update(str(key) for key in value)
        for nested in value.values():
            keys.update(_mapping_keys(nested))
    elif isinstance(value, list):
        for nested in value:
            keys.update(_mapping_keys(nested))
    return keys


def test_publication_queue_remains_non_serving():
    _, artifact = _queue_artifact()

    assert artifact["summary"]["release_eligible"] == 0
    assert artifact["summary"]["promotion_allowed"] == 0
    assert artifact["policy"]["promotion_allowed"] is False
    assert artifact["policy"]["trust_transition_performed"] is False
    assert artifact["records"][0]["serving_status"] == "QUARANTINED"
    assert artifact["records"][0]["publication_status"] != "PUBLISHED"


def test_record_content_digest_matches_exact_candidate_payload():
    candidate, artifact = _queue_artifact()

    assert artifact["records"][0]["content_sha256"] == _payload_digest(
        candidate["payload"]
    )


def test_publication_records_never_emit_answer_or_private_test_fields():
    candidate, artifact = _queue_artifact()
    record_keys = _mapping_keys(artifact["records"])

    forbidden_keys = {
        "answer",
        "correct_answer",
        "expected_output",
        "expected_outputs",
        "private_test",
        "private_tests",
        "hidden_test",
        "hidden_tests",
        "hidden_test_cases",
    }
    assert record_keys.isdisjoint(forbidden_keys)
    assert "correct_answer" not in artifact["records"][0]
    assert "expected_output" not in artifact["records"][0]
    assert "private_test" not in artifact["records"][0]
    assert "secret-input" not in repr(artifact["records"])
    assert candidate["payload"]["private_test"][0]["input"] == "secret-input"


def test_human_review_is_required_after_all_automated_artifacts_pass():
    _, artifact = _queue_artifact()
    row = artifact["records"][0]

    assert row["evidence"] == {
        "content": "present",
        "visual": "QUESTION_BOUND_VERIFIED",
        "compiler": "passed",
    }
    assert row["publication_status"] == "HUMAN_REVIEW_REQUIRED"
    assert "human_quality_review_required" in row["blocker_codes"]
    assert "release_metadata_required" in row["blocker_codes"]
    assert artifact["summary"]["human_review_queue"] == 1
