"""Canonical knowledge architecture — the single authoritative curriculum manifest.

This module establishes one knowledge graph that every subsystem references:
Domain → Topic → Concept → Atomic Skill → Learning Objective.

Worlds and journeys are presentation structures referencing this graph.
They are NOT independent curriculum owners.

Every skill has a stable identifier from the canonical namespace
(skill_taxonomy.py CANONICAL_SKILL_DOMAINS). Identifiers do NOT depend
on display names, lesson order, or company names.

Status values:
  planned   - in the manifest, no lesson authored yet
  published - at least one real lesson exists and passes validation
  quarantined - excluded from production serving (filler, invalid, duplicate)

Trust and publication are independent of presence in this manifest.
A skill being "published" does not mean its lessons are TRUSTED.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.services.skill_taxonomy import (
    all_canonical_ids,
    canonical_skill_id,
    is_canonical,
)


# ─── Learning dimensions ──────────────────────────────────────────────────
# Not every dimension applies to every concept. The instructional structure
# must reflect what understanding the concept genuinely requires.

LEARNING_DIMENSIONS = (
    "foundational_knowledge",      # what it is
    "conceptual_intuition",        # why it works
    "mental_model",                # visualizable internal model
    "recognition",                 # when to apply it
    "mechanism",                   # how it works step by step
    "correctness",                 # invariants, proofs, off-by-one
    "implementation",              # code construction in a language
    "complexity",                  # time/space analysis
    "edge_cases",                  # boundary conditions
    "failure_conditions",          # when it breaks and why
    "debugging",                   # finding and fixing bugs
    "pattern_selection",           # choosing this over alternatives
    "independent_application",     # solve without instructional help
    "transfer",                    # apply in unfamiliar context
    "delayed_retrieval",           # SRS-style recall after a gap
)


# ─── Instructional intent ───────────────────────────────────────────────
# What should the student learn? Independent of any specific UI component.
# A discover intent could use a memory visualizer, mathematical slider or
# relational table. A predict intent could use numerical input, code
# construction or a state-selection interaction.

INSTRUCTIONAL_INTENT = (
    "feel",
    "context",
    "story",
    "discover",      # manipulate a system and discover its rules
    "predict",       # predict an outcome before seeing it
    "construct",     # build a solution (code, query, arrangement)
    "debug",         # find and fix a bug or counterexample
    "compare",       # compare approaches and choose the right one
    "transfer",      # apply in an unfamiliar context
    "retrieve",      # recall from memory after a gap
)


# ─── Interaction widgets ──────────────────────────────────────────────────
# What does the student physically do? These map to reusable frontend
# components registered in lesson_runtime.py WIDGET_REGISTRY.

WIDGET_TYPES = (
    "decision_card",        # select among options
    "numerical_entry",      # enter a number
    "slider",               # drag a mathematical value
    "parsons_puzzle",       # order code blocks
    "cloze_tokens",         # fill in blanks
    "execution_stepper",    # step through code line by line
    "array_manipulation",   # move pointers, swap, compare
    "table_manipulation",   # filter, project, join, aggregate
    "code_sandbox",         # write and run code
    "constraint_puzzle",    # assign entities under constraints
    "memory_pointer",       # inspect and dereference memory addresses
    "sorting_lab",          # interactive sorting laboratory
    "memory_layout",        # inspect stack references and heap objects
    "execution_lab",        # variables, conditions, loops, functions, pseudocode
    "memory_lab",           # pointers, references, allocation, scope
    "array_lab",            # traversal, insertion, deletion, two pointers, sliding window
    "data_structure_lab",   # stack, queue, deque, linked list, hash table, heap
    "math_lab",             # percentages, ratios, profit, interest, averages
    "constraint_lab",       # seating, ordering, logical reasoning
    "relational_lab",       # SQL joins, filtering, grouping, aggregation
    "system_lab",           # CPU scheduling, deadlocks, page replacement
    "network_lab",          # DNS, HTTP, client-server, packets
    "git_lab",              # commits, branching, merging
    "language_lab",         # grammar, sentence construction, verbal
    "interview_lab",        # technical reasoning, behavioral scenarios
    # New laboratory widgets
    "math_slider",          # percentage, ratio, interest, profit/loss, average
    "dp_lab",               # dynamic programming tabulation
    "graph_lab",            # BFS, DFS, Dijkstra, topological sort, MST
    "tree_lab",             # BST, heap - insert, delete, search, traverse
    "linked_list_lab",      # linked list - insert, delete, reverse, search
    "hash_table_lab",       # hash table - chaining, probing, resizing
    "stack_queue_lab",      # stack, queue, deque - LIFO/FIFO
    "binary_search",        # binary search - interval visualization
    "sql_lab",              # SQL - SELECT, WHERE, JOIN, GROUP BY
    "recursion_lab",        # recursion - call stack visualization
    # Advanced interactive laboratories
    "dp_discovery_lab",     # DP table construction - students build DP tables cell by cell
    "pointer_arithmetic_lab", # C pointer arithmetic - allocate, assign, dereference, increment/decrement
    "probability_lab",        # Probability experimentation - draw balls, compare theoretical vs experimental
)


# ─── Frontend step type compatibility ─────────────────────────────────────
# These are the step_type values supported by frontend LessonPlayer.tsx.
# Every lesson step must use one of these.

FRONTEND_STEP_TYPES = (
    "explain",        # present content
    "interactive",    # generic interactive widget
    "practice",       # practice with feedback
    "assessment",     # scored assessment
    "predict_output", # predict output before seeing answer
    "fill_blank",     # fill in missing code/value
    "order_steps",    # arrange steps in order
    "code_lab",       # write code
    "sql_lab",        # write SQL query
    "debug_choice",   # debug multiple choice
    "api_scenario",   # API interaction scenario
)


# ─── Simulation engines ───────────────────────────────────────────────────
# What happens as a consequence of student actions? Deterministic state
# transitions registered in lesson_runtime.py SIMULATION_ENGINES.

SIMULATION_ENGINE_TYPES = (
    "programming_state_v1",   # variable state, arithmetic, conditionals, loops
    "array_algorithm_v1",     # array traversal, swapping, pointer movement
    "mathematical_v1",        # percentage, ratio, rate, average
    "relational_table_v1",    # filter, project, join, aggregate
    "constraint_v1",          # ordering, placement, relationship constraints
    "c_memory_v1",            # C memory addresses, pointers, dereferencing
    "python_reference_v1",    # Python object references, aliasing, mutation
    "java_reference_v1",      # Java primitive values, references, aliasing, mutation
    "java_dispatch_v1",       # Java method dispatch, overloading vs overriding
    "cpp_polymorphism_v1",    # C++ virtual methods, dynamic dispatch
    "probability_v1",         # sampling with/without replacement
)


# ─── Models ───────────────────────────────────────────────────────────────


class LearningObjective(BaseModel):
    """One measurable thing a student must understand or do.

    Four distinct responsibilities are separated:
    - instructional_intent: what the student should learn
    - widget_id: the student-facing control
    - simulation_engine_id: what happens as a consequence
    - evaluator_id: how understanding is assessed
    """
    id: str
    statement: str
    dimension: str = Field(..., description="One of LEARNING_DIMENSIONS")
    evidence_required: List[str] = Field(default_factory=list)
    instructional_intent: Optional[str] = Field(
        None, description="One of INSTRUCTIONAL_INTENT"
    )
    widget_id: Optional[str] = Field(None, description="One of WIDGET_TYPES")
    simulation_engine_id: Optional[str] = Field(
        None, description="One of SIMULATION_ENGINE_TYPES"
    )
    evaluator_id: Optional[str] = None
    frontend_step_type: Optional[str] = Field(
        None, description="One of FRONTEND_STEP_TYPES"
    )


class AtomicSkill(BaseModel):
    """One atomic unit of knowledge in the curriculum graph."""
    id: str = Field(..., description="Canonical skill ID (domain.subskill)")
    domain: str
    topic: str
    concept: str
    atomic_skill: str
    learning_objectives: List[LearningObjective] = Field(default_factory=list)
    prerequisite_skills: List[str] = Field(default_factory=list)
    pattern_family: Optional[str] = None
    misconceptions: List[str] = Field(default_factory=list)
    language_applicability: List[str] = Field(default_factory=list)
    company_relevance: List[str] = Field(default_factory=list)
    supported_intents: List[str] = Field(default_factory=list, description="Subset of INSTRUCTIONAL_INTENT")
    supported_widgets: List[str] = Field(default_factory=list, description="Subset of WIDGET_TYPES")
    simulation_engine_id: Optional[str] = Field(None, description="Default simulation engine")
    evaluator_id: Optional[str] = None
    estimated_minutes: int = 15
    status: str = "planned"  # planned | published | quarantined
    lesson_ids: List[str] = Field(default_factory=list)


class TopicDefinition(BaseModel):
    id: str
    name: str
    domain: str
    atomic_skills: List[AtomicSkill] = Field(default_factory=list)


class DomainDefinition(BaseModel):
    id: str
    name: str
    topics: List[TopicDefinition] = Field(default_factory=list)


class CurriculumManifest(BaseModel):
    """The complete curriculum knowledge graph."""
    version: str
    domains: List[DomainDefinition] = Field(default_factory=list)

    def skill_by_id(self, skill_id: str) -> Optional[AtomicSkill]:
        for domain in self.domains:
            for topic in domain.topics:
                for skill in topic.atomic_skills:
                    if skill.id == skill_id:
                        return skill
        return None

    def all_skill_ids(self) -> List[str]:
        ids: List[str] = []
        for domain in self.domains:
            for topic in domain.topics:
                for skill in topic.atomic_skills:
                    ids.append(skill.id)
        return ids

    def published_skill_ids(self) -> List[str]:
        ids: List[str] = []
        for domain in self.domains:
            for topic in domain.topics:
                for skill in topic.atomic_skills:
                    if skill.status == "published":
                        ids.append(skill.id)
        return ids

    def planned_skill_ids(self) -> List[str]:
        ids: List[str] = []
        for domain in self.domains:
            for topic in domain.topics:
                for skill in topic.atomic_skills:
                    if skill.status == "planned":
                        ids.append(skill.id)
        return ids

    def quarantined_skill_ids(self) -> List[str]:
        ids: List[str] = []
        for domain in self.domains:
            for topic in domain.topics:
                for skill in topic.atomic_skills:
                    if skill.status == "quarantined":
                        ids.append(skill.id)
        return ids


# ─── Validation helpers ───────────────────────────────────────────────────


def validate_manifest_ids(manifest: CurriculumManifest) -> List[str]:
    """Ensure every skill ID is canonical and unique."""
    errors: List[str] = []
    seen: set[str] = set()
    for domain in manifest.domains:
        for topic in domain.topics:
            for skill in topic.atomic_skills:
                if skill.id in seen:
                    errors.append(f"Duplicate skill ID: {skill.id}")
                seen.add(skill.id)
                if not is_canonical(skill.id):
                    errors.append(f"Non-canonical skill ID: {skill.id}")
                # Prerequisites must reference known skills
                for prereq in skill.prerequisite_skills:
                    if manifest.skill_by_id(prereq) is None:
                        errors.append(
                            f"Skill {skill.id} references unknown prerequisite {prereq}"
                        )
    return errors


def validate_no_cycles(manifest: CurriculumManifest) -> List[str]:
    """Detect prerequisite cycles in the manifest graph."""
    errors: List[str] = []
    # Build adjacency: skill -> its prerequisites
    graph: Dict[str, List[str]] = {}
    for domain in manifest.domains:
        for topic in domain.topics:
            for skill in topic.atomic_skills:
                graph[skill.id] = list(skill.prerequisite_skills)

    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(skill_id: str, trail: List[str]) -> None:
        if skill_id in visiting:
            errors.append(
                "dependency cycle: " + " -> ".join(trail + [skill_id])
            )
            return
        if skill_id in visited:
            return
        visiting.add(skill_id)
        for prereq in graph.get(skill_id, []):
            if prereq in graph:
                visit(prereq, trail + [skill_id])
        visiting.remove(skill_id)
        visited.add(skill_id)

    for skill_id in graph:
        visit(skill_id, [])
    return errors


def validate_frontend_step_types(manifest: CurriculumManifest) -> List[str]:
    """Ensure every learning objective uses a known frontend step type."""
    errors: List[str] = []
    valid = set(FRONTEND_STEP_TYPES)
    for domain in manifest.domains:
        for topic in domain.topics:
            for skill in topic.atomic_skills:
                for obj in skill.learning_objectives:
                    if obj.frontend_step_type is not None and obj.frontend_step_type not in valid:
                        errors.append(
                            f"Skill {skill.id}: unknown frontend step type "
                            f"'{obj.frontend_step_type}'"
                        )
    return errors


def validate_instructional_intents(manifest: CurriculumManifest) -> List[str]:
    """Ensure every learning objective uses a known instructional intent."""
    errors: List[str] = []
    valid = set(INSTRUCTIONAL_INTENT)
    for domain in manifest.domains:
        for topic in domain.topics:
            for skill in topic.atomic_skills:
                for obj in skill.learning_objectives:
                    if obj.instructional_intent is not None and obj.instructional_intent not in valid:
                        errors.append(
                            f"Skill {skill.id}: unknown instructional intent "
                            f"'{obj.instructional_intent}'"
                        )
    return errors


def validate_widget_ids(manifest: CurriculumManifest) -> List[str]:
    """Ensure every widget_id references a known widget type."""
    errors: List[str] = []
    valid = set(WIDGET_TYPES)
    for domain in manifest.domains:
        for topic in domain.topics:
            for skill in topic.atomic_skills:
                for obj in skill.learning_objectives:
                    if obj.widget_id is not None and obj.widget_id not in valid:
                        errors.append(
                            f"Skill {skill.id}: unknown widget_id "
                            f"'{obj.widget_id}'"
                        )
                for w in skill.supported_widgets:
                    if w not in valid:
                        errors.append(
                            f"Skill {skill.id}: unsupported widget '{w}'"
                        )
    return errors


def validate_simulation_engine_ids(manifest: CurriculumManifest) -> List[str]:
    """Ensure every simulation_engine_id references a known engine."""
    errors: List[str] = []
    valid = set(SIMULATION_ENGINE_TYPES)
    for domain in manifest.domains:
        for topic in domain.topics:
            for skill in topic.atomic_skills:
                if (
                    skill.simulation_engine_id is not None
                    and skill.simulation_engine_id not in valid
                ):
                    errors.append(
                        f"Skill {skill.id}: unknown simulation engine "
                        f"'{skill.simulation_engine_id}'"
                    )
                for obj in skill.learning_objectives:
                    if (
                        obj.simulation_engine_id is not None
                        and obj.simulation_engine_id not in valid
                    ):
                        errors.append(
                            f"Skill {skill.id}: unknown simulation engine "
                            f"'{obj.simulation_engine_id}' in objective {obj.id}"
                        )
    return errors


def validate_dimensions(manifest: CurriculumManifest) -> List[str]:
    """Ensure every learning objective uses a known dimension."""
    errors: List[str] = []
    valid = set(LEARNING_DIMENSIONS)
    for domain in manifest.domains:
        for topic in domain.topics:
            for skill in topic.atomic_skills:
                for obj in skill.learning_objectives:
                    if obj.dimension not in valid:
                        errors.append(
                            f"Skill {skill.id}: unknown dimension '{obj.dimension}'"
                        )
    return errors


def validate_manifest(manifest: CurriculumManifest) -> List[str]:
    """Run all validation checks. Returns list of error strings (empty = valid)."""
    errors: List[str] = []
    errors.extend(validate_manifest_ids(manifest))
    errors.extend(validate_no_cycles(manifest))
    errors.extend(validate_frontend_step_types(manifest))
    errors.extend(validate_instructional_intents(manifest))
    errors.extend(validate_widget_ids(manifest))
    errors.extend(validate_simulation_engine_ids(manifest))
    errors.extend(validate_dimensions(manifest))
    return errors


# ─── The canonical curriculum manifest ────────────────────────────────────
# Planned skills only — no filler. Each skill represents a real learning
# objective that requires at least one authored lesson before publication.


def build_manifest() -> CurriculumManifest:
    """Build the complete A–Z curriculum manifest.

    This is the planned curriculum. Skills move from "planned" to
    "published" only when real lessons exist and pass validation.
    """
    domains: List[DomainDefinition] = []

    # ════════════════════════════════════════════════════════════════════
    # DOMAIN: coding — Programming foundations
    # ════════════════════════════════════════════════════════════════════
    coding_topics: List[TopicDefinition] = []

    # ── Topic: variables_and_state ──
    coding_topics.append(TopicDefinition(
        id="coding.variables_and_state",
        name="Variables and State",
        domain="coding",
        atomic_skills=[
            AtomicSkill(
                id="coding.variables",
                domain="coding",
                topic="coding.variables_and_state",
                concept="variable",
                atomic_skill="named value storage",
                status="published",
                lesson_ids=["things-1"],
                learning_objectives=[
                    LearningObjective(
                        id="coding.variables.obj.what",
                        statement="A variable is a named box that holds a value.",
                        dimension="foundational_knowledge",
                        interaction_type="discover",
                    ),
                    LearningObjective(
                        id="coding.variables.obj.assignment",
                        statement="The = operator stores a value in a named variable.",
                        dimension="mechanism",
                        interaction_type="manipulate",
                    ),
                    LearningObjective(
                        id="coding.variables.obj.predict",
                        statement="Predict what a program knows after an assignment.",
                        dimension="recognition",
                        interaction_type="predict",
                    ),
                    LearningObjective(
                        id="coding.variables.obj.build",
                        statement="Create and initialize variables for a given inventory.",
                        dimension="implementation",
                        interaction_type="build",
                        language_applicability=["python", "java", "cpp", "c"],
                    ),
                ],
                prerequisite_skills=[],
                pattern_family="assignment",
                misconceptions=["= means mathematical equality", "variables hold names not values"],
                company_relevance=["tcs", "infosys", "wipro", "accenture", "cognizant"],
                supported_interactions=["discover", "manipulate", "predict", "build"],
                estimated_minutes=12,
            ),
            AtomicSkill(
                id="coding.types",
                domain="coding",
                topic="coding.variables_and_state",
                concept="data type",
                atomic_skill="type system",
                status="planned",
                learning_objectives=[
                    LearningObjective(
                        id="coding.types.obj.what",
                        statement="Every value has a type that determines what operations are valid.",
                        dimension="foundational_knowledge",
                    ),
                    LearningObjective(
                        id="coding.types.obj.mismatch",
                        statement="Recognize type mismatch errors (e.g., string + int).",
                        dimension="failure_conditions",
                        interaction_type="break",
                    ),
                ],
                prerequisite_skills=["coding.variables"],
                pattern_family="type_system",
                misconceptions=["all values behave the same regardless of type"],
                company_relevance=["tcs", "infosys"],
                supported_interactions=["discover", "break", "predict"],
                estimated_minutes=15,
            ),
            AtomicSkill(
                id="coding.memory_model",
                domain="coding",
                topic="coding.variables_and_state",
                concept="memory",
                atomic_skill="understand how variables map to memory locations",
                status="planned",
                prerequisite_skills=["coding.variables", "coding.types"],
                learning_objectives=[
                    LearningObjective(
                        id="coding.memory_model.obj.address",
                        statement="Each variable occupies a memory location with an address.",
                        dimension="mental_model",
                        interaction_type="visualize",
                    ),
                ],
                pattern_family="memory",
                misconceptions=["variables are the values themselves", "memory addresses are visible by default"],
                company_relevance=["tcs", "infosys", "wipro"],
                supported_interactions=["visualize", "discover"],
                estimated_minutes=15,
            ),
        ],
    ))

    # ── Topic: control_flow ──
    coding_topics.append(TopicDefinition(
        id="coding.control_flow",
        name="Control Flow",
        domain="coding",
        atomic_skills=[
            AtomicSkill(
                id="coding.conditions",
                domain="coding",
                topic="coding.control_flow",
                concept="condition",
                atomic_skill="boolean branching",
                status="published",
                prerequisite_skills=["coding.variables"],
                learning_objectives=[
                    LearningObjective(
                        id="coding.conditions.obj.what",
                        statement="An if-statement branches execution based on a boolean condition.",
                        dimension="foundational_knowledge",
                    ),
                    LearningObjective(
                        id="coding.conditions.obj.build",
                        statement="Implement a conditional that classifies input into categories.",
                        dimension="implementation",
                        interaction_type="build",
                        language_applicability=["python", "java", "cpp", "c"],
                    ),
                ],
                pattern_family="branching",
                misconceptions=["conditions only compare numbers"],
                company_relevance=["tcs", "infosys", "wipro"],
                supported_interactions=["discover", "predict", "build"],
                estimated_minutes=15,
            ),
            AtomicSkill(
                id="coding.loops",
                domain="coding",
                topic="coding.control_flow",
                concept="loop",
                atomic_skill="repeated execution",
                status="planned",
                prerequisite_skills=["coding.variables", "coding.conditions"],
                learning_objectives=[
                    LearningObjective(
                        id="coding.loops.obj.what",
                        statement="A loop repeats a block while a condition holds.",
                        dimension="foundational_knowledge",
                    ),
                    LearningObjective(
                        id="coding.loops.obj.trace",
                        statement="Trace loop variable changes across iterations.",
                        dimension="mechanism",
                        interaction_type="trace",
                    ),
                ],
                pattern_family="iteration",
                misconceptions=["loops always terminate", "loop variable persists unchanged"],
                company_relevance=["tcs", "infosys", "wipro"],
                supported_interactions=["discover", "trace", "build"],
                estimated_minutes=20,
            ),
        ],
    ))

    # ── Topic: functions ──
    coding_topics.append(TopicDefinition(
        id="coding.functions_scope",
        name="Functions and Scope",
        domain="coding",
        atomic_skills=[
            AtomicSkill(
                id="coding.functions",
                domain="coding",
                topic="coding.functions_scope",
                concept="function",
                atomic_skill="named reusable computation",
                status="planned",
                prerequisite_skills=["coding.variables", "coding.types", "coding.conditions"],
                learning_objectives=[
                    LearningObjective(
                        id="coding.functions.obj.what",
                        statement="A function packages a computation under a name with parameters and a return value.",
                        dimension="foundational_knowledge",
                    ),
                    LearningObjective(
                        id="coding.functions.obj.build",
                        statement="Write a function with parameters and a return value that passes unit tests.",
                        dimension="implementation",
                        interaction_type="build",
                        language_applicability=["python", "java", "cpp", "c"],
                    ),
                ],
                pattern_family="abstraction",
                misconceptions=["functions can access variables they were not given"],
                company_relevance=["tcs", "infosys", "wipro"],
                supported_interactions=["discover", "build", "debug"],
                estimated_minutes=20,
            ),
            AtomicSkill(
                id="coding.scope",
                domain="coding",
                topic="coding.functions_scope",
                concept="scope",
                atomic_skill="variable visibility and lifetime",
                status="planned",
                prerequisite_skills=["coding.functions"],
                learning_objectives=[
                    LearningObjective(
                        id="coding.scope.obj.what",
                        statement="Scope determines where a variable name is visible and how long it lives.",
                        dimension="mental_model",
                        interaction_type="visualize",
                    ),
                ],
                pattern_family="binding",
                misconceptions=["local variables are visible outside their function"],
                company_relevance=["tcs", "infosys"],
                supported_interactions=["visualize", "debug", "predict"],
                estimated_minutes=15,
            ),
            AtomicSkill(
                id="coding.parameters",
                domain="coding",
                topic="coding.functions_scope",
                concept="parameter",
                atomic_skill="named inputs to a function",
                status="planned",
                prerequisite_skills=["coding.variables", "coding.types"],
                learning_objectives=[
                    LearningObjective(
                        id="coding.parameters.obj.what",
                        statement="Parameters are named placeholders for values a function receives when called.",
                        dimension="foundational_knowledge",
                    ),
                ],
                pattern_family="binding",
                company_relevance=["tcs", "infosys", "wipro"],
                supported_interactions=["discover", "build"],
                estimated_minutes=15,
            ),
            AtomicSkill(
                id="coding.return",
                domain="coding",
                topic="coding.functions_scope",
                concept="return value",
                atomic_skill="value a function sends back to its caller",
                status="planned",
                prerequisite_skills=["coding.functions", "coding.conditions"],
                learning_objectives=[
                    LearningObjective(
                        id="coding.return.obj.what",
                        statement="A return value is the result a function sends back to its caller.",
                        dimension="foundational_knowledge",
                    ),
                ],
                pattern_family="binding",
                company_relevance=["tcs", "infosys", "wipro"],
                supported_interactions=["discover", "build"],
                estimated_minutes=15,
            ),
            AtomicSkill(
                id="coding.classes",
                domain="coding",
                topic="coding.functions_scope",
                concept="class",
                atomic_skill="blueprint for creating objects with state and behavior",
                status="planned",
                prerequisite_skills=["coding.functions", "coding.variables"],
                learning_objectives=[
                    LearningObjective(
                        id="coding.classes.obj.define",
                        statement="Define a class with attributes and methods.",
                        dimension="implementation",
                        interaction_type="build",
                        language_applicability=["python", "java", "cpp", "c"],
                    ),
                ],
                pattern_family="abstraction",
                misconceptions=["a class is an object", "classes cannot contain functions"],
                company_relevance=["tcs", "infosys", "wipro"],
                supported_interactions=["build", "discover"],
                estimated_minutes=20,
            ),
            AtomicSkill(
                id="coding.encapsulation",
                domain="coding",
                topic="coding.functions_scope",
                concept="encapsulation",
                atomic_skill="bundle data and methods, restrict direct access",
                status="planned",
                prerequisite_skills=["coding.classes"],
                learning_objectives=[
                    LearningObjective(
                        id="coding.encapsulation.obj.restrict",
                        statement="Use access modifiers to restrict direct data access.",
                        dimension="correctness",
                        interaction_type="build",
                        language_applicability=["python", "java", "cpp", "c"],
                    ),
                ],
                pattern_family="encapsulation",
                misconceptions=["encapsulation means making everything private", "encapsulation is only for security"],
                company_relevance=["tcs", "infosys", "wipro"],
                supported_interactions=["build", "discover"],
                estimated_minutes=20,
            ),
        ],
    ))

    # ── Topic: recursion ──
    coding_topics.append(TopicDefinition(
        id="coding.recursion",
        name="Recursion",
        domain="coding",
        atomic_skills=[
            AtomicSkill(
                id="coding.recursion",
                domain="coding",
                topic="coding.recursion",
                concept="recursion",
                atomic_skill="function calling itself with a smaller input",
                status="planned",
                prerequisite_skills=["coding.functions", "coding.parameters", "coding.return", "coding.conditions"],
                learning_objectives=[
                    LearningObjective(
                        id="coding.recursion.obj.base_case",
                        statement="Every recursion needs a base case that stops without calling itself.",
                        dimension="correctness",
                        interaction_type="discover",
                    ),
                    LearningObjective(
                        id="coding.recursion.obj.trace",
                        statement="Trace recursive calls as a call stack, watching parameters shrink toward the base case.",
                        dimension="mechanism",
                        interaction_type="trace",
                    ),
                    LearningObjective(
                        id="coding.recursion.obj.build",
                        statement="Implement a recursive function (e.g., factorial, fibonacci) and pass tests.",
                        dimension="implementation",
                        interaction_type="build",
                        language_applicability=["python", "java", "cpp", "c"],
                    ),
                    LearningObjective(
                        id="coding.recursion.obj.stack_overflow",
                        statement="Recognize missing base cases and infinite recursion as stack overflow.",
                        dimension="failure_conditions",
                        interaction_type="break",
                    ),
                ],
                pattern_family="decrease_and_conquer",
                misconceptions=["recursion is always slower than loops", "recursion cannot be traced like loops"],
                company_relevance=["tcs", "infosys", "wipro", "accenture"],
                supported_interactions=["discover", "trace", "build", "break"],
                estimated_minutes=30,
            ),
        ],
    ))

    domains.append(DomainDefinition(
        id="coding",
        name="Programming Foundations",
        topics=coding_topics,
    ))

    # ═════════════════════════════════════════════════════════════════════
    # DOMAIN: dsa — Data Structures and Algorithms
    # ════════════════════════════════════════════════════════════════════
    dsa_topics: List[TopicDefinition] = []

    # ── Topic: arrays ──
    dsa_topics.append(TopicDefinition(
        id="dsa.arrays",
        name="Arrays",
        domain="dsa",
        atomic_skills=[
            AtomicSkill(
                id="dsa.arrays",
                domain="dsa",
                topic="dsa.arrays",
                concept="array",
                atomic_skill="indexed contiguous storage",
                status="published",
                lesson_ids=["arrays-1"],
                prerequisite_skills=["coding.loops", "coding.variables"],
                learning_objectives=[
                    LearningObjective(
                        id="dsa.arrays.obj.indexing",
                        statement="Array elements are accessed by index starting at 0.",
                        dimension="foundational_knowledge",
                    ),
                    LearningObjective(
                        id="dsa.arrays.obj.two_pointers_recognition",
                        statement="Recognize when two pointers can replace nested loops.",
                        dimension="recognition",
                        interaction_type="discover",
                    ),
                ],
                pattern_family="linear_structure",
                misconceptions=["arrays can grow indefinitely", "index starts at 1"],
                company_relevance=["tcs", "infosys", "wipro", "accenture", "cognizant"],
                supported_interactions=["discover", "manipulate", "visualize", "build"],
                estimated_minutes=20,
            ),
            AtomicSkill(
                id="dsa.two_pointers",
                domain="dsa",
                topic="dsa.arrays",
                concept="two pointers",
                atomic_skill="two pointers scanning from both ends",
                status="published",
                lesson_ids=["arrays-1"],
                prerequisite_skills=["dsa.arrays"],
                learning_objectives=[
                    LearningObjective(
                        id="dsa.two_pointers.obj.what",
                        statement="Two pointers walk from opposite ends, checking each pair exactly once.",
                        dimension="conceptual_intuition",
                        interaction_type="discover",
                    ),
                    LearningObjective(
                        id="dsa.two_pointers.obj.build",
                        statement="Implement two-sum-sorted with two pointers and pass hidden tests.",
                        dimension="implementation",
                        interaction_type="build",
                        language_applicability=["python", "java", "cpp", "c"],
                    ),
                    LearningObjective(
                        id="dsa.two_pointers.obj.correctness",
                        statement="Explain why moving the correct pointer preserves the answer.",
                        dimension="correctness",
                    ),
                    LearningObjective(
                        id="dsa.two_pointers.obj.transfer",
                        statement="Apply two pointers to a new problem (e.g., container with most water).",
                        dimension="transfer",
                        interaction_type="transfer",
                    ),
                ],
                pattern_family="two_pointers",
                misconceptions=["two pointers works on unsorted arrays", "both pointers always move"],
                company_relevance=["amazon", "microsoft", "google", "tcs", "infosys"],
                supported_interactions=["discover", "manipulate", "predict", "build", "transfer"],
                estimated_minutes=25,
            ),
        ],
    ))

    # ── Topic: searching ──
    dsa_topics.append(TopicDefinition(
        id="dsa.searching",
        name="Searching",
        domain="dsa",
        atomic_skills=[
            AtomicSkill(
                id="dsa.binary_search",
                domain="dsa",
                topic="dsa.searching",
                concept="binary search",
                atomic_skill="maintain a valid search interval and halve it",
                status="planned",
                prerequisite_skills=["dsa.arrays", "coding.conditions"],
                learning_objectives=[
                    LearningObjective(
                        id="dsa.binary_search.obj.sorted_order",
                        statement="Binary search requires sorted data; unsorted data invalidates it.",
                        dimension="foundational_knowledge",
                    ),
                    LearningObjective(
                        id="dsa.binary_search.obj.halving",
                        statement="Each step eliminates half the remaining search space.",
                        dimension="conceptual_intuition",
                        interaction_type="discover",
                    ),
                    LearningObjective(
                        id="dsa.binary_search.obj.midpoint",
                        statement="Choose midpoint and update bounds without off-by-one errors.",
                        dimension="mechanism",
                        interaction_type="manipulate",
                    ),
                    LearningObjective(
                        id="dsa.binary_search.obj.invariant",
                        statement="Maintain the invariant: answer, if present, is always inside [lo, hi].",
                        dimension="correctness",
                    ),
                    LearningObjective(
                        id="dsa.binary_search.obj.lower_upper",
                        statement="Distinguish exact search, lower bound, and upper bound variants.",
                        dimension="pattern_selection",
                    ),
                    LearningObjective(
                        id="dsa.binary_search.obj.build",
                        statement="Implement binary search variants and pass edge-case tests.",
                        dimension="implementation",
                        interaction_type="build",
                        language_applicability=["python", "java", "cpp", "c"],
                    ),
                    LearningObjective(
                        id="dsa.binary_search.obj.transfer",
                        statement="Apply binary search on answer (monotonic predicate) to an unfamiliar problem.",
                        dimension="transfer",
                        interaction_type="transfer",
                    ),
                ],
                pattern_family="search",
                misconceptions=["binary search works on any data", "midpoint = (lo + hi) / 2 never overflows"],
                company_relevance=["amazon", "microsoft", "google", "tcs", "infosys", "wipro"],
                supported_interactions=["discover", "manipulate", "predict", "build", "transfer"],
                estimated_minutes=35,
            ),
        ],
    ))

    # ── Topic: hashing ──
    dsa_topics.append(TopicDefinition(
        id="dsa.hashing",
        name="Hashing",
        domain="dsa",
        atomic_skills=[
            AtomicSkill(
                id="dsa.hashing",
                domain="dsa",
                topic="dsa.hashing",
                concept="hash map",
                atomic_skill="key-value lookup with constant expected time",
                status="planned",
                prerequisite_skills=["dsa.arrays", "coding.variables"],
                learning_objectives=[
                    LearningObjective(
                        id="dsa.hashing.obj.what",
                        statement="A hash map maps keys to values using a hash function and array indexing.",
                        dimension="conceptual_intuition",
                        interaction_type="discover",
                    ),
                    LearningObjective(
                        id="dsa.hashing.obj.collision",
                        statement="Recognize collisions and understand chaining / open addressing resolution.",
                        dimension="failure_conditions",
                        interaction_type="visualize",
                    ),
                    LearningObjective(
                        id="dsa.hashing.obj.build",
                        statement="Implement a hash-map-backed solution (e.g., count frequencies, find duplicates).",
                        dimension="implementation",
                        interaction_type="build",
                        language_applicability=["python", "java", "cpp", "c"],
                    ),
                ],
                pattern_family="hash_map",
                misconceptions=["hash lookup is always O(1)", "hash collisions cannot happen"],
                company_relevance=["amazon", "microsoft", "google", "tcs", "infosys"],
                supported_interactions=["discover", "visualize", "build"],
                estimated_minutes=25,
            ),
        ],
    ))

    # ── Topic: recursion_dsa ──
    dsa_topics.append(TopicDefinition(
        id="dsa.recursion",
        name="Recursion (DSA)",
        domain="dsa",
        atomic_skills=[
            AtomicSkill(
                id="dsa.recursion",
                domain="dsa",
                topic="dsa.recursion",
                concept="recursive decomposition",
                atomic_skill="solve a problem by reducing it to smaller instances",
                status="planned",
                prerequisite_skills=["coding.recursion", "dsa.arrays"],
                learning_objectives=[
                    LearningObjective(
                        id="dsa.recursion.obj.base_and_step",
                        statement="Identify base case and recursive step for a DSA problem.",
                        dimension="mechanism",
                        interaction_type="discover",
                    ),
                    LearningObjective(
                        id="dsa.recursion.obj.build",
                        statement="Implement recursive DSA (e.g., tree traversal, subset generation).",
                        dimension="implementation",
                        interaction_type="build",
                        language_applicability=["python", "java", "cpp", "c"],
                    ),
                ],
                pattern_family="decrease_and_conquer",
                misconceptions=["recursion and iteration are interchangeable without trade-offs"],
                company_relevance=["amazon", "microsoft", "google"],
                supported_interactions=["trace", "build", "debug"],
                estimated_minutes=30,
            ),
        ],
    ))

    # ── Topic: sorting ──
    dsa_topics.append(TopicDefinition(
        id="dsa.sorting",
        name="Sorting",
        domain="dsa",
        atomic_skills=[
            AtomicSkill(
                id="dsa.sorting",
                domain="dsa",
                topic="dsa.sorting",
                concept="sorting",
                atomic_skill="arrange elements in order",
                status="planned",
                prerequisite_skills=["dsa.arrays", "coding.loops"],
                learning_objectives=[
                    LearningObjective(
                        id="dsa.sorting.obj.comparison",
                        statement="Comparison sorts relocate elements based on pairwise comparisons.",
                        dimension="foundational_knowledge",
                    ),
                    LearningObjective(
                        id="dsa.sorting.obj.complexity",
                        statement="Distinguish O(n log n) from O(n^2) sorting algorithms.",
                        dimension="complexity",
                    ),
                    LearningObjective(
                        id="dsa.sorting.obj.build",
                        statement="Implement merge sort or quick sort and pass tests.",
                        dimension="implementation",
                        interaction_type="build",
                        language_applicability=["python", "java", "cpp", "c"],
                    ),
                ],
                pattern_family="sorting",
                misconceptions=["all sorting algorithms are equally fast", "sorted input is always best case"],
                company_relevance=["tcs", "infosys", "wipro"],
                supported_interactions=["visualize", "build"],
                estimated_minutes=30,
            ),
        ],
    ))

    # ── Topic: linked_lists ──
    dsa_topics.append(TopicDefinition(
        id="dsa.linked_list",
        name="Linked Lists",
        domain="dsa",
        atomic_skills=[
            AtomicSkill(
                id="dsa.linked_list",
                domain="dsa",
                topic="dsa.linked_list",
                concept="linked list",
                atomic_skill="nodes connected by pointers, sequential access",
                status="planned",
                prerequisite_skills=["dsa.arrays", "coding.variables"],
                learning_objectives=[
                    LearningObjective(
                        id="dsa.linked_list.obj.what",
                        statement="A linked list stores elements in nodes linked by pointers, not contiguous memory.",
                        dimension="mental_model",
                        interaction_type="visualize",
                    ),
                    LearningObjective(
                        id="dsa.linked_list.obj.build",
                        statement="Implement insert, delete, and traversal on a singly linked list.",
                        dimension="implementation",
                        interaction_type="build",
                        language_applicability=["python", "java", "cpp", "c"],
                    ),
                ],
                pattern_family="pointer_structure",
                misconceptions=["linked list access by index is O(1)"],
                company_relevance=["tcs", "infosys", "wipro"],
                supported_interactions=["visualize", "build", "manipulate"],
                estimated_minutes=25,
            ),
        ],
    ))

    # ── Topic: stacks_queues ──
    dsa_topics.append(TopicDefinition(
        id="dsa.stack",
        name="Stacks and Queues",
        domain="dsa",
        atomic_skills=[
            AtomicSkill(
                id="dsa.stack",
                domain="dsa",
                topic="dsa.stack",
                concept="stack",
                atomic_skill="last-in-first-out (LIFO) access",
                status="planned",
                prerequisite_skills=["dsa.linked_list"],
                learning_objectives=[
                    LearningObjective(
                        id="dsa.stack.obj.lifo",
                        statement="A stack pushes and pops from the same end — last in, first out.",
                        dimension="foundational_knowledge",
                        interaction_type="discover",
                    ),
                    LearningObjective(
                        id="dsa.stack.obj.build",
                        statement="Implement stack operations and use a stack to validate parentheses.",
                        dimension="implementation",
                        interaction_type="build",
                        language_applicability=["python", "java", "cpp", "c"],
                    ),
                ],
                pattern_family="stack",
                misconceptions=["stacks allow access to any element"],
                company_relevance=["tcs", "infosys"],
                supported_interactions=["discover", "visualize", "build"],
                estimated_minutes=20,
            ),
        ],
    ))

    # ── Topic: trees ──
    dsa_topics.append(TopicDefinition(
        id="dsa.trees",
        name="Trees",
        domain="dsa",
        atomic_skills=[
            AtomicSkill(
                id="dsa.trees",
                domain="dsa",
                topic="dsa.trees",
                concept="tree",
                atomic_skill="hierarchical parent-child structure",
                status="planned",
                prerequisite_skills=["dsa.recursion", "dsa.arrays"],
                learning_objectives=[
                    LearningObjective(
                        id="dsa.trees.obj.traversal",
                        statement="Distinguish pre-order, in-order, post-order, and level-order traversal.",
                        dimension="mechanism",
                        interaction_type="visualize",
                    ),
                    LearningObjective(
                        id="dsa.trees.obj.build",
                        statement="Implement tree traversal and path-sum problems.",
                        dimension="implementation",
                        interaction_type="build",
                        language_applicability=["python", "java", "cpp", "c"],
                    ),
                ],
                pattern_family="tree",
                misconceptions=["all trees are binary trees"],
                company_relevance=["amazon", "microsoft", "google"],
                supported_interactions=["visualize", "trace", "build"],
                estimated_minutes=30,
            ),
        ],
    ))

    # ── Topic: graphs ──
    dsa_topics.append(TopicDefinition(
        id="dsa.graph",
        name="Graphs",
        domain="dsa",
        atomic_skills=[
            AtomicSkill(
                id="dsa.graph",
                domain="dsa",
                topic="dsa.graph",
                concept="graph",
                atomic_skill="vertices and edges, arbitrary connectivity",
                status="planned",
                prerequisite_skills=["dsa.trees", "dsa.arrays"],
                learning_objectives=[
                    LearningObjective(
                        id="dsa.graph.obj.bfs_dfs",
                        statement="Distinguish BFS (layer-by-layer) from DFS (depth-first exploration).",
                        dimension="mechanism",
                        interaction_type="visualize",
                    ),
                    LearningObjective(
                        id="dsa.graph.obj.build",
                        statement="Implement BFS/DFS and shortest-path on unweighted graphs.",
                        dimension="implementation",
                        interaction_type="build",
                        language_applicability=["python", "java", "cpp", "c"],
                    ),
                ],
                pattern_family="graph",
                misconceptions=["BFS finds shortest path in weighted graphs"],
                company_relevance=["amazon", "microsoft", "google"],
                supported_interactions=["visualize", "trace", "build"],
                estimated_minutes=35,
            ),
        ],
    ))

    # ── Topic: dp ──
    dsa_topics.append(TopicDefinition(
        id="dsa.dp",
        name="Dynamic Programming",
        domain="dsa",
        atomic_skills=[
            AtomicSkill(
                id="dsa.dp",
                domain="dsa",
                topic="dsa.dp",
                concept="dynamic programming",
                atomic_skill="overlapping subproblems + optimal substructure",
                status="planned",
                prerequisite_skills=["dsa.recursion", "dsa.arrays"],
                learning_objectives=[
                    LearningObjective(
                        id="dsa.dp.obj.subproblem",
                        statement="Identify overlapping subproblems and optimal substructure in a problem.",
                        dimension="recognition",
                        interaction_type="discover",
                    ),
                    LearningObjective(
                        id="dsa.dp.obj.build",
                        statement="Implement a DP solution (top-down memoization or bottom-up table).",
                        dimension="implementation",
                        interaction_type="build",
                        language_applicability=["python", "java", "cpp", "c"],
                    ),
                ],
                pattern_family="dp",
                misconceptions=["DP is just recursion with a cache"],
                company_relevance=["amazon", "microsoft", "google"],
                supported_interactions=["discover", "build", "debug"],
                estimated_minutes=35,
            ),
        ],
    ))

    domains.append(DomainDefinition(
        id="dsa",
        name="Data Structures and Algorithms",
        topics=dsa_topics,
    ))

    # ═════════════════════════════════════════════════════════════════════
    # DOMAIN: aptitude — Quantitative Aptitude
    # ════════════════════════════════════════════════════════════════════
    aptitude_topics: List[TopicDefinition] = []

    # ── Topic: numerical_foundations ──
    aptitude_topics.append(TopicDefinition(
        id="aptitude.numerical_foundations",
        name="Numerical Foundations",
        domain="aptitude",
        atomic_skills=[
            AtomicSkill(
                id="aptitude.number_systems",
                domain="aptitude",
                topic="aptitude.numerical_foundations",
                concept="number system",
                atomic_skill="work with integers, decimals, and number properties",
                status="planned",
                prerequisite_skills=[],
                learning_objectives=[
                    LearningObjective(
                        id="aptitude.number_systems.obj.identify",
                        statement="Identify prime, composite, even, odd numbers.",
                        dimension="foundational_knowledge",
                        interaction_type="predict",
                    ),
                ],
                pattern_family="number_theory",
                misconceptions=["1 is a prime number", "all odd numbers are prime"],
                company_relevance=["tcs", "infosys", "wipro"],
                supported_interactions=["predict", "discover"],
                estimated_minutes=15,
            ),
            AtomicSkill(
                id="aptitude.divisibility_rules",
                domain="aptitude",
                topic="aptitude.numerical_foundations",
                concept="divisibility",
                atomic_skill="apply divisibility rules for 2, 3, 5, 9, 11",
                status="planned",
                prerequisite_skills=["aptitude.number_systems"],
                learning_objectives=[
                    LearningObjective(
                        id="aptitude.divisibility_rules.obj.apply",
                        statement="Determine divisibility without performing division.",
                        dimension="mechanism",
                        interaction_type="numerical",
                    ),
                ],
                pattern_family="divisibility",
                misconceptions=["divisibility by 11 uses alternating sum from left only"],
                company_relevance=["tcs", "infosys"],
                supported_interactions=["numerical"],
                estimated_minutes=15,
            ),
            AtomicSkill(
                id="aptitude.hcf_lcm",
                domain="aptitude",
                topic="aptitude.numerical_foundations",
                concept="hcf_lcm",
                atomic_skill="compute HCF and LCM of numbers",
                status="planned",
                prerequisite_skills=["aptitude.number_systems"],
                learning_objectives=[
                    LearningObjective(
                        id="aptitude.hcf_lcm.obj.compute",
                        statement="Find HCF and LCM using prime factorization.",
                        dimension="implementation",
                        interaction_type="build",
                    ),
                ],
                pattern_family="hcf_lcm",
                misconceptions=["HCF is always smaller than LCM", "LCM is just multiplication"],
                company_relevance=["tcs", "infosys", "wipro"],
                supported_interactions=["build"],
                estimated_minutes=20,
            ),
        ],
    ))

    # ── Topic: commercial_mathematics ──
    aptitude_topics.append(TopicDefinition(
        id="aptitude.commercial_math",
        name="Commercial Mathematics",
        domain="aptitude",
        atomic_skills=[
            AtomicSkill(
                id="aptitude.percentage_fundamentals",
                domain="aptitude",
                topic="aptitude.commercial_math",
                concept="percentage",
                atomic_skill="compute percentage change and percentage of a quantity",
                status="planned",
                prerequisite_skills=[],
                learning_objectives=[
                    LearningObjective(
                        id="aptitude.percentage_fundamentals.obj.compute",
                        statement="Compute percentage of a given quantity.",
                        dimension="foundational_knowledge",
                        interaction_type="numerical",
                    ),
                    LearningObjective(
                        id="aptitude.percentage_fundamentals.obj.visual",
                        statement="Visualize percentage as a fraction of 100 (bar model).",
                        dimension="mental_model",
                        interaction_type="visualize",
                    ),
                ],
                pattern_family="percentage",
                misconceptions=["percentage increase and decrease are symmetric"],
                company_relevance=["tcs", "infosys", "wipro", "accenture", "cognizant"],
                supported_interactions=["numerical", "visualize", "predict"],
                estimated_minutes=20,
            ),
            AtomicSkill(
                id="aptitude.successive_percentage",
                domain="aptitude",
                topic="aptitude.commercial_math",
                concept="successive_percentage",
                atomic_skill="apply multiple percentage changes sequentially",
                status="planned",
                prerequisite_skills=["aptitude.percentage_fundamentals"],
                learning_objectives=[
                    LearningObjective(
                        id="aptitude.successive_percentage.obj.apply",
                        statement="Compute net effect of two successive percentage changes.",
                        dimension="mechanism",
                        interaction_type="numerical",
                    ),
                ],
                pattern_family="successive_change",
                misconceptions=["+20% then -20% returns to original value"],
                company_relevance=["tcs", "infosys", "wipro"],
                supported_interactions=["numerical"],
                estimated_minutes=20,
            ),
            AtomicSkill(
                id="aptitude.profit_loss",
                domain="aptitude",
                topic="aptitude.commercial_math",
                concept="profit_loss",
                atomic_skill="compute profit, loss, and discount percentages",
                status="planned",
                prerequisite_skills=["aptitude.percentage_fundamentals"],
                learning_objectives=[
                    LearningObjective(
                        id="aptitude.profit_loss.obj.compute",
                        statement="Compute selling price from cost price and profit/loss %.",
                        dimension="implementation",
                        interaction_type="build",
                    ),
                ],
                pattern_family="profit_loss",
                misconceptions=["discount is computed on selling price"],
                company_relevance=["tcs", "infosys", "wipro"],
                supported_interactions=["build"],
                estimated_minutes=20,
            ),
            AtomicSkill(
                id="aptitude.simple_interest",
                domain="aptitude",
                topic="aptitude.commercial_math",
                concept="simple_interest",
                atomic_skill="compute simple interest and amount",
                status="planned",
                prerequisite_skills=["aptitude.percentage_fundamentals"],
                learning_objectives=[
                    LearningObjective(
                        id="aptitude.simple_interest.obj.compute",
                        statement="Apply SI = P×R×T/100 to find interest and amount.",
                        dimension="implementation",
                        interaction_type="build",
                    ),
                ],
                pattern_family="interest",
                misconceptions=["simple interest changes every year"],
                company_relevance=["tcs", "infosys", "wipro"],
                supported_interactions=["build"],
                estimated_minutes=20,
            ),
            AtomicSkill(
                id="aptitude.compound_interest",
                domain="aptitude",
                topic="aptitude.commercial_math",
                concept="compound_interest",
                atomic_skill="compute compound interest with compounding periods",
                status="planned",
                prerequisite_skills=["aptitude.simple_interest"],
                learning_objectives=[
                    LearningObjective(
                        id="aptitude.compound_interest.obj.compute",
                        statement="Apply CI formula with annual/half-yearly/quarterly compounding.",
                        dimension="implementation",
                        interaction_type="build",
                    ),
                ],
                pattern_family="compound_growth",
                misconceptions=["CI and SI are the same for one year"],
                company_relevance=["tcs", "infosys", "wipro"],
                supported_interactions=["build"],
                estimated_minutes=25,
            ),
        ],
    ))

    # ── Topic: work_and_motion ──
    aptitude_topics.append(TopicDefinition(
        id="aptitude.work_motion",
        name="Work, Time and Motion",
        domain="aptitude",
        atomic_skills=[
            AtomicSkill(
                id="aptitude.work_rate",
                domain="aptitude",
                topic="aptitude.work_motion",
                concept="work_rate",
                atomic_skill="compute work done and time taken",
                status="planned",
                prerequisite_skills=[],
                learning_objectives=[
                    LearningObjective(
                        id="aptitude.work_rate.obj.compute",
                        statement="If A can do work in N days, compute 1-day work.",
                        dimension="foundational_knowledge",
                        interaction_type="numerical",
                    ),
                ],
                pattern_family="work_rate",
                misconceptions=["more workers always means proportionally less time"],
                company_relevance=["tcs", "infosys", "wipro"],
                supported_interactions=["numerical"],
                estimated_minutes=20,
            ),
            AtomicSkill(
                id="aptitude.combined_work",
                domain="aptitude",
                topic="aptitude.work_motion",
                concept="combined_work",
                atomic_skill="compute combined work rate of multiple workers",
                status="planned",
                prerequisite_skills=["aptitude.work_rate"],
                learning_objectives=[
                    LearningObjective(
                        id="aptitude.combined_work.obj.compute",
                        statement="Find time taken when A and B work together.",
                        dimension="implementation",
                        interaction_type="build",
                    ),
                ],
                pattern_family="combined_work",
                misconceptions=["combined rate is sum of times, not rates"],
                company_relevance=["tcs", "infosys"],
                supported_interactions=["build"],
                estimated_minutes=20,
            ),
            AtomicSkill(
                id="aptitude.pipes_cisterns",
                domain="aptitude",
                topic="aptitude.work_motion",
                concept="pipes_cisterns",
                atomic_skill="model filling and emptying cisterns",
                status="planned",
                prerequisite_skills=["aptitude.combined_work"],
                learning_objectives=[
                    LearningObjective(
                        id="aptitude.pipes_cisterns.obj.model",
                        statement="Model inlet and outlet pipes working together.",
                        dimension="mechanism",
                        interaction_type="numerical",
                    ),
                ],
                pattern_family="pipes_cisterns",
                misconceptions=["outlet pipe fills the cistern"],
                company_relevance=["tcs", "infosys"],
                supported_interactions=["numerical"],
                estimated_minutes=20,
            ),
            AtomicSkill(
                id="aptitude.relative_speed",
                domain="aptitude",
                topic="aptitude.work_motion",
                concept="relative_speed",
                atomic_skill="compute relative speed in motion problems",
                status="planned",
                prerequisite_skills=[],
                learning_objectives=[
                    LearningObjective(
                        id="aptitude.relative_speed.obj.compute",
                        statement="Compute relative speed for same/opposite direction motion.",
                        dimension="mechanism",
                        interaction_type="numerical",
                    ),
                ],
                pattern_family="relative_motion",
                misconceptions=["relative speed is always sum of speeds"],
                company_relevance=["tcs", "infosys", "wipro"],
                supported_interactions=["numerical"],
                estimated_minutes=20,
            ),
        ],
    ))

    # ── Topic: advanced_numerical_reasoning ──
    aptitude_topics.append(TopicDefinition(
        id="aptitude.advanced_reasoning",
        name="Advanced Numerical Reasoning",
        domain="aptitude",
        atomic_skills=[
            AtomicSkill(
                id="aptitude.probability",
                domain="aptitude",
                topic="aptitude.advanced_reasoning",
                concept="probability",
                atomic_skill="compute probability of events",
                status="planned",
                prerequisite_skills=["aptitude.permutations_combinations"],
                learning_objectives=[
                    LearningObjective(
                        id="aptitude.probability.obj.compute",
                        statement="Compute probability of simple and compound events.",
                        dimension="implementation",
                        interaction_type="numerical",
                    ),
                ],
                pattern_family="probability",
                misconceptions=["probability can be greater than 1", "all outcomes are equally likely"],
                company_relevance=["tcs", "infosys", "wipro"],
                supported_interactions=["numerical"],
                estimated_minutes=25,
            ),
            AtomicSkill(
                id="aptitude.permutations_combinations",
                domain="aptitude",
                topic="aptitude.advanced_reasoning",
                concept="permutation_combination",
                atomic_skill="count arrangements and selections",
                status="planned",
                prerequisite_skills=["aptitude.number_systems"],
                learning_objectives=[
                    LearningObjective(
                        id="aptitude.permutations_combinations.obj.count",
                        statement="Distinguish permutations from combinations and count them.",
                        dimension="mechanism",
                        interaction_type="build",
                    ),
                ],
                pattern_family="counting",
                misconceptions=["order always matters", "combination is just a subset"],
                company_relevance=["tcs", "infosys", "wipro"],
                supported_interactions=["build"],
                estimated_minutes=25,
            ),
            AtomicSkill(
                id="aptitude.data_interpretation",
                domain="aptitude",
                topic="aptitude.advanced_reasoning",
                concept="data_interpretation",
                atomic_skill="read and interpret tables, charts, graphs",
                status="planned",
                prerequisite_skills=["aptitude.percentage_fundamentals"],
                learning_objectives=[
                    LearningObjective(
                        id="aptitude.data_interpretation.obj.read",
                        statement="Extract data from tables and answer questions.",
                        dimension="recognition",
                        interaction_type="discover",
                    ),
                ],
                pattern_family="data_interpretation",
                misconceptions=["the first row is always the header", "visual scale doesn't matter"],
                company_relevance=["tcs", "infosys", "wipro", "accenture"],
                supported_interactions=["discover"],
                estimated_minutes=25,
            ),
        ],
    ))
    domains.append(DomainDefinition(
        id="aptitude",
        name="Quantitative Aptitude",
        topics=aptitude_topics,
    ))

    # ═════════════════════════════════════════════════════════════════════
    # DOMAIN: reasoning — Logical Reasoning
    # ════════════════════════════════════════════════════════════════════
    reasoning_topics: List[TopicDefinition] = []

    # ── Topic: series_and_analogies ──
    reasoning_topics.append(TopicDefinition(
        id="reasoning.series",
        name="Series and Analogies",
        domain="reasoning",
        atomic_skills=[
            AtomicSkill(
                id="reasoning.series",
                domain="reasoning",
                topic="reasoning.series",
                concept="series",
                atomic_skill="recognize patterns in number and letter series",
                status="planned",
                prerequisite_skills=[],
                learning_objectives=[
                    LearningObjective(
                        id="reasoning.series.obj.recognize",
                        statement="Identify the rule governing a series.",
                        dimension="recognition",
                        interaction_type="discover",
                    ),
                ],
                pattern_family="sequence_recognition",
                misconceptions=["every series follows arithmetic progression"],
                company_relevance=["tcs", "infosys", "wipro", "accenture", "cognizant"],
                supported_interactions=["discover", "predict"],
                estimated_minutes=20,
            ),
            AtomicSkill(
                id="reasoning.analogies",
                domain="reasoning",
                topic="reasoning.series",
                concept="analogy",
                atomic_skill="identify relationships between pairs of terms",
                status="planned",
                prerequisite_skills=["reasoning.series"],
                learning_objectives=[
                    LearningObjective(
                        id="reasoning.analogies.obj.complete",
                        statement="Complete an analogy given the relationship type.",
                        dimension="mechanism",
                        interaction_type="predict",
                    ),
                ],
                pattern_family="analogy_recognition",
                misconceptions=["analogies are only about word meanings"],
                company_relevance=["tcs", "infosys", "wipro"],
                supported_interactions=["predict"],
                estimated_minutes=20,
            ),
        ],
    ))

    # ── Topic: coding_decoding ──
    reasoning_topics.append(TopicDefinition(
        id="reasoning.coding_decoding",
        name="Coding-Decoding",
        domain="reasoning",
        atomic_skills=[
            AtomicSkill(
                id="reasoning.coding_decoding",
                domain="reasoning",
                topic="reasoning.coding_decoding",
                concept="code",
                atomic_skill="encode and decode messages using rules",
                status="planned",
                prerequisite_skills=[],
                learning_objectives=[
                    LearningObjective(
                        id="reasoning.coding_decoding.obj.decode",
                        statement="Decode a message given the encoding rule.",
                        dimension="mechanism",
                        interaction_type="trace",
                    ),
                ],
                pattern_family="deductive_elimination",
                misconceptions=["coding-decoding rules are always consistent across problems"],
                company_relevance=["tcs", "infosys", "wipro"],
                supported_interactions=["trace", "predict"],
                estimated_minutes=20,
            ),
        ],
    ))

    # ── Topic: blood_relations ──
    reasoning_topics.append(TopicDefinition(
        id="reasoning.blood_relations",
        name="Blood Relations",
        domain="reasoning",
        atomic_skills=[
            AtomicSkill(
                id="reasoning.blood_relations",
                domain="reasoning",
                topic="reasoning.blood_relations",
                concept="relationship",
                atomic_skill="deduce family relationships from descriptions",
                status="planned",
                prerequisite_skills=[],
                learning_objectives=[
                    LearningObjective(
                        id="reasoning.blood_relations.obj.deduce",
                        statement="Determine how two people are related from a description.",
                        dimension="mechanism",
                        interaction_type="constraint",
                    ),
                ],
                pattern_family="relationship_deduction",
                misconceptions=["all gender terms are explicit in the description"],
                company_relevance=["tcs", "infosys", "wipro", "accenture", "cognizant"],
                supported_interactions=["constraint"],
                estimated_minutes=20,
            ),
        ],
    ))

    # ── Topic: direction_sense ──
    reasoning_topics.append(TopicDefinition(
        id="reasoning.direction_sense",
        name="Direction Sense",
        domain="reasoning",
        atomic_skills=[
            AtomicSkill(
                id="reasoning.direction_sense",
                domain="reasoning",
                topic="reasoning.direction_sense",
                concept="direction",
                atomic_skill="track movement and final direction/position",
                status="planned",
                prerequisite_skills=[],
                learning_objectives=[
                    LearningObjective(
                        id="reasoning.direction_sense.obj.track",
                        statement="Track movement steps and determine final direction.",
                        dimension="mechanism",
                        interaction_type="visualize",
                    ),
                ],
                pattern_family="spatial_relationships",
                misconceptions=["left and right are absolute, not relative"],
                company_relevance=["tcs", "infosys", "wipro"],
                supported_interactions=["visualize"],
                estimated_minutes=20,
            ),
        ],
    ))

    # ── Topic: seating_arrangements ──
    reasoning_topics.append(TopicDefinition(
        id="reasoning.seating_arrangements",
        name="Seating Arrangements",
        domain="reasoning",
        atomic_skills=[
            AtomicSkill(
                id="reasoning.seating_arrangements",
                domain="reasoning",
                topic="reasoning.seating_arrangements",
                concept="arrangement",
                atomic_skill="place entities satisfying positional constraints",
                status="planned",
                prerequisite_skills=["reasoning.constraint_satisfaction"],
                learning_objectives=[
                    LearningObjective(
                        id="reasoning.seating_arrangements.obj.place",
                        statement="Place people in seats satisfying all given constraints.",
                        dimension="implementation",
                        interaction_type="constraint",
                    ),
                ],
                pattern_family="arrangement_construction",
                misconceptions=["constraints must be applied in the order given"],
                company_relevance=["tcs", "infosys", "wipro", "accenture"],
                supported_interactions=["constraint"],
                estimated_minutes=25,
            ),
        ],
    ))

    # ── Topic: syllogisms ──
    reasoning_topics.append(TopicDefinition(
        id="reasoning.syllogisms",
        name="Syllogisms",
        domain="reasoning",
        atomic_skills=[
            AtomicSkill(
                id="reasoning.syllogisms",
                domain="reasoning",
                topic="reasoning.syllogisms",
                concept="syllogism",
                atomic_skill="draw conclusions from two premises",
                status="planned",
                prerequisite_skills=["reasoning.constraint_satisfaction"],
                learning_objectives=[
                    LearningObjective(
                        id="reasoning.syllogisms.obj.conclude",
                        statement="Determine which conclusions logically follow from premises.",
                        dimension="correctness",
                        interaction_type="constraint",
                    ),
                ],
                pattern_family="logical_implication",
                misconceptions=["if A implies B, then B implies A"],
                company_relevance=["tcs", "infosys", "wipro"],
                supported_interactions=["constraint"],
                estimated_minutes=20,
            ),
        ],
    ))

    # ── Topic: constraint_satisfaction ──
    reasoning_topics.append(TopicDefinition(
        id="reasoning.constraint_satisfaction",
        name="Constraint Satisfaction",
        domain="reasoning",
        atomic_skills=[
            AtomicSkill(
                id="reasoning.constraint_satisfaction",
                domain="reasoning",
                topic="reasoning.constraint_satisfaction",
                concept="constraint",
                atomic_skill="apply constraints to eliminate impossible options",
                status="planned",
                prerequisite_skills=[],
                learning_objectives=[
                    LearningObjective(
                        id="reasoning.constraint_satisfaction.obj.apply",
                        statement="Apply a set of constraints to eliminate impossible arrangements.",
                        dimension="mechanism",
                        interaction_type="constraint",
                    ),
                ],
                pattern_family="constraint_satisfaction",
                misconceptions=["all constraints must be used in order given"],
                company_relevance=["tcs", "infosys", "wipro", "accenture", "cognizant"],
                supported_interactions=["constraint", "discover"],
                estimated_minutes=20,
            ),
        ],
    ))

    domains.append(DomainDefinition(
        id="reasoning",
        name="Logical Reasoning",
        topics=reasoning_topics,
    ))

    # ═════════════════════════════════════════════════════════════════════
    # DOMAIN: verbal — Verbal Ability
    # ════════════════════════════════════════════════════════════════════
    verbal_topics: List[TopicDefinition] = []
    verbal_topics.append(TopicDefinition(
        id="verbal.grammar",
        name="Grammar and Sentence Construction",
        domain="verbal",
        atomic_skills=[
            AtomicSkill(
                id="verbal.grammar",
                domain="verbal",
                topic="verbal.grammar",
                concept="sentence structure",
                atomic_skill="construct grammatically correct sentences in context",
                status="planned",
                prerequisite_skills=[],
                learning_objectives=[
                    LearningObjective(
                        id="verbal.grammar.obj.correct",
                        statement="Identify and correct grammatical errors in workplace sentences.",
                        dimension="recognition",
                        interaction_type="predict",
                    ),
                ],
                pattern_family="grammar",
                misconceptions=["longer sentences are always more formal"],
                company_relevance=["tcs", "infosys", "wipro", "accenture", "cognizant"],
                supported_interactions=["predict", "discover"],
                estimated_minutes=15,
            ),
        ],
    ))
    domains.append(DomainDefinition(
        id="verbal",
        name="Verbal Ability",
        topics=verbal_topics,
    ))

    # ═════════════════════════════════════════════════════════════════════
    # DOMAIN: pseudocode — Pseudocode and Programming Logic
    # ════════════════════════════════════════════════════════════════════
    pseudocode_topics: List[TopicDefinition] = []
    pseudocode_topics.append(TopicDefinition(
        id="pseudocode.tracing",
        name="Execution Tracing and Output Prediction",
        domain="pseudocode",
        atomic_skills=[
            AtomicSkill(
                id="pseudocode.tracing",
                domain="pseudocode",
                topic="pseudocode.tracing",
                concept="trace",
                atomic_skill="step through code and predict output without executing",
                status="planned",
                prerequisite_skills=["coding.variables", "coding.conditions", "coding.loops"],
                learning_objectives=[
                    LearningObjective(
                        id="pseudocode.tracing.obj.predict",
                        statement="Trace variable values line by line and predict final output.",
                        dimension="mechanism",
                        interaction_type="trace",
                    ),
                    LearningObjective(
                        id="pseudocode.tracing.obj.off_by_one",
                        statement="Recognize off-by-one errors in loop boundaries.",
                        dimension="failure_conditions",
                        interaction_type="debug",
                    ),
                ],
                pattern_family="execution_trace",
                misconceptions=["tracing is the same as running the code"],
                company_relevance=["tcs", "infosys", "wipro", "accenture", "cognizant"],
                supported_interactions=["trace", "predict", "debug"],
                estimated_minutes=25,
            ),
        ],
    ))
    domains.append(DomainDefinition(
        id="pseudocode",
        name="Pseudocode and Programming Logic",
        topics=pseudocode_topics,
    ))

    # ═════════════════════════════════════════════════════════════════════
    # DOMAIN: sql — SQL and DBMS
    # ════════════════════════════════════════════════════════════════════
    sql_topics: List[TopicDefinition] = []
    sql_topics.append(TopicDefinition(
        id="sql.queries",
        name="SQL Queries",
        domain="sql",
        atomic_skills=[
            AtomicSkill(
                id="sql.queries",
                domain="sql",
                topic="sql.queries",
                concept="select",
                atomic_skill="retrieve and transform relational data",
                status="planned",
                prerequisite_skills=[],
                learning_objectives=[
                    LearningObjective(
                        id="sql.queries.obj.select",
                        statement="Write SELECT queries with WHERE, ORDER BY, and LIMIT.",
                        dimension="implementation",
                        interaction_type="sql",
                    ),
                    LearningObjective(
                        id="sql.queries.obj.join",
                        statement="Combine tables with INNER and LEFT JOIN.",
                        dimension="mechanism",
                        interaction_type="sql",
                    ),
                ],
                pattern_family="relational_query",
                misconceptions=["JOIN always produces one row per left-table row"],
                company_relevance=["tcs", "infosys", "wipro", "accenture"],
                supported_interactions=["sql", "discover", "build"],
                estimated_minutes=25,
            ),
        ],
    ))
    domains.append(DomainDefinition(
        id="sql",
        name="SQL and DBMS",
        topics=sql_topics,
    ))

    # ═════════════════════════════════════════════════════════════════════
    # DOMAIN: cs_fundamentals — Core Computer Science
    # ════════════════════════════════════════════════════════════════════
    cs_topics: List[TopicDefinition] = []
    cs_topics.append(TopicDefinition(
        id="cs_fundamentals.complexity",
        name="Complexity Analysis",
        domain="cs_fundamentals",
        atomic_skills=[
            AtomicSkill(
                id="cs_fundamentals.complexity",
                domain="cs_fundamentals",
                topic="cs_fundamentals.complexity",
                concept="big_o",
                atomic_skill="analyze time and space complexity",
                status="planned",
                prerequisite_skills=["coding.loops", "dsa.arrays"],
                learning_objectives=[
                    LearningObjective(
                        id="cs_fundamentals.complexity.obj.compare",
                        statement="Compare growth rates: constant, logarithmic, linear, quadratic, exponential.",
                        dimension="conceptual_intuition",
                        interaction_type="discover",
                    ),
                    LearningObjective(
                        id="cs_fundamentals.complexity.obj.analyze",
                        statement="Determine Big-O of a given algorithm from its structure.",
                        dimension="complexity",
                    ),
                ],
                pattern_family="complexity",
                misconceptions=["Big-O measures exact runtime in seconds"],
                company_relevance=["amazon", "microsoft", "google", "tcs", "infosys"],
                supported_interactions=["discover", "numerical", "predict"],
                estimated_minutes=20,
            ),
            AtomicSkill(
                id="cs_fundamentals.operating_systems",
                domain="cs_fundamentals",
                topic="cs_fundamentals.complexity",
                concept="os",
                atomic_skill="understand OS role in managing resources",
                status="planned",
                prerequisite_skills=["coding.memory_model"],
                learning_objectives=[
                    LearningObjective(
                        id="cs_fundamentals.operating_systems.obj.role",
                        statement="The OS manages CPU, memory, and I/O resources.",
                        dimension="foundational_knowledge",
                        interaction_type="discover",
                    ),
                ],
                pattern_family="resource_management",
                misconceptions=["the OS runs applications directly", "OS is the same as kernel"],
                company_relevance=["tcs", "infosys", "wipro"],
                supported_interactions=["discover"],
                estimated_minutes=20,
            ),
            AtomicSkill(
                id="cs_fundamentals.cpu_memory_hierarchy",
                domain="cs_fundamentals",
                topic="cs_fundamentals.complexity",
                concept="hierarchy",
                atomic_skill="understand CPU registers, cache, RAM, storage",
                status="planned",
                prerequisite_skills=["coding.memory_model"],
                learning_objectives=[
                    LearningObjective(
                        id="cs_fundamentals.cpu_memory_hierarchy.obj.levels",
                        statement="Distinguish registers, cache, RAM, and disk by speed and capacity.",
                        dimension="foundational_knowledge",
                        interaction_type="discover",
                    ),
                ],
                pattern_family="hierarchy",
                misconceptions=["RAM is faster than cache", "storage is volatile"],
                company_relevance=["tcs", "infosys", "wipro"],
                supported_interactions=["discover"],
                estimated_minutes=20,
            ),
        ],
    ))
    domains.append(DomainDefinition(
        id="cs_fundamentals",
        name="Core Computer Science",
        topics=cs_topics,
    ))

    # ═════════════════════════════════════════════════════════════════════
    # DOMAIN: internet — Internet Foundations
    # ════════════════════════════════════════════════════════════════════
    internet_topics: List[TopicDefinition] = []
    internet_topics.append(TopicDefinition(
        id="internet.client_server",
        name="Client-Server Interaction",
        domain="internet",
        atomic_skills=[
            AtomicSkill(
                id="internet.client_server",
                domain="internet",
                topic="internet.client_server",
                concept="http",
                atomic_skill="browser-to-server request and response",
                status="planned",
                prerequisite_skills=[],
                learning_objectives=[
                    LearningObjective(
                        id="internet.client_server.obj.request",
                        statement="Trace an HTTP request from browser to server and back.",
                        dimension="mental_model",
                        interaction_type="network_sim",
                    ),
                ],
                pattern_family="request_response",
                misconceptions=["the server pushes data to the browser without a request"],
                company_relevance=["tcs", "infosys", "wipro"],
                supported_interactions=["network_sim", "discover"],
                estimated_minutes=20,
            ),
        ],
    ))
    domains.append(DomainDefinition(
        id="internet",
        name="Internet Foundations",
        topics=internet_topics,
    ))

    # ═════════════════════════════════════════════════════════════════════
    # DOMAIN: interview — Placement and Interview Skills
    # ════════════════════════════════════════════════════════════════════
    interview_topics: List[TopicDefinition] = []
    interview_topics.append(TopicDefinition(
        id="interview.technical",
        name="Technical Interview Skills",
        domain="interview",
        atomic_skills=[
            AtomicSkill(
                id="interview.technical",
                domain="interview",
                topic="interview.technical",
                concept="explanation",
                atomic_skill="explain a solution and its trade-offs clearly",
                status="planned",
                prerequisite_skills=["dsa.arrays"],
                learning_objectives=[
                    LearningObjective(
                        id="interview.technical.obj.explain",
                        statement="Walk through a solution step by step, stating complexity and trade-offs.",
                        dimension="independent_application",
                        interaction_type="discover",
                    ),
                ],
                pattern_family="interview_explanation",
                misconceptions=["giving the correct answer is enough"],
                company_relevance=["amazon", "microsoft", "google", "tcs", "infosys"],
                supported_interactions=["discover"],
                estimated_minutes=20,
            ),
        ],
    ))
    domains.append(DomainDefinition(
        id="interview",
        name="Placement and Interview Skills",
        topics=interview_topics,
    ))

    # ═════════════════════════════════════════════════════════════════════
    # DOMAIN: computational_thinking — Language-Independent Problem Solving
    # ════════════════════════════════════════════════════════════════════
    ct_topics: List[TopicDefinition] = []
    ct_topics.append(TopicDefinition(
        id="computational_thinking.foundations",
        name="Computational Thinking Foundations",
        domain="computational_thinking",
        atomic_skills=[
            AtomicSkill(
                id="computational_thinking.problem_decomposition",
                domain="computational_thinking",
                topic="computational_thinking.foundations",
                concept="problem decomposition",
                atomic_skill="break a problem into smaller sub-problems",
                status="published",
                lesson_ids=["computational_thinking.decomposition_abstraction.01"],
                prerequisite_skills=[],
                learning_objectives=[
                    LearningObjective(
                        id="computational_thinking.problem_decomposition.obj.split",
                        statement="Break a big problem into smaller, solvable parts.",
                        dimension="foundational_knowledge",
                        instructional_intent="discover",
                        widget_id="decision_card",
                    ),
                    LearningObjective(
                        id="computational_thinking.problem_decomposition.obj.apply",
                        statement="Given a word problem, identify independent sub-tasks.",
                        dimension="implementation",
                        interaction_type="build",
                    ),
                ],
                pattern_family="decomposition",
                misconceptions=["a big problem must be solved all at once", "all sub-problems are equal size"],
                company_relevance=["tcs", "infosys", "wipro", "accenture", "cognizant"],
                supported_interactions=["discover", "construct", "transfer"],
                estimated_minutes=20,
            ),
            AtomicSkill(
                id="computational_thinking.algorithmic_thinking",
                domain="computational_thinking",
                topic="computational_thinking.foundations",
                concept="algorithmic thinking",
                atomic_skill="express a solution as a precise sequence of steps",
                status="published",
                lesson_ids=[
                    "computational_thinking.what_computers_execute.01",
                    "computational_thinking.input_processing_output.01",
                ],
                prerequisite_skills=["computational_thinking.problem_decomposition"],
                learning_objectives=[
                    LearningObjective(
                        id="computational_thinking.algorithmic_thinking.obj.steps",
                        statement="Express a solution as an ordered sequence of instructions.",
                        dimension="foundational_knowledge",
                        instructional_intent="discover",
                        widget_id="decision_card",
                    ),
                    LearningObjective(
                        id="computational_thinking.algorithmic_thinking.obj.ipo",
                        statement="Identify input, processing, and output in a problem.",
                        dimension="foundational_knowledge",
                        instructional_intent="discover",
                        widget_id="decision_card",
                    ),
                ],
                pattern_family="sequence",
                misconceptions=["a program is the same as the hardware it runs on", "algorithms are only for computers"],
                company_relevance=["tcs", "infosys", "wipro"],
                supported_interactions=["discover", "predict", "construct"],
                estimated_minutes=15,
            ),
            AtomicSkill(
                id="computational_thinking.pattern_recognition",
                domain="computational_thinking",
                topic="computational_thinking.foundations",
                concept="pattern recognition",
                atomic_skill="recognize repeated structure in problems",
                status="published",
                lesson_ids=["computational_thinking.pattern_recognition.01"],
                prerequisite_skills=[],
                learning_objectives=[
                    LearningObjective(
                        id="computational_thinking.pattern_recognition.obj.recognize",
                        statement="Notice that a new problem resembles a solved one.",
                        dimension="recognition",
                        instructional_intent="discover",
                        widget_id="decision_card",
                    ),
                ],
                pattern_family="pattern",
                misconceptions=["every problem is completely unique"],
                company_relevance=["tcs", "infosys", "wipro"],
                supported_interactions=["discover", "predict", "transfer"],
                estimated_minutes=15,
            ),
            AtomicSkill(
                id="computational_thinking.flowcharts",
                domain="computational_thinking",
                topic="computational_thinking.foundations",
                concept="flowchart",
                atomic_skill="draw steps as boxes and arrows",
                status="published",
                lesson_ids=["computational_thinking.pseudocode_flowcharts.01"],
                prerequisite_skills=["computational_thinking.algorithmic_thinking"],
                learning_objectives=[
                    LearningObjective(
                        id="computational_thinking.flowcharts.obj.order",
                        statement="Order flowchart steps from start to end.",
                        dimension="mechanism",
                        instructional_intent="construct",
                        widget_id="parsons_puzzle",
                    ),
                ],
                pattern_family="flowchart",
                misconceptions=["flowcharts and pseudocode are unrelated"],
                company_relevance=["tcs", "infosys", "wipro"],
                supported_interactions=["discover", "construct"],
                estimated_minutes=15,
            ),
            AtomicSkill(
                id="computational_thinking.debugging_approach",
                domain="computational_thinking",
                topic="computational_thinking.foundations",
                concept="debugging",
                atomic_skill="find and fix the root cause of an error",
                status="published",
                lesson_ids=["computational_thinking.testing_debugging.01"],
                prerequisite_skills=["coding.variables"],
                learning_objectives=[
                    LearningObjective(
                        id="computational_thinking.debugging_approach.obj.root_cause",
                        statement="Find the real cause of an error instead of guessing.",
                        dimension="debugging",
                        instructional_intent="debug",
                        widget_id="decision_card",
                    ),
                ],
                pattern_family="debugging",
                misconceptions=["debugging means changing random lines"],
                company_relevance=["tcs", "infosys", "wipro"],
                supported_interactions=["discover", "debug", "transfer"],
                estimated_minutes=15,
            ),
            AtomicSkill(
                id="computational_thinking.complexity_awareness",
                domain="computational_thinking",
                topic="computational_thinking.foundations",
                concept="complexity",
                atomic_skill="reason about how work grows with input size",
                status="published",
                lesson_ids=["computational_thinking.operation_counting.01"],
                prerequisite_skills=["coding.loops"],
                learning_objectives=[
                    LearningObjective(
                        id="computational_thinking.complexity_awareness.obj.count",
                        statement="Count how many operations an algorithm performs.",
                        dimension="complexity",
                        instructional_intent="discover",
                        widget_id="numerical_entry",
                    ),
                ],
                pattern_family="complexity",
                misconceptions=["more input always means the same amount of work"],
                company_relevance=["tcs", "infosys", "wipro"],
                supported_interactions=["discover", "predict", "transfer"],
                estimated_minutes=15,
            ),
        ],
    ))
    domains.append(DomainDefinition(
        id="computational_thinking",
        name="Computational Thinking",
        topics=ct_topics,
    ))

    # ═════════════════════════════════════════════════════════════════════
    # DOMAIN: c — C Programming Language
    # ════════════════════════════════════════════════════════════════════
    c_topics: List[TopicDefinition] = []
    c_topics.append(TopicDefinition(
        id="c.memory",
        name="Memory and Pointers",
        domain="c",
        atomic_skills=[
            AtomicSkill(
                id="c.pointers",
                domain="c",
                topic="c.memory",
                concept="pointer",
                atomic_skill="store and manipulate memory addresses",
                status="planned",
                prerequisite_skills=["coding.variables", "coding.memory_model"],
                simulation_engine_id="c_memory_v1",
                learning_objectives=[
                    LearningObjective(
                        id="c.pointers.obj.address",
                        statement="A pointer holds a memory address, not a value directly.",
                        dimension="mental_model",
                        instructional_intent="discover",
                        widget_id="decision_card",
                        frontend_step_type="explain",
                    ),
                    LearningObjective(
                        id="c.pointers.obj.dereference",
                        statement="Dereference a pointer to access the value at its address.",
                        dimension="mechanism",
                        instructional_intent="predict",
                        widget_id="execution_stepper",
                        frontend_step_type="predict_output",
                        simulation_engine_id="c_memory_v1",
                    ),
                ],
                pattern_family="indirection",
                misconceptions=["a pointer and the value it points to are the same", "NULL and 0 are interchangeable"],
                company_relevance=["tcs", "infosys", "wipro"],
                supported_intents=["discover", "predict", "construct", "debug"],
                supported_widgets=["execution_stepper", "decision_card"],
                estimated_minutes=25,
            ),
        ],
    ))
    domains.append(DomainDefinition(
        id="c",
        name="C Programming Language",
        topics=c_topics,
    ))

    # ═════════════════════════════════════════════════════════════════════
    # DOMAIN: cpp — C++ Programming Language
    # ════════════════════════════════════════════════════════════════════
    cpp_topics: List[TopicDefinition] = []
    cpp_topics.append(TopicDefinition(
        id="cpp.oop",
        name="Object-Oriented Programming",
        domain="cpp",
        atomic_skills=[
            AtomicSkill(
                id="cpp.classes_objects",
                domain="cpp",
                topic="cpp.oop",
                concept="class",
                atomic_skill="define a class with data members and member functions",
                status="planned",
                prerequisite_skills=["coding.classes", "coding.encapsulation"],
                learning_objectives=[
                    LearningObjective(
                        id="cpp.classes_objects.obj.define",
                        statement="Define a C++ class with private data and public methods.",
                        dimension="implementation",
                        interaction_type="build",
                        language_applicability=["cpp"],
                    ),
                ],
                pattern_family="encapsulation",
                misconceptions=["struct and class are identical in C++", "all members should be public"],
                company_relevance=["amazon", "microsoft", "adobe"],
                supported_interactions=["build", "debug"],
                estimated_minutes=25,
            ),
        ],
    ))
    domains.append(DomainDefinition(
        id="cpp",
        name="C++ Programming Language",
        topics=cpp_topics,
    ))

    # ═════════════════════════════════════════════════════════════════════
    # DOMAIN: python — Python Programming Language
    # ════════════════════════════════════════════════════════════════════
    python_topics: List[TopicDefinition] = []
    python_topics.append(TopicDefinition(
        id="python.references",
        name="Object References and Mutability",
        domain="python",
        atomic_skills=[
            AtomicSkill(
                id="python.object_references",
                domain="python",
                topic="python.references",
                concept="reference",
                atomic_skill="variables refer to objects, not contain them",
                status="planned",
                prerequisite_skills=["coding.variables", "coding.types"],
                learning_objectives=[
                    LearningObjective(
                        id="python.object_references.obj.reference",
                        statement="Python variables are names bound to objects, not boxes holding values.",
                        dimension="mental_model",
                        interaction_type="visualize",
                    ),
                    LearningObjective(
                        id="python.object_references.obj.mutation",
                        statement="Predict mutation effects when multiple names refer to the same object.",
                        dimension="mechanism",
                        interaction_type="trace",
                        language_applicability=["python"],
                    ),
                ],
                pattern_family="reference_semantics",
                misconceptions=["Python variables work like C variables", "assignment copies the object"],
                company_relevance=["tcs", "infosys", "wipro", "accenture"],
                supported_interactions=["visualize", "trace", "predict"],
                estimated_minutes=20,
            ),
        ],
    ))
    domains.append(DomainDefinition(
        id="python",
        name="Python Programming Language",
        topics=python_topics,
    ))

    # ═════════════════════════════════════════════════════════════════════
    # DOMAIN: java — Java Programming Language
    # ════════════════════════════════════════════════════════════════════
    java_topics: List[TopicDefinition] = []
    java_topics.append(TopicDefinition(
        id="java.jvm",
        name="JVM and Runtime",
        domain="java",
        atomic_skills=[
            AtomicSkill(
                id="java.jvm_architecture",
                domain="java",
                topic="java.jvm",
                concept="jvm",
                atomic_skill="understand JVM architecture and bytecode execution",
                status="planned",
                prerequisite_skills=["coding.memory_model"],
                learning_objectives=[
                    LearningObjective(
                        id="java.jvm_architecture.obj.what",
                        statement="Java compiles to bytecode executed by the JVM, not directly to machine code.",
                        dimension="foundational_knowledge",
                        interaction_type="discover",
                    ),
                ],
                pattern_family="virtual_machine",
                misconceptions=["Java is interpreted like Python", "JVM and JRE are the same"],
                company_relevance=["tcs", "infosys", "wipro", "accenture"],
                supported_interactions=["discover"],
                estimated_minutes=20,
            ),
        ],
    ))
    domains.append(DomainDefinition(
        id="java",
        name="Java Programming Language",
        topics=java_topics,
    ))

    # ═════════════════════════════════════════════════════════════════════
    # DOMAIN: os — Operating Systems
    # ════════════════════════════════════════════════════════════════════
    os_topics: List[TopicDefinition] = []
    os_topics.append(TopicDefinition(
        id="os.scheduling",
        name="Process Scheduling",
        domain="os",
        atomic_skills=[
            AtomicSkill(
                id="os.process_scheduling",
                domain="os",
                topic="os.scheduling",
                concept="scheduler",
                atomic_skill="OS decides which process runs on the CPU",
                status="planned",
                prerequisite_skills=["cs_fundamentals.operating_systems"],
                learning_objectives=[
                    LearningObjective(
                        id="os.process_scheduling.obj.fcfs",
                        statement="Compare FCFS, SJF, Round Robin, and Priority scheduling.",
                        dimension="mechanism",
                        interaction_type="visualize",
                    ),
                ],
                pattern_family="scheduling",
                misconceptions=["Round Robin is always best", "scheduling has no overhead"],
                company_relevance=["tcs", "infosys", "wipro"],
                supported_interactions=["visualize", "discover"],
                estimated_minutes=25,
            ),
        ],
    ))
    domains.append(DomainDefinition(
        id="os",
        name="Operating Systems",
        topics=os_topics,
    ))

    # ═════════════════════════════════════════════════════════════════════
    # DOMAIN: networking — Computer Networks
    # ════════════════════════════════════════════════════════════════════
    net_topics: List[TopicDefinition] = []
    net_topics.append(TopicDefinition(
        id="networking.osi",
        name="OSI and TCP/IP Models",
        domain="networking",
        atomic_skills=[
            AtomicSkill(
                id="networking.osi_model",
                domain="networking",
                topic="networking.osi",
                concept="layered_model",
                atomic_skill="understand layered network architecture",
                status="planned",
                prerequisite_skills=[],
                learning_objectives=[
                    LearningObjective(
                        id="networking.osi_model.obj.layers",
                        statement="Map network functions to OSI layers.",
                        dimension="foundational_knowledge",
                        interaction_type="discover",
                    ),
                ],
                pattern_family="layering",
                misconceptions=["TCP and UDP are the same", "HTTP is a transport protocol"],
                company_relevance=["tcs", "infosys", "wipro"],
                supported_interactions=["discover"],
                estimated_minutes=20,
            ),
        ],
    ))
    domains.append(DomainDefinition(
        id="networking",
        name="Computer Networks",
        topics=net_topics,
    ))

    # ═════════════════════════════════════════════════════════════════════
    # DOMAIN: architecture — Computer Architecture
    # ════════════════════════════════════════════════════════════════════
    arch_topics: List[TopicDefinition] = []
    arch_topics.append(TopicDefinition(
        id="architecture.memory_hierarchy",
        name="Memory Hierarchy",
        domain="architecture",
        atomic_skills=[
            AtomicSkill(
                id="architecture.cache_memory",
                domain="architecture",
                topic="architecture.memory_hierarchy",
                concept="cache",
                atomic_skill="understand CPU cache and memory hierarchy",
                status="planned",
                prerequisite_skills=["cs_fundamentals.cpu_memory_hierarchy"],
                learning_objectives=[
                    LearningObjective(
                        id="architecture.cache_memory.obj.levels",
                        statement="Distinguish L1, L2, L3 cache and main memory by speed and size.",
                        dimension="foundational_knowledge",
                        interaction_type="discover",
                    ),
                ],
                pattern_family="hierarchy",
                misconceptions=["cache is always faster than registers", "more cache always means better performance"],
                company_relevance=["amazon", "microsoft", "intel"],
                supported_interactions=["discover"],
                estimated_minutes=20,
            ),
        ],
    ))
    domains.append(DomainDefinition(
        id="architecture",
        name="Computer Architecture",
        topics=arch_topics,
    ))

    # ═════════════════════════════════════════════════════════════════════
    # DOMAIN: software_engineering — Tools and Practices
    # ════════════════════════════════════════════════════════════════════
    se_topics: List[TopicDefinition] = []
    se_topics.append(TopicDefinition(
        id="software_engineering.git",
        name="Version Control with Git",
        domain="software_engineering",
        atomic_skills=[
            AtomicSkill(
                id="software_engineering.git_version_control",
                domain="software_engineering",
                topic="software_engineering.git",
                concept="git",
                atomic_skill="track code changes with Git",
                status="planned",
                prerequisite_skills=[],
                learning_objectives=[
                    LearningObjective(
                        id="software_engineering.git_version_control.obj.commit",
                        statement="Create commits, view history, and revert changes.",
                        dimension="implementation",
                        interaction_type="build",
                    ),
                ],
                pattern_family="version_control",
                misconceptions=["git is a backup tool", "commits cannot be undone"],
                company_relevance=["tcs", "infosys", "wipro", "accenture"],
                supported_interactions=["build"],
                estimated_minutes=20,
            ),
        ],
    ))
    domains.append(DomainDefinition(
        id="software_engineering",
        name="Software Engineering & Tools",
        topics=se_topics,
    ))

    # ═════════════════════════════════════════════════════════════════════
    # DOMAIN: communication — Verbal and Communication
    # ════════════════════════════════════════════════════════════════════
    comm_topics: List[TopicDefinition] = []
    comm_topics.append(TopicDefinition(
        id="communication.grammar",
        name="Grammar Fundamentals",
        domain="communication",
        atomic_skills=[
            AtomicSkill(
                id="communication.grammar_fundamentals",
                domain="communication",
                topic="communication.grammar",
                concept="grammar",
                atomic_skill="apply standard English grammar rules",
                status="planned",
                prerequisite_skills=[],
                learning_objectives=[
                    LearningObjective(
                        id="communication.grammar_fundamentals.obj.correct",
                        statement="Identify and correct subject-verb agreement errors.",
                        dimension="recognition",
                        interaction_type="predict",
                    ),
                ],
                pattern_family="grammar",
                misconceptions=["longer sentences are always correct", "grammar doesn't matter in placement tests"],
                company_relevance=["tcs", "infosys", "wipro", "accenture", "cognizant"],
                supported_interactions=["predict"],
                estimated_minutes=15,
            ),
        ],
    ))
    domains.append(DomainDefinition(
        id="communication",
        name="Communication and Verbal",
        topics=comm_topics,
    ))

    # ═════════════════════════════════════════════════════════════════════
    # DOMAIN: technical_interview — Technical Interview Skills
    # ════════════════════════════════════════════════════════════════════
    ti_topics: List[TopicDefinition] = []
    ti_topics.append(TopicDefinition(
        id="technical_interview.approach",
        name="Problem-Solving Approach",
        domain="technical_interview",
        atomic_skills=[
            AtomicSkill(
                id="technical_interview.problem_solving_approach",
                domain="technical_interview",
                topic="technical_interview.approach",
                concept="approach",
                atomic_skill="approach an unknown problem systematically",
                status="planned",
                prerequisite_skills=["dsa.arrays"],
                learning_objectives=[
                    LearningObjective(
                        id="technical_interview.problem_solving_approach.obj.clarify",
                        statement="Clarify requirements before writing code.",
                        dimension="recognition",
                        interaction_type="discover",
                    ),
                ],
                pattern_family="interview_approach",
                misconceptions=["start coding immediately", "asking questions shows weakness"],
                company_relevance=["amazon", "microsoft", "google", "tcs", "infosys"],
                supported_interactions=["discover"],
                estimated_minutes=20,
            ),
        ],
    ))
    domains.append(DomainDefinition(
        id="technical_interview",
        name="Technical Interview Skills",
        topics=ti_topics,
    ))

    # ═════════════════════════════════════════════════════════════════════
    # DOMAIN: behavioral_interview — Behavioral Interview Skills
    # ════════════════════════════════════════════════════════════════════
    bi_topics: List[TopicDefinition] = []
    bi_topics.append(TopicDefinition(
        id="behavioral_interview.star",
        name="STAR Method",
        domain="behavioral_interview",
        atomic_skills=[
            AtomicSkill(
                id="behavioral_interview.star_method",
                domain="behavioral_interview",
                topic="behavioral_interview.star",
                concept="star",
                atomic_skill="structure behavioral answers using STAR",
                status="planned",
                prerequisite_skills=[],
                learning_objectives=[
                    LearningObjective(
                        id="behavioral_interview.star_method.obj.format",
                        statement="Structure an answer: Situation, Task, Action, Result.",
                        dimension="mechanism",
                        interaction_type="build",
                    ),
                ],
                pattern_family="behavioral_structure",
                misconceptions=["STAR is only for leadership questions", "the Result is the only important part"],
                company_relevance=["tcs", "infosys", "wipro", "accenture", "cognizant"],
                supported_interactions=["build"],
                estimated_minutes=20,
            ),
        ],
    ))
    domains.append(DomainDefinition(
        id="behavioral_interview",
        name="Behavioral Interview Skills",
        topics=bi_topics,
    ))

    # ═════════════════════════════════════════════════════════════════════
    # Additional DSA skills - sliding window variants, prefix sums, etc.
    # ═════════════════════════════════════════════════════════════════════
    dsa_extra_topics: List[TopicDefinition] = []
    dsa_extra_topics.append(TopicDefinition(
        id="dsa.advanced_patterns",
        name="Advanced DSA Patterns",
        domain="dsa",
        atomic_skills=[
            AtomicSkill(
                id="dsa.fixed_sliding_window",
                domain="dsa",
                topic="dsa.advanced_patterns",
                concept="fixed sliding window",
                atomic_skill="fixed-size window sliding over array",
                status="planned",
                prerequisite_skills=["dsa.arrays"],
                learning_objectives=[
                    LearningObjective(
                        id="dsa.fixed_sliding_window.obj.what",
                        statement="Fixed sliding window maintains a window of fixed size k over an array.",
                        dimension="foundational_knowledge",
                        interaction_type="discover",
                    ),
                    LearningObjective(
                        id="dsa.fixed_sliding_window.obj.build",
                        statement="Implement maximum sum subarray of size k using fixed sliding window.",
                        dimension="implementation",
                        interaction_type="build",
                        language_applicability=["python", "java", "cpp", "c"],
                    ),
                ],
                pattern_family="sliding_window",
                misconceptions=["sliding window always uses two pointers", "window size never changes"],
                company_relevance=["amazon", "microsoft", "google", "tcs", "infosys"],
                supported_interactions=["discover", "build", "manipulate"],
                estimated_minutes=25,
            ),
            AtomicSkill(
                id="dsa.variable_sliding_window",
                domain="dsa",
                topic="dsa.advanced_patterns",
                concept="variable sliding window",
                atomic_skill="variable-size window expanding/contracting based on condition",
                status="planned",
                prerequisite_skills=["dsa.fixed_sliding_window"],
                learning_objectives=[
                    LearningObjective(
                        id="dsa.variable_sliding_window.obj.what",
                        statement="Variable sliding window expands/contracts based on a condition (e.g., sum >= target).",
                        dimension="foundational_knowledge",
                        interaction_type="discover",
                    ),
                    LearningObjective(
                        id="dsa.variable_sliding_window.obj.build",
                        statement="Implement minimum size subarray sum using variable sliding window.",
                        dimension="implementation",
                        interaction_type="build",
                        language_applicability=["python", "java", "cpp", "c"],
                    ),
                ],
                pattern_family="sliding_window",
                misconceptions=["variable window always shrinks from left", "window never resets"],
                company_relevance=["amazon", "microsoft", "google", "tcs", "infosys"],
                supported_interactions=["discover", "build", "manipulate"],
                estimated_minutes=30,
            ),
            AtomicSkill(
                id="dsa.prefix_sum",
                domain="dsa",
                topic="dsa.advanced_patterns",
                concept="prefix sum",
                atomic_skill="precompute cumulative sums for O(1) range queries",
                status="planned",
                prerequisite_skills=["dsa.arrays"],
                learning_objectives=[
                    LearningObjective(
                        id="dsa.prefix_sum.obj.what",
                        statement="Prefix sum array stores cumulative sum up to each index.",
                        dimension="foundational_knowledge",
                        interaction_type="discover",
                    ),
                    LearningObjective(
                        id="dsa.prefix_sum.obj.build",
                        statement="Answer range sum queries in O(1) using prefix sum array.",
                        dimension="implementation",
                        interaction_type="build",
                        language_applicability=["python", "java", "cpp", "c"],
                    ),
                ],
                pattern_family="prefix_sum",
                misconceptions=["prefix sum works for negative numbers without adjustment", "prefix sum requires O(n) query"],
                company_relevance=["tcs", "infosys", "wipro"],
                supported_interactions=["discover", "build"],
                estimated_minutes=20,
            ),
            AtomicSkill(
                id="dsa.difference_array",
                domain="dsa",
                topic="dsa.advanced_patterns",
                concept="difference array",
                atomic_skill="efficient range updates using difference array",
                status="planned",
                prerequisite_skills=["dsa.prefix_sum"],
                learning_objectives=[
                    LearningObjective(
                        id="dsa.difference_array.obj.what",
                        statement="Difference array stores differences between adjacent elements for efficient range updates.",
                        dimension="foundational_knowledge",
                        interaction_type="discover",
                    ),
                    LearningObjective(
                        id="dsa.difference_array.obj.build",
                        statement="Apply multiple range updates in O(1) each using difference array.",
                        dimension="implementation",
                        interaction_type="build",
                        language_applicability=["python", "java", "cpp", "c"],
                    ),
                ],
                pattern_family="difference_array",
                misconceptions=["difference array is the same as prefix sum", "difference array requires O(n) per update"],
                company_relevance=["tcs", "infosys"],
                supported_interactions=["discover", "build"],
                estimated_minutes=20,
            ),
        ],
    ))
    dsa_domains_append = DomainDefinition(
        id="dsa_advanced",
        name="Advanced DSA Patterns",
        topics=dsa_extra_topics,
    )
    domains.append(dsa_domains_append)

    # ═════════════════════════════════════════════════════════════════════
    # Additional aptitude skills - work rate, pipes and cisterns, etc.
    # ═════════════════════════════════════════════════════════════════════
    aptitude_extra_topics: List[TopicDefinition] = []
    aptitude_extra_topics.append(TopicDefinition(
        id="aptitude.advanced_work",
        name="Advanced Work and Motion",
        domain="aptitude",
        atomic_skills=[
            AtomicSkill(
                id="aptitude.trains_boats_streams",
                domain="aptitude",
                topic="aptitude.advanced_work",
                concept="relative_speed",
                atomic_skill="compute relative speed in trains, boats, and streams problems",
                status="planned",
                prerequisite_skills=["aptitude.relative_speed"],
                learning_objectives=[
                    LearningObjective(
                        id="aptitude.trains_boats_streams.obj.what",
                        statement="Compute relative speed for trains, boats in streams, and relative motion.",
                        dimension="foundational_knowledge",
                        interaction_type="numerical",
                    ),
                    LearningObjective(
                        id="aptitude.trains_boats_streams.obj.build",
                        statement="Compute time to cross a bridge or platform using relative speed.",
                        dimension="implementation",
                        interaction_type="build",
                    ),
                ],
                pattern_family="relative_motion",
                misconceptions=["relative speed is always sum of speeds", "stream speed adds to boat speed downstream"],
                company_relevance=["tcs", "infosys", "wipro"],
                supported_interactions=["numerical", "build"],
                estimated_minutes=20,
            ),
        ],
    ))
    apt_domains_append = DomainDefinition(
        id="aptitude_advanced",
        name="Advanced Quantitative Aptitude",
        topics=aptitude_extra_topics,
    )
    domains.append(apt_domains_append)

    # ══════════════════════════════════════════════════════════════════════
    # Additional SQL skills - normalization, transactions, indexes
    # ══════════════════════════════════════════════════════════════════════
    sql_extra_topics: List[TopicDefinition] = []
    sql_extra_topics.append(TopicDefinition(
        id="sql.advanced",
        name="Advanced SQL",
        domain="sql",
        atomic_skills=[
            AtomicSkill(
                id="sql.normalization",
                domain="sql",
                topic="sql.advanced",
                concept="normalization",
                atomic_skill="normalize database tables to reduce redundancy",
                status="planned",
                prerequisite_skills=["sql.queries"],
                learning_objectives=[
                    LearningObjective(
                        id="sql.normalization.obj.what",
                        statement="Normalization reduces data redundancy and improves data integrity.",
                        dimension="foundational_knowledge",
                        interaction_type="discover",
                    ),
                    LearningObjective(
                        id="sql.normalization.obj.build",
                        statement="Normalize a table to 3NF by eliminating transitive dependencies.",
                        dimension="implementation",
                        interaction_type="build",
                    ),
                ],
                pattern_family="normalization",
                misconceptions=["higher normal form is always better", "normalization always improves performance"],
                company_relevance=["tcs", "infosys", "wipro", "accenture"],
                supported_interactions=["discover", "build"],
                estimated_minutes=25,
            ),
            AtomicSkill(
                id="sql.acid_transactions",
                domain="sql",
                topic="sql.advanced",
                concept="transactions",
                atomic_skill="understand ACID properties and transaction management",
                status="planned",
                prerequisite_skills=["sql.queries"],
                learning_objectives=[
                    LearningObjective(
                        id="sql.transactions.obj.acid",
                        statement="ACID properties: Atomicity, Consistency, Isolation, Durability.",
                        dimension="foundational_knowledge",
                        interaction_type="discover",
                    ),
                    LearningObjective(
                        id="sql.transactions.obj.build",
                        statement="Use BEGIN TRANSACTION, COMMIT, ROLLBACK for transaction management.",
                        dimension="implementation",
                        interaction_type="build",
                        language_applicability=["sql"],
                    ),
                ],
                pattern_family="transactions",
                misconceptions=["transactions are only for banking", "COMMIT cannot be rolled back"],
                company_relevance=["tcs", "infosys", "wipro", "accenture"],
                supported_interactions=["discover", "build"],
                estimated_minutes=20,
            ),
        ],
    ))
    sql_domains_append = DomainDefinition(
        id="sql_advanced",
        name="Advanced SQL",
        topics=sql_extra_topics,
    )
    domains.append(sql_domains_append)

    # ══════════════════════════════════════════════════════════════════════
    # Additional OS skills - scheduling, memory management
    # ══════════════════════════════════════════════════════════════════════
    os_extra_topics: List[TopicDefinition] = []
    os_extra_topics.append(TopicDefinition(
        id="os.advanced",
        name="Advanced OS Concepts",
        domain="os",
        atomic_skills=[
            AtomicSkill(
                id="os.deadlocks",
                domain="os",
                topic="os.advanced",
                concept="deadlocks",
                atomic_skill="understand deadlock conditions and prevention",
                status="planned",
                prerequisite_skills=["os.process_scheduling"],
                learning_objectives=[
                    LearningObjective(
                        id="os.deadlocks.obj.what",
                        statement="Deadlocks occur when four conditions hold: mutual exclusion, hold and wait, no preemption, circular wait.",
                        dimension="foundational_knowledge",
                        interaction_type="discover",
                    ),
                    LearningObjective(
                        id="os.deadlocks.obj.build",
                        statement="Implement deadlock detection using resource allocation graph.",
                        dimension="implementation",
                        interaction_type="build",
                        language_applicability=["python", "java", "cpp", "c"],
                    ),
                ],
                pattern_family="deadlocks",
                misconceptions=["deadlocks can always be prevented", "deadlocks are the same as livelocks"],
                company_relevance=["tcs", "infosys", "wipro"],
                supported_interactions=["discover", "build"],
                estimated_minutes=25,
            ),
        ],
    ))
    os_domains_append = DomainDefinition(
        id="os_advanced",
        name="Advanced OS Concepts",
        topics=os_extra_topics,
    )
    domains.append(os_domains_append)

    return CurriculumManifest(
        version="1.0.0-foundation1",
        domains=domains,
    )


# ─── Build the manifest instance ──────────────────────────────────────────

CURRICULUM_MANIFEST = build_manifest()

# Pre-computed skill counts by domain for reporting
SKILL_COUNTS_BY_DOMAIN: Dict[str, int] = {}
for _domain in CURRICULUM_MANIFEST.domains:
    count = sum(len(topic.atomic_skills) for topic in _domain.topics)
    SKILL_COUNTS_BY_DOMAIN[_domain.id] = count

TOTAL_PLANNED_SKILLS = len(CURRICULUM_MANIFEST.all_skill_ids())
TOTAL_PUBLISHED_SKILLS = len(CURRICULUM_MANIFEST.published_skill_ids())
