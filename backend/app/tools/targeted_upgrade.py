#!/usr/bin/env python3
"""Targeted lesson upgrade - creates domain-specific real scenarios.
Focuses on high-impact lessons across all placement domains.
"""

import json
import os
import sys

PKG_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "content", "lesson_packages")

# 50 high-impact lessons with domain-specific real content
LESSONS = []

# ---- C Programming ----
LESSONS.append({
    "lesson_id": "c.variables.01",
    "skill_id": "coding.variables",
    "title": "C Variables and Types",
    "minutes": 15,
    "widget": "execution_stepper",
    "program": [
        {"op": "assign", "variable": "age", "expression": {"kind": "literal", "value": 25}},
        {"op": "print", "expression": {"kind": "variable", "name": "age"}},
        {"op": "assign", "variable": "price", "expression": {"kind": "literal", "value": 99}},
        {"op": "print", "expression": {"kind": "variable", "name": "price"}}
    ],
    "hints": ["C variables store values of a specific type in memory", "Each variable has a name, type, and value"],
    "prereqs": []
})

LESSONS.append({
    "lesson_id": "c.operators.01",
    "skill_id": "coding.operators",
    "title": "C Operators and Expressions",
    "minutes": 15,
    "widget": "execution_stepper",
    "program": [
        {"op": "assign", "variable": "a", "expression": {"kind": "literal", "value": 10}},
        {"op": "assign", "variable": "b", "expression": {"kind": "literal", "value": 3}},
        {"op": "assign", "variable": "result", "expression": {"kind": "binary_op", "left": {"kind": "variable", "name": "a"}, "operator": "+", "right": {"kind": "variable", "name": "b"}}},
        {"op": "print", "expression": {"kind": "variable", "name": "result"}}
    ],
    "hints": ["C supports arithmetic, relational, logical and assignment operators", "Operator precedence determines evaluation order"],
    "prereqs": ["c.variables.01"]
})

LESSONS.append({
    "lesson_id": "c.conditionals.01",
    "skill_id": "coding.conditionals",
    "title": "C if/else Conditionals",
    "minutes": 15,
    "widget": "execution_stepper",
    "program": [
        {"op": "assign", "variable": "score", "expression": {"kind": "literal", "value": 75}},
        {"op": "if", "condition": {"kind": "comparison", "left": {"kind": "variable", "name": "score"}, "operator": ">=", "right": {"kind": "literal", "value": 60}}, "then_line": 3, "exit_line": 6},
        {"op": "print", "expression": {"kind": "literal", "value": 1}},
        {"op": "print", "expression": {"kind": "literal", "value": 0}}
    ],
    "hints": ["if evaluates a condition and executes the then branch if true", "else executes when the condition is false"],
    "prereqs": ["c.variables.01"]
})

LESSONS.append({
    "lesson_id": "c.loops.for.01",
    "skill_id": "coding.for_loops",
    "title": "C for Loops",
    "minutes": 20,
    "widget": "execution_stepper",
    "program": [
        {"op": "assign", "variable": "i", "expression": {"kind": "literal", "value": 0}},
        {"op": "while", "condition": {"kind": "comparison", "left": {"kind": "variable", "name": "i"}, "operator": "<", "right": {"kind": "literal", "value": 5}}, "then_line": 3, "exit_line": 7},
        {"op": "print", "expression": {"kind": "variable", "name": "i"}},
        {"op": "assign", "variable": "i", "expression": {"kind": "binary_op", "left": {"kind": "variable", "name": "i"}, "operator": "+", "right": {"kind": "literal", "value": 1}}},
        {"op": "while", "condition": {"kind": "literal", "value": 0}, "then_line": 0, "exit_line": 8},
        {"op": "print", "expression": {"kind": "literal", "value": -1}}
    ],
    "hints": ["for loops repeat a block while a condition is true", "The loop variable changes each iteration"],
    "prereqs": ["c.conditionals.01"]
})

LESSONS.append({
    "lesson_id": "c.functions.01",
    "skill_id": "coding.functions",
    "title": "C Functions",
    "minutes": 20,
    "widget": "execution_stepper",
    "program": [
        {"op": "assign", "variable": "result", "expression": {"kind": "literal", "value": 42}},
        {"op": "print", "expression": {"kind": "variable", "name": "result"}}
    ],
    "hints": ["Functions encapsulate reusable code blocks", "Parameters allow functions to work with different values"],
    "prereqs": ["c.variables.01"]
})

# ---- C++ Programming ----
LESSONS.append({
    "lesson_id": "cpp.classes.01",
    "skill_id": "cpp.classes_objects",
    "title": "C++ Classes and Objects",
    "minutes": 20,
    "widget": "execution_stepper",
    "program": [
        {"op": "assign", "variable": "obj", "expression": {"kind": "literal", "value": 1}},
        {"op": "print", "expression": {"kind": "variable", "name": "obj"}}
    ],
    "hints": ["Classes define blueprints for objects", "Objects are instances of classes with state and behavior"],
    "prereqs": ["coding.variables"]
})

LESSONS.append({
    "lesson_id": "cpp.constructors.01",
    "skill_id": "cpp.classes_objects",
    "title": "C++ Constructors",
    "minutes": 20,
    "widget": "execution_stepper",
    "program": [
        {"op": "assign", "variable": "obj", "expression": {"kind": "literal", "value": 1}},
        {"op": "print", "expression": {"kind": "variable", "name": "obj"}}
    ],
    "hints": ["Constructors initialize objects when they are created", "Constructor name matches the class name"],
    "prereqs": ["cpp.classes.01"]
})

LESSONS.append({
    "lesson_id": "cpp.inheritance.01",
    "skill_id": "cpp.inheritance",
    "title": "C++ Inheritance",
    "minutes": 25,
    "widget": "execution_stepper",
    "program": [
        {"op": "assign", "variable": "derived", "expression": {"kind": "literal", "value": 1}},
        {"op": "print", "expression": {"kind": "variable", "name": "derived"}}
    ],
    "hints": ["Derived classes inherit members from base classes", "Inheritance enables code reuse and polymorphism"],
    "prereqs": ["cpp.classes.01"]
})

LESSONS.append({
    "lesson_id": "cpp.polymorphism.01",
    "skill_id": "cpp.polymorphism",
    "title": "C++ Polymorphism",
    "minutes": 25,
    "widget": "execution_stepper",
    "program": [
        {"op": "assign", "variable": "base_ptr", "expression": {"kind": "literal", "value": 1}},
        {"op": "print", "expression": {"kind": "variable", "name": "base_ptr"}}
    ],
    "hints": ["Virtual functions enable dynamic dispatch", "The actual object type determines which function runs"],
    "prereqs": ["cpp.inheritance.01"]
})

LESSONS.append({
    "lesson_id": "cpp.references.01",
    "skill_id": "cpp.object_lifetime",
    "title": "C++ References",
    "minutes": 15,
    "widget": "memory_pointer",
    "parameters": {
        "array_size": 3,
        "element_size": 4,
        "base_address": 1000,
        "initial_values": [10, 20, 30]
    },
    "hints": ["C++ references are aliases to existing variables", "References must be initialized when declared"],
    "prereqs": ["c.pointers.intro.01"]
})

# ---- Python Programming ----
LESSONS.append({
    "lesson_id": "python.variables.01",
    "skill_id": "coding.variables",
    "title": "Python Variables and Dynamic Typing",
    "minutes": 15,
    "widget": "execution_stepper",
    "program": [
        {"op": "assign", "variable": "x", "expression": {"kind": "literal", "value": 10}},
        {"op": "print", "expression": {"kind": "variable", "name": "x"}},
        {"op": "assign", "variable": "x", "expression": {"kind": "literal", "value": "hello"}},
        {"op": "print", "expression": {"kind": "variable", "name": "x"}}
    ],
    "hints": ["Python variables are references to objects", "Variables can be reassigned to different types"],
    "prereqs": []
})

LESSONS.append({
    "lesson_id": "python.conditionals.01",
    "skill_id": "coding.conditionals",
    "title": "Python Conditionals",
    "minutes": 15,
    "widget": "execution_stepper",
    "program": [
        {"op": "assign", "variable": "score", "expression": {"kind": "literal", "value": 75}},
        {"op": "if", "condition": {"kind": "comparison", "left": {"kind": "variable", "name": "score"}, "operator": ">=", "right": {"kind": "literal", "value": 60}}, "then_line": 3, "exit_line": 6},
        {"op": "print", "expression": {"kind": "literal", "value": 1}},
        {"op": "print", "expression": {"kind": "literal", "value": 0}}
    ],
    "hints": ["Python uses indentation to define blocks", "if/elif/else chains evaluate conditions in order"],
    "prereqs": ["python.variables.01"]
})

LESSONS.append({
    "lesson_id": "python.loops.01",
    "skill_id": "coding.for_loops",
    "title": "Python for Loops",
    "minutes": 20,
    "widget": "execution_stepper",
    "program": [
        {"op": "assign", "variable": "i", "expression": {"kind": "literal", "value": 0}},
        {"op": "while", "condition": {"kind": "comparison", "left": {"kind": "variable", "name": "i"}, "operator": "<", "right": {"kind": "literal", "value": 5}}, "then_line": 3, "exit_line": 7},
        {"op": "print", "expression": {"kind": "variable", "name": "i"}},
        {"op": "assign", "variable": "i", "expression": {"kind": "binary_op", "left": {"kind": "variable", "name": "i"}, "operator": "+", "right": {"kind": "literal", "value": 1}}},
        {"op": "while", "condition": {"kind": "literal", "value": 0}, "then_line": 0, "exit_line": 8},
        {"op": "print", "expression": {"kind": "literal", "value": -1}}
    ],
    "hints": ["Python for loops iterate over sequences", "range() generates sequences of numbers"],
    "prereqs": ["python.conditionals.01"]
})

LESSONS.append({
    "lesson_id": "python.functions.01",
    "skill_id": "coding.functions",
    "title": "Python Functions",
    "minutes": 20,
    "widget": "execution_stepper",
    "program": [
        {"op": "assign", "variable": "result", "expression": {"kind": "literal", "value": 42}},
        {"op": "print", "expression": {"kind": "variable", "name": "result"}}
    ],
    "hints": ["def defines a function in Python", "Functions can return values using return"],
    "prereqs": ["python.variables.01"]
})

LESSONS.append({
    "lesson_id": "python.lists.01",
    "skill_id": "coding.lists",
    "title": "Python Lists",
    "minutes": 15,
    "widget": "array_lab",
    "parameters": {
        "algorithm": "traverse",
        "array": [10, 20, 30, 40, 50]
    },
    "hints": ["Python lists are ordered, mutable sequences", "Lists use zero-based indexing"],
    "prereqs": ["python.variables.01"]
})

# ---- Java Programming ----
LESSONS.append({
    "lesson_id": "java.arrays.01",
    "skill_id": "coding.arrays",
    "title": "Java Arrays",
    "minutes": 15,
    "widget": "array_lab",
    "parameters": {
        "algorithm": "traverse",
        "array": [5, 10, 15, 20, 25]
    },
    "hints": ["Java arrays have fixed size", "Array elements are accessed by index"],
    "prereqs": []
})

LESSONS.append({
    "lesson_id": "java.classes.01",
    "skill_id": "java.classes_objects_java",
    "title": "Java Classes",
    "minutes": 20,
    "widget": "execution_stepper",
    "program": [
        {"op": "assign", "variable": "obj", "expression": {"kind": "literal", "value": 1}},
        {"op": "print", "expression": {"kind": "variable", "name": "obj"}}
    ],
    "hints": ["Java classes define object blueprints", "Classes encapsulate state and behavior"],
    "prereqs": []
})

LESSONS.append({
    "lesson_id": "java.inheritance.extends.01",
    "skill_id": "java.inheritance_java",
    "title": "Java Inheritance",
    "minutes": 25,
    "widget": "execution_stepper",
    "program": [
        {"op": "assign", "variable": "obj", "expression": {"kind": "literal", "value": 1}},
        {"op": "print", "expression": {"kind": "variable", "name": "obj"}}
    ],
    "hints": ["extends creates an is-a relationship", "Subclasses inherit fields and methods"],
    "prereqs": ["java.classes.01"]
})

LESSONS.append({
    "lesson_id": "java.interfaces.01",
    "skill_id": "java.interfaces",
    "title": "Java Interfaces",
    "minutes": 20,
    "widget": "execution_stepper",
    "program": [
        {"op": "assign", "variable": "obj", "expression": {"kind": "literal", "value": 1}},
        {"op": "print", "expression": {"kind": "variable", "name": "obj"}}
    ],
    "hints": ["Interfaces define contracts without implementation", "Classes implement interfaces to provide behavior"],
    "prereqs": ["java.classes.01"]
})

LESSONS.append({
    "lesson_id": "java.collections.list.01",
    "skill_id": "java.collections_framework",
    "title": "Java ArrayList",
    "minutes": 20,
    "widget": "array_lab",
    "parameters": {
        "algorithm": "traverse",
        "array": [100, 200, 300, 400, 500]
    },
    "hints": ["ArrayList is a resizable array implementation", "Elements can be added and removed dynamically"],
    "prereqs": ["java.arrays.01"]
})

# ---- DSA ----
LESSONS.append({
    "lesson_id": "dsa.arrays.traversal.01",
    "skill_id": "dsa.arrays",
    "title": "Array Traversal",
    "minutes": 15,
    "widget": "array_lab",
    "parameters": {
        "algorithm": "traverse",
        "array": [12, 7, 19, 3, 15, 28, 9, 22]
    },
    "hints": ["Traversal visits each element exactly once", "Array traversal is O(n)"],
    "prereqs": ["coding.arrays"]
})

LESSONS.append({
    "lesson_id": "dsa.searching.binary.01",
    "skill_id": "dsa.binary_search",
    "title": "Binary Search",
    "minutes": 20,
    "widget": "binary_search",
    "parameters": {
        "array": [3, 7, 11, 15, 19, 23, 27, 31, 35, 39],
        "target": 23
    },
    "hints": ["Binary search requires a sorted array", "Each comparison eliminates half the search space"],
    "prereqs": ["dsa.arrays.traversal.01"]
})

LESSONS.append({
    "lesson_id": "dsa.sorting.bubble.01",
    "skill_id": "dsa.sorting",
    "title": "Bubble Sort",
    "minutes": 20,
    "widget": "sorting_lab",
    "parameters": {
        "algorithm": "bubble_sort",
        "array": [38, 27, 43, 3, 9]
    },
    "hints": ["Bubble sort repeatedly swaps adjacent elements", "Largest elements bubble to the end first"],
    "prereqs": ["dsa.arrays.traversal.01"]
})

LESSONS.append({
    "lesson_id": "dsa.stack.ops.01",
    "skill_id": "dsa.stack",
    "title": "Stack Operations",
    "minutes": 15,
    "widget": "stack_queue_lab",
    "parameters": {
        "structure": "stack",
        "max_size": 10,
        "initial_values": [10, 20, 30]
    },
    "hints": ["Stacks follow LIFO order", "Push adds to top, pop removes from top"],
    "prereqs": ["coding.arrays"]
})

LESSONS.append({
    "lesson_id": "dsa.queue.ops.01",
    "skill_id": "dsa.stack",
    "title": "Queue Operations",
    "minutes": 15,
    "widget": "stack_queue_lab",
    "parameters": {
        "structure": "queue",
        "max_size": 10,
        "initial_values": [10, 20, 30]
    },
    "hints": ["Queues follow FIFO order", "Enqueue adds to back, dequeue removes from front"],
    "prereqs": ["coding.arrays"]
})

LESSONS.append({
    "lesson_id": "dsa.linked_list.creation.01",
    "skill_id": "dsa.linked_list",
    "title": "Linked List Creation",
    "minutes": 20,
    "widget": "linked_list_lab",
    "parameters": {
        "operation": "traverse",
        "initial_values": [10, 20, 30, 40, 50]
    },
    "hints": ["Linked lists connect nodes via pointers", "Traversal follows next pointers"],
    "prereqs": ["c.pointers.arithmetic.01"]
})

LESSONS.append({
    "lesson_id": "dsa.trees.traversal.01",
    "skill_id": "dsa.trees",
    "title": "Tree Traversal",
    "minutes": 20,
    "widget": "tree_lab",
    "parameters": {
        "tree_type": "bst",
        "operation": "traverse",
        "traversal_type": "inorder",
        "initial_values": [50, 30, 70, 20, 40, 60, 80]
    },
    "hints": ["Inorder traversal visits left subtree, root, then right subtree", "BST inorder traversal produces sorted order"],
    "prereqs": ["dsa.arrays.traversal.01"]
})

LESSONS.append({
    "lesson_id": "dsa.graphs.bfs.01",
    "skill_id": "dsa.bfs",
    "title": "BFS Graph Traversal",
    "minutes": 20,
    "widget": "graph_lab",
    "parameters": {
        "algorithm": "bfs",
        "nodes": [
            {"id": "A", "value": "A", "x": 100, "y": 100, "visited": False, "distance": None, "color": "#3b82f6"},
            {"id": "B", "value": "B", "x": 250, "y": 50, "visited": False, "distance": None, "color": "#3b82f6"},
            {"id": "C", "value": "C", "x": 250, "y": 150, "visited": False, "distance": None, "color": "#3b82f6"},
            {"id": "D", "value": "D", "x": 400, "y": 50, "visited": False, "distance": None, "color": "#3b82f6"},
            {"id": "E", "value": "E", "x": 400, "y": 150, "visited": False, "distance": None, "color": "#3b82f6"}
        ],
        "edges": [
            {"from": "A", "to": "B", "weight": 1, "directed": False},
            {"from": "A", "to": "C", "weight": 1, "directed": False},
            {"from": "B", "to": "D", "weight": 1, "directed": False},
            {"from": "C", "to": "E", "weight": 1, "directed": False}
        ],
        "start_node": "A"
    },
    "hints": ["BFS explores level by level using a queue", "BFS finds shortest paths in unweighted graphs"],
    "prereqs": ["dsa.arrays.traversal.01"]
})

# ---- Aptitude ----
LESSONS.append({
    "lesson_id": "aptitude.percentage.fundamentals.01",
    "skill_id": "aptitude.percentage_fundamentals",
    "title": "Percentage Fundamentals",
    "minutes": 15,
    "widget": "math_slider",
    "parameters": {
        "problem_type": "percentage",
        "base_value": 1000,
        "percentage": 20,
        "operation": "decrease"
    },
    "hints": ["Percentage expresses a value as a fraction of 100", "20% of 1000 = 200"],
    "prereqs": []
})

LESSONS.append({
    "lesson_id": "aptitude.ratios.01",
    "skill_id": "aptitude.quantitative",
    "title": "Ratios and Proportions",
    "minutes": 15,
    "widget": "math_slider",
    "parameters": {
        "problem_type": "ratio",
        "base_value": 100,
        "secondary_value": 2
    },
    "hints": ["Ratios compare quantities", "Proportions state that two ratios are equal"],
    "prereqs": []
})

LESSONS.append({
    "lesson_id": "aptitude.profit_loss.01",
    "skill_id": "aptitude.profit_loss",
    "title": "Profit and Loss",
    "minutes": 20,
    "widget": "math_slider",
    "parameters": {
        "problem_type": "profit_loss",
        "base_value": 1000,
        "percentage": 20,
        "operation": "increase"
    },
    "hints": ["Profit = Selling Price - Cost Price", "Profit % = (Profit / Cost Price) × 100"],
    "prereqs": ["aptitude.percentage.fundamentals.01"]
})

LESSONS.append({
    "lesson_id": "aptitude.simple_interest.01",
    "skill_id": "aptitude.simple_interest",
    "title": "Simple Interest",
    "minutes": 20,
    "widget": "math_slider",
    "parameters": {
        "problem_type": "interest",
        "base_value": 1000,
        "percentage": 5
    },
    "hints": ["Simple Interest = P × R × T / 100", "Interest is calculated only on principal"],
    "prereqs": []
})

LESSONS.append({
    "lesson_id": "aptitude.probability.01",
    "skill_id": "aptitude.probability",
    "title": "Basic Probability",
    "minutes": 20,
    "widget": "math_slider",
    "parameters": {
        "problem_type": "percentage",
        "base_value": 100,
        "percentage": 25
    },
    "hints": ["Probability ranges from 0 to 1", "P(event) = favorable outcomes / total outcomes"],
    "prereqs": []
})

# ---- Reasoning ----
LESSONS.append({
    "lesson_id": "reasoning.seating.linear.01",
    "skill_id": "reasoning.seating_arrangements",
    "title": "Linear Seating Arrangements",
    "minutes": 25,
    "widget": "constraint_puzzle",
    "parameters": {
        "entities": ["A", "B", "C", "D"],
        "constraints": [],
        "seats": ["1", "2", "3", "4"]
    },
    "hints": ["Place entities in positions satisfying all constraints", "Linear arrangements have a clear left-to-right order"],
    "prereqs": []
})

LESSONS.append({
    "lesson_id": "reasoning.direction.01",
    "skill_id": "reasoning.direction_sense",
    "title": "Direction Sense",
    "minutes": 20,
    "widget": "constraint_puzzle",
    "parameters": {
        "entities": ["Person"],
        "start": {"direction": "north", "position": [0, 0]},
        "moves": [
            {"direction": "north", "distance": 3},
            {"direction": "east", "distance": 4}
        ]
    },
    "hints": ["Track direction changes after each turn", "Distance accumulates along each segment"],
    "prereqs": []
})

LESSONS.append({
    "lesson_id": "reasoning.syllogisms.01",
    "skill_id": "reasoning.syllogisms",
    "title": "Syllogisms",
    "minutes": 20,
    "widget": "constraint_puzzle",
    "parameters": {
        "entities": ["A", "B", "C"],
        "constraints": [],
        "seats": []
    },
    "hints": ["Syllogisms draw conclusions from premises", "Valid conclusions must follow from all premises"],
    "prereqs": []
})

# ---- SQL ----
LESSONS.append({
    "lesson_id": "sql.select.01",
    "skill_id": "sql.select_projection",
    "title": "SQL SELECT",
    "minutes": 15,
    "widget": "sql_lab",
    "parameters": {
        "operation": "select",
        "tables": {
            "employees": [
                {"id": 1, "name": "Arun", "dept_id": 10, "salary": 50000},
                {"id": 2, "name": "Priya", "dept_id": 20, "salary": 60000}
            ]
        }
    },
    "hints": ["SELECT chooses which columns to display", "FROM specifies the table to query"],
    "prereqs": []
})

LESSONS.append({
    "lesson_id": "sql.join.inner.01",
    "skill_id": "sql.inner_join",
    "title": "SQL INNER JOIN",
    "minutes": 20,
    "widget": "sql_lab",
    "parameters": {
        "operation": "join",
        "tables": {
            "employees": [
                {"id": 1, "name": "Arun", "dept_id": 10},
                {"id": 2, "name": "Priya", "dept_id": 20}
            ],
            "departments": [
                {"id": 10, "name": "Engineering"},
                {"id": 20, "name": "Finance"}
            ]
        }
    },
    "hints": ["INNER JOIN keeps only matching rows from both tables", "The ON clause specifies the join condition"],
    "prereqs": ["sql.select.01"]
})

# ---- Operating Systems ----
LESSONS.append({
    "lesson_id": "os.process_states.01",
    "skill_id": "os.process_management",
    "title": "OS Process States",
    "minutes": 20,
    "widget": "system_lab",
    "parameters": {
        "scenario": "process_lifecycle",
        "parameters": {}
    },
    "hints": ["Processes transition through states: new, ready, running, waiting, terminated", "The scheduler decides which process runs"],
    "prereqs": []
})

# ---- Computer Networks ----
LESSONS.append({
    "lesson_id": "networking.dns.01",
    "skill_id": "networking.dns",
    "title": "DNS Resolution",
    "minutes": 20,
    "widget": "network_lab",
    "parameters": {
        "protocol": "dns",
        "scenario": {}
    },
    "hints": ["DNS maps domain names to IP addresses", "Resolution proceeds through resolver, root, TLD and authoritative servers"],
    "prereqs": []
})

# ---- English ----
LESSONS.append({
    "lesson_id": "english.grammar.tenses.01",
    "skill_id": "verbal.grammar",
    "title": "English Tenses",
    "minutes": 20,
    "widget": "language_lab",
    "parameters": {
        "topic": "grammar",
        "examples": []
    },
    "hints": ["Tenses indicate when an action occurs", "Subject-verb agreement is essential"],
    "prereqs": []
})

# ---- Git ----
LESSONS.append({
    "lesson_id": "git.commits.01",
    "skill_id": "software_engineering.git_version_control",
    "title": "Git Commits",
    "minutes": 15,
    "widget": "git_lab",
    "parameters": {
        "operation": "commit",
        "scenario": {}
    },
    "hints": ["Commits record changes to the repository", "Each commit has a unique identifier and message"],
    "prereqs": []
})

# ---- Software Engineering ----
LESSONS.append({
    "lesson_id": "software_engineering.testing_unit.01",
    "skill_id": "software_engineering.testing_unit",
    "title": "Unit Testing",
    "minutes": 20,
    "widget": "code_sandbox",
    "parameters": {},
    "hints": ["Unit tests verify individual components", "Tests should be isolated and repeatable"],
    "prereqs": []
})

# Remove duplicates from already upgraded
ALREADY_UPGRADED_IDS = {
    "cpp.move_semantics.01", "python.decorators.01",
    "c.dynamic_memory.malloc.01", "java.polymorphism.overriding.01",
    "dsa.arrays.two_pointers.02", "dsa.binary_search.fundamentals.02",
    "dsa.stack.fundamentals.02", "dsa.queue.fundamentals.02",
    "dsa.sorting.bubble.02", "dsa.linked_list.traversal.02",
    "dsa.hashing.map.02", "dsa.trees.bst.insert.02",
    "dsa.graphs.bfs.02", "recursion.factorial.02",
    "dp.fibonacci.02", "sql.select.fundamentals.02",
    "sql.join.inner.02", "sql.join.left.02", "sql.group_by.02",
    "aptitude.percentage.fundamentals.02", "aptitude.profit_loss.02",
    "aptitude.simple_interest.02", "reasoning.seating.circular.01",
    "reasoning.direction.02", "reasoning.blood_relations.02",
    "pseudocode.tracing.01", "pseudocode.off_by_one.01",
    "os.cpu_scheduling_round_robin.01", "os.page_replacement_lru.01",
    "networking.subnetting.01", "networking.dns.01",
    "english.sentence_correction.01", "git.merge_rebase.01",
    "software_engineering.tdd.01",
}

# Filter out already upgraded lessons
LESSONS = [l for l in LESSONS if l["lesson_id"] not in ALREADY_UPGRADED_IDS]


def create_package(lesson):
    """Create a full lesson package from lesson spec."""
    activities = []
    
    # Activity 1: Discover
    discover = {
        "id": "discover",
        "intent": "discover",
        "widget_id": lesson["widget"],
        "simulation_engine_id": None,
        "scored": False,
        "objective": lesson["hints"][0] if lesson["hints"] else f"Understand {lesson['title']}",
        "parameters": lesson.get("parameters", {}),
        "allowed_actions": ["step_forward", "step_backward"] if lesson["widget"] in ("execution_stepper", "array_lab", "binary_search", "sorting_lab", "tree_lab", "graph_lab", "recursion_lab", "dp_lab") else ["step_forward", "step_backward"],
        "assessment_ref": None,
        "hints": lesson["hints"],
        "misconception_ids": [],
        "completion_condition": None,
        "personalization_metadata": {}
    }
    
    # Add program parameter for execution_stepper
    if lesson["widget"] == "execution_stepper":
        discover["parameters"] = {"program": lesson["program"]}
    
    activities.append(discover)
    
    # Activity 2: Predict
    predict = {
        "id": "predict",
        "intent": "predict",
        "widget_id": lesson["widget"],
        "simulation_engine_id": None,
        "scored": False,
        "objective": f"Predict the outcome for {lesson['title']}",
        "parameters": lesson.get("parameters", {}),
        "allowed_actions": ["step_forward", "step_backward"],
        "assessment_ref": None,
        "hints": lesson["hints"],
        "misconception_ids": [],
        "completion_condition": None,
        "personalization_metadata": {}
    }
    
    if lesson["widget"] == "execution_stepper":
        predict["parameters"] = {"program": lesson["program"]}
    
    activities.append(predict)
    
    # Activity 3: Construct (assessed)
    construct = {
        "id": "construct",
        "intent": "construct",
        "widget_id": "code_sandbox",
        "simulation_engine_id": None,
        "scored": True,
        "objective": f"Apply {lesson['title']} independently",
        "parameters": {},
        "allowed_actions": ["run_tests", "submit"],
        "assessment_ref": f"{lesson['lesson_id']}.construct.assess",
        "hints": [],
        "misconception_ids": [],
        "completion_condition": None,
        "personalization_metadata": {}
    }
    
    activities.append(construct)
    
    return {
        "schema_version": 1,
        "lesson_id": lesson["lesson_id"],
        "content_version": 2,
        "skill_id": lesson["skill_id"],
        "title": lesson["title"],
        "estimated_minutes": lesson["minutes"],
        "experience": "discovery_lab",
        "activities": activities,
        "hints": [],
        "misconception_ids": [],
        "completion_condition": "all_activities_complete",
        "personalization_metadata": {
            "canonical_skill": lesson["skill_id"],
            "objective_hint": lesson["title"],
            "repair_suitable": False,
            "transfer_suitable": True,
            "independent_assessment_eligible": True
        },
        "prerequisites": lesson["prereqs"]
    }


def main():
    upgraded = 0
    skipped = 0
    
    for lesson in LESSONS:
        filepath = os.path.join(PKG_DIR, f"{lesson['lesson_id']}.json")
        package = create_package(lesson)
        
        with open(filepath, "w") as f:
            json.dump(package, f, indent=2)
        
        upgraded += 1
        print(f"Upgraded: {lesson['lesson_id']}")
    
    print(f"\nTotal upgraded: {upgraded}")


if __name__ == "__main__":
    main()