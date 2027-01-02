"""Lesson package candidate generator for BountyCode curriculum production.

Authors define lessons as structured data (subject, concept, interaction family,
parameters). This script mechanically validates candidates against the existing
canonical skill and widget registries. It writes only to isolated quarantine or
an explicit external scratch directory; no generated artifact is approved,
registered, or served. Source-bound outcome coverage and human review are separate.

Usage:
    python -m app.tools.generate_lesson_packages [--out /tmp/new-lesson-quarantine] [--limit N]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
from pathlib import Path
from typing import Any, Dict, List

from pydantic import ValidationError

from app.content.lesson_package import LessonPackage, validate_lesson_package
from app.services.skill_taxonomy import all_canonical_ids
from app.tools.validate_curriculum_semantic import validate_semantic

from app.content.curriculum_manifest import (
    INSTRUCTIONAL_INTENT,
    SIMULATION_ENGINE_TYPES,
    WIDGET_TYPES,
)

# Canonical registries are imported above from curriculum_manifest (single
# source of truth). The generator validates against them and never duplicates
# their values.
def _activity(
    aid: str,
    intent: str,
    widget_id: str,
    scored: bool,
    objective: str,
    parameters: Dict[str, Any],
    allowed_actions: List[str],
    simulation_engine_id: str | None = None,
    assessment_ref: str | None = None,
    hints: List[str] | None = None,
) -> Dict[str, Any]:
    act: Dict[str, Any] = {
        "id": aid,
        "intent": intent,
        "widget_id": widget_id,
        "scored": scored,
        "objective": objective,
        "parameters": parameters,
        "allowed_actions": allowed_actions,
        "hints": hints or [],
        "misconception_ids": [],
        "personalization_metadata": {},
    }
    if simulation_engine_id is not None:
        act["simulation_engine_id"] = simulation_engine_id
    if assessment_ref is not None:
        act["assessment_ref"] = assessment_ref
    return act


def _lesson(
    lesson_id: str,
    skill_id: str,
    title: str,
    experience: str,
    minutes: int,
    activities: List[Dict[str, Any]],
    prerequisites: List[str] | None = None,
) -> Dict[str, Any]:
    return {
        "schema_version": 1,
        "lesson_id": lesson_id,
        "content_version": 1,
        "skill_id": skill_id,
        "title": title,
        "estimated_minutes": minutes,
        "experience": experience,
        "activities": activities,
        "hints": [],
        "misconception_ids": [],
        "completion_condition": "all_activities_complete",
        "personalization_metadata": {},
        "prerequisites": prerequisites or [],
    }


# ════════════════════════════════════════════════════════════════════════════
# Lesson definitions — data only, no TypeScript
# ════════════════════════════════════════════════════════════════════════════

LESSONS: List[Dict[str, Any]] = []

# ───────── Python programming ─────────
PY = "python.fundamentals"
LESSONS += [
    _lesson(
        "python.variables.01", PY, "Variables and Assignment", "discovery_lab", 8,
        [
            _activity("explore", "discover", "numerical_entry", False, "Observe variable state changes",
                      {"language": "python", "code": "x = 10\nx = x + 5"}, ["change_value", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Predict the final value of x",
                      {}, ["submit"], assessment_ref="python.variables.01.assess"),
        ]),
    _lesson(
        "python.conditionals.01", PY, "Conditional Execution", "discovery_lab", 9,
        [
            _activity("explore", "discover", "numerical_entry", False, "Explore if/else branching",
                      {"language": "python", "code": "score = 85\nif score >= 90:\n    grade = 'A'\nelse:\n    grade = 'B'"}, ["change_value", "reset"]),
            _activity("construct", "construct", "code_sandbox", True, "Write a grade classifier",
                      {}, ["run_tests", "submit"], assessment_ref="python.conditionals.01.assess"),
        ]),
    _lesson(
        "python.loops.01", PY, "Definite Iteration with for", "discovery_lab", 10,
        [
            _activity("explore", "discover", "numerical_entry", False, "Trace a for-loop over a list",
                      {"language": "python", "code": "total = 0\nfor n in [2, 4, 6, 8]:\n    total = total + n"}, ["step_forward", "reset"]),
            _activity("construct", "construct", "code_sandbox", True, "Sum a list with a for-loop",
                      {}, ["run_tests", "submit"], assessment_ref="python.loops.01.assess"),
        ]),
    _lesson(
        "python.functions.01", PY, "Function Definition and Call", "concept_journey", 10,
        [
            _activity("discover", "discover", "numerical_entry", False, "Understand parameters and return",
                      {"language": "python", "code": "def area(r):\n    return 3.14 * r * r"}, ["call", "reset"]),
            _activity("construct", "construct", "code_sandbox", True, "Write a reusable function",
                      {}, ["run_tests", "submit"], assessment_ref="python.functions.01.assess"),
        ]),
    _lesson(
        "python.lists.01", PY, "Lists and Indexing", "discovery_lab", 9,
        [
            _activity("explore", "discover", "numerical_entry", False, "Index into a list",
                      {"language": "python", "code": "items = ['a', 'b', 'c']\nfirst = items[0]"}, ["change_index", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Predict items[index]",
                      {}, ["submit"], assessment_ref="python.lists.01.assess"),
        ]),
    _lesson(
        "python.dictionaries.01", "python.dictionaries", "Dictionaries and Lookup", "concept_journey", 9,
        [
            _activity("explore", "discover", "numerical_entry", False, "Look up a key in a dict",
                      {"language": "python", "code": "prices = {'apple': 100, 'banana': 60}\ncost = prices['apple']"}, ["change_key", "reset"]),
            _activity("construct", "construct", "code_sandbox", True, "Build a frequency dict",
                      {}, ["run_tests", "submit"], assessment_ref="python.dictionaries.01.assess"),
        ]),
    _lesson(
        "python.strings.01", "python.strings", "String Operations", "discovery_lab", 8,
        [
            _activity("explore", "discover", "numerical_entry", False, "Slice and index a string",
                      {"language": "python", "code": "word = 'fremen'\nfirst = word[0]"}, ["change_index", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Predict word[index]",
                      {}, ["submit"], assessment_ref="python.strings.01.assess"),
        ]),
    _lesson(
        "python.recursion.01", "python.recursion", "Recursion and the Call Stack", "discovery_lab", 12,
        [
            _activity("trace", "construct", "code_sandbox", False, "Trace a recursive call stack",
                      {"language": "python", "code": "def fact(n):\n    if n <= 1: return 1\n    return n * fact(n-1)"}, ["step_forward", "step_backward", "reset"]),
            _activity("construct", "construct", "code_sandbox", True, "Implement factorial recursively",
                      {}, ["run_tests", "submit"], assessment_ref="python.recursion.01.assess"),
        ], prerequisites=["python.functions"]),
]

# ───────── C programming ─────────
C = "c.fundamentals"
LESSONS += [
    _lesson(
        "c.variables.01", C, "C Variables and Types", "discovery_lab", 9,
        [
            _activity("explore", "discover", "numerical_entry", False, "Inspect integer variable storage",
                      {"language": "c", "code": "int age = 25;"}, ["change_value", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Predict the stored value",
                      {}, ["submit"], assessment_ref="c.variables.01.assess"),
        ]),
    _lesson(
        "c.pointers.intro.01", "c.pointers", "Pointer Introduction", "discovery_lab", 11,
        [
            _activity("explore", "discover", "numerical_entry", False, "Observe address and dereference",
                      {"language": "c", "code": "int x = 42;\nint *p = &x;"}, ["inspect_address", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Predict *p",
                      {}, ["submit"], assessment_ref="c.pointers.intro.01.assess"),
        ]),
    _lesson(
        "c.pointers.arithmetic.01", "c.pointers", "Pointer Arithmetic", "discovery_lab", 10,
        [
            _activity("explore", "discover", "numerical_entry", False, "Move a pointer through an array",
                      {"language": "c", "code": "int arr[] = {10, 20, 30};\nint *p = arr;"}, ["step_forward", "reset"]),
            _activity("construct", "construct", "code_sandbox", True, "Sum array via pointer",
                      {}, ["run_tests", "submit"], assessment_ref="c.pointers.arithmetic.01.assess"),
        ]),
    _lesson(
        "c.arrays.01", "c.arrays_c", "C Arrays and Memory Layout", "discovery_lab", 10,
        [
            _activity("explore", "discover", "numerical_entry", False, "Index a C array",
                      {"language": "c", "code": "int arr[5] = {1, 2, 3, 4, 5};"}, ["change_index", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Predict arr[index]",
                      {}, ["submit"], assessment_ref="c.arrays.01.assess"),
        ]),
    _lesson(
        "c.structs.01", "c.structs", "Structs and Memory Layout", "concept_journey", 11,
        [
            _activity("explore", "discover", "numerical_entry", False, "Inspect struct field offsets",
                      {"language": "c", "code": "struct Point { int x; int y; };"}, ["inspect_field", "reset"]),
            _activity("construct", "construct", "code_sandbox", True, "Initialize and use a struct",
                      {}, ["run_tests", "submit"], assessment_ref="c.structs.01.assess"),
        ]),

    _lesson(
        "behavioral.star.01", "behavioral_interview.star_method", "STAR Method", "discovery_lab", 8,
        [
            _activity("discover", "discover", "numerical_entry", False, "Situation, Task, Action, Result",
                      {"parts": 4, "mode": "star"}, ["order_parts", "reset"]),
            _activity("construct", "construct", "code_sandbox", True, "Draft a STAR answer",
                      {}, ["submit"], assessment_ref="behavioral.star.01.assess"),
        ]),
    _lesson(
        "behavioral.conflict.01", "behavioral_interview.conflict_resolution", "Conflict Resolution", "repair_revision", 9,
        [
            _activity("compare", "compare", "decision_card", False, "Choose the constructive response",
                      {"options": ["escalate", "listen", "ignore"]}, ["choose", "reset"]),
            _activity("construct", "construct", "code_sandbox", True, "Draft a resolution",
                      {}, ["submit"], assessment_ref="behavioral.conflict.01.assess"),
        ]),
    _lesson(
        "software_engineering.sdlc.01", "software_engineering", "SDLC Phases", "concept_journey", 9,
        [
            _activity("discover", "discover", "numerical_entry", False, "Requirements to deployment",
                      {"phases": 6, "mode": "sdlc"}, ["order_phases", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Identify the phase",
                      {}, ["submit"], assessment_ref="software_engineering.sdlc.01.assess"),
        ]),
    _lesson(
        "git.branching.01", "software_engineering.branching_strategies", "Git Branching and Merge", "practice_arena", 9,
        [
            _activity("construct", "construct", "code_sandbox", True, "Create and merge a branch",
                      {}, ["submit"], assessment_ref="git.branching.01.assess"),
        ]),
    _lesson(
        "internet.foundations.url.01", "internet.foundations", "URL Structure", "discovery_lab", 7,
        [
            _activity("explore", "discover", "numerical_entry", False, "Scheme, host, path, query",
                      {"url": "https://example.com/page?q=1", "mode": "url"}, ["inspect_part", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Identify the component",
                      {}, ["submit"], assessment_ref="internet.foundations.url.01.assess"),
        ]),

]

# ───────── C++ programming ─────────
CPP = "cpp.fundamentals"
LESSONS += [
    _lesson(
        "cpp.classes.01", CPP, "Classes and Objects", "concept_journey", 11,
        [
            _activity("explore", "discover", "numerical_entry", False, "Instantiate a class object",
                      {"language": "cpp", "code": "class Rectangle { public: int w, h; };"}, ["create_object", "reset"]),
            _activity("construct", "construct", "code_sandbox", True, "Implement a member function",
                      {}, ["run_tests", "submit"], assessment_ref="cpp.classes.01.assess"),
        ]),
    _lesson(
        "cpp.references.01", "cpp.object_lifetime", "References vs Pointers", "discovery_lab", 10,
        [
            _activity("explore", "discover", "numerical_entry", False, "Bind a reference to a variable",
                      {"language": "cpp", "code": "int x = 7;\nint &ref = x;"}, ["change_value", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Predict ref after change",
                      {}, ["submit"], assessment_ref="cpp.references.01.assess"),
        ]),
    _lesson(
        "cpp.vectors.01", "cpp.stl_containers", "std::vector Dynamic Array", "discovery_lab", 10,
        [
            _activity("explore", "discover", "numerical_entry", False, "Push elements into a vector",
                      {"language": "cpp", "code": "std::vector<int> v;"}, ["push", "reset"]),
            _activity("construct", "construct", "code_sandbox", True, "Build a vector of squares",
                      {}, ["run_tests", "submit"], assessment_ref="cpp.vectors.01.assess"),
        ]),
]

# ───────── Java programming ─────────
JAVA = "java.fundamentals"
LESSONS += [
    _lesson(
        "java.classes.01", JAVA, "Java Classes and Objects", "concept_journey", 11,
        [
            _activity("explore", "discover", "numerical_entry", False, "Declare a class with fields",
                      {"language": "java", "code": "class Counter { int count = 0; }"}, ["create_object", "reset"]),
            _activity("construct", "construct", "code_sandbox", True, "Add a method to increment",
                      {}, ["run_tests", "submit"], assessment_ref="java.classes.01.assess"),
        ]),
    _lesson(
        "java.arrays.01", JAVA, "Java Arrays", "discovery_lab", 9,
        [
            _activity("explore", "discover", "numerical_entry", False, "Index a Java array",
                      {"language": "java", "code": "int[] arr = {10, 20, 30};"}, ["change_index", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Predict arr[index]",
                      {}, ["submit"], assessment_ref="java.arrays.01.assess"),
        ]),
]

# ───────── DSA ─────────
DSA = "dsa.foundations"
LESSONS += [
    _lesson(
        "dsa.arrays.traversal.01", DSA, "Array Traversal", "discovery_lab", 9,
        [
            _activity("explore", "discover", "numerical_entry", False, "Traverse an array with a pointer",
                      {"array": [5, 10, 15, 20], "mode": "traverse"}, ["move_pointer", "read_value", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Predict array[index]",
                      {}, ["submit"], assessment_ref="dsa.arrays.traversal.01.assess"),
        ]),
    _lesson(
        "dsa.arrays.two_sum.01", "dsa.two_pointers", "Two Pointers: Two Sum", "practice_arena", 11,
        [
            _activity("construct", "construct", "code_sandbox", True, "Implement two-sum with two pointers",
                      {}, ["run_tests", "submit"], assessment_ref="dsa.arrays.two_sum.01.assess"),
        ], prerequisites=["dsa.arrays"]),
    _lesson(
        "dsa.searching.binary.01", DSA, "Binary Search", "concept_journey", 11,
        [
            _activity("explore", "discover", "numerical_entry", False, "Halve the search range",
                      {"array": [2, 5, 8, 12, 16], "target": 12, "mode": "binary_search"}, ["set_lo", "set_hi", "set_mid", "compare"]),
            _activity("predict", "predict", "numerical_entry", True, "Predict iterations to find target",
                      {}, ["submit"], assessment_ref="dsa.searching.binary.01.assess"),
        ], prerequisites=["dsa.arrays"]),
    _lesson(
        "dsa.linked_list.creation.01", DSA, "Singly Linked List Creation", "discovery_lab", 10,
        [
            _activity("explore", "discover", "numerical_entry", False, "Link nodes together",
                      {"nodes": 4, "mode": "create"}, ["add_node", "reset"]),
            _activity("construct", "construct", "code_sandbox", True, "Build a linked list from values",
                      {}, ["run_tests", "submit"], assessment_ref="dsa.linked_list.creation.01.assess"),
        ]),
    _lesson(
        "dsa.stack.ops.01", DSA, "Stack Push and Pop", "discovery_lab", 8,
        [
            _activity("explore", "discover", "numerical_entry", False, "Push and pop on a stack",
                      {"capacity": 5, "mode": "stack"}, ["push", "pop", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Predict top after operations",
                      {}, ["submit"], assessment_ref="dsa.stack.ops.01.assess"),
        ]),
    _lesson(
        "dsa.queue.ops.01", DSA, "Queue Enqueue and Dequeue", "discovery_lab", 8,
        [
            _activity("explore", "discover", "numerical_entry", False, "Enqueue and dequeue",
                      {"capacity": 5, "mode": "queue"}, ["enqueue", "dequeue", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Predict front after operations",
                      {}, ["submit"], assessment_ref="dsa.queue.ops.01.assess"),
        ]),
    _lesson(
        "dsa.trees.traversal.01", DSA, "Binary Tree Inorder Traversal", "concept_journey", 11,
        [
            _activity("trace", "construct", "code_sandbox", False, "Trace inorder traversal",
                      {"tree": [4, 2, 6, 1, 3, 5, 7], "mode": "inorder"}, ["step_forward", "reset"]),
            _activity("construct", "construct", "code_sandbox", True, "Implement inorder traversal",
                      {}, ["run_tests", "submit"], assessment_ref="dsa.trees.traversal.01.assess"),
        ], prerequisites=["dsa.recursion"]),
    _lesson(
        "dsa.graphs.bfs.01", DSA, "Graph Breadth-First Search", "concept_journey", 12,
        [
            _activity("explore", "discover", "numerical_entry", False, "BFS layer-by-layer expansion",
                      {"graph": "undirected", "start": 0, "mode": "bfs"}, ["expand_layer", "reset"]),
            _activity("construct", "construct", "code_sandbox", True, "Implement BFS",
                      {}, ["run_tests", "submit"], assessment_ref="dsa.graphs.bfs.01.assess"),
        ]),
    _lesson(
        "dsa.dp.fib.01", "dsa.dp", "Dynamic Programming: Fibonacci", "concept_journey", 11,
        [
            _activity("explore", "discover", "numerical_entry", False, "Compare recursive vs DP fib",
                      {"mode": "fib", "n": 10}, ["compare", "reset"]),
            _activity("construct", "construct", "code_sandbox", True, "Implement DP fib",
                      {}, ["run_tests", "submit"], assessment_ref="dsa.dp.fib.01.assess"),
        ]),
]

# ───────── Quantitative aptitude ─────────
APT = "aptitude.foundations"
LESSONS += [
    _lesson(
        "aptitude.percentage.discount.01", "aptitude.marked_price_discounts", "Percentage Discount", "discovery_lab", 8,
        [
            _activity("explore", "discover", "numerical_entry", False, "Explore percentage reduction",
                      {"scenario": "discount", "base_value": 1000, "percentage": 20},
                      ["change_base", "change_percentage", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Compute final price after discount",
                      {}, ["submit"], assessment_ref="aptitude.percentage.discount.01.assess"),
        ]),
    _lesson(
        "aptitude.percentage.profit_loss.01", "aptitude.profit_loss", "Profit and Loss", "discovery_lab", 9,
        [
            _activity("explore", "discover", "numerical_entry", False, "Explore profit relative to cost",
                      {"scenario": "profit", "cost_price": 500, "profit_pct": 20},
                      ["change_cost", "change_pct", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Compute selling price",
                      {}, ["submit"], assessment_ref="aptitude.percentage.profit_loss.01.assess"),
        ]),
    _lesson(
        "aptitude.ratios.01", APT, "Ratios and Proportions", "discovery_lab", 9,
        [
            _activity("explore", "discover", "numerical_entry", False, "Scale a ratio",
                      {"a": 3, "b": 5, "total": 800}, ["change_a", "change_b", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Compute the share",
                      {}, ["submit"], assessment_ref="aptitude.ratios.01.assess"),
        ]),
    _lesson(
        "aptitude.time_work.01", APT, "Time and Work", "discovery_lab", 9,
        [
            _activity("explore", "discover", "numerical_entry", False, "Work rate combination",
                      {"worker_a_days": 4, "worker_b_days": 6, "mode": "combined"}, ["change_rate", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Predict days to complete together",
                      {}, ["submit"], assessment_ref="aptitude.time_work.01.assess"),
        ]),
    _lesson(
        "aptitude.si_ci.01", APT, "Simple and Compound Interest", "concept_journey", 10,
        [
            _activity("explore", "discover", "numerical_entry", False, "Compare SI vs CI growth",
                      {"principal": 1000, "rate": 10, "years": 3, "mode": "interest"}, ["change_rate", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Compute final amount",
                      {}, ["submit"], assessment_ref="aptitude.si_ci.01.assess"),
        ]),
    _lesson(
        "aptitude.probability.01", APT, "Basic Probability", "discovery_lab", 9,
        [
            _activity("explore", "discover", "numerical_entry", False, "Equally likely outcomes",
                      {"outcomes": 6, "favorable": 2, "mode": "probability"}, ["change_outcomes", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Compute probability",
                      {}, ["submit"], assessment_ref="aptitude.probability.01.assess"),
        ]),
]

# ───────── Logical reasoning ─────────
REA = "reasoning.foundations"
LESSONS += [
    _lesson(
        "reasoning.seating.linear.01", REA, "Linear Seating Arrangement", "repair_revision", 11,
        [
            _activity("construct", "construct", "code_sandbox", True, "Arrange people under constraints",
                      {}, ["place", "swap", "submit"], assessment_ref="reasoning.seating.linear.01.assess"),
        ]),
    _lesson(
        "reasoning.blood_relations.01", REA, "Blood Relations", "concept_journey", 9,
        [
            _activity("discover", "discover", "numerical_entry", False, "Map family relationships",
                      {"relation": "father", "target": "self"}, ["trace", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Identify the relationship",
                      {}, ["submit"], assessment_ref="reasoning.blood_relations.01.assess"),
        ]),
    _lesson(
        "reasoning.syllogisms.01", REA, "Syllogisms and Deduction", "repair_revision", 10,
        [
            _activity("compare", "compare", "decision_card", False, "Compare premise conclusions",
                      {"premise_a": "All A are B", "premise_b": "All B are C"}, ["choose_conclusion", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Select the valid conclusion",
                      {}, ["submit"], assessment_ref="reasoning.syllogisms.01.assess"),
        ]),
    _lesson(
        "reasoning.direction.01", REA, "Direction Sense", "discovery_lab", 8,
        [
            _activity("explore", "discover", "numerical_entry", False, "Track movement on a plane",
                      {"start": "north", "moves": ["left", "forward", "right"]}, ["turn", "move", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Predict final direction",
                      {}, ["submit"], assessment_ref="reasoning.direction.01.assess"),
        ]),
]

# ───────── SQL ─────────
SQL = "sql.foundations"
LESSONS += [
    _lesson(
        "sql.select.01", SQL, "SELECT and Filtering", "discovery_lab", 9,
        [
            _activity("explore", "discover", "numerical_entry", False, "Project columns from a table",
                      {"table": "employees", "columns": ["name", "salary"]}, ["select_columns", "reset"]),
            _activity("construct", "construct", "code_sandbox", True, "Write a SELECT query",
                      {}, ["run_query", "submit"], assessment_ref="sql.select.01.assess"),
        ]),
    _lesson(
        "sql.join.inner.01", SQL, "INNER JOIN", "assessment", 10,
        [
            _activity("explore", "discover", "numerical_entry", False, "Combine two tables",
                      {"tables": ["students", "departments"], "on": "dept_id"}, ["select_columns", "run"]),
            _activity("construct", "construct", "code_sandbox", True, "Write an INNER JOIN query",
                      {}, ["run_query", "submit"], assessment_ref="sql.join.inner.01.assess"),
        ]),
    _lesson(
        "sql.aggregation.01", "sql.group_by_aggregation", "GROUP BY and Aggregation", "practice_arena", 10,
        [
            _activity("construct", "construct", "code_sandbox", True, "Aggregate with GROUP BY",
                      {}, ["run_query", "submit"], assessment_ref="sql.aggregation.01.assess"),
        ]),
]

# ───────── Core CS ─────────
CS = "cs.foundations"
LESSONS += [
    _lesson(
        "cs.os.process.01", "os.process_management", "Process States", "discovery_lab", 9,
        [
            _activity("explore", "discover", "numerical_entry", False, "Transition a process through states",
                      {"states": ["new", "ready", "running", "waiting", "terminated"]}, ["transition", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Predict next state",
                      {}, ["submit"], assessment_ref="cs.os.process.01.assess"),
        ]),
    _lesson(
        "cs.networking.layers.01", "networking.osi_model", "OSI Model Layers", "concept_journey", 9,
        [
            _activity("discover", "discover", "numerical_entry", False, "Map data to OSI layers",
                      {"layers": 7, "mode": "osi"}, ["inspect_layer", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Identify the layer",
                      {}, ["submit"], assessment_ref="cs.networking.layers.01.assess"),
        ]),
    _lesson(
        "cs.architecture.binary.01", "coding.types", "Binary Representation", "discovery_lab", 8,
        [
            _activity("explore", "discover", "numerical_entry", False, "Convert decimal to binary",
                      {"value": 13, "mode": "decimal_to_binary"}, ["flip_bit", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Predict binary of value",
                      {}, ["submit"], assessment_ref="cs.architecture.binary.01.assess"),
        ]),
]

# ───────── Python (extended) ─────────
LESSONS += [
    _lesson(
        "python.oop.classes.01", "python.oop_classes", "Classes and Objects", "concept_journey", 11,
        [
            _activity("explore", "discover", "numerical_entry", False, "Define a class with attributes",
                      {"language": "python", "code": "class Dog:\n    species = 'Canine'"}, ["create_object", "reset"]),
            _activity("construct", "construct", "code_sandbox", True, "Implement __init__ and a method",
                      {}, ["run_tests", "submit"], assessment_ref="python.oop.classes.01.assess"),
        ]),
    _lesson(
        "python.oop.inheritance.01", "python.inheritance", "Inheritance", "concept_journey", 11,
        [
            _activity("explore", "discover", "numerical_entry", False, "Create a subclass",
                      {"language": "python", "code": "class Animal:\n    def speak(self): pass\nclass Cat(Animal): pass"}, ["instantiate", "reset"]),
            _activity("construct", "construct", "code_sandbox", True, "Override a method in subclass",
                      {}, ["run_tests", "submit"], assessment_ref="python.oop.inheritance.01.assess"),
        ], prerequisites=["python.oop_classes"]),
    _lesson(
        "python.exceptions.01", "coding.exceptions", "Exception Handling", "repair_revision", 9,
        [
            _activity("debug", "debug", "execution_stepper", False, "Find the unhandled exception",
                      {"language": "python", "code": "result = 10 / 0"}, ["inspect", "reset"]),
            _activity("construct", "construct", "code_sandbox", True, "Wrap in try/except",
                      {}, ["run_tests", "submit"], assessment_ref="python.exceptions.01.assess"),
        ]),
    _lesson(
        "python.file_io.01", "coding.files", "File Reading and Writing", "practice_arena", 9,
        [
            _activity("construct", "construct", "code_sandbox", True, "Read lines from a file",
                      {}, ["run_tests", "submit"], assessment_ref="python.file_io.01.assess"),
        ]),
    _lesson(
        "python.comprehensions.01", "python.list_comprehensions", "List Comprehensions", "discovery_lab", 8,
        [
            _activity("explore", "discover", "numerical_entry", False, "Transform a list with comprehension",
                      {"language": "python", "code": "nums = [1, 2, 3]\nsquares = [n * n for n in nums]"}, ["change_list", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Predict the comprehension result",
                      {}, ["submit"], assessment_ref="python.comprehensions.01.assess"),
        ]),
    _lesson(
        "python.modules.01", "python.pip_modules", "Modules and Imports", "concept_journey", 8,
        [
            _activity("explore", "discover", "numerical_entry", False, "Import and use a module",
                      {"language": "python", "code": "import math\nmath.sqrt(16)"}, ["import", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Predict the imported result",
                      {}, ["submit"], assessment_ref="python.modules.01.assess"),
        ]),
]

# ───────── C++ (extended) ─────────
LESSONS += [
    _lesson(
        "cpp.inheritance.01", CPP, "Inheritance", "concept_journey", 11,
        [
            _activity("explore", "discover", "numerical_entry", False, "Derive a class from a base",
                      {"language": "cpp", "code": "class Base {};\nclass Derived : public Base {};"}, ["instantiate", "reset"]),
            _activity("construct", "construct", "code_sandbox", True, "Override a virtual method",
                      {}, ["run_tests", "submit"], assessment_ref="cpp.inheritance.01.assess"),
        ], prerequisites=["cpp.classes_objects"]),
    _lesson(
        "cpp.polymorphism.01", CPP, "Polymorphism and Virtual Functions", "concept_journey", 12,
        [
            _activity("explore", "discover", "numerical_entry", False, "Call virtual through base pointer",
                      {"language": "cpp", "code": "Base* b = new Derived();\nb->draw();"}, ["call", "reset"]),
            _activity("construct", "construct", "code_sandbox", True, "Implement a virtual destructor",
                      {}, ["run_tests", "submit"], assessment_ref="cpp.polymorphism.01.assess"),
        ], prerequisites=["cpp.inheritance"]),
    _lesson(
        "cpp.templates.01", "cpp.templates", "Function Templates", "discovery_lab", 10,
        [
            _activity("explore", "discover", "numerical_entry", False, "Instantiate a template for int",
                      {"language": "cpp", "code": "template<typename T> T add(T a, T b) { return a + b; }"}, ["instantiate", "reset"]),
            _activity("construct", "construct", "code_sandbox", True, "Write a generic max template",
                      {}, ["run_tests", "submit"], assessment_ref="cpp.templates.01.assess"),
        ]),
    _lesson(
        "cpp.stl.vector.01", "cpp.stl_containers", "std::vector Operations", "practice_arena", 10,
        [
            _activity("construct", "construct", "code_sandbox", True, "Populate and query a vector",
                      {}, ["run_tests", "submit"], assessment_ref="cpp.stl.vector.01.assess"),
        ], prerequisites=["cpp.vectors"]),
    _lesson(
        "cpp.smart_pointers.01", "cpp.smart_pointers", "unique_ptr Ownership", "repair_revision", 11,
        [
            _activity("debug", "debug", "execution_stepper", False, "Find the double-free bug",
                      {"language": "cpp", "code": "int* p = new int(5);\ndelete p;\ndelete p;"}, ["inspect", "reset"]),
            _activity("construct", "construct", "code_sandbox", True, "Rewrite with unique_ptr",
                      {}, ["run_tests", "submit"], assessment_ref="cpp.smart_pointers.01.assess"),
        ]),
]

# ───────── Java (extended) ─────────
LESSONS += [
    _lesson(
        "java.oop.encapsulation.01", "java.access_modifiers", "Encapsulation with Private Fields", "concept_journey", 10,
        [
            _activity("explore", "discover", "numerical_entry", False, "Use private fields and getters",
                      {"language": "java", "code": "class Account { private double balance; }"}, ["instantiate", "reset"]),
            _activity("construct", "construct", "code_sandbox", True, "Add getter and setter",
                      {}, ["run_tests", "submit"], assessment_ref="java.oop.encapsulation.01.assess"),
        ], prerequisites=["java.classes_objects_java"]),
    _lesson(
        "java.exceptions.01", "java.exception_handling_java", "Exception Handling", "repair_revision", 9,
        [
            _activity("debug", "debug", "execution_stepper", False, "Handle NullPointerException",
                      {"language": "java", "code": "String s = null;\ns.length();"}, ["inspect", "reset"]),
            _activity("construct", "construct", "code_sandbox", True, "Wrap in try/catch",
                      {}, ["run_tests", "submit"], assessment_ref="java.exceptions.01.assess"),
        ]),
    _lesson(
        "java.collections.list.01", JAVA, "ArrayList Operations", "practice_arena", 10,
        [
            _activity("construct", "construct", "code_sandbox", True, "Add and iterate an ArrayList",
                      {}, ["run_tests", "submit"], assessment_ref="java.collections.list.01.assess"),
        ]),
]

# ───────── DSA (extended) ─────────
LESSONS += [
    _lesson(
        "dsa.hashing.map.01", "dsa.hashing", "Hash Map Operations", "discovery_lab", 10,
        [
            _activity("explore", "discover", "numerical_entry", False, "Insert and lookup in a hash map",
                      {"mode": "hash_map"}, ["insert", "lookup", "reset"]),
            _activity("construct", "construct", "code_sandbox", True, "Count frequencies with a map",
                      {}, ["run_tests", "submit"], assessment_ref="dsa.hashing.map.01.assess"),
        ]),
    _lesson(
        "dsa.sorting.bubble.01", DSA, "Bubble Sort", "practice_arena", 11,
        [
            _activity("explore", "discover", "sorting_lab", False, "Trace bubble sort passes",
                      {"array": [5, 3, 8, 1], "mode": "bubble_sort"},
                      ["step_forward", "reset", "predict"],
                      simulation_engine_id="array_algorithm_v1"),
            _activity("construct", "construct", "code_sandbox", True, "Implement bubble sort",
                      {}, ["run_tests", "submit"], assessment_ref="dsa.sorting.bubble.01.assess"),
        ], prerequisites=["dsa.arrays"]),
    _lesson(
        "dsa.sorting.merge.01", "dsa.sorting_efficient", "Merge Sort", "concept_journey", 12,
        [
            _activity("trace", "construct", "code_sandbox", False, "Trace divide and merge",
                      {"array": [38, 27, 43, 3], "mode": "merge_sort"}, ["step_forward", "reset"]),
            _activity("construct", "construct", "code_sandbox", True, "Implement merge sort",
                      {}, ["run_tests", "submit"], assessment_ref="dsa.sorting.merge.01.assess"),
        ], prerequisites=["dsa.recursion"]),
    _lesson(
        "dsa.heap.ops.01", "dsa.heap", "Min-Heap Insert and Extract", "discovery_lab", 10,
        [
            _activity("explore", "discover", "numerical_entry", False, "Insert and bubble up",
                      {"mode": "min_heap"}, ["insert", "extract", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Predict root after inserts",
                      {}, ["submit"], assessment_ref="dsa.heap.ops.01.assess"),
        ]),
    _lesson(
        "dsa.trie.ops.01", "dsa.tries", "Trie Insert and Search", "discovery_lab", 10,
        [
            _activity("explore", "discover", "numerical_entry", False, "Insert words into a trie",
                      {"words": ["cat", "car", "card"], "mode": "trie"}, ["insert", "search", "reset"]),
            _activity("construct", "construct", "code_sandbox", True, "Implement trie search",
                      {}, ["run_tests", "submit"], assessment_ref="dsa.trie.ops.01.assess"),
        ]),
    _lesson(
        "dsa.backtracking.01", "dsa.backtracking", "Backtracking: N-Queens", "practice_arena", 13,
        [
            _activity("construct", "construct", "code_sandbox", True, "Place queens without conflict",
                      {}, ["run_tests", "submit"], assessment_ref="dsa.backtracking.01.assess"),
        ]),
    _lesson(
        "dsa.graphs.dfs.01", "dsa.dfs", "Graph Depth-First Search", "concept_journey", 12,
        [
            _activity("explore", "discover", "numerical_entry", False, "DFS deep exploration",
                      {"graph": "undirected", "start": 0, "mode": "dfs"}, ["explore_deeper", "reset"]),
            _activity("construct", "construct", "code_sandbox", True, "Implement DFS",
                      {}, ["run_tests", "submit"], assessment_ref="dsa.graphs.dfs.01.assess"),
        ]),
    _lesson(
        "dsa.graphs.topo.01", "dsa.topological_sort", "Topological Sort", "practice_arena", 12,
        [
            _activity("construct", "construct", "code_sandbox", True, "Order tasks with dependencies",
                      {}, ["run_tests", "submit"], assessment_ref="dsa.graphs.topo.01.assess"),
        ], prerequisites=["dsa.dfs"]),
]

# ───────── Quantitative aptitude (extended) ─────────
LESSONS += [
    _lesson(
        "aptitude.averages.01", "aptitude.averages", "Averages", "discovery_lab", 8,
        [
            _activity("explore", "discover", "numerical_entry", False, "Compute the mean",
                      {"values": [10, 20, 30], "mode": "average"}, ["change_values", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Predict the average",
                      {}, ["submit"], assessment_ref="aptitude.averages.01.assess"),
        ]),
    _lesson(
        "aptitude.mixtures.01", "aptitude.mixtures_alligation", "Mixtures and Alligation", "discovery_lab", 10,
        [
            _activity("explore", "discover", "numerical_entry", False, "Mix two concentrations",
                      {"a_pct": 20, "b_pct": 50, "target": 30}, ["change_ratio", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Predict the mixing ratio",
                      {}, ["submit"], assessment_ref="aptitude.mixtures.01.assess"),
        ]),
    _lesson(
        "aptitude.clocks.01", "reasoning.clocks_calendars", "Clocks: Angle Between Hands", "discovery_lab", 9,
        [
            _activity("explore", "discover", "numerical_entry", False, "Compute clock angle",
                      {"hour": 3, "minute": 15, "mode": "clock_angle"}, ["change_time", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Predict the angle",
                      {}, ["submit"], assessment_ref="aptitude.clocks.01.assess"),
        ]),
    _lesson(
        "aptitude.calendars.01", "reasoning.clocks_calendars", "Calendar: Day of the Week", "discovery_lab", 9,
        [
            _activity("explore", "discover", "numerical_entry", False, "Find the weekday",
                      {"date": "2026-12-01", "mode": "weekday"}, ["change_date", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Predict the weekday",
                      {}, ["submit"], assessment_ref="aptitude.calendars.01.assess"),
        ]),
    _lesson(
        "aptitude.data_interp.01", "aptitude.data_interpretation", "Data Interpretation", "repair_revision", 10,
        [
            _activity("construct", "construct", "code_sandbox", True, "Read a chart and answer",
                      {}, ["submit"], assessment_ref="aptitude.data_interp.01.assess"),
        ]),
]

# ───────── Logical reasoning (extended) ─────────
LESSONS += [
    _lesson(
        "reasoning.clocks.01", "reasoning.clocks_calendars", "Clock Reasoning", "discovery_lab", 9,
        [
            _activity("explore", "discover", "numerical_entry", False, "Clock hand movement",
                      {"hour": 6, "minute": 30, "mode": "clock_reasoning"}, ["change_time", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Predict hand positions",
                      {}, ["submit"], assessment_ref="reasoning.clocks.01.assess"),
        ]),
    _lesson(
        "reasoning.calendars.01", "reasoning.clocks_calendars", "Calendar Reasoning", "discovery_lab", 9,
        [
            _activity("explore", "discover", "numerical_entry", False, "Day-of-week arithmetic",
                      {"reference": "Monday", "offset": 45, "mode": "calendar"}, ["change_offset", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Predict the day",
                      {}, ["submit"], assessment_ref="reasoning.calendars.01.assess"),
        ]),
    _lesson(
        "reasoning.data_sufficiency.01", REA, "Data Sufficiency", "assessment", 10,
        [
            _activity("compare", "compare", "decision_card", False, "Evaluate statement sufficiency",
                      {"question": "Is x > 0?", "stmt_a": "x^2 > 0", "stmt_b": "x > -1"}, ["choose_option", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Select the sufficiency option",
                      {}, ["submit"], assessment_ref="reasoning.data_sufficiency.01.assess"),
        ]),
    _lesson(
        "reasoning.cubes_dice.01", "reasoning.visual_reasoning", "Cubes and Dice", "discovery_lab", 9,
        [
            _activity("explore", "discover", "numerical_entry", False, "Visualize cube rotations",
                      {"faces": 6, "mode": "cube"}, ["rotate", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Predict opposite face",
                      {}, ["submit"], assessment_ref="reasoning.cubes_dice.01.assess"),
        ]),
]

# ───────── SQL (extended) ─────────
LESSONS += [
    _lesson(
        "sql.subqueries.01", "sql.subqueries", "Subqueries", "practice_arena", 11,
        [
            _activity("construct", "construct", "code_sandbox", True, "Write a query with a subquery",
                      {}, ["run_query", "submit"], assessment_ref="sql.subqueries.01.assess"),
        ], prerequisites=["sql.select_projection"]),
    _lesson(
        "sql.transactions.01", "sql.acid_transactions", "Transactions and ACID", "repair_revision", 10,
        [
            _activity("explore", "discover", "numerical_entry", False, "Observe transaction commit/rollback",
                      {"mode": "transaction"}, ["commit", "rollback", "reset"]),
            _activity("construct", "construct", "code_sandbox", True, "Write a transactional block",
                      {}, ["run_query", "submit"], assessment_ref="sql.transactions.01.assess"),
        ]),
    _lesson(
        "sql.normalization.01", "sql.normalization", "Database Normalization", "concept_journey", 10,
        [
            _activity("compare", "compare", "decision_card", False, "Compare 1NF vs 2NF vs 3NF",
                      {"tables": ["orders", "customers"], "mode": "normalize"}, ["choose_form", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Identify the normal form",
                      {}, ["submit"], assessment_ref="sql.normalization.01.assess"),
        ]),
    _lesson(
        "sql.indexes.01", "sql.indexes", "Indexes and Query Performance", "discovery_lab", 9,
        [
            _activity("explore", "discover", "numerical_entry", False, "Compare indexed vs full scan",
                      {"table": "logs", "rows": 10000, "mode": "index"}, ["toggle_index", "reset"]),
            _activity("construct", "construct", "code_sandbox", True, "Create an index",
                      {}, ["run_query", "submit"], assessment_ref="sql.indexes.01.assess"),
        ]),
]

# ───────── Core CS (extended) ─────────
LESSONS += [
    _lesson(
        "cs.os.deadlock.01", "os.deadlocks", "Deadlock Conditions", "repair_revision", 11,
        [
            _activity("explore", "discover", "numerical_entry", False, "Observe the four deadlock conditions",
                      {"resources": 2, "processes": 2, "mode": "deadlock"}, ["inspect", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Identify deadlock risk",
                      {}, ["submit"], assessment_ref="cs.os.deadlock.01.assess"),
        ]),
    _lesson(
        "cs.os.memory.01", "os.virtual_memory_paging", "Memory Management: Paging", "discovery_lab", 11,
        [
            _activity("explore", "discover", "numerical_entry", False, "Map virtual to physical address",
                      {"page_size": 4096, "mode": "paging"}, ["translate", "reset"]),
            _activity("construct", "construct", "code_sandbox", True, "Compute page table entry",
                      {}, ["submit"], assessment_ref="cs.os.memory.01.assess"),
        ]),
    _lesson(
        "cs.networking.tcpip.01", "networking.tcp_ip_stack", "TCP/IP Model", "concept_journey", 9,
        [
            _activity("discover", "discover", "numerical_entry", False, "Map protocols to layers",
                      {"layers": 4, "mode": "tcpip"}, ["inspect_layer", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Identify the layer",
                      {}, ["submit"], assessment_ref="cs.networking.tcpip.01.assess"),
        ]),
    _lesson(
        "cs.git.basics.01", "software_engineering.git_version_control", "Git: Commit and History", "practice_arena", 9,
        [
            _activity("construct", "construct", "code_sandbox", True, "Stage and commit changes",
                      {}, ["submit"], assessment_ref="cs.git.basics.01.assess"),
        ]),
    _lesson(
        "cs.testing.unit.01", "software_engineering.testing_unit", "Unit Testing", "practice_arena", 9,
        [
            _activity("construct", "construct", "code_sandbox", True, "Write passing unit tests",
                      {}, ["run_tests", "submit"], assessment_ref="cs.testing.unit.01.assess"),
        ]),
]

# ───────── Pseudocode and debugging ─────────
LESSONS += [
    _lesson(
        "pseudocode.sequential.01", "pseudocode.tracing", "Sequential Pseudocode", "discovery_lab", 7,
        [
            _activity("explore", "discover", "numerical_entry", False, "Read sequential steps",
                      {"steps": ["input x", "compute y = x*2", "output y"], "mode": "sequential"}, ["step_forward", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Predict the output",
                      {}, ["submit"], assessment_ref="pseudocode.sequential.01.assess"),
        ]),
    _lesson(
        "debugging.trace.01", "coding.debugging", "Execution Trace", "discovery_lab", 9,
        [
            _activity("trace", "construct", "code_sandbox", False, "Trace variable changes line by line",
                      {"language": "python", "code": "a = 3\nb = 7\na, b = b, a"}, ["step_forward", "step_backward", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Predict final a and b",
                      {}, ["submit"], assessment_ref="debugging.trace.01.assess"),
        ]),
]

# ───────── English ─────────
ENG = "english.foundations"
LESSONS += [
    _lesson(
        "english.grammar.tenses.01", ENG, "Verb Tenses", "discovery_lab", 8,
        [
            _activity("discover", "discover", "numerical_entry", False, "Identify present vs past tense",
                      {"examples": ["She walks.", "She walked."], "mode": "tense"}, ["choose_tense", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Select the correct tense",
                      {}, ["submit"], assessment_ref="english.grammar.tenses.01.assess"),
        ]),
    _lesson(
        "english.vocabulary.synonyms.01", "communication.vocabulary_building", "Synonyms", "discovery_lab", 7,
        [
            _activity("compare", "compare", "decision_card", False, "Match word to synonym",
                      {"word": "happy", "options": ["joyful", "sad", "angry"]}, ["choose", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Select the synonym",
                      {}, ["submit"], assessment_ref="english.vocabulary.synonyms.01.assess"),
        ]),
    _lesson(
        "english.reading_comp.01", "communication.reading_comprehension", "Reading Comprehension", "assessment", 10,
        [
            _activity("construct", "construct", "code_sandbox", True, "Answer questions from a passage",
                      {}, ["submit"], assessment_ref="english.reading_comp.01.assess"),
        ]),
]

# ───────── Communication ─────────
COMM = "communication.foundations"
LESSONS += [
    _lesson(
        "communication.verbal.01", COMM, "Verbal Communication", "discovery_lab", 8,
        [
            _activity("discover", "discover", "numerical_entry", False, "Clarity and concision",
                      {"scenario": "self_introduction"}, ["rate", "reset"]),
            _activity("construct", "construct", "code_sandbox", True, "Draft a concise spoken answer",
                      {}, ["submit"], assessment_ref="communication.verbal.01.assess"),
        ]),
    _lesson(
        "communication.written.01", "communication.email_etiquette", "Written Communication", "practice_arena", 9,
        [
            _activity("construct", "construct", "code_sandbox", True, "Write a professional email",
                      {}, ["submit"], assessment_ref="communication.written.01.assess"),
        ]),
    _lesson(
        "communication.presentation.01", "communication.presentation_skills", "Presentation Structure", "concept_journey", 9,
        [
            _activity("discover", "discover", "numerical_entry", False, "Opening, body, conclusion",
                      {"parts": 3, "mode": "structure"}, ["order_parts", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Identify the section",
                      {}, ["submit"], assessment_ref="communication.presentation.01.assess"),
        ]),
]

# ───────── Technical interviews ─────────
TI = "technical_interviews"
LESSONS += [
    _lesson(
        "interview.problem_solving.01", "technical_interview.problem_solving_approach", "Structured Problem Solving", "practice_arena", 11,
        [
            _activity("construct", "construct", "code_sandbox", True, "Clarify requirements before coding",
                      {}, ["submit"], assessment_ref="interview.problem_solving.01.assess"),
        ]),
    _lesson(
        "interview.system_design.basics.01", "technical_interview.system_design_interview", "System Design Basics", "concept_journey", 11,
        [
            _activity("compare", "compare", "decision_card", False, "Monolith vs microservices",
                      {"tradeoffs": ["scalability", "complexity", "cost"]}, ["choose", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Select the fit",
                      {}, ["submit"], assessment_ref="interview.system_design.basics.01.assess"),
        ]),
]

# ───────── Cloud foundations ─────────
CLOUD = "cloud.foundations"
LESSONS += [
    _lesson(
        "cloud.virtualization.01", "software_engineering.cloud_fundamentals", "Virtualization and VMs", "discovery_lab", 9,
        [
            _activity("explore", "discover", "numerical_entry", False, "Hypervisor and guest OS",
                      {"mode": "virtualization"}, ["inspect", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Identify the layer",
                      {}, ["submit"], assessment_ref="cloud.virtualization.01.assess"),
        ]),
    _lesson(
        "cloud.storage.01", "software_engineering.cloud_fundamentals", "Object vs Block Storage", "discovery_lab", 8,
        [
            _activity("compare", "compare", "decision_card", False, "Choose storage type",
                      {"use_case": "backup", "options": ["object", "block"]}, ["choose", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Select storage",
                      {}, ["submit"], assessment_ref="cloud.storage.01.assess"),
        ]),
]

# ───────── Internet foundations ─────────
NET = "internet.foundations"
LESSONS += [
    _lesson(
        "internet.dns.01", "networking.dns", "DNS Resolution", "discovery_lab", 8,
        [
            _activity("explore", "discover", "numerical_entry", False, "Domain to IP resolution",
                      {"domain": "example.com", "mode": "dns"}, ["resolve", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Identify the record type",
                      {}, ["submit"], assessment_ref="internet.dns.01.assess"),
        ]),
    _lesson(
        "internet.http.01", "networking.http_https", "HTTP Request-Response", "discovery_lab", 8,
        [
            _activity("explore", "discover", "numerical_entry", False, "GET request lifecycle",
                      {"method": "GET", "url": "/index.html", "mode": "http"}, ["trace", "reset"]),
            _activity("predict", "predict", "numerical_entry", True, "Predict the status code",
                      {}, ["submit"], assessment_ref="internet.http.01.assess"),
        ]),
]

# ════════════════════════════════════════════════════════════════════════════
# Emit and validate
# ════════════════════════════════════════════════════════════════════════════


REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
QUARANTINE_ROOT = REPOSITORY_ROOT / "backend" / ".lesson-package-quarantine"
SAFE_PACKAGE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,199}\Z")


def candidate_directory(out_dir: Path) -> Path:
    """Do not let --out or a symlink target live curriculum/release paths."""
    requested = Path(os.path.abspath(out_dir))
    target = requested.resolve()
    # Check lexical and resolved locations: neither a path under the live tree
    # that points out, nor an external alias into the live tree, is quarantine.
    for location in (requested, target):
        if location.is_relative_to(REPOSITORY_ROOT) and not location.is_relative_to(QUARANTINE_ROOT):
            raise ValueError("candidate output must be in backend/.lesson-package-quarantine or external scratch")
    return target


def emit(lesson_def: Dict[str, Any], out_dir: Path) -> List[str]:
    """Emit a mechanically checked candidate only; never grant release eligibility."""
    if not isinstance(lesson_def, dict):
        return ["invalid candidate definition"]
    lesson_id = lesson_def.get("lesson_id")
    if not isinstance(lesson_id, str) or not SAFE_PACKAGE_ID.fullmatch(lesson_id):
        return ["invalid candidate lesson_id"]
    try:
        target = candidate_directory(out_dir)
        pkg = LessonPackage.model_validate(lesson_def)
    except (ValueError, ValidationError):
        return [f"{lesson_id}: invalid candidate schema or output location"]
    skill_ids = set(all_canonical_ids())
    if not skill_ids:
        return [f"{lesson_id}: canonical skill registry unavailable"]
    errors = validate_lesson_package(
        pkg,
        skill_ids=skill_ids,
        prerequisite_skills=skill_ids,
        widget_ids=set(WIDGET_TYPES),
        engine_ids=set(SIMULATION_ENGINE_TYPES),
        intent_ids=set(INSTRUCTIONAL_INTENT),
    )
    if errors:
        return [f"{lesson_id}: " + "; ".join(e.message for e in errors)]
    try:
        semantic = validate_semantic(pkg)
        if semantic:
            # A warning means the current validator could not establish the
            # capability, not that a teaching object is safe to compose.
            return [f"{lesson_id}: " + "; ".join(f"{e.severity}:{e.activity_id}:{e.field_path}" for e in semantic)]
        data = json.dumps(pkg.model_dump(), indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    except (ValueError, TypeError, KeyError, IndexError, AttributeError, ArithmeticError):
        return [f"{lesson_id}: semantic validation or serialization rejected"]
    try:
        target.mkdir(parents=True, exist_ok=True)
        # Exclusive create: an identical or different candidate must be
        # revalidated into a new run directory, never overwritten in place.
        with (target / f"{lesson_id}.json").open("x", encoding="utf-8") as output:
            output.write(data)
    except FileExistsError:
        return [f"{lesson_id}: candidate output already exists; use a new quarantine run directory"]
    except OSError:
        return [f"{lesson_id}: candidate output could not be written"]
    return []


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate quarantined BountyCode lesson candidates")
    parser.add_argument("--out", type=Path, default=QUARANTINE_ROOT, help="Quarantine or external scratch directory")
    parser.add_argument("--limit", type=int, default=None, help="Max lessons to check")
    args = parser.parse_args()
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be positive")
    try:
        out_dir = candidate_directory(args.out)
        out_dir.mkdir(parents=True, exist_ok=True)
        # Reserve a new run directory/report; do not mutate any prior run.
        report_path = out_dir / "candidate-generation-report.json"
        with report_path.open("x", encoding="utf-8") as output:
            rows = []
            lessons = LESSONS[:args.limit] if args.limit is not None else LESSONS
            for definition in lessons:
                errs = emit(definition, out_dir)
                rows.append({"lesson_id": definition.get("lesson_id") if isinstance(definition, dict) else None,
                             "status": "blocked" if errs else "composed_quarantine",
                             "blockers": errs})
            blocked = sum(row["status"] == "blocked" for row in rows)
            report = {"schema_version": 1, "candidate_only": True,
                      "generator_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                      "definitions_checked": len(rows), "composed_quarantine": len(rows)-blocked,
                      "blocked": blocked, "reviewed_by_generator": 0, "released_by_generator": 0,
                      "source_bound_outcome_coverage_verified": False, "rows": rows}
            json.dump(report, output, ensure_ascii=False, indent=2)
            output.write("\n")
    except (ValueError, OSError):
        print("Cannot create a new isolated quarantine run; select an unused candidate directory.")
        return 1
    print(f"Checked {len(rows)} definitions: {len(rows)-blocked} composed in quarantine, {blocked} blocked.")
    print("Human review and release authorization: none. See candidate-generation-report.json.")
    return 1 if blocked else 0


if __name__ == "__main__":
    raise SystemExit(main())
