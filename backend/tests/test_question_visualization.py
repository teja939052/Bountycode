import pytest
from fastapi import HTTPException

from app.routes.question_visualization import generate_question_visualization
from app.services.question_visualization import (
    InvalidVisualizationInput,
    VisualizationRequest,
    build_visualization,
)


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
