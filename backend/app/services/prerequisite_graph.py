"""Deterministic prerequisite-aware learning plans.

The graph is deliberately explicit and conservative: missing evidence is
"not_assessed", never silently treated as mastery. Evidence must be supplied
by a trusted server-side assessment aggregator.
"""
from __future__ import annotations

from typing import Any, Dict, Iterable, List, Mapping, Set
from app.services.skill_taxonomy import graph_skill_id, is_canonical


MASTERY_THRESHOLD = 70.0
MIN_INDEPENDENT_ATTEMPTS = 3

SKILL_PREREQUISITES: Dict[str, Dict[str, Any]] = {
    "coding.variables": {
        "title": "Variables and assignment",
        "prerequisites": []
    },
    "coding.types": {
        "title": "Data types",
        "prerequisites": []
    },
    "coding.conditions": {
        "title": "Conditions and Boolean logic",
        "prerequisites": []
    },
    "cs_fundamentals.databases": {
        "title": "Database fundamentals",
        "prerequisites": []
    },
    "system_design.caching": {
        "title": "Caching fundamentals",
        "prerequisites": []
    },
    "coding.functions": {
        "title": "Functions and scope",
        "prerequisites": [
            "coding.conditions",
            "coding.types",
            "coding.variables"
        ]
    },
    "coding.parameters": {
        "title": "Function parameters",
        "prerequisites": [
            "coding.types",
            "coding.variables"
        ]
    },
    "coding.return": {
        "title": "Return values",
        "prerequisites": [
            "coding.conditions",
            "coding.functions"
        ]
    },
    "coding.return_values": {
        "title": "Return values",
        "prerequisites": [
            "coding.return"
        ]
    },
    "coding.loops": {
        "title": "Loops and iteration",
        "prerequisites": [
            "coding.conditions",
            "coding.variables"
        ]
    },
    "coding.lists": {
        "title": "Lists and arrays",
        "prerequisites": [
            "coding.loops",
            "coding.variables"
        ]
    },
    "dsa.recursion": {
        "title": "Recursion",
        "prerequisites": [
            "coding.conditions",
            "coding.functions",
            "coding.parameters",
            "coding.return"
        ]
    },
    "dsa.backtracking": {
        "title": "Backtracking",
        "prerequisites": [
            "coding.conditions",
            "dsa.recursion"
        ]
    },
    "dsa.arrays": {
        "title": "Arrays",
        "prerequisites": [
            "coding.arrays",
            "coding.loops",
            "coding.variables"
        ]
    },
    "dsa.trees": {
        "title": "Trees",
        "prerequisites": [
            "dsa.arrays",
            "dsa.recursion"
        ]
    },
    "dsa.graph": {
        "title": "Graph fundamentals",
        "prerequisites": [
            "dsa.arrays",
            "dsa.trees"
        ]
    },
    "dsa.bfs": {
        "title": "Breadth-first search",
        "prerequisites": [
            "dsa.graph"
        ]
    },
    "dsa.dfs": {
        "title": "Depth-first search",
        "prerequisites": [
            "dsa.graph",
            "dsa.recursion"
        ]
    },
    "dsa.dp": {
        "title": "Dynamic programming",
        "prerequisites": [
            "dsa.arrays",
            "dsa.complexity",
            "dsa.invariants",
            "dsa.recursion"
        ]
    },
    "cs_fundamentals.complexity": {
        "title": "Complexity analysis",
        "prerequisites": [
            "coding.loops",
            "dsa.arrays"
        ]
    },
    "system_design.scalability": {
        "title": "Scalability",
        "prerequisites": [
            "cs_fundamentals.databases",
            "system_design.caching"
        ]
    },
    "coding.memory_model": {
        "title": "Memory model",
        "prerequisites": [
            "coding.types",
            "coding.variables"
        ]
    },
    "coding.scope": {
        "title": "Variable scope",
        "prerequisites": [
            "coding.functions",
            "coding.variables"
        ]
    },
    "coding.expressions": {
        "title": "Arithmetic expressions",
        "prerequisites": [
            "coding.types",
            "coding.variables"
        ]
    },
    "coding.comparisons": {
        "title": "Comparisons",
        "prerequisites": [
            "coding.expressions"
        ]
    },
    "coding.boolean": {
        "title": "Boolean logic",
        "prerequisites": [
            "coding.comparisons"
        ]
    },
    "coding.strings": {
        "title": "String methods",
        "prerequisites": [
            "coding.types",
            "coding.variables"
        ]
    },
    "coding.composition": {
        "title": "Composition",
        "prerequisites": [
            "coding.classes"
        ]
    },
    "coding.dictionaries": {
        "title": "Dictionaries",
        "prerequisites": [
            "coding.lists"
        ]
    },
    "coding.data_organization": {
        "title": "Data organization",
        "prerequisites": [
            "coding.dictionaries",
            "coding.lists"
        ]
    },
    "coding.collections": {
        "title": "Collections",
        "prerequisites": [
            "coding.dictionaries",
            "coding.lists",
            "coding.sets"
        ]
    },
    "coding.files": {
        "title": "File I/O",
        "prerequisites": [
            "coding.functions"
        ]
    },
    "coding.modules": {
        "title": "Modules and imports",
        "prerequisites": [
            "coding.files"
        ]
    },
    "coding.sets": {
        "title": "Sets",
        "prerequisites": [
            "coding.lists"
        ]
    },
    "coding.while": {
        "title": "While loops",
        "prerequisites": [
            "coding.loops"
        ]
    },
    "coding.for_loops": {
        "title": "For loops",
        "prerequisites": [
            "coding.loops"
        ]
    },
    "coding.nested_loops": {
        "title": "Nested loops",
        "prerequisites": [
            "coding.for_loops"
        ]
    },
    "coding.loop_control": {
        "title": "Loop control",
        "prerequisites": [
            "coding.loops"
        ]
    },
    "coding.arrays": {
        "title": "Arrays",
        "prerequisites": [
            "coding.lists"
        ]
    },
    "coding.classes": {
        "title": "Classes",
        "prerequisites": [
            "coding.functions",
            "coding.variables"
        ]
    },
    "coding.inheritance": {
        "title": "Inheritance",
        "prerequisites": [
            "coding.classes"
        ]
    },
    "coding.polymorphism": {
        "title": "Polymorphism",
        "prerequisites": [
            "coding.inheritance"
        ]
    },
    "coding.encapsulation": {
        "title": "Encapsulation",
        "prerequisites": [
            "coding.classes"
        ]
    },
    "coding.oop": {
        "title": "OOP concepts",
        "prerequisites": [
            "coding.classes",
            "coding.encapsulation",
            "coding.inheritance"
        ]
    },
    "coding.recursion": {
        "title": "Recursion",
        "prerequisites": [
            "coding.functions",
            "coding.parameters",
            "coding.return"
        ]
    },
    "coding.debugging": {
        "title": "Debugging",
        "prerequisites": [
            "coding.conditions",
            "coding.loops"
        ]
    },
    "c.variables": {
        "title": "C variables and types",
        "prerequisites": [
            "coding.types",
            "coding.variables"
        ]
    },
    "c.operators": {
        "title": "C operators",
        "prerequisites": [
            "coding.expressions"
        ]
    },
    "c.conditionals": {
        "title": "C conditionals",
        "prerequisites": [
            "coding.conditions"
        ]
    },
    "c.loops": {
        "title": "C loops",
        "prerequisites": [
            "c.conditionals",
            "coding.loops"
        ]
    },
    "c.functions": {
        "title": "C functions",
        "prerequisites": [
            "c.variables",
            "coding.functions",
            "coding.parameters",
            "coding.return"
        ]
    },
    "c.arrays_c": {
        "title": "C arrays",
        "prerequisites": [
            "c.loops",
            "c.variables"
        ]
    },
    "c.strings_c": {
        "title": "C strings",
        "prerequisites": [
            "c.arrays_c",
            "c.pointers"
        ]
    },
    "c.pointers": {
        "title": "C pointers",
        "prerequisites": [
            "c.variables",
            "coding.memory_model"
        ]
    },
    "c.memory_addresses": {
        "title": "C memory addresses",
        "prerequisites": [
            "c.pointers"
        ]
    },
    "c.dynamic_memory": {
        "title": "C dynamic memory",
        "prerequisites": [
            "c.memory_addresses"
        ]
    },
    "c.structs": {
        "title": "C structs",
        "prerequisites": [
            "c.pointers",
            "c.variables"
        ]
    },
    "c.file_io_c": {
        "title": "C file I/O",
        "prerequisites": [
            "c.functions",
            "c.structs"
        ]
    },
    "c.preprocessor": {
        "title": "C preprocessor",
        "prerequisites": [
            "c.variables"
        ]
    },
    "c.bitwise_operations_c": {
        "title": "C bitwise operations",
        "prerequisites": [
            "c.operators",
            "coding.expressions"
        ]
    },
    "c.type_casting_c": {
        "title": "C type casting",
        "prerequisites": [
            "c.variables",
            "coding.types"
        ]
    },
    "c.undefined_behavior": {
        "title": "C undefined behavior",
        "prerequisites": [
            "c.arrays_c",
            "c.dynamic_memory",
            "c.pointers"
        ]
    },
    "cpp.classes_objects": {
        "title": "C++ classes and objects",
        "prerequisites": [
            "c.functions",
            "coding.classes",
            "coding.encapsulation"
        ]
    },
    "cpp.inheritance": {
        "title": "C++ inheritance",
        "prerequisites": [
            "coding.inheritance",
            "cpp.classes_objects"
        ]
    },
    "cpp.polymorphism": {
        "title": "C++ polymorphism",
        "prerequisites": [
            "coding.polymorphism",
            "cpp.inheritance"
        ]
    },
    "cpp.encapsulation": {
        "title": "C++ encapsulation",
        "prerequisites": [
            "coding.encapsulation",
            "cpp.classes_objects"
        ]
    },
    "cpp.constructors_destructors": {
        "title": "C++ constructors and destructors",
        "prerequisites": [
            "cpp.classes_objects"
        ]
    },
    "cpp.operator_overloading": {
        "title": "C++ operator overloading",
        "prerequisites": [
            "cpp.classes_objects"
        ]
    },
    "cpp.templates": {
        "title": "C++ templates",
        "prerequisites": [
            "coding.functions",
            "cpp.classes_objects"
        ]
    },
    "cpp.stl_containers": {
        "title": "C++ STL containers",
        "prerequisites": [
            "coding.lists",
            "cpp.classes_objects"
        ]
    },
    "cpp.stl_algorithms": {
        "title": "C++ STL algorithms",
        "prerequisites": [
            "cpp.stl_containers"
        ]
    },
    "cpp.object_lifetime": {
        "title": "C++ object lifetime",
        "prerequisites": [
            "cpp.constructors_destructors"
        ]
    },
    "cpp.move_semantics": {
        "title": "C++ move semantics",
        "prerequisites": [
            "cpp.object_lifetime"
        ]
    },
    "cpp.smart_pointers": {
        "title": "C++ smart pointers",
        "prerequisites": [
            "c.pointers",
            "cpp.move_semantics"
        ]
    },
    "cpp.namespaces": {
        "title": "C++ namespaces",
        "prerequisites": [
            "cpp.classes_objects"
        ]
    },
    "cpp.exception_handling_cpp": {
        "title": "C++ exception handling",
        "prerequisites": [
            "cpp.classes_objects"
        ]
    },
    "python.variables": {
        "title": "Python variables",
        "prerequisites": [
            "coding.types",
            "coding.variables"
        ]
    },
    "python.mutable_immutable": {
        "title": "Python mutability",
        "prerequisites": [
            "python.variables"
        ]
    },
    "python.object_references": {
        "title": "Python object references",
        "prerequisites": [
            "python.mutable_immutable"
        ]
    },
    "python.decorators": {
        "title": "Python decorators",
        "prerequisites": [
            "coding.functions",
            "python.functions"
        ]
    },
    "python.iterators": {
        "title": "Python iterators",
        "prerequisites": [
            "python.lists",
            "python.loops"
        ]
    },
    "python.generators": {
        "title": "Python generators",
        "prerequisites": [
            "python.functions",
            "python.iterators"
        ]
    },
    "python.context_managers": {
        "title": "Python context managers",
        "prerequisites": [
            "python.functions",
            "python.variables"
        ]
    },
    "python.list_comprehensions": {
        "title": "Python list comprehensions",
        "prerequisites": [
            "coding.lists",
            "coding.loops"
        ]
    },
    "python.dunder_methods": {
        "title": "Python dunder methods",
        "prerequisites": [
            "python.oop_classes"
        ]
    },
    "python.multiple_inheritance": {
        "title": "Python multiple inheritance",
        "prerequisites": [
            "python.inheritance"
        ]
    },
    "python.garbage_collection": {
        "title": "Python garbage collection",
        "prerequisites": [
            "coding.memory_model",
            "python.object_references"
        ]
    },
    "python.gil": {
        "title": "Python GIL",
        "prerequisites": [
            "python.garbage_collection"
        ]
    },
    "python.pip_modules": {
        "title": "Python pip modules",
        "prerequisites": [
            "coding.modules"
        ]
    },
    "python.virtual_environments": {
        "title": "Python virtual environments",
        "prerequisites": [
            "python.pip_modules"
        ]
    },
    "python.functions": {
        "title": "Python functions",
        "prerequisites": [
            "coding.functions",
            "coding.parameters",
            "coding.return"
        ]
    },
    "python.lists": {
        "title": "Python lists",
        "prerequisites": [
            "coding.lists"
        ]
    },
    "python.dictionaries": {
        "title": "Python dictionaries",
        "prerequisites": [
            "coding.dictionaries"
        ]
    },
    "python.sets": {
        "title": "Python sets",
        "prerequisites": [
            "coding.sets"
        ]
    },
    "python.strings": {
        "title": "Python strings",
        "prerequisites": [
            "coding.strings"
        ]
    },
    "python.conditionals": {
        "title": "Python conditionals",
        "prerequisites": [
            "coding.conditions"
        ]
    },
    "python.loops": {
        "title": "Python loops",
        "prerequisites": [
            "coding.loops"
        ]
    },
    "python.scope": {
        "title": "Python scope",
        "prerequisites": [
            "coding.scope"
        ]
    },
    "python.expressions": {
        "title": "Python expressions",
        "prerequisites": [
            "coding.expressions"
        ]
    },
    "python.comparisons": {
        "title": "Python comparisons",
        "prerequisites": [
            "coding.comparisons"
        ]
    },
    "python.boolean": {
        "title": "Python boolean logic",
        "prerequisites": [
            "coding.boolean"
        ]
    },
    "python.branching": {
        "title": "Python branching",
        "prerequisites": [
            "python.conditionals"
        ]
    },
    "python.while": {
        "title": "Python while loops",
        "prerequisites": [
            "coding.while"
        ]
    },
    "python.for_loops": {
        "title": "Python for loops",
        "prerequisites": [
            "coding.for_loops"
        ]
    },
    "python.nested_loops": {
        "title": "Python nested loops",
        "prerequisites": [
            "coding.nested_loops"
        ]
    },
    "python.loop_control": {
        "title": "Python loop control",
        "prerequisites": [
            "coding.loop_control"
        ]
    },
    "python.arrays": {
        "title": "Python arrays",
        "prerequisites": [
            "coding.arrays"
        ]
    },
    "python.return_values": {
        "title": "Python return values",
        "prerequisites": [
            "coding.return_values"
        ]
    },
    "python.composition": {
        "title": "Python composition",
        "prerequisites": [
            "coding.composition"
        ]
    },
    "python.data_organization": {
        "title": "Python data organization",
        "prerequisites": [
            "coding.data_organization"
        ]
    },
    "python.collections": {
        "title": "Python collections",
        "prerequisites": [
            "coding.collections"
        ]
    },
    "python.oop_classes": {
        "title": "Python OOP classes",
        "prerequisites": [
            "coding.classes"
        ]
    },
    "python.inheritance": {
        "title": "Python inheritance",
        "prerequisites": [
            "coding.inheritance"
        ]
    },
    "python.oop": {
        "title": "Python OOP concepts",
        "prerequisites": [
            "coding.oop"
        ]
    },
    "python.recursion": {
        "title": "Python recursion",
        "prerequisites": [
            "coding.recursion"
        ]
    },
    "python.debugging": {
        "title": "Python debugging",
        "prerequisites": [
            "coding.debugging"
        ]
    },
    "java.jvm_architecture": {
        "title": "Java JVM architecture",
        "prerequisites": [
            "coding.memory_model"
        ]
    },
    "java.bytecode": {
        "title": "Java bytecode",
        "prerequisites": [
            "java.jvm_architecture"
        ]
    },
    "java.jre_jdk": {
        "title": "Java JRE/JDK",
        "prerequisites": [
            "java.jvm_architecture"
        ]
    },
    "java.classes_objects_java": {
        "title": "Java classes and objects",
        "prerequisites": [
            "coding.classes",
            "coding.encapsulation"
        ]
    },
    "java.inheritance_java": {
        "title": "Java inheritance",
        "prerequisites": [
            "coding.inheritance",
            "java.classes_objects_java"
        ]
    },
    "java.interfaces": {
        "title": "Java interfaces",
        "prerequisites": [
            "java.classes_objects_java"
        ]
    },
    "java.abstract_classes": {
        "title": "Java abstract classes",
        "prerequisites": [
            "java.classes_objects_java"
        ]
    },
    "java.method_overloading": {
        "title": "Java method overloading",
        "prerequisites": [
            "java.classes_objects_java"
        ]
    },
    "java.method_overriding": {
        "title": "Java method overriding",
        "prerequisites": [
            "java.inheritance_java"
        ]
    },
    "java.exception_handling_java": {
        "title": "Java exception handling",
        "prerequisites": [
            "java.classes_objects_java"
        ]
    },
    "java.collections_framework": {
        "title": "Java collections framework",
        "prerequisites": [
            "coding.dictionaries",
            "coding.lists",
            "coding.sets"
        ]
    },
    "java.streams_lambda": {
        "title": "Java streams and lambda",
        "prerequisites": [
            "java.collections_framework"
        ]
    },
    "java.multithreading": {
        "title": "Java multithreading",
        "prerequisites": [
            "java.classes_objects_java"
        ]
    },
    "java.garbage_collection_java": {
        "title": "Java garbage collection",
        "prerequisites": [
            "coding.memory_model",
            "java.jvm_architecture"
        ]
    },
    "java.access_modifiers": {
        "title": "Java access modifiers",
        "prerequisites": [
            "java.classes_objects_java"
        ]
    },
    "java.static_keyword": {
        "title": "Java static keyword",
        "prerequisites": [
            "java.classes_objects_java"
        ]
    },
    "java.final_keyword": {
        "title": "Java final keyword",
        "prerequisites": [
            "java.classes_objects_java"
        ]
    },
    "java.strings": {
        "title": "Java strings",
        "prerequisites": [
            "coding.strings"
        ]
    },
    "java.arrays": {
        "title": "Java arrays",
        "prerequisites": [
            "coding.arrays"
        ]
    },
    "java.packages": {
        "title": "Java packages",
        "prerequisites": [
            "java.classes_objects_java"
        ]
    },
    "dsa.complexity": {
        "title": "Time and Space Complexity",
        "prerequisites": [
            "coding.functions",
            "coding.loops"
        ]
    },
    "dsa.big_o": {
        "title": "Big O Notation",
        "prerequisites": [
            "dsa.complexity"
        ]
    },
    "dsa.strings": {
        "title": "Strings",
        "prerequisites": [
            "coding.strings"
        ]
    },
    "dsa.two_pointers": {
        "title": "Two Pointers",
        "prerequisites": [
            "dsa.arrays"
        ]
    },
    "dsa.sliding_window": {
        "title": "Sliding Window",
        "prerequisites": [
            "dsa.arrays",
            "dsa.two_pointers"
        ]
    },
    "dsa.prefix_sum": {
        "title": "Prefix Sums",
        "prerequisites": [
            "dsa.arrays"
        ]
    },
    "dsa.linear_search": {
        "title": "Linear Search",
        "prerequisites": [
            "dsa.arrays"
        ]
    },
    "dsa.binary_search": {
        "title": "Binary Search",
        "prerequisites": [
            "dsa.arrays",
            "dsa.complexity"
        ]
    },
    "dsa.sorting_basic": {
        "title": "Basic Sorting (Bubble, Selection, Insertion)",
        "prerequisites": [
            "dsa.arrays",
            "dsa.complexity"
        ]
    },
    "dsa.sorting_efficient": {
        "title": "Efficient Sorting (Merge, Quick)",
        "prerequisites": [
            "dsa.complexity",
            "dsa.recursion",
            "dsa.sorting_basic"
        ]
    },
    "dsa.linked_list_singly": {
        "title": "Singly Linked List",
        "prerequisites": [
            "coding.memory_model",
            "coding.variables"
        ]
    },
    "dsa.linked_list_doubly": {
        "title": "Doubly Linked List",
        "prerequisites": [
            "dsa.linked_list_singly"
        ]
    },
    "dsa.linked_list_circular": {
        "title": "Circular Linked List",
        "prerequisites": [
            "dsa.linked_list_singly"
        ]
    },
    "dsa.stack": {
        "title": "Stack",
        "prerequisites": [
            "dsa.arrays",
            "dsa.linked_list_singly"
        ]
    },
    "dsa.queue": {
        "title": "Queue",
        "prerequisites": [
            "dsa.arrays",
            "dsa.linked_list_singly"
        ]
    },
    "dsa.deque": {
        "title": "Deque",
        "prerequisites": [
            "dsa.queue",
            "dsa.stack"
        ]
    },
    "dsa.binary_tree": {
        "title": "Binary Tree",
        "prerequisites": [
            "coding.recursion",
            "dsa.linked_list_singly"
        ]
    },
    "dsa.bst": {
        "title": "Binary Search Tree",
        "prerequisites": [
            "dsa.binary_search",
            "dsa.binary_tree"
        ]
    },
    "dsa.binary_heap": {
        "title": "Binary Heap",
        "prerequisites": [
            "dsa.binary_tree",
            "dsa.complexity"
        ]
    },
    "dsa.tries": {
        "title": "Trie",
        "prerequisites": [
            "dsa.binary_tree",
            "dsa.strings"
        ]
    },
    "dsa.graph_traversal": {
        "title": "Graph Traversal (BFS/DFS)",
        "prerequisites": [
            "dsa.binary_tree",
            "dsa.queue",
            "dsa.stack"
        ]
    },
    "dsa.shortest_path": {
        "title": "Shortest Path Algorithms",
        "prerequisites": [
            "dsa.complexity",
            "dsa.graph_traversal"
        ]
    },
    "dsa.topological_sort": {
        "title": "Topological Sort",
        "prerequisites": [
            "dsa.graph_traversal",
            "dsa.stack"
        ]
    },
    "dsa.union_find": {
        "title": "Disjoint Set Union (Union-Find)",
        "prerequisites": [
            "dsa.arrays"
        ]
    },
    "dsa.greedy": {
        "title": "Greedy Algorithms",
        "prerequisites": [
            "dsa.complexity",
            "dsa.sorting_efficient"
        ]
    },
    "dsa.bit_manipulation": {
        "title": "Bit Manipulation",
        "prerequisites": [
            "coding.expressions"
        ]
    },
    "dsa.mathematical": {
        "title": "Mathematical Algorithms",
        "prerequisites": [
            "coding.expressions"
        ]
    },
    "dsa.mixed_problems": {
        "title": "Mixed and Unfamiliar Problems",
        "prerequisites": [
            "dsa.dp",
            "dsa.graph_traversal",
            "dsa.greedy"
        ]
    },
    "dsa.invariants": {
        "title": "Loop Invariants",
        "prerequisites": [
            "computational_thinking.invariants"
        ]
    },
    "aptitude.number_systems": {
        "title": "Number Systems",
        "prerequisites": [
            "coding.expressions"
        ]
    },
    "aptitude.simplification": {
        "title": "Simplification",
        "prerequisites": [
            "aptitude.number_systems",
            "coding.expressions"
        ]
    },
    "aptitude.percentage_fundamentals": {
        "title": "Percentages",
        "prerequisites": [
            "aptitude.simplification"
        ]
    },
    "aptitude.profit_loss": {
        "title": "Profit and Loss",
        "prerequisites": [
            "aptitude.percentage_fundamentals"
        ]
    },
    "aptitude.ratio_proportion": {
        "title": "Ratio and Proportion",
        "prerequisites": [
            "aptitude.simplification"
        ]
    },
    "aptitude.averages": {
        "title": "Averages",
        "prerequisites": [
            "aptitude.simplification"
        ]
    },
    "aptitude.mixtures_alligation": {
        "title": "Mixtures and Allegations",
        "prerequisites": [
            "aptitude.averages",
            "aptitude.ratio_proportion"
        ]
    },
    "aptitude.simple_interest": {
        "title": "Simple Interest",
        "prerequisites": [
            "aptitude.percentage_fundamentals"
        ]
    },
    "aptitude.compound_interest": {
        "title": "Compound Interest",
        "prerequisites": [
            "aptitude.percentage_fundamentals",
            "aptitude.simple_interest"
        ]
    },
    "aptitude.time_work": {
        "title": "Time and Work",
        "prerequisites": [
            "aptitude.averages",
            "aptitude.ratio_proportion"
        ]
    },
    "aptitude.pipes_cisterns": {
        "title": "Pipes and Cisterns",
        "prerequisites": [
            "aptitude.time_work"
        ]
    },
    "aptitude.speed_time_distance": {
        "title": "Speed, Time and Distance",
        "prerequisites": [
            "aptitude.number_systems"
        ]
    },
    "aptitude.trains_boats_streams": {
        "title": "Trains, Boats and Streams",
        "prerequisites": [
            "aptitude.speed_time_distance"
        ]
    },
    "aptitude.ages": {
        "title": "Problems on Ages",
        "prerequisites": [
            "aptitude.number_systems"
        ]
    },
    "aptitude.algebra": {
        "title": "Algebra",
        "prerequisites": [
            "coding.expressions"
        ]
    },
    "aptitude.geometry": {
        "title": "Geometry",
        "prerequisites": [
            "aptitude.number_systems"
        ]
    },
    "aptitude.mensuration": {
        "title": "Mensuration",
        "prerequisites": [
            "aptitude.geometry"
        ]
    },
    "aptitude.permutations_combinations": {
        "title": "Permutations and Combinations",
        "prerequisites": [
            "aptitude.number_systems"
        ]
    },
    "aptitude.probability": {
        "title": "Probability",
        "prerequisites": [
            "aptitude.permutations_combinations"
        ]
    },
    "aptitude.data_interpretation": {
        "title": "Data Interpretation",
        "prerequisites": [
            "aptitude.averages",
            "aptitude.percentage_fundamentals"
        ]
    },
    "reasoning.number_series": {
        "title": "Number Series",
        "prerequisites": [
            "coding.expressions"
        ]
    },
    "reasoning.analogies": {
        "title": "Analogies",
        "prerequisites": [
            "coding.conditions"
        ]
    },
    "reasoning.classification": {
        "title": "Classification",
        "prerequisites": [
            "coding.conditions"
        ]
    },
    "reasoning.coding_decoding": {
        "title": "Coding and Decoding",
        "prerequisites": [
            "coding.arrays"
        ]
    },
    "reasoning.blood_relations": {
        "title": "Blood Relations",
        "prerequisites": [
            "coding.arrays"
        ]
    },
    "reasoning.direction_sense": {
        "title": "Direction Sense",
        "prerequisites": [
            "coding.expressions"
        ]
    },
    "reasoning.ordering_ranking": {
        "title": "Ranking and Ordering",
        "prerequisites": [
            "coding.expressions"
        ]
    },
    "reasoning.syllogisms": {
        "title": "Syllogisms",
        "prerequisites": [
            "coding.boolean"
        ]
    },
    "reasoning.logical_deductions": {
        "title": "Logical Deductions",
        "prerequisites": [
            "coding.boolean",
            "reasoning.syllogisms"
        ]
    },
    "reasoning.data_sufficiency": {
        "title": "Data Sufficiency",
        "prerequisites": [
            "coding.boolean"
        ]
    },
    "reasoning.clocks_calendars": {
        "title": "Clocks and Calendars",
        "prerequisites": [
            "coding.expressions"
        ]
    },
    "reasoning.logical_puzzles": {
        "title": "Logical Puzzles",
        "prerequisites": [
            "coding.arrays"
        ]
    },
    "reasoning.input_output": {
        "title": "Input-Output Reasoning",
        "prerequisites": [
            "coding.arrays"
        ]
    },
    "reasoning.nonverbal_reasoning": {
        "title": "Nonverbal Reasoning",
        "prerequisites": [
            "coding.arrays"
        ]
    },
    "pseudocode.variables_state": {
        "title": "Pseudocode Variables and State",
        "prerequisites": [
            "computational_thinking.variables_state"
        ]
    },
    "pseudocode.arithmetic_expressions": {
        "title": "Pseudocode Arithmetic Expressions",
        "prerequisites": [
            "coding.expressions"
        ]
    },
    "pseudocode.comparisons_conditions": {
        "title": "Pseudocode Comparisons and Conditions",
        "prerequisites": [
            "coding.comparisons"
        ]
    },
    "pseudocode.boolean_logic": {
        "title": "Pseudocode Boolean Logic",
        "prerequisites": [
            "coding.boolean"
        ]
    },
    "pseudocode.conditional_execution": {
        "title": "Pseudocode Conditional Execution",
        "prerequisites": [
            "pseudocode.boolean_logic",
            "pseudocode.comparisons_conditions"
        ]
    },
    "pseudocode.nested_conditions": {
        "title": "Pseudocode Nested Conditions",
        "prerequisites": [
            "pseudocode.conditional_execution"
        ]
    },
    "pseudocode.iteration": {
        "title": "Pseudocode Iteration",
        "prerequisites": [
            "coding.loops"
        ]
    },
    "pseudocode.nested_loops": {
        "title": "Pseudocode Nested Loops",
        "prerequisites": [
            "coding.nested_loops",
            "pseudocode.iteration"
        ]
    },
    "pseudocode.arrays": {
        "title": "Pseudocode Arrays",
        "prerequisites": [
            "coding.arrays"
        ]
    },
    "pseudocode.strings": {
        "title": "Pseudocode Strings",
        "prerequisites": [
            "coding.strings"
        ]
    },
    "pseudocode.functions": {
        "title": "Pseudocode Functions",
        "prerequisites": [
            "coding.functions"
        ]
    },
    "pseudocode.recursion": {
        "title": "Pseudocode Recursion",
        "prerequisites": [
            "coding.recursion"
        ]
    },
    "pseudocode.bitwise": {
        "title": "Pseudocode Bitwise Operations",
        "prerequisites": [
            "coding.expressions"
        ]
    },
    "pseudocode.output_prediction": {
        "title": "Pseudocode Output Prediction",
        "prerequisites": [
            "computational_thinking.sequential_execution",
            "pseudocode.variables_state"
        ]
    },
    "pseudocode.dry_running": {
        "title": "Pseudocode Dry Running",
        "prerequisites": [
            "computational_thinking.dry_running"
        ]
    },
    "pseudocode.bug_identification": {
        "title": "Pseudocode Bug Identification",
        "prerequisites": [
            "coding.debugging"
        ]
    },
    "pseudocode.algorithm_correctness": {
        "title": "Pseudocode Algorithm Correctness",
        "prerequisites": [
            "computational_thinking.algorithm_correctness"
        ]
    },
    "pseudocode.complexity": {
        "title": "Pseudocode Complexity Analysis",
        "prerequisites": [
            "computational_thinking.time_space_complexity"
        ]
    },
    "computational_thinking.understanding_problems": {
        "title": "Understanding Problems",
        "prerequisites": []
    },
    "computational_thinking.inputs_outputs": {
        "title": "Identifying Inputs and Outputs",
        "prerequisites": [
            "computational_thinking.understanding_problems"
        ]
    },
    "computational_thinking.pattern_recognition": {
        "title": "Pattern Recognition",
        "prerequisites": [
            "computational_thinking.understanding_problems"
        ]
    },
    "computational_thinking.abstraction": {
        "title": "Abstraction",
        "prerequisites": [
            "computational_thinking.pattern_recognition"
        ]
    },
    "computational_thinking.algorithmic_thinking": {
        "title": "Algorithmic Thinking",
        "prerequisites": [
            "computational_thinking.abstraction",
            "computational_thinking.inputs_outputs"
        ]
    },
    "computational_thinking.sequential_execution": {
        "title": "Sequential Execution",
        "prerequisites": [
            "computational_thinking.algorithmic_thinking"
        ]
    },
    "computational_thinking.variables_state": {
        "title": "Values, Variables and State",
        "prerequisites": [
            "computational_thinking.sequential_execution"
        ]
    },
    "computational_thinking.arithmetic_expressions": {
        "title": "Arithmetic Expressions",
        "prerequisites": [
            "computational_thinking.variables_state"
        ]
    },
    "computational_thinking.boolean_logic": {
        "title": "Boolean Logic",
        "prerequisites": [
            "computational_thinking.arithmetic_expressions"
        ]
    },
    "computational_thinking.comparisons_conditions": {
        "title": "Comparisons and Conditions",
        "prerequisites": [
            "computational_thinking.boolean_logic"
        ]
    },
    "computational_thinking.logical_operators": {
        "title": "Logical Operators",
        "prerequisites": [
            "computational_thinking.comparisons_conditions"
        ]
    },
    "computational_thinking.short_circuit": {
        "title": "Short-Circuit Evaluation",
        "prerequisites": [
            "computational_thinking.logical_operators"
        ]
    },
    "computational_thinking.decision_making": {
        "title": "Decision-Making",
        "prerequisites": [
            "computational_thinking.short_circuit"
        ]
    },
    "computational_thinking.iteration": {
        "title": "Iteration and Repetition",
        "prerequisites": [
            "computational_thinking.decision_making"
        ]
    },
    "computational_thinking.loop_boundaries": {
        "title": "Loop Boundaries",
        "prerequisites": [
            "computational_thinking.iteration"
        ]
    },
    "computational_thinking.counters_accumulators": {
        "title": "Counters and Accumulators",
        "prerequisites": [
            "computational_thinking.loop_boundaries"
        ]
    },
    "computational_thinking.nested_iteration": {
        "title": "Nested Iteration",
        "prerequisites": [
            "computational_thinking.counters_accumulators"
        ]
    },
    "computational_thinking.functions_decomposition": {
        "title": "Functions and Decomposition",
        "prerequisites": [
            "computational_thinking.nested_iteration"
        ]
    },
    "computational_thinking.parameters_return": {
        "title": "Parameters and Return Values",
        "prerequisites": [
            "computational_thinking.functions_decomposition"
        ]
    },
    "computational_thinking.scope_state": {
        "title": "Scope and State Changes",
        "prerequisites": [
            "computational_thinking.parameters_return"
        ]
    },
    "computational_thinking.pseudocode": {
        "title": "Pseudocode",
        "prerequisites": [
            "computational_thinking.scope_state"
        ]
    },
    "computational_thinking.flowcharts": {
        "title": "Flowcharts",
        "prerequisites": [
            "computational_thinking.pseudocode"
        ]
    },
    "computational_thinking.dry_running": {
        "title": "Dry Running and Tracing",
        "prerequisites": [
            "computational_thinking.flowcharts"
        ]
    },
    "computational_thinking.debugging": {
        "title": "Debugging",
        "prerequisites": [
            "computational_thinking.dry_running"
        ]
    },
    "computational_thinking.test_case_construction": {
        "title": "Test-Case Construction",
        "prerequisites": [
            "computational_thinking.debugging"
        ]
    },
    "computational_thinking.boundary_conditions": {
        "title": "Boundary Conditions",
        "prerequisites": [
            "computational_thinking.test_case_construction"
        ]
    },
    "computational_thinking.algorithm_correctness": {
        "title": "Algorithm Correctness",
        "prerequisites": [
            "computational_thinking.boundary_conditions"
        ]
    },
    "computational_thinking.invariants": {
        "title": "Invariants",
        "prerequisites": [
            "computational_thinking.algorithm_correctness"
        ]
    },
    "computational_thinking.time_space_complexity": {
        "title": "Introductory Time and Space Complexity",
        "prerequisites": [
            "computational_thinking.invariants",
            "computational_thinking.nested_iteration"
        ]
    },
    "computational_thinking.comparing_alternatives": {
        "title": "Comparing Alternative Solutions",
        "prerequisites": [
            "computational_thinking.time_space_complexity"
        ]
    },
    "computational_thinking.applying_to_unfamiliar": {
        "title": "Applying Computational Thinking to Unfamiliar Problems",
        "prerequisites": [
            "computational_thinking.comparing_alternatives"
        ]
    }
}



# Existing language-intake identities absent from the original graph.
# These are conservative concept prerequisites, not inferred learner mastery.
# Keep distinct canonical identities; do not silently merge historical evidence.
SKILL_PREREQUISITES.update({
    "coding.booleans": {"title": "Booleans and short-circuit logic", "prerequisites": ["coding.types", "coding.conditions"]},
    "coding.input_output": {"title": "Input and output", "prerequisites": ["coding.types", "coding.variables"]},
    "coding.error_handling": {"title": "Error handling", "prerequisites": ["coding.conditions", "coding.return"]},
    "coding.conditionals": {"title": "Conditional control flow", "prerequisites": ["coding.conditions"]},
    "coding.data_structures": {"title": "Language data structures", "prerequisites": ["coding.lists"]},
    "coding.testing": {"title": "Testing and assertions", "prerequisites": ["coding.conditions", "coding.functions"]},
    "coding.dicts": {"title": "Dictionaries and mappings", "prerequisites": ["coding.lists"]},
    "coding.exceptions": {"title": "Exceptions", "prerequisites": ["coding.error_handling"]},
    "coding.type_checking": {"title": "Type checking", "prerequisites": ["coding.types", "coding.functions"]},
    "coding.json": {"title": "JSON parsing", "prerequisites": ["coding.strings", "coding.dicts"]},
    "dsa.sorting": {"title": "Sorting and ordering", "prerequisites": ["dsa.arrays", "coding.comparisons"]},
    "cs_fundamentals.concurrency": {"title": "Concurrent execution", "prerequisites": ["coding.functions", "coding.error_handling"]},
    "dsa.boundary_search": {"title": "Boundary search", "prerequisites": ["dsa.binary_search"]},
    "dsa.heap_selection": {"title": "Heap-based selection", "prerequisites": ["dsa.binary_heap"]},
    "dsa.frequency_counting": {"title": "Frequency counting", "prerequisites": ["coding.dicts", "dsa.arrays"]},
    "dsa.difference_array": {"title": "Difference arrays", "prerequisites": ["dsa.prefix_sum"]},
    "dsa.fixed_sliding_window": {"title": "Fixed sliding windows", "prerequisites": ["dsa.sliding_window"]},
    "dsa.searching": {"title": "Searching", "prerequisites": ["dsa.arrays", "dsa.linear_search"]},
    "dsa.hashing": {"title": "Hashing", "prerequisites": ["coding.dicts", "dsa.arrays"]},
    "dsa.linked_list": {"title": "Linked lists", "prerequisites": ["coding.memory_model", "coding.variables"]},
    "dsa.heap": {"title": "Heaps", "prerequisites": ["dsa.binary_tree", "dsa.complexity"]},
    "computational_thinking.debugging_approach": {"title": "Systematic debugging", "prerequisites": ["coding.debugging", "coding.testing"]},
    "dsa.math_geometry": {"title": "Mathematical reasoning", "prerequisites": ["coding.expressions"]},
    "dsa.string_hashing": {"title": "String hashing", "prerequisites": ["dsa.hashing", "dsa.strings"]},
})


# Additional source-bound placement curriculum skill identities.
# Conservative prerequisites for review; no change to mastery policy.
SKILL_PREREQUISITES.update({
    "computational_thinking.problem_decomposition": {"title": "Problem decomposition", "prerequisites": ["computational_thinking.understanding_problems"]},
    "computational_thinking.complexity_awareness": {"title": "Complexity awareness", "prerequisites": ["computational_thinking.iteration"]},
    "pseudocode.operator_precedence": {"title": "Operator precedence", "prerequisites": ["pseudocode.arithmetic_expressions"]},
    "pseudocode.counter_patterns": {"title": "Counter patterns", "prerequisites": ["pseudocode.iteration", "pseudocode.variables_state"]},
    "pseudocode.accumulator_patterns": {"title": "Accumulator patterns", "prerequisites": ["pseudocode.counter_patterns"]},
    "pseudocode.boundary_termination": {"title": "Boundary termination", "prerequisites": ["pseudocode.iteration", "pseudocode.comparisons_conditions"]},
    "pseudocode.off_by_one_detection": {"title": "Off by one detection", "prerequisites": ["pseudocode.boundary_termination"]},
    "pseudocode.nested_iteration": {"title": "Nested iteration", "prerequisites": ["pseudocode.iteration"]},
    "pseudocode.scope_parameter_behavior": {"title": "Scope parameter behavior", "prerequisites": ["pseudocode.functions"]},
    "pseudocode.recursive_execution": {"title": "Recursive execution", "prerequisites": ["pseudocode.recursion", "pseudocode.scope_parameter_behavior"]},
    "pseudocode.state_tracing": {"title": "State tracing", "prerequisites": ["pseudocode.variables_state", "pseudocode.conditional_execution"]},
    "pseudocode.tracing": {"title": "Tracing", "prerequisites": ["pseudocode.state_tracing"]},
    "pseudocode.dry_run_techniques": {"title": "Dry run techniques", "prerequisites": ["pseudocode.state_tracing"]},
    "pseudocode.invariant_identification": {"title": "Invariant identification", "prerequisites": ["pseudocode.iteration", "computational_thinking.invariants"]},
    "dsa.fenwick_tree": {"title": "Fenwick tree", "prerequisites": ["dsa.prefix_sum", "dsa.bit_manipulation"]},
    "dsa.segment_tree": {"title": "Segment tree", "prerequisites": ["dsa.binary_tree", "dsa.prefix_sum"]},
    "aptitude.quantitative": {"title": "Quantitative", "prerequisites": []},
    "aptitude.divisibility_rules": {"title": "Divisibility rules", "prerequisites": ["aptitude.number_systems"]},
    "aptitude.prime_factorization": {"title": "Prime factorization", "prerequisites": ["aptitude.divisibility_rules"]},
    "aptitude.hcf_lcm": {"title": "Hcf lcm", "prerequisites": ["aptitude.prime_factorization"]},
    "aptitude.fractions_decimals": {"title": "Fractions decimals", "prerequisites": ["aptitude.number_systems"]},
    "aptitude.successive_percentage": {"title": "Successive percentage", "prerequisites": ["aptitude.percentage_fundamentals"]},
    "aptitude.marked_price_discounts": {"title": "Marked price discounts", "prerequisites": ["aptitude.profit_loss"]},
    "aptitude.work_rate": {"title": "Work rate", "prerequisites": ["aptitude.ratio_proportion"]},
    "aptitude.combined_work": {"title": "Combined work", "prerequisites": ["aptitude.work_rate"]},
    "aptitude.relative_speed": {"title": "Relative speed", "prerequisites": ["aptitude.speed_time_distance"]},
    "aptitude.geometry_mensuration": {"title": "Geometry mensuration", "prerequisites": ["aptitude.geometry"]},
    "verbal.grammar": {"title": "Grammar", "prerequisites": []},
    "verbal.vocabulary": {"title": "Vocabulary", "prerequisites": []},
    "verbal.sentence_correction": {"title": "Sentence correction", "prerequisites": ["verbal.grammar"]},
    "verbal.reading_comprehension": {"title": "Reading comprehension", "prerequisites": ["verbal.vocabulary"]},
    "verbal.para_jumbles": {"title": "Para jumbles", "prerequisites": ["verbal.reading_comprehension"]},
    "verbal.verbal_reasoning": {"title": "Verbal reasoning", "prerequisites": ["verbal.reading_comprehension"]},
    "verbal.business_communication": {"title": "Business communication", "prerequisites": ["verbal.grammar"]},
    "verbal.email_etiquette": {"title": "Email etiquette", "prerequisites": ["verbal.business_communication"]},
    "sql.select_projection": {"title": "Select projection", "prerequisites": ["cs_fundamentals.databases"]},
    "sql.where_filtering": {"title": "Where filtering", "prerequisites": ["sql.select_projection"]},
    "sql.order_by_sorting": {"title": "Order by sorting", "prerequisites": ["sql.select_projection"]},
    "sql.limit_pagination": {"title": "Limit pagination", "prerequisites": ["sql.order_by_sorting"]},
    "sql.group_by_aggregation": {"title": "Group by aggregation", "prerequisites": ["sql.select_projection"]},
    "sql.having_filter": {"title": "Having filter", "prerequisites": ["sql.group_by_aggregation", "sql.where_filtering"]},
    "sql.inner_join": {"title": "Inner join", "prerequisites": ["sql.select_projection"]},
    "sql.left_join": {"title": "Left join", "prerequisites": ["sql.inner_join"]},
    "sql.right_join": {"title": "Right join", "prerequisites": ["sql.inner_join"]},
    "sql.full_outer_join": {"title": "Full outer join", "prerequisites": ["sql.left_join", "sql.right_join"]},
    "sql.self_join": {"title": "Self join", "prerequisites": ["sql.inner_join"]},
    "sql.subqueries": {"title": "Subqueries", "prerequisites": ["sql.where_filtering"]},
    "sql.exists_clause": {"title": "Exists clause", "prerequisites": ["sql.subqueries"]},
    "sql.union_operations": {"title": "Union operations", "prerequisites": ["sql.select_projection"]},
    "sql.constraints": {"title": "Constraints", "prerequisites": ["cs_fundamentals.databases"]},
    "sql.normalization": {"title": "Normalization", "prerequisites": ["sql.constraints"]},
    "sql.acid_transactions": {"title": "Acid transactions", "prerequisites": ["cs_fundamentals.databases"]},
    "sql.indexes": {"title": "Indexes", "prerequisites": ["cs_fundamentals.databases"]},
    "software_engineering.database_design": {"title": "Database design", "prerequisites": ["sql.normalization"]},
    "cs_fundamentals.operating_systems": {"title": "Operating systems", "prerequisites": []},
    "os.process_management": {"title": "Process management", "prerequisites": ["cs_fundamentals.operating_systems"]},
    "os.process_scheduling": {"title": "Process scheduling", "prerequisites": ["os.process_management"]},
    "os.cpu_scheduling_algorithms": {"title": "Cpu scheduling algorithms", "prerequisites": ["os.process_scheduling"]},
    "os.memory_management": {"title": "Memory management", "prerequisites": ["cs_fundamentals.operating_systems"]},
    "os.virtual_memory_paging": {"title": "Virtual memory paging", "prerequisites": ["os.memory_management"]},
    "os.concurrency_synchronization": {"title": "Concurrency synchronization", "prerequisites": ["os.process_management"]},
    "os.semaphores_mutex": {"title": "Semaphores mutex", "prerequisites": ["os.concurrency_synchronization"]},
    "os.deadlocks": {"title": "Deadlocks", "prerequisites": ["os.concurrency_synchronization"]},
    "os.inter_process_communication": {"title": "Inter process communication", "prerequisites": ["os.process_management"]},
    "os.file_systems": {"title": "File systems", "prerequisites": ["cs_fundamentals.operating_systems"]},
    "cs_fundamentals.networking": {"title": "Networking", "prerequisites": []},
    "networking.osi_model": {"title": "Osi model", "prerequisites": ["cs_fundamentals.networking"]},
    "networking.tcp_ip_stack": {"title": "Tcp ip stack", "prerequisites": ["cs_fundamentals.networking"]},
    "networking.ip_addressing": {"title": "Ip addressing", "prerequisites": ["networking.tcp_ip_stack"]},
    "networking.subnetting": {"title": "Subnetting", "prerequisites": ["networking.ip_addressing"]},
    "networking.switching": {"title": "Switching", "prerequisites": ["networking.osi_model"]},
    "networking.routing": {"title": "Routing", "prerequisites": ["networking.ip_addressing"]},
    "networking.dns": {"title": "Dns", "prerequisites": ["networking.tcp_ip_stack"]},
    "networking.dhcp": {"title": "Dhcp", "prerequisites": ["networking.ip_addressing"]},
    "networking.http_https": {"title": "Http https", "prerequisites": ["networking.tcp_ip_stack"]},
    "networking.ssl_tls": {"title": "Ssl tls", "prerequisites": ["networking.http_https"]},
    "networking.firewalls": {"title": "Firewalls", "prerequisites": ["networking.tcp_ip_stack"]},
    "software_engineering.git_version_control": {"title": "Git version control", "prerequisites": []},
    "software_engineering.branching_strategies": {"title": "Branching strategies", "prerequisites": ["software_engineering.git_version_control"]},
    "software_engineering.merge_rebase": {"title": "Merge rebase", "prerequisites": ["software_engineering.branching_strategies"]},
    "software_engineering.code_review": {"title": "Code review", "prerequisites": ["software_engineering.git_version_control"]},
    "software_engineering.testing_unit": {"title": "Testing unit", "prerequisites": ["coding.testing"]},
    "software_engineering.testing_integration": {"title": "Testing integration", "prerequisites": ["software_engineering.testing_unit"]},
    "software_engineering.testing_e2e": {"title": "Testing e2e", "prerequisites": ["software_engineering.testing_integration"]},
    "software_engineering.test_driven_development": {"title": "Test driven development", "prerequisites": ["software_engineering.testing_unit"]},
    "software_engineering.ci_cd_pipelines": {"title": "Ci cd pipelines", "prerequisites": ["software_engineering.git_version_control", "software_engineering.testing_unit"]},
    "software_engineering.docker_basics": {"title": "Docker basics", "prerequisites": ["cs_fundamentals.operating_systems"]},
    "software_engineering.deployment_strategies": {"title": "Deployment strategies", "prerequisites": ["software_engineering.ci_cd_pipelines"]},
    "software_engineering.api_design": {"title": "Api design", "prerequisites": ["networking.http_https"]},
    "software_engineering.monitoring_logging": {"title": "Monitoring logging", "prerequisites": ["software_engineering.deployment_strategies"]},
    "software_engineering.cloud_fundamentals": {"title": "Cloud fundamentals", "prerequisites": ["cs_fundamentals.networking"]},
    "reasoning.logical": {"title": "Logical", "prerequisites": []},
    "reasoning.series": {"title": "Series", "prerequisites": ["reasoning.number_series"]},
    "reasoning.seating_arrangements": {"title": "Seating arrangements", "prerequisites": ["reasoning.ordering_ranking"]},
    "reasoning.puzzles": {"title": "Puzzles", "prerequisites": ["reasoning.logical"]},
    "reasoning.constraint_satisfaction": {"title": "Constraint satisfaction", "prerequisites": ["reasoning.puzzles"]},
    "reasoning.deductive_elimination": {"title": "Deductive elimination", "prerequisites": ["reasoning.constraint_satisfaction"]},
    "reasoning.analytical_reasoning": {"title": "Analytical reasoning", "prerequisites": ["reasoning.logical"]},
    "reasoning.visual_reasoning": {"title": "Visual reasoning", "prerequisites": ["reasoning.nonverbal_reasoning"]},
    "behavioral.communication": {"title": "Communication", "prerequisites": []},
    "interview.communication": {"title": "Communication", "prerequisites": ["behavioral.communication"]},
    "behavioral_interview.star_method": {"title": "Star method", "prerequisites": ["interview.communication"]},
    "behavioral_interview.ownership": {"title": "Ownership", "prerequisites": ["behavioral_interview.star_method"]},
    "behavioral_interview.failure_stories": {"title": "Failure stories", "prerequisites": ["behavioral_interview.star_method"]},
    "behavioral_interview.teamwork_stories": {"title": "Teamwork stories", "prerequisites": ["behavioral_interview.star_method"]},
    "behavioral_interview.leadership_examples": {"title": "Leadership examples", "prerequisites": ["behavioral_interview.teamwork_stories"]},
    "behavioral_interview.conflict_resolution": {"title": "Conflict resolution", "prerequisites": ["behavioral_interview.teamwork_stories"]},
    "behavioral_interview.adaptability": {"title": "Adaptability", "prerequisites": ["behavioral_interview.star_method"]},
    "behavioral_interview.customer_focus": {"title": "Customer focus", "prerequisites": ["behavioral_interview.star_method"]},
    "behavioral_interview.time_management": {"title": "Time management", "prerequisites": ["behavioral_interview.star_method"]},
    "resume.content_quality": {"title": "Content quality", "prerequisites": ["interview.communication"]},
    "interview.technical": {"title": "Technical", "prerequisites": ["interview.communication"]},
    "technical_interview.problem_solving_approach": {"title": "Problem solving approach", "prerequisites": ["computational_thinking.understanding_problems"]},
    "technical_interview.communication_during_interview": {"title": "Communication during interview", "prerequisites": ["interview.communication"]},
    "technical_interview.code_walkthrough": {"title": "Code walkthrough", "prerequisites": ["technical_interview.problem_solving_approach"]},
    "technical_interview.complexity_explanation": {"title": "Complexity explanation", "prerequisites": ["computational_thinking.time_space_complexity"]},
    "technical_interview.edge_case_handling": {"title": "Edge case handling", "prerequisites": ["computational_thinking.boundary_conditions"]},
    "technical_interview.debugging_interview": {"title": "Debugging interview", "prerequisites": ["computational_thinking.debugging"]},
    "cs_fundamentals.oops": {"title": "Object-oriented programming fundamentals", "prerequisites": ["coding.classes"]},
})


SKILL_PREREQUISITES.update({"interview.tradeoff_reasoning": {"title": "Trade-off reasoning", "prerequisites": ["technical_interview.complexity_explanation"]}})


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
    target_skill_id = graph_skill_id(target_skill_id) or target_skill_id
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
    """Read canonical persisted levels and offer a released learning handoff.

    The legacy score-based graph builder is kept for compatibility, but
    learner-facing readiness uses the same level-3 gate as the daily scheduler.
    Never return a private authored payload or require an upfront diagnostic.
    """
    from app.services.skill_assessment import get_user_skills
    from app.content.curriculum.registry import LESSON_SLUGS, get_lesson_dict
    from app.content.lesson_access import lesson_available, lesson_skill_id

    target = graph_skill_id(target_skill_id)
    if target not in SKILL_PREREQUISITES:
        return {"plan": {"target_skill_id": target_skill_id, "status": "unknown_skill",
                         "prerequisites": [], "next_action": "map_curriculum_skill"}, "next_step": None}
    errors = validate_prerequisite_graph()
    if errors:
        return {"plan": {"target_skill_id": target, "status": "invalid_graph",
                         "graph_errors": errors, "prerequisites": []}, "next_step": None}

    states = {s["name"]: s for s in await get_user_skills(user_id) if is_canonical(s.get("name"))}
    items = []
    for sid in _ordered_prerequisites(target):
        row = states.get(sid, {})
        value = row.get("mastery_level")
        level = int(value[-1]) if isinstance(value, str) and value in {f"level_{i}" for i in range(6)} else value if type(value) is int and 0 <= value <= 5 else 0
        count = int(row.get("distinct_questions", 0))
        status = "ready" if level >= 3 and count >= 6 else "not_assessed" if not count else "needs_review"
        items.append({"skill_id": sid, "title": SKILL_PREREQUISITES[sid]["title"],
                      "status": status, "mastery_level": level if count else None,
                      "attempts": count})
    blockers = [item for item in items if item["status"] != "ready"]
    next_skill = blockers[0]["skill_id"] if blockers else target
    next_action = "teach_prerequisite" if blockers else "teach_target"
    plan = {"target_skill_id": target, "target_title": SKILL_PREREQUISITES[target]["title"],
            "status": "prerequisite_gap" if blockers else "ready",
            "prerequisites": items, "blockers": [item["skill_id"] for item in blockers],
            "minimum_mastery_level": 3, "minimum_independent_attempts": 6,
            "next_action": next_action}
    step = {"kind": next_action, "skill_id": next_skill,
            "title": SKILL_PREREQUISITES[next_skill]["title"], "content_status": "no_released_lesson"}
    for slug in dict.fromkeys(LESSON_SLUGS):
        raw = get_lesson_dict(slug)
        if lesson_skill_id(raw) == next_skill and lesson_available(raw, slug):
            step.update(content_status="ready", lesson_id=slug)
            break
    return {"plan": plan, "next_step": step}


async def SKILL_PREREQUISITES_stub(user_id: str) -> dict:
    """Stub for SKILL_PREREQUISITES."""
    return {"user_id": user_id}
