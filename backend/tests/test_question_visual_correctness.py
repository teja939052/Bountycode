"""Representative and full-bank tests for question-bound visual evidence."""

import json
from pathlib import Path

from app.services import question_visual_correctness as module


BACKEND_ROOT = Path(__file__).parents[1]


def _candidate():
    return {
        "candidate_id": "question-candidate:visual-1",
        "domain": "aptitude",
        "record_sha256": "record-hash",
        "source_payload_sha256": "source-hash",
        "source_bank_path": "aptitude.json",
        "payload": {
            "id": "visual-1",
            "question": "A train travels at 60 km/h for 2 hours. What distance does it cover?",
            "pattern": "aptitude.speed_distance",
        },
    }


def _binding(input_data):
    return {
        "available": True,
        "status": "available",
        "engine": "question_math",
        "canonical_topic": "aptitude.speed_distance",
        "experience_id": "aptitude.speed_distance",
        "step_count": 3,
        "input_source": "payload.visible_statement",
        "request": {"input_data": input_data, "pattern": "aptitude.speed_distance"},
        "provenance": {
            "execution_verified": True,
            "runtime_state_inferred": False,
            "answer_key_included": False,
            "private_tests_included": False,
        },
    }


def _engine_trace(canonical_topic="aptitude.speed_distance"):
    return {
        "canonical_topic": canonical_topic,
        "engine": "question_math",
        "steps": [{"step": 1}, {"step": 2}, {"step": 3}],
        "provenance": {"execution_verified": True, "runtime_state_inferred": False, "source": "app.services.question_visualization"},
    }


def test_question_bound_visual_requires_values_from_question(monkeypatch):
    monkeypatch.setattr(module, "bind_question_visualization", lambda _candidate: _binding({"speed": 60, "hours": 2}))
    monkeypatch.setattr(module, "build_visualization", lambda _request: _engine_trace())
    record = module.evaluate_visual(_candidate())
    assert record["status"] == "QUESTION_BOUND_VERIFIED"
    assert record["trace_class"] == "runtime_verified"
    assert record["input_grounding"]["status"] == "question_bound"
    assert record["private_channel_safe"] is True


def test_visual_with_default_input_is_not_verified(monkeypatch):
    monkeypatch.setattr(module, "bind_question_visualization", lambda _candidate: _binding({"speed": 20, "hours": 2}))
    monkeypatch.setattr(module, "build_visualization", lambda _request: _engine_trace())
    record = module.evaluate_visual(_candidate())
    assert record["status"] == "VISUAL_INPUT_MISMATCH"
    assert record["input_grounding"]["missing_values"] == ["20.0"]


def test_explicit_normalized_units_are_accepted_only_with_expanded_statement_value(monkeypatch):
    binding = _binding({"principal": 20, "rate": 8, "years": 2})
    binding["request"]["input_data"] = {"principal": 20, "rate": 8, "years": 2}
    binding["canonical_topic"] = "aptitude.interest"
    binding["input_source"] = "payload.visible_statement.normalized_units"
    candidate = _candidate()
    candidate["payload"]["question"] = "Simple interest on 2000 at 8% per annum for 2 years is?"
    candidate["payload"]["pattern"] = "aptitude.interest"
    monkeypatch.setattr(module, "bind_question_visualization", lambda _candidate: binding)
    monkeypatch.setattr(module, "build_visualization", lambda _request: _engine_trace("aptitude.interest"))
    record = module.evaluate_visual(candidate)
    assert record["status"] == "QUESTION_BOUND_VERIFIED"
    assert record["input_grounding"]["status"] == "question_bound_normalized_units"


def test_ratio_part_is_derived_from_visible_total_and_ratio(monkeypatch):
    binding = _binding({"first_ratio": 3, "second_ratio": 5, "value_per_part": 50})
    binding["canonical_topic"] = "aptitude.ratio"
    binding["input_source"] = "payload.visible_statement"
    binding["request"]["pattern"] = "aptitude.ratio"
    candidate = _candidate()
    candidate["payload"]["question"] = "Divide 400 in the ratio 3:5. What is the larger share?"
    candidate["payload"]["pattern"] = "aptitude.ratio"
    monkeypatch.setattr(module, "bind_question_visualization", lambda _candidate: binding)
    monkeypatch.setattr(module, "build_visualization", lambda _request: _engine_trace("aptitude.ratio"))

    record = module.evaluate_visual(candidate)

    assert record["status"] == "QUESTION_BOUND_VERIFIED"
    assert record["input_grounding"]["grounded"] is True


def test_tree_order_is_grounded_by_visible_question_when_example_input_omits_label(monkeypatch):
    binding = _binding({"tree": {"value": 2, "left": {"value": 1}, "right": {"value": 3}}, "order": "inorder"})
    binding["canonical_topic"] = "dsa.trees.traversal"
    binding["input_source"] = "payload.examples[0].input"
    binding["request"]["pattern"] = "dsa.trees.traversal"
    candidate = _candidate()
    candidate["payload"]["question"] = "Inorder traversal of a binary search tree"
    candidate["payload"]["examples"] = [{"input": "root = [2,1,3]"}]
    monkeypatch.setattr(module, "bind_question_visualization", lambda _candidate: binding)
    monkeypatch.setattr(module, "build_visualization", lambda _request: _engine_trace("dsa.trees.traversal"))

    record = module.evaluate_visual(candidate)

    assert record["status"] == "QUESTION_BOUND_VERIFIED"
    assert record["input_grounding"]["grounded"] is True


def test_concept_only_visual_is_reviewable_but_not_runtime_verified(monkeypatch):
    binding = _binding(None)
    binding["status"] = "conceptual"
    binding["visualization_kind"] = "conceptual_model"
    binding["execution_trace_available"] = False
    binding["provenance"]["execution_verified"] = False
    binding["steps"] = [
        {"step": 1, "kind": "intuition", "message": "Use relative speed.", "focus": "speed" , "state": "conceptual_model"},
    ]
    binding["request"] = {"pattern": "aptitude.speed_distance"}
    monkeypatch.setattr(module, "bind_question_visualization", lambda _candidate: binding)
    record = module.evaluate_visual(_candidate())
    assert record["status"] == "CONCEPT_EXPLANATION_REVIEW"
    assert record["trace_class"] == "concept_explanation"


def test_queue_never_emits_payload_or_answer_fields(monkeypatch):
    monkeypatch.setattr(module, "bind_question_visualization", lambda _candidate: _binding({"speed": 20, "hours": 2}))
    artifact = module.verify_candidates([_candidate()])
    assert artifact["summary"]["processed"] == 1
    assert artifact["policy"]["payloads_emitted"] is False
    assert all(set(row) <= {"candidate_id", "question_id", "domain", "content_sha256", "status", "reason"}
               for row in artifact["review_queue"])


def test_real_binding_replays_a_question_specific_runtime_engine():
    record = module.evaluate_visual(
        {
            "candidate_id": "question-candidate:real-runtime",
            "domain": "aptitude",
            "record_sha256": "record-hash",
            "source_payload_sha256": "source-hash",
            "source_bank_path": "aptitude.json",
            "payload": {
                "id": "real-runtime",
                "question": "A train travels at 60 km/h for 2 hours. What distance does it cover?",
                "pattern": "speed_and_distance",
            },
        }
    )
    assert record["status"] == "QUESTION_BOUND_VERIFIED"
    assert record["execution_verified"] is True
    assert record["step_count"] > 0
    assert record["deterministic"] is True


def test_empty_engine_steps_are_quarantined(monkeypatch):
    monkeypatch.setattr(module, "bind_question_visualization", lambda _candidate: _binding({"speed": 60, "hours": 2}))
    monkeypatch.setattr(module, "build_visualization", lambda _request: {
        "canonical_topic": "aptitude.speed_distance",
        "engine": "question_math",
        "steps": [],
        "provenance": {
            "execution_verified": True,
            "runtime_state_inferred": False,
            "source": "app.services.question_visualization",
        },
    })
    record = module.evaluate_visual(_candidate())
    assert record["status"] == "VISUAL_EMPTY_STEPS"
    assert record["execution_verified"] is False


def test_changed_engine_replays_are_not_deterministic(monkeypatch):
    monkeypatch.setattr(module, "bind_question_visualization", lambda _candidate: _binding({"speed": 60, "hours": 2}))
    calls = {"count": 0}

    def changing_trace(_request):
        calls["count"] += 1
        return {
            "canonical_topic": "aptitude.speed_distance",
            "engine": "question_math",
            "steps": [{"step": 1, "value": calls["count"]}],
            "provenance": {
                "execution_verified": True,
                "runtime_state_inferred": False,
                "source": "app.services.question_visualization",
            },
        }

    monkeypatch.setattr(module, "build_visualization", changing_trace)
    record = module.evaluate_visual(_candidate())
    assert record["status"] == "VISUAL_NON_DETERMINISTIC"
    assert record["deterministic"] is True


def test_full_materialized_bank_has_exact_evidence_counts_and_safe_queue():
    artifact = module.verify_materialized_bank(str(BACKEND_ROOT))
    summary = artifact["summary"]
    assert artifact["artifact_version"] == module.ARTIFACT_VERSION
    assert summary["processed"] == 10_000
    assert summary["expected"] == 10_000
    assert summary["exact_count_match"] is True
    assert sum(summary["status_counts"].values()) == 10_000
    assert sum(summary["trace_class_counts"].values()) == 10_000
    assert summary["review_queue"] == 10_000 - summary["question_bound_verified"]
    assert summary["runtime_verified"] == summary["question_bound_verified"]
    assert summary["concept_explanation_review"] > 0
    assert summary["runtime_verified"] > 0
    assert artifact["policy"]["database_accessed"] is False
    assert artifact["policy"]["promotion_allowed"] is False
    assert len(artifact["records"]) == 10_000
    assert len(artifact["review_queue"]) == summary["review_queue"]
    assert all(set(row) <= {"candidate_id", "question_id", "domain", "content_sha256", "status", "reason"}
               for row in artifact["review_queue"])
    serialized = json.dumps(artifact, sort_keys=True)
    assert "correct_answer" not in serialized
    assert "hidden_test_cases" not in serialized
    assert "private_tests" not in serialized
