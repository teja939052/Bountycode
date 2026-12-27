from __future__ import annotations

from copy import deepcopy

from app.services.question_content_repair import repair_candidate, repair_candidates


def _coding_candidate(**payload_overrides: object) -> dict:
    payload = {
        "question_id": "repair-1",
        "question_type": "coding",
        "prompt": "Return the sum of the values.",
        "topic": "arrays",
        "difficulty": "medium",
        "constraints": "1 <= n <= 10",
        "hidden_testcases": [{"input": {"values": [1, 2]}, "expected_output": 3}],
        "solution": {"language": "python", "code": "def solve(values): return sum(values)"},
        "solution_explanation": "unused",
        "hints": [{"hint": "Count the values first."}, {"text": "Accumulate each value once."}],
        "pattern": "dsa.two_pointers",
        "visual_input": {"array": [2, 7, 11, 15], "target": 9},
    }
    payload.update(payload_overrides)
    return {"candidate_id": "repair-1", "payload": payload}


def test_repairs_safe_aliases_shapes_and_visual_binding_without_claiming_release() -> None:
    result = repair_candidate(_coding_candidate())
    payload = result["payload"]

    assert payload["id"] == "repair-1"
    assert payload["type"] == "coding"
    assert payload["question"] == "Return the sum of the values."
    assert payload["constraints"] == ["1 <= n <= 10"]
    assert payload["hidden_test_cases"][0]["expected"] == 3
    assert payload["hints"] == ["Count the values first.", "Accumulate each value once."]
    assert payload["visualization"]["canonical_topic"] == "dsa.two_pointers"
    assert payload["visualization"]["input_data"] == {"array": [2, 7, 11, 15], "target": 9}
    assert payload["trust_status"] == "UNVERIFIED"
    assert payload["serving_status"] == "QUARANTINED"
    assert result["quarantine"]["promotion_allowed"] is False
    assert result["changed"] is True


def test_conflicting_aliases_and_hidden_output_are_quarantined_explicitly() -> None:
    result = repair_candidate(_coding_candidate(
        question="Different statement",
        question_text="Conflicting statement",
        hidden_testcases=[{"input": "x", "output": "unsafe-to-infer"}],
    ))
    reasons = set(result["quarantine"]["reasons"])

    assert "conflicting_alias:question" in reasons
    assert "ambiguous_hidden_output" in reasons
    assert result["payload"]["trust_status"] == "UNVERIFIED"
    assert result["quarantine"]["quarantined"] is True


def test_explanation_shape_is_repaired_but_conflicting_text_is_not_selected() -> None:
    safe = repair_candidate(_coding_candidate(
        explanation={"text": "Add each value once and return the accumulated total."},
        hints="Use a running total.",
    ))
    assert safe["payload"]["explanation"] == "Add each value once and return the accumulated total."
    assert safe["payload"]["hints"] == ["Use a running total."]

    unsafe = repair_candidate(_coding_candidate(
        explanation={"text": "One explanation.", "summary": "A different explanation."},
    ))
    assert "ambiguous_explanation_shape" in unsafe["quarantine"]["reasons"]


def test_transform_is_idempotent_for_payload_and_repair_metadata() -> None:
    first = repair_candidate(_coding_candidate())
    second = repair_candidate({"candidate_id": first["candidate_id"], "payload": first["payload"]})

    assert second["payload"] == first["payload"]
    assert second["repaired_digest"] == first["repaired_digest"]
    assert second["changed"] is False
    assert second["changes"] == []


def test_batch_is_bounded_and_never_promotes() -> None:
    candidates = [_coding_candidate(question_id=f"repair-{index}") for index in range(3)]
    result = repair_candidates(candidates, limit=2)

    assert result["processed"] == 2
    assert result["truncated"] is True
    assert result["summary"]["quarantined"] == 2
    assert result["summary"]["promotion_allowed"] == 0
    assert result["summary"]["release_eligible"] == 0
