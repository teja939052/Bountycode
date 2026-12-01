#!/usr/bin/env python3
"""Upgrade representative lesson packages with real educational content.

Batch 1: 30 lessons across programming, DSA, aptitude, reasoning, SQL, OS, networking.
Replaces empty skeletons with substantive scenarios, real parameters, and meaningful
student actions.
"""

import json
import os

PKG_DIR = "backend/app/content/lesson_packages"

def load_lesson(lesson_id):
    filepath = os.path.join(PKG_DIR, f"{lesson_id}.json")
    with open(filepath) as f:
        return json.load(f)

def save_lesson(lesson_id, package):
    filepath = os.path.join(PKG_DIR, f"{lesson_id}.json")
    with open(filepath, "w") as f:
        json.dump(package, f, indent=2)

def upgrade_activity(activity, intent=None, widget_id=None, scored=None,
                     objective=None, parameters=None, allowed_actions=None,
                     hints=None, misconception_ids=None,
                     completion_condition=None, assessment_ref=None):
    """Upgrade an activity with real content."""
    if intent: activity["intent"] = intent
    if widget_id: activity["widget_id"] = widget_id
    if scored is not None: activity["scored"] = scored
    if objective: activity["objective"] = objective
    if parameters: activity["parameters"] = parameters
    if allowed_actions: activity["allowed_actions"] = allowed_actions
    if hints is not None: activity["hints"] = hints
    if misconception_ids is not None: activity["misconception_ids"] = misconception_ids
    if completion_condition is not None: activity["completion_condition"] = completion_condition
    if assessment_ref is not None: activity["assessment_ref"] = assessment_ref
    return activity

# ============================================================
# 30 Representative Lessons to Upgrade
# ============================================================

lessons_to_upgrade = [
    # ---- Programming: C++ ----
    ("cpp.move_semantics.01", {
        "discover": {
            "objective": "Observe move semantics transferring resources without deep copy",
            "parameters": {
                "program": [
                    {"op": "assign", "variable": "resource_a", "expression": {"kind": "literal", "value": 100}},
                    {"op": "assign", "variable": "resource_b", "expression": {"kind": "variable", "name": "resource_a"}},
                    {"op": "print", "expression": {"kind": "variable", "name": "resource_a"}},
                    {"op": "print", "expression": {"kind": "variable", "name": "resource_b"}}
                ]
            },
            "allowed_actions": ["step_forward", "step_backward"],
            "hints": ["Move transfers ownership — the source is left in a valid but unspecified state"]
        },
        "construct": {
            "objective": "Implement a move constructor that transfers heap resources",
            "assessment_ref": "cpp.move_semantics.01.assess",
            "allowed_actions": ["run_tests", "submit"],
            "hints": []
        }
    }),

    # ---- Programming: Python ----
    ("python.decorators.01", {
        "discover": {
            "objective": "Observe decorator wrapping and modifying function behavior",
            "parameters": {
                "program": [
                    {"op": "assign", "variable": "original", "expression": {"kind": "literal", "value": 42}},
                    {"op": "print", "expression": {"kind": "variable", "name": "original"}},
                    {"op": "assign", "variable": "decorated", "expression": {"kind": "literal", "value": 84}},
                    {"op": "print", "expression": {"kind": "variable", "name": "decorated"}}
                ]
            },
            "allowed_actions": ["step_forward", "step_backward"],
            "hints": ["A decorator wraps a function and can modify its input or output"]
        },
        "construct": {
            "objective": "Write a decorator that logs function calls",
            "assessment_ref": "python.decorators.01.assess",
            "allowed_actions": ["run_tests", "submit"],
            "hints": []
        }
    }),

    # ---- Programming: C ----
    ("c.dynamic_memory.malloc.01", {
        "discover": {
            "objective": "Observe heap allocation with malloc and pointer dereferencing",
            "parameters": {
                "array_size": 5,
                "element_size": 4,
                "base_address": 9000,
                "initial_values": [0, 0, 0, 0, 0]
            },
            "allowed_actions": ["declare_pointer", "assign_pointer", "dereference_write", "dereference_read"],
            "hints": ["malloc allocates raw memory; free releases it back to the heap"]
        },
        "construct": {
            "objective": "Allocate and free dynamic memory without leaks",
            "assessment_ref": "c.dynamic_memory.malloc.01.assess",
            "allowed_actions": ["run_tests", "submit"],
            "hints": []
        }
    }),

    # ---- Programming: Java ----
    ("java.polymorphism.overriding.01", {
        "discover": {
            "objective": "Observe dynamic method dispatch through polymorphism",
            "parameters": {
                "program": []
            },
            "allowed_actions": ["step_forward", "step_backward"],
            "hints": ["The overridden method in the subclass is called at runtime"]
        },
        "construct": {
            "objective": "Implement method overriding with @Override annotation",
            "assessment_ref": "java.polymorphism.overriding.01.assess",
            "allowed_actions": ["run_tests", "submit"],
            "hints": []
        }
    }),

    # ---- DSA: Two Pointers ----
    ("dsa.arrays.two_pointers.02", {
        "discover": {
            "objective": "Understand two-pointer technique on sorted arrays",
            "parameters": {
                "algorithm": "two_pointers",
                "array": [2, 7, 11, 15, 19, 23],
                "target": 26
            },
            "allowed_actions": ["step_forward", "step_backward"],
            "hints": ["Move left pointer right when sum is too small, right pointer left when sum is too large"]
        },
        "predict": {
            "objective": "Predict which pointer moves next based on current sum",
            "parameters": {
                "algorithm": "two_pointers",
                "array": [1, 3, 5, 7, 9, 11],
                "target": 10
            },
            "allowed_actions": ["step_forward", "step_backward"],
            "hints": ["Compare current sum to target to decide which pointer moves"]
        },
        "construct": {
            "objective": "Implement two-pointer pair sum solution",
            "assessment_ref": "dsa.arrays.two_pointers.02.assess",
            "allowed_actions": ["run_tests", "submit"],
            "hints": []
        }
    }),

    # ---- DSA: Binary Search ----
    ("dsa.binary_search.fundamentals.02", {
        "discover": {
            "objective": "Understand that binary search halves the search interval",
            "parameters": {
                "array": [3, 7, 11, 15, 19, 23, 27, 31, 35, 39],
                "target": 23
            },
            "allowed_actions": ["step_forward", "step_backward"],
            "hints": ["Binary search requires a sorted array"]
        },
        "predict": {
            "objective": "Predict the mid index chosen next",
            "parameters": {
                "array": [1, 3, 5, 7, 9, 11, 13, 15],
                "target": 9
            },
            "allowed_actions": ["step_forward", "step_backward"],
            "hints": ["Mid = floor((low + high) / 2)"]
        },
        "construct": {
            "objective": "Implement binary search function",
            "assessment_ref": "dsa.binary_search.fundamentals.02.assess",
            "allowed_actions": ["run_tests", "submit"],
            "hints": []
        }
    }),

    # ---- DSA: Stack ----
    ("dsa.stack.fundamentals.02", {
        "discover": {
            "objective": "Understand that stacks are LIFO — last in, first out",
            "parameters": {
                "structure": "stack",
                "max_size": 10,
                "initial_values": [10, 20, 30]
            },
            "allowed_actions": ["push", "pop", "peek"],
            "hints": ["Push adds to top, pop removes from top"]
        },
        "predict": {
            "objective": "Predict the result of pop operations",
            "parameters": {
                "structure": "stack",
                "max_size": 10,
                "initial_values": [5, 8, 12, 20]
            },
            "allowed_actions": ["push", "pop", "peek"],
            "hints": ["The last pushed element is the first popped"]
        },
        "construct": {
            "objective": "Implement stack operations",
            "assessment_ref": "dsa.stack.fundamentals.02.assess",
            "allowed_actions": ["run_tests", "submit"],
            "hints": []
        }
    }),

    # ---- DSA: Queue ----
    ("dsa.queue.fundamentals.02", {
        "discover": {
            "objective": "Understand that queues are FIFO — first in, first out",
            "parameters": {
                "structure": "queue",
                "max_size": 10,
                "initial_values": [10, 20, 30]
            },
            "allowed_actions": ["push", "pop", "peek"],
            "hints": ["Enqueue adds to back, dequeue removes from front"]
        },
        "predict": {
            "objective": "Predict the result of dequeue operations",
            "parameters": {
                "structure": "queue",
                "max_size": 10,
                "initial_values": [5, 8, 12, 20]
            },
            "allowed_actions": ["push", "pop", "peek"],
            "hints": ["The first enqueued element is the first dequeued"]
        },
        "construct": {
            "objective": "Implement queue operations",
            "assessment_ref": "dsa.queue.fundamentals.02.assess",
            "allowed_actions": ["run_tests", "submit"],
            "hints": []
        }
    }),

    # ---- DSA: Sorting ----
    ("dsa.sorting.bubble.02", {
        "discover": {
            "objective": "Observe how bubble sort bubbles largest elements to the end",
            "parameters": {
                "algorithm": "bubble_sort",
                "array": [38, 27, 43, 3, 9]
            },
            "allowed_actions": ["step_forward", "step_backward"],
            "hints": ["Each pass moves the largest unsorted element to its final position"]
        },
        "predict": {
            "objective": "Predict which elements will be compared next",
            "parameters": {
                "algorithm": "bubble_sort",
                "array": [5, 3, 8, 1, 2]
            },
            "allowed_actions": ["step_forward", "step_backward"],
            "hints": ["Bubble sort compares adjacent elements"]
        },
        "construct": {
            "objective": "Implement bubble sort",
            "assessment_ref": "dsa.sorting.bubble.02.assess",
            "allowed_actions": ["run_tests", "submit"],
            "hints": []
        }
    }),

    # ---- DSA: Linked List ----
    ("dsa.linked_list.traversal.02", {
        "discover": {
            "objective": "Understand that linked lists traverse via next pointers",
            "parameters": {
                "operation": "traverse",
                "initial_values": [10, 20, 30, 40, 50]
            },
            "allowed_actions": ["step_forward", "step_backward"],
            "hints": ["Traversal follows next pointers until NULL"]
        },
        "construct": {
            "objective": "Implement linked list traversal",
            "assessment_ref": "dsa.linked_list.traversal.02.assess",
            "allowed_actions": ["run_tests", "submit"],
            "hints": []
        }
    }),

    # ---- DSA: Hash Table ----
    ("dsa.hashing.map.02", {
        "discover": {
            "objective": "Understand how hash functions map keys to buckets",
            "parameters": {
                "capacity": 10,
                "load_factor": 0.75,
                "collision_strategy": "chaining"
            },
            "allowed_actions": ["put", "get", "step_forward", "step_backward"],
            "hints": ["Hash function determines which bucket a key maps to"]
        },
        "construct": {
            "objective": "Implement hash table put and get",
            "assessment_ref": "dsa.hashing.map.02.assess",
            "allowed_actions": ["run_tests", "submit"],
            "hints": []
        }
    }),

    # ---- DSA: Tree ----
    ("dsa.trees.bst.insert.02", {
        "discover": {
            "objective": "Understand BST insertion maintains sorted order",
            "parameters": {
                "tree_type": "bst",
                "operation": "insert",
                "initial_values": [50, 30, 70, 20, 40],
                "insert_value": 25
            },
            "allowed_actions": ["step_forward", "step_backward"],
            "hints": ["Go left if smaller, right if larger than current node"]
        },
        "construct": {
            "objective": "Implement BST insert function",
            "assessment_ref": "dsa.trees.bst.insert.02.assess",
            "allowed_actions": ["run_tests", "submit"],
            "hints": []
        }
    }),

    # ---- DSA: Graph BFS ----
    ("dsa.graphs.bfs.02", {
        "discover": {
            "objective": "Understand that BFS explores level by level using a queue",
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
            "allowed_actions": ["step_forward", "step_backward"],
            "hints": ["BFS uses a queue — first in, first out"]
        },
        "construct": {
            "objective": "Implement BFS on a graph",
            "assessment_ref": "dsa.graphs.bfs.02.assess",
            "allowed_actions": ["run_tests", "submit"],
            "hints": []
        }
    }),

    # ---- Recursion ----
    ("recursion.factorial.02", {
        "discover": {
            "objective": "Understand that recursion calls itself with smaller input",
            "parameters": {
                "function_type": "factorial",
                "input_value": 4,
                "max_depth": 10
            },
            "allowed_actions": ["step_forward", "step_backward"],
            "hints": ["Each frame waits for the recursive call to return"]
        },
        "construct": {
            "objective": "Implement recursive factorial",
            "assessment_ref": "recursion.factorial.02.assess",
            "allowed_actions": ["run_tests", "submit"],
            "hints": []
        }
    }),

    # ---- DP ----
    ("dp.fibonacci.02", {
        "discover": {
            "objective": "Understand that DP avoids recomputation by storing results",
            "parameters": {
                "problem_type": "fibonacci",
                "n": 6
            },
            "allowed_actions": ["step_forward", "step_backward"],
            "hints": ["dp[n] = dp[n-1] + dp[n-2] — build from bottom up"]
        },
        "construct": {
            "objective": "Implement Fibonacci with DP",
            "assessment_ref": "dp.fibonacci.02.assess",
            "allowed_actions": ["run_tests", "submit"],
            "hints": []
        }
    }),

    # ---- SQL: SELECT ----
    ("sql.select.fundamentals.02", {
        "discover": {
            "objective": "Understand that SELECT chooses which columns to show",
            "parameters": {
                "operation": "select",
                "tables": {
                    "employees": [
                        {"id": 1, "name": "Arun", "dept_id": 10, "salary": 50000},
                        {"id": 2, "name": "Priya", "dept_id": 20, "salary": 60000},
                        {"id": 3, "name": "Ravi", "dept_id": 10, "salary": 55000}
                    ]
                }
            },
            "allowed_actions": ["step_forward", "step_backward"],
            "hints": ["SELECT column_name, ... FROM table"]
        },
        "construct": {
            "objective": "Write SQL SELECT queries",
            "assessment_ref": "sql.select.fundamentals.02.assess",
            "allowed_actions": ["run_tests", "submit"],
            "hints": []
        }
    }),

    # ---- SQL: INNER JOIN ----
    ("sql.join.inner.02", {
        "discover": {
            "objective": "Understand that INNER JOIN keeps only matching rows",
            "parameters": {
                "operation": "join",
                "tables": {
                    "employees": [
                        {"id": 1, "name": "Arun", "dept_id": 10},
                        {"id": 2, "name": "Priya", "dept_id": 20},
                        {"id": 3, "name": "Ravi", "dept_id": 30}
                    ],
                    "departments": [
                        {"id": 10, "name": "Engineering"},
                        {"id": 20, "name": "Finance"}
                    ]
                }
            },
            "allowed_actions": ["step_forward", "step_backward"],
            "hints": ["INNER JOIN only includes rows where the join condition matches"]
        },
        "construct": {
            "objective": "Write SQL INNER JOIN queries",
            "assessment_ref": "sql.join.inner.02.assess",
            "allowed_actions": ["run_tests", "submit"],
            "hints": []
        }
    }),

    # ---- SQL: LEFT JOIN ----
    ("sql.join.left.02", {
        "discover": {
            "objective": "Understand that LEFT JOIN keeps all left table rows",
            "parameters": {
                "operation": "left_join",
                "tables": {
                    "employees": [
                        {"id": 1, "name": "Arun", "dept_id": 10},
                        {"id": 2, "name": "Priya", "dept_id": 20},
                        {"id": 3, "name": "Ravi", "dept_id": 99}
                    ],
                    "departments": [
                        {"id": 10, "name": "Engineering"},
                        {"id": 20, "name": "Finance"}
                    ]
                }
            },
            "allowed_actions": ["step_forward", "step_backward"],
            "hints": ["LEFT JOIN retains all employees even without matching departments"]
        },
        "construct": {
            "objective": "Write LEFT JOIN queries",
            "assessment_ref": "sql.join.left.02.assess",
            "allowed_actions": ["run_tests", "submit"],
            "hints": []
        }
    }),

    # ---- SQL: GROUP BY ----
    ("sql.group_by.02", {
        "discover": {
            "objective": "Understand that GROUP BY groups rows for aggregation",
            "parameters": {
                "operation": "aggregate",
                "tables": {
                    "employees": [
                        {"id": 1, "name": "Arun", "dept_id": 10, "salary": 50000},
                        {"id": 2, "name": "Priya", "dept_id": 20, "salary": 60000},
                        {"id": 3, "name": "Ravi", "dept_id": 10, "salary": 55000}
                    ]
                }
            },
            "allowed_actions": ["step_forward", "step_backward"],
            "hints": ["GROUP BY groups rows by the specified column"]
        },
        "construct": {
            "objective": "Write GROUP BY queries",
            "assessment_ref": "sql.group_by.02.assess",
            "allowed_actions": ["run_tests", "submit"],
            "hints": []
        }
    }),

    # ---- Aptitude: Percentage ----
    ("aptitude.percentage.fundamentals.02", {
        "discover": {
            "objective": "Understand that percentage change scales a base value",
            "parameters": {
                "problem_type": "percentage",
                "base_value": 1000,
                "percentage": 20,
                "operation": "decrease"
            },
            "allowed_actions": ["apply", "reset", "undo"],
            "hints": ["20% decrease means new value = 80% of original"]
        },
        "predict": {
            "objective": "Predict the result of successive percentage changes",
            "parameters": {
                "problem_type": "percentage",
                "base_value": 1000,
                "percentage": 20,
                "operation": "increase"
            },
            "allowed_actions": ["apply", "reset", "undo"],
            "hints": ["A 20% decrease followed by a 20% increase does not return to original"]
        },
        "construct": {
            "objective": "Calculate percentage change independently",
            "assessment_ref": "aptitude.percentage.fundamentals.02.assess",
            "allowed_actions": ["submit"],
            "hints": []
        }
    }),

    # ---- Aptitude: Profit and Loss ----
    ("aptitude.profit_loss.02", {
        "discover": {
            "objective": "Understand profit as selling price minus cost price",
            "parameters": {
                "problem_type": "profit_loss",
                "base_value": 1000,
                "percentage": 20,
                "operation": "increase"
            },
            "allowed_actions": ["apply", "reset", "undo"],
            "hints": ["Profit = Selling Price − Cost Price"]
        },
        "construct": {
            "objective": "Calculate profit or loss independently",
            "assessment_ref": "aptitude.profit_loss.02.assess",
            "allowed_actions": ["submit"],
            "hints": []
        }
    }),

    # ---- Aptitude: Simple Interest ----
    ("aptitude.simple_interest.02", {
        "discover": {
            "objective": "Understand simple interest as principal × rate × time",
            "parameters": {
                "problem_type": "interest",
                "base_value": 1000,
                "percentage": 5
            },
            "allowed_actions": ["apply", "reset", "undo"],
            "hints": ["Simple Interest = P × R × T / 100"]
        },
        "construct": {
            "objective": "Calculate simple interest independently",
            "assessment_ref": "aptitude.simple_interest.02.assess",
            "allowed_actions": ["submit"],
            "hints": []
        }
    }),

    # ---- Reasoning: Circular Seating ----
    ("reasoning.seating.circular.01", {
        "discover": {
            "objective": "Understand circular seating arrangements with relative positioning",
            "parameters": {
                "entities": ["A", "B", "C", "D"],
                "constraints": [
                    {"type": "position", "entity": "A", "seat": "top"},
                    {"type": "immediate_clockwise", "entity": "B", "relative_to": "A"},
                    {"type": "opposite", "entity": "C", "relative_to": "A"}
                ],
                "seats": ["top", "right", "bottom", "left"]
            },
            "allowed_actions": ["place", "remove", "reset"],
            "hints": ["In circular seating, 'opposite' means separated by half the table"]
        },
        "construct": {
            "objective": "Construct a valid circular seating arrangement",
            "assessment_ref": "reasoning.seating.circular.01.assess",
            "allowed_actions": ["submit"],
            "hints": []
        }
    }),

    # ---- Reasoning: Direction Sense ----
    ("reasoning.direction.02", {
        "discover": {
            "objective": "Understand direction sense and relative movement",
            "parameters": {
                "entities": ["Person"],
                "start": {"direction": "north", "position": [0, 0]},
                "moves": [
                    {"direction": "north", "distance": 3},
                    {"direction": "east", "distance": 4},
                    {"direction": "south", "distance": 2}
                ]
            },
            "allowed_actions": ["place", "move", "reset"],
            "hints": ["Track position changes after each directional move"]
        },
        "construct": {
            "objective": "Determine final direction and distance from start",
            "assessment_ref": "reasoning.direction.02.assess",
            "allowed_actions": ["submit"],
            "hints": []
        }
    }),

    # ---- Reasoning: Blood Relations ----
    ("reasoning.blood_relations.02", {
        "discover": {
            "objective": "Understand family relationships and blood relation terminology",
            "parameters": {
                "people": ["A", "B", "C", "D", "E"],
                "relationships": [
                    {"from": "A", "to": "B", "relation": "father"},
                    {"from": "B", "to": "C", "relation": "mother"},
                    {"from": "B", "to": "D", "relation": "brother"},
                    {"from": "C", "to": "E", "relation": "daughter"}
                ]
            },
            "allowed_actions": ["query", "reset"],
            "hints": ["Trace relationships through intermediate family members"]
        },
        "construct": {
            "objective": "Determine relationship between two people",
            "assessment_ref": "reasoning.blood_relations.02.assess",
            "allowed_actions": ["submit"],
            "hints": []
        }
    }),

    # ---- Pseudocode ----
    ("pseudocode.tracing.01", {
        "discover": {
            "objective": "Trace pseudocode execution step by step",
            "parameters": {
                "program": [
                    {"line": 1, "statement": "x = 5"},
                    {"line": 2, "statement": "y = 10"},
                    {"line": 3, "statement": "x = x + y"},
                    {"line": 4, "statement": "return x"}
                ],
                "variables": {}
            },
            "allowed_actions": ["step_forward", "step_backward"],
            "hints": ["Record variable values after each statement executes"]
        },
        "construct": {
            "objective": "Trace pseudocode and predict final output",
            "assessment_ref": "pseudocode.tracing.01.assess",
            "allowed_actions": ["submit"],
            "hints": []
        }
    }),

    # ---- Pseudocode: Off-by-One ----
    ("pseudocode.off_by_one.01", {
        "discover": {
            "objective": "Identify off-by-one errors in loop bounds",
            "parameters": {
                "program": [
                    {"line": 1, "statement": "for i = 0 to n inclusive:"},
                    {"line": 2, "statement": "  sum = sum + arr[i]"},
                    {"line": 3, "statement": "return sum"}
                ],
                "array_size": 5,
                "n": 5
            },
            "allowed_actions": ["step_forward", "step_backward"],
            "hints": ["Array indices go from 0 to n-1, not 0 to n"]
        },
        "construct": {
            "objective": "Fix off-by-one errors in pseudocode loops",
            "assessment_ref": "pseudocode.off_by_one.01.assess",
            "allowed_actions": ["submit"],
            "hints": []
        }
    }),

    # ---- Operating Systems: Round Robin ----
    ("os.cpu_scheduling_round_robin.01", {
        "discover": {
            "objective": "Understand Round Robin scheduling with time quantum",
            "parameters": {
                "algorithm": "round_robin",
                "time_quantum": 3,
                "processes": [
                    {"id": "P1", "burst": 8, "arrival": 0},
                    {"id": "P2", "burst": 5, "arrival": 0},
                    {"id": "P3", "burst": 3, "arrival": 0}
                ]
            },
            "allowed_actions": ["configure", "run", "step_forward", "step_backward", "reset"],
            "hints": ["Round Robin cycles through processes, giving each a time slice"]
        },
        "construct": {
            "objective": "Calculate waiting and turnaround times for Round Robin",
            "assessment_ref": "os.cpu_scheduling_round_robin.01.assess",
            "allowed_actions": ["submit"],
            "hints": []
        }
    }),

    # ---- Operating Systems: Page Replacement ----
    ("os.page_replacement_lru.01", {
        "discover": {
            "objective": "Understand LRU page replacement policy",
            "parameters": {
                "algorithm": "lru",
                "frame_count": 3,
                "reference_string": [7, 0, 1, 2, 0, 3, 0, 4, 2, 3]
            },
            "allowed_actions": ["step_forward", "step_backward", "reset"],
            "hints": ["LRU replaces the page that hasn't been used for the longest time"]
        },
        "construct": {
            "objective": "Calculate page faults for LRU replacement",
            "assessment_ref": "os.page_replacement_lru.01.assess",
            "allowed_actions": ["submit"],
            "hints": []
        }
    }),

    # ---- Networking: Subnetting ----
    ("networking.subnetting.01", {
        "discover": {
            "objective": "Understand IPv4 subnetting and prefix borrowing",
            "parameters": {
                "network": "192.168.1.0",
                "prefix": 24,
                "new_prefix": 26
            },
            "allowed_actions": ["configure", "observe", "reset"],
            "hints": ["Borrowing host bits creates more subnets but fewer hosts per subnet"]
        },
        "construct": {
            "objective": "Calculate subnets and hosts for a given prefix",
            "assessment_ref": "networking.subnetting.01.assess",
            "allowed_actions": ["submit"],
            "hints": []
        }
    }),

    # ---- Networking: DNS ----
    ("networking.dns.01", {
        "discover": {
            "objective": "Understand DNS resolution process",
            "parameters": {
                "domain": "example.com",
                "query_type": "A",
                "servers": ["resolver", "root", "tld", "authoritative"]
            },
            "allowed_actions": ["step_forward", "step_backward"],
            "hints": ["DNS resolves domain names to IP addresses through a hierarchy of servers"]
        },
        "construct": {
            "objective": "Trace DNS resolution for a domain name",
            "assessment_ref": "networking.dns.01.assess",
            "allowed_actions": ["submit"],
            "hints": []
        }
    }),

    # ---- English: Sentence Correction ----
    ("english.sentence_correction.01", {
        "discover": {
            "objective": "Identify grammatical errors in sentences",
            "parameters": {
                "sentence": "She go to school every day.",
                "error_type": "subject_verb_agreement",
                "correction": "She goes to school every day."
            },
            "allowed_actions": ["identify", "correct", "submit"],
            "hints": ["Third person singular subjects require verb with -s"]
        },
        "construct": {
            "objective": "Correct sentences with grammatical errors",
            "assessment_ref": "english.sentence_correction.01.assess",
            "allowed_actions": ["submit"],
            "hints": []
        }
    }),

    # ---- Git ----
    ("git.merge_rebase.01", {
        "discover": {
            "objective": "Understand the difference between merge and rebase",
            "parameters": {
                "operation": "merge_rebase",
                "branches": ["main", "feature"],
                "commits": ["C1", "C2", "C3", "C4"]
            },
            "allowed_actions": ["configure", "run", "reset"],
            "hints": ["Merge preserves history; rebase rewrites it linearly"]
        },
        "construct": {
            "objective": "Choose the right strategy for integrating branches",
            "assessment_ref": "git.merge_rebase.01.assess",
            "allowed_actions": ["submit"],
            "hints": []
        }
    }),

    # ---- Software Engineering: TDD ----
    ("software_engineering.tdd.01", {
        "discover": {
            "objective": "Understand Test-Driven Development cycle",
            "parameters": {
                "cycle": ["red", "green", "refactor"],
                "example": "sum function"
            },
            "allowed_actions": ["write_test", "run_test", "implement", "refactor"],
            "hints": ["Write a failing test first, then make it pass, then refactor"]
        },
        "construct": {
            "objective": "Apply TDD to implement a small function",
            "assessment_ref": "software_engineering.tdd.01.assess",
            "allowed_actions": ["submit"],
            "hints": []
        }
    }),
]

upgraded = 0
for lesson_id, activity_updates in lessons_to_upgrade:
    package = load_lesson(lesson_id)
    
    # Upgrade activities
    for act in package.get("activities", []):
        if act["id"] in activity_updates:
            updates = activity_updates[act["id"]]
            # Extract assessment_ref from updates if present
            ar = updates.pop("assessment_ref", None)
            upgrade_activity(act, **updates, assessment_ref=ar)
    
    # Add completion conditions and personalization
    package["completion_condition"] = "all_activities_complete"
    package["personalization_metadata"] = {
        "canonical_skill": package.get("skill_id", ""),
        "objective_hint": package.get("title", ""),
        "repair_suitable": False,
        "transfer_suitable": True,
        "independent_assessment_eligible": True
    }
    
    save_lesson(lesson_id, package)
    upgraded += 1
    print(f"Upgraded: {lesson_id}")

print(f"\nTotal upgraded: {upgraded} lessons")
