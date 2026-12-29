"""Deterministic visual traces for supported question patterns.

This module is deliberately narrower than the generic visualization and code
trace routes.  It adapts only existing pure teaching engines; it never reads
question content, executes user code, calls an LLM, or derives runtime state
from prose.  Every adapter below is a thin DTO boundary over a canonical
engine rather than a second tracer.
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
PATTERN_ARRAY_LENGTH = 10
PATTERN_MIN_VALUE = -30
PATTERN_MAX_VALUE = 30


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class InputManipulation(_StrictModel):
    """The only input fields a client may change after the base input."""

    array: list[StrictInt] | None = Field(default=None, min_length=1, max_length=MAX_ARRAY_LENGTH)
    target: StrictInt | None = Field(default=None, ge=MIN_VALUE, le=MAX_VALUE)
    k: StrictInt | None = Field(default=None, ge=1, le=MAX_ARRAY_LENGTH)
    left: StrictInt | None = Field(default=None, ge=0, le=MAX_ARRAY_LENGTH - 1)
    right: StrictInt | None = Field(default=None, ge=0, le=MAX_ARRAY_LENGTH - 1)
    limit: StrictInt | None = Field(default=None, ge=0, le=50)
    inclusive: StrictBool | None = None
    base: StrictInt | None = Field(default=None, ge=1, le=1_000_000)
    up: StrictInt | None = Field(default=None, ge=0, le=100)
    down: StrictInt | None = Field(default=None, ge=0, le=100)
    first_ratio: StrictInt | None = Field(default=None, ge=1, le=12)
    second_ratio: StrictInt | None = Field(default=None, ge=1, le=12)
    value_per_part: StrictInt | None = Field(default=None, ge=1, le=100)
    exponent: StrictInt | None = Field(default=None, ge=0, le=12)
    modulus: StrictInt | None = Field(default=None, ge=2, le=20)
    group_a: StrictInt | None = Field(default=None, ge=1, le=10)
    group_b: StrictInt | None = Field(default=None, ge=1, le=10)
    mean_a: StrictInt | None = Field(default=None, ge=1, le=30)
    mean_b: StrictInt | None = Field(default=None, ge=1, le=30)
    first: StrictInt | None = Field(default=None, ge=-20, le=20)
    difference: StrictInt | None = Field(default=None, ge=-10, le=10)
    terms: StrictInt | None = Field(default=None, ge=3, le=8)
    outer: StrictInt | None = Field(default=None, ge=1, le=8)
    inner: StrictInt | None = Field(default=None, ge=1, le=8)
    increment: StrictInt | None = Field(default=None, ge=1, le=5)
    graph: dict[str, list[str]] | None = None
    start: str | None = Field(default=None, min_length=1, max_length=30)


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
    adapter: str = "algorithm_tracer"
    engine: str = ENGINE_NAME
    source: str = ENGINE_SOURCE
    trace_kind: str = "deterministic_algorithm"
    parameter_order: tuple[str, ...] = ()
    parameter_bounds: tuple[tuple[str, int, int], ...] = ()
    trace_parameter: str | None = None


def _model_spec(
    canonical_topic: str,
    algorithm: str,
    defaults: dict[str, Any],
    bounds: tuple[tuple[str, int, int], ...],
    *,
    adapter: str,
    engine: str,
    source: str,
    trace_kind: str = "deterministic_domain_model",
    trace_parameter: str | None = None,
) -> _EngineSpec:
    """Describe an existing bounded model without duplicating its algorithm."""

    return _EngineSpec(
        canonical_topic=canonical_topic,
        algorithm=algorithm,
        defaults=defaults,
        allowed_inputs=frozenset(defaults),
        adapter=adapter,
        engine=engine,
        source=source,
        trace_kind=trace_kind,
        parameter_order=tuple(defaults),
        parameter_bounds=bounds,
        trace_parameter=trace_parameter,
    )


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
    # The remaining array patterns reuse the bounded learning-studio trace
    # engine.  Its frames are computed from the supplied array and parameter;
    # no visual state is authored here.
    "dsa.prefix_sum": _EngineSpec(
        "dsa.prefix_sum",
        "prefix_sum",
        {"array": [3, 1, 4, 1, 5], "left": 1, "right": 3},
        frozenset({"array", "left", "right"}),
        adapter="learning_studio_patterns",
        engine="learning_studio_patterns",
        source="app.services.learning_studio.patterns.trace",
        trace_kind="deterministic_pattern",
    ),
    "dsa.hashing": _EngineSpec(
        "dsa.hashing",
        "hash_pair",
        {"array": [2, 7, 11, 15], "target": 9},
        frozenset({"array", "target"}),
        adapter="learning_studio_patterns",
        engine="learning_studio_patterns",
        source="app.services.learning_studio.patterns.trace",
        trace_kind="deterministic_pattern",
    ),
    "dsa.monotonic_stack": _EngineSpec(
        "dsa.monotonic_stack",
        "next_greater",
        {"array": [2, 1, 2, 4, 3]},
        frozenset({"array"}),
        adapter="learning_studio_patterns",
        engine="learning_studio_patterns",
        source="app.services.learning_studio.patterns.trace",
        trace_kind="deterministic_pattern",
    ),
    "dsa.kadane": _EngineSpec(
        "dsa.kadane",
        "kadane",
        {"array": [-2, 1, -3, 4, -1, 2, 1, -5, 4]},
        frozenset({"array"}),
        adapter="learning_studio_patterns",
        engine="learning_studio_patterns",
        source="app.services.learning_studio.patterns.trace",
        trace_kind="deterministic_pattern",
    ),
    # Bubble sort remains on algorithm_tracer for backward compatibility.
    # These additional sorting patterns reuse the existing advanced trace
    # engine, which emits the actual array after each comparison or exchange.
    "dsa.selection_sort": _EngineSpec(
        "dsa.selection_sort",
        "selection",
        {"array": [64, 25, 12, 22, 11]},
        frozenset({"array"}),
        adapter="learning_studio_advanced",
        engine="learning_studio_advanced",
        source="app.services.learning_studio.advanced.trace",
        trace_kind="deterministic_pattern",
    ),
    "dsa.merge_sort": _EngineSpec(
        "dsa.merge_sort",
        "merge_sort",
        {"array": [38, 27, 43, 3, 9, 82, 10]},
        frozenset({"array"}),
        adapter="learning_studio_advanced",
        engine="learning_studio_advanced",
        source="app.services.learning_studio.advanced.trace",
        trace_kind="deterministic_pattern",
    ),
    "dsa.quick_sort": _EngineSpec(
        "dsa.quick_sort",
        "quick_sort",
        {"array": [10, 7, 8, 9, 1, 5]},
        frozenset({"array"}),
        adapter="learning_studio_advanced",
        engine="learning_studio_advanced",
        source="app.services.learning_studio.advanced.trace",
        trace_kind="deterministic_pattern",
    ),
    "ct.iteration": _EngineSpec(
        "ct.iteration",
        "loop_state",
        {"array": [2, 1, 3, 4]},
        frozenset({"array"}),
        adapter="learning_studio_advanced",
        engine="learning_studio_advanced",
        source="app.services.learning_studio.advanced.trace",
        trace_kind="deterministic_pattern",
    ),
    # A bounded loop program is already implemented by program_machine.  It
    # supplies real program-counter, variable, output, and halt states.
    "programming.loops": _EngineSpec(
        "programming.loops",
        "loop_program",
        {"limit": 4, "inclusive": True},
        frozenset({"limit", "inclusive"}),
        adapter="program_machine",
        engine="program_machine",
        source="app.services.program_machine.loop_program",
        trace_kind="deterministic_program",
    ),
    "pseudocode.loops": _EngineSpec(
        "pseudocode.loops",
        "pseudo_nested",
        {"outer": 2, "inner": 3, "increment": 1},
        frozenset({"outer", "inner", "increment"}),
        adapter="learning_studio_domains",
        engine="learning_studio_domains",
        source="app.services.learning_studio.domains.model",
        trace_kind="deterministic_domain_model",
    ),
    "aptitude.percentages": _EngineSpec(
        "aptitude.percentages",
        "successive_percentage",
        {"base": 1000, "up": 20, "down": 20},
        frozenset({"base", "up", "down"}),
        adapter="percentage_engine",
        engine="percentage_engine",
        source="app.services.percentage_engine.trace",
        trace_kind="deterministic_percentage",
    ),
    "aptitude.ratio": _EngineSpec(
        "aptitude.ratio",
        "ratio",
        {"first_ratio": 3, "second_ratio": 2, "value_per_part": 24},
        frozenset({"first_ratio", "second_ratio", "value_per_part"}),
        adapter="learning_studio_domains",
        engine="learning_studio_domains",
        source="app.services.learning_studio.domains.model",
        trace_kind="deterministic_domain_model",
    ),
    # These adapters expose the ordered frames already produced by the
    # learning-studio models.  They do not recreate the algorithms here.
    "dsa.dp.fibonacci": _model_spec(
        "dsa.dp.fibonacci", "dsa_fibonacci", {"n": 8}, (("n", 0, 12),),
        adapter="learning_studio_domains", engine="learning_studio_domains",
        source="app.services.learning_studio.domains.model",
        trace_kind="deterministic_dynamic_programming",
    ),
    "dsa.dp.grid_paths": _model_spec(
        "dsa.dp.grid_paths", "dsa_grid_paths", {"right": 3, "down": 2},
        (("right", 1, 8), ("down", 1, 8)), adapter="learning_studio_domains",
        engine="learning_studio_domains", source="app.services.learning_studio.domains.model",
        trace_kind="deterministic_dynamic_programming",
    ),
    "dsa.dp.stairs": _model_spec(
        "dsa.dp.stairs", "dsa_stairs", {"stairs": 5}, (("stairs", 1, 12),),
        adapter="learning_studio_domains", engine="learning_studio_domains",
        source="app.services.learning_studio.domains.model",
        trace_kind="deterministic_dynamic_programming",
    ),
    "dsa.dp.knapsack": _model_spec(
        "dsa.dp.knapsack", "dsa_knapsack",
        {"weight_a": 3, "value_a": 7, "weight_b": 4, "value_b": 9, "capacity": 5},
        (("weight_a", 1, 10), ("value_a", 1, 10), ("weight_b", 1, 10),
         ("value_b", 1, 10), ("capacity", 1, 10)),
        adapter="learning_studio_domains", engine="learning_studio_domains",
        source="app.services.learning_studio.domains.model",
        trace_kind="deterministic_dynamic_programming",
    ),
    "dsa.trees.level_count": _model_spec(
        "dsa.trees.level_count", "dsa_tree_nodes", {"levels": 4}, (("levels", 1, 8),),
        adapter="learning_studio_domains", engine="learning_studio_domains",
        source="app.services.learning_studio.domains.model",
        trace_kind="deterministic_tree_state",
    ),
    "dsa.trees.edge_invariant": _model_spec(
        "dsa.trees.edge_invariant", "dsa_tree_edges", {"nodes": 8}, (("nodes", 1, 100),),
        adapter="learning_studio_domains", engine="learning_studio_domains",
        source="app.services.learning_studio.domains.model",
        trace_kind="deterministic_tree_state",
    ),
    "dsa.graphs.complete_edges": _model_spec(
        "dsa.graphs.complete_edges", "dsa_complete_edges", {"vertices": 5}, (("vertices", 1, 30),),
        adapter="learning_studio_domains", engine="learning_studio_domains",
        source="app.services.learning_studio.domains.model",
        trace_kind="deterministic_graph_state",
    ),
    "dsa.graphs.bfs": _EngineSpec(
        "dsa.graphs.bfs", "bfs", {"graph": {"A": ["B", "C"], "B": ["D"], "C": [], "D": []}, "start": "A"},
        frozenset({"graph", "start"}), adapter="domain_bfs", engine="domain_laboratories",
        source="app.services.domain_laboratories.bfs_frames", trace_kind="deterministic_graph_traversal",
    ),
    "dsa.graphs.mst": _model_spec(
        "dsa.graphs.mst", "deep_mst",
        {"weight_01": 1, "weight_02": 5, "weight_12": 2, "weight_13": 4, "weight_23": 3},
        (("weight_01", 1, 20), ("weight_02", 1, 20), ("weight_12", 1, 20),
         ("weight_13", 1, 20), ("weight_23", 1, 20)),
        adapter="learning_studio_deep", engine="learning_studio_deep_experiments",
        source="app.services.learning_studio.deep_experiments.model", trace_kind="deterministic_graph_traversal",
    ),
    "dsa.dp.lcs": _model_spec(
        "dsa.dp.lcs", "deep_lcs", {"first": 123, "second": 132}, (("first", 100, 999), ("second", 100, 999)),
        adapter="learning_studio_deep", engine="learning_studio_deep_experiments",
        source="app.services.learning_studio.deep_experiments.model", trace_kind="deterministic_dynamic_programming",
    ),
    "dsa.dp.edit_distance": _model_spec(
        "dsa.dp.edit_distance", "deep_edit", {"first": 123, "second": 312}, (("first", 100, 999), ("second", 100, 999)),
        adapter="learning_studio_deep", engine="learning_studio_deep_experiments",
        source="app.services.learning_studio.deep_experiments.model", trace_kind="deterministic_dynamic_programming",
    ),
    "dsa.trees.trie": _model_spec(
        "dsa.trees.trie", "deep_trie", {"word_a": 123, "word_b": 124, "word_c": 231, "prefix": 1},
        (("word_a", 100, 999), ("word_b", 100, 999), ("word_c", 100, 999), ("prefix", 1, 9)),
        adapter="learning_studio_deep", engine="learning_studio_deep_experiments",
        source="app.services.learning_studio.deep_experiments.model", trace_kind="deterministic_tree_state",
    ),
    "dsa.trees.fenwick": _model_spec(
        "dsa.trees.fenwick", "deep_range",
        {"a1": 2, "a2": 4, "a3": 6, "a4": 8, "left": 2, "right": 4},
        (("a1", -5, 20), ("a2", -5, 20), ("a3", -5, 20), ("a4", -5, 20),
         ("left", 1, 2), ("right", 3, 4)),
        adapter="learning_studio_deep", engine="learning_studio_deep_experiments",
        source="app.services.learning_studio.deep_experiments.model", trace_kind="deterministic_tree_state",
    ),
    "dsa.recursion.permutations": _model_spec(
        "dsa.recursion.permutations", "deep_permutations", {"symbols": 4, "length": 2},
        (("symbols", 2, 4), ("length", 1, 2)), adapter="learning_studio_deep",
        engine="learning_studio_deep_experiments", source="app.services.learning_studio.deep_experiments.model",
        trace_kind="deterministic_recursion",
    ),
    "sql.select.filter": _model_spec(
        "sql.select.filter", "sql_filter", {"minimum_salary": 4, "department": 1, "salary_offset": 0},
        (("minimum_salary", 1, 10), ("department", 1, 2), ("salary_offset", 0, 5)),
        adapter="learning_studio_domains", engine="learning_studio_domains",
        source="app.services.learning_studio.domains.model", trace_kind="deterministic_sql_query",
    ),
    "sql.joins.inner_or_left": _model_spec(
        "sql.joins.inner_or_left", "sql_join", {"orders_a": 2, "orders_b": 1, "left_join": 1},
        (("orders_a", 0, 5), ("orders_b", 0, 5), ("left_join", 0, 1)),
        adapter="learning_studio_domains", engine="learning_studio_domains",
        source="app.services.learning_studio.domains.model", trace_kind="deterministic_sql_query",
    ),
    "sql.group_by.having": _model_spec(
        "sql.group_by.having", "sql_group", {"minimum_total": 5, "quantity_a": 3, "quantity_b": 2},
        (("minimum_total", 1, 20), ("quantity_a", 1, 10), ("quantity_b", 1, 10)),
        adapter="learning_studio_domains", engine="learning_studio_domains",
        source="app.services.learning_studio.domains.model", trace_kind="deterministic_sql_query",
    ),
    "sql.null.count": _model_spec(
        "sql.null.count", "sql_null", {"known_values": 2, "null_values": 3, "count_non_null": 1},
        (("known_values", 1, 5), ("null_values", 1, 5), ("count_non_null", 0, 1)),
        adapter="learning_studio_domains", engine="learning_studio_domains",
        source="app.services.learning_studio.domains.model", trace_kind="deterministic_sql_query",
    ),
    "sql.select.distinct": _model_spec(
        "sql.select.distinct", "sql_distinct", {"a": 1, "b": 2, "c": 1, "d": 3},
        (("a", 0, 4), ("b", 0, 4), ("c", 0, 4), ("d", 0, 4)),
        adapter="learning_studio_domains", engine="learning_studio_domains",
        source="app.services.learning_studio.domains.model", trace_kind="deterministic_sql_query",
    ),
    "sql.joins.cross": _model_spec(
        "sql.joins.cross", "sql_cross", {"left_rows": 3, "right_rows": 4},
        (("left_rows", 1, 12), ("right_rows", 1, 12)), adapter="learning_studio_domains",
        engine="learning_studio_domains", source="app.services.learning_studio.domains.model",
        trace_kind="deterministic_sql_query",
    ),
    "sql.set.union_all": _model_spec(
        "sql.set.union_all", "sql_union_all", {"first_rows": 3, "second_rows": 4},
        (("first_rows", 1, 12), ("second_rows", 1, 12)), adapter="learning_studio_domains",
        engine="learning_studio_domains", source="app.services.learning_studio.domains.model",
        trace_kind="deterministic_sql_query",
    ),
    "sql.select.offset": _model_spec(
        "sql.select.offset", "sql_offset", {"rows": 8, "offset": 6, "limit": 5},
        (("rows", 1, 12), ("offset", 1, 12), ("limit", 1, 12)), adapter="learning_studio_domains",
        engine="learning_studio_domains", source="app.services.learning_studio.domains.model",
        trace_kind="deterministic_sql_query",
    ),
    "dbms.keys": _model_spec(
        "dbms.keys", "db_keys", {"first_id": 1, "second_id": 1, "first_term": 2, "second_term": 2},
        (("first_id", 1, 5), ("second_id", 1, 5), ("first_term", 1, 3), ("second_term", 1, 3)),
        adapter="learning_studio_domains", engine="learning_studio_domains",
        source="app.services.learning_studio.domains.model", trace_kind="deterministic_dbms_state",
    ),
    "dbms.relational.cartesian": _model_spec(
        "dbms.relational.cartesian", "db_cartesian", {"a_tuples": 2, "b_tuples": 5},
        (("a_tuples", 1, 12), ("b_tuples", 1, 12)), adapter="learning_studio_domains",
        engine="learning_studio_domains", source="app.services.learning_studio.domains.model",
        trace_kind="deterministic_dbms_state",
    ),
    "dbms.isolation.read_committed": _model_spec(
        "dbms.isolation.read_committed", "deep_isolation", {"committed": 30, "proposed": 80, "commits": 0},
        (("committed", 0, 100), ("proposed", 0, 100), ("commits", 0, 1)),
        adapter="learning_studio_deep", engine="learning_studio_deep_experiments",
        source="app.services.learning_studio.deep_experiments.model", trace_kind="deterministic_dbms_state",
    ),
    "os.scheduling.fcfs": _model_spec(
        "os.scheduling.fcfs", "os_fcfs", {"burst_1": 3, "burst_2": 5, "burst_3": 2},
        (("burst_1", 1, 10), ("burst_2", 1, 10), ("burst_3", 1, 10)), adapter="learning_studio_domains",
        engine="learning_studio_domains", source="app.services.learning_studio.domains.model",
        trace_kind="deterministic_os_schedule",
    ),
    "os.scheduling.round_robin": _model_spec(
        "os.scheduling.round_robin", "os_rr", {"burst_1": 3, "burst_2": 5, "burst_3": 2, "quantum": 2},
        (("burst_1", 1, 8), ("burst_2", 1, 8), ("burst_3", 1, 8), ("quantum", 1, 5)),
        adapter="learning_studio_domains", engine="learning_studio_domains",
        source="app.services.learning_studio.domains.model", trace_kind="deterministic_os_schedule",
    ),
    "os.memory.fifo": _model_spec(
        "os.memory.fifo", "os_fifo", {"frames": 2, "page_1": 1, "page_2": 2, "page_3": 3},
        (("frames", 1, 4), ("page_1", 1, 4), ("page_2", 1, 4), ("page_3", 1, 4)),
        adapter="learning_studio_domains", engine="learning_studio_domains",
        source="app.services.learning_studio.domains.model", trace_kind="deterministic_os_memory",
    ),
    "os.memory.page_offset": _model_spec(
        "os.memory.page_offset", "os_page_offset", {"address": 35, "page_size": 8},
        (("address", 0, 100), ("page_size", 4, 16)), adapter="learning_studio_domains",
        engine="learning_studio_domains", source="app.services.learning_studio.domains.model",
        trace_kind="deterministic_os_memory",
    ),
    "os.memory.page_number": _model_spec(
        "os.memory.page_number", "os_page_number", {"address": 35, "page_size": 8},
        (("address", 0, 100), ("page_size", 4, 16)), adapter="learning_studio_domains",
        engine="learning_studio_domains", source="app.services.learning_studio.domains.model",
        trace_kind="deterministic_os_memory",
    ),
    "os.scheduling.turnaround": _model_spec(
        "os.scheduling.turnaround", "os_turnaround", {"arrival": 3, "elapsed": 7},
        (("arrival", 0, 12), ("elapsed", 0, 12)), adapter="learning_studio_domains",
        engine="learning_studio_domains", source="app.services.learning_studio.domains.model",
        trace_kind="deterministic_os_schedule",
    ),
    "os.sync.semaphore": _model_spec(
        "os.sync.semaphore", "os_semaphore", {"initial": 2, "released": 3, "acquired": 4},
        (("initial", 1, 12), ("released", 1, 12), ("acquired", 1, 5)), adapter="learning_studio_domains",
        engine="learning_studio_domains", source="app.services.learning_studio.domains.model",
        trace_kind="deterministic_os_synchronization",
    ),
    "os.sync.race": _model_spec(
        "os.sync.race", "deep_race", {"initial": 0, "locked": 0, "increment_a": 1, "increment_b": 1},
        (("initial", 0, 20), ("locked", 0, 1), ("increment_a", 1, 5), ("increment_b", 1, 5)),
        adapter="learning_studio_deep", engine="learning_studio_deep_experiments",
        source="app.services.learning_studio.deep_experiments.model", trace_kind="deterministic_os_synchronization",
    ),
    "networking.subnetting": _model_spec(
        "networking.subnetting", "cn_subnet", {"prefix": 26}, (("prefix", 24, 30),),
        adapter="learning_studio_domains", engine="learning_studio_domains",
        source="app.services.learning_studio.domains.model", trace_kind="deterministic_network_state",
    ),
    "networking.latency": _model_spec(
        "networking.latency", "cn_latency", {"packet_kilobits": 10, "link_kilobits_per_ms": 3, "propagation_ms": 2},
        (("packet_kilobits", 1, 100), ("link_kilobits_per_ms", 1, 10), ("propagation_ms", 1, 20)),
        adapter="learning_studio_domains", engine="learning_studio_domains",
        source="app.services.learning_studio.domains.model", trace_kind="deterministic_network_state",
    ),
    "networking.bandwidth": _model_spec(
        "networking.bandwidth", "cn_bandwidth", {"megabits_per_second": 8}, (("megabits_per_second", 1, 100),),
        adapter="learning_studio_domains", engine="learning_studio_domains",
        source="app.services.learning_studio.domains.model", trace_kind="deterministic_network_state",
    ),
    "networking.packet_segmentation": _model_spec(
        "networking.packet_segmentation", "cn_packet_count", {"payload_bytes": 25, "max_payload": 8},
        (("payload_bytes", 1, 100), ("max_payload", 1, 12)), adapter="learning_studio_domains",
        engine="learning_studio_domains", source="app.services.learning_studio.domains.model",
        trace_kind="deterministic_network_state",
    ),
    "networking.stop_wait": _model_spec(
        "networking.stop_wait", "cn_stop_wait", {"transmit_ms": 3, "round_trip_ms": 7},
        (("transmit_ms", 1, 12), ("round_trip_ms", 1, 12)), adapter="learning_studio_domains",
        engine="learning_studio_domains", source="app.services.learning_studio.domains.model",
        trace_kind="deterministic_network_state",
    ),
    # Advanced learning-studio traces. These consume the same bounded input
    # contract as the lesson engines; the adapter only changes the response
    # envelope, never the computed frames.
    "dsa.recursion.call_stack": _model_spec(
        "dsa.recursion.call_stack", "recursion", {"array": [2, 1, 3]},
        (), adapter="learning_studio_advanced", engine="learning_studio_advanced",
        source="app.services.learning_studio.advanced.trace", trace_kind="deterministic_recursion",
    ),
    "dsa.recursion.subsets": _model_spec(
        "dsa.recursion.subsets", "subsets", {"array": [1, 2, 3]},
        (), adapter="learning_studio_advanced", engine="learning_studio_advanced",
        source="app.services.learning_studio.advanced.trace", trace_kind="deterministic_recursion",
    ),
    "dsa.dp.lis": _model_spec(
        "dsa.dp.lis", "lis", {"array": [3, 1, 2, 5, 4]},
        (), adapter="learning_studio_advanced", engine="learning_studio_advanced",
        source="app.services.learning_studio.advanced.trace", trace_kind="deterministic_dynamic_programming",
    ),
    "dsa.dp.coin_change": _EngineSpec(
        "dsa.dp.coin_change", "coin_change", {"array": [1, 3, 4], "amount": 6},
        frozenset({"array", "amount"}), adapter="learning_studio_advanced",
        engine="learning_studio_advanced", source="app.services.learning_studio.advanced.trace",
        trace_kind="deterministic_dynamic_programming", parameter_order=("array", "amount"),
        parameter_bounds=(("amount", 0, 50),), trace_parameter="amount",
    ),
    "dsa.graphs.dfs": _EngineSpec(
        "dsa.graphs.dfs", "dfs", {"graph": {"A": ["B", "C"], "B": ["D"], "C": [], "D": []}, "start": "A"},
        frozenset({"graph", "start"}), adapter="domain_dfs", engine="domain_laboratories",
        source="app.services.question_visualization.graph_dfs_frames", trace_kind="deterministic_graph_traversal",
    ),
    "dsa.graphs.dijkstra": _model_spec(
        "dsa.graphs.dijkstra", "dijkstra", {"array": [2, 7, 3, 4], "start": 0},
        (("start", 0, 5),), adapter="learning_studio_advanced", engine="learning_studio_advanced",
        source="app.services.learning_studio.advanced.trace", trace_kind="deterministic_graph_traversal",
        trace_parameter="start",
    ),
    "dsa.graphs.topological": _model_spec(
        "dsa.graphs.topological", "topological", {"array": [2, 7, 3, 4], "start": 0},
        (("start", 0, 5),), adapter="learning_studio_advanced", engine="learning_studio_advanced",
        source="app.services.learning_studio.advanced.trace", trace_kind="deterministic_graph_traversal",
        trace_parameter="start",
    ),
    "dsa.graphs.dsu": _EngineSpec(
        "dsa.graphs.dsu", "dsu", {"array": [2, 7, 3, 4], "edge_count": 4},
        frozenset({"array", "edge_count"}), adapter="learning_studio_advanced",
        engine="learning_studio_advanced", source="app.services.learning_studio.advanced.trace",
        trace_kind="deterministic_graph_traversal", parameter_bounds=(("edge_count", 0, 7),),
        trace_parameter="edge_count",
    ),
    "dsa.trees.bst_insert": _model_spec(
        "dsa.trees.bst_insert", "bst", {"array": [8, 3, 10, 1, 6]}, (),
        adapter="learning_studio_advanced", engine="learning_studio_advanced",
        source="app.services.learning_studio.advanced.trace", trace_kind="deterministic_tree_state",
    ),
    "dsa.trees.heap_insert": _model_spec(
        "dsa.trees.heap_insert", "heap", {"array": [7, 2, 5, 1]}, (),
        adapter="learning_studio_advanced", engine="learning_studio_advanced",
        source="app.services.learning_studio.advanced.trace", trace_kind="deterministic_tree_state",
    ),
    "dsa.trees.traversal": _EngineSpec(
        "dsa.trees.traversal", "tree_traversal",
        {"tree": {"value": 8, "left": {"value": 3, "left": None, "right": {"value": 6, "left": None, "right": None}},
                  "right": {"value": 10, "left": None, "right": None}}, "order": "inorder"},
        frozenset({"tree", "order"}), adapter="domain_tree_traversal", engine="question_visualization",
        source="app.services.question_visualization.tree_traversal_frames", trace_kind="deterministic_tree_traversal",
    ),
    "dsa.math.gcd": _model_spec(
        "dsa.math.gcd", "gcd", {"array": [48, 18]}, (),
        adapter="learning_studio_advanced", engine="learning_studio_advanced",
        source="app.services.learning_studio.advanced.trace", trace_kind="deterministic_math",
    ),
    "dsa.bit_manipulation": _model_spec(
        "dsa.bit_manipulation", "bits", {"array": [29]}, (),
        adapter="learning_studio_advanced", engine="learning_studio_advanced",
        source="app.services.learning_studio.advanced.trace", trace_kind="deterministic_bit_state",
    ),
    "dsa.linked_list.reverse": _model_spec(
        "dsa.linked_list.reverse", "linked_reverse", {"array": [10, 20, 30, 40]}, (),
        adapter="learning_studio_advanced", engine="learning_studio_advanced",
        source="app.services.learning_studio.advanced.trace", trace_kind="deterministic_link_state",
    ),
    "dsa.greedy.intervals": _model_spec(
        "dsa.greedy.intervals", "intervals", {"array": [2, 1, 4, 2, 3]}, (),
        adapter="learning_studio_advanced", engine="learning_studio_advanced",
        source="app.services.learning_studio.advanced.trace", trace_kind="deterministic_greedy_state",
    ),
    # Exact row-level joins and arrival-aware scheduling reuse the existing
    # bounded domain laboratories rather than synthesizing a SQL/scheduler UI.
    "sql.joins.row_match": _EngineSpec(
        "sql.joins.row_match", "row_match",
        {"left": [{"id": 1}, {"id": 2}], "right": [{"customer_id": 1}, {"customer_id": 3}],
         "left_key": "id", "right_key": "customer_id", "join_kind": "inner"},
        frozenset({"left", "right", "left_key", "right_key", "join_kind"}), adapter="domain_join",
        engine="domain_laboratories", source="app.services.domain_laboratories.join_frames",
        trace_kind="deterministic_sql_join",
    ),
    "os.scheduling.arrivals_round_robin": _EngineSpec(
        "os.scheduling.arrivals_round_robin", "round_robin_timeline",
        {"processes": [["P1", 0, 3], ["P2", 1, 4], ["P3", 2, 2]], "quantum": 2},
        frozenset({"processes", "quantum"}), adapter="domain_round_robin", engine="domain_laboratories",
        source="app.services.domain_laboratories.round_robin_frames", trace_kind="deterministic_os_schedule",
        parameter_bounds=(("quantum", 1, 100),),
    ),
    # The mathematical and reasoning models already live in the learning
    # studio. Register them here so recovered placement candidates can select
    # a real trace instead of falling back to an unsupported placeholder.
    "aptitude.average": _model_spec(
        "aptitude.average", "average", {"group_a": 2, "group_b": 3, "mean_a": 10, "mean_b": 20},
        (("group_a", 1, 10), ("group_b", 1, 10), ("mean_a", 1, 30), ("mean_b", 1, 30)),
        adapter="learning_studio_domains", engine="learning_studio_domains", source="app.services.learning_studio.domains.model",
        trace_kind="deterministic_math",
    ),
    "aptitude.profit_loss": _model_spec(
        "aptitude.profit_loss", "profit", {"base": 5, "rate": 20},
        (("base", 1, 20), ("rate", 1, 80)), adapter="learning_studio_domains", engine="learning_studio_domains",
        source="app.services.learning_studio.domains.model", trace_kind="deterministic_math",
    ),
    "aptitude.interest": _model_spec(
        "aptitude.interest", "interest", {"principal": 5, "rate": 10, "years": 2},
        (("principal", 1, 50), ("rate", 1, 20), ("years", 1, 8)), adapter="learning_studio_domains",
        engine="learning_studio_domains", source="app.services.learning_studio.domains.model", trace_kind="deterministic_math",
    ),
    "aptitude.compound_interest": _model_spec(
        "aptitude.compound_interest", "compound", {"principal": 5, "rate": 10, "years": 2},
        (("principal", 1, 20), ("rate", 1, 20), ("years", 1, 3)), adapter="learning_studio_domains",
        engine="learning_studio_domains", source="app.services.learning_studio.domains.model", trace_kind="deterministic_math",
    ),
    "aptitude.time_work": _model_spec(
        "aptitude.time_work", "work_rate", {"days_a": 4, "days_b": 6},
        (("days_a", 1, 20), ("days_b", 1, 20)), adapter="learning_studio_domains", engine="learning_studio_domains",
        source="app.services.learning_studio.domains.model", trace_kind="deterministic_math",
    ),
    "aptitude.speed_distance": _model_spec(
        "aptitude.speed_distance", "speed", {"speed_a": 40, "speed_b": 30, "hours": 2},
        (("speed_a", 1, 100), ("speed_b", 1, 100), ("hours", 1, 5)), adapter="learning_studio_domains",
        engine="learning_studio_domains", source="app.services.learning_studio.domains.model", trace_kind="deterministic_math",
    ),
    "aptitude.mixture": _model_spec(
        "aptitude.mixture", "mixture", {"litres_a": 2, "concentration_a": 10, "litres_b": 3, "concentration_b": 20},
        (("litres_a", 1, 20), ("concentration_a", 0, 100), ("litres_b", 1, 20), ("concentration_b", 0, 100)),
        adapter="learning_studio_domains", engine="learning_studio_domains", source="app.services.learning_studio.domains.model", trace_kind="deterministic_math",
    ),
    "aptitude.combinatorics": _model_spec(
        "aptitude.combinatorics", "combinations", {"objects": 6, "selection": 2},
        (("objects", 2, 12), ("selection", 0, 2)), adapter="learning_studio_domains", engine="learning_studio_domains",
        source="app.services.learning_studio.domains.model", trace_kind="deterministic_math",
    ),
    "aptitude.probability": _model_spec(
        "aptitude.probability", "probability", {"red": 3, "blue": 5},
        (("red", 1, 12), ("blue", 1, 12)), adapter="learning_studio_domains", engine="learning_studio_domains",
        source="app.services.learning_studio.domains.model", trace_kind="deterministic_math",
    ),
    "aptitude.data_interpretation": _model_spec(
        "aptitude.data_interpretation", "data_interpretation", {"january": 12, "february": 15, "march": 18},
        (("january", 1, 100), ("february", 1, 100), ("march", 1, 100)), adapter="learning_studio_domains",
        engine="learning_studio_domains", source="app.services.learning_studio.domains.model", trace_kind="deterministic_math",
    ),
    "reasoning.series": _model_spec(
        "reasoning.series", "number_series", {"first": 3, "difference": 4, "terms": 5},
        (("first", -20, 20), ("difference", -10, 10), ("terms", 3, 8)), adapter="learning_studio_domains",
        engine="learning_studio_domains", source="app.services.learning_studio.domains.model", trace_kind="deterministic_reasoning",
    ),
    "reasoning.direction_sense": _model_spec(
        "reasoning.direction_sense", "directions", {"east": 5, "north": 3, "west": 2},
        (("east", 1, 20), ("north", 1, 20), ("west", 1, 20)), adapter="learning_studio_domains",
        engine="learning_studio_domains", source="app.services.learning_studio.domains.model", trace_kind="deterministic_reasoning",
    ),
    "reasoning.ranking": _model_spec(
        "reasoning.ranking", "ranking", {"ahead": 4, "behind": 5},
        (("ahead", 0, 20), ("behind", 0, 20)), adapter="learning_studio_domains", engine="learning_studio_domains",
        source="app.services.learning_studio.domains.model", trace_kind="deterministic_reasoning",
    ),
    "reasoning.syllogisms": _model_spec(
        "reasoning.syllogisms", "syllogism", {"member_index": 1, "b_mask": 3, "c_mask": 5},
        (("member_index", 0, 2), ("b_mask", 0, 7), ("c_mask", 0, 7)), adapter="learning_studio_domains",
        engine="learning_studio_domains", source="app.services.learning_studio.domains.model", trace_kind="deterministic_reasoning",
    ),
    "ct.boolean_logic": _model_spec(
        "ct.boolean_logic", "boolean_logic", {"a": 1, "b": 0, "operator": 0},
        (("a", 0, 1), ("b", 0, 1), ("operator", 0, 2)), adapter="learning_studio_domains",
        engine="learning_studio_domains", source="app.services.learning_studio.domains.model", trace_kind="deterministic_reasoning",
    ),
    "pseudocode.conditions": _model_spec(
        "pseudocode.conditions", "pseudo_branch", {"x": 4, "threshold": 2, "adjustment": 3},
        (("x", -10, 10), ("threshold", -5, 5), ("adjustment", 1, 10)), adapter="learning_studio_domains",
        engine="learning_studio_domains", source="app.services.learning_studio.domains.model", trace_kind="deterministic_reasoning",
    ),
    # Expansion models provide additional bounded coverage without a second
    # math/reasoning implementation.
    "aptitude.number_system.hcf": _model_spec(
        "aptitude.number_system.hcf", "apt_hcf", {"a": 8, "b": 12}, (("a", 1, 12), ("b", 1, 12)),
        adapter="learning_studio_domains", engine="learning_studio_domains", source="app.services.learning_studio.domains.model", trace_kind="deterministic_math",
    ),
    "aptitude.number_system.lcm": _model_spec(
        "aptitude.number_system.lcm", "apt_lcm", {"a": 8, "b": 12}, (("a", 1, 12), ("b", 1, 12)),
        adapter="learning_studio_domains", engine="learning_studio_domains", source="app.services.learning_studio.domains.model", trace_kind="deterministic_math",
    ),
    "aptitude.percent_of": _model_spec(
        "aptitude.percent_of", "percent_of", {"base": 600, "percent": 50},
        (("base", 1, 1_000_000), ("percent", 0, 100)), adapter="question_math",
        engine="question_visualization", source="app.services.question_visualization._question_math_frames",
        trace_kind="deterministic_math",
    ),
    "aptitude.percent_change": _model_spec(
        "aptitude.percent_change", "percent_change", {"original": 100, "final": 110},
        (("original", 1, 1_000_000), ("final", 1, 1_000_000)), adapter="question_math",
        engine="question_visualization", source="app.services.question_visualization._question_math_frames",
        trace_kind="deterministic_math",
    ),
    "aptitude.profit_loss_amount": _model_spec(
        "aptitude.profit_loss_amount", "profit_amount", {"base": 300, "rate": 20},
        (("base", 1, 1_000_000), ("rate", 1, 100)), adapter="question_math",
        engine="question_visualization", source="app.services.question_visualization._question_math_frames",
        trace_kind="deterministic_math",
    ),
    "dsa.bitwise_xor": _model_spec(
        "dsa.bitwise_xor", "bitwise_xor", {"left": 3, "right": 24},
        (("left", 0, 1_000_000), ("right", 0, 1_000_000)), adapter="question_math",
        engine="question_visualization", source="app.services.question_visualization._question_math_frames",
        trace_kind="deterministic_bit_state",
    ),
    "dsa.power_of_two": _model_spec(
        "dsa.power_of_two", "power_of_two", {"n": 16},
        (("n", 0, 1_000_000),), adapter="question_math",
        engine="question_visualization", source="app.services.question_visualization._question_math_frames",
        trace_kind="deterministic_bit_state",
    ),
    "dsa.primality": _model_spec(
        "dsa.primality", "primality", {"n": 29},
        (("n", 0, 1_000_000),), adapter="question_math",
        engine="question_visualization", source="app.services.question_visualization._question_math_frames",
        trace_kind="deterministic_number_theory",
    ),
    "dsa.number_palindrome": _model_spec(
        "dsa.number_palindrome", "number_palindrome", {"n": 1221},
        (("n", 0, 1_000_000),), adapter="question_math",
        engine="question_visualization", source="app.services.question_visualization._question_math_frames",
        trace_kind="deterministic_number_theory",
    ),
    "dsa.linear_search": _model_spec(
        "dsa.linear_search", "linear_search", {"array": [2, 9, 7, 1], "target": 7},
        (), adapter="question_math",
        engine="question_visualization", source="app.services.question_visualization._question_math_frames",
        trace_kind="deterministic_search",
    ),
    "aptitude.ratio_larger_share": _model_spec(
        "aptitude.ratio_larger_share", "ratio_larger_share", {"first_ratio": 3, "second_ratio": 5, "total": 400},
        (("first_ratio", 1, 100), ("second_ratio", 1, 100), ("total", 1, 1_000_000)), adapter="question_math",
        engine="question_visualization", source="app.services.question_visualization._question_math_frames",
        trace_kind="deterministic_math",
    ),
    "aptitude.average_of": _model_spec(
        "aptitude.average_of", "average_of", {"array": [10, 14, 18]}, (), adapter="question_math",
        engine="question_visualization", source="app.services.question_visualization._question_math_frames",
        trace_kind="deterministic_math",
    ),
    "aptitude.distance": _model_spec(
        "aptitude.distance", "distance", {"speed": 120, "hours": 5},
        (("speed", 0, 1_000), ("hours", 0, 100)), adapter="question_math",
        engine="question_visualization", source="app.services.question_visualization._question_math_frames",
        trace_kind="deterministic_math",
    ),
    "reasoning.geometric": _model_spec(
        "reasoning.geometric", "reason_geometric", {"first": 2, "multiplier": 3, "term": 4},
        (("first", 1, 5), ("multiplier", 2, 4), ("term", 1, 6)), adapter="learning_studio_domains",
        engine="learning_studio_domains", source="app.services.learning_studio.domains.model", trace_kind="deterministic_reasoning",
    ),
    "reasoning.calendar": _model_spec(
        "reasoning.calendar", "reason_calendar", {"weekday": 4, "days": 10}, (("weekday", 0, 6), ("days", 0, 100)),
        adapter="learning_studio_domains", engine="learning_studio_domains", source="app.services.learning_studio.domains.model", trace_kind="deterministic_reasoning",
    ),
    "reasoning.manhattan": _model_spec(
        "reasoning.manhattan", "reason_manhattan", {"horizontal": -3, "vertical": 4},
        (("horizontal", -12, 12), ("vertical", -12, 12)), adapter="learning_studio_domains", engine="learning_studio_domains",
        source="app.services.learning_studio.domains.model", trace_kind="deterministic_reasoning",
    ),
}

# Additional canonical bindings for models that already exist in the learning
# studio.  These are registrations only: execution still goes through the
# existing domain model and its ordered frames in ``_trace_for``.
_ENGINES.update({
    "dsa.bitmask": _model_spec(
        "dsa.bitmask", "dsa_bitmask", {"mask": 5, "bit_index": 2},
        (("mask", 0, 63), ("bit_index", 0, 5)), adapter="learning_studio_domains",
        engine="learning_studio_domains", source="app.services.learning_studio.domains.model",
        trace_kind="deterministic_bit_state",
    ),
    "dsa.frequency": _model_spec(
        "dsa.frequency", "dsa_frequency", {"a": 1, "b": 2, "c": 1, "d": 3},
        (("a", 0, 3), ("b", 0, 3), ("c", 0, 3), ("d", 0, 3)),
        adapter="learning_studio_domains", engine="learning_studio_domains",
        source="app.services.learning_studio.domains.model", trace_kind="deterministic_hash_state",
    ),
    "dsa.distinct": _model_spec(
        "dsa.distinct", "dsa_distinct", {"a": 1, "b": 2, "c": 1, "d": 3},
        (("a", 0, 5), ("b", 0, 5), ("c", 0, 5), ("d", 0, 5)),
        adapter="learning_studio_domains", engine="learning_studio_domains",
        source="app.services.learning_studio.domains.model", trace_kind="deterministic_hash_state",
    ),
    "aptitude.discount": _model_spec(
        "aptitude.discount", "apt_discount", {"base": 5, "rate": 20},
        (("base", 1, 12), ("rate", 1, 80)), adapter="learning_studio_domains",
        engine="learning_studio_domains", source="app.services.learning_studio.domains.model",
        trace_kind="deterministic_math",
    ),
    "aptitude.reverse_percent": _model_spec(
        "aptitude.reverse_percent", "apt_reverse_percent", {"original": 5, "increase": 20},
        (("original", 1, 12), ("increase", 1, 80)), adapter="learning_studio_domains",
        engine="learning_studio_domains", source="app.services.learning_studio.domains.model",
        trace_kind="deterministic_math",
    ),
    "aptitude.remainder": _model_spec(
        "aptitude.remainder", "apt_remainder", {"dividend": 29, "divisor": 6},
        (("dividend", 1, 100), ("divisor", 1, 12)), adapter="learning_studio_domains",
        engine="learning_studio_domains", source="app.services.learning_studio.domains.model",
        trace_kind="deterministic_math",
    ),
    "aptitude.divisibility": _model_spec(
        "aptitude.divisibility", "apt_divisibility", {"hundreds": 1, "tens": 2, "ones": 6},
        (("hundreds", 0, 9), ("tens", 0, 9), ("ones", 0, 9)), adapter="learning_studio_domains",
        engine="learning_studio_domains", source="app.services.learning_studio.domains.model",
        trace_kind="deterministic_math",
    ),
    "aptitude.partnership": _model_spec(
        "aptitude.partnership", "apt_partnership",
        {"capital_a": 3, "months_a": 4, "capital_b": 2, "months_b": 6},
        (("capital_a", 1, 12), ("months_a", 1, 12), ("capital_b", 1, 12), ("months_b", 1, 12)),
        adapter="learning_studio_domains", engine="learning_studio_domains",
        source="app.services.learning_studio.domains.model", trace_kind="deterministic_math",
    ),
    "aptitude.combinations_ordered": _model_spec(
        "aptitude.combinations_ordered", "apt_permutation", {"objects": 5, "slots": 2},
        (("objects", 3, 10), ("slots", 1, 3)), adapter="learning_studio_domains",
        engine="learning_studio_domains", source="app.services.learning_studio.domains.model",
        trace_kind="deterministic_math",
    ),
    "aptitude.arithmetic_progression": _model_spec(
        "aptitude.arithmetic_progression", "apt_ap_sum", {"first": 2, "difference": 3, "terms": 4},
        (("first", 1, 12), ("difference", 1, 12), ("terms", 1, 12)),
        adapter="learning_studio_domains", engine="learning_studio_domains",
        source="app.services.learning_studio.domains.model", trace_kind="deterministic_math",
    ),
    "reasoning.clock": _model_spec(
        "reasoning.clock", "reason_clock", {"hour": 3}, (("hour", 0, 11),),
        adapter="learning_studio_domains", engine="learning_studio_domains",
        source="app.services.learning_studio.domains.model", trace_kind="deterministic_reasoning",
    ),
    "reasoning.set_union": _model_spec(
        "reasoning.set_union", "reason_set_union", {"only_a": 4, "only_b": 3, "both": 2},
        (("only_a", 1, 12), ("only_b", 1, 12), ("both", 1, 12)),
        adapter="learning_studio_domains", engine="learning_studio_domains",
        source="app.services.learning_studio.domains.model", trace_kind="deterministic_reasoning",
    ),
    "reasoning.code_shift": _model_spec(
        "reasoning.code_shift", "reason_code_shift", {"letter": 0, "shift": 3},
        (("letter", 0, 25), ("shift", 1, 25)), adapter="learning_studio_domains",
        engine="learning_studio_domains", source="app.services.learning_studio.domains.model",
        trace_kind="deterministic_reasoning",
    ),
    "reasoning.seating": _model_spec(
        "reasoning.seating", "reason_seating", {"left": 2, "gap": 3},
        (("left", 1, 12), ("gap", 1, 12)), adapter="learning_studio_domains",
        engine="learning_studio_domains", source="app.services.learning_studio.domains.model",
        trace_kind="deterministic_reasoning",
    ),
})

# Placement concepts that already have bounded learning-studio models but were
# missing a question-visualization registration. These stay on the canonical
# domain adapter; the registry only supplies the DTO contract and aliases.
_ENGINES.update({
    # Power-cycle questions reuse the bounded modular-exponentiation model.
    # Modulus 10 is the usual last-digit cycle, while retaining an explicit
    # modulus keeps the trace useful for other safely bounded residue cycles.
    "aptitude.power_cycle": _model_spec(
        "aptitude.power_cycle", "deep_modpow", {"base": 2, "exponent": 5, "modulus": 10},
        (("base", 1, 20), ("exponent", 0, 12), ("modulus", 2, 20)),
        adapter="learning_studio_deep", engine="learning_studio_deep_experiments",
        source="app.services.learning_studio.deep_experiments.model",
        trace_kind="deterministic_power_cycle",
    ),
    "dsa.trees.heap_parent": _model_spec(
        "dsa.trees.heap_parent", "dsa_heap_parent", {"child_index": 8},
        (("child_index", 1, 31),), adapter="learning_studio_domains",
        engine="learning_studio_domains", source="app.services.learning_studio.domains.model",
        trace_kind="deterministic_tree_state",
    ),
    "dsa.dp.inversions": _model_spec(
        "dsa.dp.inversions", "dsa_inversions", {"a": 2, "b": 1, "c": 3, "d": 1},
        (("a", 0, 3), ("b", 0, 3), ("c", 0, 3), ("d", 0, 3)),
        adapter="learning_studio_domains", engine="learning_studio_domains",
        source="app.services.learning_studio.domains.model",
        trace_kind="deterministic_dynamic_programming",
    ),
    "aptitude.probability.dice_sum": _model_spec(
        "aptitude.probability.dice_sum", "apt_dice", {"target": 7},
        (("target", 2, 12),), adapter="learning_studio_domains",
        engine="learning_studio_domains", source="app.services.learning_studio.domains.model",
        trace_kind="deterministic_probability",
    ),
    # Window traces execute a fixed, read-only SQLite query through the
    # existing SQL engine. Rows are the only runtime state.
    "sql.window.row_number": _EngineSpec(
        "sql.window.row_number", "sql_window_row_number",
        {"rows": [
            {"partition": "A", "order": 2, "value": 20},
            {"partition": "A", "order": 1, "value": 10},
            {"partition": "B", "order": 1, "value": 7},
        ]},
        frozenset({"rows"}), adapter="sql_window", engine="sql_engine",
        source="app.services.sql_engine.SQLEngine", trace_kind="deterministic_sql_window",
    ),
    "sql.window.rank": _EngineSpec(
        "sql.window.rank", "sql_window_rank",
        {"rows": [
            {"partition": "A", "order": 10, "value": 20},
            {"partition": "A", "order": 10, "value": 18},
            {"partition": "A", "order": 8, "value": 12},
        ]},
        frozenset({"rows"}), adapter="sql_window", engine="sql_engine",
        source="app.services.sql_engine.SQLEngine", trace_kind="deterministic_sql_window",
    ),
    "sql.window.running_sum": _EngineSpec(
        "sql.window.running_sum", "sql_window_running_sum",
        {"rows": [
            {"partition": "A", "order": 1, "value": 10},
            {"partition": "A", "order": 2, "value": 20},
            {"partition": "B", "order": 1, "value": 7},
        ]},
        frozenset({"rows"}), adapter="sql_window", engine="sql_engine",
        source="app.services.sql_engine.SQLEngine", trace_kind="deterministic_sql_window",
    ),
})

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
    "sorting.bubble": "dsa.bubble_sort",
    "dsa.sorting.bubble": "dsa.bubble_sort",
    "dsa.prefix_sum": "dsa.prefix_sum",
    "prefix_sum": "dsa.prefix_sum",
    "dsa.arrays.prefix_sum": "dsa.prefix_sum",
    "dsa.hashing": "dsa.hashing",
    "hash_pair": "dsa.hashing",
    "dsa.hash_pair": "dsa.hashing",
    "dsa.monotonic_stack": "dsa.monotonic_stack",
    "next_greater": "dsa.monotonic_stack",
    "dsa.next_greater": "dsa.monotonic_stack",
    "dsa.kadane": "dsa.kadane",
    "kadane": "dsa.kadane",
    "maximum_subarray": "dsa.kadane",
    "dsa.selection_sort": "dsa.selection_sort",
    "selection_sort": "dsa.selection_sort",
    "sorting.selection": "dsa.selection_sort",
    "dsa.sorting.selection": "dsa.selection_sort",
    "dsa.merge_sort": "dsa.merge_sort",
    "merge_sort": "dsa.merge_sort",
    "sorting.merge": "dsa.merge_sort",
    "dsa.sorting.merge": "dsa.merge_sort",
    "dsa.quick_sort": "dsa.quick_sort",
    "quick_sort": "dsa.quick_sort",
    "sorting.quick": "dsa.quick_sort",
    "dsa.sorting.quick": "dsa.quick_sort",
    "ct.iteration": "ct.iteration",
    "loop_state": "ct.iteration",
    "loop_trace": "ct.iteration",
    "iteration_trace": "ct.iteration",
    "programming.loops": "programming.loops",
    "programming_state_v1": "programming.loops",
    "loop_program": "programming.loops",
    "pseudocode.tracing": "programming.loops",
    "pseudocode.trace": "programming.loops",
    "pseudocode.tracing.01": "programming.loops",
    "tracing": "programming.loops",
    "pseudocode.loops": "pseudocode.loops",
    "pseudo_nested": "pseudocode.loops",
    "pseudocode.nested": "pseudocode.loops",
    "pseudocode.nested.01": "pseudocode.loops",
    "nested_loops": "pseudocode.loops",
    "aptitude.percentages": "aptitude.percentages",
    "quant.percentages": "aptitude.percentages",
    "percentage": "aptitude.percentages",
    "percentages": "aptitude.percentages",
    "aptitude.percentage.fundamentals.01": "aptitude.percentages",
    "aptitude.percentage.successive.01": "aptitude.percentages",
    "aptitude.ratio": "aptitude.ratio",
    "aptitude.ratios": "aptitude.ratio",
    "quant.ratio_proportion": "aptitude.ratio",
    "ratio": "aptitude.ratio",
    "ratios": "aptitude.ratio",
    "aptitude.ratios.01": "aptitude.ratio",
}

_ALIASES.update({
    "interest": "aptitude.interest",
    "simple_interest": "aptitude.interest",
    "compound": "aptitude.compound_interest",
    "compound_interest": "aptitude.compound_interest",
    "percentages": "aptitude.percentages",
    "percentage": "aptitude.percentages",
    "ratio_proportion": "aptitude.ratio",
    "ratios": "aptitude.ratio",
    "combined_work": "aptitude.time_work",
    "time_work": "aptitude.time_work",
    "time_and_work": "aptitude.time_work",
    "speed_and_distance": "aptitude.speed_distance",
    "averages": "aptitude.average",
    "data_interpretation": "aptitude.data_interpretation",
    "number_system": "aptitude.number_system.hcf",
    "hcf": "aptitude.number_system.hcf",
    "lcm": "aptitude.number_system.lcm",
    "bit_manipulation": "dsa.bit_manipulation",
    "dsa.bit_manipulation": "dsa.bit_manipulation",
    "binary_search": "dsa.binary_search",
    "linked_list": "dsa.linked_list.reverse",
    "dsa.linked_list": "dsa.linked_list.reverse",
    "greedy": "dsa.greedy.intervals",
    "dsa.greedy": "dsa.greedy.intervals",
    "union_find": "dsa.graphs.dsu",
    "dsa.union_find": "dsa.graphs.dsu",
    "topological_sort": "dsa.graphs.topological",
    "dsa.topological_sort": "dsa.graphs.topological",
    "dsa.fibonacci": "dsa.dp.fibonacci",
    "dsa.dp.fibonacci": "dsa.dp.fibonacci",
    "dsa.grid_paths": "dsa.dp.grid_paths",
    "dsa.dp.grid_paths": "dsa.dp.grid_paths",
    "dsa.stairs": "dsa.dp.stairs",
    "dsa.dp.stairs": "dsa.dp.stairs",
    "dsa.knapsack": "dsa.dp.knapsack",
    "dsa.dp.knapsack": "dsa.dp.knapsack",
    "dsa.tree_nodes": "dsa.trees.level_count",
    "dsa.trees.level_count": "dsa.trees.level_count",
    "dsa.tree_edges": "dsa.trees.edge_invariant",
    "dsa.trees.edge_invariant": "dsa.trees.edge_invariant",
    "dsa.complete_edges": "dsa.graphs.complete_edges",
    "dsa.graphs.complete_edges": "dsa.graphs.complete_edges",
    "dsa.bfs": "dsa.graphs.bfs",
    "dsa.graph.bfs": "dsa.graphs.bfs",
    "dsa.graphs.bfs": "dsa.graphs.bfs",
    "bfs": "dsa.graphs.bfs",
    "dsa.mst": "dsa.graphs.mst",
    "dsa.graphs.mst": "dsa.graphs.mst",
    "dsa.lcs": "dsa.dp.lcs",
    "dsa.dp.lcs": "dsa.dp.lcs",
    "dsa.edit_distance": "dsa.dp.edit_distance",
    "dsa.dp.edit_distance": "dsa.dp.edit_distance",
    "dsa.trie": "dsa.trees.trie",
    "dsa.trees.trie": "dsa.trees.trie",
    "dsa.fenwick": "dsa.trees.fenwick",
    "dsa.trees.fenwick": "dsa.trees.fenwick",
    "dsa.backtracking": "dsa.recursion.permutations",
    "dsa.recursion.permutations": "dsa.recursion.permutations",
    "sql.filter": "sql.select.filter",
    "sql.select.filter": "sql.select.filter",
    "sql.join": "sql.joins.inner_or_left",
    "sql.joins.inner_or_left": "sql.joins.inner_or_left",
    "sql.group_by": "sql.group_by.having",
    "sql.group_by.having": "sql.group_by.having",
    "sql.null": "sql.null.count",
    "sql.null.count": "sql.null.count",
    "sql.distinct": "sql.select.distinct",
    "sql.select.distinct": "sql.select.distinct",
    "sql.cross_join": "sql.joins.cross",
    "sql.joins.cross": "sql.joins.cross",
    "sql.union_all": "sql.set.union_all",
    "sql.set.union_all": "sql.set.union_all",
    "sql.offset": "sql.select.offset",
    "sql.select.offset": "sql.select.offset",
    "dbms.keys": "dbms.keys",
    "dbms.cartesian": "dbms.relational.cartesian",
    "dbms.relational.cartesian": "dbms.relational.cartesian",
    "dbms.isolation": "dbms.isolation.read_committed",
    "dbms.isolation.read_committed": "dbms.isolation.read_committed",
    "os.fcfs": "os.scheduling.fcfs",
    "os.scheduling.fcfs": "os.scheduling.fcfs",
    "os.round_robin": "os.scheduling.round_robin",
    "os.scheduling.round_robin": "os.scheduling.round_robin",
    "os.fifo": "os.memory.fifo",
    "os.memory.fifo": "os.memory.fifo",
    "os.page_offset": "os.memory.page_offset",
    "os.memory.page_offset": "os.memory.page_offset",
    "os.page_number": "os.memory.page_number",
    "os.memory.page_number": "os.memory.page_number",
    "os.turnaround": "os.scheduling.turnaround",
    "os.scheduling.turnaround": "os.scheduling.turnaround",
    "os.semaphore": "os.sync.semaphore",
    "os.sync.semaphore": "os.sync.semaphore",
    "os.race": "os.sync.race",
    "os.sync.race": "os.sync.race",
    "cn.subnet": "networking.subnetting",
    "networking.subnetting": "networking.subnetting",
    "cn.latency": "networking.latency",
    "networking.latency": "networking.latency",
    "cn.bandwidth": "networking.bandwidth",
    "networking.bandwidth": "networking.bandwidth",
    "cn.packet_count": "networking.packet_segmentation",
    "networking.packet_segmentation": "networking.packet_segmentation",
    "cn.stop_wait": "networking.stop_wait",
    "networking.stop_wait": "networking.stop_wait",
    "dsa.recursion.call_stack": "dsa.recursion.call_stack",
    "recursion.call_stack": "dsa.recursion.call_stack",
    "dsa.recursion.subsets": "dsa.recursion.subsets",
    "dsa.backtracking.subsets": "dsa.recursion.subsets",
    "dsa.dp.lis": "dsa.dp.lis",
    "dsa.dp.coin_change": "dsa.dp.coin_change",
    "dsa.graph.dfs": "dsa.graphs.dfs",
    "dsa.graphs.dfs": "dsa.graphs.dfs",
    "dfs": "dsa.graphs.dfs",
    "dsa.graph.dijkstra": "dsa.graphs.dijkstra",
    "dsa.graphs.dijkstra": "dsa.graphs.dijkstra",
    "dsa.graph.topological": "dsa.graphs.topological",
    "dsa.graphs.topological": "dsa.graphs.topological",
    "dsa.graph.dsu": "dsa.graphs.dsu",
    "dsa.graphs.dsu": "dsa.graphs.dsu",
    "dsa.tree.bst": "dsa.trees.bst_insert",
    "dsa.trees.bst": "dsa.trees.bst_insert",
    "dsa.trees.bst_insert": "dsa.trees.bst_insert",
    "dsa.trees.traversal": "dsa.trees.traversal",
    "dsa.tree.traverse": "dsa.trees.traversal",
    "dsa.heap": "dsa.trees.heap_insert",
    "dsa.trees.heap": "dsa.trees.heap_insert",
    "dsa.math.gcd": "dsa.math.gcd",
    "sql.joins.row_match": "sql.joins.row_match",
    "sql.join.rows": "sql.joins.row_match",
    "sql.equality_join": "sql.joins.row_match",
    "os.scheduling.arrivals_round_robin": "os.scheduling.arrivals_round_robin",
    "os.round_robin.arrivals": "os.scheduling.arrivals_round_robin",
    "aptitude.average": "aptitude.average",
    "aptitude.averages": "aptitude.average",
    "aptitude.profit_loss": "aptitude.profit_loss",
    "aptitude.interest": "aptitude.interest",
    "aptitude.compound_interest": "aptitude.compound_interest",
    "aptitude.time_work": "aptitude.time_work",
    "aptitude.speed_distance": "aptitude.speed_distance",
    "aptitude.mixture": "aptitude.mixture",
    "aptitude.combinatorics": "aptitude.combinatorics",
    "aptitude.probability": "aptitude.probability",
    "aptitude.data_interpretation": "aptitude.data_interpretation",
    "reasoning.series": "reasoning.series",
    "reasoning.number_series": "reasoning.series",
    "reasoning.direction_sense": "reasoning.direction_sense",
    "reasoning.directions": "reasoning.direction_sense",
    "reasoning.ranking": "reasoning.ranking",
    "reasoning.syllogisms": "reasoning.syllogisms",
    "reasoning.syllogism": "reasoning.syllogisms",
    "ct.boolean": "ct.boolean_logic",
    "ct.boolean_logic": "ct.boolean_logic",
    "pseudocode.conditions": "pseudocode.conditions",
    "aptitude.number_system.hcf": "aptitude.number_system.hcf",
    "aptitude.hcf": "aptitude.number_system.hcf",
    "aptitude.number_system.lcm": "aptitude.number_system.lcm",
    "aptitude.lcm": "aptitude.number_system.lcm",
    "reasoning.geometric": "reasoning.geometric",
    "reasoning.calendar": "reasoning.calendar",
    "reasoning.manhattan": "reasoning.manhattan",
    "percent_of": "aptitude.percent_of",
    "aptitude.percent_of": "aptitude.percent_of",
    "percent_change": "aptitude.percent_change",
    "aptitude.percent_change": "aptitude.percent_change",
    "aptitude.profit_loss_amount": "aptitude.profit_loss_amount",
    "profit_and_loss": "aptitude.profit_loss",
    "profit_&_loss": "aptitude.profit_loss",
    "profit_loss": "aptitude.profit_loss",
    "time_&_work": "aptitude.time_work",
    "hashing": "dsa.hashing",
    "hash_sets": "dsa.hashing",
    "bits": "dsa.bit_manipulation",
    "bit_tricks": "dsa.bit_manipulation",
    "bitwise_xor": "dsa.bitwise_xor",
    "dsa.bitwise_xor": "dsa.bitwise_xor",
    "power_of_two": "dsa.power_of_two",
    "dsa.power_of_two": "dsa.power_of_two",
    "primality": "dsa.primality",
    "dsa.primality": "dsa.primality",
    "number_palindrome": "dsa.number_palindrome",
    "palindrome_number": "dsa.number_palindrome",
    "dsa.number_palindrome": "dsa.number_palindrome",
    "linear_search": "dsa.linear_search",
    "dsa.linear_search": "dsa.linear_search",
    "ratio_larger_share": "aptitude.ratio_larger_share",
    "aptitude.ratio_larger_share": "aptitude.ratio_larger_share",
    "average_of": "aptitude.average_of",
    "aptitude.average_of": "aptitude.average_of",
    "distance": "aptitude.distance",
    "aptitude.distance": "aptitude.distance",
    "climbing_stairs": "dsa.dp.stairs",
    "coin_change": "dsa.dp.coin_change",
    "bitmask": "dsa.bitmask",
    "dsa.bitmask": "dsa.bitmask",
    "frequency": "dsa.frequency",
    "dsa.frequency": "dsa.frequency",
    "distinct": "dsa.distinct",
    "dsa.distinct": "dsa.distinct",
    "apt_discount": "aptitude.discount",
    "discount": "aptitude.discount",
    "aptitude.discount": "aptitude.discount",
    "reverse_percentage": "aptitude.reverse_percent",
    "aptitude.reverse_percent": "aptitude.reverse_percent",
    "remainder": "aptitude.remainder",
    "divisibility": "aptitude.divisibility",
    "partnership": "aptitude.partnership",
    "permutation": "aptitude.combinations_ordered",
    "arithmetic_progression": "aptitude.arithmetic_progression",
    "aptitude.ap_sum": "aptitude.arithmetic_progression",
    "clock": "reasoning.clock",
    "reasoning.clock": "reasoning.clock",
    "set_union": "reasoning.set_union",
    "reasoning.set_union": "reasoning.set_union",
    "alphabet_shift": "reasoning.code_shift",
    "reasoning.code_shift": "reasoning.code_shift",
    "seating": "reasoning.seating",
    "reasoning.seating": "reasoning.seating",
    "sql.distinct": "sql.select.distinct",
    "sql.group_by": "sql.group_by.having",
    "sql.group_by_having": "sql.group_by.having",
    "sql.inner_join": "sql.joins.row_match",
    "sql.left_join": "sql.joins.row_match",
    "sql.right_join": "sql.joins.row_match",
    "inner_join": "sql.joins.row_match",
    "left_join": "sql.joins.row_match",
    "right_join": "sql.joins.row_match",
    "sql.offset": "sql.select.offset",
    "sql.cross_join": "sql.joins.cross",
    "sql.union_all": "sql.set.union_all",
    "sql.transaction_isolation": "dbms.isolation.read_committed",
    "transaction_isolation": "dbms.isolation.read_committed",
    "os.fcfs": "os.scheduling.fcfs",
    "fcfs": "os.scheduling.fcfs",
    "round_robin": "os.scheduling.round_robin",
    "os.round_robin": "os.scheduling.round_robin",
    "page_number": "os.memory.page_number",
    "page_offset": "os.memory.page_offset",
    "subnetting": "networking.subnetting",
    "packet_segmentation": "networking.packet_segmentation",
    "bandwidth": "networking.bandwidth",
    "stop_wait": "networking.stop_wait",
})

_ALIASES.update({
    # Specialized placement story IDs can execute only when their visible
    # inputs are supplied; otherwise the binding layer remains fail-closed.
    "power_cycle": "aptitude.power_cycle",
    "aptitude.power_cycle": "aptitude.power_cycle",
    "aptitude.power_story": "aptitude.power_cycle",
    "aptitude.ratio_proportion": "aptitude.ratio",
    "aptitude.ratio_story": "aptitude.ratio",
    "aptitude.weighted_average": "aptitude.average",
    "aptitude.average_story": "aptitude.average",
    "aptitude.series_story": "reasoning.series",
    "reasoning.arithmetic_series": "reasoning.series",
    # These placement concepts already have executable canonical models.
    "os.scheduler_timeline": "os.scheduling.arrivals_round_robin",
    "dbms.transaction_timeline": "dbms.isolation.read_committed",
    # Placement naming variants for the already-backed DSA models.
    "tree_traversal": "dsa.trees.traversal",
    "binary_tree_traversal": "dsa.trees.traversal",
    "heap_parent": "dsa.trees.heap_parent",
    "dsa.heap_parent": "dsa.trees.heap_parent",
    "dsa.trees.heap_parent": "dsa.trees.heap_parent",
    "recursion": "dsa.recursion.call_stack",
    "recursive_execution": "dsa.recursion.call_stack",
    "dsa.recursive_execution": "dsa.recursion.call_stack",
    "dsa.inversions": "dsa.dp.inversions",
    "dsa.dp.inversions": "dsa.dp.inversions",
    # SQL aggregation is the same canonical domain model regardless of the
    # legacy skill/tag spelling; window functions retain a row-level trace.
    "sql.aggregation": "sql.group_by.having",
    "sql.group_by_aggregation": "sql.group_by.having",
    "aggregation": "sql.group_by.having",
    "sql.window": "sql.window.row_number",
    "sql.window_functions": "sql.window.row_number",
    "window_functions": "sql.window.row_number",
    "sql.window.row_number": "sql.window.row_number",
    "sql.window.rank": "sql.window.rank",
    "sql.window.running_sum": "sql.window.running_sum",
    # OS/CS and networking lesson IDs use these placement-facing names.
    "os.cpu_scheduling_fcfs": "os.scheduling.fcfs",
    "os.cpu_scheduling_round_robin": "os.scheduling.round_robin",
    "cpu_scheduling_fcfs": "os.scheduling.fcfs",
    "cpu_scheduling_round_robin": "os.scheduling.round_robin",
    "networking.ip_addressing": "networking.subnetting",
    "ip_addressing": "networking.subnetting",
    # Probability/reasoning aliases used by aptitude and logical-placement
    # banks, all backed by a specific deterministic model.
    "probability": "aptitude.probability",
    "aptitude.dice_probability": "aptitude.probability.dice_sum",
    "dice_probability": "aptitude.probability.dice_sum",
    "aptitude.probability.dice_sum": "aptitude.probability.dice_sum",
    "reasoning.ordering": "reasoning.ranking",
    "reasoning.clocks_calendars": "reasoning.calendar",
})

_ALIASES.update({
    # Concept-specific story IDs reuse only an existing deterministic engine.
    # The build boundary below requires every declared input for these IDs so
    # a story cannot silently execute against an engine default.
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
})

_INPUT_GROUNDED_STORY_ALIASES = frozenset(
    alias
    for alias in _ALIASES
    if alias.endswith("_story")
)

# Broad canonical topics are valid context only when paired with a supported
# pattern.  They must never select an engine by themselves.
_CONTEXT_TOPICS = frozenset({
    "dsa.arrays",
    "dsa.searching",
    "dsa.sorting",
    "dsa.sorting_basic",
    "aptitude",
    "quantitative_aptitude",
    "quant",
    "pseudocode",
    "programming",
    "coding",
    "ct",
    "dsa",
    "dsa.dp",
    "dsa.graph",
    "dsa.graphs",
    "dsa.recursion",
    "dsa.trees",
    "sql",
    "dbms",
    "os",
    "networking",
    "computer_networks",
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


def _validate_pattern_array(value: Any) -> list[int]:
    if not isinstance(value, list) or not 2 <= len(value) <= PATTERN_ARRAY_LENGTH:
        raise InvalidVisualizationInput(
            f"array must contain 2–{PATTERN_ARRAY_LENGTH} integers for this pattern engine."
        )
    return [
        _strict_int(item, "array values", minimum=PATTERN_MIN_VALUE, maximum=PATTERN_MAX_VALUE)
        for item in value
    ]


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


def _validate_adjacency_graph(value: Any) -> dict[str, list[str]]:
    if not isinstance(value, dict) or not 1 <= len(value) <= 32:
        raise InvalidVisualizationInput("graph must contain 1–32 adjacency-list nodes.")
    for node, neighbors in value.items():
        if (
            not isinstance(node, str)
            or not node
            or len(node) > 30
            or not isinstance(neighbors, list)
            or len(neighbors) > 32
            or any(not isinstance(neighbor, str) or neighbor not in value for neighbor in neighbors)
        ):
            raise InvalidVisualizationInput("graph must be a bounded adjacency list of known string nodes.")
    return deepcopy(value)


def _validate_tree_node(value: Any, *, depth: int = 0, counter: list[int] | None = None) -> dict[str, Any] | None:
    if value is None:
        return None
    if counter is None:
        counter = [0]
    if depth > 8 or not isinstance(value, dict) or set(value) != {"value", "left", "right"}:
        raise InvalidVisualizationInput("tree nodes must contain value, left and right within depth 8.")
    if type(value["value"]) is not int:
        raise InvalidVisualizationInput("tree node value must be an integer.")
    counter[0] += 1
    if counter[0] > 32:
        raise InvalidVisualizationInput("tree must contain at most 32 nodes.")
    return {
        "value": value["value"],
        "left": _validate_tree_node(value["left"], depth=depth + 1, counter=counter),
        "right": _validate_tree_node(value["right"], depth=depth + 1, counter=counter),
    }


def _validate_join_rows(value: Any, name: str) -> list[dict[str, Any]]:
    if not isinstance(value, list) or len(value) > 16:
        raise InvalidVisualizationInput(f"{name} must contain at most 16 rows.")
    rows: list[dict[str, Any]] = []
    for row in value:
        if not isinstance(row, dict) or any(type(v) not in (type(None), int, str) for v in row.values()):
            raise InvalidVisualizationInput(f"{name} rows must contain only integer, string or NULL values.")
        rows.append(deepcopy(row))
    return rows


def _validate_window_rows(value: Any) -> list[dict[str, Any]]:
    """Validate the small relation used by the SQL window adapter."""

    if not isinstance(value, list) or not 1 <= len(value) <= 32:
        raise InvalidVisualizationInput("rows must contain 1–32 window rows.")
    rows: list[dict[str, Any]] = []
    for row in value:
        if (
            not isinstance(row, dict)
            or set(row) != {"partition", "order", "value"}
            or not isinstance(row["partition"], str)
            or not row["partition"]
            or len(row["partition"]) > 30
            or type(row["order"]) is not int
            or type(row["value"]) is not int
        ):
            raise InvalidVisualizationInput(
                "each window row must be {partition: string, order: integer, value: integer}."
            )
        rows.append(row.copy())
    return rows


def _tree_traversal_frames(tree: dict[str, Any], order: str) -> list[dict[str, Any]]:
    """Trace each real recursive visit; no frame is authored independently of the tree."""

    frames: list[dict[str, Any]] = []
    visited: list[int] = []
    stack: list[int] = []

    def emit(event: str, node: int | None = None) -> None:
        frames.append({"event": event, "node": node, "stack": stack[:], "visited": visited[:]})

    emit("initialize")

    def walk(current: dict[str, Any] | None) -> None:
        if current is None:
            emit("return_null")
            return
        value = current["value"]
        stack.append(value)
        emit("enter", value)
        if order == "preorder":
            visited.append(value)
            emit("visit", value)
        walk(current["left"])
        if order == "inorder":
            visited.append(value)
            emit("visit", value)
        walk(current["right"])
        if order == "postorder":
            visited.append(value)
            emit("visit", value)
        stack.pop()
        emit("return", value)

    walk(tree)
    emit("complete")
    return frames


def _graph_dfs_frames(graph: dict[str, list[str]], start: str) -> list[dict[str, Any]]:
    """Depth-first trace over the supplied adjacency list in edge order."""

    frames: list[dict[str, Any]] = []
    visited: list[str] = []
    stack: list[str] = []

    def emit(event: str, node: str | None = None) -> None:
        frames.append({"event": event, "node": node, "stack": stack[:], "visited": visited[:]})

    emit("initialize", start)

    def visit(node: str) -> None:
        visited.append(node)
        stack.append(node)
        emit("enter", node)
        for neighbor in graph[node]:
            if neighbor in visited:
                emit("skip_visited", neighbor)
            else:
                emit("discover", neighbor)
                visit(neighbor)
        stack.pop()
        emit("return", node)

    visit(start)
    emit("complete")
    return frames


def _question_math_frames(algorithm: str, values: dict[str, Any]) -> list[dict[str, Any]]:
    """Trace exact arithmetic question variants with visible intermediate state."""

    if algorithm == "percent_of":
        base, percent = values["base"], values["percent"]
        product = base * percent
        return [
            {"event": "read_inputs", "message": f"Read base {base} and percentage {percent}%.", "rows": [["base", base], ["percent", percent]]},
            {"event": "multiply", "message": f"Multiply {base} × {percent} = {product}.", "rows": [["product", product]]},
            {"event": "divide", "message": f"Divide by 100: {product}/100 = {product / 100:g}.", "rows": [["answer", product / 100]]},
        ]
    if algorithm == "percent_change":
        original, final = values["original"], values["final"]
        change = final - original
        percent = change * 100 / original
        direction = "increase" if change >= 0 else "decrease"
        return [
            {"event": "read_inputs", "message": f"Compare the original value {original} with the final value {final}.", "rows": [["original", original], ["final", final]]},
            {"event": "difference", "message": f"Change = {final} − {original} = {change}.", "rows": [["change", change]]},
            {"event": "normalize", "message": f"Percentage {direction} = ({change} / {original}) × 100 = {percent:g}%.", "rows": [["percentage", percent]]},
        ]
    if algorithm == "profit_amount":
        base, rate = values["base"], values["rate"]
        profit = base * rate / 100
        selling = base + profit
        return [
            {"event": "read_inputs", "message": f"Use cost price {base} as the percentage base; profit rate is {rate}%.", "rows": [["cost_price", base], ["profit_percent", rate]]},
            {"event": "compute_profit", "message": f"Profit = {base} × {rate}/100 = {profit:g}.", "rows": [["profit", profit]]},
            {"event": "add_profit", "message": f"Selling price = {base} + {profit:g} = {selling:g}.", "rows": [["selling_price", selling]]},
        ]
    if algorithm == "bitwise_xor":
        left, right = values["left"], values["right"]
        result = left ^ right
        width = max(left.bit_length(), right.bit_length(), 1)
        return [
            {"event": "read_inputs", "message": f"Write the operands as {width}-bit binary values.", "rows": [["left", left], ["right", right], ["left_binary", format(left, f"0{width}b")], ["right_binary", format(right, f"0{width}b")]]},
            {"event": "xor_bits", "message": "XOR returns 1 only where the two bits differ.", "rows": [["result_binary", format(result, f"0{width}b")]]},
            {"event": "decode", "message": f"The binary result is {result} in decimal.", "rows": [["result", result]]},
        ]
    if algorithm == "power_of_two":
        value = values["n"]
        is_power = value > 0 and (value & (value - 1)) == 0
        return [
            {"event": "read_input", "message": f"Inspect {value} in binary: {value:b}.", "rows": [["n", value], ["binary", format(value, "b")]]},
            {"event": "clear_lowest_bit", "message": f"n & (n − 1) = {value & (value - 1)}; a power of two leaves zero.", "rows": [["n_minus_one", value - 1], ["and_result", value & (value - 1)]]},
            {"event": "classify", "message": f"{value} is {'a' if is_power else 'not a'} power of two.", "rows": [["is_power_of_two", is_power]]},
        ]
    if algorithm == "primality":
        value = values["n"]
        divisors: list[int] = []
        for divisor in range(2, int(value**0.5) + 1):
            divisors.append(divisor)
            if value % divisor == 0:
                return [
                    {"event": "read_input", "message": f"Check whether {value} has a divisor from 2 through √n.", "rows": [["n", value]]},
                    {"event": "test_divisor", "message": f"{value} % {divisor} = 0, so {divisor} is a factor.", "rows": [["divisor", divisor], ["remainder", 0]]},
                    {"event": "classify", "message": f"{value} is not prime.", "rows": [["is_prime", False]]},
                ]
        return [
            {"event": "read_input", "message": f"Check divisors from 2 through √{value}.", "rows": [["n", value], ["tested_divisors", divisors]]},
            {"event": "test_divisors", "message": "Every tested divisor leaves a non-zero remainder.", "rows": [["divisors_tested", divisors]]},
            {"event": "classify", "message": f"{value} is prime.", "rows": [["is_prime", value >= 2]]},
        ]
    if algorithm == "number_palindrome":
        value = values["n"]
        text = str(value)
        reverse = text[::-1]
        return [
            {"event": "read_input", "message": f"Read the digits of {value} from left to right.", "rows": [["digits", list(text)]]},
            {"event": "reverse", "message": f"Reverse the digits: {text} → {reverse}.", "rows": [["reversed", reverse]]},
            {"event": "classify", "message": f"The number {'is' if text == reverse else 'is not'} a palindrome.", "rows": [["is_palindrome", text == reverse]]},
        ]
    if algorithm == "linear_search":
        array, target = values["array"], values["target"]
        frames: list[dict[str, Any]] = []
        for index, value in enumerate(array):
            frames.append({"event": "compare", "message": f"Compare index {index}: {value} with target {target}.", "rows": [["index", index], ["value", value], ["target", target]]})
            if value == target:
                frames.append({"event": "found", "message": f"Target {target} found at index {index}.", "rows": [["index", index]]})
                return frames
        frames.append({"event": "not_found", "message": f"Target {target} is absent; return -1.", "rows": [["index", -1]]})
        return frames
    if algorithm == "ratio_larger_share":
        first, second, total = values["first_ratio"], values["second_ratio"], values["total"]
        parts = first + second
        if total % parts:
            raise ValueError("total must divide evenly into ratio parts")
        one_part = total // parts
        larger = max(first, second) * one_part
        return [
            {"event": "split_parts", "message": f"The ratio has {parts} total parts.", "rows": [["first", first], ["second", second], ["total_parts", parts]]},
            {"event": "value_per_part", "message": f"One part is {total}/{parts} = {one_part}.", "rows": [["value_per_part", one_part]]},
            {"event": "larger_share", "message": f"The larger share is {max(first, second)} × {one_part} = {larger}.", "rows": [["larger_share", larger]]},
        ]
    if algorithm == "average_of":
        array = values["array"]
        total = sum(array)
        average = total / len(array)
        return [
            {"event": "read_values", "message": "Read the visible values in order.", "rows": [[str(i), value] for i, value in enumerate(array, 1)]},
            {"event": "sum", "message": f"Add the values: {total}.", "rows": [["sum", total], ["count", len(array)]]},
            {"event": "divide", "message": f"Divide {total} by {len(array)}: {average:g}.", "rows": [["average", average]]},
        ]
    if algorithm == "distance":
        speed, hours = values["speed"], values["hours"]
        distance = speed * hours
        return [
            {"event": "read_inputs", "message": f"Read speed {speed} km/h for {hours} hours.", "rows": [["speed", speed], ["hours", hours]]},
            {"event": "multiply", "message": f"Distance = speed × time = {speed} × {hours} = {distance} km.", "rows": [["distance", distance]]},
        ]
    raise ValueError(f"Unknown question math algorithm: {algorithm}")


def _sql_window_frames(algorithm: str, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Run a fixed SQL window query and expose each computed row in order."""

    import sqlite3

    from app.services.sql_engine import SQLEngine

    connection = sqlite3.connect(":memory:")
    try:
        cursor = connection.cursor()
        cursor.execute(
            "CREATE TABLE window_rows ("
            "row_id INTEGER PRIMARY KEY, partition_key TEXT NOT NULL, "
            "sort_key INTEGER NOT NULL, value INTEGER NOT NULL)"
        )
        cursor.executemany(
            "INSERT INTO window_rows(row_id, partition_key, sort_key, value) VALUES (?, ?, ?, ?)",
            [(index, row["partition"], row["order"], row["value"]) for index, row in enumerate(rows)],
        )
        if algorithm == "sql_window_row_number":
            expression = "ROW_NUMBER() OVER (PARTITION BY partition_key ORDER BY sort_key, row_id)"
        elif algorithm == "sql_window_rank":
            expression = "RANK() OVER (PARTITION BY partition_key ORDER BY sort_key)"
        elif algorithm == "sql_window_running_sum":
            expression = (
                "SUM(value) OVER (PARTITION BY partition_key ORDER BY sort_key, row_id "
                "ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)"
            )
        else:
            raise ValueError(f"Unknown SQL window algorithm: {algorithm}")
        query = (
            "SELECT row_id, partition_key, sort_key, value, "
            f"{expression} AS window_value FROM window_rows "
            "ORDER BY partition_key, sort_key, row_id"
        )
        columns, result_rows, error = SQLEngine._execute_query(cursor, query)
        if error:
            raise ValueError(error)
        materialized = [dict(zip(columns, row)) for row in result_rows]
        frames: list[dict[str, Any]] = [{
            "event": "initialize",
            "message": "Execute the fixed window query after partitioning and ordering the visible rows.",
            "rows": [],
        }]
        for index, row in enumerate(materialized, start=1):
            frames.append({
                "event": "window_row",
                "message": (
                    f"Partition {row['partition_key']} row {row['row_id']} receives "
                    f"window value {row['window_value']}."
                ),
                "row": row,
                "rows": materialized[:index],
            })
        return frames
    finally:
        connection.close()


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

    if "array" in spec.allowed_inputs:
        values["array"] = (
            _validate_pattern_array(values.get("array"))
            if spec.adapter == "learning_studio_patterns"
            else _validate_array(values.get("array"))
        )
    if "target" in spec.allowed_inputs:
        values["target"] = _strict_int(values.get("target"), "target")
    if "k" in spec.allowed_inputs:
        values["k"] = _strict_int(values.get("k"), "k", minimum=1, maximum=MAX_ARRAY_LENGTH)
        if values["k"] > len(values["array"]):
            raise InvalidVisualizationInput("k cannot be greater than the array length.")
    if "left" in spec.allowed_inputs and "array" in spec.allowed_inputs:
        values["left"] = _strict_int(values.get("left"), "left", minimum=0, maximum=len(values["array"]) - 1)
    if "right" in spec.allowed_inputs and "array" in spec.allowed_inputs:
        values["right"] = _strict_int(values.get("right"), "right", minimum=0, maximum=len(values["array"]) - 1)
        if values["right"] < values.get("left", 0):
            raise InvalidVisualizationInput("right must be greater than or equal to left.")
    if "limit" in spec.allowed_inputs:
        values["limit"] = _strict_int(values.get("limit"), "limit", minimum=0, maximum=50)
    if "inclusive" in spec.allowed_inputs:
        if type(values.get("inclusive")) is not bool:
            raise InvalidVisualizationInput("inclusive must be a boolean.")
    if "base" in spec.allowed_inputs:
        values["base"] = _strict_int(values.get("base"), "base", minimum=1, maximum=1_000_000)
    for name, minimum, maximum in (("up", 0, 100), ("down", 0, 100)):
        if name in spec.allowed_inputs:
            values[name] = _strict_int(values.get(name), name, minimum=minimum, maximum=maximum)
    for name, minimum, maximum in (
        ("first_ratio", 1, 12),
        ("second_ratio", 1, 12),
        ("value_per_part", 1, 100),
        ("outer", 1, 8),
        ("inner", 1, 8),
        ("increment", 1, 5),
    ):
        if name in spec.allowed_inputs:
            values[name] = _strict_int(values.get(name), name, minimum=minimum, maximum=maximum)

    for name, minimum, maximum in spec.parameter_bounds:
        values[name] = _strict_int(values.get(name), name, minimum=minimum, maximum=maximum)

    if spec.adapter == "domain_bfs":
        graph = values.get("graph")
        start = values.get("start")
        if not isinstance(graph, dict) or not 1 <= len(graph) <= 32:
            raise InvalidVisualizationInput("graph must contain 1–32 adjacency-list nodes.")
        if not isinstance(start, str) or not start or start not in graph:
            raise InvalidVisualizationInput("start must name a node in graph.")
        for node, neighbors in graph.items():
            if (
                not isinstance(node, str)
                or not node
                or len(node) > 30
                or not isinstance(neighbors, list)
                or len(neighbors) > 32
                or any(not isinstance(neighbor, str) or neighbor not in graph for neighbor in neighbors)
            ):
                raise InvalidVisualizationInput("graph must be a bounded adjacency list of known string nodes.")

    if spec.adapter == "domain_dfs":
        values["graph"] = _validate_adjacency_graph(values.get("graph"))
        if not isinstance(values.get("start"), str) or values["start"] not in values["graph"]:
            raise InvalidVisualizationInput("start must name a node in graph.")

    if spec.adapter == "domain_tree_traversal":
        values["tree"] = _validate_tree_node(values.get("tree"))
        if values["tree"] is None:
            raise InvalidVisualizationInput("tree must have a root node.")
        if values.get("order") not in {"preorder", "inorder", "postorder"}:
            raise InvalidVisualizationInput("order must be preorder, inorder or postorder.")

    if spec.adapter == "domain_join":
        values["left"] = _validate_join_rows(values.get("left"), "left")
        values["right"] = _validate_join_rows(values.get("right"), "right")
        for name in ("left_key", "right_key"):
            if not isinstance(values.get(name), str) or not values[name].strip() or len(values[name]) > 40:
                raise InvalidVisualizationInput(f"{name} must be a non-empty column name.")
        if values.get("join_kind") not in {"inner", "left"}:
            raise InvalidVisualizationInput("join_kind must be inner or left.")
        if any(values["left_key"] not in row for row in values["left"]):
            raise InvalidVisualizationInput("left_key must exist in every left row.")
        if any(values["right_key"] not in row for row in values["right"]):
            raise InvalidVisualizationInput("right_key must exist in every right row.")

    if spec.adapter == "domain_round_robin":
        processes = values.get("processes")
        if not isinstance(processes, list) or not 1 <= len(processes) <= 20:
            raise InvalidVisualizationInput("processes must contain 1–20 process rows.")
        normalized: list[list[Any]] = []
        for process in processes:
            if (
                not isinstance(process, list)
                or len(process) != 3
                or not isinstance(process[0], str)
                or not process[0]
                or type(process[1]) is not int
                or not 0 <= process[1] <= 500
                or type(process[2]) is not int
                or not 1 <= process[2] <= 100
            ):
                raise InvalidVisualizationInput("each process must be [id, arrival, burst].")
            normalized.append(process[:])
        if len({row[0] for row in normalized}) != len(normalized) or sum(row[2] for row in normalized) > 500:
            raise InvalidVisualizationInput("process ids must be unique and total burst must be at most 500.")
        values["processes"] = normalized

    if spec.adapter == "sql_window":
        values["rows"] = _validate_window_rows(values.get("rows"))

    if spec.algorithm == "binary_search" and values["array"] != sorted(values["array"]):
        raise InvalidVisualizationInput("binary_search requires a non-decreasing array.")
    if spec.algorithm == "two_sum" and values["array"] != sorted(values["array"]):
        raise InvalidVisualizationInput("two_pointers requires a non-decreasing array for this engine.")

    applied = {key: deepcopy(patch[key]) for key in sorted(patch)}
    return values, {"applied": bool(applied), "parameters": applied}


def _frames_trace(spec: _EngineSpec, frames: Any, *, version: str = "unknown") -> dict[str, Any]:
    """Normalize existing engine frames without changing their values."""

    if not isinstance(frames, list) or not frames or any(not isinstance(frame, dict) for frame in frames):
        raise UnsupportedVisualization(
            f"The deterministic engine returned no ordered trace for {spec.canonical_topic}."
        )
    initial = deepcopy(frames[0])
    initial["step"] = 0
    steps: list[dict[str, Any]] = []
    for index, frame in enumerate(frames, start=1):
        step = deepcopy(frame)
        step["step"] = index
        steps.append(step)
    return {"kind": "visual_trace", "version": version, "initial": initial, "steps": steps}


def _trace_for(spec: _EngineSpec, values: dict[str, Any]) -> dict[str, Any]:
    try:
        if spec.adapter == "algorithm_tracer":
            # Import at call time so this adapter remains a thin dependency over
            # the existing engine and is easy to test without importing routes.
            from app.services.algorithm_tracer import generate_trace

            trace = generate_trace(spec.algorithm, values)
        elif spec.adapter == "learning_studio_patterns":
            from app.services.learning_studio.patterns import trace as pattern_trace

            parameter = (
                [values["left"], values["right"]]
                if spec.algorithm == "prefix_sum"
                else values.get("target")
            )
            trace = _frames_trace(spec, pattern_trace(spec.algorithm, values["array"], parameter))
        elif spec.adapter == "learning_studio_advanced":
            from app.services.learning_studio.advanced import trace as advanced_trace

            parameter = values.get(spec.trace_parameter) if spec.trace_parameter else None
            trace = _frames_trace(spec, advanced_trace(spec.algorithm, values["array"], parameter))
        elif spec.adapter == "program_machine":
            from app.services.program_machine import initialize, loop_program, run

            state = run(initialize(loop_program(values["limit"], values["inclusive"])))
            trace = _frames_trace(spec, state.get("history"))
        elif spec.adapter == "percentage_engine":
            from app.services.percentage_engine import display, scenario, scene, trace as percentage_trace

            scenario_data = scenario(values["base"], values["up"], values["down"])
            amounts = percentage_trace(scenario_data)
            frames = []
            for index, amount in enumerate(amounts):
                frame = scene(scenario_data, index)
                frame["amount"] = display(amount)
                frames.append(frame)
            trace = _frames_trace(spec, frames)
        elif spec.adapter == "learning_studio_domains":
            from app.services.learning_studio.domains import model

            if spec.parameter_order:
                parameters = [values[name] for name in spec.parameter_order]
                trace = _frames_trace(spec, model(spec.algorithm, parameters)["frames"])
            elif spec.algorithm == "ratio":
                parameters = [values["first_ratio"], values["second_ratio"], values["value_per_part"]]
                trace = _frames_trace(spec, model(spec.algorithm, parameters)["frames"])
            else:
                parameters = [values["outer"], values["inner"], values["increment"]]
                trace = _frames_trace(spec, model(spec.algorithm, parameters)["frames"])
        elif spec.adapter == "learning_studio_deep":
            from app.services.learning_studio.deep_experiments import model

            parameters = [values[name] for name in spec.parameter_order]
            trace = _frames_trace(spec, model(spec.algorithm, parameters)["frames"])
        elif spec.adapter == "domain_bfs":
            from app.services.domain_laboratories import bfs_frames

            trace = _frames_trace(spec, bfs_frames(values["graph"], values["start"]))
        elif spec.adapter == "domain_dfs":
            trace = _frames_trace(spec, _graph_dfs_frames(values["graph"], values["start"]))
        elif spec.adapter == "domain_tree_traversal":
            trace = _frames_trace(spec, _tree_traversal_frames(values["tree"], values["order"]))
        elif spec.adapter == "domain_join":
            from app.services.domain_laboratories import join_frames

            result = join_frames(
                values["left"], values["right"], values["left_key"], values["right_key"],
                kind=values["join_kind"],
            )
            trace = _frames_trace(spec, result["frames"])
        elif spec.adapter == "domain_round_robin":
            from app.services.domain_laboratories import round_robin_frames

            result = round_robin_frames(values["processes"], values["quantum"])
            trace = _frames_trace(spec, result["frames"])
        elif spec.adapter == "sql_window":
            trace = _frames_trace(spec, _sql_window_frames(spec.algorithm, values["rows"]))
        elif spec.adapter == "question_math":
            trace = _frames_trace(spec, _question_math_frames(spec.algorithm, values), version="question-math-v1")
        else:
            raise UnsupportedVisualization(f"No adapter is registered for {spec.canonical_topic}.")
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
    requested_story_ids = {
        key
        for key in (_key(request_data.get("topic")), _key(request_data.get("pattern")))
        if key in _INPUT_GROUNDED_STORY_ALIASES
    }
    if requested_story_ids:
        supplied = request_data.get("input_data", {})
        supplied_keys = set(supplied) if isinstance(supplied, dict) else set()
        manipulation = request_data.get("manipulation")
        if isinstance(manipulation, BaseModel):
            manipulation = manipulation.model_dump(exclude_none=True)
        manipulation_keys = set(manipulation) if isinstance(manipulation, dict) else set()
        missing = spec.allowed_inputs - supplied_keys - manipulation_keys
        if missing:
            names = ", ".join(sorted(missing))
            raise InvalidVisualizationInput(
                f"Story visualization requires visible input parameter(s): {names}."
            )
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
        engine=spec.engine,
        algorithm=spec.algorithm,
        provenance={
            "engine": spec.engine,
            "engine_version": str(trace.get("version", "unknown")),
            "source": spec.source,
            "trace_kind": spec.trace_kind,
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
