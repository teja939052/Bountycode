# Computational Thinking — Canonical Objective Mapping

Reconciles Session 2's 32 intelligence/assessment skills with Session 1's
7 CT atomic skills + 33 lesson package skill_ids.

**Rule:** Session 1 owns curriculum/lesson identities. Session 2 owns
intelligence/assessment identities. No duplicate skills created. Session 2
skills map TO Session 1 canonical skill IDs for lesson lookup and practice.

## Session 1 CT Atomic Skills (curriculum_manifest.py)

| # | Atomic Skill ID | Lesson IDs | Objectives | Misconceptions |
|---|----------------|------------|------------|----------------|
| 1 | `computational_thinking.problem_decomposition` | `computational_thinking.decomposition_abstraction.01` | obj.split, obj.apply | big problem at once, sub-problems equal size |
| 2 | `computational_thinking.algorithmic_thinking` | `computational_thinking.what_computers_execute.01`, `computational_thinking.input_processing_output.01` | obj.steps, obj.ipo | program = hardware, algorithms only for computers |
| 3 | `computational_thinking.pattern_recognition` | `computational_thinking.pattern_recognition.01` | obj.recognize | every problem is unique |
| 4 | `computational_thinking.flowcharts` | `computational_thinking.pseudocode_flowcharts.01` | obj.order | flowcharts and pseudocode unrelated |
| 5 | `computational_thinking.debugging_approach` | `computational_thinking.testing_debugging.01` | obj.root_cause | debugging = changing random lines |
| 6 | `computational_thinking.complexity_awareness` | `computational_thinking.operation_counting.01` | obj.count | more input = same work |

## Session 1 CT Lesson Packages (33 total)

| Lesson Package | skill_id | canonical_skill | Maps to Session 2 skill |
|----------------|----------|-----------------|------------------------|
| `computational_thinking.decomposition_abstraction.01` | `computational_thinking.problem_decomposition` | same | `ct.problem_decomposition` |
| `computational_thinking.constraints.01` | `computational_thinking.problem_decomposition` | same | `ct.problem_decomposition` |
| `computational_thinking.what_computers_execute.01` | `computational_thinking.algorithmic_thinking` | same | `ct.algorithmic_thinking` |
| `computational_thinking.input_processing_output.01` | `computational_thinking.algorithmic_thinking` | same | `ct.inputs_outputs` |
| `computational_thinking.pattern_recognition.01` | `computational_thinking.pattern_recognition` | same | `ct.pattern_recognition` |
| `computational_thinking.pseudocode_flowcharts.01` | `computational_thinking.flowcharts` | same | `ct.flowcharts` |
| `computational_thinking.testing_debugging.01` | `computational_thinking.debugging_approach` | same | `ct.debugging` |
| `computational_thinking.operation_counting.01` | `computational_thinking.complexity_awareness` | same | `ct.time_space_complexity` |
| `computational_thinking.values_and_representations.01` | `coding.variables` | coding.variables | `ct.variables_state` |
| `computational_thinking.variables_and_state.01` | `coding.variables` | coding.variables | `ct.variables_state` |
| `computational_thinking.state_trace_assignment.01` | `coding.variables` | coding.variables | `ct.variables_state` |
| `computational_thinking.state_trace_swap.01` | `coding.variables` | coding.variables | `ct.variables_state` |
| `computational_thinking.arithmetic_expressions.01` | `coding.expressions` | coding.expressions | `ct.arithmetic_expressions` |
| `computational_thinking.boolean_expressions.01` | `coding.comparisons` | coding.comparisons | `ct.comparisons_conditions` |
| `computational_thinking.logical_operators.01` | `coding.boolean` | coding.boolean | `ct.logical_operators` |
| `computational_thinking.math_logic_and.01` | `coding.boolean` | coding.boolean | `ct.logical_operators` |
| `computational_thinking.math_logic_or_not.01` | `coding.boolean` | coding.boolean | `ct.boolean_logic` |
| `computational_thinking.short_circuit.01` | `coding.boolean` | coding.boolean | `ct.short_circuit` |
| `computational_thinking.conditional_execution.01` | `coding.conditionals` | coding.conditionals | `ct.decision_making` |
| `computational_thinking.repetition_and_loops.01` | `coding.loops` | coding.loops | `ct.iteration` |
| `computational_thinking.counting_iterations.01` | `coding.loops` | coding.loops | `ct.loop_boundaries` |
| `computational_thinking.loop_tracing.01` | `pseudocode.tracing` | pseudocode.tracing | `ct.dry_running` |
| `computational_thinking.counting_nested.01` | `coding.nested_loops` | coding.nested_loops | `ct.nested_iteration` |
| `computational_thinking.nested_loops.01` | `coding.nested_loops` | coding.nested_loops | `ct.nested_iteration` |
| `computational_thinking.counters_and_accumulators.01` | `pseudocode.counter_patterns` | pseudocode.counter_patterns | `ct.counters_accumulators` |
| `computational_thinking.functions_parameters_return.01` | `coding.functions` | coding.functions | `ct.parameters_return` |
| `computational_thinking.scope.01` | `coding.scope` | coding.scope | `ct.scope_state` |
| `computational_thinking.dry_runs.01` | `pseudocode.dry_run_techniques` | pseudocode.dry_run_techniques | `ct.dry_running` |
| `computational_thinking.pseudocode_assignment.01` | `pseudocode.tracing` | pseudocode.tracing | `ct.pseudocode` |
| `computational_thinking.zero_based_indexing.01` | `coding.arrays` | coding.arrays | `ct.loop_boundaries` |
| `computational_thinking.boundary_counterexamples.01` | `coding.debugging` | coding.debugging | `ct.boundary_conditions` |
| `computational_thinking.correctness_invariants.01` | `pseudocode.invariant_identification` | pseudocode.invariant_identification | `ct.invariants` |
| `computational_thinking.invariant_sum.01` | `pseudocode.invariant_identification` | pseudocode.invariant_identification | `ct.invariants` |
| `computational_thinking.pseudocode_flowcharts.01` | `computational_thinking.flowcharts` | same | `ct.flowcharts` |

## Session 2 → Session 1 Canonical Mapping (32 skills)

| Session 2 Skill ID | Session 1 Canonical Skill | Lesson Package(s) | Session 1 Objectives | Session 2 Questions | Misconceptions |
|--------------------|--------------------------|-------------------|---------------------|---------------------|----------------|
| `ct.understanding_problems` | `ct.problem_decomposition` | decomposition_abstraction, constraints | obj.split, obj.apply | understand_problems.01, .02 | — |
| `ct.inputs_outputs` | `ct.algorithmic_thinking` | what_computers_execute, input_processing_output | obj.steps, obj.ipo | inputs_outputs.01, .02 | — |
| `ct.problem_decomposition` | `ct.problem_decomposition` | decomposition_abstraction, constraints | obj.split, obj.apply | problem_decomposition.01, .02 | big problem at once |
| `ct.pattern_recognition` | `ct.pattern_recognition` | pattern_recognition | obj.recognize | pattern_recognition.01 | every problem unique |
| `ct.abstraction` | `ct.problem_decomposition` | decomposition_abstraction | obj.split, obj.apply | abstraction.01 | — |
| `ct.algorithmic_thinking` | `ct.algorithmic_thinking` | what_computers_execute, input_processing_output | obj.steps, obj.ipo | algorithmic_thinking.01, .02 | program = hardware |
| `ct.sequential_execution` | `ct.algorithmic_thinking` | what_computers_execute | obj.steps | sequential_execution.01 | — |
| `ct.variables_state` | `coding.variables` | values_and_representations, variables_and_state, state_trace_assignment, state_trace_swap | (lesson activities) | variables_state.01 | assignment_equality, variable_permanent_first_value, assignment_permanent_relationship |
| `ct.arithmetic_expressions` | `coding.expressions` | arithmetic_expressions | (lesson activities) | arithmetic_expressions.01 | — |
| `ct.boolean_logic` | `coding.boolean` | math_logic_or_not, logical_operators | (lesson activities) | boolean_logic.01, .02 | and_or_incorrect, boolean_negation_incorrect |
| `ct.comparisons_conditions` | `coding.comparisons` | boolean_expressions, conditional_execution | (lesson activities) | comparisons_conditions.01 | both_branches_executed |
| `ct.logical_operators` | `coding.boolean` | logical_operators, math_logic_and | (lesson activities) | logical_operators.01 | and_or_incorrect |
| `ct.short_circuit` | `coding.boolean` | short_circuit | (lesson activities) | short_circuit.01 | short_circuit_misunderstood |
| `ct.decision_making` | `coding.conditionals` | conditional_execution | (lesson activities) | decision_making.01 | both_branches_executed |
| `ct.iteration` | `coding.loops` | repetition_and_loops, counting_iterations | (lesson activities) | iteration.01 | off_by_one_loop |
| `ct.loop_boundaries` | `coding.loops` | counting_iterations, zero_based_indexing | (lesson activities) | loop_boundaries.01 | off_by_one_loop, loop_termination_incorrect |
| `ct.counters_accumulators` | `pseudocode.counter_patterns` | counters_and_accumulators | (lesson activities) | counters_accumulators.01, .02 | reset_accumulator_inside_loop, counter_vs_accumulator |
| `ct.nested_iteration` | `coding.nested_loops` | counting_nested, nested_loops | (lesson activities) | nested_iteration.01 | nested_loop_iterations, nested_loops_always_quadratic |
| `ct.functions_decomposition` | `coding.functions` | functions_parameters_return | (lesson activities) | functions_decomposition.01 | functions_share_locals |
| `ct.parameters_return` | `coding.functions` | functions_parameters_return | (lesson activities) | parameters_return.01 | parameters_vs_arguments, ignore_returned_value |
| `ct.scope_state` | `coding.scope` | scope | (lesson activities) | scope_state.01 | functions_share_locals |
| `ct.pseudocode` | `pseudocode.tracing` | pseudocode_assignment | (lesson activities) | pseudocode.01 | — |
| `ct.flowcharts` | `ct.flowcharts` | pseudocode_flowcharts | obj.order | flowcharts.01 | flowcharts and pseudocode unrelated |
| `ct.dry_running` | `pseudocode.tracing` / `pseudocode.dry_run_techniques` | loop_tracing, dry_runs | (lesson activities) | dry_running.01 | forget_loop_update, loop_termination_incorrect |
| `ct.debugging` | `coding.debugging` / `ct.debugging_approach` | boundary_counterexamples, testing_debugging | obj.root_cause | debugging.01 | assignment_equality |
| `ct.test_case_construction` | `ct.debugging_approach` | testing_debugging | obj.root_cause | test_case_construction.01 | ignore_empty_inputs, ignore_boundary_conditions |
| `ct.boundary_conditions` | `coding.debugging` | boundary_counterexamples | (lesson activities) | boundary_conditions.01 | ignore_boundary_conditions, off_by_one_loop |
| `ct.algorithm_correctness` | `ct.debugging_approach` | testing_debugging | obj.root_cause | algorithm_correctness.01 | one_test_proves_correctness |
| `ct.invariants` | `pseudocode.invariant_identification` | correctness_invariants, invariant_sum | (lesson activities) | invariants.01 | — |
| `ct.time_space_complexity` | `ct.complexity_awareness` | operation_counting | obj.count | time_space_complexity.01, .02 | nested_loops_always_quadratic |
| `ct.comparing_alternatives` | `ct.complexity_awareness` | operation_counting | obj.count | comparing_alternatives.01 | — |
| `ct.applying_to_unfamiliar` | `ct.pattern_recognition` | pattern_recognition | obj.recognize | applying_to_unfamiliar.01 | input_size_vs_value |

## Missing References (communicated to Session 1)

1. **No CT atomic skill for `ct.understanding_problems`** — Session 1 has no atomic skill dedicated to problem understanding. Mapped to `problem_decomposition` as closest fit.

2. **No CT atomic skill for `ct.abstraction`** — Session 1 covers abstraction within `problem_decomposition` lesson. Mapped there.

3. **No CT atomic skill for `ct.sequential_execution`** — Covered within `algorithmic_thinking` lesson `what_computers_execute.01`. Mapped there.

4. **Session 1 lesson packages reference `coding.*` and `pseudocode.*` skill IDs** — These are not CT atomic skills but cross-domain skills. Session 2 CT skills map to them for lesson lookup. Session 1 should ensure these skills exist in PostgreSQL `skills` table.

5. **Lesson package `misconception_ids` arrays are empty** — Session 1's lesson packages don't reference Session 2's CT misconceptions. Session 1 should populate `misconception_ids` in lesson packages with CT misconception IDs (e.g., `ct.assignment_equality` on `variables_and_state.01`).

6. **No explicit lesson-to-diagnostic-question mapping** — Session 2's diagnostic questions are not referenced from Session 1's lesson packages. Session 1 should add `assessment_ref` fields pointing to CT diagnostic question IDs.

## Usage in Session 2 Code

- `ct_diagnostic.py` `seed_ct_skills()` creates Session 2's 32 skills in PostgreSQL
- Diagnostic sessions target Session 2 skill IDs
- When retrieving lessons for a skill, map via this table to Session 1's canonical skill ID
- Captain Byte uses `context.skill_id` (Session 2 ID) and maps to Session 1 lesson via this table
- Misconception detection uses Session 2 misconception IDs; Session 1 lessons should reference them in `misconception_ids`
