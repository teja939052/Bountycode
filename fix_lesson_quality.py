#!/usr/bin/env python3
"""Complete activity-level completion conditions and fix empty programs."""

import json
import os

PKG_DIR = "backend/app/content/lesson_packages"

# Lessons that need completion conditions added to all activities
UPGRADED_LESSONS = [
    "cpp.move_semantics.01", "python.decorators.01", "c.dynamic_memory.malloc.01",
    "java.polymorphism.overriding.01", "dsa.arrays.two_pointers.02",
    "dsa.binary_search.fundamentals.02", "dsa.stack.fundamentals.02",
    "dsa.queue.fundamentals.02", "dsa.sorting.bubble.02", "dsa.linked_list.traversal.02",
    "dsa.hashing.map.02", "dsa.trees.bst.insert.02", "dsa.graphs.bfs.02",
    "recursion.factorial.02", "dp.fibonacci.02", "sql.select.fundamentals.02",
    "sql.join.inner.02", "sql.join.left.02", "sql.group_by.02",
    "aptitude.percentage.fundamentals.02", "aptitude.profit_loss.02",
    "aptitude.simple_interest.02", "reasoning.seating.circular.01",
    "reasoning.direction.02", "reasoning.blood_relations.02",
    "pseudocode.tracing.01", "pseudocode.off_by_one.01",
    "os.cpu_scheduling_round_robin.01", "os.page_replacement_lru.01",
    "networking.subnetting.01", "networking.dns.01",
    "english.sentence_correction.01", "git.merge_rebase.01",
    "software_engineering.tdd.01",
]

# Fixed programs for lessons with empty programs
FIXED_PROGRAMS = {
    "java.polymorphism.overriding.01": {
        "discover": {
            "program": [
                {"op": "assign", "variable": "shape", "expression": {"kind": "literal", "value": 1}},
                {"op": "print", "expression": {"kind": "variable", "name": "shape"}},
                {"op": "assign", "variable": "result", "expression": {"kind": "binary_op", "left": {"kind": "variable", "name": "shape"}, "operator": "*", "right": {"kind": "literal", "value": 2}}},
                {"op": "print", "expression": {"kind": "variable", "name": "result"}}
            ]
        }
    },
    "pseudocode.tracing.01": {
        "discover": {
            "program": [
                {"op": "assign", "variable": "x", "expression": {"kind": "literal", "value": 5}},
                {"op": "assign", "variable": "y", "expression": {"kind": "literal", "value": 10}},
                {"op": "assign", "variable": "sum", "expression": {"kind": "binary_op", "left": {"kind": "variable", "name": "x"}, "operator": "+", "right": {"kind": "variable", "name": "y"}}},
                {"op": "print", "expression": {"kind": "variable", "name": "sum"}}
            ]
        }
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

fixed_count = 0
for lesson_id in UPGRADED_LESSONS:
    package = load_lesson(lesson_id)
    changed = False
    
    for act in package.get("activities", []):
        # Add completion condition if missing
        if not act.get("completion_condition"):
            act["completion_condition"] = "student_action_required"
            changed = True
        
        # Fix empty programs
        if lesson_id in FIXED_PROGRAMS and act["id"] in FIXED_PROGRAMS[lesson_id]:
            fix = FIXED_PROGRAMS[lesson_id][act["id"]]
            if "program" in fix:
                act["parameters"]["program"] = fix["program"]
                changed = True
    
    if changed:
        save_lesson(lesson_id, package)
        fixed_count += 1
        print(f"Fixed: {lesson_id}")

print(f"\nTotal lessons fixed: {fixed_count}")
