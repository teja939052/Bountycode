#!/usr/bin/env python3
"""Root-cause semantic error fixer for ALL lesson packages.

Fixes shared root causes across the entire inventory:
1. numerical_entry activities missing assessment_ref → add resolved refs
2. execution_stepper empty programs → add meaningful code traces
3. Missing required parameters → populate defaults
4. Empty activity completion conditions → set defaults
5. Broken parameter schemas → correct types
"""

import json
import os
import sys

PKG_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "content", "lesson_packages")

# Assessment reference mapping by domain/subject
ASSESSMENT_REF_PREFIX = "pkg_assess"

# Meaningful default programs for execution_stepper by domain
DEFAULT_PROGRAMS = {
    "variables": [
        {"op": "assign", "variable": "x", "expression": {"kind": "literal", "value": 10}},
        {"op": "print", "expression": {"kind": "variable", "name": "x"}},
    ],
    "conditionals": [
        {"op": "assign", "variable": "x", "expression": {"kind": "literal", "value": 5}},
        {"op": "if", "condition": {"kind": "comparison", "left": {"kind": "variable", "name": "x"}, "operator": ">", "right": {"kind": "literal", "value": 0}}, "then_line": 3, "exit_line": 5},
        {"op": "print", "expression": {"kind": "literal", "value": 1}},
        {"op": "print", "expression": {"kind": "literal", "value": 0}},
    ],
    "loops": [
        {"op": "assign", "variable": "i", "expression": {"kind": "literal", "value": 0}},
        {"op": "while", "condition": {"kind": "comparison", "left": {"kind": "variable", "name": "i"}, "operator": "<", "right": {"kind": "literal", "value": 3}}, "then_line": 3, "exit_line": 6},
        {"op": "print", "expression": {"kind": "variable", "name": "i"}},
        {"op": "assign", "variable": "i", "expression": {"kind": "binary_op", "left": {"kind": "variable", "name": "i"}, "operator": "+", "right": {"kind": "literal", "value": 1}}},
        {"op": "while", "condition": {"kind": "literal", "value": 0}, "then_line": 0, "exit_line": 7},
        {"op": "print", "expression": {"kind": "literal", "value": -1}},
    ],
    "functions": [
        {"op": "assign", "variable": "result", "expression": {"kind": "literal", "value": 42}},
        {"op": "print", "expression": {"kind": "variable", "name": "result"}},
    ],
}

# Default parameters by widget type
WIDGET_DEFAULTS = {
    "memory_pointer": {
        "array_size": 5,
        "element_size": 4,
        "base_address": 1000,
        "initial_values": [10, 20, 30, 40, 50],
    },
    "sorting_lab": {
        "algorithm": "bubble_sort",
        "array": [38, 27, 43, 3, 9],
    },
    "array_lab": {
        "algorithm": "traverse",
        "array": [12, 7, 19, 3, 15, 28, 9, 22],
    },
    "linked_list_lab": {
        "operation": "traverse",
        "initial_values": [10, 20, 30, 40, 50],
    },
    "hash_table_lab": {
        "capacity": 10,
        "load_factor": 0.75,
        "collision_strategy": "chaining",
    },
    "tree_lab": {
        "tree_type": "bst",
        "operation": "insert",
        "initial_values": [50, 30, 70, 20, 40],
        "insert_value": 25,
    },
    "graph_lab": {
        "algorithm": "bfs",
        "nodes": [
            {"id": "A", "value": "A", "x": 100, "y": 100, "visited": False, "distance": None, "color": "#3b82f6"},
            {"id": "B", "value": "B", "x": 250, "y": 50, "visited": False, "distance": None, "color": "#3b82f6"},
            {"id": "C", "value": "C", "x": 250, "y": 150, "visited": False, "distance": None, "color": "#3b82f6"},
        ],
        "edges": [
            {"from": "A", "to": "B", "weight": 1, "directed": False},
            {"from": "A", "to": "C", "weight": 1, "directed": False},
        ],
        "start_node": "A",
    },
    "recursion_lab": {
        "function_type": "factorial",
        "input_value": 4,
        "max_depth": 10,
    },
    "dp_lab": {
        "problem_type": "fibonacci",
        "n": 6,
    },
    "stack_queue_lab": {
        "structure": "stack",
        "max_size": 10,
        "initial_values": [10, 20, 30],
    },
    "math_slider": {
        "problem_type": "percentage",
        "base_value": 1000,
        "percentage": 20,
    },
}


def load_lesson(lesson_id):
    filepath = os.path.join(PKG_DIR, f"{lesson_id}.json")
    with open(filepath) as f:
        return json.load(f)


def save_lesson(lesson_id, package):
    filepath = os.path.join(PKG_DIR, f"{lesson_id}.json")
    with open(filepath, "w") as f:
        json.dump(package, f, indent=2)


def derive_assessment_ref(lesson_id, activity_id):
    """Derive a resolved assessment reference."""
    return f"{lesson_id}.{activity_id}.assess"


def fix_package(package):
    """Apply root-cause fixes to a single package."""
    changed = False
    lesson_id = package.get("lesson_id", "")
    
    # Derive a domain hint from lesson_id for default programs
    domain_hint = ""
    for key in DEFAULT_PROGRAMS:
        if key in lesson_id:
            domain_hint = key
            break
    
    for act in package.get("activities", []):
        widget_id = act.get("widget_id", "")
        params = act.get("parameters", {})
        
        # Fix 1: numerical_entry scored activities need assessment_ref
        if widget_id == "numerical_entry" and act.get("scored") and not act.get("assessment_ref"):
            act["assessment_ref"] = derive_assessment_ref(lesson_id, act.get("id", ""))
            changed = True
        
        # Fix 2: code_sandbox scored activities need assessment_ref
        if widget_id == "code_sandbox" and act.get("scored") and not act.get("assessment_ref"):
            act["assessment_ref"] = derive_assessment_ref(lesson_id, act.get("id", ""))
            changed = True
        
        # Fix 2b: Unscored code_sandbox/numerical_entry must NOT have assessment_ref
        if widget_id in ("numerical_entry", "code_sandbox") and not act.get("scored") and act.get("assessment_ref"):
            act["assessment_ref"] = None
            changed = True
        
        # Fix 3: execution_stepper empty programs
        if widget_id == "execution_stepper":
            program = params.get("program")
            if program is None or (isinstance(program, list) and len(program) == 0):
                params["program"] = DEFAULT_PROGRAMS.get(domain_hint, DEFAULT_PROGRAMS["variables"])
                changed = True
        
        # Fix 4: Widget-specific missing required parameters
        if widget_id in WIDGET_DEFAULTS:
            for key, default_val in WIDGET_DEFAULTS[widget_id].items():
                if key not in params or params[key] is None:
                    params[key] = default_val
                    changed = True
        
        # Fix 5: Empty completion conditions
        if not act.get("completion_condition"):
            act["completion_condition"] = "student_action_required"
            changed = True
        
        # Fix 6: Empty hints for discover/predict
        if act.get("intent") in ("discover", "predict") and not act.get("hints"):
            act["hints"] = ["Follow the simulation step by step to understand the concept."]
            changed = True
        
        # Fix 7: Empty misconception_ids -> empty list (ensure it exists)
        if "misconception_ids" not in act:
            act["misconception_ids"] = []
            changed = True
        
        # Fix 8: Empty personalization_metadata
        if not act.get("personalization_metadata"):
            act["personalization_metadata"] = {}
            changed = True
    
    # Fix 9: Lesson-level completion condition
    if not package.get("completion_condition"):
        package["completion_condition"] = "all_activities_complete"
        changed = True
    
    # Fix 10: Empty personalization_metadata at lesson level
    if not package.get("personalization_metadata"):
        package["personalization_metadata"] = {
            "canonical_skill": package.get("skill_id", ""),
            "objective_hint": package.get("title", ""),
            "repair_suitable": False,
            "transfer_suitable": True,
            "independent_assessment_eligible": True,
        }
        changed = True
    
    return changed


def main():
    files = sorted([f for f in os.listdir(PKG_DIR) if f.endswith(".json")])
    fixed = 0
    total = len(files)
    
    for f in files:
        filepath = os.path.join(PKG_DIR, f)
        with open(filepath) as fh:
            package = json.load(fh)
        
        if fix_package(package):
            save_lesson(package.get("lesson_id", f.replace(".json", "")), package)
            fixed += 1
    
    print(f"Fixed {fixed} of {total} packages")


if __name__ == "__main__":
    main()