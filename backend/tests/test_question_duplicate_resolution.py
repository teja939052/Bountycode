from __future__ import annotations

from copy import deepcopy

from app.services.question_duplicate_resolution import resolve_question_duplicates


def _candidate(
    candidate_id: str,
    prompt: str,
    *,
    fingerprint: str | None = None,
    source_id: str | None = None,
    structural_score: int | None = None,
    independent_status: str | None = None,
    source_hash: str | None = None,
) -> dict:
    payload = {"type": "aptitude", "question": prompt}
    source_evidence = {"record": {}}
    if source_id is not None:
        payload["id"] = source_id
        source_evidence["record"]["id"] = source_id
    candidate = {
        "candidate_id": candidate_id,
        "fingerprint": fingerprint,
        "payload": payload,
        "source_evidence": source_evidence,
    }
    if structural_score is not None:
        candidate["structural_score"] = structural_score
    if independent_status is not None:
        candidate["independent_evidence_status"] = independent_status
    if source_hash is not None:
        candidate["source_evidence"]["source_file_sha256"] = source_hash
    return candidate


def test_normalized_prompt_duplicates_choose_highest_structural_score_and_keep_provenance() -> None:
    rows = [
        _candidate("low", "What is 50% of 600?", fingerprint="fp-low", source_id="source-low", structural_score=40, source_hash="hash-b"),
        _candidate("high", "  what is 50% of 600.  ", fingerprint="fp-high", source_id="source-high", structural_score=90, source_hash="hash-a"),
    ]

    report = resolve_question_duplicates(rows, target_unique_count=2)

    group = next(group for group in report["duplicate_groups"] if group["group_type"] == "normalized_prompt")
    assert group["member_candidate_ids"] == ["high", "low"]
    assert group["representative_candidate_id"] == "high"
    decisions = {row["candidate_id"]: row for row in report["records"]}
    assert decisions["high"]["decision"] == "KEEP_REPRESENTATIVE"
    assert decisions["low"]["decision"] == "DROP_DUPLICATE"
    assert decisions["low"]["provenance"]["source_evidence"]["record"]["id"] == "source-low"
    assert report["summary"]["unique_after_resolution"] == 1
    assert report["summary"]["unique_question_deficit"] == 1


def test_exact_fingerprint_duplicates_are_detected_even_when_prompts_differ() -> None:
    rows = [
        _candidate("a", "First wording", fingerprint="same-fingerprint", source_id="source-a", structural_score=50),
        _candidate("b", "Second wording", fingerprint="same-fingerprint", source_id="source-b", structural_score=60),
    ]

    report = resolve_question_duplicates(rows, target_unique_count=1)

    groups = [group for group in report["duplicate_groups"] if group["group_type"] == "content_fingerprint"]
    assert len(groups) == 1
    assert groups[0]["member_candidate_ids"] == ["a", "b"]
    assert groups[0]["representative_candidate_id"] == "b"
    assert report["summary"]["unique_content_fingerprints"] == 1


def test_source_question_identity_groups_different_recovery_wrappers() -> None:
    rows = [
        _candidate("wrapper-a", "Prompt A", fingerprint="fp-a", source_id="original-42", structural_score=70),
        _candidate("wrapper-b", "Prompt B", fingerprint="fp-b", source_id="original-42", structural_score=70),
    ]

    report = resolve_question_duplicates(rows, target_unique_count=1)

    group = next(group for group in report["duplicate_groups"] if group["group_type"] == "source_question_id")
    assert group["key"] == "original-42"
    assert group["representative_candidate_id"] == "wrapper-a"
    assert report["summary"]["unique_source_question_ids"] == 1


def test_representative_tie_break_is_independent_status_then_source_hash_then_candidate_id() -> None:
    rows = [
        _candidate("zeta", "Same prompt", fingerprint="fp-z", source_id="source-z", structural_score=80, independent_status="missing", source_hash="hash-a"),
        _candidate("beta", "Same prompt", fingerprint="fp-b", source_id="source-b", structural_score=80, independent_status="passed", source_hash="hash-z"),
        _candidate("alpha", "Same prompt", fingerprint="fp-a", source_id="source-a", structural_score=80, independent_status="passed", source_hash="hash-a"),
    ]

    report = resolve_question_duplicates(reversed(rows), target_unique_count=1)

    prompt_group = next(group for group in report["duplicate_groups"] if group["group_type"] == "normalized_prompt")
    assert prompt_group["representative_candidate_id"] == "alpha"
    assert report["policy"]["input_order_affects_selection"] is False


def test_overlapping_duplicate_signals_form_one_component_and_one_keep_decision() -> None:
    rows = [
        _candidate("a", "Same wording", fingerprint="fp-a", source_id="source-a", structural_score=60),
        _candidate("b", "Same wording", fingerprint="fp-b", source_id="source-b", structural_score=80),
        _candidate("c", "Different wording", fingerprint="fp-b", source_id="source-c", structural_score=70),
    ]

    report = resolve_question_duplicates(rows, target_unique_count=3)

    assert report["summary"]["duplicate_component_count"] == 1
    assert report["summary"]["unique_after_resolution"] == 1
    assert [row["candidate_id"] for row in report["records"] if row["keep"]] == ["b"]
    assert all(row["representative_candidate_id"] == "b" for row in report["records"])


def test_projection_does_not_mutate_candidates_or_mark_trust_or_publication() -> None:
    rows = [_candidate("one", "A prompt", fingerprint="fp-one", source_id="source-one", structural_score=50)]
    before = deepcopy(rows)

    report = resolve_question_duplicates(rows)

    assert rows == before
    assert report["policy"]["content_mutated"] is False
    assert report["policy"]["trust_transition_performed"] is False
    assert report["policy"]["publication_transition_performed"] is False
    assert "trust_status" not in report["records"][0]
    assert "serving_status" not in report["records"][0]
    assert report["records"][0]["provenance"]["source_question_id"] == "source-one"


def test_missing_target_is_supported_and_missing_source_identity_is_not_grouped() -> None:
    rows = [
        _candidate("one", "Repeated wording", fingerprint=None, source_id=None),
        _candidate("two", "Repeated wording", fingerprint=None, source_id=None),
    ]

    report = resolve_question_duplicates(rows, target_unique_count=None)

    assert report["summary"]["unique_after_resolution"] == 1
    assert report["summary"]["unique_question_deficit"] is None
    assert report["summary"]["unique_source_question_ids"] == 0
    assert report["deficits"]["target_unique_questions"] is None
