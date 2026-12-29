"""Focused evidence for input-grounded concept-story visualization aliases."""

import pytest

from app.services.question_visualization import (
    InvalidVisualizationInput,
    UnsupportedVisualization,
    _ALIASES,
    build_visualization,
    resolve_engine,
)


STORY_ALIAS_TARGETS = {
    "dsa.tree_story": "dsa.trees.traversal",
    "dsa.graph_story": "dsa.graphs.bfs",
    "dsa.stack_queue_story": "dsa.monotonic_stack",
    "dsa.recursion_story": "dsa.recursion.call_stack",
    "dsa.dynamic_programming_story": "dsa.dp.fibonacci",
    "dsa.greedy_story": "dsa.greedy.intervals",
    "dsa.binary_search_story": "dsa.binary_search",
    "dsa.sorting_story": "dsa.bubble_sort",
    "dsa.string_story": "dsa.trees.trie",
    "dsa.bit_story": "dsa.bit_manipulation",
    "dsa.hashing_story": "dsa.hashing",
    "aptitude.percent_story": "aptitude.percentages",
    "aptitude.interest_story": "aptitude.interest",
    "aptitude.work_story": "aptitude.time_work",
    "aptitude.speed_story": "aptitude.speed_distance",
    "aptitude.probability_story": "aptitude.probability",
    "aptitude.number_story": "aptitude.number_system.hcf",
    "sql.join_story": "sql.joins.inner_or_left",
    "sql.aggregate_story": "sql.group_by.having",
    "sql.window_story": "sql.window.row_number",
    "reasoning.syllogism_story": "reasoning.syllogisms",
    "reasoning.pattern_story": "reasoning.series",
    "reasoning.direction_story": "reasoning.direction_sense",
    "reasoning.ranking_story": "reasoning.ranking",
    "reasoning.set_story": "reasoning.set_union",
    "reasoning.seating_story": "reasoning.seating",
    "dbms.state_story": "dbms.isolation.read_committed",
    "pseudocode.output_story": "programming.loops",
    "pseudocode.loop_story": "pseudocode.loops",
    "pseudocode.branch_story": "pseudocode.conditions",
}


def test_all_requested_story_ids_resolve_to_registered_canonical_engines():
    assert {alias: _ALIASES[alias] for alias in STORY_ALIAS_TARGETS} == STORY_ALIAS_TARGETS
    assert {
        alias: resolve_engine(None, alias).canonical_topic
        for alias in STORY_ALIAS_TARGETS
    } == STORY_ALIAS_TARGETS


@pytest.mark.parametrize(
    ("pattern", "input_data", "canonical_topic", "source"),
    [
        (
            "dsa.tree_story",
            {
                "tree": {
                    "value": 8,
                    "left": {"value": 3, "left": None, "right": None},
                    "right": {"value": 10, "left": None, "right": None},
                },
                "order": "inorder",
            },
            "dsa.trees.traversal",
            "app.services.question_visualization.tree_traversal_frames",
        ),
        (
            "aptitude.percent_story",
            {"base": 1000, "up": 20, "down": 10},
            "aptitude.percentages",
            "app.services.percentage_engine.trace",
        ),
        (
            "sql.window_story",
            {"rows": [{"partition": "A", "order": 1, "value": 10}]},
            "sql.window.row_number",
            "app.services.sql_engine.SQLEngine",
        ),
        (
            "pseudocode.branch_story",
            {"x": 4, "threshold": 2, "adjustment": 3},
            "pseudocode.conditions",
            "app.services.learning_studio.domains.model",
        ),
    ],
)
def test_representative_story_aliases_reuse_input_grounded_provenance(
    pattern, input_data, canonical_topic, source
):
    result = build_visualization({"pattern": pattern, "input_data": input_data}).model_dump()

    assert result["canonical_topic"] == canonical_topic
    assert result["steps"]
    assert result["provenance"]["source"] == source
    assert result["provenance"]["execution_verified"] is True
    assert result["provenance"]["runtime_state_inferred"] is False


@pytest.mark.parametrize(
    "pattern",
    ["dsa.tree_story", "aptitude.percent_story", "sql.window_story", "pseudocode.branch_story"],
)
def test_story_aliases_fail_closed_without_all_visible_inputs(pattern):
    with pytest.raises(InvalidVisualizationInput, match="requires visible input"):
        build_visualization({"pattern": pattern})


def test_story_aliases_reject_malformed_visible_input():
    with pytest.raises(InvalidVisualizationInput):
        build_visualization(
            {
                "pattern": "sql.window_story",
                "input_data": {"rows": [{"partition": "A", "order": "first", "value": 10}]},
            }
        )


def test_verbal_story_remains_unsupported_instead_of_faking_execution():
    with pytest.raises(UnsupportedVisualization):
        build_visualization(
            {"pattern": "verbal.vocabulary_story", "input_data": {"word": "diligent"}}
        )
