"""Canonical skill ID normalization layer.

The codebase has multiple, incompatible skill naming schemes:
- adaptive_learning.SKILL_DOMAINS      (arrays_hashing, trees, dp, ...)
- skill_assessment.SKILL_CATEGORIES    (dsa→arrays, aptitude→quantitative, ...)
- readiness_engine.CATEGORY_WEIGHTS    (dsa, aptitude, cs_fundamentals, ...)
- oa.py section names                  (aptitude, logical, verbal, coding, ...)
- interview.py dimension names         (technical, communication, problem_solving, depth)
- spaced_repetition.DSA_CONCEPTS      (arrays, linked-lists, dynamic-programming, ...)

This module establishes a SINGLE canonical ID namespace (domain.subskill)
and provides deterministic mapping functions so every subsystem speaks the
same language. Historical evidence is preserved — sources are mapped TO
canonical IDs, not rewritten in place.
"""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple

# ─── Canonical skill ID registry ──────────────────────────────────────────
#
# Format:  domain.subskill
#
# Domains mirror the broad capability areas used across the platform.
# Every ID in this registry is the single source of truth for what
# skill_id values may appear in LearningEvent, skill_graph, repair_mission,
# and readiness records.

CANONICAL_SKILL_DOMAINS: Dict[str, Dict[str, str]] = {
    # ── DSA (coding problem patterns) ──
    "dsa": {
        "arrays": "Arrays",
        "hashing": "Hashing",
        "two_pointers": "Two Pointers",
        "sliding_window": "Sliding Window",
        "stack": "Stack / Monotonic Stack",
        "binary_search": "Binary Search",
        "linked_list": "Linked List",
        "strings": "Strings",
        "trees": "Trees",
        "bst": "Binary Search Trees",
        "tries": "Tries",
        "heap": "Heaps / Priority Queue",
        "graph": "Graphs",
        "bfs": "Breadth-First Search",
        "dfs": "Depth-First Search",
        "dp": "Dynamic Programming",
        "greedy": "Greedy",
        "backtracking": "Backtracking",
        "math_geometry": "Math & Geometry",
        "bit_manipulation": "Bit Manipulation",
        "sorting": "Sorting",
        "searching": "Searching",
        "recursion": "Recursion",
    },
    # ── Programming foundations ──
    "coding": {
        "variables": "Variables & Assignment",
        "types": "Type System",
        "memory_model": "Memory Model",
        "type_checking": "Type Checking",
        "conditions": "Conditions",
        "booleans": "Booleans",
        "loops": "Loops & Iteration",
        "functions": "Functions & Scope",
        "parameters": "Parameters",
        "return": "Return Values",
        "strings": "String Methods",
        "lists": "Lists / Arrays (lang)",
        "dicts": "Dictionaries / Hash Maps",
        "sets": "Sets",
        "data_structures": "Data Structures (lang)",
        "input_output": "Input/Output",
        "error_handling": "Error Handling",
        "exceptions": "Exceptions",
        "json": "JSON Parsing",
        "modules": "Modules & Imports",
        "files": "File I/O",
        "git": "Version Control",
        "debugging": "Debugging",
        "testing": "Testing",
        "http": "HTTP",
        "apis": "API Consumption",
        "recursion": "Recursion",
        "scope": "Variable Scope",
    },
    # ── Aptitude (Indian placement pattern) ──
    "aptitude": {
        "quantitative": "Quantitative Ability",
        "logical": "Logical Reasoning",
        "verbal": "Verbal Ability",
        "data_interpretation": "Data Interpretation",
        "puzzles": "Puzzle Solving",
        "mental_ability": "Mental Ability",
    },
    # ── System design ──
    "system_design": {
        "scalability": "Scalability",
        "requirements_gathering": "Requirements Gathering",
        "high_level_design": "High-Level Design",
        "detailed_design": "Detailed Design",
        "caching": "Caching",
        "databases": "Database Design",
        "load_balancing": "Load Balancing",
        "message_queues": "Message Queues",
        "microservices": "Microservices",
        "trade_offs": "Trade-off Analysis",
        "sql": "SQL Design",
        "nosql": "NoSQL Design",
    },
    # ── Behavioral / soft skills ──
    "behavioral": {
        "leadership": "Leadership",
        "conflict_resolution": "Conflict Resolution",
        "teamwork": "Teamwork",
        "problem_solving": "Problem Solving (behavioral)",
        "communication": "Communication",
        "adaptability": "Adaptability",
        "time_management": "Time Management",
        "customer_focus": "Customer Focus",
        "innovation": "Innovation",
        "ownership": "Ownership",
        "bias_for_action": "Bias for Action",
    },
    # ── Interview-specific competencies ──
    "interview": {
        "technical": "Technical Accuracy",
        "communication": "Communication & Delivery",
        "problem_solving": "Problem Solving Approach",
        "depth": "Answer Depth",
        "explanation": "Explanation Clarity",
        "tradeoff_reasoning": "Trade-off Reasoning",
        "system_design": "System Design Reasoning",
    },
    # ── Resume & career materials ──
    "resume": {
        "content_quality": "Content Quality",
        "ats_optimization": "ATS Optimization",
        "keyword_usage": "Keyword Usage",
        "formatting": "Formatting",
        "impact_statements": "Impact Statements",
        "tailoring": "Role Tailoring",
    },
    # ── Projects ──
    "projects": {
        "architecture": "Architecture",
        "design": "System Design",
        "deployment": "Deployment",
        "testing": "Testing",
        "documentation": "Documentation",
    },
    # ── CS fundamentals ──
    "cs_fundamentals": {
        "operating_systems": "Operating Systems",
        "networking": "Networking",
        "databases": "Databases",
        "oops": "Object-Oriented Programming",
        "sql": "SQL",
        "complexity": "Complexity Analysis",
        "computer_architecture": "Computer Architecture",
        "cpu_memory_hierarchy": "CPU & Memory Hierarchy",
        "virtual_memory": "Virtual Memory",
        "caching": "Caching",
        "concurrency": "Concurrency",
        "distributed_systems_basics": "Distributed Systems Basics",
    },
    # ── Computational thinking (language-independent) ──
    "computational_thinking": {
        "problem_decomposition": "Problem Decomposition",
        "algorithmic_thinking": "Algorithmic Thinking",
        "flowcharts": "Flowcharts",
        "abstraction": "Abstraction",
        "pattern_recognition": "Pattern Recognition",
        "debugging_approach": "Debugging Approach",
        "complexity_awareness": "Complexity Awareness",
    },
    # ── C language ──
    "c": {
        "pointers": "Pointers & Addresses",
        "memory_addresses": "Memory Addresses",
        "dynamic_memory": "Dynamic Memory Management",
        "structs": "Structs",
        "arrays_c": "C Arrays",
        "strings_c": "C Strings",
        "file_io_c": "C File I/O",
        "preprocessor": "C Preprocessor",
        "bitwise_operations_c": "C Bitwise Operations",
        "type_casting_c": "C Type Casting",
    },
    # ── C++ ──
    "cpp": {
        "classes_objects": "Classes & Objects",
        "inheritance": "Inheritance",
        "polymorphism": "Polymorphism",
        "encapsulation": "Encapsulation",
        "constructors_destructors": "Constructors & Destructors",
        "operator_overloading": "Operator Overloading",
        "templates": "Templates",
        "stl_containers": "STL Containers",
        "stl_algorithms": "STL Algorithms",
        "object_lifetime": "Object Lifetime",
        "move_semantics": "Move Semantics",
        "smart_pointers": "Smart Pointers",
        "namespaces": "Namespaces",
        "exception_handling_cpp": "C++ Exception Handling",
    },
    # ── Python ──
    "python": {
        "object_references": "Object References",
        "mutable_immutable": "Mutable vs Immutable",
        "decorators": "Decorators",
        "generators": "Generators",
        "context_managers": "Context Managers",
        "list_comprehensions": "List Comprehensions",
        "dunder_methods": "Dunder Methods",
        "multiple_inheritance": "Multiple Inheritance",
        "garbage_collection": "Python Garbage Collection",
        "gil": "GIL",
        "pip_modules": "Pip Modules",
        "virtual_environments": "Virtual Environments",
    },
    # ── Java ──
    "java": {
        "jvm_architecture": "JVM Architecture",
        "bytecode": "Bytecode",
        "jre_jdk": "JRE vs JDK",
        "classes_objects_java": "Java Classes & Objects",
        "inheritance_java": "Java Inheritance",
        "interfaces": "Java Interfaces",
        "abstract_classes": "Abstract Classes",
        "method_overloading": "Method Overloading",
        "method_overriding": "Method Overriding",
        "exception_handling_java": "Java Exception Handling",
        "collections_framework": "Java Collections Framework",
        "streams_lambda": "Streams & Lambda",
        "multithreading": "Multithreading",
        "garbage_collection_java": "Java Garbage Collection",
        "access_modifiers": "Access Modifiers",
        "static_keyword": "static Keyword",
        "final_keyword": "final Keyword",
    },
    # ── Operating Systems ──
    "os": {
        "process_management": "Process Management",
        "process_scheduling": "Process Scheduling",
        "cpu_scheduling_algorithms": "CPU Scheduling Algorithms",
        "deadlocks": "Deadlocks",
        "memory_management": "Memory Management",
        "virtual_memory_paging": "Virtual Memory & Paging",
        "segmentation": "Segmentation",
        "file_systems": "File Systems",
        "disk_scheduling": "Disk Scheduling",
        "concurrency_synchronization": "Concurrency & Synchronization",
        "semaphores_mutex": "Semaphores & Mutex",
        "inter_process_communication": "Inter-Process Communication",
        "virtualization": "Virtualization",
        "containerization_basics": "Containerization Basics",
    },
    # ── Networking ──
    "networking": {
        "osi_model": "OSI Model",
        "tcp_ip_stack": "TCP/IP Stack",
        "http_https": "HTTP & HTTPS",
        "dns": "DNS",
        "dhcp": "DHCP",
        "ip_addressing": "IP Addressing",
        "subnetting": "Subnetting",
        "routing": "Routing",
        "switching": "Switching",
        "web_sockets": "WebSockets",
        "graphql": "GraphQL",
        "load_balancing": "Load Balancing",
        "cdn": "CDN",
        "ssl_tls": "SSL/TLS",
        "firewalls": "Firewalls",
    },
    # ── Computer Architecture ──
    "architecture": {
        "von_neumann_architecture": "Von Neumann Architecture",
        "cpu_components": "CPU Components",
        "alu_control_unit": "ALU & Control Unit",
        "registers": "Registers",
        "cache_memory": "Cache Memory",
        "memory_hierarchy": "Memory Hierarchy",
        "instruction_cycle": "Instruction Cycle",
        "pipelining": "Pipelining",
        "parallelism": "Parallelism",
        "simd_misd": "SIMD & MISD",
        "storage_devices": "Storage Devices",
        "io_devices": "I/O Devices",
        "interrupts": "Interrupts",
        "assembly_basics": "Assembly Basics",
    },
    # ── Software Engineering & Tools ──
    "software_engineering": {
        "git_version_control": "Git Version Control",
        "branching_strategies": "Branching Strategies",
        "merge_rebase": "Merge & Rebase",
        "testing_unit": "Unit Testing",
        "testing_integration": "Integration Testing",
        "testing_e2e": "End-to-End Testing",
        "test_driven_development": "Test-Driven Development",
        "ci_cd_pipelines": "CI/CD Pipelines",
        "docker_basics": "Docker Basics",
        "cloud_fundamentals": "Cloud Fundamentals",
        "deployment_strategies": "Deployment Strategies",
        "monitoring_logging": "Monitoring & Logging",
        "api_design": "API Design",
        "system_design_basics": "System Design Basics",
        "scalability_patterns": "Scalability Patterns",
        "database_design": "Database Design",
        "code_review": "Code Review",
        "documentation": "Documentation",
    },
    # ── Communication / Verbal ──
    "communication": {
        "grammar_fundamentals": "Grammar Fundamentals",
        "vocabulary_building": "Vocabulary Building",
        "reading_comprehension": "Reading Comprehension",
        "sentence_correction": "Sentence Correction",
        "para_jumbles": "Para Jumbles",
        "verbal_reasoning": "Verbal Reasoning",
        "business_communication": "Business Communication",
        "email_etiquette": "Email Etiquette",
        "presentation_skills": "Presentation Skills",
        "group_discussion": "Group Discussion",
        "resume_writing": "Resume Writing",
        "cover_letter": "Cover Letter",
    },
    # ── Technical Interview ──
    "technical_interview": {
        "problem_solving_approach": "Problem-Solving Approach",
        "communication_during_interview": "Communication During Interview",
        "code_walkthrough": "Code Walkthrough",
        "complexity_explanation": "Complexity Explanation",
        "edge_case_handling": "Edge Case Handling",
        "system_design_interview": "System Design Interview",
        "coding_interview_patterns": "Coding Interview Patterns",
        "debugging_interview": "Debugging Interview",
        "whiteboard_coding": "Whiteboard Coding",
        "pair_programming_interview": "Pair Programming Interview",
    },
    # ── Behavioral Interview ──
    "behavioral_interview": {
        "star_method": "STAR Method",
        "leadership_examples": "Leadership Examples",
        "conflict_resolution": "Conflict Resolution",
        "teamwork_stories": "Teamwork Stories",
        "failure_stories": "Failure Stories",
        "stress_management": "Stress Management",
        "time_management": "Time Management",
        "adaptability": "Adaptability",
        "customer_focus": "Customer Focus",
        "ownership": "Ownership",
    },
    # ── Aptitude (expanded) ──
    "aptitude": {
        "quantitative": "Quantitative Ability",
        "number_systems": "Number Systems",
        "divisibility_rules": "Divisibility Rules",
        "prime_factorization": "Prime Factorization",
        "hcf_lcm": "HCF & LCM",
        "fractions_decimals": "Fractions & Decimals",
        "percentage_fundamentals": "Percentage Fundamentals",
        "successive_percentage": "Successive Percentage",
        "profit_loss": "Profit & Loss",
        "marked_price_discounts": "Marked Price & Discounts",
        "simple_interest": "Simple Interest",
        "compound_interest": "Compound Interest",
        "work_rate": "Work-Rate Relationships",
        "combined_work": "Combined Work",
        "pipes_cisterns": "Pipes & Cisterns",
        "relative_speed": "Relative Speed",
        "trains_boats_streams": "Trains, Boats & Streams",
        "probability": "Probability",
        "permutations_combinations": "Permutations & Combinations",
        "mixtures_alligation": "Mixtures & Alligation",
        "data_interpretation": "Data Interpretation",
        "algebra": "Algebra",
        "geometry_mensuration": "Geometry & Mensuration",
    },
    # ── DSA (expanded) ──
    "dsa": {
        "arrays": "Arrays",
        "hashing": "Hashing",
        "two_pointers": "Two Pointers",
        "sliding_window": "Sliding Window",
        "stack": "Stack / Monotonic Stack",
        "binary_search": "Binary Search",
        "linked_list": "Linked List",
        "strings": "Strings",
        "trees": "Trees",
        "bst": "Binary Search Trees",
        "tries": "Tries",
        "heap": "Heaps / Priority Queue",
        "graph": "Graphs",
        "bfs": "Breadth-First Search",
        "dfs": "Depth-First Search",
        "dp": "Dynamic Programming",
        "greedy": "Greedy",
        "backtracking": "Backtracking",
        "math_geometry": "Math & Geometry",
        "bit_manipulation": "Bit Manipulation",
        "sorting": "Sorting",
        "searching": "Searching",
        "recursion": "Recursion",
        "frequency_counting": "Frequency Counting",
        "fixed_sliding_window": "Fixed Sliding Window",
        "variable_sliding_window": "Variable Sliding Window",
        "prefix_sum": "Prefix Sum",
        "difference_array": "Difference Array",
        "boundary_search": "Boundary Search",
        "monotonic_stack": "Monotonic Stack",
        "heap_selection": "Heap-Based Selection",
        "topological_sort": "Topological Sort",
        "union_find": "Union-Find",
        "segment_tree": "Segment Tree",
        "fenwick_tree": "Fenwick Tree",
        "string_hashing": "String Hashing",
    },
    # ── Coding foundations (expanded) ──
    "coding": {
        "variables": "Variables & Assignment",
        "types": "Type System",
        "memory_model": "Memory Model",
        "type_checking": "Type Checking",
        "conditions": "Conditions",
        "booleans": "Booleans",
        "loops": "Loops & Iteration",
        "functions": "Functions & Scope",
        "parameters": "Parameters",
        "return": "Return Values",
        "strings": "String Methods",
        "lists": "Lists / Arrays (lang)",
        "dicts": "Dictionaries / Hash Maps",
        "sets": "Sets",
        "data_structures": "Data Structures (lang)",
        "input_output": "Input/Output",
        "error_handling": "Error Handling",
        "exceptions": "Exceptions",
        "json": "JSON Parsing",
        "modules": "Modules & Imports",
        "files": "File I/O",
        "git": "Version Control",
        "debugging": "Debugging",
        "testing": "Testing",
        "http": "HTTP",
        "apis": "API Consumption",
        "recursion": "Recursion",
        "scope": "Variable Scope",
        "expressions": "Expressions",
        "naming": "Naming",
        "conditionals": "Conditionals",
        "comparisons": "Comparisons",
        "boolean": "Boolean Logic",
        "branching": "Branching",
        "while": "While Loops",
        "for_loops": "For Loops",
        "nested_loops": "Nested Loops",
        "loop_control": "Loop Control",
        "arrays": "Arrays",
        "return_values": "Return Values",
        "composition": "Composition",
        "dictionaries": "Dictionaries",
        "data_organization": "Data Organization",
        "collections": "Collections",
        "classes": "Classes",
        "inheritance": "Inheritance",
        "polymorphism": "Polymorphism",
        "encapsulation": "Encapsulation",
        "oop": "OOP Concepts",
    },
    # ── SDLC & Agile ──
    "sdlc": {
        "agile": "Agile",
        "scrum": "Scrum",
        "waterfall": "Waterfall",
        "sdlc_phases": "SDLC Phases",
        "requirements": "Requirements Engineering",
        "testing": "Software Testing",
        "deployment": "Deployment & CI/CD",
        "maintenance": "Maintenance & Support",
    },
    # ── Reasoning (nonverbal / analytical) ──
    "reasoning": {
        "logical": "Logical Reasoning",
        "series": "Series Recognition",
        "analogies": "Analogies",
        "coding_decoding": "Coding-Decoding",
        "direction_sense": "Direction Sense",
        "blood_relations": "Blood Relations",
        "ordering_ranking": "Ordering & Ranking",
        "seating_arrangements": "Seating Arrangements",
        "syllogisms": "Syllogisms",
        "deductive_elimination": "Deductive Elimination",
        "constraint_satisfaction": "Constraint Satisfaction",
        "visual_reasoning": "Visual Reasoning",
        "analytical_reasoning": "Analytical Reasoning",
        "data_sufficiency": "Data Sufficiency",
        "clocks_calendars": "Clocks & Calendars",
        "puzzles": "Puzzles",
    },
    # ── Verbal ability ──
    "verbal": {
        "grammar": "Grammar and Sentence Construction",
        "vocabulary": "Vocabulary",
        "reading_comprehension": "Reading Comprehension",
        "sentence_correction": "Sentence Correction",
        "para_jumbles": "Para Jumbles",
        "verbal_reasoning": "Verbal Reasoning",
        "business_communication": "Business Communication",
        "email_etiquette": "Email Etiquette",
    },
    # ── Pseudocode and programming logic ──
    "pseudocode": {
        "tracing": "Execution Tracing",
        "state_tracing": "State Tracing",
        "accumulator_patterns": "Accumulator Patterns",
        "counter_patterns": "Counter Patterns",
        "nested_iteration": "Nested Iteration",
        "conditional_execution": "Conditional Execution",
        "recursive_execution": "Recursive Execution",
        "scope_parameter_behavior": "Scope & Parameter Behavior",
        "boundary_termination": "Boundary & Termination Analysis",
        "operator_precedence": "Operator Precedence",
        "off_by_one_detection": "Off-by-One Detection",
        "invariant_identification": "Invariant Identification",
        "dry_run_techniques": "Dry Run Techniques",
    },
    # ── SQL and DBMS ──
    "sql": {
        "queries": "SQL Queries",
        "select_projection": "SELECT & Projection",
        "where_filtering": "WHERE Filtering",
        "order_by_sorting": "ORDER BY & Sorting",
        "limit_pagination": "LIMIT & Pagination",
        "group_by_aggregation": "GROUP BY & Aggregation",
        "having_filter": "HAVING Filter",
        "inner_join": "INNER JOIN",
        "left_join": "LEFT JOIN",
        "right_join": "RIGHT JOIN",
        "full_outer_join": "FULL OUTER JOIN",
        "self_join": "Self JOIN",
        "cross_join": "Cross JOIN",
        "subqueries": "Subqueries",
        "correlated_subqueries": "Correlated Subqueries",
        "exists_clause": "EXISTS Clause",
        "union_operations": "UNION Operations",
        "constraints": "Constraints (Primary/Foreign)",
        "normalization": "Normalization (1NF/2NF/3NF)",
        "acid_transactions": "ACID Transactions",
        "indexes": "Indexes",
        "views": "Views",
        "stored_procedures": "Stored Procedures",
    },
    # ── Internet foundations ──
    "internet": {
        "client_server": "Client-Server Interaction",
        "http_https": "HTTP & HTTPS",
        "dns": "DNS",
        "tcp_ip": "TCP/IP Stack",
        "sockets": "Sockets",
        "rest_api": "REST API",
        "load_balancing": "Load Balancing",
        "cdn": "CDN",
        "ssl_tls": "SSL/TLS",
        "network_security_basics": "Network Security Basics",
    },
}

# Existing curriculum graph competencies, previously absent from the registry.
# Preserve language-specific and granular competencies rather than collapsing
# them into broad domains. Only exact synonyms use the explicit alias table.
GRAPH_SKILL_ADDITIONS = {
    "c": {
        "variables": "C variables and types",
        "operators": "C operators",
        "conditionals": "C conditionals",
        "loops": "C loops",
        "functions": "C functions",
        "undefined_behavior": "C undefined behavior"
    },
    "python": {
        "variables": "Python variables",
        "iterators": "Python iterators",
        "functions": "Python functions",
        "lists": "Python lists",
        "dictionaries": "Python dictionaries",
        "sets": "Python sets",
        "strings": "Python strings",
        "conditionals": "Python conditionals",
        "loops": "Python loops",
        "scope": "Python scope",
        "expressions": "Python expressions",
        "comparisons": "Python comparisons",
        "boolean": "Python boolean logic",
        "branching": "Python branching",
        "while": "Python while loops",
        "for_loops": "Python for loops",
        "nested_loops": "Python nested loops",
        "loop_control": "Python loop control",
        "arrays": "Python arrays",
        "return_values": "Python return values",
        "composition": "Python composition",
        "data_organization": "Python data organization",
        "collections": "Python collections",
        "oop_classes": "Python OOP classes",
        "inheritance": "Python inheritance",
        "oop": "Python OOP concepts",
        "recursion": "Python recursion",
        "debugging": "Python debugging"
    },
    "java": {
        "strings": "Java strings",
        "arrays": "Java arrays",
        "packages": "Java packages"
    },
    "dsa": {
        "complexity": "Time and Space Complexity",
        "big_o": "Big O Notation",
        "linear_search": "Linear Search",
        "sorting_basic": "Basic Sorting (Bubble, Selection, Insertion)",
        "sorting_efficient": "Efficient Sorting (Merge, Quick)",
        "linked_list_singly": "Singly Linked List",
        "linked_list_doubly": "Doubly Linked List",
        "linked_list_circular": "Circular Linked List",
        "queue": "Queue",
        "deque": "Deque",
        "binary_tree": "Binary Tree",
        "binary_heap": "Binary Heap",
        "graph_traversal": "Graph Traversal (BFS/DFS)",
        "shortest_path": "Shortest Path Algorithms",
        "mathematical": "Mathematical Algorithms",
        "mixed_problems": "Mixed and Unfamiliar Problems",
        "invariants": "Loop Invariants"
    },
    "aptitude": {
        "simplification": "Simplification",
        "ratio_proportion": "Ratio and Proportion",
        "averages": "Averages",
        "time_work": "Time and Work",
        "speed_time_distance": "Speed, Time and Distance",
        "ages": "Problems on Ages",
        "geometry": "Geometry",
        "mensuration": "Mensuration"
    },
    "reasoning": {
        "number_series": "Number Series",
        "classification": "Classification",
        "logical_deductions": "Logical Deductions",
        "logical_puzzles": "Logical Puzzles",
        "input_output": "Input-Output Reasoning",
        "nonverbal_reasoning": "Nonverbal Reasoning"
    },
    "pseudocode": {
        "variables_state": "Pseudocode Variables and State",
        "arithmetic_expressions": "Pseudocode Arithmetic Expressions",
        "comparisons_conditions": "Pseudocode Comparisons and Conditions",
        "boolean_logic": "Pseudocode Boolean Logic",
        "nested_conditions": "Pseudocode Nested Conditions",
        "iteration": "Pseudocode Iteration",
        "nested_loops": "Pseudocode Nested Loops",
        "arrays": "Pseudocode Arrays",
        "strings": "Pseudocode Strings",
        "functions": "Pseudocode Functions",
        "recursion": "Pseudocode Recursion",
        "bitwise": "Pseudocode Bitwise Operations",
        "output_prediction": "Pseudocode Output Prediction",
        "dry_running": "Pseudocode Dry Running",
        "bug_identification": "Pseudocode Bug Identification",
        "algorithm_correctness": "Pseudocode Algorithm Correctness",
        "complexity": "Pseudocode Complexity Analysis"
    },
    "computational_thinking": {
        "understanding_problems": "Understanding Problems",
        "inputs_outputs": "Identifying Inputs and Outputs",
        "sequential_execution": "Sequential Execution",
        "variables_state": "Values, Variables and State",
        "arithmetic_expressions": "Arithmetic Expressions",
        "boolean_logic": "Boolean Logic",
        "comparisons_conditions": "Comparisons and Conditions",
        "logical_operators": "Logical Operators",
        "short_circuit": "Short-Circuit Evaluation",
        "decision_making": "Decision-Making",
        "iteration": "Iteration and Repetition",
        "loop_boundaries": "Loop Boundaries",
        "counters_accumulators": "Counters and Accumulators",
        "nested_iteration": "Nested Iteration",
        "functions_decomposition": "Functions and Decomposition",
        "parameters_return": "Parameters and Return Values",
        "scope_state": "Scope and State Changes",
        "pseudocode": "Pseudocode",
        "dry_running": "Dry Running and Tracing",
        "debugging": "Debugging",
        "test_case_construction": "Test-Case Construction",
        "boundary_conditions": "Boundary Conditions",
        "algorithm_correctness": "Algorithm Correctness",
        "invariants": "Invariants",
        "time_space_complexity": "Introductory Time and Space Complexity",
        "comparing_alternatives": "Comparing Alternative Solutions",
        "applying_to_unfamiliar": "Applying Computational Thinking to Unfamiliar Problems"
    }
}
for _domain, _skills in GRAPH_SKILL_ADDITIONS.items():
    CANONICAL_SKILL_DOMAINS[_domain].update(_skills)

GRAPH_SKILL_ALIASES = {
    "dsa.prefix_sums": "dsa.prefix_sum",
    "dsa.binary_search_tree": "dsa.bst",
    "dsa.trie": "dsa.tries",
    "dsa.disjoint_set": "dsa.union_find",
    "dsa.dynamic_programming": "dsa.dp",
    "aptitude.percentages": "aptitude.percentage_fundamentals",
    "aptitude.mixtures_allegations": "aptitude.mixtures_alligation",
    "reasoning.ranking_ordering": "reasoning.ordering_ranking",
    "python.dicts": "python.dictionaries"
}


def graph_skill_id(value):
    """Resolve exact canonical identities or reviewed graph spelling aliases only."""
    if not isinstance(value, str):
        return None
    key = GRAPH_SKILL_ALIASES.get(value, value)
    return key if is_canonical(key) else None



def _build_reverse_index() -> Dict[str, str]:
    """Build {any_name: canonical_id} for all known synonyms."""
    idx: Dict[str, str] = {}
    for domain, skills in CANONICAL_SKILL_DOMAINS.items():
        for sub, label in skills.items():
            canon = f"{domain}.{sub}"
            # The canonical ID itself
            idx[canon] = canon
            # The subskill alone (for backward compat with adaptive_learning)
            idx[sub] = canon
            # The domain alone is NOT mapped (ambiguous) — use explicit mappings below
            # Label variants
            idx[label.lower()] = canon
            idx[label] = canon
            # Common hyphen/underscore aliases
            idx[sub.replace("_", "-")] = canon
            idx[sub.replace("_", "")] = canon
    return idx


_CANONICAL_INDEX: Dict[str, str] = _build_reverse_index()


# ─── Explicit synonym maps for non-canonical source names ──────────────────
#
# These cover inputs from subsystems whose naming doesn't match the
# canonical subskill keys above.

# OA section names → canonical skill IDs (and subskill for OA sub-categories)
OA_SECTION_MAP: Dict[str, str] = {
    "coding": "dsa.arrays",
    "dsa": "dsa.arrays",
    "cs_fundamentals": "cs_fundamentals",
    "aptitude": "aptitude.quantitative",
    "logical": "aptitude.logical",
    "verbal": "aptitude.verbal",
    "behavioral": "behavioral.communication",
    "situational": "behavioral.adaptability",
    # Legacy / alternate names
    "arrays": "dsa.arrays",
    "hashing": "dsa.hashing",
    "two_pointers": "dsa.two_pointers",
    "sliding_window": "dsa.sliding_window",
    "stack": "dsa.stack",
    "binary_search": "dsa.binary_search",
    "linked_list": "dsa.linked_list",
    "trees": "dsa.trees",
    "tries": "dsa.tries",
    "heap": "dsa.heap",
    "graph": "dsa.graph",
    "dp": "dsa.dp",
    "greedy": "dsa.greedy",
    "backtracking": "dsa.backtracking",
    "math_geometry": "dsa.math_geometry",
    "bit_manipulation": "dsa.bit_manipulation",
    "strings": "dsa.strings",
    "sorting": "dsa.sorting",
    "searching": "dsa.searching",
    "recursion": "dsa.recursion",
    "system_design": "system_design.scalability",
    "sql": "cs_fundamentals.sql",
}

# Interview dimension names → canonical skill IDs
INTERVIEW_DIMENSION_MAP: Dict[str, str] = {
    "technical": "interview.technical",
    "communication": "interview.communication",
    "problem_solving": "interview.problem_solving",
    "depth": "interview.depth",
    "explanation": "interview.explanation",
    "tradeoff": "interview.tradeoff_reasoning",
    "system_design": "interview.system_design",
}

# adaptive_learning.SKILL_DOMAINS keys → canonical domain
ADAPTIVE_DOMAIN_MAP: Dict[str, str] = {
    "arrays_hashing": "dsa.arrays",
    "two_pointers": "dsa.two_pointers",
    "sliding_window": "dsa.sliding_window",
    "stack": "dsa.stack",
    "binary_search": "dsa.binary_search",
    "linked_list": "dsa.linked_list",
    "trees": "dsa.trees",
    "tries": "dsa.tries",
    "heap": "dsa.heap",
    "graph": "dsa.graph",
    "dp": "dsa.dp",
    "greedy": "dsa.greedy",
    "backtracking": "dsa.backtracking",
    "math_geometry": "dsa.math_geometry",
    "bit_manipulation": "dsa.bit_manipulation",
    "system_design": "system_design.scalability",
    "behavioral": "behavioral.communication",
    "aptitude": "aptitude.quantitative",
    "sql": "cs_fundamentals.sql",
    "language_c": "coding.variables",
    "language_cpp": "coding.variables",
    "language_java": "coding.variables",
    "language_python": "coding.variables",
}

# readiness_engine.CATEGORY_WEIGHTS → canonical domain
READINESS_CATEGORY_MAP: Dict[str, str] = {
    "dsa": "dsa.arrays",
    "aptitude": "aptitude.quantitative",
    "cs_fundamentals": "cs_fundamentals",
    "coding": "coding.variables",
    "interview": "interview.technical",
    "resume": "resume.content_quality",
    "projects": "projects.architecture",
}

# spaced_repetition.DSA_CONCEPTS → canonical
SPACED_REP_MAP: Dict[str, str] = {
    "arrays": "dsa.arrays",
    "linked-lists": "dsa.linked_list",
    "stacks-queues": "dsa.stack",
    "trees": "dsa.trees",
    "graphs": "dsa.graph",
    "dynamic-programming": "dsa.dp",
    "heaps": "dsa.heap",
    "tries": "dsa.tries",
    "backtracking": "dsa.backtracking",
    "bit-manipulation": "dsa.bit_manipulation",
    "math-geometry": "dsa.math_geometry",
    "sorting": "dsa.sorting",
    "searching": "dsa.searching",
}

# ── Legacy skill ID aliases from existing content (validation fixes) ──
# These map old/non-canonical skill IDs used in existing lesson files
# to their canonical equivalents. Added so that existing content validates
# without silently creating non-canonical IDs.

LEGACY_SKILL_ALIASES: Dict[str, str] = {
    # backend.* → canonical
    "backend.rest": "coding.apis",
    "backend.status_codes": "coding.apis",
    "backend.apis": "coding.apis",
    "backend.sql": "cs_fundamentals.sql",
    "backend.joins": "sql.inner_join",
    "backend.databases": "cs_fundamentals.databases",
    # data.* → canonical
    "data.aggregation": "sql.group_by_aggregation",
    "data.window_functions": "sql.group_by_aggregation",
    "data.analytics": "cs_fundamentals.databases",
    # engineering.* → canonical
    "engineering.branching": "software_engineering.git_version_control",
    "engineering.git": "software_engineering.git_version_control",
    "engineering.unit_tests": "software_engineering.testing_unit",
    "engineering.edge_cases": "coding.debugging",
    "engineering.testing": "software_engineering.testing_unit",
    # ai.* → canonical (no clean domain; map to communication/technical)
    "ai.prompting": "communication.verbal_reasoning",
    "ai.rag": "communication.verbal_reasoning",
    "ai.evaluation": "communication.verbal_reasoning",
    "ai.llm_engineering": "technical_interview.system_design_interview",
    # company.* → canonical
    "company.customer_obsession": "behavioral_interview.customer_focus",
    "company.star_method": "behavioral_interview.star_method",
    "company.amazon": "interview.technical",
    # production.* → canonical
    "production.monitoring": "software_engineering.monitoring_logging",
    "production.circuit_breaker": "software_engineering.scalability_patterns",
    "production.reliability": "software_engineering.scalability_patterns",
    "production.input_validation": "software_engineering.api_design",
    "production.least_privilege": "software_engineering.api_design",
    "production.security": "software_engineering.api_design",
    # projects.* → canonical
    "projects.api_design": "software_engineering.api_design",
    "projects.database": "cs_fundamentals.databases",
    "projects.caching": "system_design.caching",
    "projects.system_build": "software_engineering.system_design_basics",
    # creative.* → canonical
    "creative.problem_definition": "technical_interview.problem_solving_approach",
    "creative.system_design": "technical_interview.system_design_interview",
    "creative.documentation": "software_engineering.documentation",
    "creative.independent": "technical_interview.coding_interview_patterns",
    # sd.* → canonical
    "sd.requirements": "sdlc.requirements",
    "sd.estimation": "software_engineering.system_design_basics",
    "sd.tradeoffs": "system_design.trade_offs",
    "sd.system_design": "technical_interview.system_design_interview",
    # aptitude.* (now canonical subskills)
    "aptitude.percentages": "aptitude.percentage_fundamentals",
    "aptitude.profit_loss": "aptitude.profit_loss",
    "aptitude.time_work": "aptitude.work_rate",
    "aptitude.time_speed_distance": "aptitude.relative_speed",
    "aptitude.ratios": "aptitude.quantitative",
    "aptitude.averages": "aptitude.quantitative",
    "aptitude.si_ci": "aptitude.compound_interest",
    "aptitude.probability": "aptitude.probability",
    # reasoning.* (now canonical subskills)
    "reasoning.series": "reasoning.series",
    "reasoning.coding_decoding": "reasoning.coding_decoding",
    "reasoning.blood_relations": "reasoning.blood_relations",
    "reasoning.direction_sense": "reasoning.direction_sense",
    "reasoning.seating": "reasoning.seating_arrangements",
    "reasoning.syllogisms": "reasoning.syllogisms",
    "reasoning.puzzles": "reasoning.puzzles",
    "reasoning.data_sufficiency": "reasoning.data_sufficiency",
    "reasoning.clocks_calendars": "reasoning.clocks_calendars",
    # verbal.* (now canonical subskills)
    "verbal.para_jumbles": "verbal.para_jumbles",
    # coding.* (now canonical subskills)
    "coding.expressions": "coding.expressions",
    "coding.naming": "coding.naming",
    "coding.conditionals": "coding.conditionals",
    "coding.comparisons": "coding.comparisons",
    "coding.boolean": "coding.boolean",
    "coding.branching": "coding.branching",
    "coding.while": "coding.while",
    "coding.for_loops": "coding.for_loops",
    "coding.nested_loops": "coding.nested_loops",
    "coding.loop_control": "coding.loop_control",
    "coding.arrays": "coding.arrays",
    "coding.return_values": "coding.return_values",
    "coding.composition": "coding.composition",
    "coding.dictionaries": "coding.dictionaries",
    "coding.data_organization": "coding.data_organization",
    "coding.collections": "coding.collections",
    "coding.classes": "coding.classes",
    "coding.inheritance": "coding.inheritance",
    "coding.polymorphism": "coding.polymorphism",
    "coding.encapsulation": "coding.encapsulation",
    "coding.oop": "coding.oop",
    # dsa.* (now canonical subskills)
    "dsa.prefix_sum": "dsa.prefix_sum",
    "dsa.graph_bfs": "dsa.bfs",
    "dsa.topological_sort": "dsa.topological_sort",
    # interview.* (now canonical subskills)
    "interview.pattern_recognition": "technical_interview.coding_interview_patterns",
    "interview.optimization": "technical_interview.problem_solving_approach",
    "interview.oa": "technical_interview.coding_interview_patterns",
    "interview.clarification": "technical_interview.communication_during_interview",
    "interview.thinking_aloud": "technical_interview.communication_during_interview",
    "interview.coding": "technical_interview.coding_interview_patterns",
}


# ─── Public API ────────────────────────────────────────────────────────────

def canonical_skill_id(name: Optional[str]) -> Optional[str]:
    """Map any skill name from any subsystem to its canonical ID.

    Returns None if the name cannot be mapped.

    Examples:
        >>> canonical_skill_id("arrays_hashing")
        'dsa.arrays'
        >>> canonical_skill_id("technical")
        'interview.technical'
        >>> canonical_skill_id("aptitude")
        'aptitude.quantitative'
    """
    if not name:
        return None
    key = name.strip()
    # Try exact match in reverse index
    if key in _CANONICAL_INDEX:
        return _CANONICAL_INDEX[key]
    # Try legacy aliases (existing content skill IDs)
    if key in LEGACY_SKILL_ALIASES:
        return LEGACY_SKILL_ALIASES[key]
    # Try OA section map
    if key in OA_SECTION_MAP:
        return OA_SECTION_MAP[key]
    # Try interview dimension map
    if key in INTERVIEW_DIMENSION_MAP:
        return INTERVIEW_DIMENSION_MAP[key]
    # Try ADAPTIVE_DOMAIN_MAP (handles keys like "arrays_hashing")
    if key in ADAPTIVE_DOMAIN_MAP:
        return ADAPTIVE_DOMAIN_MAP[key]
    # Case-insensitive fallback
    lower = key.lower()
    for canon_name, canon_id in _CANONICAL_INDEX.items():
        if canon_name.lower() == lower:
            return canon_id
    # Try without prefix: "coding.trees" should also work if "trees" maps
    parts = key.split(".", 1)
    if len(parts) == 2 and parts[1] in _CANONICAL_INDEX:
        return _CANONICAL_INDEX[parts[1]]
    # Already canonical-looking?
    if "." in key:
        domain, sub = key.split(".", 1)
        if domain in CANONICAL_SKILL_DOMAINS and sub in CANONICAL_SKILL_DOMAINS[domain]:
            return key
    return None


def normalize_skill_id(name: Optional[str]) -> Optional[str]:
    """Alias for canonical_skill_id — maps any skill name to canonical ID."""
    return canonical_skill_id(name)


def parse_oa_section(section: str) -> str:
    """Map an OA section name to canonical skill ID."""
    return OA_SECTION_MAP.get(section, canonical_skill_id(section) or f"oa.{section}")


def parse_interview_dimension(dimension: str) -> str:
    """Map an interview dimension name to canonical skill ID."""
    return INTERVIEW_DIMENSION_MAP.get(dimension, canonical_skill_id(dimension) or f"interview.{dimension}")


def is_canonical(skill_id: str) -> bool:
    """Check if a skill ID is already in canonical form."""
    if not skill_id or "." not in skill_id:
        return False
    domain, sub = skill_id.split(".", 1)
    return domain in CANONICAL_SKILL_DOMAINS and sub in CANONICAL_SKILL_DOMAINS[domain]


def canonical_domain(skill_id: str) -> Optional[str]:
    """Extract the domain from a canonical skill ID."""
    if not skill_id or "." not in skill_id:
        return None
    return skill_id.split(".", 1)[0]


def canonical_subskill(skill_id: str) -> Optional[str]:
    """Extract the subskill from a canonical skill ID."""
    if not skill_id or "." not in skill_id:
        return None
    return skill_id.split(".", 1)[1]


def all_canonical_ids() -> List[str]:
    """Return all canonical skill IDs."""
    ids = []
    for domain, skills in CANONICAL_SKILL_DOMAINS.items():
        for sub in skills:
            ids.append(f"{domain}.{sub}")
    return ids


def resolve_skill_to_category(skill_id: str) -> str:
    """Map a canonical skill ID to its skill_assessment category.

    Used by record_activity / update_skill_score which store evidence
    under categories like 'dsa', 'aptitude', 'coding'.
    """
    canon = canonical_skill_id(skill_id) or skill_id
    domain = canonical_domain(canon)
    if domain is None:
        return "coding"
    # skill_assessment uses these category names:
    #   dsa, system_design, behavioral, aptitude, resume, coding
    if domain in ("dsa",):
        return "dsa"
    if domain == "system_design":
        return "system_design"
    if domain == "behavioral":
        return "behavioral"
    if domain == "aptitude":
        return "aptitude"
    if domain == "resume":
        return "resume"
    if domain == "coding":
        return "coding"
    if domain == "cs_fundamentals":
        return "cs_fundamentals"
    if domain == "interview":
        return "behavioral"  # interview competencies fold into behavioral category
    if domain == "projects":
        return "coding"
    return "coding"


def resolve_skill_to_competency(skill_id: str) -> str:
    """Map a canonical skill ID to the subskill name used by skill_assessment.

    skill_assessment stores evidence as update_skill_score(user_id, category, sub, score, passed)
    where sub is the key inside the category.
    """
    canon = canonical_skill_id(skill_id) or skill_id
    domain = canonical_domain(canon)
    sub = canonical_subskill(canon) or "general"

    if domain == "dsa":
        # skill_assessment uses: arrays, strings, linked_lists, stacks_queues,
        # trees, graphs, hashing, sorting, searching, dynamic_programming,
        # recursion, greedy, binary_search
        sub_map = {
            "arrays": "arrays",
            "hashing": "hashing",
            "two_pointers": "arrays",
            "sliding_window": "arrays",
            "stack": "stacks_queues",
            "binary_search": "binary_search",
            "linked_list": "linked_lists",
            "strings": "strings",
            "trees": "trees",
            "tries": "tries",
            "heap": "graphs",
            "graph": "graphs",
            "bfs": "graphs",
            "dfs": "graphs",
            "dp": "dynamic_programming",
            "greedy": "greedy",
            "backtracking": "backtracking",
            "math_geometry": "arrays",
            "bit_manipulation": "arrays",
            "sorting": "sorting",
            "searching": "searching",
            "recursion": "recursion",
        }
        return sub_map.get(sub, sub)

    if domain == "aptitude":
        sub_map = {
            "quantitative": "quantitative",
            "logical": "logical_reasoning",
            "verbal": "verbal_ability",
            "data_interpretation": "data_interpretation",
            "puzzles": "puzzles",
            "mental_ability": "mental_ability",
        }
        return sub_map.get(sub, sub)

    if domain == "behavioral":
        return sub if sub in (
            "leadership", "conflict_resolution", "teamwork",
            "problem_solving", "communication", "adaptability",
            "time_management", "customer_focus", "innovation",
            "ownership", "bias_for_action",
        ) else "communication"

    if domain == "coding":
        return sub

    if domain == "cs_fundamentals":
        return sub

    if domain == "system_design":
        return sub if sub in (
            "requirements_gathering", "high_level_design", "detailed_design",
            "scaling", "caching", "databases", "load_balancing",
            "message_queues", "microservices", "trade_offs",
            "sql", "nosql",
        ) else sub

    return sub
