"""Focused tests for the bounded, read-only independent answer verifier."""

from copy import deepcopy

import pytest

from app.services.question_independent_verifier import (
    payload_digest,
    verify_independent_answer,
)


def _candidate(question: str, options: list[str], correct_index: int, **extra):
    payload = {
        "id": "q-independent-1",
        "type": "aptitude",
        "question": question,
        "options": options,
        "correct_index": correct_index,
        **extra,
    }
    return {"candidate_id": "candidate-independent-1", "payload": payload}


@pytest.mark.parametrize(
    ("question", "options", "correct_index", "kind"),
    [
        ("What is 12 + 7?", ["18", "19", "20"], 1, "arithmetic"),
        ("What is 20% of 150?", ["20", "30", "40"], 1, "percentage"),
        ("Find the simple interest on 2000 at 5% per annum for 3 years.", ["200", "300", "400"], 1, "simple_interest"),
        ("Divide 50 in the ratio 2:3. Find the larger share.", ["20", "30", "35"], 1, "ratio"),
        ("How many ways can you choose 2 from 5?", ["5", "10", "20"], 1, "counting_combination"),
        ("What is the smaller angle between the hands of a clock at 3:30?", ["60", "75", "90"], 1, "clock_angle"),
    ],
)
def test_numeric_oracles_verify_exact_declared_option(question, options, correct_index, kind):
    candidate = _candidate(question, options, correct_index)
    before = deepcopy(candidate)

    evidence = verify_independent_answer(candidate)

    assert evidence["status"] == "passed"
    assert evidence["candidate_id"] == candidate["candidate_id"]
    assert evidence["payload_sha256"] == payload_digest(candidate["payload"])
    assert evidence["cases_checked"] == 1
    assert evidence["case_results"][0]["kind"] == kind
    assert evidence["case_results"][0]["status"] == "passed"
    assert evidence["independent_correctness_verified"] is True
    assert candidate == before


def test_simple_exact_option_uses_explicit_expected_answer():
    candidate = _candidate(
        "Which protocol is connectionless?",
        ["TCP", "UDP", "HTTP"],
        1,
        expected_answer="UDP",
    )

    evidence = verify_independent_answer(candidate)

    assert evidence["status"] == "passed"
    assert evidence["independent_correctness_verified"] is True
    assert evidence["case_results"] == [
        {
            "kind": "exact_option",
            "status": "passed",
            "declared_option_index": 1,
            "oracle_option_index": 1,
        }
    ]


def test_mismatch_is_blocked_and_never_claims_independent_correctness():
    candidate = _candidate("What is 12 + 7?", ["18", "19", "20"], 0)

    evidence = verify_independent_answer(candidate)

    assert evidence["status"] == "blocked"
    assert evidence["blocked_reason"] == "declared_answer_disagrees_with_deterministic_oracle"
    assert "independent_correctness_verified" not in evidence
    assert evidence["cases_checked"] == 1
    assert evidence["case_results"][0]["status"] == "failed"


@pytest.mark.parametrize(
    ("candidate", "reason"),
    [
        (_candidate("Which color is primary?", ["red", "blue"], 0), "no_bounded_deterministic_oracle"),
        (_candidate("What is 20% of 150?", ["20", "30", "30"], 1), "computed_answer_not_one_unique_option"),
        ({"candidate_id": "coding-1", "payload": {"type": "coding", "question": "Return x", "options": ["A", "B"], "correct_index": 0}}, "coding_or_sql_not_supported"),
        (_candidate("What is 12 + 7 and 4?", ["19", "20"], 0), "no_bounded_deterministic_oracle"),
    ],
)
def test_unsupported_ambiguous_or_non_coding_scope_is_blocked(candidate, reason):
    evidence = verify_independent_answer(candidate)

    assert evidence["status"] == "blocked"
    assert evidence["blocked_reason"] == reason
    assert "independent_correctness_verified" not in evidence


def test_trust_labels_are_ignored_and_payload_digest_is_content_bound():
    candidate = _candidate("What is 8 * 7?", ["54", "56", "64"], 1)
    candidate["trust_status"] = "TRUSTED"
    candidate["source_evidence"] = {"provenance": {"status": "HUMAN_REVIEWED"}}

    evidence = verify_independent_answer(candidate)

    assert evidence["status"] == "passed"
    assert evidence["payload_sha256"] == payload_digest(candidate["payload"])
    assert "trust_status" not in evidence
    assert "source_evidence" not in evidence


def test_invalid_expected_answer_is_blocked_without_mutating_payload():
    candidate = _candidate(
        "Which is exact?",
        ["one", "two"],
        0,
        answer_oracle={"kind": "exact_option", "value": ["not", "scalar"]},
    )
    before = deepcopy(candidate)

    evidence = verify_independent_answer(candidate)

    assert evidence["status"] == "blocked"
    assert evidence["blocked_reason"] == "invalid_expected_answer"
    assert evidence["cases_checked"] == 0
    assert candidate == before
