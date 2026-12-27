"""Runtime evidence for the array and probability lesson laboratories."""

import pytest

from app.services.lesson_runtime import (
    ArrayAlgorithmEngine,
    ProbabilityLaboratoryEngine,
    get_simulation_engine,
)


def test_array_engines_are_registered_and_binary_search_is_deterministic():
    engine = get_simulation_engine("array_algorithm_v1")
    assert isinstance(engine, ArrayAlgorithmEngine)

    state = engine.initialize(
        {
            "array": [2, 5, 8, 12, 16, 23, 38],
            "target": 23,
            "algorithm": "binary_search",
        },
        seed=7,
    )
    assert engine.public_view(state)["pointers"]["mid"] == 3

    state = engine.transition(state, "compare", {})
    view = engine.public_view(state)
    assert view["comparison"] == "too_small"
    assert view["pointers"]["lo"] == 4

    state = engine.transition(state, "compare", {})
    view = engine.public_view(state)
    assert view["status"] == "found"
    assert view["found_index"] == 5
    assert engine.completion_condition(state)


def test_array_engine_replays_sliding_window_and_two_pointer_frames():
    engine = ArrayAlgorithmEngine()
    state = engine.initialize({"array": [1, 2, 3, 4, 5], "algorithm": "traverse"}, seed=1)
    state = engine.transition(state, "advance", {})
    assert engine.public_view(state)["current_sum"] == 6
    state = engine.transition(state, "advance", {})
    assert engine.public_view(state)["current_sum"] == 9

    state = engine.initialize(
        {"array": [1, 3, 5, 7, 9], "algorithm": "traverse", "pointers": {"left": 0, "right": 4}},
        seed=1,
    )
    state = engine.transition(state, "compare", {})
    view = engine.public_view(state)
    assert view["current_sum"] == 10
    assert view["pointers"] == {"left": 1, "right": 4}


def test_probability_engine_matches_finite_population_math_and_draws():
    engine = get_simulation_engine("probability_v1")
    assert isinstance(engine, ProbabilityLaboratoryEngine)
    state = engine.initialize(
        {"population": ["R", "R", "B", "B", "B"], "replacement": False, "draws": 1},
        seed=3,
    )
    state = engine.transition(state, "compute_theoretical", {})
    view = engine.public_view(state)
    assert view["theoretical_probability"] == pytest.approx(0.4)
    assert view["favourable_count"] == 2
    state = engine.transition(state, "draw", {})
    assert engine.public_view(state)["drawn"] == ["R"]
    assert engine.completion_condition(state)


def test_probability_engine_calculates_without_replacement_compound_probability():
    engine = ProbabilityLaboratoryEngine()
    state = engine.initialize(
        {"population": ["R", "R", "B", "B", "B"], "replacement": False, "draws": 2},
        seed=3,
    )
    state = engine.transition(state, "compute_theoretical", {})
    assert engine.public_view(state)["theoretical_probability"] == pytest.approx(0.1)
    result = engine.evaluate_submission(
        {"probability": 0.1},
        {"expected_probability": state["theoretical_probability"]},
    )
    assert (result.correct, result.score) == (True, 1.0)
