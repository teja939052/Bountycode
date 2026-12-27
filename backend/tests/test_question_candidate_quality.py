from __future__ import annotations

from app.services.question_candidate_quality import validate_candidate, validate_candidates


def _mcq(**overrides: object) -> dict:
    payload = {
        "id": "apt-1",
        "type": "aptitude",
        "question": "A train travels 60 km in 2 hours. What is its average speed?",
        "topic": "quantitative_aptitude",
        "difficulty": "easy",
        "options": ["20 km/h", "30 km/h", "60 km/h", "120 km/h"],
        "correct_index": 1,
        "correct_answer": "30 km/h",
        "explanation": "Average speed equals total distance divided by total time, so 60 divided by 2 is 30 km/h.",
        "hints": ["Identify the distance and time.", "Use distance divided by time."],
        "estimated_minutes": 3,
    }
    payload.update(overrides)
    return {
        "candidate_id": payload["id"],
        "fingerprint": "a" * 64,
        "payload": payload,
        "mapping": {
            "canonical_skill_id": "aptitude.quantitative",
            "domain": "aptitude",
            "concept_id": "aptitude.quantitative",
            "pattern": "rate",
            "lesson_slug": "number_systems",
            "assessment_family": "deterministic_single_choice",
        },
    }


def test_structure_is_separate_from_correctness_and_never_promotes() -> None:
    result = validate_candidate(_mcq())

    assert result["structural"]["passed"] is True
    assert result["correctness"] == {
        "status": "NOT_EVALUATED",
        "claim": "none",
        "answer_key_shape_checked": True,
        "execution_performed": False,
        "independent_solver_evidence": False,
        "human_review_required": True,
        "reason": "structure checks do not establish answer, explanation, or reference-solution correctness",
    }
    assert result["release"] == {
        "release_eligible": False,
        "promotion_allowed": False,
        "trust_status": "UNVERIFIED",
        "serving_status": "QUARANTINED",
        "reason": "quality validator never promotes candidates",
    }
    assert result["review_queue_record"]["status"] == "OPEN"
    assert "correctness_not_claimed" in result["review_queue_record"]["reason_codes"]


def test_invalid_options_and_ambiguous_single_answer_are_reviewed() -> None:
    result = validate_candidate(_mcq(
        question="Which is the best answer? Select all that apply.",
        options=["A", "a", "Option 3"],
        correct_index=9,
        correct_answer="missing",
    ))
    codes = {issue["code"] for issue in result["issues"]}

    assert "invalid_options" in codes
    assert "invalid_answer_key" in codes
    assert "ambiguity_review" in codes
    assert result["structural"]["status"] == "INCOMPLETE"
    assert result["review_queue_record"]["priority"] == "BLOCKING"


def test_coding_checks_constraints_expected_outputs_hidden_cases_and_weak_help() -> None:
    candidate = {
        "candidate_id": "code-1",
        "payload": {
            "id": "code-1",
            "type": "coding",
            "question": "Return the sum of the input values.",
            "topic": "arrays",
            "difficulty": "medium",
            "solution": {"language": "python", "code": "print(1)"},
            "hidden_test_cases": [{"input": "[1, 2]"}, "not an object"],
            "hints": ["Use the direct approach."],
            "explanation": "Answer.",
        },
        "mapping": {"canonical_skill_id": "coding.arrays", "domain": "coding"},
    }
    result = validate_candidate(candidate)
    codes = {issue["code"] for issue in result["issues"]}

    assert {"missing_constraints", "missing_expected_output", "invalid_hidden_case"} <= codes
    assert "weak_explanation" in codes
    assert "weak_hints" in codes
    assert result["correctness"]["claim"] == "none"
    assert result["release"]["promotion_allowed"] is False


def test_skill_taxonomy_is_canonicalized_without_claiming_content_correctness() -> None:
    result = validate_candidate(_mcq())
    assert result["mapping"]["canonical_skill_id"] == "aptitude.quantitative"
    assert result["mapping"]["canonical_domain"] == "aptitude"
    assert result["mapping"]["concept_id_present"] is True
    assert result["mapping"]["lesson_present"] is True

    invalid_candidate = _mcq()
    invalid_candidate["mapping"] = {"canonical_skill_id": "made_up.skill", "domain": "made_up"}
    invalid = validate_candidate(invalid_candidate)
    assert "invalid_skill_mapping" in {issue["code"] for issue in invalid["issues"]}


def test_behavioral_candidates_use_the_canonical_rubric_shape() -> None:
    candidate = _mcq()
    candidate["payload"] = {
        "id": "behavioral-1",
        "type": "behavioral",
        "question": "Tell me about a time you resolved a disagreement.",
        "topic": "behavioral",
        "difficulty": "medium",
        "rubric": "Look for context, actions, trade-offs, and measurable outcome.",
        "competency": "conflict_resolution",
        "star_framework": "Situation, Task, Action, Result",
        "evaluation_criteria": "Specificity and reflection",
        "hints": ["Choose a concrete example.", "Explain your action and result."],
        "estimated_minutes": 8,
    }
    result = validate_candidate(candidate)
    codes = {issue["code"] for issue in result["issues"]}

    assert "invalid_options" not in codes
    assert "missing_answer_key" not in codes
    assert result["structural"]["quality_structure"]["all_required_present"] is True


def test_batch_is_bounded_deterministic_and_emits_only_review_records() -> None:
    candidates = [_mcq(id=f"apt-{index}", candidate_id=f"apt-{index}") for index in range(3)]
    first = validate_candidates(candidates, limit=2)
    second = validate_candidates(candidates, limit=2)

    assert first["processed"] == 2
    assert first["truncated"] is True
    assert first["summary"]["review_queue_records"] == 2
    assert first["summary"]["promotion_allowed"] == 0
    assert first["summary"]["release_eligible"] == 0
    assert [item["queue_id"] for item in first["review_queue"]] == [item["queue_id"] for item in second["review_queue"]]
    assert all(item["promotion_allowed"] is False for item in first["review_queue"])
