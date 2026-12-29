"""Extended evidence for model-backed placement visualization bindings."""

import pytest

from app.services.question_visualization import InvalidVisualizationInput, build_visualization


def test_power_cycle_alias_reuses_modular_exponentiation_state_transitions():
    result = build_visualization(
        {
            "pattern": "aptitude.power_story",
            "input_data": {"base": 2, "exponent": 5, "modulus": 10},
        }
    ).model_dump()

    assert result["canonical_topic"] == "aptitude.power_cycle"
    assert result["engine"] == "learning_studio_deep_experiments"
    assert result["provenance"] == {
        "engine": "learning_studio_deep_experiments",
        "engine_version": "unknown",
        "source": "app.services.learning_studio.deep_experiments.model",
        "trace_kind": "deterministic_power_cycle",
        "execution_verified": True,
        "runtime_state_inferred": False,
    }
    assert [step["rows"][0] for step in result["steps"][:-1]] == [
        [5, 2, 1, 2],
        [2, 4, 2, 2],
        [1, 6, 2, 2],
    ]
    assert result["steps"][-1]["rows"] == [[2]]


@pytest.mark.parametrize(
    ("pattern", "input_data", "last_rows"),
    [
        (
            "aptitude.ratio_story",
            {"first_ratio": 3, "second_ratio": 2, "value_per_part": 24},
            [["A", 72], ["B", 48]],
        ),
        (
            "aptitude.average_story",
            {"group_a": 2, "group_b": 3, "mean_a": 10, "mean_b": 20},
            [["Total", 80], ["Count", 5]],
        ),
        (
            "aptitude.series_story",
            {"first": 3, "difference": 4, "terms": 5},
            [["Next", 23]],
        ),
    ],
)
def test_math_story_aliases_return_input_derived_domain_frames(pattern, input_data, last_rows):
    result = build_visualization({"pattern": pattern, "input_data": input_data}).model_dump()

    assert result["provenance"]["source"] == "app.services.learning_studio.domains.model"
    assert result["provenance"]["execution_verified"] is True
    assert result["provenance"]["runtime_state_inferred"] is False
    assert result["steps"][-1]["rows"] == last_rows


def test_os_timeline_alias_reuses_arrival_aware_round_robin_frames():
    result = build_visualization(
        {
            "pattern": "os.scheduler_timeline",
            "input_data": {
                "processes": [["P1", 0, 3], ["P2", 1, 4], ["P3", 2, 2]],
                "quantum": 2,
            },
        }
    ).model_dump()

    assert result["canonical_topic"] == "os.scheduling.arrivals_round_robin"
    assert [step["process"] for step in result["steps"]] == ["P1", "P2", "P3", "P1", "P2"]
    assert result["steps"][-1]["remaining"] == {"P1": 0, "P2": 0, "P3": 0}
    assert result["provenance"]["trace_kind"] == "deterministic_os_schedule"


def test_db_transaction_alias_reuses_read_committed_visibility_frames():
    result = build_visualization(
        {
            "pattern": "dbms.transaction_timeline",
            "input_data": {"committed": 30, "proposed": 80, "commits": 1},
        }
    ).model_dump()

    assert result["canonical_topic"] == "dbms.isolation.read_committed"
    assert result["steps"][0]["rows"] == [[30, 80, 30]]
    assert result["steps"][-1]["rows"] == [[80, 80]]
    assert result["provenance"]["trace_kind"] == "deterministic_dbms_state"


@pytest.mark.parametrize(
    "input_data",
    [
        {"base": 2, "exponent": 13, "modulus": 10},
        {"base": 2, "exponent": 5, "modulus": 1},
        {"base": True, "exponent": 5, "modulus": 10},
        {"base": 2, "exponent": 5, "modulus": 10, "answer": 2},
    ],
)
def test_power_cycle_rejects_out_of_bounds_or_malformed_inputs(input_data):
    with pytest.raises(InvalidVisualizationInput):
        build_visualization({"pattern": "aptitude.power_cycle", "input_data": input_data})
