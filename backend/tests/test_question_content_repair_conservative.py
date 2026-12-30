from __future__ import annotations

from app.services.question_content_repair import QUARANTINED, UNVERIFIED, repair_candidate


def _candidate(**payload_overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "id": "conservative-1",
        "question": "Choose the correct result.",
        "type": "mcq",
        "options": ["A", "B"],
        "correct_index": 0,
    }
    payload.update(payload_overrides)
    return {"candidate_id": "conservative-1", "payload": payload}


def test_numeric_estimated_time_aliases_collapse_only_when_equal() -> None:
    result = repair_candidate(_candidate(estimated_minutes="12", estimated_time="12 minutes"))

    assert result["payload"]["estimated_minutes"] == 12
    assert "estimated_time" not in result["payload"]
    assert "conflicting_alias:estimated_minutes" not in result["quarantine"]["reasons"]
    assert result["provenance"]["source_payload_sha256"] == result["original_digest"]
    assert result["provenance"]["normalized_payload_sha256"] == result["repaired_digest"]


def test_conflicting_estimated_time_aliases_are_preserved_and_blocked() -> None:
    result = repair_candidate(_candidate(estimated_minutes=10, estimated_time="12"))

    assert result["payload"]["estimated_minutes"] == 10
    assert result["payload"]["estimated_time"] == "12"
    assert "conflicting_alias:estimated_minutes" in result["quarantine"]["reasons"]


def test_equivalent_visible_and_hidden_case_aliases_collapse() -> None:
    visible = [{"input": {"x": 1}, "expected": 2}]
    hidden = [{"input": {"x": 3}, "expected": 4}]
    result = repair_candidate(
        _candidate(
            test_cases=visible,
            testcases=list(visible),
            hidden_test_cases=hidden,
            hidden_testcases=list(hidden),
        )
    )

    payload = result["payload"]
    assert payload["test_cases"] == visible
    assert payload["hidden_test_cases"] == hidden
    assert "testcases" not in payload
    assert "hidden_testcases" not in payload


def test_conflicting_case_aliases_are_preserved() -> None:
    primary = [{"input": {"x": 1}, "expected": 2}]
    conflicting = [{"input": {"x": 1}, "expected": 3}]
    result = repair_candidate(_candidate(test_cases=primary, testcases=conflicting))

    assert result["payload"]["test_cases"] == primary
    assert result["payload"]["testcases"] == conflicting
    assert "conflicting_alias:test_cases" in result["quarantine"]["reasons"]


def test_equivalent_progressive_hint_aliases_collapse_without_using_answer() -> None:
    result = repair_candidate(
        _candidate(
            hints=[{"text": "Track the first value."}],
            progressive_hints=["Track the first value."],
            correct_answer="B",
        )
    )

    assert result["payload"]["hints"] == ["Track the first value."]
    assert "progressive_hints" not in result["payload"]
    assert result["payload"]["correct_answer"] == "B"


def test_conflicting_hint_aliases_are_preserved() -> None:
    result = repair_candidate(
        _candidate(
            hints=["Track the first value."],
            progressive_hints=["Sort the values first."],
        )
    )

    assert result["payload"]["hints"] == ["Track the first value."]
    assert result["payload"]["progressive_hints"] == ["Sort the values first."]
    assert "conflicting_alias:hints" in result["quarantine"]["reasons"]


def test_explanation_is_rendered_only_from_two_explicit_ordered_steps() -> None:
    result = repair_candidate(
        _candidate(
            reasoning_steps=["Read the input.", "Apply the stated rule."],
        )
    )

    assert result["payload"]["explanation"] == "1. Read the input.\n2. Apply the stated rule."
    assert any(change["reason"] == "direct_ordered_reasoning_rendering" for change in result["changes"])


def test_single_reasoning_step_and_answer_never_create_explanation_or_hint() -> None:
    result = repair_candidate(
        _candidate(
            reasoning_steps=["Read the input."],
            correct_answer="A",
        )
    )

    payload = result["payload"]
    assert "explanation" not in payload
    assert "hints" not in payload
    assert "insufficient_reasoning_steps_for_explanation" in result["quarantine"]["reasons"]


def test_repair_output_is_always_unverified_and_quarantined() -> None:
    result = repair_candidate(_candidate(trust_status="TRUSTED", serving_status="PUBLIC", is_active=True))

    assert result["payload"]["trust_status"] == UNVERIFIED
    assert result["payload"]["serving_status"] == QUARANTINED
    assert result["payload"]["candidate_status"] == QUARANTINED
    assert result["payload"]["is_active"] is False
    assert result["quarantine"]["promotion_allowed"] is False
    assert result["provenance"]["status"] == UNVERIFIED
    assert result["provenance"]["promotion_allowed"] is False
