"""Deterministic prerequisite-aware learning plans.

The graph is deliberately explicit and conservative: missing evidence is
"not_assessed", never silently treated as mastery. Evidence must be supplied
by a trusted server-side assessment aggregator.
"""
from __future__ import annotations

from typing import Any, Dict, Iterable, List, Mapping, Set


MASTERY_THRESHOLD = 70.0
MIN_INDEPENDENT_ATTEMPTS = 3

SKILL_PREREQUISITES: Dict[str, Dict[str, Any]] = {
    # Foundational nodes are explicit leaves so graph validation can detect
    # misspelled references instead of treating every unknown node as a root.
    "coding.variables": {"title": "Variables and assignment", "prerequisites": []},
    "coding.types": {"title": "Data types", "prerequisites": []},
    "coding.conditions": {"title": "Conditions and Boolean logic", "prerequisites": []},
    "cs_fundamentals.databases": {"title": "Database fundamentals", "prerequisites": []},
    "system_design.caching": {"title": "Caching fundamentals", "prerequisites": []},
    "coding.functions": {
        "title": "Functions and scope",
        "prerequisites": ["coding.variables", "coding.types", "coding.conditions"],
    },
    "coding.parameters": {
        "title": "Function parameters",
        "prerequisites": ["coding.variables", "coding.types"],
    },
    "coding.return": {
        "title": "Return values",
        "prerequisites": ["coding.functions", "coding.conditions"],
    },
    "coding.return_values": {
        "title": "Return values",
        "prerequisites": ["coding.return"],
    },
    "coding.loops": {
        "title": "Loops and iteration",
        "prerequisites": ["coding.variables", "coding.conditions"],
    },
    "coding.lists": {
        "title": "Lists and arrays",
        "prerequisites": ["coding.loops", "coding.variables"],
    },
    "dsa.recursion": {
        "title": "Recursion",
        "prerequisites": [
            "coding.functions",
            "coding.parameters",
            "coding.return",
            "coding.conditions",
        ],
    },
    "dsa.backtracking": {
        "title": "Backtracking",
        "prerequisites": ["dsa.recursion", "coding.conditions"],
    },
    "dsa.arrays": {
        "title": "Arrays",
        "prerequisites": ["coding.loops", "coding.variables"],
    },
    "dsa.trees": {
        "title": "Trees",
        "prerequisites": ["dsa.recursion", "dsa.arrays"],
    },
    "dsa.graph": {
        "title": "Graph fundamentals",
        "prerequisites": ["dsa.trees", "dsa.arrays"],
    },
    "dsa.bfs": {
        "title": "Breadth-first search",
        "prerequisites": ["dsa.graph"],
    },
    "dsa.dfs": {
        "title": "Depth-first search",
        "prerequisites": ["dsa.graph", "dsa.recursion"],
    },
    "dsa.dp": {
        "title": "Dynamic programming",
        "prerequisites": ["dsa.recursion", "dsa.arrays"],
    },
    "cs_fundamentals.complexity": {
        "title": "Complexity analysis",
        "prerequisites": ["coding.loops", "dsa.arrays"],
    },
    "system_design.scalability": {
        "title": "Scalability",
        "prerequisites": ["cs_fundamentals.databases", "system_design.caching"],
    },

    # ════════════════════════════════════════════════════════════════════════════
    # SHARED CODING FOUNDATION SKILLS (language-agnostic prerequisites)
    # ════════════════════════════════════════════════════════════════════════════
    "coding.memory_model": {
        "title": "Memory model",
        "prerequisites": ["coding.variables", "coding.types"],
    },
    "coding.scope": {
        "title": "Variable scope",
        "prerequisites": ["coding.variables", "coding.functions"],
    },
    "coding.expressions": {
        "title": "Arithmetic expressions",
        "prerequisites": ["coding.variables", "coding.types"],
    },
    "coding.comparisons": {
        "title": "Comparisons",
        "prerequisites": ["coding.expressions"],
    },
    "coding.boolean": {
        "title": "Boolean logic",
        "prerequisites": ["coding.comparisons"],
    },
    "coding.strings": {
        "title": "String methods",
        "prerequisites": ["coding.variables", "coding.types"],
    },
    "coding.return_values": {
        "title": "Return values",
        "prerequisites": ["coding.return"],
    },
    "coding.composition": {
        "title": "Composition",
        "prerequisites": ["coding.classes"],
    },
    "coding.dictionaries": {
        "title": "Dictionaries",
        "prerequisites": ["coding.lists"],
    },
    "coding.data_organization": {
        "title": "Data organization",
        "prerequisites": ["coding.lists", "coding.dictionaries"],
    },
    "coding.collections": {
        "title": "Collections",
        "prerequisites": ["coding.lists", "coding.dictionaries", "coding.sets"],
    },
    "coding.files": {
        "title": "File I/O",
        "prerequisites": ["coding.functions"],
    },
    "coding.modules": {
        "title": "Modules and imports",
        "prerequisites": ["coding.files"],
    },
    "coding.sets": {
        "title": "Sets",
        "prerequisites": ["coding.lists"],
    },
    "coding.while": {
        "title": "While loops",
        "prerequisites": ["coding.loops"],
    },
    "coding.for_loops": {
        "title": "For loops",
        "prerequisites": ["coding.loops"],
    },
    "coding.nested_loops": {
        "title": "Nested loops",
        "prerequisites": ["coding.for_loops"],
    },
    "coding.loop_control": {
        "title": "Loop control",
        "prerequisites": ["coding.loops"],
    },
    "coding.arrays": {
        "title": "Arrays",
        "prerequisites": ["coding.lists"],
    },
    "coding.classes": {
        "title": "Classes",
        "prerequisites": ["coding.variables", "coding.functions"],
    },
    "coding.inheritance": {
        "title": "Inheritance",
        "prerequisites": ["coding.classes"],
    },
    "coding.polymorphism": {
        "title": "Polymorphism",
        "prerequisites": ["coding.inheritance"],
    },
    "coding.encapsulation": {
        "title": "Encapsulation",
        "prerequisites": ["coding.classes"],
    },
    "coding.oop": {
        "title": "OOP concepts",
        "prerequisites": ["coding.classes", "coding.inheritance", "coding.encapsulation"],
    },
    "coding.recursion": {
        "title": "Recursion",
        "prerequisites": ["coding.functions", "coding.parameters", "coding.return"],
    },
    "coding.debugging": {
        "title": "Debugging",
        "prerequisites": ["coding.loops", "coding.conditions"],
    },

    # ════════════════════════════════════════════════════════════════════════════
    # C PROGRAMMING LANGUAGE SKILLS
    # ════════════════════════════════════════════════════════════════════════════
    "c.variables": {
        "title": "C variables and types",
        "prerequisites": ["coding.variables", "coding.types"],
    },
    "c.operators": {
        "title": "C operators",
        "prerequisites": ["coding.expressions"],
    },
    "c.conditionals": {
        "title": "C conditionals",
        "prerequisites": ["coding.conditions"],
    },
    "c.loops": {
        "title": "C loops",
        "prerequisites": ["coding.loops", "c.conditionals"],
    },
    "c.functions": {
        "title": "C functions",
        "prerequisites": ["coding.functions", "coding.parameters", "coding.return", "c.variables"],
    },
    "c.arrays_c": {
        "title": "C arrays",
        "prerequisites": ["c.loops", "c.variables"],
    },
    "c.strings_c": {
        "title": "C strings",
        "prerequisites": ["c.arrays_c", "c.pointers"],
    },
    "c.pointers": {
        "title": "C pointers",
        "prerequisites": ["coding.memory_model", "c.variables"],
    },
    "c.memory_addresses": {
        "title": "C memory addresses",
        "prerequisites": ["c.pointers"],
    },
    "c.dynamic_memory": {
        "title": "C dynamic memory",
        "prerequisites": ["c.memory_addresses"],
    },
    "c.structs": {
        "title": "C structs",
        "prerequisites": ["c.variables", "c.pointers"],
    },
    "c.file_io_c": {
        "title": "C file I/O",
        "prerequisites": ["c.functions", "c.structs"],
    },
    "c.preprocessor": {
        "title": "C preprocessor",
        "prerequisites": ["c.variables"],
    },
    "c.bitwise_operations_c": {
        "title": "C bitwise operations",
        "prerequisites": ["coding.expressions", "c.operators"],
    },
    "c.type_casting_c": {
        "title": "C type casting",
        "prerequisites": ["coding.types", "c.variables"],
    },
    "c.undefined_behavior": {
        "title": "C undefined behavior",
        "prerequisites": ["c.pointers", "c.arrays_c", "c.dynamic_memory"],
    },

    # ════════════════════════════════════════════════════════════════════════════
    # C++ PROGRAMMING LANGUAGE SKILLS
    # ════════════════════════════════════════════════════════════════════════════
    "cpp.classes_objects": {
        "title": "C++ classes and objects",
        "prerequisites": ["coding.classes", "coding.encapsulation", "c.functions"],
    },
    "cpp.inheritance": {
        "title": "C++ inheritance",
        "prerequisites": ["cpp.classes_objects", "coding.inheritance"],
    },
    "cpp.polymorphism": {
        "title": "C++ polymorphism",
        "prerequisites": ["cpp.inheritance", "coding.polymorphism"],
    },
    "cpp.encapsulation": {
        "title": "C++ encapsulation",
        "prerequisites": ["cpp.classes_objects", "coding.encapsulation"],
    },
    "cpp.constructors_destructors": {
        "title": "C++ constructors and destructors",
        "prerequisites": ["cpp.classes_objects"],
    },
    "cpp.operator_overloading": {
        "title": "C++ operator overloading",
        "prerequisites": ["cpp.classes_objects"],
    },
    "cpp.templates": {
        "title": "C++ templates",
        "prerequisites": ["cpp.classes_objects", "coding.functions"],
    },
    "cpp.stl_containers": {
        "title": "C++ STL containers",
        "prerequisites": ["cpp.classes_objects", "coding.lists"],
    },
    "cpp.stl_algorithms": {
        "title": "C++ STL algorithms",
        "prerequisites": ["cpp.stl_containers"],
    },
    "cpp.object_lifetime": {
        "title": "C++ object lifetime",
        "prerequisites": ["cpp.constructors_destructors"],
    },
    "cpp.move_semantics": {
        "title": "C++ move semantics",
        "prerequisites": ["cpp.object_lifetime"],
    },
    "cpp.smart_pointers": {
        "title": "C++ smart pointers",
        "prerequisites": ["cpp.move_semantics", "c.pointers"],
    },
    "cpp.namespaces": {
        "title": "C++ namespaces",
        "prerequisites": ["cpp.classes_objects"],
    },
    "cpp.exception_handling_cpp": {
        "title": "C++ exception handling",
        "prerequisites": ["cpp.classes_objects"],
    },

    # ════════════════════════════════════════════════════════════════════════════
    # PYTHON PROGRAMMING LANGUAGE SKILLS
    # ════════════════════════════════════════════════════════════════════════════
    "python.variables": {
        "title": "Python variables",
        "prerequisites": ["coding.variables", "coding.types"],
    },
    "python.mutable_immutable": {
        "title": "Python mutability",
        "prerequisites": ["python.variables"],
    },
    "python.object_references": {
        "title": "Python object references",
        "prerequisites": ["python.mutable_immutable"],
    },
    "python.decorators": {
        "title": "Python decorators",
        "prerequisites": ["python.functions", "coding.functions"],
    },
    "python.iterators": {
        "title": "Python iterators",
        "prerequisites": ["python.lists", "python.loops"],
    },
    "python.generators": {
        "title": "Python generators",
        "prerequisites": ["python.functions", "python.iterators"],
    },
    "python.context_managers": {
        "title": "Python context managers",
        "prerequisites": ["python.functions", "python.variables"],
    },
    "python.list_comprehensions": {
        "title": "Python list comprehensions",
        "prerequisites": ["coding.lists", "coding.loops"],
    },
    "python.dunder_methods": {
        "title": "Python dunder methods",
        "prerequisites": ["python.oop_classes"],
    },
    "python.multiple_inheritance": {
        "title": "Python multiple inheritance",
        "prerequisites": ["python.inheritance"],
    },
    "python.garbage_collection": {
        "title": "Python garbage collection",
        "prerequisites": ["python.object_references", "coding.memory_model"],
    },
    "python.gil": {
        "title": "Python GIL",
        "prerequisites": ["python.garbage_collection"],
    },
    "python.pip_modules": {
        "title": "Python pip modules",
        "prerequisites": ["coding.modules"],
    },
    "python.virtual_environments": {
        "title": "Python virtual environments",
        "prerequisites": ["python.pip_modules"],
    },
    "python.functions": {
        "title": "Python functions",
        "prerequisites": ["coding.functions", "coding.parameters", "coding.return"],
    },
    "python.lists": {
        "title": "Python lists",
        "prerequisites": ["coding.lists"],
    },
    "python.dicts": {
        "title": "Python dictionaries",
        "prerequisites": ["coding.dictionaries"],
    },
    "python.sets": {
        "title": "Python sets",
        "prerequisites": ["coding.sets"],
    },
    "python.strings": {
        "title": "Python strings",
        "prerequisites": ["coding.strings"],
    },
    "python.conditionals": {
        "title": "Python conditionals",
        "prerequisites": ["coding.conditions"],
    },
    "python.loops": {
        "title": "Python loops",
        "prerequisites": ["coding.loops"],
    },
    "python.scope": {
        "title": "Python scope",
        "prerequisites": ["coding.scope"],
    },
    "python.expressions": {
        "title": "Python expressions",
        "prerequisites": ["coding.expressions"],
    },
    "python.comparisons": {
        "title": "Python comparisons",
        "prerequisites": ["coding.comparisons"],
    },
    "python.boolean": {
        "title": "Python boolean logic",
        "prerequisites": ["coding.boolean"],
    },
    "python.branching": {
        "title": "Python branching",
        "prerequisites": ["python.conditionals"],
    },
    "python.while": {
        "title": "Python while loops",
        "prerequisites": ["coding.while"],
    },
    "python.for_loops": {
        "title": "Python for loops",
        "prerequisites": ["coding.for_loops"],
    },
    "python.nested_loops": {
        "title": "Python nested loops",
        "prerequisites": ["coding.nested_loops"],
    },
    "python.loop_control": {
        "title": "Python loop control",
        "prerequisites": ["coding.loop_control"],
    },
    "python.arrays": {
        "title": "Python arrays",
        "prerequisites": ["coding.arrays"],
    },
    "python.return_values": {
        "title": "Python return values",
        "prerequisites": ["coding.return_values"],
    },
    "python.composition": {
        "title": "Python composition",
        "prerequisites": ["coding.composition"],
    },
    "python.dictionaries": {
        "title": "Python dictionaries",
        "prerequisites": ["coding.dictionaries"],
    },
    "python.data_organization": {
        "title": "Python data organization",
        "prerequisites": ["coding.data_organization"],
    },
    "python.collections": {
        "title": "Python collections",
        "prerequisites": ["coding.collections"],
    },
    "python.oop_classes": {
        "title": "Python OOP classes",
        "prerequisites": ["coding.classes"],
    },
    "python.inheritance": {
        "title": "Python inheritance",
        "prerequisites": ["coding.inheritance"],
    },
    "python.oop": {
        "title": "Python OOP concepts",
        "prerequisites": ["coding.oop"],
    },
    "python.recursion": {
        "title": "Python recursion",
        "prerequisites": ["coding.recursion"],
    },
    "python.debugging": {
        "title": "Python debugging",
        "prerequisites": ["coding.debugging"],
    },

    # ════════════════════════════════════════════════════════════════════════════
    # JAVA PROGRAMMING LANGUAGE SKILLS
    # ════════════════════════════════════════════════════════════════════════════
    "java.jvm_architecture": {
        "title": "Java JVM architecture",
        "prerequisites": ["coding.memory_model"],
    },
    "java.bytecode": {
        "title": "Java bytecode",
        "prerequisites": ["java.jvm_architecture"],
    },
    "java.jre_jdk": {
        "title": "Java JRE/JDK",
        "prerequisites": ["java.jvm_architecture"],
    },
    "java.classes_objects_java": {
        "title": "Java classes and objects",
        "prerequisites": ["coding.classes", "coding.encapsulation"],
    },
    "java.inheritance_java": {
        "title": "Java inheritance",
        "prerequisites": ["java.classes_objects_java", "coding.inheritance"],
    },
    "java.interfaces": {
        "title": "Java interfaces",
        "prerequisites": ["java.classes_objects_java"],
    },
    "java.abstract_classes": {
        "title": "Java abstract classes",
        "prerequisites": ["java.classes_objects_java"],
    },
    "java.method_overloading": {
        "title": "Java method overloading",
        "prerequisites": ["java.classes_objects_java"],
    },
    "java.method_overriding": {
        "title": "Java method overriding",
        "prerequisites": ["java.inheritance_java"],
    },
    "java.exception_handling_java": {
        "title": "Java exception handling",
        "prerequisites": ["java.classes_objects_java"],
    },
    "java.collections_framework": {
        "title": "Java collections framework",
        "prerequisites": ["coding.lists", "coding.dictionaries", "coding.sets"],
    },
    "java.streams_lambda": {
        "title": "Java streams and lambda",
        "prerequisites": ["java.collections_framework"],
    },
    "java.multithreading": {
        "title": "Java multithreading",
        "prerequisites": ["java.classes_objects_java"],
    },
    "java.garbage_collection_java": {
        "title": "Java garbage collection",
        "prerequisites": ["java.jvm_architecture", "coding.memory_model"],
    },
    "java.access_modifiers": {
        "title": "Java access modifiers",
        "prerequisites": ["java.classes_objects_java"],
    },
    "java.static_keyword": {
        "title": "Java static keyword",
        "prerequisites": ["java.classes_objects_java"],
    },
    "java.final_keyword": {
        "title": "Java final keyword",
        "prerequisites": ["java.classes_objects_java"],
    },
    "java.strings": {
        "title": "Java strings",
        "prerequisites": ["coding.strings"],
    },
    "java.arrays": {
        "title": "Java arrays",
        "prerequisites": ["coding.arrays"],
    },
    "java.packages": {
        "title": "Java packages",
        "prerequisites": ["java.classes_objects_java"],
    },

    # ═════════════════════════════════════════════════════════════════════════════
    # DATA STRUCTURES AND ALGORITHMS (DSA) SKILLS
    # ════════════════════════════════════════════════════════════════════════════
    # Foundations
    "dsa.complexity": {
        "title": "Time and Space Complexity",
        "prerequisites": ["coding.loops", "coding.functions"],
    },
    "dsa.big_o": {
        "title": "Big O Notation",
        "prerequisites": ["dsa.complexity"],
    },
    "dsa.recursion": {
        "title": "Recursion",
        "prerequisites": ["coding.functions", "coding.parameters", "coding.return"],
    },
    # Arrays and strings
    "dsa.arrays": {
        "title": "Arrays",
        "prerequisites": ["coding.arrays"],
    },
    "dsa.strings": {
        "title": "Strings",
        "prerequisites": ["coding.strings"],
    },
    "dsa.two_pointers": {
        "title": "Two Pointers",
        "prerequisites": ["dsa.arrays"],
    },
    "dsa.sliding_window": {
        "title": "Sliding Window",
        "prerequisites": ["dsa.arrays", "dsa.two_pointers"],
    },
    "dsa.prefix_sums": {
        "title": "Prefix Sums",
        "prerequisites": ["dsa.arrays"],
    },
    # Searching and sorting
    "dsa.linear_search": {
        "title": "Linear Search",
        "prerequisites": ["dsa.arrays"],
    },
    "dsa.binary_search": {
        "title": "Binary Search",
        "prerequisites": ["dsa.arrays", "dsa.complexity"],
    },
    "dsa.sorting_basic": {
        "title": "Basic Sorting (Bubble, Selection, Insertion)",
        "prerequisites": ["dsa.arrays", "dsa.complexity"],
    },
    "dsa.sorting_efficient": {
        "title": "Efficient Sorting (Merge, Quick)",
        "prerequisites": ["dsa.sorting_basic", "dsa.recursion", "dsa.complexity"],
    },
    # Linked lists
    "dsa.linked_list_singly": {
        "title": "Singly Linked List",
        "prerequisites": ["coding.variables", "coding.memory_model"],
    },
    "dsa.linked_list_doubly": {
        "title": "Doubly Linked List",
        "prerequisites": ["dsa.linked_list_singly"],
    },
    "dsa.linked_list_circular": {
        "title": "Circular Linked List",
        "prerequisites": ["dsa.linked_list_singly"],
    },
    # Stacks and queues
    "dsa.stack": {
        "title": "Stack",
        "prerequisites": ["dsa.arrays", "dsa.linked_list_singly"],
    },
    "dsa.queue": {
        "title": "Queue",
        "prerequisites": ["dsa.arrays", "dsa.linked_list_singly"],
    },
    "dsa.deque": {
        "title": "Deque",
        "prerequisites": ["dsa.queue", "dsa.stack"],
    },
    # Trees
    "dsa.binary_tree": {
        "title": "Binary Tree",
        "prerequisites": ["dsa.linked_list_singly", "coding.recursion"],
    },
    "dsa.binary_search_tree": {
        "title": "Binary Search Tree",
        "prerequisites": ["dsa.binary_tree", "dsa.binary_search"],
    },
    "dsa.binary_heap": {
        "title": "Binary Heap",
        "prerequisites": ["dsa.binary_tree", "dsa.complexity"],
    },
    "dsa.trie": {
        "title": "Trie",
        "prerequisites": ["dsa.binary_tree", "dsa.strings"],
    },
    # Graphs
    "dsa.graph_traversal": {
        "title": "Graph Traversal (BFS/DFS)",
        "prerequisites": ["dsa.binary_tree", "dsa.stack", "dsa.queue"],
    },
    "dsa.shortest_path": {
        "title": "Shortest Path Algorithms",
        "prerequisites": ["dsa.graph_traversal", "dsa.complexity"],
    },
    "dsa.topological_sort": {
        "title": "Topological Sort",
        "prerequisites": ["dsa.graph_traversal", "dsa.stack"],
    },
    "dsa.disjoint_set": {
        "title": "Disjoint Set Union (Union-Find)",
        "prerequisites": ["dsa.arrays"],
    },
    # Algorithm patterns
    "dsa.greedy": {
        "title": "Greedy Algorithms",
        "prerequisites": ["dsa.sorting_efficient", "dsa.complexity"],
    },
    "dsa.dynamic_programming": {
        "title": "Dynamic Programming",
        "prerequisites": ["dsa.recursion", "dsa.invariants", "dsa.complexity"],
    },
    "dsa.bit_manipulation": {
        "title": "Bit Manipulation",
        "prerequisites": ["coding.expressions"],
    },
    "dsa.mathematical": {
        "title": "Mathematical Algorithms",
        "prerequisites": ["coding.expressions"],
    },
    "dsa.mixed_problems": {
        "title": "Mixed and Unfamiliar Problems",
        "prerequisites": ["dsa.dynamic_programming", "dsa.greedy", "dsa.graph_traversal"],
    },
    # Supporting concepts
    "dsa.invariants": {
        "title": "Loop Invariants",
        "prerequisites": ["computational_thinking.invariants"],
    },
    # ════════════════════════════════════════════════════════════════════════════
    # QUANTITATIVE APTITUDE SKILLS
    # ════════════════════════════════════════════════════════════════════════════
    "aptitude.number_systems": {
        "title": "Number Systems",
        "prerequisites": ["coding.arithmetic_expressions"],
    },
    "aptitude.simplification": {
        "title": "Simplification",
        "prerequisites": ["aptitude.number_systems", "coding.arithmetic_expressions"],
    },
    "aptitude.percentages": {
        "title": "Percentages",
        "prerequisites": ["aptitude.simplification"],
    },
    "aptitude.profit_loss": {
        "title": "Profit and Loss",
        "prerequisites": ["aptitude.percentages"],
    },
    "aptitude.ratio_proportion": {
        "title": "Ratio and Proportion",
        "prerequisites": ["aptitude.simplification"],
    },
    "aptitude.averages": {
        "title": "Averages",
        "prerequisites": ["aptitude.simplification"],
    },
    "aptitude.mixtures_allegations": {
        "title": "Mixtures and Allegations",
        "prerequisites": ["aptitude.ratio_proportion", "aptitude.averages"],
    },
    "aptitude.simple_interest": {
        "title": "Simple Interest",
        "prerequisites": ["aptitude.percentages"],
    },
    "aptitude.compound_interest": {
        "title": "Compound Interest",
        "prerequisites": ["aptitude.simple_interest", "aptitude.percentages"],
    },
    "aptitude.time_work": {
        "title": "Time and Work",
        "prerequisites": ["aptitude.ratio_proportion", "aptitude.averages"],
    },
    "aptitude.pipes_cisterns": {
        "title": "Pipes and Cisterns",
        "prerequisites": ["aptitude.time_work"],
    },
    "aptitude.speed_time_distance": {
        "title": "Speed, Time and Distance",
        "prerequisites": ["aptitude.arithmetic_expressions"],
    },
    "aptitude.trains_boats_streams": {
        "title": "Trains, Boats and Streams",
        "prerequisites": ["aptitude.speed_time_distance"],
    },
    "aptitude.ages": {
        "title": "Problems on Ages",
        "prerequisites": ["aptitude.arithmetic_expressions"],
    },
    "aptitude.algebra": {
        "title": "Algebra",
        "prerequisites": ["coding.arithmetic_expressions"],
    },
    "aptitude.geometry": {
        "title": "Geometry",
        "prerequisites": ["aptitude.arithmetic_expressions"],
    },
    "aptitude.mensuration": {
        "title": "Mensuration",
        "prerequisites": ["aptitude.geometry"],
    },
    "aptitude.permutations_combinations": {
        "title": "Permutations and Combinations",
        "prerequisites": ["aptitude.numbers_systems"],
    },
    "aptitude.probability": {
        "title": "Probability",
        "prerequisites": ["aptitude.permutations_combinations"],
    },
    "aptitude.data_interpretation": {
        "title": "Data Interpretation",
        "prerequisites": ["aptitude.percentages", "aptitude.averages"],
    },
    # ════════════════════════════════════════════════════════════════════════════
    # LOGICAL REASONING SKILLS
    # ════════════════════════════════════════════════════════════════════════════
    "reasoning.number_series": {
        "title": "Number Series",
        "prerequisites": ["coding.arithmetic_expressions"],
    },
    "reasoning.letter_series": {
        "title": "Letter Series",
        "prerequisites": ["reasoning.number_series"],
    },
    "reasoning.analogies": {
        "title": "Analogies",
        "prerequisites": ["coding.abstraction"],
    },
    "reasoning.classification": {
        "title": "Classification",
        "prerequisites": ["coding.abstraction"],
    },
    "reasoning.coding_decoding": {
        "title": "Coding and Decoding",
        "prerequisites": ["coding.pattern_recognition"],
    },
    "reasoning.blood_relations": {
        "title": "Blood Relations",
        "prerequisites": ["computational_thinking.pattern_recognition"],
    },
    "reasoning.direction_sense": {
        "title": "Direction Sense",
        "prerequisites": ["coding.arithmetic_expressions"],
    },
    "reasoning.ranking_ordering": {
        "title": "Ranking and Ordering",
        "prerequisites": ["coding.arithmetic_expressions"],
    },
    "reasoning.seating_arrangements": {
        "title": "Seating Arrangements",
        "prerequisites": ["reasoning.ranking_ordering"],
    },
    "reasoning.syllogisms": {
        "title": "Syllogisms",
        "prerequisites": ["coding.boolean_logic"],
    },
    "reasoning.logical_deductions": {
        "title": "Logical Deductions",
        "prerequisites": ["coding.boolean_logic", "reasoning.syllogisms"],
    },
    "reasoning.data_sufficiency": {
        "title": "Data Sufficiency",
        "prerequisites": ["coding.boolean_logic"],
    },
    "reasoning.clocks_calendars": {
        "title": "Clocks and Calendars",
        "prerequisites": ["coding.arithmetic_expressions"],
    },
    "reasoning.logical_puzzles": {
        "title": "Logical Puzzles",
        "prerequisites": ["coding.pattern_recognition"],
    },
    "reasoning.input_output": {
        "title": "Input-Output Reasoning",
        "prerequisites": ["coding.pattern_recognition"],
    },
    "reasoning.nonverbal_reasoning": {
        "title": "Nonverbal Reasoning",
        "prerequisites": ["coding.pattern_recognition"],
    },
    # ════════════════════════════════════════════════════════════════════════════
    # PSEUDOCODE SKILLS
    # ════════════════════════════════════════════════════════════════════════════
    "pseudocode.variables_state": {
        "title": "Pseudocode Variables and State",
        "prerequisites": ["computational_thinking.variables_state"],
    },
    "pseudocode.arithmetic_expressions": {
        "title": "Pseudocode Arithmetic Expressions",
        "prerequisites": ["coding.arithmetic_expressions"],
    },
    "pseudocode.comparisons_conditions": {
        "title": "Pseudocode Comparisons and Conditions",
        "prerequisites": ["coding.comparisons_conditions"],
    },
    "pseudocode.boolean_logic": {
        "title": "Pseudocode Boolean Logic",
        "prerequisites": ["coding.boolean_logic"],
    },
    "pseudocode.conditional_execution": {
        "title": "Pseudocode Conditional Execution",
        "prerequisites": ["pseudocode.comparisons_conditions", "pseudocode.boolean_logic"],
    },
    "pseudocode.nested_conditions": {
        "title": "Pseudocode Nested Conditions",
        "prerequisites": ["pseudocode.conditional_execution"],
    },
    "pseudocode.iteration": {
        "title": "Pseudocode Iteration",
        "prerequisites": ["coding.loops"],
    },
    "pseudocode.nested_loops": {
        "title": "Pseudocode Nested Loops",
        "prerequisites": ["pseudocode.iteration", "coding.nested_loops"],
    },
    "pseudocode.arrays": {
        "title": "Pseudocode Arrays",
        "prerequisites": ["coding.arrays"],
    },
    "pseudocode.strings": {
        "title": "Pseudocode Strings",
        "prerequisites": ["coding.strings"],
    },
    "pseudocode.functions": {
        "title": "Pseudocode Functions",
        "prerequisites": ["coding.functions"],
    },
    "pseudocode.recursion": {
        "title": "Pseudocode Recursion",
        "prerequisites": ["coding.recursion"],
    },
    "pseudocode.bitwise": {
        "title": "Pseudocode Bitwise Operations",
        "prerequisites": ["coding.expressions"],
    },
    "pseudocode.output_prediction": {
        "title": "Pseudocode Output Prediction",
        "prerequisites": ["pseudocode.sequential_execution", "pseudocode.variables_state"],
    },
    "pseudocode.dry_running": {
        "title": "Pseudocode Dry Running",
        "prerequisites": ["computational_thinking.dry_running"],
    },
    "pseudocode.bug_identification": {
        "title": "Pseudocode Bug Identification",
        "prerequisites": ["coding.debugging"],
    },
    "pseudocode.algorithm_correctness": {
        "title": "Pseudocode Algorithm Correctness",
        "prerequisites": ["computational_thinking.algorithm_correctness"],
    },
    "pseudocode.complexity": {
        "title": "Pseudocode Complexity Analysis",
        "prerequisites": ["computational_thinking.time_space_complexity"],
    },
    "computational_thinking.understanding_problems": {
        "title": "Understanding Problems",
        "prerequisites": [],
    },
    "computational_thinking.inputs_outputs": {
        "title": "Identifying Inputs and Outputs",
        "prerequisites": ["computational_thinking.understanding_problems"],
    },
    "computational_thinking.pattern_recognition": {
        "title": "Pattern Recognition",
        "prerequisites": ["computational_thinking.understanding_problems"],
    },
    "computational_thinking.abstraction": {
        "title": "Abstraction",
        "prerequisites": ["computational_thinking.pattern_recognition"],
    },
    "computational_thinking.algorithmic_thinking": {
        "title": "Algorithmic Thinking",
        "prerequisites": ["computational_thinking.inputs_outputs", "computational_thinking.abstraction"],
    },
    "computational_thinking.sequential_execution": {
        "title": "Sequential Execution",
        "prerequisites": ["computational_thinking.algorithmic_thinking"],
    },
    "computational_thinking.variables_state": {
        "title": "Values, Variables and State",
        "prerequisites": ["computational_thinking.sequential_execution"],
    },
    "computational_thinking.arithmetic_expressions": {
        "title": "Arithmetic Expressions",
        "prerequisites": ["computational_thinking.variables_state"],
    },
    "computational_thinking.boolean_logic": {
        "title": "Boolean Logic",
        "prerequisites": ["computational_thinking.arithmetic_expressions"],
    },
    "computational_thinking.comparisons_conditions": {
        "title": "Comparisons and Conditions",
        "prerequisites": ["computational_thinking.boolean_logic"],
    },
    "computational_thinking.logical_operators": {
        "title": "Logical Operators",
        "prerequisites": ["computational_thinking.comparisons_conditions"],
    },
    "computational_thinking.short_circuit": {
        "title": "Short-Circuit Evaluation",
        "prerequisites": ["computational_thinking.logical_operators"],
    },
    "computational_thinking.decision_making": {
        "title": "Decision-Making",
        "prerequisites": ["computational_thinking.short_circuit"],
    },
    "computational_thinking.iteration": {
        "title": "Iteration and Repetition",
        "prerequisites": ["computational_thinking.decision_making"],
    },
    "computational_thinking.loop_boundaries": {
        "title": "Loop Boundaries",
        "prerequisites": ["computational_thinking.iteration"],
    },
    "computational_thinking.counters_accumulators": {
        "title": "Counters and Accumulators",
        "prerequisites": ["computational_thinking.loop_boundaries"],
    },
    "computational_thinking.nested_iteration": {
        "title": "Nested Iteration",
        "prerequisites": ["computational_thinking.counters_accumulators"],
    },
    "computational_thinking.functions_decomposition": {
        "title": "Functions and Decomposition",
        "prerequisites": ["computational_thinking.nested_iteration"],
    },
    "computational_thinking.parameters_return": {
        "title": "Parameters and Return Values",
        "prerequisites": ["computational_thinking.functions_decomposition"],
    },
    "computational_thinking.scope_state": {
        "title": "Scope and State Changes",
        "prerequisites": ["computational_thinking.parameters_return"],
    },
    "computational_thinking.pseudocode": {
        "title": "Pseudocode",
        "prerequisites": ["computational_thinking.scope_state"],
    },
    "computational_thinking.flowcharts": {
        "title": "Flowcharts",
        "prerequisites": ["computational_thinking.pseudocode"],
    },
    "computational_thinking.dry_running": {
        "title": "Dry Running and Tracing",
        "prerequisites": ["computational_thinking.flowcharts"],
    },
    "computational_thinking.debugging": {
        "title": "Debugging",
        "prerequisites": ["computational_thinking.dry_running"],
    },
    "computational_thinking.test_case_construction": {
        "title": "Test-Case Construction",
        "prerequisites": ["computational_thinking.debugging"],
    },
    "computational_thinking.boundary_conditions": {
        "title": "Boundary Conditions",
        "prerequisites": ["computational_thinking.test_case_construction"],
    },
    "computational_thinking.algorithm_correctness": {
        "title": "Algorithm Correctness",
        "prerequisites": ["computational_thinking.boundary_conditions"],
    },
    "computational_thinking.invariants": {
        "title": "Invariants",
        "prerequisites": ["computational_thinking.algorithm_correctness"],
    },
    "computational_thinking.time_space_complexity": {
        "title": "Introductory Time and Space Complexity",
        "prerequisites": ["computational_thinking.nested_iteration", "computational_thinking.invariants"],
    },
    "computational_thinking.comparing_alternatives": {
        "title": "Comparing Alternative Solutions",
        "prerequisites": ["computational_thinking.time_space_complexity"],
    },
    "computational_thinking.applying_to_unfamiliar": {
        "title": "Applying Computational Thinking to Unfamiliar Problems",
        "prerequisites": ["computational_thinking.comparing_alternatives"],
    },
}


def validate_prerequisite_graph(
    graph: Mapping[str, Mapping[str, Any]] = SKILL_PREREQUISITES,
) -> List[str]:
    """Return graph integrity errors (unknown references and dependency cycles)."""
    errors: List[str] = []
    for skill, definition in graph.items():
        for prerequisite in definition.get("prerequisites", []):
            if prerequisite not in graph:
                errors.append(f"{skill} references unknown prerequisite {prerequisite}")

    visiting: Set[str] = set()
    visited: Set[str] = set()

    def visit(skill: str, trail: List[str]) -> None:
        if skill in visiting:
            errors.append("dependency cycle: " + " -> ".join(trail + [skill]))
            return
        if skill in visited:
            return
        visiting.add(skill)
        for prerequisite in graph.get(skill, {}).get("prerequisites", []):
            if prerequisite in graph:
                visit(prerequisite, trail + [skill])
        visiting.remove(skill)
        visited.add(skill)

    for skill in graph:
        visit(skill, [])
    return errors


def _ordered_prerequisites(target_skill_id: str) -> List[str]:
    ordered: List[str] = []
    visited: Set[str] = set()
    visiting: Set[str] = set()

    def visit(skill: str) -> None:
        if skill in visiting:
            raise ValueError(f"Prerequisite cycle detected at {skill}")
        if skill in visited:
            return
        visiting.add(skill)
        for prerequisite in SKILL_PREREQUISITES.get(skill, {}).get("prerequisites", []):
            if prerequisite not in SKILL_PREREQUISITES:
                raise ValueError(f"Unknown prerequisite {prerequisite} for {skill}")
            visit(prerequisite)
            if prerequisite not in ordered:
                ordered.append(prerequisite)
        visiting.remove(skill)
        visited.add(skill)

    visit(target_skill_id)
    return ordered


def build_prerequisite_plan(
    target_skill_id: str,
    evidence: Mapping[str, Mapping[str, Any]] | None = None,
    *,
    mastery_threshold: float = MASTERY_THRESHOLD,
    min_attempts: int = MIN_INDEPENDENT_ATTEMPTS,
) -> Dict[str, Any]:
    """Explain whether a target can be taught and what to assess or repair first.

    Evidence shape: {canonical_skill_id: {score, total_attempts}}.
    Unassessed prerequisites are surfaced for diagnostics; they are not
    represented as known weaknesses.
    """
    definition = SKILL_PREREQUISITES.get(target_skill_id)
    if not definition:
        return {
            "target_skill_id": target_skill_id,
            "target_title": target_skill_id,
            "status": "unknown_skill",
            "prerequisites": [],
            "next_action": "map_curriculum_skill",
        }

    graph_errors = validate_prerequisite_graph()
    if graph_errors:
        return {
            "target_skill_id": target_skill_id,
            "target_title": definition["title"],
            "status": "invalid_graph",
            "next_action": "repair_curriculum_graph",
            "graph_errors": graph_errors,
            "prerequisites": [],
        }

    evidence = evidence or {}
    items: List[Dict[str, Any]] = []
    for skill_id in _ordered_prerequisites(target_skill_id):
        item = evidence.get(skill_id) or {}
        attempts = max(0, int(item.get("total_attempts", 0) or 0))
        score = float(item.get("score", 0) or 0)
        if attempts < min_attempts:
            status = "not_assessed"
        elif score < mastery_threshold:
            status = "needs_review"
        else:
            status = "ready"
        items.append({
            "skill_id": skill_id,
            "title": SKILL_PREREQUISITES[skill_id]["title"],
            "status": status,
            "score": round(score, 1) if attempts else None,
            "attempts": attempts,
        })

    blockers = [item for item in items if item["status"] != "ready"]
    if any(item["status"] == "needs_review" for item in blockers):
        next_action = "teach_and_reassess"
        status = "prerequisite_gap"
    elif blockers:
        next_action = "diagnostic_assessment"
        status = "prerequisites_unassessed"
    else:
        next_action = "teach_target"
        status = "ready"

    return {
        "target_skill_id": target_skill_id,
        "target_title": definition["title"],
        "status": status,
        "next_action": next_action,
        "mastery_threshold": mastery_threshold,
        "minimum_independent_attempts": min_attempts,
        "prerequisites": items,
        "blockers": [item["skill_id"] for item in blockers],
    }



def aggregate_prerequisite_evidence(
    events: List[Mapping[str, Any]],
) -> Dict[str, Dict[str, Any]]:
    """Aggregate latest outcomes per distinct question into skill evidence.

    Callers must provide persisted server-graded events ordered newest first.
    """
    from collections import defaultdict

    grouped: Dict[str, Dict[str, float]] = defaultdict(dict)
    for event in events:
        skill_id = str(event.get("skill_id") or "")
        question_id = str(event.get("question_id") or "")
        if not skill_id or not question_id:
            continue
        grouped[skill_id].setdefault(
            question_id, float(event.get("score", 0) or 0)
        )

    evidence: Dict[str, Dict[str, Any]] = {}
    for skill_id, question_scores in grouped.items():
        scores = list(question_scores.values())
        evidence[skill_id] = {
            "score": sum(scores) / len(scores) if scores else 0,
            "total_attempts": len(scores),
        }
    return evidence


async def get_user_prerequisite_learning_step(
    user_id: str,
    target_skill_id: str,
) -> Dict[str, Any]:
    """Build the next teach/diagnose/reassess step from persisted quiz evidence.

    Only distinct, persisted question-bank events count as independent
    attempts. Lesson completion, XP and broad subject scores cannot certify
    prerequisite mastery.
    """
    from app.database import get_session
    from app.repositories.learning import LearningAttemptRepository
    from uuid import UUID

    async with get_session() as session:
        repo = LearningAttemptRepository(session)
        evidence_rows = await repo.get_practice_evidence_by_user(
            UUID(user_id), limit=5000
        )
    evidence = aggregate_prerequisite_evidence(evidence_rows)

    plan = build_prerequisite_plan(target_skill_id, evidence)
    if plan.get("status") in {"unknown_skill", "invalid_graph"}:
        return {"plan": plan, "next_step": None}

    blocker = next(
        (item for item in plan.get("prerequisites", []) if item["status"] != "ready"),
        None,
    )
    if blocker is None:
        return {
            "plan": plan,
            "next_step": {
                "kind": "teach_target",
                "skill_id": target_skill_id,
                "title": plan["target_title"],
                "content_status": "find_curriculum_lesson",
            },
        }

    step_kind = (
        "teach_and_reassess"
        if blocker["status"] == "needs_review"
        else "diagnostic_assessment"
    )
    lesson = None
    lesson_id = None
    try:
        from app.data.worlds_data import WORLD_REGISTRY
        from app.services.curriculum_quality import score_lesson_content
        from app.services.skill_taxonomy import canonical_skill_id
        from app.services.study_engine import _get_lesson_content

        for world in WORLD_REGISTRY.values():
            for town in world.towns:
                for level in town.levels:
                    canonical = str(getattr(level, "canonical_skill", "") or "")
                    if canonical_skill_id(canonical) != blocker["skill_id"]:
                        continue
                    candidate = _get_lesson_content(level.id)
                    if not candidate:
                        continue
                    quality = score_lesson_content(candidate)
                    if quality["status"] == "ready":
                        lesson = candidate
                        lesson_id = level.id
                        break
                if lesson:
                    break
            if lesson:
                break
    except Exception:
        lesson = None

    next_step: Dict[str, Any] = {
        "kind": step_kind,
        "skill_id": blocker["skill_id"],
        "title": blocker["title"],
        "reason": (
            "Your persisted results show this prerequisite needs reinforcement."
            if blocker["status"] == "needs_review"
            else "We need to check this prerequisite before moving ahead."
        ),
        "required_evidence": {
            "minimum_distinct_questions": MIN_INDEPENDENT_ATTEMPTS,
            "mastery_score": MASTERY_THRESHOLD,
        },
        "content_status": "ready" if lesson else "lesson_authoring_required",
    }
    if lesson:
        next_step["lesson_id"] = lesson_id
        next_step["lesson"] = lesson

    return {"plan": plan, "next_step": next_step}


async def SKILL_PREREQUISITES_stub(user_id: str) -> dict:
    """Stub for SKILL_PREREQUISITES."""
    return {"user_id": user_id}
