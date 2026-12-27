"""Deterministic visual traces for supported question patterns.

This module is deliberately narrower than the generic visualization and code
trace routes.  It only adapts the existing pure ``algorithm_tracer`` engine;
it never reads question content, executes user code, calls an LLM, or derives
runtime state from prose.
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from math import isfinite
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictFloat, StrictInt


DTO_VERSION = "question-visualization-v1"
ENGINE_NAME = "algorithm_tracer"
ENGINE_SOURCE = "app.services.algorithm_tracer.generate_trace"
MIN_SPEED = 0.5
MAX_SPEED = 2.0
MAX_ARRAY_LENGTH = 32
MIN_VALUE = -100_000
MAX_VALUE = 100_000


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class InputManipulation(_StrictModel):
    """The only input fields a client may change after the base input."""

    array: list[StrictInt] | None = Field(default=None, min_length=1, max_length=MAX_ARRAY_LENGTH)
    target: StrictInt | None = Field(default=None, ge=MIN_VALUE, le=MAX_VALUE)
    k: StrictInt | None = Field(default=None, ge=1, le=MAX_ARRAY_LENGTH)


class PlaybackOptions(_StrictModel):
    mode: Literal["manual", "autoplay"] = "manual"
    start_step: StrictInt = Field(default=0, ge=0)
    loop: StrictBool = False


class VisualizationRequest(_StrictModel):
    """Validated request DTO for the question visualization endpoint."""

    topic: str | None = Field(default=None, min_length=1, max_length=80)
    pattern: str | None = Field(default=None, min_length=1, max_length=80)
    input_data: dict[str, Any] = Field(default_factory=dict)
    manipulation: InputManipulation | None = None
    speed: StrictFloat | StrictInt = Field(default=1.0, ge=MIN_SPEED, le=MAX_SPEED)
    playback: PlaybackOptions = Field(default_factory=PlaybackOptions)


class QuestionVisualization(_StrictModel):
    """Response DTO consumed by a visual question player."""

    version: str
    kind: Literal["question_visualization"]
    status: Literal["ok"]
    canonical_topic: str
    engine: str
    algorithm: str
    provenance: dict[str, Any]
    inputs: dict[str, Any]
    manipulation: dict[str, Any]
    initial: dict[str, Any]
    steps: list[dict[str, Any]]
    playback: dict[str, Any]


class VisualizationError(ValueError):
    """A fail-closed visualization request error with an API-safe payload."""

    def __init__(self, code: str, message: str, *, status: str = "error") -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status

    def as_detail(self) -> dict[str, str]:
        return {"code": self.code, "status": self.status, "message": self.message}


class UnsupportedVisualization(VisualizationError):
    def __init__(self, message: str) -> None:
        super().__init__("UNSUPPORTED_VISUALIZATION", message, status="unsupported")


class InvalidVisualizationInput(VisualizationError):
    def __init__(self, message: str) -> None:
        super().__init__("INVALID_VISUALIZATION_INPUT", message)


@dataclass(frozen=True)
class _EngineSpec:
    canonical_topic: str
    algorithm: str
    defaults: dict[str, Any]
    allowed_inputs: frozenset[str]


# These are explicit canonical IDs, not fuzzy text matching.  A bare alias is
# accepted for the pattern field because existing question records use both
# ``dsa.two_pointers`` and ``two_pointers`` forms.
_ENGINES: dict[str, _EngineSpec] = {
    "dsa.sliding_window": _EngineSpec(
        "dsa.sliding_window", "sliding_window_max", {"array": [4, 2, 8, 5, 1], "k": 3}, frozenset({"array", "k"})
    ),
    "dsa.two_pointers": _EngineSpec(
        "dsa.two_pointers", "two_sum", {"array": [2, 7, 11, 15], "target": 9}, frozenset({"array", "target"})
    ),
    "dsa.binary_search": _EngineSpec(
        "dsa.binary_search", "binary_search", {"array": [1, 3, 5, 7, 9, 11, 13], "target": 7}, frozenset({"array", "target"})
    ),
    "dsa.bubble_sort": _EngineSpec(
        "dsa.bubble_sort", "bubble_sort", {"array": [64, 34, 25, 12, 22, 11, 90]}, frozenset({"array"})
    ),
}

_ALIASES: dict[str, str] = {
    "dsa.sliding_window": "dsa.sliding_window",
    "dsa.fixed_sliding_window": "dsa.sliding_window",
    "sliding_window": "dsa.sliding_window",
    "fixed_sliding_window": "dsa.sliding_window",
    "sliding_window_max": "dsa.sliding_window",
    "dsa.two_pointers": "dsa.two_pointers",
    "two_pointers": "dsa.two_pointers",
    "two_pointer": "dsa.two_pointers",
    "two_sum": "dsa.two_pointers",
    "dsa.binary_search": "dsa.binary_search",
    "binary_search": "dsa.binary_search",
    "dsa.bubble_sort": "dsa.bubble_sort",
    "bubble_sort": "dsa.bubble_sort",
}

# Broad canonical topics are valid context only when paired with a supported
# pattern.  They must never select an engine by themselves.
_CONTEXT_TOPICS = frozenset({
    "dsa.arrays",
    "dsa.searching",
    "dsa.sorting",
    "dsa.sorting_basic",
})


def _key(value: str | None) -> str | None:
    if not isinstance(value, str):
        return None
    value = value.strip().lower().replace("-", "_").replace(" ", "_")
    return value or None


def resolve_engine(topic: str | None, pattern: str | None) -> _EngineSpec:
    """Resolve only an explicit canonical topic/pattern to a known engine."""

    if topic is None and pattern is None:
        raise UnsupportedVisualization("Provide a supported canonical topic or pattern.")

    topic_key = _key(topic)
    pattern_key = _key(pattern)

    topic_engine = _ALIASES.get(topic_key) if topic_key else None
    pattern_engine = _ALIASES.get(pattern_key) if pattern_key else None

    if topic_key and topic_engine is None and topic_key not in _CONTEXT_TOPICS:
        raise UnsupportedVisualization(f"No deterministic visualization engine is registered for topic '{topic}'.")
    if pattern_key and pattern_engine is None:
        raise UnsupportedVisualization(f"No deterministic visualization engine is registered for pattern '{pattern}'.")
    if topic_engine and pattern_engine and topic_engine != pattern_engine:
        raise UnsupportedVisualization("The supplied topic and pattern select different visualization engines.")

    selected = pattern_engine or topic_engine
    if selected is None:
        raise UnsupportedVisualization(
            "This canonical topic is recognized, but it has no deterministic visualization engine yet."
        )
    return _ENGINES[selected]


def _strict_int(value: Any, name: str, *, minimum: int = MIN_VALUE, maximum: int = MAX_VALUE) -> int:
    if type(value) is not int or not minimum <= value <= maximum:
        raise InvalidVisualizationInput(f"{name} must be an integer between {minimum} and {maximum}.")
    return value


def _validate_array(value: Any) -> list[int]:
    if not isinstance(value, list) or not 1 <= len(value) <= MAX_ARRAY_LENGTH:
        raise InvalidVisualizationInput(f"array must contain 1–{MAX_ARRAY_LENGTH} integers.")
    return [_strict_int(item, "array values") for item in value]


def _validate_speed(value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(float(value)):
        raise InvalidVisualizationInput("speed must be a finite number.")
    speed = float(value)
    if not MIN_SPEED <= speed <= MAX_SPEED:
        raise InvalidVisualizationInput(f"speed must be between {MIN_SPEED} and {MAX_SPEED}.")
    return speed


def _mapping(value: Any, name: str) -> dict[str, Any]:
    if isinstance(value, BaseModel):
        value = value.model_dump(exclude_none=True)
    if not isinstance(value, dict):
        raise InvalidVisualizationInput(f"{name} must be an object.")
    return value


def _validated_inputs(spec: _EngineSpec, raw: Any, manipulation: Any) -> tuple[dict[str, Any], dict[str, Any]]:
    base = _mapping(raw, "input_data")
    patch = _mapping(manipulation, "manipulation") if manipulation is not None else {}
    unknown = (set(base) | set(patch)) - spec.allowed_inputs
    if unknown:
        names = ", ".join(sorted(str(name) for name in unknown))
        raise InvalidVisualizationInput(f"Unsupported input parameter(s) for {spec.algorithm}: {names}.")

    values: dict[str, Any] = deepcopy(spec.defaults)
    values.update(deepcopy(base))
    values.update(deepcopy(patch))

    values["array"] = _validate_array(values.get("array"))
    if "target" in spec.allowed_inputs:
        values["target"] = _strict_int(values.get("target"), "target")
    if "k" in spec.allowed_inputs:
        values["k"] = _strict_int(values.get("k"), "k", minimum=1, maximum=MAX_ARRAY_LENGTH)
        if values["k"] > len(values["array"]):
            raise InvalidVisualizationInput("k cannot be greater than the array length.")

    if spec.algorithm == "binary_search" and values["array"] != sorted(values["array"]):
        raise InvalidVisualizationInput("binary_search requires a non-decreasing array.")
    if spec.algorithm == "two_sum" and values["array"] != sorted(values["array"]):
        raise InvalidVisualizationInput("two_pointers requires a non-decreasing array for this engine.")

    applied = {key: deepcopy(patch[key]) for key in sorted(patch)}
    return values, {"applied": bool(applied), "parameters": applied}


def _trace_for(spec: _EngineSpec, values: dict[str, Any]) -> dict[str, Any]:
    # Import at call time so this adapter remains a thin dependency over the
    # existing engine and is easy to test without importing the route layer.
    from app.services.algorithm_tracer import generate_trace

    try:
        trace = generate_trace(spec.algorithm, values)
    except Exception as exc:
        # The route must never turn an engine failure into a guessed or partial
        # trace.  Keep the internal exception out of the student-facing body.
        raise UnsupportedVisualization(
            f"The deterministic engine could not produce a trace for {spec.canonical_topic}."
        ) from exc
    if not isinstance(trace, dict) or trace.get("error"):
        raise UnsupportedVisualization(
            f"The deterministic engine could not produce a trace for {spec.canonical_topic}."
        )
    steps = trace.get("steps")
    initial = trace.get("initial")
    if not isinstance(initial, dict) or not isinstance(steps, list) or not steps:
        raise UnsupportedVisualization(
            f"The deterministic engine returned no ordered trace for {spec.canonical_topic}."
        )
    for expected, step in enumerate(steps, start=1):
        if not isinstance(step, dict) or step.get("step") != expected:
            raise UnsupportedVisualization("The deterministic engine returned an invalid step order.")
    return trace


def build_visualization(request: VisualizationRequest | dict[str, Any]) -> QuestionVisualization:
    """Build a visualization DTO from a validated topic and validated inputs."""

    if isinstance(request, BaseModel):
        request_data = request.model_dump(exclude_none=True)
    else:
        request_data = _mapping(request, "request")

    spec = resolve_engine(request_data.get("topic"), request_data.get("pattern"))
    values, manipulation = _validated_inputs(
        spec, request_data.get("input_data", {}), request_data.get("manipulation")
    )
    speed = _validate_speed(request_data.get("speed", 1.0))
    playback = _mapping(request_data.get("playback", {}), "playback")
    mode = playback.get("mode", "manual")
    if mode not in {"manual", "autoplay"}:
        raise InvalidVisualizationInput("playback.mode must be 'manual' or 'autoplay'.")
    start_step = playback.get("start_step", 0)
    if type(start_step) is not int or start_step < 0:
        raise InvalidVisualizationInput("playback.start_step must be a non-negative integer.")
    loop = playback.get("loop", False)
    if type(loop) is not bool:
        raise InvalidVisualizationInput("playback.loop must be a boolean.")
    unknown_playback = set(playback) - {"mode", "start_step", "loop"}
    if unknown_playback:
        raise InvalidVisualizationInput("playback contains an unsupported parameter.")

    trace = _trace_for(spec, values)
    steps = deepcopy(trace["steps"])
    if start_step >= len(steps):
        raise InvalidVisualizationInput("playback.start_step must point to an existing step.")

    return QuestionVisualization(
        version=DTO_VERSION,
        kind="question_visualization",
        status="ok",
        canonical_topic=spec.canonical_topic,
        engine=ENGINE_NAME,
        algorithm=spec.algorithm,
        provenance={
            "engine": ENGINE_NAME,
            "engine_version": str(trace.get("version", "unknown")),
            "source": ENGINE_SOURCE,
            "trace_kind": "deterministic_algorithm",
            "execution_verified": True,
            "runtime_state_inferred": False,
        },
        inputs=deepcopy(values),
        manipulation=manipulation,
        initial=deepcopy(trace["initial"]),
        steps=steps,
        playback={
            "mode": mode,
            "loop": loop,
            "start_step": start_step,
            "speed": speed,
            "speed_bounds": {"min": MIN_SPEED, "max": MAX_SPEED},
            "step_count": len(steps),
            "controls": ["play", "pause", "previous", "next", "replay"],
        },
    )


# Explicit aliases make the service easy to consume from route tests and
# future adapters without creating another visualization implementation.
create_visualization = build_visualization
generate_visualization = build_visualization
