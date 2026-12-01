#!/usr/bin/env python3
"""Generate remaining lesson packages (C, aptitude, reasoning, pseudocode, SQL, OS, networks, English, Git/SE, DSA)."""

import json
import os

PKG_DIR = "backend/app/content/lesson_packages"
os.makedirs(PKG_DIR, exist_ok=True)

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

# ============================================================
# C LESSONS (15)
# ============================================================

c_lessons = [
    # Dynamic memory
    ("c.dynamic_memory.malloc.01", "c.dynamic_memory", "C Dynamic Memory — malloc and free", 20,
     [
        activity("discover", "discover", "memory_pointer", False,
                 "Observe heap allocation with malloc",
                 {"array_size": 5, "element_size": 4, "base_address": 9000, "initial_values": [0, 0, 0, 0, 0]},
                 ["declare_pointer", "assign_pointer", "dereference_write"]),
        activity("debug", "debug", "memory_pointer", False,
                 "Identify memory leak from missing free",
                 {"array_size": 5, "element_size": 4, "base_address": 9000, "initial_values": [0, 0, 0, 0, 0]},
                 ["declare_pointer", "assign_pointer"], misconception_ids=["c.memory.leak"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Use malloc and free correctly", {},
                 ["run_tests", "submit"], "c.dynamic_memory.malloc.01.assess"),
     ],
     make_personalization("c.dynamic_memory", "heap allocation"),
     ["c.pointers.dereference.02"]),

    ("c.dynamic_memory.calloc.01", "c.dynamic_memory", "C calloc — Zero-initialized Allocation", 15,
     [
        activity("discover", "discover", "memory_pointer", False,
                 "Observe calloc initializing memory to zero",
                 {"array_size": 5, "element_size": 4, "base_address": 10000, "initial_values": [0, 0, 0, 0, 0]},
                 ["declare_pointer", "assign_pointer", "dereference_read"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Use calloc for zero-initialized arrays", {},
                 ["run_tests", "submit"], "c.dynamic_memory.calloc.01.assess"),
     ],
     make_personalization("c.dynamic_memory", "calloc vs malloc"),
     ["c.dynamic_memory.malloc.01"]),

    # C strings
    ("c.strings.null_terminator.01", "c.strings_c", "C Strings — Null Terminator", 15,
     [
        activity("discover", "discover", "memory_pointer", False,
                 "Observe string stored as null-terminated char array",
                 {"array_size": 6, "element_size": 1, "base_address": 11000, "initial_values": [72, 101, 108, 108, 111, 0]},
                 ["declare_pointer", "dereference_read"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Manipulate null-terminated strings", {},
                 ["run_tests", "submit"], "c.strings.null_terminator.01.assess"),
     ],
     make_personalization("c.strings_c", "null termination"),
     ["c.pointers.arithmetic.01"]),

    ("c.strings.string_functions.01", "c.strings_c", "C String Functions — strcpy, strlen, strcmp", 20,
     [
        activity("discover", "discover", "memory_pointer", False,
                 "Observe string copy and comparison operations",
                 {"array_size": 10, "element_size": 1, "base_address": 12000, "initial_values": [72, 101, 108, 108, 111, 0, 0, 0, 0, 0]},
                 ["declare_pointer", "assign_pointer", "dereference_read", "dereference_write"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Use strcpy, strlen, strcmp correctly", {},
                 ["run_tests", "submit"], "c.strings.string_functions.01.assess"),
     ],
     make_personalization("c.strings_c", "standard string functions"),
     ["c.strings.null_terminator.01"]),

    # C structs
    ("c.structs.definition.01", "c.structs", "C Structs — Composite Data Types", 20,
     [
        activity("discover", "discover", "memory_pointer", False,
                 "Observe struct memory layout with multiple fields",
                 {"array_size": 4, "element_size": 4, "base_address": 13000, "initial_values": [1, 2, 3, 4]},
                 ["declare_pointer", "assign_pointer", "dereference_read"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Define and use struct types", {},
                 ["run_tests", "submit"], "c.structs.definition.01.assess"),
     ],
     make_personalization("c.structs", "composite types"),
     ["c.pointers.dereference.02"]),

    ("c.structs.pointers.01", "c.structs", "C Struct Pointers — Arrow Operator", 20,
     [
        activity("discover", "discover", "memory_pointer", False,
                 "Observe struct field access through pointer",
                 {"array_size": 3, "element_size": 8, "base_address": 14000, "initial_values": [10, 20, 30]},
                 ["declare_pointer", "assign_pointer", "dereference_read"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Use -> operator for struct pointer access", {},
                 ["run_tests", "submit"], "c.structs.pointers.01.assess"),
     ],
     make_personalization("c.structs", "struct pointer access"),
     ["c.structs.definition.01"]),

    # C arrays
    ("c.arrays.bounds.01", "c.arrays_c", "C Arrays — Bounds and Indexing", 15,
     [
        activity("discover", "discover", "array_lab", False,
                 "Observe array index bounds",
                 {"algorithm": "traverse", "array": [1, 2, 3, 4, 5]},
                 ["step_forward", "step_backward"]),
        activity("debug", "debug", "array_lab", False,
                 "Identify out-of-bounds access",
                 {"algorithm": "traverse", "array": [1, 2, 3]},
                 ["step_forward", "step_backward"], misconception_ids=["c.arrays.out_of_bounds"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Declare and index C arrays safely", {},
                 ["run_tests", "submit"], "c.arrays.bounds.01.assess"),
     ],
     make_personalization("c.arrays_c", "array bounds"),
     ["coding.arrays"]),

    ("c.arrays.multidimensional.01", "c.arrays_c", "C 2D Arrays — Row-Major Layout", 20,
     [
        activity("discover", "discover", "array_lab", False,
                 "Observe 2D array stored contiguously in row-major order",
                 {"algorithm": "traverse", "array": [1, 2, 3, 4, 5, 6]},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Access elements in 2D C arrays", {},
                 ["run_tests", "submit"], "c.arrays.multidimensional.01.assess"),
     ],
     make_personalization("c.arrays_c", "multi-dimensional arrays"),
     ["c.arrays.bounds.01"]),

    # C functions
    ("c.functions.pass_by_value.01", "coding.functions", "C Functions — Pass by Value", 15,
     [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe function arguments copied by value",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Write functions with value parameters", {},
                 ["run_tests", "submit"], "c.functions.pass_by_value.01.assess"),
     ],
     make_personalization("coding.functions", "pass by value"),
     ["coding.functions"]),

    ("c.functions.pass_by_pointer.01", "coding.functions", "C Functions — Pass by Pointer", 20,
     [
        activity("discover", "discover", "memory_pointer", False,
                 "Observe pointer argument modifying caller variable",
                 {"array_size": 3, "element_size": 4, "base_address": 15000, "initial_values": [10, 20, 30]},
                 ["declare_pointer", "assign_pointer", "dereference_write"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Use pointer parameters to modify caller data", {},
                 ["run_tests", "submit"], "c.functions.pass_by_pointer.01.assess"),
     ],
     make_personalization("coding.functions", "pass by pointer"),
     ["c.functions.pass_by_value.01"]),

    # C preprocessor
    ("c.preprocessor.defines.01", "c.preprocessor", "C Preprocessor — #define Macros", 15,
     [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe macro substitution before compilation",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Use #define for constants and macros", {},
                 ["run_tests", "submit"], "c.preprocessor.defines.01.assess"),
     ],
     make_personalization("c.preprocessor", "macro substitution"),
     ["coding.variables"]),

    ("c.preprocessor.conditionals.01", "c.preprocessor", "C Preprocessor — #ifdef Conditionals", 15,
     [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe conditional compilation with #ifdef",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Use #ifdef for platform-specific code", {},
                 ["run_tests", "submit"], "c.preprocessor.conditionals.01.assess"),
     ],
     make_personalization("c.preprocessor", "conditional compilation"),
     ["c.preprocessor.defines.01"]),

    # Undefined behavior
    ("c.undefined_behavior.overflow.01", "coding.error_handling", "C Undefined Behavior — Integer Overflow", 20,
     [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe signed integer overflow behavior",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("debug", "debug", "execution_stepper", False,
                 "Identify overflow producing unexpected results",
                 {"program": []},
                 ["step_forward", "step_backward"], misconception_ids=["c.overflow.signed_undefined"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Detect and prevent integer overflow", {},
                 ["run_tests", "submit"], "c.undefined_behavior.overflow.01.assess"),
     ],
     make_personalization("coding.error_handling", "undefined behavior"),
     ["coding.variables"]),
]

for lesson_id, skill_id, title, minutes, activities, pers, prereqs in c_lessons:
    write_lesson(lesson_id, 1, skill_id, title, minutes, "discovery_lab",
                 activities, personalization_metadata=pers, prerequisites=prereqs)
    count += 1

print(f"C lessons created: {len(c_lessons)} (total: {count})")

# ============================================================
# QUANTITATIVE APTITUDE LESSONS (30)
# ============================================================

aptitude_lessons = []

aptitude_topics = [
    ("aptitude.percentage.successive.01", "aptitude.successive_percentage", "Successive Percentage Changes", 20),
    ("aptitude.ratios.proportions.01", "aptitude.quantitative", "Ratios and Proportions", 15),
    ("aptitude.mixtures.alligation.01", "aptitude.mixtures_alligation", "Mixtures and Alligation", 20),
    ("aptitude.work_rate.01", "aptitude.work_rate", "Work-Rate Relationships", 20),
    ("aptitude.combined_work.01", "aptitude.combined_work", "Combined Work Problems", 20),
    ("aptitude.pipes_cisterns.01", "aptitude.pipes_cisterns", "Pipes and Cisterns", 20),
    ("aptitude.relative_speed.01", "aptitude.relative_speed", "Relative Speed", 20),
    ("aptitude.trains_boats.01", "aptitude.trains_boats_streams", "Trains, Boats and Streams", 20),
    ("aptitude.compound_interest.02", "aptitude.compound_interest", "Compound Interest", 20),
    ("aptitude.probability.basic.01", "aptitude.probability", "Basic Probability", 20),
    ("aptitude.permutations.01", "aptitude.permutations_combinations", "Permutations", 20),
    ("aptitude.combinations.01", "aptitude.permutations_combinations", "Combinations", 20),
    ("aptitude.geometry.mensuration.01", "aptitude.geometry_mensuration", "Geometry and Mensuration", 25),
    ("aptitude.data_interpretation.01", "aptitude.data_interpretation", "Data Interpretation", 25),
    ("aptitude.number_systems.01", "aptitude.number_systems", "Number Systems", 15),
    ("aptitude.divisibility.01", "aptitude.divisibility_rules", "Divisibility Rules", 15),
    ("aptitude.hcf_lcm.01", "aptitude.hcf_lcm", "HCF and LCM", 20),
    ("aptitude.fractions_decimals.01", "aptitude.fractions_decimals", "Fractions and Decimals", 15),
    ("aptitude.profit_loss.advanced.01", "aptitude.profit_loss", "Advanced Profit and Loss", 20),
    ("aptitude.discounts.01", "aptitude.marked_price_discounts", "Marked Price and Discounts", 20),
    ("aptitude.simple_interest.advanced.01", "aptitude.simple_interest", "Simple Interest Applications", 20),
    ("aptitude.clocks.02", "aptitude.clocks_calendars", "Clocks Problems", 20),
    ("aptitude.calendars.02", "aptitude.clocks_calendars", "Calendar Problems", 20),
    ("aptitude.algebra.01", "aptitude.algebra", "Algebraic Expressions", 20),
    ("aptitude.averages.weighted.01", "aptitude.quantitative", "Weighted Averages", 20),
]

for lesson_id, skill_id, title, minutes in aptitude_topics:
    write_lesson(lesson_id, 1, skill_id, title, minutes, "discovery_lab",
                 [
                    activity("discover", "discover", "math_slider", False,
                             f"Understand {title.lower()}",
                             {"problem_type": "percentage", "base_value": 100, "percentage": 10},
                             ["apply", "reset", "undo"]),
                    activity("predict", "predict", "math_slider", False,
                             f"Predict outcome of {title.lower()}",
                             {"problem_type": "percentage", "base_value": 200, "percentage": 15},
                             ["apply", "reset", "undo"]),
                    activity("assess", "construct", "numerical_entry", True,
                             f"Solve {title.lower()} problem independently", {},
                             ["submit"], f"{lesson_id}.assess"),
                 ],
                 personalization_metadata=make_personalization(skill_id, title.lower()))
    count += 1

print(f"Aptitude lessons created: {len(aptitude_topics)} (total: {count})")

# ============================================================
# LOGICAL REASONING LESSONS (25)
# ============================================================

reasoning_lessons = []

reasoning_topics = [
    ("reasoning.seating.linear.02", "reasoning.seating_arrangements", "Linear Seating Arrangements", 25),
    ("reasoning.seating.circular.01", "reasoning.seating_arrangements", "Circular Seating Arrangements", 25),
    ("reasoning.blood_relations.02", "reasoning.blood_relations", "Blood Relations — Family Trees", 20),
    ("reasoning.direction.02", "reasoning.direction_sense", "Direction Sense — Navigation", 20),
    ("reasoning.ordering.01", "reasoning.ordering_ranking", "Ordering and Ranking", 20),
    ("reasoning.syllogisms.02", "reasoning.syllogisms", "Syllogisms — Deductive Reasoning", 20),
    ("reasoning.coding_decoding.01", "reasoning.coding_decoding", "Coding-Decoding Patterns", 20),
    ("reasoning.series.01", "reasoning.series", "Number Series Recognition", 20),
    ("reasoning.analogies.01", "reasoning.analogies", "Verbal Analogies", 15),
    ("reasoning.data_sufficiency.01", "reasoning.data_sufficiency", "Data Sufficiency", 25),
    ("reasoning.constraint_satisfaction.01", "reasoning.constraint_satisfaction", "Constraint Satisfaction", 25),
    ("reasoning.clocks_calendars.01", "reasoning.clocks_calendars", "Clocks and Calendars", 20),
    ("reasoning.puzzles.01", "reasoning.puzzles", "Logical Puzzles", 25),
    ("reasoning.visual_reasoning.01", "reasoning.visual_reasoning", "Visual Reasoning", 20),
    ("reasoning.analytical.01", "reasoning.analytical_reasoning", "Analytical Reasoning", 25),
]

for lesson_id, skill_id, title, minutes in reasoning_topics:
    write_lesson(lesson_id, 1, skill_id, title, minutes, "discovery_lab",
                 [
                    activity("discover", "discover", "constraint_puzzle", False,
                             f"Understand {title.lower()}",
                             {"constraints": [], "entities": []},
                             ["place", "remove", "reset"]),
                    activity("construct", "construct", "constraint_puzzle", True,
                             f"Solve {title.lower()} independently", {},
                             ["submit"], f"{lesson_id}.assess"),
                 ],
                 personalization_metadata=make_personalization(skill_id, title.lower()))
    count += 1

print(f"Reasoning lessons created: {len(reasoning_topics)} (total: {count})")

# ============================================================
# PSEUDOCODE LESSONS (15)
# ============================================================

pseudocode_lessons = [
    ("pseudocode.tracing.01", "pseudocode.tracing", "Pseudocode Execution Tracing", 20),
    ("pseudocode.state_tracing.01", "pseudocode.state_tracing", "Variable State Tracing", 20),
    ("pseudocode.accumulators.01", "pseudocode.accumulator_patterns", "Accumulator Patterns", 15),
    ("pseudocode.counters.01", "pseudocode.counter_patterns", "Counter Patterns", 15),
    ("pseudocode.nested.01", "pseudocode.nested_iteration", "Nested Iteration", 20),
    ("pseudocode.conditionals.01", "pseudocode.conditional_execution", "Conditional Execution", 15),
    ("pseudocode.recursive.01", "pseudocode.recursive_execution", "Recursive Execution", 20),
    ("pseudocode.scope.01", "pseudocode.scope_parameter_behavior", "Scope and Parameter Behavior", 20),
    ("pseudocode.boundary.01", "pseudocode.boundary_termination", "Boundary and Termination Analysis", 20),
    ("pseudocode.off_by_one.01", "pseudocode.off_by_one_detection", "Off-by-One Detection", 15),
    ("pseudocode.invariants.01", "pseudocode.invariant_identification", "Invariant Identification", 20),
    ("pseudocode.dry_run.01", "pseudocode.dry_run_techniques", "Dry Run Techniques", 20),
    ("pseudocode.precedence.01", "pseudocode.operator_precedence", "Operator Precedence", 15),
    ("pseudocode.decomposition.01", "computational_thinking.problem_decomposition", "Problem Decomposition", 20),
    ("pseudocode.pattern_recognition.01", "computational_thinking.pattern_recognition", "Pattern Recognition", 20),
]

for lesson_id, skill_id, title, minutes in pseudocode_lessons:
    write_lesson(lesson_id, 1, skill_id, title, minutes, "discovery_lab",
                 [
                    activity("discover", "discover", "execution_stepper", False,
                             f"Trace {title.lower()}",
                             {"program": []},
                             ["step_forward", "step_backward"]),
                    activity("construct", "construct", "code_sandbox", True,
                             f"Apply {title.lower()}", {},
                             ["run_tests", "submit"], f"{lesson_id}.assess"),
                 ],
                 personalization_metadata=make_personalization(skill_id, title.lower()))
    count += 1

print(f"Pseudocode lessons created: {len(pseudocode_lessons)} (total: {count})")

# ============================================================
# SQL AND DBMS LESSONS (20)
# ============================================================

sql_lessons = [
    ("sql.where_filtering.02", "sql.where_filtering", "SQL WHERE — Filtering Rows", 15),
    ("sql.order_by.01", "sql.order_by_sorting", "SQL ORDER BY — Sorting Results", 15),
    ("sql.limit_pagination.01", "sql.limit_pagination", "SQL LIMIT and Pagination", 15),
    ("sql.having.01", "sql.having_filter", "SQL HAVING — Filtering Groups", 20),
    ("sql.self_join.01", "sql.self_join", "SQL Self JOIN", 20),
    ("sql.cross_join.01", "sql.cross_join", "SQL Cross JOIN", 15),
    ("sql.subqueries.02", "sql.subqueries", "SQL Subqueries", 20),
    ("sql.correlated_subqueries.01", "sql.correlated_subqueries", "SQL Correlated Subqueries", 20),
    ("sql.exists.01", "sql.exists_clause", "SQL EXISTS Clause", 20),
    ("sql.union.01", "sql.union_operations", "SQL UNION Operations", 20),
    ("sql.constraints.01", "sql.constraints", "SQL Constraints — Primary/Foreign Keys", 20),
    ("sql.normalization.02", "sql.normalization", "SQL Normalization — 1NF, 2NF, 3NF", 25),
    ("sql.acid.01", "sql.acid_transactions", "SQL ACID Transactions", 20),
    ("sql.indexes.02", "sql.indexes", "SQL Indexes — Performance", 20),
    ("sql.views.01", "sql.views", "SQL Views", 15),
    ("sql.stored_procedures.01", "sql.stored_procedures", "SQL Stored Procedures", 20),
    ("sql.database_design.01", "cs_fundamentals.database_design", "SQL Database Design", 25),
    ("sql.functional_dependencies.01", "cs_fundamentals.databases", "Functional Dependencies", 20),
    ("sql.isolation_levels.01", "cs_fundamentals.databases", "Transaction Isolation Levels", 20),
    ("sql.query_optimization.01", "cs_fundamentals.databases", "SQL Query Optimization", 25),
]

for lesson_id, skill_id, title, minutes in sql_lessons:
    write_lesson(lesson_id, 1, skill_id, title, minutes, "discovery_lab",
                 [
                    activity("discover", "discover", "sql_lab", False,
                             f"Understand {title.lower()}",
                             {"operation": "select",
                              "tables": {"employees": [{"id": 1, "name": "Arun", "salary": 50000}]}},
                             ["step_forward", "step_backward"]),
                    activity("construct", "construct", "code_sandbox", True,
                             f"Write {title.lower()} query", {},
                             ["run_tests", "submit"], f"{lesson_id}.assess"),
                 ],
                 personalization_metadata=make_personalization(skill_id, title.lower()))
    count += 1

print(f"SQL/DBMS lessons created: {len(sql_lessons)} (total: {count})")

# ============================================================
# OPERATING SYSTEMS LESSONS (15)
# ============================================================

os_lessons = [
    ("os.process_states.01", "os.process_management", "OS Process States and Lifecycle", 20),
    ("os.process_scheduling.01", "os.process_scheduling", "OS Process Scheduling Overview", 20),
    ("os.cpu_scheduling_fcfs.01", "os.cpu_scheduling_algorithms", "CPU Scheduling — FCFS", 20),
    ("os.cpu_scheduling_sjf.01", "os.cpu_scheduling_algorithms", "CPU Scheduling — SJF", 20),
    ("os.cpu_scheduling_priority.01", "os.cpu_scheduling_algorithms", "CPU Scheduling — Priority", 20),
    ("os.cpu_scheduling_round_robin.01", "os.cpu_scheduling_algorithms", "CPU Scheduling — Round Robin", 25),
    ("os.memory_management.01", "os.memory_management", "OS Memory Management", 20),
    ("os.virtual_memory_paging.01", "os.virtual_memory_paging", "Virtual Memory — Paging", 25),
    ("os.page_replacement_fifo.01", "os.virtual_memory_paging", "Page Replacement — FIFO", 20),
    ("os.page_replacement_lru.01", "os.virtual_memory_paging", "Page Replacement — LRU", 20),
    ("os.deadlocks.01", "os.deadlocks", "OS Deadlocks — Conditions and Prevention", 25),
    ("os.synchronization.01", "os.concurrency_synchronization", "OS Synchronization — Mutex and Semaphore", 25),
    ("os.ipc.01", "os.inter_process_communication", "Inter-Process Communication", 20),
    ("os.file_systems.01", "os.file_systems", "OS File Systems", 20),
    ("os.disk_scheduling.01", "os.disk_scheduling", "Disk Scheduling Algorithms", 20),
]

for lesson_id, skill_id, title, minutes in os_lessons:
    write_lesson(lesson_id, 1, skill_id, title, minutes, "discovery_lab",
                 [
                    activity("discover", "discover", "system_lab", False,
                             f"Simulate {title.lower()}",
                             {"scenario": "default", "parameters": {}},
                             ["configure", "run", "reset"]),
                    activity("assess", "construct", "code_sandbox", True,
                             f"Implement {title.lower()}", {},
                             ["run_tests", "submit"], f"{lesson_id}.assess"),
                 ],
                 personalization_metadata=make_personalization(skill_id, title.lower()))
    count += 1

print(f"OS lessons created: {len(os_lessons)} (total: {count})")

# ============================================================
# COMPUTER NETWORKS LESSONS (12)
# ============================================================

network_lessons = [
    ("networking.osi_model.01", "networking.osi_model", "OSI Model — Seven Layers", 20),
    ("networking.tcp_ip.01", "networking.tcp_ip_stack", "TCP/IP Stack — Four Layers", 20),
    ("networking.http_https.01", "networking.http_https", "HTTP and HTTPS — Web Protocol", 20),
    ("networking.dns.01", "networking.dns", "DNS — Domain Name System", 20),
    ("networking.ip_addressing.01", "networking.ip_addressing", "IP Addressing — IPv4 and IPv6", 20),
    ("networking.subnetting.01", "networking.subnetting", "Subnetting — Dividing Networks", 25),
    ("networking.routing.01", "networking.routing", "Routing — Path Selection", 20),
    ("networking.client_server.01", "internet.client_server", "Client-Server Architecture", 20),
    ("networking.ssl_tls.01", "networking.ssl_tls", "SSL/TLS — Secure Communication", 20),
    ("networking.cdn.01", "networking.cdn", "CDN — Content Delivery Network", 15),
    ("networking.load_balancing.01", "networking.load_balancing", "Load Balancing", 20),
    ("networking.firewalls.01", "networking.firewalls", "Network Firewalls", 15),
]

for lesson_id, skill_id, title, minutes in network_lessons:
    write_lesson(lesson_id, 1, skill_id, title, minutes, "discovery_lab",
                 [
                    activity("discover", "discover", "network_lab", False,
                             f"Simulate {title.lower()}",
                             {"protocol": "default", "scenario": {}},
                             ["configure", "run", "observe"]),
                    activity("assess", "construct", "code_sandbox", True,
                             f"Apply {title.lower()}", {},
                             ["run_tests", "submit"], f"{lesson_id}.assess"),
                 ],
                 personalization_metadata=make_personalization(skill_id, title.lower()))
    count += 1

print(f"Network lessons created: {len(network_lessons)} (total: {count})")

# ============================================================
# ENGLISH AND VERBAL LESSONS (15)
# ============================================================

english_lessons = [
    ("english.grammar.tenses.02", "verbal.grammar", "English Tenses — Present, Past, Future", 20),
    ("english.sentence_correction.01", "verbal.sentence_correction", "Sentence Correction", 20),
    ("english.vocabulary.synonyms.02", "verbal.vocabulary", "Vocabulary — Synonyms and Antonyms", 15),
    ("english.reading_comp.02", "verbal.reading_comprehension", "Reading Comprehension", 25),
    ("english.verbal_reasoning.01", "verbal.verbal_reasoning", "Verbal Reasoning", 20),
    ("english.para_jumbles.01", "verbal.para_jumbles", "Para Jumbles", 20),
    ("english.business_communication.01", "verbal.business_communication", "Business Communication", 20),
    ("english.email_etiquette.01", "verbal.email_etiquette", "Email Etiquette", 15),
    ("english.presentation_skills.01", "verbal.presentation_skills", "Presentation Skills", 20),
    ("english.group_discussion.01", "verbal.group_discussion", "Group Discussion", 20),
    ("english.resume_writing.01", "verbal.resume_writing", "Resume Writing", 20),
    ("english.cover_letter.01", "verbal.cover_letter", "Cover Letter Writing", 20),
    ("english.sentence_construction.01", "verbal.grammar", "Sentence Construction", 15),
    ("english.grammar.subject_verb.01", "verbal.grammar", "Subject-Verb Agreement", 15),
    ("english.grammar.articles.01", "verbal.grammar", "Articles — A, An, The", 15),
]

for lesson_id, skill_id, title, minutes in english_lessons:
    write_lesson(lesson_id, 1, skill_id, title, minutes, "discovery_lab",
                 [
                    activity("discover", "discover", "language_lab", False,
                             f"Learn {title.lower()}",
                             {"topic": "grammar", "examples": []},
                             ["observe", "analyze"]),
                    activity("assess", "construct", "numerical_entry", True,
                             f"Apply {title.lower()}", {},
                             ["submit"], f"{lesson_id}.assess"),
                 ],
                 personalization_metadata=make_personalization(skill_id, title.lower()))
    count += 1

print(f"English/verbal lessons created: {len(english_lessons)} (total: {count})")

# ============================================================
# GIT AND SOFTWARE ENGINEERING LESSONS (10)
# ============================================================

git_se_lessons = [
    ("git.commits.01", "software_engineering.git_version_control", "Git Commits — Recording Changes", 15),
    ("git.branching.02", "software_engineering.branching_strategies", "Git Branching Strategies", 20),
    ("git.merge_rebase.01", "software_engineering.merge_rebase", "Git Merge and Rebase", 20),
    ("git.conflicts.01", "software_engineering.merge_rebase", "Git Merge Conflicts", 20),
    ("software_engineering.testing_unit.02", "software_engineering.testing_unit", "Unit Testing — Test Cases", 20),
    ("software_engineering.testing_integration.01", "software_engineering.testing_integration", "Integration Testing", 20),
    ("software_engineering.tdd.01", "software_engineering.test_driven_development", "Test-Driven Development", 20),
    ("software_engineering.ci_cd.01", "software_engineering.ci_cd_pipelines", "CI/CD Pipelines", 20),
    ("software_engineering.api_design.01", "software_engineering.api_design", "API Design Principles", 20),
    ("software_engineering.system_design.01", "software_engineering.system_design_basics", "System Design Basics", 25),
]

for lesson_id, skill_id, title, minutes in git_se_lessons:
    write_lesson(lesson_id, 1, skill_id, title, minutes, "discovery_lab",
                 [
                    activity("discover", "discover", "git_lab", False,
                             f"Understand {title.lower()}",
                             {"operation": "default", "scenario": {}},
                             ["commit", "branch", "merge", "reset"]),
                    activity("assess", "construct", "code_sandbox", True,
                             f"Apply {title.lower()}", {},
                             ["run_tests", "submit"], f"{lesson_id}.assess"),
                 ],
                 personalization_metadata=make_personalization(skill_id, title.lower()))
    count += 1

print(f"Git/SE lessons created: {len(git_se_lessons)} (total: {count})")

# ============================================================
# DSA AND PATTERNS LESSONS (25)
# ============================================================

dsa_lessons = [
    ("dsa.complexity.01", "dsa.sorting", "Time and Space Complexity Analysis", 20),
    ("dsa.big_o.01", "dsa.sorting", "Big O Notation", 15),
    ("dsa.frequency_counting.01", "dsa.frequency_counting", "Frequency Counting with Hash Maps", 20),
    ("dsa.prefix_sum.01", "dsa.prefix_sum", "Prefix Sum Technique", 20),
    ("dsa.sliding_window_fixed.01", "dsa.fixed_sliding_window", "Fixed Sliding Window", 20),
    ("dsa.sliding_window_variable.01", "dsa.variable_sliding_window", "Variable Sliding Window", 20),
    ("dsa.two_pointers_sorted.01", "dsa.two_pointers", "Two Pointers on Sorted Arrays", 20),
    ("dsa.binary_search_boundary.01", "dsa.boundary_search", "Binary Search — Boundary Search", 20),
    ("dsa.monotonic_stack.01", "dsa.monotonic_stack", "Monotonic Stack", 25),
    ("dsa.intervals.01", "dsa.graph", "Interval Merging", 20),
    ("dsa.union_find.01", "dsa.union_find", "Union-Find Data Structure", 25),
    ("dsa.bit_manipulation.01", "dsa.bit_manipulation", "Bit Manipulation Basics", 20),
    ("dsa.greedy.01", "dsa.greedy", "Greedy Algorithms", 25),
    ("dsa.backtracking.02", "dsa.backtracking", "Backtracking — N-Queens", 25),
    ("dsa.segment_tree.01", "dsa.segment_tree", "Segment Tree", 30),
    ("dsa.fenwick_tree.01", "dsa.fenwick_tree", "Fenwick Tree (Binary Indexed Tree)", 30),
    ("dsa.trie.02", "dsa.tries", "Trie — Prefix Tree", 25),
    ("dsa.graph_dijkstra.01", "dsa.graph", "Dijkstra's Shortest Path", 25),
    ("dsa.graph_topological.01", "dsa.topological_sort", "Topological Sort", 20),
    ("dsa.lcs.01", "dsa.dp", "Longest Common Subsequence", 25),
    ("dsa.lis.01", "dsa.dp", "Longest Increasing Subsequence", 25),
    ("dsa.knapsack_01.01", "dsa.dp", "0/1 Knapsack Problem", 25),
    ("dsa.coin_change.01", "dsa.dp", "Coin Change Problem", 25),
    ("dsa.edit_distance.01", "dsa.dp", "Edit Distance", 25),
    ("dsa.graph_bfs_dfs_compare.01", "dsa.graph", "BFS vs DFS Comparison", 20),
]

for lesson_id, skill_id, title, minutes in dsa_lessons:
    widget = "array_lab" if "array" in skill_id or "sorting" in skill_id or "searching" in skill_id else "dp_lab" if "dp" in skill_id else "graph_lab" if "graph" in skill_id or "bfs" in skill_id or "dfs" in skill_id or "topological" in skill_id else "execution_stepper"
    write_lesson(lesson_id, 1, skill_id, title, minutes, "discovery_lab",
                 [
                    activity("discover", "discover", widget, False,
                             f"Understand {title.lower()}",
                             {"algorithm": "default", "parameters": {}},
                             ["step_forward", "step_backward"]),
                    activity("construct", "construct", "code_sandbox", True,
                             f"Implement {title.lower()}", {},
                             ["run_tests", "submit"], f"{lesson_id}.assess"),
                 ],
                 personalization_metadata=make_personalization(skill_id, title.lower()))
    count += 1

print(f"DSA/patterns lessons created: {len(dsa_lessons)} (total: {count})")

print(f"\nTotal new lessons: {count}")
print(f"Grand total lesson packages: {count + 133}")
