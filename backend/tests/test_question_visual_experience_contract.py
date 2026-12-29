import json

import pytest

from app.services.question_visual_experience import build_question_visual_experience


def _candidate(domain: str, *, pattern: str = "", question: str = "Explain the core concept.", payload=None):
    return {
        "domain": domain,
        "pattern": pattern,
        "canonical_skill_id": f"{domain}.concept",
        "mapping": {"domain": domain, "pattern": pattern},
        "payload": {"id": f"{domain}-contract", "question": question, **(payload or {})},
    }


@pytest.mark.parametrize(
    ("candidate", "family", "control", "manipulable"),
    [
        (
            _candidate("dsa", pattern="two pointers", question="Find a pair with two pointers."),
            "dsa.two_pointers",
            "move_left_boundary",
            "active_interval",
        ),
        (
            _candidate("aptitude", pattern="percentage", question="Calculate a percentage increase."),
            "aptitude.percentages",
            "adjust_base",
            "percentage_rate",
        ),
        (
            _candidate("sql", pattern="join", question="Which rows remain after this join?"),
            "sql.join",
            "inspect_match",
            "cardinality_effect",
        ),
        (
            _candidate("cs_fundamentals", question="How does round robin scheduling use a time quantum?"),
            "os.timeline",
            "advance_clock",
            "ready_queue",
        ),
        (
            _candidate("cs_fundamentals", question="How does an IPv4 packet travel across a network?"),
            "networking.packet_flow",
            "advance_hop",
            "protocol_layer",
        ),
        (
            _candidate("verbal", pattern="grammar", question="Choose the correct grammar construction."),
            "verbal.grammar",
            "focus_dependency",
            "clause_dependency",
        ),
    ],
)
def test_representative_families_have_safe_concept_specific_interaction_metadata(
    candidate, family, control, manipulable
):
    result = build_question_visual_experience(candidate)

    interaction = result["interaction"]
    assert interaction["family"] == family
    assert control in interaction["safe_controls"]
    assert manipulable in interaction["manipulable"]
    assert interaction["playback"] == {
        "mode": "manual",
        "step_unit": "conceptual_state",
        "semantics": interaction["playback"]["semantics"],
        "loop": False,
        "reversible": True,
        "runtime_execution": False,
    }
    assert len(interaction["checkpoint_prompts"]) == 3
    assert all(
        prompt["step"] == index and isinstance(prompt["prompt"], str) and prompt["prompt"]
        for index, prompt in enumerate(interaction["checkpoint_prompts"], start=1)
    )
    assert interaction["evidence_boundary"] == "conceptual_only"
    assert not set(interaction["safe_controls"]) & {"run", "execute", "submit", "reveal_answer", "show_hidden_tests"}


def test_interaction_metadata_is_stable_and_not_shared_between_calls():
    candidate = _candidate("dsa", pattern="two pointers", question="Find a pair with two pointers.")

    first = build_question_visual_experience(candidate)
    baseline = json.dumps(first["interaction"], sort_keys=True)
    first["interaction"]["safe_controls"].append("mutate_me")

    second = build_question_visual_experience(candidate)

    assert json.dumps(second["interaction"], sort_keys=True) == baseline
    assert "mutate_me" not in second["interaction"]["safe_controls"]


def test_secret_fields_are_stripped_from_visible_context_but_public_input_remains():
    result = build_question_visual_experience(
        _candidate(
            "sql",
            pattern="join",
            question="Which rows remain after this join?",
            payload={
                "visualization_input": {
                    "left_rows": [{"id": 1}],
                    "right_rows": [{"id": 1}],
                    "answer_key": "private-answer",
                    "expected_output": [{"id": 1}],
                    "nested": {
                        "public_label": "kept",
                        "private_tests": [{"input": "do-not-leak"}],
                    },
                },
                "examples": [
                    {"input": {"left_rows": [{"id": 2}]}, "output": [{"id": 2}]},
                    {"visibility": "private", "input": {"left_rows": [{"id": 3}]}},
                ],
                "hidden_test_cases": [{"input": "do-not-leak"}],
                "private_tests": [{"input": "do-not-leak"}],
            },
        )
    )

    context = result["context"]
    assert context["input"] == {
        "left_rows": [{"id": 1}],
        "right_rows": [{"id": 1}],
        "nested": {"public_label": "kept"},
    }
    assert "private-answer" not in json.dumps(context)
    assert "do-not-leak" not in json.dumps(context)
    assert "expected_output" not in json.dumps(context)
    assert "output" not in context


def test_conceptual_contract_keeps_runtime_evidence_boundary_explicit():
    result = build_question_visual_experience(
        _candidate("networking", pattern="packet", question="Trace a packet through the network.")
    )

    assert result["status"] == "conceptual"
    assert result["visualization_kind"] == "conceptual_model"
    assert result["mode"] == "static"
    assert result["trace_kind"] == "conceptual_model"
    assert result["execution_trace_available"] is False
    assert result["provenance"]["execution_verified"] is False
    assert result["provenance"]["runtime_state_inferred"] is False
    assert result["provenance"]["answer_key_included"] is False
    assert result["provenance"]["private_tests_included"] is False
    assert result["interaction"]["playback"]["runtime_execution"] is False
    assert result["interaction"]["evidence_boundary"] == "conceptual_only"
