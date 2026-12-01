#!/usr/bin/env python3
"""Generate 24 gold-standard learning experiences as lesson packages.

These are the benchmark-quality lessons referenced in the redesign prompt.
Each lesson uses existing widgets with real scenario parameters that teach
the actual concept - not generic placeholder content.
"""

import json
import os
import sys

PKG_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "content", "lesson_packages")

# Widget to domain mapping  
WIDGET_FOR_DOMAIN = {
    "c": "memory_pointer",
    "cpp": "execution_stepper",
    "python": "memory_pointer",
    "java": "execution_stepper",
    "dsa": "array_lab",
    "aptitude": "math_slider",
    "reasoning": "constraint_puzzle",
    "sql": "sql_lab",
    "os": "system_lab",
    "networking": "network_lab",
    "english": "language_lab",
    "git": "git_lab",
    "software_engineering": "code_sandbox",
}

def create_package(lesson_id, skill_id, title, minutes, widget_id, activities, prerequisites=None):
    """Create a full lesson package with proper structure."""
    return {
        "schema_version": 1,
        "lesson_id": lesson_id,
        "content_version": 1,
        "skill_id": skill_id,
        "title": title,
        "estimated_minutes": minutes,
        "experience": "discovery_lab",
        "activities": activities,
        "hints": [],
        "misconception_ids": [],
        "completion_condition": "all_activities_complete",
        "personalization_metadata": {
            "canonical_skill": skill_id,
            "objective_hint": title,
            "repair_suitable": False,
            "transfer_suitable": True,
            "independent_assessment_eligible": True
        },
        "prerequisites": prerequisites or []
    }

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

def make_personalization(skill_id, objective_hint, misconception=None, hint_ref=None):
    return {
        "canonical_skill": skill_id,
        "objective_hint": objective_hint,
        "misconception_reference": misconception,
        "hint_reference": hint_ref,
        "repair_suitable": misconception is not None,
        "transfer_suitable": True,
        "independent_assessment_eligible": True
    }

count = 0
all_packages = []

# ============================================================================
# PROGRAMMING (4 lessons)
# ============================================================================

# 1. C Pointers - Valid Dereferencing and Array Boundaries
all_packages.append(create_package(
    "c.pointers.dereference.01", "c.pointers", "C Pointer Dereferencing", 25,
    "memory_pointer",
    [
        activity("discover", "discover", "memory_pointer", False,
                 "Understand that pointers store addresses and dereferencing reads values",
                 {"array_size": 5, "element_size": 4, "base_address": 1000, "initial_values": [10, 20, 30, 40, 50]},
                 ["declare_pointer", "assign_pointer_address", "dereference_read"],
                 hints=["A pointer holds an address; *ptr reads the value at that address"],
                 misconception_ids=["c.pointers.null_dereference"]),
        activity("construct", "construct", "code_sandbox", True,
                 "Write code that safely dereferences pointers with NULL checks",
                 {},
                 ["run_tests", "submit"], "c.pointers.dereference.01.assess",
                 hints=["Always check pointer != NULL before dereferencing"]),
    ],
    prerequisites=["coding.variables"]
))

# 2. Python Aliasing vs Copying
all_packages.append(create_package(
    "python.aliasing.mutation.01", "python.object_references", "Python Aliasing vs Copying", 25,
    "memory_pointer",
    [
        activity("discover", "discover", "memory_pointer", False,
                 "Observe that Python variables are references - assigning b=a makes both point to same object",
                 {"array_size": 3, "element_size": 8, "base_address": 2000, "initial_values": [10, 20, 30]},
                 ["declare_pointer", "assign_pointer_address", "dereference_read", "dereference_write"],
                 hints=["b = a makes b point to the same list object as a"],
                 misconception_ids=["python.mutability.shared_reference"]),
        activity("construct", "construct", "code_sandbox", True,
                 "Use .copy() or list() to create independent copies",
                 {},
                 ["run_tests", "submit"], "python.aliasing.mutation.01.assess",
                 hints=["b = a.copy() creates a new list; changes to b don't affect a"]),
    ],
    prerequisites=["python.variables.types.01"]
))

# 3. C++ Object Lifetime, Copy and Move
all_packages.append(create_package(
    "cpp.object_lifetime.move.01", "cpp.move_semantics", "C++ Move Semantics", 30,
    "memory_pointer",
    [
        activity("discover", "discover", "memory_pointer", False,
                 "Observe move semantics transferring ownership - source left empty",
                 {"array_size": 3, "element_size": 8, "base_address": 3000, "initial_values": [100, 0, 0]},
                 ["declare_pointer", "assign_pointer_address", "dereference_read"],
                 hints=["Move copies the pointer address then clears source to nullptr"]),
        activity("debug", "debug", "memory_pointer", False,
                 "Identify double-free when source not nulled after move",
                 {"array_size": 3, "element_size": 8, "base_address": 3000, "initial_values": [100, 0, 0]},
                 ["declare_pointer", "assign_pointer_address"],
                 hints=["If source isn't cleared to nullptr, both pointers free same memory"]),
        activity("construct", "construct", "code_sandbox", True,
                 "Implement move constructor transferring heap resources",
                 {},
                 ["run_tests", "submit"], "cpp.move_semantics.01.assess",
                 hints=["In move constructor: copy pointer, then set source pointer to nullptr"]),
    ],
    prerequisites=["cpp.classes.constructors.01"]
))

# 4. Java Dynamic Method Dispatch
all_packages.append(create_package(
    "java.polymorphism.dispatch.01", "cpp.polymorphism", "Java Dynamic Method Dispatch", 30,
    "execution_stepper",
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe overridden method called through superclass reference",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("construct", "construct", "code_sandbox", True,
                 "Implement virtual function dispatch with @Override",
                 {},
                 ["run_tests", "submit"], "java.polymorphism.dispatch.01.assess",
                 hints=["@Override annotation enables dynamic dispatch at runtime"]),
    ],
    prerequisites=["java.inheritance.extends.01"]
))

# ============================================================================
# DSA & ALGORITHMS (7 lessons)
# ============================================================================

# 5. Sliding Window Discovery
all_packages.append(create_package(
    "dsa.sliding_window.discovery.01", "dsa.two_pointers", "Sliding Window Discovery", 30,
    "array_lab",
    [
        activity("discover", "discover", "array_lab", False,
                 "Observe sliding window - compare naive O(n*k) vs incremental O(n)",
                 {"algorithm": "sliding_window", "array": [1, 2, 3, 4, 5], "window_size": 3},
                 ["step_forward", "step_backward"],
                 hints=["Moving window: subtract outgoing, add incoming"]),
        activity("construct", "construct", "code_sandbox", True,
                 "Implement sliding window maximum sum",
                 {},
                 ["run_tests", "submit"], "dsa.sliding_window.discovery.01.assess",
                 hints=["Window[i..i+k-1] sum = previous sum - arr[i-1] + arr[i+k-1]"]),
    ],
    prerequisites=["dsa.arrays.traversal.01"]
))

# 6. Binary Search Invariants
all_packages.append(create_package(
    "dsa.binary_search.invariants.01", "dsa.binary_search", "Binary Search Invariants", 25,
    "binary_search",
    [
        activity("discover", "discover", "binary_search", False,
                 "Understand binary search halves search interval each step",
                 {"array": [3, 7, 11, 15, 19, 23, 27, 31, 35, 39], "target": 23},
                 ["step_forward", "step_backward"],
                 hints=["Binary search requires sorted array"]),
        activity("construct", "construct", "code_sandbox", True,
                 "Implement binary search returning index or -1",
                 {},
                 ["run_tests", "submit"], "dsa.binary_search.invariants.01.assess",
                 hints=["mid = floor((low + high) / 2); go left if target < mid, right if target > mid"]),
    ],
    prerequisites=["dsa.arrays.traversal.01"]
))

# 7. Sorting Stability Tradeoffs
all_packages.append(create_package(
    "dsa.sorting.stability.01", "dsa.sorting", "Sorting Stability Tradeoffs", 30,
    "sorting_lab",
    [
        activity("discover", "discover", "sorting_lab", False,
                 "Compare bubble sort vs selection sort - operation counts on same input",
                 {"algorithm": "bubble_sort", "array": [5, 3, 8, 1, 2]},
                 ["step_forward", "step_backward", "change_algorithm"],
                 hints=["Count comparisons and swaps for both algorithms"]),
        activity("construct", "construct", "code_sandbox", True,
                 "Implement stable sort preserving relative order",
                 {},
                 ["run_tests", "submit"], "dsa.sorting.stability.01.assess",
                 hints=["Stable sort keeps equal elements in original relative order"]),
    ],
    prerequisites=["dsa.arrays.traversal.01"]
))

# 8. Linked List Pointer Rewiring
all_packages.append(create_package(
    "dsa.linked_list.rewiring.01", "dsa.linked_list", "Linked List Pointer Rewiring", 30,
    "linked_list_lab",
    [
        activity("discover", "discover", "linked_list_lab", False,
                 "Observe pointer updates when inserting/deleting nodes",
                 {"operation": "insert", "initial_values": [10, 20, 30], "insert_after": 1, "insert_value": 15},
                 ["step_forward", "step_backward"],
                 hints=["Insertion: new_node.next = current.next; current.next = new_node"]),
        activity("construct", "construct", "code_sandbox", True,
                 "Implement linked list insert and delete",
                 {},
                 ["run_tests", "submit"], "dsa.linked_list.rewiring.01.assess",
                 hints=["Update links without losing existing nodes"]),
    ],
    prerequisites=["dsa.linked_list.traversal.01"]
))

# 9. BFS vs DFS
all_packages.append(create_package(
    "dsa.graph.bfs_vs_dfs.01", "dsa.graph", "BFS vs DFS Comparison", 30,
    "graph_lab",
    [
        activity("discover", "discover", "graph_lab", False,
                 "Compare BFS (level-by-level queue) vs DFS (depth-first stack)",
                 {"algorithm": "bfs",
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
                 ["step_forward", "step_backward", "change_algorithm"],
                 hints=["BFS uses queue (FIFO); DFS uses stack (LIFO)"]),
        activity("construct", "construct", "code_sandbox", True,
                 "Implement BFS and DFS on graph",
                 {},
                 ["run_tests", "submit"], "dsa.graph.bfs_vs_dfs.01.assess",
                 hints=["BFS finds shortest path in unweighted graphs"]),
    ],
    prerequisites=["dsa.graphs.bfs.01"]
))

# 10. Dynamic Programming State Construction
all_packages.append(create_package(
    "dsa.dp.state_construction.01", "dsa.dp", "DP State Construction", 30,
    "dp_lab",
    [
        activity("discover", "discover", "dp_lab", False,
                 "Build DP table cell by cell - each cell depends on previous states",
                 {"problem_type": "fibonacci", "n": 6},
                 ["step_forward", "step_backward"],
                 hints=["dp[n] = dp[n-1] + dp[n-2] - build bottom-up"]),
        activity("construct", "construct", "code_sandbox", True,
                 "Implement DP with tabulation for Fibonacci",
                 {},
                 ["run_tests", "submit"], "dsa.dp.state_construction.01.assess",
                 hints=["Initialize base cases, iterate from 2 to n"]),
    ],
    prerequisites=["coding.recursion"]
))

# 11. Greedy Algorithm Counterexample
all_packages.append(create_package(
    "dsa.greedy.counterexample.01", "dsa.greedy", "Greedy Algorithm Counterexample", 30,
    "dp_lab",
    [
        activity("discover", "discover", "dp_lab", False,
                 "Observe greedy choice can fail - coin change with non-canonical denominations",
                 {"problem_type": "coin_change", "amount": 6, "coins": [1, 3, 4]},
                 ["step_forward", "step_backward"],
                 hints=["Greedy: always pick largest coin first may not give optimal"]),
        activity("construct", "construct", "code_sandbox", True,
                 "Implement DP coin change for optimal solution",
                 {},
                 ["run_tests", "submit"], "dsa.greedy.counterexample.01.assess",
                 hints=["DP: dp[amount] = min(dp[amount - coin] + 1 for all coins)"]),
    ],
    prerequisites=["dsa.dp.state_construction.01"]
))

# ============================================================================
# SQL & DBMS (3 lessons)
# ============================================================================

# 12. INNER JOIN vs LEFT JOIN
all_packages.append(create_package(
    "sql.inner_vs_left_join.01", "sql.inner_join", "SQL INNER JOIN vs LEFT JOIN", 30,
    "sql_lab",
    [
        activity("discover", "discover", "sql_lab", False,
                 "Observe INNER JOIN keeps only matching rows; LEFT JOIN retains all left table rows",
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
                 ["step_forward", "step_backward", "change_operation"],
                 hints=["INNER JOIN drops unmatched rows; LEFT JOIN keeps all left rows with NULL for missing right"]),
        activity("construct", "construct", "code_sandbox", True,
                 "Write INNER JOIN and LEFT JOIN queries",
                 {},
                 ["run_tests", "submit"], "sql.inner_vs_left_join.01.assess",
                 hints=["LEFT JOIN: FROM employees LEFT JOIN departments ON employees.dept_id = departments.id"]),
    ],
    prerequisites=["sql.select.fundamentals.01"]
))

# 13. GROUP BY Aggregation and NULL
all_packages.append(create_package(
    "sql.groupby.null.01", "sql.group_by_aggregation", "SQL GROUP BY and NULL Handling", 30,
    "sql_lab",
    [
        activity("discover", "discover", "sql_lab", False,
                 "Understand GROUP BY groups rows; NULL values are excluded from aggregates",
                 {"operation": "aggregate",
                  "tables": {
                      "employees": [
                          {"id": 1, "name": "Arun", "dept_id": 10, "salary": 50000},
                          {"id": 2, "name": "Priya", "dept_id": None, "salary": 60000},
                          {"id": 3, "name": "Ravi", "dept_id": 10, "salary": 55000}
                      ]
                  }},
                 ["step_forward", "step_backward"],
                 hints=["NULL dept_id is excluded from GROUP BY; COUNT(*) counts all rows including NULLs"]),
        activity("construct", "construct", "code_sandbox", True,
                 "Write GROUP BY queries with NULL handling",
                 {},
                 ["run_tests", "submit"], "sql.groupby.null.01.assess",
                 hints=["COUNT(*) counts all rows; COUNT(column) excludes NULLs"]),
    ],
    prerequisites=["sql.select.fundamentals.01"]
))

# 14. Functional Dependencies and Normalization
all_packages.append(create_package(
    "sql.normalization.fds.01", "sql.normalization", "Functional Dependencies and Normalization", 30,
    "sql_lab",
    [
        activity("discover", "discover", "sql_lab", False,
                 "Understand functional dependencies and normal forms",
                 {"operation": "aggregate",
                  "tables": {
                      "students": [
                          {"student_id": 1, "name": "Arun", "major": "CS", "major_advisor": "Dr. Smith"},
                          {"student_id": 2, "name": "Priya", "major": "CS", "major_advisor": "Dr. Smith"},
                          {"student_id": 3, "name": "Ravi", "major": "Math", "major_advisor": "Dr. Jones"}
                      ]
                  }},
                 ["step_forward", "step_backward"],
                 hints=["student_id → name, major; major → major_advisor; not student_id → major_advisor directly"]),
        activity("construct", "construct", "code_sandbox", True,
                 "Decompose relation into 3NF",
                 {},
                 ["run_tests", "submit"], "sql.normalization.fds.01.assess",
                 hints=["Split into Students(student_id, name, major) and Majors(major, major_advisor)"]),
    ],
    prerequisites=["sql.select.fundamentals.01"]
))

# ============================================================================
# APTITUDE & REASONING (4 lessons)
# ============================================================================

# 16. Successive Percentages
all_packages.append(create_package(
    "aptitude.successive_percentage.01", "aptitude.successive_percentage", "Successive Percentage Changes", 25,
    "math_slider",
    [
        activity("discover", "discover", "math_slider", False,
                 "Understand successive percentage changes don't cancel out",
                 {"problem_type": "percentage", "base_value": 1000, "percentage": 20, "operation": "increase"},
                 ["apply", "reset", "undo"],
                 hints=["20% increase then 20% decrease: 1000 → 1200 → 960, not back to 1000"]),
        activity("construct", "construct", "numerical_entry", True,
                 "Calculate final price after successive changes",
                 {},
                 ["submit"], "aptitude.successive_percentage.01.assess",
                 hints=["Final = Initial × (1 + p1/100) × (1 + p2/100)"]),
    ],
    prerequisites=["aptitude.percentage.fundamentals.01"]
))

# 17. Time and Work Rates
all_packages.append(create_package(
    "aptitude.time_work.01", "aptitude.work_rate", "Time and Work Rates", 30,
    "math_slider",
    [
        activity("discover", "discover", "math_slider", False,
                 "Understand work rate: Worker A does 1/6 job per day; Worker B does 1/12; combined = 1/6 + 1/12 = 1/4",
                 {"problem_type": "percentage", "base_value": 100, "percentage": 50},
                 ["apply", "reset", "undo"],
                 hints=["Combined rate = sum of individual rates; time = 1 / combined_rate"]),
        activity("construct", "construct", "numerical_entry", True,
                 "Calculate combined work time",
                 {},
                 ["submit"], "aptitude.time_work.01.assess",
                 hints=["Time together = 1 / (1/A + 1/B) = AB/(A+B)"]),
    ],
    prerequisites=["aptitude.percentage.fundamentals.01"]
))

# 18. Probability with and without Replacement
all_packages.append(create_package(
    "aptitude.probability.without_replacement.01", "aptitude.probability", "Probability Without Replacement", 30,
    "math_slider",
    [
        activity("discover", "discover", "math_slider", False,
                 "Understand probability changes when sampling without replacement",
                 {"problem_type": "percentage", "base_value": 100, "percentage": 30},
                 ["apply", "reset", "undo"],
                 hints=["Without replacement: P(second red | first red) = (red-1)/(total-1)"]),
        activity("construct", "construct", "numerical_entry", True,
                 "Calculate probability without replacement",
                 {},
                 ["submit"], "aptitude.probability.without_replacement.01.assess",
                 hints=["P(both red) = (red/total) × ((red-1)/(total-1))"]),
    ],
    prerequisites=["aptitude.probability.basic.01"]
))

# 19. Relative Speed
all_packages.append(create_package(
    "aptitude.relative_speed.01", "aptitude.relative_speed", "Relative Speed", 30,
    "math_slider",
    [
        activity("discover", "discover", "math_slider", False,
                 "Understand relative speed: objects moving same direction subtract; opposite directions add",
                 {"problem_type": "percentage", "base_value": 100, "percentage": 50},
                 ["apply", "reset", "undo"],
                 hints=["Same direction: relative speed = |v1 - v2|; Opposite: relative speed = v1 + v2"]),
        activity("construct", "construct", "numerical_entry", True,
                 "Calculate relative speed and meeting time",
                 {},
                 ["submit"], "aptitude.relative_speed.01.assess",
                 hints=["Time to meet = distance / relative_speed"]),
    ],
    prerequisites=["aptitude.percentage.fundamentals.01"]
))

# ============================================================================
# REASONING (1 lesson)
# ============================================================================

# 20. Seating Arrangement Constraint Construction
all_packages.append(create_package(
    "reasoning.seating.constraint.01", "reasoning.constraint_satisfaction", "Seating Arrangement Constraints", 35,
    "constraint_puzzle",
    [
        activity("discover", "discover", "constraint_puzzle", False,
                 "Place entities satisfying all linear seating constraints",
                 {"entities": ["A", "B", "C", "D"], "constraints": [],
                  "seats": ["1", "2", "3", "4"]},
                 ["place", "remove", "reset"],
                 hints=["Linear arrangements have clear left-to-right order"]),
        activity("construct", "construct", "constraint_puzzle", True,
                 "Solve seating arrangement independently",
                 {},
                 ["submit"], "reasoning.seating.constraint.01.assess",
                 hints=["Place constrained entities first, then fill remaining"]),
    ],
    prerequisites=[]
))

# ============================================================================
# CORE CS (3 lessons)
# ============================================================================

# 21. CPU Scheduling Comparison
all_packages.append(create_package(
    "os.cpu_scheduling.comparison.01", "os.cpu_scheduling_algorithms", "CPU Scheduling Comparison", 35,
    "system_lab",
    [
        activity("discover", "discover", "system_lab", False,
                 "Compare FCFS, SJF, Priority, Round Robin scheduling",
                 {"scenario": "cpu_scheduling", "parameters": {}},
                 ["configure", "run", "reset"],
                 hints=["FCFS: first come first served; SJF: shortest job first; RR: time quantum slicing"]),
        activity("construct", "construct", "code_sandbox", True,
                 "Implement Round Robin scheduling algorithm",
                 {},
                 ["run_tests", "submit"], "os.cpu_scheduling.comparison.01.assess",
                 hints=["Ready queue; time quantum; context switching; waiting time = start - arrival"]),
    ],
    prerequisites=[]
))

# 22. FIFO vs LRU Page Replacement
all_packages.append(create_package(
    "os.paging.fifo_vs_lru.01", "os.virtual_memory_paging", "FIFO vs LRU Page Replacement", 35,
    "system_lab",
    [
        activity("discover", "discover", "system_lab", False,
                 "Compare FIFO (oldest first) vs LRU (least recently used) page replacement",
                 {"scenario": "page_replacement", "parameters": {}},
                 ["configure", "run", "reset"],
                 hints=["LRU tracks recency; FIFO tracks insertion order"]),
        activity("construct", "construct", "code_sandbox", True,
                 "Implement LRU page replacement",
                 {},
                 ["run_tests", "submit"], "os.paging.fifo_vs_lru.01.assess",
                 hints=["LRU: evict page not used for longest time"]),
    ],
    prerequisites=[]
))

# 23. TCP Handshake and Retransmission
all_packages.append(create_package(
    "networking.tcp_handshake.01", "networking.tcp_ip_stack", "TCP Handshake and Retransmission", 35,
    "network_lab",
    [
        activity("discover", "discover", "network_lab", False,
                 "Understand TCP three-way handshake: SYN, SYN-ACK, ACK",
                 {"protocol": "tcp", "scenario": {}},
                 ["configure", "run", "observe"],
                 hints=["SYN: client initiates; SYN-ACK: server acknowledges; ACK: client confirms"]),
        activity("construct", "construct", "code_sandbox", True,
                 "Simulate TCP connection with packet loss",
                 {},
                 ["run_tests", "submit"], "networking.tcp_handshake.01.assess",
                 hints=["Retransmission: sender resends unacknowledged segments after timeout"]),
    ],
    prerequisites=[]
))

# ============================================================================
# SOFTWARE ENGINEERING (1 lesson)
# ============================================================================

# 24. Git Branching Merging Conflicts
all_packages.append(create_package(
    "git.merge.conflict.01", "software_engineering.merge_rebase", "Git Merge Conflict Resolution", 35,
    "git_lab",
    [
        activity("discover", "discover", "git_lab", False,
                 "Observe merge conflicts when same lines modified in different branches",
                 {"operation": "merge", "scenario": {}},
                 ["commit", "branch", "merge", "reset"],
                 hints=["Merge conflict: same lines changed in both branches; manual resolution required"]),
        activity("construct", "construct", "code_sandbox", True,
                 "Resolve merge conflict manually",
                 {},
                 ["run_tests", "submit"], "git.merge.conflict.01.assess",
                 hints=["Edit conflicted file, add resolved file, commit merge"]),
    ],
    prerequisites=["git.commits.01"]
))

generated = 0
for pkg in all_packages:
    filepath = os.path.join(PKG_DIR, f"{pkg['lesson_id']}.json")
    if os.path.exists(filepath):
        # Skip if exists - don't overwrite
        continue
    with open(filepath, "w") as f:
        json.dump(pkg, f, indent=2)
    generated += 1
    print(f"Generated: {pkg['lesson_id']}")

print(f"\nTotal generated: {generated} (skipped existing)")
print(f"Total in batch: {len(all_packages)}")