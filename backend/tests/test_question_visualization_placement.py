"""Focused evidence for placement concepts added to the visualization registry."""

import pytest

from app.services.question_visualization import build_visualization


def test_tree_registration_reuses_heap_indexing_model():
    result = build_visualization(
        {"pattern": "dsa.trees.heap_parent", "input_data": {"child_index": 8}}
    ).model_dump()

    assert result["canonical_topic"] == "dsa.trees.heap_parent"
    assert result["provenance"]["source"] == "app.services.learning_studio.domains.model"
    assert result["steps"][-1]["rows"] == [[3, "integer"]]


def test_dp_registration_reuses_inversion_model_with_actual_values():
    result = build_visualization(
        {"pattern": "dsa.dp.inversions", "input_data": {"a": 2, "b": 1, "c": 3, "d": 1}}
    ).model_dump()

    assert result["canonical_topic"] == "dsa.dp.inversions"
    assert result["provenance"]["trace_kind"] == "deterministic_dynamic_programming"
    assert result["steps"][-1]["rows"] == [[3, "integer"]]


def test_probability_registration_counts_ordered_die_outcomes():
    result = build_visualization(
        {"pattern": "aptitude.probability.dice_sum", "input_data": {"target": 8}}
    ).model_dump()

    assert result["provenance"]["trace_kind"] == "deterministic_probability"
    assert result["steps"][-1]["rows"] == [[5, "integer"]]


@pytest.mark.parametrize(
    ("pattern", "expected_topic"),
    [
        ("sql.aggregation", "sql.group_by.having"),
        ("sql.group_by_aggregation", "sql.group_by.having"),
        ("os.cpu_scheduling_fcfs", "os.scheduling.fcfs"),
        ("os.cpu_scheduling_round_robin", "os.scheduling.round_robin"),
        ("networking.ip_addressing", "networking.subnetting"),
        ("probability", "aptitude.probability"),
        ("reasoning.ordering", "reasoning.ranking"),
        ("recursion", "dsa.recursion.call_stack"),
    ],
)
def test_placement_aliases_resolve_to_real_registered_engines(pattern, expected_topic):
    result = build_visualization({"pattern": pattern}).model_dump()

    assert result["canonical_topic"] == expected_topic
    assert result["steps"]
    assert result["provenance"]["execution_verified"] is True
    assert result["provenance"]["runtime_state_inferred"] is False


@pytest.mark.parametrize(
    ("pattern", "rows", "expected"),
    [
        (
            "sql.window.row_number",
            [
                {"partition": "A", "order": 2, "value": 20},
                {"partition": "A", "order": 1, "value": 10},
                {"partition": "B", "order": 1, "value": 7},
            ],
            [1, 2, 1],
        ),
        (
            "sql.window.rank",
            [
                {"partition": "A", "order": 10, "value": 20},
                {"partition": "A", "order": 10, "value": 18},
                {"partition": "A", "order": 8, "value": 12},
            ],
            [1, 2, 2],
        ),
        (
            "sql.window.running_sum",
            [
                {"partition": "A", "order": 1, "value": 10},
                {"partition": "A", "order": 2, "value": 20},
                {"partition": "B", "order": 1, "value": 7},
            ],
            [10, 30, 7],
        ),
    ],
)
def test_sql_window_registration_executes_real_partitioned_query(pattern, rows, expected):
    result = build_visualization({"pattern": pattern, "input_data": {"rows": rows}}).model_dump()

    assert result["engine"] == "sql_engine"
    assert result["provenance"] == {
        "engine": "sql_engine",
        "engine_version": "unknown",
        "source": "app.services.sql_engine.SQLEngine",
        "trace_kind": "deterministic_sql_window",
        "execution_verified": True,
        "runtime_state_inferred": False,
    }
    assert [step["row"]["window_value"] for step in result["steps"][1:]] == expected


def test_sql_window_validation_rejects_unbounded_or_ambiguous_rows():
    with pytest.raises(ValueError, match="window row"):
        build_visualization(
            {
                "pattern": "sql.window.row_number",
                "input_data": {"rows": [{"partition": "A", "order": 1}]},
            }
        )
