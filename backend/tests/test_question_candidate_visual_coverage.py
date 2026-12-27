import pytest

from app.services.question_visualization import build_visualization


@pytest.mark.parametrize(
    "pattern",
    [
        "dsa.recursion.call_stack",
        "dsa.graphs.dfs",
        "dsa.trees.bst_insert",
        "sql.joins.row_match",
        "os.scheduling.arrivals_round_robin",
        "aptitude.time_work",
        "reasoning.series",
        "ct.boolean_logic",
    ],
)
def test_concept_engines_emit_nonempty_deterministic_traces(pattern):
    result = build_visualization({"pattern": pattern})
    assert result.canonical_topic == pattern
    assert result.steps
    assert result.provenance["execution_verified"] is True
    assert result.provenance["runtime_state_inferred"] is False
