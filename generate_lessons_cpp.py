#!/usr/bin/env python3
"""Generate C++ lesson packages."""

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

cpp_lessons = []

# References
cpp_lessons.append((
    "cpp.references.intro.01", "cpp.references", "C++ References — Basics", 15,
    [
        activity("discover", "discover", "memory_pointer", False,
                 "Understand that C++ references are aliases to existing variables",
                 {"array_size": 3, "element_size": 4, "base_address": 1000, "initial_values": [10, 20, 30]},
                 ["declare_pointer", "assign_pointer", "dereference_read"]),
        activity("construct", "construct", "code_sandbox", True,
                 "Declare and use C++ references", {},
                 ["run_tests", "submit"], "cpp.references.intro.01.assess",
                 misconception_ids=["cpp.references.confused_with_pointers"]),
    ],
    make_personalization("cpp.references", "reference aliasing"),
    ["coding.variables"]
))

cpp_lessons.append((
    "cpp.references.function_params.01", "cpp.references", "C++ References as Function Parameters", 20,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe pass-by-reference modifying original variables",
                 {"program": [
                     {"op": "assign", "variable": "x", "expression": {"kind": "literal", "value": 5}},
                     {"op": "print", "expression": {"kind": "variable", "name": "x"}}
                 ]},
                 ["step_forward", "step_backward"]),
        activity("debug", "debug", "execution_stepper", False,
                 "Identify when pass-by-value fails to modify caller",
                 {"program": [
                     {"op": "assign", "variable": "x", "expression": {"kind": "literal", "value": 5}}
                 ]},
                 ["step_forward", "step_backward"], misconception_ids=["cpp.references.pass_by_value_vs_ref"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Write functions using reference parameters", {},
                 ["run_tests", "submit"], "cpp.references.function_params.01.assess"),
    ],
    make_personalization("cpp.references", "reference parameters"),
    ["cpp.references.intro.01"]
))

# STL containers
cpp_lessons.append((
    "cpp.stl.vector.02", "cpp.stl_containers", "C++ std::vector — Dynamic Arrays", 20,
    [
        activity("discover", "discover", "array_lab", False,
                 "Observe vector growth and element access",
                 {"algorithm": "traverse", "array": [1, 2, 3, 4, 5]},
                 ["step_forward", "step_backward"]),
        activity("construct", "construct", "code_sandbox", True,
                 "Use std::vector push_back and access", {},
                 ["run_tests", "submit"], "cpp.stl.vector.02.assess"),
    ],
    make_personalization("cpp.stl_containers", "vector operations"),
    ["coding.arrays"]
))

cpp_lessons.append((
    "cpp.stl.vector.iterators.01", "cpp.stl_containers", "C++ Vector Iterators", 20,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Trace iterator traversal over vector elements",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Iterate over vector using iterators", {},
                 ["run_tests", "submit"], "cpp.stl.vector.iterators.01.assess"),
    ],
    make_personalization("cpp.stl_containers", "iterator traversal"),
    ["cpp.stl.vector.02"]
))

cpp_lessons.append((
    "cpp.stl.map.01", "cpp.stl_containers", "C++ std::map — Key-Value Mapping", 20,
    [
        activity("discover", "discover", "hash_table_lab", False,
                 "Observe hash-based key-value lookup",
                 {"capacity": 8, "load_factor": 0.75, "collision_strategy": "chaining"},
                 ["put", "get"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Insert and lookup in std::map", {},
                 ["run_tests", "submit"], "cpp.stl.map.01.assess"),
    ],
    make_personalization("cpp.stl_containers", "map operations"),
    ["coding.dicts"]
))

cpp_lessons.append((
    "cpp.stl.set.01", "cpp.stl_containers", "C++ std::set — Unique Elements", 15,
    [
        activity("discover", "discover", "hash_table_lab", False,
                 "Observe set deduplication behavior",
                 {"capacity": 8, "load_factor": 0.75, "collision_strategy": "chaining"},
                 ["put"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Use std::set for unique element storage", {},
                 ["run_tests", "submit"], "cpp.stl.set.01.assess"),
    ],
    make_personalization("cpp.stl_containers", "set uniqueness"),
    ["cpp.stl.map.01"]
))

# Classes and objects
cpp_lessons.append((
    "cpp.classes.objects.02", "cpp.classes_objects", "C++ Classes — Member Data and Methods", 20,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe object state and method calls",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Define class with data members and methods", {},
                 ["run_tests", "submit"], "cpp.classes.objects.02.assess"),
    ],
    make_personalization("cpp.classes_objects", "class definition"),
    ["coding.classes"]
))

cpp_lessons.append((
    "cpp.classes.constructors.01", "cpp.classes_objects", "C++ Constructors and Destructors", 20,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Trace object construction and destruction order",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("debug", "debug", "execution_stepper", False,
                 "Identify missing initialization issues",
                 {"program": []},
                 ["step_forward", "step_backward"], misconception_ids=["cpp.constructors.uninitialized_members"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Implement constructors and destructors", {},
                 ["run_tests", "submit"], "cpp.classes.constructors.01.assess"),
    ],
    make_personalization("cpp.classes_objects", "constructor/destructor lifecycle"),
    ["cpp.classes.objects.02"]
))

cpp_lessons.append((
    "cpp.classes.inheritance.02", "cpp.inheritance", "C++ Inheritance — Base and Derived", 25,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe derived class inheriting base members",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("construct", "construct", "code_sandbox", True,
                 "Create derived class from base class", {},
                 ["run_tests", "submit"], "cpp.classes.inheritance.02.assess"),
    ],
    make_personalization("cpp.inheritance", "inheritance hierarchy"),
    ["cpp.classes.objects.02"]
))

cpp_lessons.append((
    "cpp.classes.polymorphism.01", "cpp.polymorphism", "C++ Polymorphism — Virtual Functions", 25,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe virtual function dispatch through base pointer",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("debug", "debug", "execution_stepper", False,
                 "Identify missing virtual keyword issues",
                 {"program": []},
                 ["step_forward", "step_backward"], misconception_ids=["cpp.polymorphism.non_virtual_dispatch"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Implement virtual functions and override", {},
                 ["run_tests", "submit"], "cpp.classes.polymorphism.01.assess"),
    ],
    make_personalization("cpp.polymorphism", "dynamic dispatch"),
    ["cpp.classes.inheritance.02"]
))

cpp_lessons.append((
    "cpp.classes.encapsulation.01", "cpp.encapsulation", "C++ Encapsulation — Access Modifiers", 15,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe public vs private member access",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Use private data with public getters/setters", {},
                 ["run_tests", "submit"], "cpp.classes.encapsulation.01.assess"),
    ],
    make_personalization("cpp.encapsulation", "data hiding"),
    ["cpp.classes.objects.02"]
))

# Templates
cpp_lessons.append((
    "cpp.templates.function.01", "cpp.templates", "C++ Function Templates", 20,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe template instantiation for different types",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Write a function template", {},
                 ["run_tests", "submit"], "cpp.templates.function.01.assess"),
    ],
    make_personalization("cpp.templates", "generic programming"),
    ["cpp.classes.objects.02"]
))

cpp_lessons.append((
    "cpp.templates.class.01", "cpp.templates", "C++ Class Templates", 20,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe class template instantiation",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Write a class template", {},
                 ["run_tests", "submit"], "cpp.templates.class.01.assess"),
    ],
    make_personalization("cpp.templates", "template classes"),
    ["cpp.templates.function.01"]
))

# STL algorithms
cpp_lessons.append((
    "cpp.stl.sort.01", "cpp.stl_algorithms", "C++ std::sort — Algorithm Usage", 20,
    [
        activity("discover", "discover", "sorting_lab", False,
                 "Observe std::sort comparisons and swaps",
                 {"algorithm": "quick_sort", "array": [5, 2, 8, 1, 9]},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Sort a vector using std::sort", {},
                 ["run_tests", "submit"], "cpp.stl.sort.01.assess"),
    ],
    make_personalization("cpp.stl_algorithms", "sorting algorithm"),
    ["dsa.sorting"]
))

cpp_lessons.append((
    "cpp.stl.algorithms.find.01", "cpp.stl_algorithms", "C++ std::find — Linear Search Algorithm", 15,
    [
        activity("discover", "discover", "array_lab", False,
                 "Observe linear search through elements",
                 {"algorithm": "linear_search", "array": [3, 7, 2, 9, 1], "target": 9},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Use std::find to locate element", {},
                 ["run_tests", "submit"], "cpp.stl.algorithms.find.01.assess"),
    ],
    make_personalization("cpp.stl_algorithms", "find algorithm"),
    ["dsa.searching"]
))

# Smart pointers
cpp_lessons.append((
    "cpp.smart_pointers.unique.01", "cpp.smart_pointers", "C++ std::unique_ptr — Exclusive Ownership", 20,
    [
        activity("discover", "discover", "memory_pointer", False,
                 "Understand unique_ptr exclusive ownership model",
                 {"array_size": 3, "element_size": 8, "base_address": 2000, "initial_values": [1, 2, 3]},
                 ["declare_pointer", "assign_pointer", "dereference_read"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Use std::unique_ptr for resource management", {},
                 ["run_tests", "submit"], "cpp.smart_pointers.unique.01.assess"),
    ],
    make_personalization("cpp.smart_pointers", "unique ownership"),
    ["c.pointers.dereference.02"]
))

cpp_lessons.append((
    "cpp.smart_pointers.shared.01", "cpp.smart_pointers", "C++ std::shared_ptr — Shared Ownership", 20,
    [
        activity("discover", "discover", "memory_pointer", False,
                 "Observe reference counting with shared_ptr",
                 {"array_size": 3, "element_size": 8, "base_address": 3000, "initial_values": [10, 20, 30]},
                 ["declare_pointer", "assign_pointer", "dereference_read"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Use std::shared_ptr for shared resources", {},
                 ["run_tests", "submit"], "cpp.smart_pointers.shared.01.assess"),
    ],
    make_personalization("cpp.smart_pointers", "shared ownership"),
    ["cpp.smart_pointers.unique.01"]
))

# Move semantics
cpp_lessons.append((
    "cpp.move_semantics.01", "cpp.move_semantics", "C++ Move Semantics — rvalue References", 25,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe move vs copy behavior",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("debug", "debug", "execution_stepper", False,
                 "Identify unnecessary copy overhead",
                 {"program": []},
                 ["step_forward", "step_backward"], misconception_ids=["cpp.move.unnecessary_copy"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Implement move constructor and move assignment", {},
                 ["run_tests", "submit"], "cpp.move_semantics.01.assess"),
    ],
    make_personalization("cpp.move_semantics", "move vs copy"),
    ["cpp.classes.constructors.01"]
))

# Exception handling
cpp_lessons.append((
    "cpp.exception_handling.01", "cpp.exception_handling_cpp", "C++ Exception Handling — try/catch", 20,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe exception propagation through call stack",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("debug", "debug", "execution_stepper", False,
                 "Identify uncaught exception scenarios",
                 {"program": []},
                 ["step_forward", "step_backward"], misconception_ids=["cpp.exceptions.uncaught"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Write try/catch blocks for error handling", {},
                 ["run_tests", "submit"], "cpp.exception_handling.01.assess"),
    ],
    make_personalization("cpp.exception_handling_cpp", "exception safety"),
    ["coding.error_handling"]
))

# Namespaces
cpp_lessons.append((
    "cpp.namespaces.01", "cpp.namespaces", "C++ Namespaces — Name Collision Avoidance", 15,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe namespace scope resolution",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Use namespaces to organize code", {},
                 ["run_tests", "submit"], "cpp.namespaces.01.assess"),
    ],
    make_personalization("cpp.namespaces", "scope resolution"),
    ["coding.modules"]
))

# Operator overloading
cpp_lessons.append((
    "cpp.operator_overloading.01", "cpp.operator_overloading", "C++ Operator Overloading", 20,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe overloaded operator behavior",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Implement overloaded + operator", {},
                 ["run_tests", "submit"], "cpp.operator_overloading.01.assess"),
    ],
    make_personalization("cpp.operator_overloading", "operator semantics"),
    ["cpp.classes.objects.02"]
))

# Object lifetime
cpp_lessons.append((
    "cpp.object_lifetime.01", "cpp.object_lifetime", "C++ Object Lifetime — Stack vs Heap", 20,
    [
        activity("discover", "discover", "memory_pointer", False,
                 "Observe stack vs heap allocation lifetimes",
                 {"array_size": 5, "element_size": 8, "base_address": 4000, "initial_values": [1, 2, 3, 4, 5]},
                 ["declare_pointer", "assign_pointer"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Manage object lifetime correctly", {},
                 ["run_tests", "submit"], "cpp.object_lifetime.01.assess"),
    ],
    make_personalization("cpp.object_lifetime", "stack vs heap"),
    ["cpp.move_semantics.01"]
))

# STL algorithms - transform
cpp_lessons.append((
    "cpp.stl.transform.01", "cpp.stl_algorithms", "C++ std::transform — Element-wise Operations", 15,
    [
        activity("discover", "discover", "array_lab", False,
                 "Observe element-wise transformation",
                 {"algorithm": "traverse", "array": [1, 2, 3, 4, 5]},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Use std::transform on a container", {},
                 ["run_tests", "submit"], "cpp.stl.transform.01.assess"),
    ],
    make_personalization("cpp.stl_algorithms", "transform algorithm"),
    ["cpp.stl.vector.02"]
))

# Friend functions
cpp_lessons.append((
    "cpp.friend.01", "cpp.encapsulation", "C++ Friend Functions and Classes", 15,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Understand friend access to private members",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Use friend function for controlled access", {},
                 ["run_tests", "submit"], "cpp.friend.01.assess"),
    ],
    make_personalization("cpp.encapsulation", "friend access"),
    ["cpp.classes.encapsulation.01"]
))

# Copy constructor
cpp_lessons.append((
    "cpp.copy_constructor.01", "cpp.classes_objects", "C++ Copy Constructor — Deep vs Shallow Copy", 20,
    [
        activity("discover", "discover", "memory_pointer", False,
                 "Observe shallow copy vs deep copy behavior",
                 {"array_size": 4, "element_size": 8, "base_address": 5000, "initial_values": [10, 20, 30, 40]},
                 ["declare_pointer", "assign_pointer", "dereference_read"]),
        activity("debug", "debug", "memory_pointer", False,
                 "Identify double-free from shallow copy",
                 {"array_size": 4, "element_size": 8, "base_address": 5000, "initial_values": [10, 20, 30, 40]},
                 ["declare_pointer", "assign_pointer"], misconception_ids=["cpp.copy.shallow_double_free"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Implement deep copy constructor", {},
                 ["run_tests", "submit"], "cpp.copy_constructor.01.assess"),
    ],
    make_personalization("cpp.classes_objects", "copy semantics"),
    ["cpp.classes.constructors.01"]
))

# Multiple inheritance
cpp_lessons.append((
    "cpp.multiple_inheritance.01", "cpp.inheritance", "C++ Multiple Inheritance — Diamond Problem", 25,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe ambiguity in multiple inheritance",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("debug", "debug", "execution_stepper", False,
                 "Identify diamond inheritance ambiguity",
                 {"program": []},
                 ["step_forward", "step_backward"], misconception_ids=["cpp.multi_inheritance.diamond_ambiguity"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Resolve diamond problem with virtual inheritance", {},
                 ["run_tests", "submit"], "cpp.multiple_inheritance.01.assess"),
    ],
    make_personalization("cpp.inheritance", "multiple inheritance"),
    ["cpp.classes.inheritance.02"]
))

for lesson_id, skill_id, title, minutes, activities, pers, prereqs in cpp_lessons:
    write_lesson(lesson_id, 1, skill_id, title, minutes, "discovery_lab",
                 activities, personalization_metadata=pers, prerequisites=prereqs)

print(f"C++ lessons created: {len(cpp_lessons)}")
