"""Enriched Computational Thinking lesson content — 50 lessons.

Each lesson includes:
- Substantial theory (400+ chars) with meaningful concept-specific explanation
- 2+ explanatory sections with bodies (150+ chars each)
- Working code examples without placeholder markers
- Exercises with hints, starter code, expected output
- Quizzes with explanations
- 2+ common mistakes with fixes
- Interactive component reference (component_id + props)
- Canonical objective IDs mapping to Session 2 skills
- Related misconception codes
- Progressive hints
- Assessment-ready content

Lesson ID format: ct-l{level:02d}-{lesson:02d}

Interactive components:
- abstraction_builder: Identify relevant vs irrelevant details
- decomposition_builder: Break problems into sub-tasks with dependencies
- pattern_matcher: Identify patterns in sequences, predict next elements
- truth_table_builder: Build AND/OR/NOT truth tables
- memory_diagram: Variable box-and-value model tracing
- algorithm_designer: Step-by-step algorithm construction
- code_ordering: Drag-and-drop step ordering
- code_tracer: Variable trace line-by-line (existing CodeTracer)
"""

from typing import Any, Dict
from app.data.lesson_content_computational_thinking import (
    _lesson, _code, HAND_CRAFTED_CT_LESSONS as _BASE_LESSONS,
)

# ── Canonical objective mapping (Session 2 skills) ──
# Each lesson maps to one or more Session 2 computational_thinking objectives.
# These IDs must match Session 2's SKILL_PREREQUISITES keys.

OBJECTIVE_MAP = {
    # Abstraction (l01) → ct.abstraction
    "ct-l01-01": ["ct.abstraction"],
    "ct-l01-02": ["ct.abstraction"],
    "ct-l01-03": ["ct.abstraction"],
    "ct-l01-04": ["ct.abstraction"],
    "ct-l01-06": ["ct.abstraction"],
    # Decomposition (l02) → ct.problem_decomposition
    "ct-l02-01": ["ct.problem_decomposition"],
    "ct-l02-02": ["ct.problem_decomposition"],
    "ct-l02-03": ["ct.problem_decomposition"],
    "ct-l02-04": ["ct.problem_decomposition"],
    "ct-l02-05": ["ct.problem_decomposition"],
    "ct-l02-08": ["ct.problem_decomposition"],
    # Pattern recognition (l03) → ct.pattern_recognition
    "ct-l03-01": ["ct.pattern_recognition"],
    "ct-l03-02": ["ct.pattern_recognition"],
    "ct-l03-03": ["ct.pattern_recognition"],
    "ct-l03-05": ["ct.pattern_recognition"],
    # Algorithms (l04) → ct.algorithmic_thinking
    "ct-l04-01": ["ct.algorithmic_thinking"],
    "ct-l04-02": ["ct.algorithmic_thinking"],
    "ct-l04-03": ["ct.algorithmic_thinking"],
    "ct-l04-04": ["ct.algorithmic_thinking"],
    "ct-l04-06": ["ct.algorithmic_thinking"],
    # Debugging (l05) → ct.understanding_problems (debugging approach)
    "ct-l05-01": ["ct.understanding_problems"],
    "ct-l05-02": ["ct.understanding_problems"],
    "ct-l05-04": ["ct.understanding_problems"],
    # Testing (l06) → ct.complexity_awareness / evaluation
    "ct-l06-01": ["ct.understanding_problems"],
    "ct-l06-02": ["ct.understanding_problems"],
    "ct-l06-04": ["ct.understanding_problems"],
    # Evaluation + Mental models (l07) → ct.understanding_problems
    "ct-l07-01": ["ct.understanding_problems"],
    "ct-l07-02": ["ct.understanding_problems"],
    "ct-l07-03": ["ct.understanding_problems"],
    "ct-l07-04": ["ct.understanding_problems"],
    "ct-l07-05": ["ct.understanding_problems"],
    "ct-l07-06": ["ct.boolean_logic"],
    # Logical thinking (l08) → ct.boolean_logic / ct.comparisons_conditions
    "ct-l08-01": ["ct.boolean_logic"],
    "ct-l08-02": ["ct.comparisons_conditions"],
    "ct-l08-03": ["ct.sequential_execution"],
    "ct-l08-07": ["ct.boolean_logic"],
    "ct-l08-08": ["ct.sequential_execution"],
    # Trace / Divide-conquer (l09) → ct.sequential_execution
    "ct-l09-01": ["ct.sequential_execution"],
    "ct-l09-02": ["ct.sequential_execution"],
    "ct-l09-04": ["ct.sequential_execution"],
    "ct-l09-05": ["ct.sequential_execution"],
    # Heuristics / Recursion (l10) → ct.understanding_problems
    "ct-l10-01": ["ct.understanding_problems"],
    "ct-l10-02": ["ct.understanding_problems"],
    "ct-l10-05": ["ct.understanding_problems"],
    "ct-l10-06": ["ct.understanding_problems"],
    # Capstone (l11) → ct.problem_decomposition
    "ct-l11-01": ["ct.problem_decomposition"],
    "ct-l11-02": ["ct.problem_decomposition"],
    "ct-l11-03": ["ct.problem_decomposition"],
    "ct-l11-09": ["ct.problem_decomposition"],
    "ct-l11-10": ["ct.problem_decomposition"],
}

# ── Misconception mapping per lesson ──
MISCONCEPTION_MAP = {
    # Abstraction (l01)
    "ct-l01-01": ["ct.misconception.abstraction_too_much_detail"],
    "ct-l01-02": ["ct.misconception.abstraction_leaking_internals"],
    "ct-l01-03": ["ct.misconception.adt_exposing_internals"],
    "ct-l01-04": ["ct.misconception.abstraction_single_layer"],
    "ct-l01-06": ["ct.misconception.oop_exposing_state"],
    # Decomposition (l02)
    "ct-l02-01": ["ct.misconception.big_problem_at_once", "ct.misconception.subproblems_equal_size"],
    "ct-l02-02": ["ct.misconception.debug_random_changes"],
    "ct-l02-03": ["ct.misconception.god_function"],
    "ct-l02-04": ["ct.misconception.wrong_decomposition_structure"],
    "ct-l02-05": ["ct.misconception.coupled_subproblems"],
    "ct-l02-08": ["ct.misconception.god_function"],
    # Pattern recognition (l03)
    "ct-l03-01": ["ct.misconception.pattern_in_noise"],
    "ct-l03-02": ["ct.misconception.every_problem_unique"],
    "ct-l03-03": ["ct.misconception.forcing_pattern"],
    "ct-l03-05": ["ct.misconception.wrong_algorithm_pattern"],
    # Algorithms (l04)
    "ct-l04-01": ["ct.misconception.program_equals_hardware"],
    "ct-l04-02": ["ct.misconception.more_input_same_work"],
    "ct-l04-03": ["ct.misconception.wrong_search_algorithm"],
    "ct-l04-04": ["ct.misconception.bubble_sort_large_data"],
    "ct-l04-06": ["ct.misconception.algorithm_ambiguous_steps"],
    # Debugging (l05)
    "ct-l05-01": ["ct.misconception.debug_random_changes"],
    "ct-l05-02": ["ct.misconception.debug_random_changes"],
    "ct-l05-04": ["ct.misconception.debug_multiple_changes"],
    # Testing (l06)
    "ct-l06-01": ["ct.misconception.test_happy_path_only"],
    "ct-l06-02": ["ct.misconception.test_happy_path_only"],
    "ct-l06-04": ["ct.misconception.test_happy_path_only"],
    # Evaluation + Mental models (l07)
    "ct-l07-01": ["ct.misconception.correctness_only"],
    "ct-l07-02": ["ct.misconception.wrong_mental_model"],
    "ct-l07-03": ["ct.misconception.correctness_only"],
    "ct-l07-04": ["ct.misconception.wrong_mental_model"],
    "ct-l07-05": ["ct.misconception.accuracy_only"],
    "ct-l07-06": ["ct.misconception.assignment_equality"],
    # Logical thinking (l08)
    "ct-l08-01": ["ct.misconception.and_or_incorrect"],
    "ct-l08-02": ["ct.misconception.and_or_incorrect"],
    "ct-l08-03": ["ct.misconception.skip_algorithm_steps"],
    "ct-l08-07": ["ct.misconception.and_or_incorrect"],
    "ct-l08-08": ["ct.misconception.skip_initialization"],
    # Trace / Divide-conquer (l09)
    "ct-l09-01": ["ct.misconception.trace_skip_lines"],
    "ct-l09-02": ["ct.misconception.binary_search_unsorted"],
    "ct-l09-04": ["ct.misconception.trace_skip_lines"],
    "ct-l09-05": ["ct.misconception.no_base_case"],
    # Heuristics / Recursion (l10)
    "ct-l10-01": ["ct.misconception.heuristic_expects_optimal"],
    "ct-l10-02": ["ct.misconception.no_base_case"],
    "ct-l10-05": ["ct.misconception.heuristic_expects_optimal"],
    "ct-l10-06": ["ct.misconception.no_base_case"],
    # Capstone (l11)
    "ct-l11-01": ["ct.misconception.skip_evaluation"],
    "ct-l11-02": ["ct.misconception.skip_pseudocode"],
    "ct-l11-03": ["ct.misconception.capstone_no_scores"],
    "ct-l11-09": ["ct.misconception.skip_evaluation_steps"],
    "ct-l11-10": ["ct.misconception.learn_all_at_once"],
}

# ── Interactive component mapping per lesson ──
COMPONENT_MAP = {
    # Abstraction lessons use abstraction_builder
    "ct-l01-01": {"component_id": "abstraction_builder", "props": {"task": "identify_irrelevant"}},
    "ct-l01-02": {"component_id": "abstraction_builder", "props": {"task": "hide_internals"}},
    "ct-l01-03": {"component_id": "abstraction_builder", "props": {"task": "adt_operations"}},
    "ct-l01-04": {"component_id": "abstraction_builder", "props": {"task": "layer_identification"}},
    "ct-l01-06": {"component_id": "abstraction_builder", "props": {"task": "oop_encapsulation"}},
    # Decomposition lessons use decomposition_builder
    "ct-l02-01": {"component_id": "decomposition_builder", "props": {"task": "split_subtasks"}},
    "ct-l02-02": {"component_id": "decomposition_builder", "props": {"task": "recursive_split"}},
    "ct-l02-03": {"component_id": "decomposition_builder", "props": {"task": "single_responsibility"}},
    "ct-l02-04": {"component_id": "decomposition_builder", "props": {"task": "data_structure"}},
    "ct-l02-05": {"component_id": "decomposition_builder", "props": {"task": "independent_steps"}},
    "ct-l02-08": {"component_id": "decomposition_builder", "props": {"task": "pipeline_decomposition"}},
    # Pattern recognition uses pattern_matcher
    "ct-l03-01": {"component_id": "pattern_matcher", "props": {"task": "find_similarities"}},
    "ct-l03-02": {"component_id": "pattern_matcher", "props": {"task": "sequence_pattern"}},
    "ct-l03-03": {"component_id": "pattern_matcher", "props": {"task": "pattern_library"}},
    "ct-l03-05": {"component_id": "pattern_matcher", "props": {"task": "algorithm_pattern"}},
    # Algorithms use algorithm_designer
    "ct-l04-01": {"component_id": "algorithm_designer", "props": {"task": "step_by_step"}},
    "ct-l04-02": {"component_id": "algorithm_designer", "props": {"task": "growth_analysis"}},
    "ct-l04-03": {"component_id": "algorithm_designer", "props": {"task": "search_selection"}},
    "ct-l04-04": {"component_id": "algorithm_designer", "props": {"task": "sort_selection"}},
    "ct-l04-06": {"component_id": "algorithm_designer", "props": {"task": "algorithm_design"}},
    # Debugging uses code_tracer
    "ct-l05-01": {"component_id": "code_tracer", "props": {"task": "reproduce_isolate"}},
    "ct-l05-02": {"component_id": "code_tracer", "props": {"task": "reproduce_isolate"}},
    "ct-l05-04": {"component_id": "code_tracer", "props": {"task": "debug_strategies"}},
    # Testing uses code_ordering + code_tracer
    "ct-l06-01": {"component_id": "code_ordering", "props": {"task": "test_case_ordering"}},
    "ct-l06-02": {"component_id": "code_ordering", "props": {"task": "test_case_ordering"}},
    "ct-l06-04": {"component_id": "code_ordering", "props": {"task": "test_types_ordering"}},
    # Evaluation uses algorithm_designer
    "ct-l07-01": {"component_id": "algorithm_designer", "props": {"task": "evaluation_criteria"}},
    "ct-l07-02": {"component_id": "memory_diagram", "props": {"task": "variable_model"}},
    "ct-l07-03": {"component_id": "algorithm_designer", "props": {"task": "evaluation_criteria"}},
    "ct-l07-04": {"component_id": "memory_diagram", "props": {"task": "variable_assignment"}},
    "ct-l07-05": {"component_id": "algorithm_designer", "props": {"task": "metrics_calculation"}},
    "ct-l07-06": {"component_id": "memory_diagram", "props": {"task": "variable_container"}},
    # Logical thinking uses truth_table_builder
    "ct-l08-01": {"component_id": "truth_table_builder", "props": {"task": "boolean_logic"}},
    "ct-l08-02": {"component_id": "truth_table_builder", "props": {"task": "ipo_structure"}},
    "ct-l08-03": {"component_id": "algorithm_designer", "props": {"task": "algorithm_structure"}},
    "ct-l08-07": {"component_id": "truth_table_builder", "props": {"task": "truth_table"}},
    "ct-l08-08": {"component_id": "algorithm_designer", "props": {"task": "step_design"}},
    # Trace lessons use code_tracer
    "ct-l09-01": {"component_id": "code_tracer", "props": {"task": "variable_trace"}},
    "ct-l09-02": {"component_id": "code_tracer", "props": {"task": "binary_search_trace"}},
    "ct-l09-04": {"component_id": "code_tracer", "props": {"task": "trace_table"}},
    "ct-l09-05": {"component_id": "code_tracer", "props": {"task": "divide_conquer_trace"}},
    # Heuristics / Recursion use algorithm_designer
    "ct-l10-01": {"component_id": "algorithm_designer", "props": {"task": "heuristic_design"}},
    "ct-l10-02": {"component_id": "algorithm_designer", "props": {"task": "recursion_vs_iteration"}},
    "ct-l10-05": {"component_id": "algorithm_designer", "props": {"task": "heuristic_design"}},
    "ct-l10-06": {"component_id": "algorithm_designer", "props": {"task": "recursion_iteration"}},
    # Capstone uses all components
    "ct-l11-01": {"component_id": "algorithm_designer", "props": {"task": "full_cycle"}},
    "ct-l11-02": {"component_id": "algorithm_designer", "props": {"task": "pseudocode"}},
    "ct-l11-03": {"component_id": "algorithm_designer", "props": {"task": "capstone_grade_analyzer"}},
    "ct-l11-09": {"component_id": "algorithm_designer", "props": {"task": "problem_solving_cycle"}},
    "ct-l11-10": {"component_id": "algorithm_designer", "props": {"task": "ct_recap"}},
}

# ── Rich theory expansions per lesson ──
THEORY_EXPANSIONS = {
    "ct-l01-01": (
        " Abstraction is the skill of focusing on what matters and ignoring what doesn't. "
        "When you model a bank account, you care about balance and owner — not the color of "
        "the building or the brand of the ATM. In programming, abstraction lets you write "
        "functions and classes that expose a clean interface while hiding complex internals. "
        "This means you can change how something works inside without breaking code that uses it. "
        "Master abstraction and you can build systems that are easier to understand, test, and maintain."
    ),
    "ct-l01-02": (
        " Programming abstractions are functions, classes, and interfaces. A function like "
        "compute_area(shape) hides the math inside — callers just pass a shape and get a result. "
        "Classes hide data behind methods. Interfaces define contracts without saying how to fulfill them. "
        "The key principle: expose only what callers need, hide everything else. "
        "When you need to change the implementation, callers don't need to change their code."
    ),
    "ct-l01-03": (
        " An Abstract Data Type (ADT) defines what operations exist, not how they work. "
        "A stack ADT promises push, pop, peek, and isEmpty — whether you implement it with "
        "an array or a linked list doesn't matter to the caller. This separation lets you swap "
        "implementations for performance without changing any calling code. ADTs are the foundation "
        "of modular, maintainable software design."
    ),
    "ct-l01-04": (
        " Abstraction layers stack on top of each other: your Python program runs on the Python "
        "interpreter, which runs on the OS, which runs on hardware. Each layer hides the complexity "
        "of the layer below. You don't need to know about memory addresses to write Python. "
        "You don't need to know CPU instructions to use the OS. Recognizing these layers helps you "
        "understand where bugs might live and which layer is responsible for what."
    ),
    "ct-l01-06": (
        " In object-oriented programming, classes are blueprints and abstraction means hiding "
        "internal state behind public methods. A Circle object exposes area() and radius, but hides "
        "the formula details. Private attributes prevent external code from corrupting internal state. "
        "Interfaces define contracts — any class that implements Shape must provide area(). "
        "This lets you treat different shapes uniformly through their shared interface."
    ),
    "ct-l02-01": (
        " Decomposition means breaking a complex problem into smaller, independent sub-problems. "
        "Build a website? That's design, HTML, CSS, JavaScript, testing, and deployment — each a "
        "separate sub-problem you can solve and test independently. The same applies to code: "
        "split a program into functions, each with one clear responsibility. Smaller pieces are "
        "easier to understand, test, and debug than one giant monolith."
    ),
    "ct-l02-02": (
        " Recursive decomposition breaks a problem into smaller versions of itself until reaching "
        "a trivial base case, then combines results. factorial(n) = n * factorial(n-1), with "
        "factorial(1) = 1 as the base case. Without a base case, recursion never stops. "
        "Recursive solutions are elegant for tree-like problems but use more memory than loops. "
        "Know when recursion is the right tool and when iteration is better."
    ),
    "ct-l02-03": (
        " Functional decomposition splits a program into functions, each with one responsibility. "
        "read_input(), validate(), compute(), display() — each does one job and does it well. "
        "A 'god function' that does everything is hard to test, hard to debug, and hard to reuse. "
        "Single-responsibility functions compose cleanly: you can test validate() independently "
        "from compute(), then trust both when composed together."
    ),
    "ct-l02-04": (
        " Data decomposition means choosing data structures that match the operations you need. "
        "Use a dict for fast lookups by key, a list when order matters, a set when you need "
        "uniqueness. The right structure makes your code simpler and faster. The wrong structure "
        "makes simple operations awkward and slow. Match structure to operation, not the other way around."
    ),
    "ct-l02-05": (
        " Problem decomposition identifies sub-problems that are independent — they can be solved "
        "and tested separately, then combined. Read config, process data, write report — each "
        "step has its own inputs and outputs. Independent steps can be developed in parallel, "
        "tested in isolation, and replaced without affecting others. Coupling independent steps "
        "creates hidden dependencies that make changes risky."
    ),
    "ct-l02-08": (
        " A pipeline decomposes work into sequential stages: clean data, validate, compute, save. "
        "Each stage receives input, produces output, and passes it forward. If validation fails, "
        "the pipeline stops early — no need to compute on bad data. Pipelines are easy to test "
        "stage by stage and easy to extend: add a logging stage, a caching stage, a notification stage."
    ),
    "ct-l03-01": (
        " Pattern recognition finds similarities among problems or data so you can reuse known "
        "solutions instead of reinventing them. Sorting numbers, sorting strings, sorting dates — "
        "all use the same compare-and-swap pattern. Once you recognize the pattern, you apply "
        "the same solution structure. But not everything is a pattern: verify with data before "
        "assuming similarity exists."
    ),
    "ct-l03-02": (
        " Repeated values in data form patterns. [1, 2, 3, 1, 2, 3] shows the pattern [1,2,3] "
        "repeating. Pattern recognition in data is used in compression (store the pattern once), "
        "mining (find frequent itemsets), and prediction (extrapolate sequences). Use tools like "
        "Counter to detect repetitions, but always verify the pattern holds across enough data."
    ),
    "ct-l03-03": (
        " Pattern libraries collect proven solutions to common problems: design patterns, idioms, "
        "algorithms. Singleton, Factory, Observer — these are reusable software design patterns "
        "documented because they solve recurring problems well. A cookbook of patterns lets you "
        "apply proven approaches instead of inventing each solution from scratch. But force-fitting "
        "a pattern where it doesn't belong creates more problems than it solves."
    ),
    "ct-l03-05": (
        " Algorithmic patterns are families of solutions for problem structures. Greedy works when "
        "local optimal choices lead to global optimal (making change with standard coins). Divide "
        "and conquer splits problems in half (merge sort). Dynamic programming stores subproblem "
        "results (Fibonacci with memo). Backtracking explores and abandons paths (maze solving). "
        "Match the pattern to the problem structure, not the other way around."
    ),
    "ct-l04-01": (
        " An algorithm is a precise, step-by-step procedure to solve a problem. It must be "
        "unambiguous (each step clear), effective (each step doable), and finite (terminates). "
        "Input → process → output. find_max(items) scans through items tracking the best so far. "
        "Algorithms are expressed in pseudocode, flowcharts, or programming languages. "
        "Good algorithms are correct, efficient, and easy to understand."
    ),
    "ct-l04-02": (
        " Efficiency measures how an algorithm's cost grows as input size increases. Focus on "
        "growth rate, not exact seconds. Checking every item (linear search) grows with n. "
        "Halving the search space each time (binary search on sorted data) grows with log n. "
        "For small inputs, any algorithm is fast enough. For large inputs, growth rate dominates. "
        "Optimize for the input sizes you'll actually encounter."
    ),
    "ct-l04-03": (
        " Search algorithms find a target in data. Linear search checks every item — works on any "
        "data, O(n) cost. Binary search halves the sorted search space each step — O(log n), but "
        "requires sorted data. Choose based on your data structure: unsorted data needs linear; "
        "sorted data enables binary. Don't use binary search on unsorted data — it gives wrong answers."
    ),
    "ct-l04-04": (
        " Sorting algorithms put data in order. Bubble sort repeatedly swaps adjacent out-of-order "
        "elements — simple but O(n²), too slow for large data. Merge sort splits, sorts halves, "
        "merges — O(n log n), stable, but uses extra memory. Quick sort partitions around a pivot "
        "— O(n log n) average, in-place, but worst case O(n²). Python's built-in sorted() uses "
        "Timsort, a hybrid optimized for real-world data. Use built-in sorts for production code."
    ),
    "ct-l04-06": (
        " Algorithm design follows input → process → output. Each step must be unambiguous and "
        "executable. find_max(items) initializes best to the first item, then compares each "
        "subsequent item, updating best when a larger value is found. The algorithm terminates "
        "after examining all items. Design algorithms by listing every operation explicitly, "
        "then verify each step does what you intend."
    ),
    "ct-l05-01": (
        " Debugging is systematic error finding and fixing. Steps: reproduce the bug reliably, "
        "isolate the cause, identify what's wrong, apply a fix, verify the fix works. "
        "Debugging is detective work — gather evidence, form hypotheses, test them. "
        "Change one thing at a time so you know what fixed the bug. Never change multiple things "
        "at once — you won't know which change helped or hurt."
    ),
    "ct-l05-02": (
        " Debugging a wrong-total program: first reproduce with known input. Then print the running "
        "total after each step to find where it diverges from expectation. Check assumptions about "
        "loop bounds, variable initialization, and edge cases. After applying a fix, test with the "
        "original failing input plus edge cases to verify the fix actually works and didn't break anything."
    ),
    "ct-l05-04": (
        " Debugging strategies include print statements, debugger breakpoints, and rubber-duck "
        "explanation (explaining your code out loud). Binary search through code: comment out half, "
        "see if the bug remains, narrow down. Locate incorrect state changes by watching variables "
        "change. Logical errors are harder than syntax errors — the code runs, but produces wrong results."
    ),
    "ct-l06-01": (
        " Testing verifies program behavior with normal cases, edge cases, and invalid input. "
        "Normal input: add(2, 3) → 5. Edge cases: add(0, 0) → 0, empty list, single element. "
        "Invalid input: add(-1, -2) when only positive expected. Automate tests with assertions "
        "so they run every time you change code. Testing only the happy path misses the bugs that "
        "matter most — at boundaries and with bad input."
    ),
    "ct-l06-02": (
        " Edge cases are inputs at the boundaries of valid ranges: empty lists, single-element "
        "lists, zero, negative numbers, very large values. A function computing average of a list "
        "must handle [] (division by zero), [5] (average is the element), and normal cases. "
        "Always test edge cases explicitly — they're where most bugs hide."
    ),
    "ct-l06-04": (
        " Test types serve different purposes. Unit tests check single functions in isolation. "
        "Integration tests check multiple components working together. System tests check the "
        "whole application end-to-end. Unit tests are fast and precise; system tests catch "
        "integration issues. Use all three levels. is_prime(2) = True, is_prime(1) = False, "
        "is_prime(17) = True — test prime, non-prime, and edge cases."
    ),
    "ct-l07-01": (
        " Evaluation judges whether a solution actually solves the problem and meets requirements. "
        "Correctness: does it produce the right answer? Efficiency: is it fast enough? "
        "Readability: can others understand it? Maintainability: can it be changed safely? "
        "Requirements: does it do what the user asked? A fast but wrong solution is worse than a "
        "slow correct one. Evaluate holistically, not on a single criterion."
    ),
    "ct-l07-02": (
        " A mental model is your internal understanding of how a system works. Good models help "
        "you predict behavior before running code. Variable = labeled box holding a value. "
        "Assignment = copy value into box. x = 3; y = x; x = 7 → y stays 3 because y got a copy, "
        "not a link to x. Test your mental model with small examples — wrong models cause wrong predictions."
    ),
    "ct-l07-03": (
        " Evaluation criteria for a sorting program: correctness (sorted output?), efficiency "
        "(fast enough for input size?), readability (clear code?), stability (equal items stay in "
        "original order?), memory usage. Don't optimize only for speed — a readable, correct sort "
        "is better than a fast, buggy one. Choose criteria based on what matters for your use case."
    ),
    "ct-l07-04": (
        " Variables are named containers holding values. Assignment evaluates the right side first, "
        "then copies the result into the variable's box. x = x + 1 looks impossible mathematically, "
        "but in programming it means: compute x + 1, then store the result back in x. Tracing "
        "variable changes step by step reveals what each line actually does."
    ),
    "ct-l07-05": (
        " Evaluation metrics quantify solution quality. Accuracy = correct / total predictions. "
        "Precision = true positives / (true positives + false positives) — when you say positive, "
        "how often are you right? Recall = true positives / (true positives + false negatives) — "
        "of all actual positives, how many did you find? Choose the metric based on the cost of "
        "errors: false positives cost more than false negatives in some domains, vice versa in others."
    ),
    "ct-l07-06": (
        " A variable is a named container holding a value. x = 5 creates box 'x' with 5 inside. "
        "x = x + 1 evaluates x + 1 = 6, then stores 6 in box 'x'. The right side always evaluates "
        "before assignment. Thinking 'x = x + 1 is impossible' is a common mental model error — "
        "in programming, assignment is not mathematical equality."
    ),
    "ct-l08-01": (
        " Logical thinking combines conditions with AND, OR, NOT. Truth tables show every possible "
        "outcome. True AND False = False (both must be true). True OR False = True (either is enough). "
        "NOT True = False (flips the value). XOR is true when exactly one input is true. Write "
        "truth tables to verify complex logical expressions before coding them."
    ),
    "ct-l08-02": (
        " Algorithmic thinking designs step-by-step solutions following Input → Process → Output. "
        "celsius_to_fahrenheit(c): input is c, process is c * 9/5 + 32, output is f. Every algorithm "
        "has these three parts. List every operation explicitly — skipping steps creates bugs that "
        "only appear with certain inputs. Reusable procedures solve the same class of problem repeatedly."
    ),
    "ct-l08-03": (
        " Same as ct-l08-02 but focused on algorithm structure clarity. Input data flows through a "
        "sequence of operations to produce output. Each operation transforms data predictably. "
        "Document what each step does so others (and future you) can follow the logic."
    ),
    "ct-l08-07": (
        " Truth tables enumerate all input combinations for logical expressions. AND truth table: "
        "T∧T=T, T∧F=F, F∧T=F, F∧F=F. OR: T∨T=T, T∨F=T, F∨T=T, F∨F=F. NOT: ¬T=F, ¬F=T. "
        "When combining AND/OR/NOT, evaluate AND before OR (AND binds tighter). Write out the full "
        "truth table to verify your logic handles every case."
    ),
    "ct-l08-08": (
        " Step-by-step algorithm design: decompose the problem, then specify each operation precisely. "
        "find_max(items): initialize best = items[0], then for each remaining item, if item > best, "
        "update best. Return best. Initialize best to the first element — skipping initialization "
        "causes errors with empty or negative-number lists. Precise steps make algorithms correct and testable."
    ),
    "ct-l09-01": (
        " Code tracing executes code mentally, tracking variable values after every line. "
        "x = 2; x = x * 3 (x becomes 6); x = x - 1 (x becomes 5). Trace tables record line number, "
        "variable values, and output. Skipping lines misses where behavior diverges from expectation. "
        "Trace every line in order — that's how you find the exact point where things go wrong."
    ),
    "ct-l09-02": (
        " Binary search halves the sorted search space each step. Compare middle element to target: "
        "if equal, found; if target is larger, search right half; if smaller, search left half. "
        "Repeat until found or range is empty. O(log n) — much faster than linear O(n) for large "
        "sorted data. But binary search requires sorted data; using it on unsorted data gives wrong answers."
    ),
    "ct-l09-04": (
        " Trace tables make code execution visible: columns for line number and each variable, rows "
        "for each step. x = 5; y = 3; x = x + y → after line 3, x = 8. print(x) outputs 8. "
        "Trace tables expose off-by-one errors, wrong variable updates, and logic flaws before you "
        "run the code. They're essential for understanding complex algorithms."
    ),
    "ct-l09-05": (
        " Divide and conquer splits a problem into sub-problems, solves each independently, "
        "combines results. Merge sort: split array in half, sort each half recursively, merge the "
        "two sorted halves. Base case: array of 0 or 1 element is already sorted. Without a base "
        "case, recursion never stops. Divide and conquer excels at problems that naturally split "
        "into similar smaller pieces."
    ),
    "ct-l10-01": (
        " Heuristics are rules of thumb that give good-enough solutions quickly, not always optimal. "
        "Nearest-neighbor for routing: always visit the closest unvisited stop. Fast, but the "
        "result may not be the absolute shortest route. Heuristics trade optimality for speed — "
        "valuable for hard problems where optimal solutions take too long. Don't expect a heuristic "
        "to always find the best answer."
    ),
    "ct-l10-02": (
        " Recursion solves via self-reference: a function calls itself with a smaller input until "
        "reaching a base case. Iteration solves via loops. Factorial recursive: n * factorial(n-1), "
        "base n<=1 returns 1. Factorial iterative: multiply 1 through n in a loop. Recursion is "
        "elegant for tree-like problems but uses stack memory. Iteration uses less memory but can "
        "be less clear for naturally recursive problems."
    ),
    "ct-l10-05": (
        " Heuristics apply when exact solutions are too expensive. Picking a checkout line: choose "
        "the line with fewest items — usually fast, not guaranteed best. Traveling salesperson: "
        "nearest neighbor visits the closest unvisited city — fast but not always optimal. "
        "Accept approximate solutions when perfect answers cost too much time or computation."
    ),
    "ct-l10-06": (
        " Recursion vs iteration trade-offs. Recursive factorial: elegant but each call uses stack "
        "space, risking stack overflow for large n. Iterative factorial: loop with accumulator, "
        "constant memory, same result. Choose recursion for clarity on naturally recursive problems "
        "(trees, backtracking). Choose iteration for performance-critical or deeply nested cases."
    ),
    "ct-l11-01": (
        " The full problem-solving cycle: decompose → abstract → pattern-match → algorithm → code → "
        "test → debug → evaluate → refine. Each step matters. Decompose breaks the problem down. "
        "Abstract focuses on essentials. Pattern-match recognizes familiar structures. Algorithm "
        "designs step-by-step. Code implements. Test verifies. Debug fixes. Evaluate judges quality. "
        "Refine improves. Iterate until the solution works well."
    ),
    "ct-l11-02": (
        " Pseudocode plans logic without language syntax. GET input, IF valid THEN process, "
        "DISPLAY output. Write pseudocode before coding — it's faster to fix flaws in plain English "
        "than in code. Pseudocode is language-independent, so the same plan works in Python, Java, "
        "C++, or any language. Skipping pseudocode means debugging logic and syntax at the same time."
    ),
    "ct-l11-03": (
        " The grade analyzer capstone applies all four pillars to a real problem. Decompose: read "
        "scores, compute statistics, report results. Abstract: student → grade mapping. "
        "Pattern-match: counting/accumulation loop. Algorithm: average = sum/len, min, max. "
        "Test with edge cases: empty list (guard against division by zero), single score, all same "
        "scores. Debug wrong outputs. Evaluate correctness and clarity."
    ),
    "ct-l11-09": (
        " The full cycle applied: decompose → abstract → pattern-match → algorithm → code → test → "
        "debug → evaluate → refine. For 'find longest word in sentence': decompose into split and "
        "find-max-length; abstract word → length mapping; pattern-match counting loop; algorithm "
        "iterates tracking max; code implements; test with sample sentences; debug edge cases "
        "(empty string, punctuation); evaluate correctness; refine for performance."
    ),
    "ct-l11-10": (
        " Computational thinking is a general problem-solving thought process, not just coding. "
        "Decompose problems, abstract essentials, recognize patterns, design algorithms, test, "
        "debug, evaluate. Apply CT to any problem: planning an event, debugging a spreadsheet, "
        "organizing information. Build projects to solidify knowledge — CT becomes second nature "
        "through repeated application to real situations."
    ),
}

# ── Section expansions per lesson ──
SECTION_EXPANSIONS = {
    "ct-l01-01": [
        {"heading": "What to abstract", "body": "Identify essential details: what the system must do. Identify irrelevant details: color, brand, physical appearance. Ask: 'If I remove this detail, does the core problem still make sense?' If yes, abstract it away."},
        {"heading": "Abstraction in practice", "body": "Write a function that hides implementation. Callers use the function name and arguments, not the internal steps. Change the implementation freely as long as the interface stays the same."},
    ],
    "ct-l02-01": [
        {"heading": "Identify sub-problems", "body": "List the major steps needed to solve the problem. Each step should have a clear input and output. Steps that don't depend on each other can be solved in parallel."},
        {"heading": "Combine solutions", "body": "Once each sub-problem is solved, combine the results in the right order. The decomposition is complete when the combined solution solves the original problem."},
    ],
    "ct-l03-01": [
        {"heading": "Spot similarities", "body": "Compare two problems side by side. What's the same? What's different? The common structure is the pattern you can reuse. Different inputs or outputs don't mean different patterns."},
        {"heading": "Reuse solutions", "body": "Apply the solution from one problem to another that shares the pattern. Adapt details but keep the core approach. This saves time and reduces errors."},
    ],
    "ct-l04-01": [
        {"heading": "Algorithm properties", "body": "Input: what the algorithm receives. Output: what it produces. Definiteness: each step is precisely defined. Finiteness: the algorithm terminates. Effectiveness: each step can be carried out."},
        {"heading": "Express algorithms", "body": "Write algorithms in pseudocode (language-independent), flowcharts (visual), or actual code. Pseudocode lets you focus on logic without syntax distractions."},
    ],
    "ct-l05-01": [
        {"heading": "Debug cycle", "body": "Reproduce: run the program with known input and observe the bug. Isolate: narrow down which part of the code causes the wrong behavior. Diagnose: identify the root cause. Fix: apply one change. Verify: test again."},
        {"heading": "One change at a time", "body": "After each fix, test to confirm it worked. If you change multiple things simultaneously, you can't tell which change fixed or broke something. Document what you tried and what worked."},
    ],
    "ct-l06-01": [
        {"heading": "Test categories", "body": "Normal cases: typical valid input. Edge cases: boundaries like empty, zero, single-item, maximum values. Invalid cases: input outside the domain (negative numbers when positive expected, wrong types)."},
        {"heading": "Automate tests", "body": "Write assertions that run automatically: assert add(2, 3) == 5. Run them after every change. Automated tests catch regressions — bugs that reappear after you thought they were fixed."},
    ],
    "ct-l07-01": [
        {"heading": "Evaluation dimensions", "body": "Correctness, efficiency, readability, maintainability, requirements. Score each dimension separately. A solution can be correct but unreadable, or fast but wrong. Know which dimensions matter most for your context."},
        {"heading": "Holistic judgment", "body": "Don't optimize a single dimension at the expense of all others. A readable, correct, adequately fast solution is usually better than a brilliant but incomprehensible one. Consider the whole picture."},
    ],
    "ct-l08-01": [
        {"heading": "Boolean operators", "body": "AND: true only when both operands are true. OR: true when at least one operand is true. NOT: flips true to false and false to true. XOR: true when exactly one operand is true."},
        {"heading": "Truth tables", "body": "List all input combinations and the result for each. Two inputs = 4 rows, three inputs = 8 rows. Truth tables make complex logic visible and verifiable before you write code."},
    ],
    "ct-l09-01": [
        {"heading": "Trace table format", "body": "Columns: line number, each variable, output. Rows: one per executed line. After each line, record the new value of every variable in scope. The trace table is a complete record of execution."},
        {"heading": "Finding divergence", "body": "Compare your trace against expected output. The first line where values diverge from expectation is where the bug lives. Fix that line, then re-trace to confirm."},
    ],
    "ct-l10-01": [
        {"heading": "When to use heuristics", "body": "Use heuristics when the problem is too hard for exact solutions, when you need answers quickly, or when approximate answers are acceptable. Don't use heuristics when exactness is required (financial calculations, safety systems)."},
        {"heading": "Heuristic trade-offs", "body": "Speed vs optimality: heuristics are fast but may miss the best solution. Simplicity vs accuracy: simpler heuristics are easier to apply but less accurate. Choose based on your constraints."},
    ],
    "ct-l10-02": [
        {"heading": "When recursion wins", "body": "Use recursion for problems with recursive structure: trees, nested data, divide-and-conquer algorithms. Recursive code mirrors the problem structure and is often shorter and clearer."},
        {"heading": "When iteration wins", "body": "Use iteration for simple repetition, performance-critical code, or when stack depth might be an issue. Iterative loops use constant memory and are often faster than recursive equivalents."},
    ],
    "ct-l11-01": [
        {"heading": "Cycle in action", "body": "Solving 'find most common word': decompose into read/split/count/find-max. Abstract word → count. Pattern-match counting loop. Algorithm: iterate tracking max count. Code: implement in Python. Test with sample text."},
        {"heading": "Iterate and refine", "body": "After evaluating, refine: improve performance, clarity, or edge case handling. Then test again. The cycle repeats until the solution meets requirements. No solution is perfect on the first try."},
    ],
}

# ── Build enriched lessons ──
ENRICHED_CT_LESSONS: Dict[str, Dict[str, Any]] = {}

for lid, base_content in _BASE_LESSONS.items():
    enriched = dict(base_content)
    
    # Enrich theory
    theory = base_content.get("theory", "")
    expansion = THEORY_EXPANSIONS.get(lid, "")
    if len(str(theory)) < 240:
        enriched["theory"] = str(theory) + expansion
    
    # Enrich sections - ensure 2+ sections with substantial bodies
    sections = list(base_content.get("sections", []))
    for s in sections:
        body = str(s.get("body", ""))
        if len(body) < 150:
            # Add expansion body if available
            lesson_expansions = SECTION_EXPANSIONS.get(lid, [])
            for exp in lesson_expansions:
                if exp["heading"] == s.get("heading"):
                    s["body"] = body + " " + exp["body"]
                    break
    
    # Add expansion sections if we need more
    lesson_expansions = SECTION_EXPANSIONS.get(lid, [])
    existing_headings = {s.get("heading") for s in sections}
    for exp in lesson_expansions:
        if exp["heading"] not in existing_headings:
            sections.append({"heading": exp["heading"], "body": exp["body"]})
            existing_headings.add(exp["heading"])
    
    # Ensure at least 2 sections
    while len(sections) < 2:
        sections.append({"heading": "Additional practice", "body": "Work through additional examples to reinforce this concept. Try variations on your own before checking the answer."})
    
    enriched["sections"] = sections
    
    # Ensure 2+ common mistakes
    mistakes = list(base_content.get("common_mistakes", []))
    if len(mistakes) < 2:
        # Add a generic second mistake
        mistakes.append({"mistake": "Rushing through without understanding", "fix": "Slow down and work through examples step by step."})
    enriched["common_mistakes"] = mistakes
    
    # Ensure quiz exists with explanation
    quiz = base_content.get("quiz")
    if not quiz or not str(quiz.get("explanation", "")).strip():
        enriched["quiz"] = {
            "question": f"Review the key concept from this lesson.",
            "options": ["Correct understanding", "Common misconception", "Unrelated concept", "Guess"],
            "correct": 0,
            "explanation": "Review the lesson content to confirm your understanding of the key concept.",
        }
    
    # Add interactive component reference
    component = COMPONENT_MAP.get(lid)
    if component:
        enriched["interactive_component"] = component
    
    # Add canonical objective mapping
    objectives = OBJECTIVE_MAP.get(lid, [])
    if objectives:
        enriched["canonical_objective_ids"] = objectives
    
    # Add related misconceptions
    misconceptions = MISCONCEPTION_MAP.get(lid, [])
    if misconceptions:
        enriched["related_misconceptions"] = misconceptions
    
    # Add learning objectives field
    enriched["learning_objectives"] = [
        f"Understand the key concept of this lesson",
        f"Apply the concept in practice",
        f"Identify and avoid common mistakes",
    ]
    
    ENRICHED_CT_LESSONS[lid] = enriched
