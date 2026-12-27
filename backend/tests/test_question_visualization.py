import pytest
from fastapi import HTTPException

from app.routes.question_visualization import generate_question_visualization
from app.services.question_visualization import (
    InvalidVisualizationInput,
    UnsupportedVisualization,
    VisualizationRequest,
    build_visualization,
)


EXPANDED_ENGINE_PATTERNS = (
    "dsa.dp.fibonacci",
    "dsa.dp.grid_paths",
    "dsa.dp.stairs",
    "dsa.dp.knapsack",
    "dsa.trees.level_count",
    "dsa.trees.edge_invariant",
    "dsa.graphs.complete_edges",
    "dsa.graphs.bfs",
    "dsa.graphs.mst",
    "dsa.dp.lcs",
    "dsa.dp.edit_distance",
    "dsa.trees.trie",
    "dsa.trees.fenwick",
    "dsa.recursion.permutations",
    "sql.select.filter",
    "sql.joins.inner_or_left",
    "sql.group_by.having",
    "sql.null.count",
    "sql.select.distinct",
    "sql.joins.cross",
    "sql.set.union_all",
    "sql.select.offset",
    "dbms.keys",
    "dbms.relational.cartesian",
    "dbms.isolation.read_committed",
    "os.scheduling.fcfs",
    "os.scheduling.round_robin",
    "os.memory.fifo",
    "os.memory.page_offset",
    "os.memory.page_number",
    "os.scheduling.turnaround",
    "os.sync.semaphore",
    "os.sync.race",
    "networking.subnetting",
    "networking.latency",
    "networking.bandwidth",
    "networking.packet_segmentation",
    "networking.stop_wait",
)


@pytest.mark.parametrize("pattern", EXPANDED_ENGINE_PATTERNS)
def test_expanded_registration_uses_a_real_ordered_engine(pattern):
    result = build_visualization({"pattern": pattern}).model_dump()

    assert result["status"] == "ok"
    assert result["provenance"]["execution_verified"] is True
    assert result["provenance"]["runtime_state_inferred"] is False
    assert result["provenance"]["source"].startswith("app.services.")
    assert result["steps"]
    assert [step["step"] for step in result["steps"]] == list(range(1, len(result["steps"]) + 1))


def test_expanded_engine_accepts_bounded_inputs_and_recomputes_state():
    result = build_visualization(
        {
            "pattern": "dsa.dp.fibonacci",
            "input_data": {"n": 6},
        }
    ).model_dump()

    assert result["inputs"] == {"n": 6}
    assert result["provenance"]["source"] == "app.services.learning_studio.domains.model"
    assert result["steps"][-1]["rows"][-1] == [8, "integer"]


def test_bfs_input_is_bound_to_the_existing_graph_engine():
    result = build_visualization(
        {
            "pattern": "dsa.graphs.bfs",
            "input_data": {"graph": {"A": ["B"], "B": ["C"], "C": []}, "start": "A"},
        }
    ).model_dump()

    assert result["inputs"]["graph"] == {"A": ["B"], "B": ["C"], "C": []}
    assert [step["event"] for step in result["steps"]] == [
        "initialize", "visit", "discover", "visit", "discover", "visit", "complete"
    ]
    assert result["steps"][-1]["visited"] == ["A", "B", "C"]


@pytest.mark.asyncio
async def test_route_exposes_expanded_engine_provenance():
    result = await generate_question_visualization(
        VisualizationRequest(
            topic="dsa.dp",
            pattern="dsa.dp.lcs",
            input_data={"first": 123, "second": 132},
        )
    )

    assert result.kind == "question_visualization"
    assert result.canonical_topic == "dsa.dp.lcs"
    assert result.engine == "learning_studio_deep_experiments"
    assert result.provenance["source"] == "app.services.learning_studio.deep_experiments.model"
    assert result.provenance["runtime_state_inferred"] is False


def test_new_input_validation_fails_closed_without_fabricating_a_trace():
    with pytest.raises(InvalidVisualizationInput, match="integer"):
        build_visualization({"pattern": "dsa.dp.fibonacci", "input_data": {"n": 13}})

    with pytest.raises(InvalidVisualizationInput, match="adjacency-list"):
        build_visualization({"pattern": "dsa.graphs.bfs", "input_data": {"graph": {}, "start": "A"}})


def test_sliding_window_returns_actual_ordered_values_and_provenance():
    result = build_visualization(
        VisualizationRequest(
            topic="dsa.sliding_window",
            input_data={"array": [2, 1, 5, 1, 3, 2], "k": 3},
        )
    ).model_dump()

    assert result["status"] == "ok"
    assert result["canonical_topic"] == "dsa.sliding_window"
    assert result["algorithm"] == "sliding_window_max"
    assert result["provenance"] == {
        "engine": "algorithm_tracer",
        "engine_version": "1.0",
        "source": "app.services.algorithm_tracer.generate_trace",
        "trace_kind": "deterministic_algorithm",
        "execution_verified": True,
        "runtime_state_inferred": False,
    }
    assert [step["step"] for step in result["steps"]] == [1, 2, 3, 4]
    assert result["steps"][0]["variables"]["window_sum"] == 8
    assert result["steps"][1]["variables"]["window_sum"] == 7
    assert result["steps"][2]["variables"]["window_sum"] == 9
    assert result["steps"][-1]["variables"]["max_sum"] == 9


def test_two_pointer_manipulation_changes_the_computed_trace():
    result = build_visualization(
        VisualizationRequest(
            pattern="dsa.two_pointers",
            input_data={"array": [2, 7, 11, 15], "target": 9},
            manipulation={"target": 18},
            speed=2,
            playback={"mode": "autoplay", "start_step": 0, "loop": True},
        )
    ).model_dump()

    assert result["inputs"] == {"array": [2, 7, 11, 15], "target": 18}
    assert result["manipulation"] == {"applied": True, "parameters": {"target": 18}}
    assert result["steps"][-1]["variables"] == {"left": 1, "right": 2, "current_sum": 18}
    assert result["playback"]["speed"] == 2.0
    assert result["playback"]["speed_bounds"] == {"min": 0.5, "max": 2.0}
    assert result["playback"]["mode"] == "autoplay"
    assert result["playback"]["loop"] is True


def test_prefix_sum_reuses_the_existing_array_trace_with_actual_values():
    result = build_visualization(
        {
            "pattern": "dsa.prefix_sum",
            "input_data": {"array": [2, 4, 1, 3], "left": 1, "right": 3},
        }
    ).model_dump()

    assert result["engine"] == "learning_studio_patterns"
    assert result["provenance"]["source"] == "app.services.learning_studio.patterns.trace"
    assert [step["step"] for step in result["steps"]] == list(range(1, 7))
    assert result["steps"][4]["aux"] == [0, 2, 6, 7, 10]
    assert result["steps"][-1]["result"] == 8


def test_selection_sort_reuses_the_existing_sort_trace_and_finishes_sorted():
    result = build_visualization(
        {"pattern": "sorting.selection", "input_data": {"array": [3, 1, 2]}}
    ).model_dump()

    assert result["canonical_topic"] == "dsa.selection_sort"
    assert result["provenance"]["runtime_state_inferred"] is False
    assert result["steps"][1]["values"] == [3, 1, 2]
    assert result["steps"][-1]["values"] == [1, 2, 3]
    assert result["steps"][-1]["result"] == [1, 2, 3]


def test_loop_trace_uses_the_bounded_program_machine_values():
    result = build_visualization(
        {
            "pattern": "pseudocode.tracing",
            "input_data": {"limit": 3, "inclusive": True},
            "playback": {"mode": "autoplay", "start_step": 4, "loop": False},
        }
    ).model_dump()

    assert result["engine"] == "program_machine"
    assert result["provenance"]["source"] == "app.services.program_machine.loop_program"
    assert result["inputs"] == {"limit": 3, "inclusive": True}
    assert result["steps"][-1]["variables"] == {"sum": 6, "i": 4}
    assert result["steps"][-1]["output"] == [6]
    assert result["steps"][-1]["status"] == "halted"
    assert result["playback"]["step_count"] == len(result["steps"])
    assert result["playback"]["start_step"] == 4


def test_percentage_trace_preserves_exact_successive_amounts():
    result = build_visualization(
        {
            "topic": "quant.percentages",
            "input_data": {"base": 1000, "up": 20, "down": 20},
            "manipulation": {"down": 10},
        }
    ).model_dump()

    assert result["canonical_topic"] == "aptitude.percentages"
    assert result["provenance"]["source"] == "app.services.percentage_engine.trace"
    assert result["manipulation"] == {"applied": True, "parameters": {"down": 10}}
    assert [step["amount"] for step in result["steps"]] == ["1000", "1200", "1080"]
    assert result["steps"][-1]["nodes"][-1]["value"] == "1080"


def test_ratio_trace_reuses_existing_domain_frames():
    result = build_visualization(
        {
            "pattern": "aptitude.ratios",
            "input_data": {"first_ratio": 3, "second_ratio": 2, "value_per_part": 24},
        }
    ).model_dump()

    assert result["engine"] == "learning_studio_domains"
    assert result["steps"][0]["rows"][-1] == ["Total", 120]
    assert result["steps"][-1]["rows"] == [["A", 72], ["B", 48]]


@pytest.mark.parametrize("topic", ["dsa.graph", "python.loops"])
def test_unsupported_topics_remain_explicit_unsupported(topic):
    with pytest.raises(UnsupportedVisualization) as caught:
        build_visualization({"topic": topic})

    assert caught.value.code == "UNSUPPORTED_VISUALIZATION"
    assert caught.value.status == "unsupported"
    assert "deterministic visualization engine" in caught.value.message


def test_new_aptitude_time_work_adapter_is_deterministic():
    result = build_visualization({
        "pattern": "aptitude.time_work",
        "input_data": {"days_a": 4, "days_b": 6},
    })
    assert result.canonical_topic == "aptitude.time_work"
    assert result.provenance["trace_kind"] == "deterministic_math"
    assert result.steps


@pytest.mark.parametrize("speed", [0.49, 2.01, float("inf"), float("nan")])
def test_speed_bounds_are_fail_closed(speed):
    with pytest.raises(InvalidVisualizationInput, match="speed"):
        build_visualization({"topic": "dsa.binary_search", "speed": speed})


def test_manipulation_rejects_unknown_or_unusable_parameters():
    with pytest.raises(InvalidVisualizationInput, match="Unsupported input parameter"):
        build_visualization(
            {
                "topic": "dsa.binary_search",
                "manipulation": {"array": [1, 2, 3], "k": 2},
            }
        )

    with pytest.raises(InvalidVisualizationInput, match="array values"):
        build_visualization(
            {
                "topic": "dsa.binary_search",
                "manipulation": {"array": [1, "2", 3]},
            }
        )


@pytest.mark.asyncio
async def test_route_returns_explicit_unsupported_error():
    with pytest.raises(HTTPException) as caught:
        await generate_question_visualization(VisualizationRequest(topic="dsa.graph"))

    assert caught.value.status_code == 422
    assert caught.value.detail["code"] == "UNSUPPORTED_VISUALIZATION"
    assert caught.value.detail["status"] == "unsupported"
    assert "deterministic visualization engine" in caught.value.detail["message"]


@pytest.mark.asyncio
async def test_route_returns_dto_for_supported_pattern():
    result = await generate_question_visualization(
        VisualizationRequest(
            topic="dsa.arrays",
            pattern="dsa.binary_search",
            input_data={"array": [1, 3, 5, 7], "target": 5},
        )
    )

    assert result.kind == "question_visualization"
    assert result.steps[-1]["variables"]["mid"] == 2
    assert result.provenance["runtime_state_inferred"] is False
