#!/usr/bin/env python3
"""Generate lesson packages for curriculum expansion."""

import json
import os

PKG_DIR = "backend/app/content/lesson_packages"

def write_lesson(lesson_id, content_version, skill_id, title, estimated_minutes,
                 experience, activities, hints=None, misconception_ids=None,
                 completion_condition="all_activities_complete",
                 personalization_metadata=None, prerequisites=None):
    package = {
        "schema_version": 1,
        "lesson_id": lesson_id,
        "content_version": content_version,
        "skill_id": skill_id,
        "title": title,
        "estimated_minutes": estimated_minutes,
        "experience": experience,
        "activities": activities,
        "hints": hints or [],
        "misconception_ids": misconception_ids or [],
        "completion_condition": completion_condition,
        "personalization_metadata": personalization_metadata or {},
        "prerequisites": prerequisites or []
    }
    filepath = os.path.join(PKG_DIR, f"{lesson_id}.json")
    with open(filepath, "w") as f:
        json.dump(package, f, indent=2)
    print(f"Created: {filepath}")

def activity(id_, intent, widget_id, scored, objective, parameters, allowed_actions,
             assessment_ref=None, hints=None, misconception_ids=None):
    return {
        "id": id_,
        "intent": intent,
        "widget_id": widget_id,
        "simulation_engine_id": None,
        "scored": scored,
        "objective": objective,
        "parameters": parameters,
        "allowed_actions": allowed_actions,
        "assessment_ref": assessment_ref,
        "hints": hints or [],
        "misconception_ids": misconception_ids or [],
        "completion_condition": None,
        "personalization_metadata": {}
    }

# Linked List lessons
write_lesson(
    "dsa.linked_list.traversal.02", 1, "dsa.linked_list",
    "Linked List Traversal", 15, "discovery_lab",
    [
        activity("discover", "discover", "linked_list_lab", False,
                 "Understand that linked lists traverse via next pointers",
                 {"operation": "traverse", "initial_values": [10, 20, 30, 40, 50]},
                 ["step_forward", "step_backward"]),
        activity("predict", "predict", "linked_list_lab", False,
                 "Predict the next node visited during traversal",
                 {"operation": "traverse", "initial_values": [5, 15, 25, 35]},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Implement linked list traversal", {},
                 ["run_tests", "submit"], "dsa.linked_list.traversal.02.assess"),
    ],
    prerequisites=["coding.arrays"]
)

write_lesson(
    "dsa.linked_list.insert.02", 1, "dsa.linked_list",
    "Linked List Insertion", 20, "discovery_lab",
    [
        activity("discover", "discover", "linked_list_lab", False,
                 "Understand that insertion updates links without losing nodes",
                 {"operation": "insert", "initial_values": [10, 20, 30], "insert_after": 1, "insert_value": 15},
                 ["step_forward", "step_backward"]),
        activity("debug", "debug", "linked_list_lab", False,
                 "Identify broken links after insertion",
                 {"operation": "insert", "initial_values": [10, 20, 30], "insert_after": 0, "insert_value": 5},
                 ["step_forward", "step_backward"], misconception_ids=["dsa.linked_list.broken_links"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Implement linked list insert", {},
                 ["run_tests", "submit"], "dsa.linked_list.insert.02.assess"),
    ],
    prerequisites=["dsa.linked_list.traversal.02"]
)

# Hash table lessons
write_lesson(
    "dsa.hashing.map.02", 1, "dsa.hashing",
    "Hash Table — Chaining", 20, "discovery_lab",
    [
        activity("discover", "discover", "hash_table_lab", False,
                 "Understand how hash functions map keys to buckets",
                 {"capacity": 10, "load_factor": 0.75, "collision_strategy": "chaining"},
                 ["put", "get", "step_forward", "step_backward"]),
        activity("predict", "predict", "hash_table_lab", False,
                 "Predict which bucket a key maps to",
                 {"capacity": 10, "load_factor": 0.75, "collision_strategy": "chaining"},
                 ["put", "get", "step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Implement hash table put and get", {},
                 ["run_tests", "submit"], "dsa.hashing.map.02.assess"),
    ],
    prerequisites=["coding.arrays"]
)

# Tree traversal lessons
write_lesson(
    "dsa.trees.traversal.inorder.02", 1, "dsa.trees",
    "Tree Inorder Traversal", 15, "discovery_lab",
    [
        activity("discover", "discover", "tree_lab", False,
                 "Understand inorder traversal visits left, root, right",
                 {"tree_type": "bst", "operation": "traverse", "traversal_type": "inorder",
                  "initial_values": [50, 30, 70, 20, 40, 60, 80]},
                 ["step_forward", "step_backward"]),
        activity("predict", "predict", "tree_lab", False,
                 "Predict the inorder traversal sequence",
                 {"tree_type": "bst", "operation": "traverse", "traversal_type": "inorder",
                  "initial_values": [50, 30, 70, 20, 40]},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Implement inorder traversal", {},
                 ["run_tests", "submit"], "dsa.trees.traversal.inorder.02.assess"),
    ],
    prerequisites=["dsa.trees"]
)

# Graph DFS lesson
write_lesson(
    "dsa.graphs.dfs.02", 1, "dsa.dfs",
    "Depth-First Search", 20, "discovery_lab",
    [
        activity("discover", "discover", "graph_lab", False,
                 "Understand that DFS explores depth-first using a stack",
                 {"algorithm": "dfs",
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
                  "start_node": "A"},
                 ["step_forward", "step_backward"]),
        activity("predict", "predict", "graph_lab", False,
                 "Predict DFS visitation order",
                 {"algorithm": "dfs",
                  "nodes": [
                      {"id": "A", "value": "A", "x": 100, "y": 100, "visited": False, "distance": None, "color": "#3b82f6"},
                      {"id": "B", "value": "B", "x": 250, "y": 50, "visited": False, "distance": None, "color": "#3b82f6"},
                      {"id": "C", "value": "C", "x": 250, "y": 150, "visited": False, "distance": None, "color": "#3b82f6"}
                  ],
                  "edges": [
                      {"from": "A", "to": "B", "weight": 1, "directed": False},
                      {"from": "A", "to": "C", "weight": 1, "directed": False}
                  ],
                  "start_node": "A"},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Implement DFS", {},
                 ["run_tests", "submit"], "dsa.graphs.dfs.02.assess"),
    ],
    prerequisites=["dsa.graph"]
)

# Knapsack DP lesson
write_lesson(
    "dp.knapsack.02", 1, "dsa.dp",
    "0/1 Knapsack Problem", 25, "discovery_lab",
    [
        activity("discover", "discover", "dp_lab", False,
                 "Understand that knapsack DP decides include/exclude for each item",
                 {"problem_type": "knapsack", "n": 3, "capacity": 10,
                  "weights": [2, 3, 4], "values": [3, 4, 5]},
                 ["step_forward", "step_backward"]),
        activity("predict", "predict", "dp_lab", False,
                 "Predict whether to include an item",
                 {"problem_type": "knapsack", "n": 3, "capacity": 10,
                  "weights": [2, 3, 4], "values": [3, 4, 5]},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Implement 0/1 knapsack", {},
                 ["run_tests", "submit"], "dp.knapsack.02.assess"),
    ],
    prerequisites=["coding.arrays", "dp.fibonacci.02"]
)

# Aptitude lessons
write_lesson(
    "aptitude.profit_loss.02", 1, "aptitude.profit_loss",
    "Profit and Loss", 20, "discovery_lab",
    [
        activity("discover", "discover", "math_slider", False,
                 "Understand profit as selling price minus cost price",
                 {"problem_type": "profit_loss", "base_value": 1000, "percentage": 20},
                 ["apply", "reset", "undo"]),
        activity("predict", "predict", "math_slider", False,
                 "Predict profit/loss from percentage",
                 {"problem_type": "profit_loss", "base_value": 500, "percentage": 30},
                 ["apply", "reset", "undo"]),
        activity("assess", "construct", "numerical_entry", True,
                 "Calculate profit or loss", {},
                 ["submit"], "aptitude.profit_loss.02.assess"),
    ],
    prerequisites=["aptitude.percentage_fundamentals"]
)

write_lesson(
    "aptitude.simple_interest.02", 1, "aptitude.simple_interest",
    "Simple Interest", 20, "discovery_lab",
    [
        activity("discover", "discover", "math_slider", False,
                 "Understand simple interest as principal × rate × time",
                 {"problem_type": "interest", "base_value": 1000, "percentage": 5},
                 ["apply", "reset", "undo"]),
        activity("predict", "predict", "math_slider", False,
                 "Predict interest for different time periods",
                 {"problem_type": "interest", "base_value": 1000, "percentage": 5},
                 ["apply", "reset", "undo"]),
        activity("assess", "construct", "numerical_entry", True,
                 "Calculate simple interest", {},
                 ["submit"], "aptitude.simple_interest.02.assess"),
    ],
    prerequisites=[]
)

# SQL LEFT JOIN lesson
write_lesson(
    "sql.join.left.02", 1, "sql.left_join",
    "SQL LEFT JOIN", 20, "discovery_lab",
    [
        activity("discover", "discover", "sql_lab", False,
                 "Understand that LEFT JOIN keeps all left table rows",
                 {"operation": "left_join",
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
                  }},
                 ["step_forward", "step_backward"]),
        activity("predict", "predict", "sql_lab", False,
                 "Predict which employees appear with NULL department",
                 {"operation": "left_join",
                  "tables": {
                      "employees": [
                          {"id": 1, "name": "Arun", "dept_id": 10},
                          {"id": 2, "name": "Priya", "dept_id": 99}
                      ],
                      "departments": [
                          {"id": 10, "name": "Engineering"}
                      ]
                  }},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Write LEFT JOIN queries", {},
                 ["run_tests", "submit"], "sql.join.left.02.assess"),
    ],
    prerequisites=["sql.select_projection"]
)

# GROUP BY lesson
write_lesson(
    "sql.group_by.02", 1, "sql.group_by_aggregation",
    "SQL GROUP BY and Aggregation", 20, "discovery_lab",
    [
        activity("discover", "discover", "sql_lab", False,
                 "Understand that GROUP BY groups rows for aggregation",
                 {"operation": "aggregate",
                  "tables": {
                      "employees": [
                          {"id": 1, "name": "Arun", "dept_id": 10, "salary": 50000},
                          {"id": 2, "name": "Priya", "dept_id": 20, "salary": 60000},
                          {"id": 3, "name": "Ravi", "dept_id": 10, "salary": 55000}
                      ]
                  }},
                 ["step_forward", "step_backward"]),
        activity("predict", "predict", "sql_lab", False,
                 "Predict average salary per department",
                 {"operation": "aggregate",
                  "tables": {
                      "employees": [
                          {"id": 1, "name": "Arun", "dept_id": 10, "salary": 50000},
                          {"id": 2, "name": "Priya", "dept_id": 20, "salary": 60000}
                      ]
                  }},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Write GROUP BY queries", {},
                 ["run_tests", "submit"], "sql.group_by.02.assess"),
    ],
    prerequisites=["sql.select_projection"]
)

print("Done creating lesson packages!")
