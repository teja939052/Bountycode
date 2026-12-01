#!/usr/bin/env python3
"""Generate Java lesson packages."""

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

java_lessons = []

# Classes and objects
java_lessons.append((
    "java.classes.objects.02", "java.classes_objects_java", "Java Classes — Fields and Methods", 20,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe object instantiation and method invocation",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Define Java class with fields and methods", {},
                 ["run_tests", "submit"], "java.classes.objects.02.assess"),
    ],
    make_personalization("java.classes_objects_java", "class definition"),
    []
))

java_lessons.append((
    "java.classes.constructors.01", "java.classes_objects_java", "Java Constructors — Object Initialization", 20,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Trace constructor execution during object creation",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Implement constructors with parameters", {},
                 ["run_tests", "submit"], "java.classes.constructors.01.assess"),
    ],
    make_personalization("java.classes_objects_java", "constructor initialization"),
    ["java.classes.objects.02"]
))

java_lessons.append((
    "java.classes.this_keyword.01", "java.access_modifiers", "Java this Keyword — Disambiguating Fields", 15,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe this.field vs parameter name shadowing",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Use this to distinguish fields from parameters", {},
                 ["run_tests", "submit"], "java.classes.this_keyword.01.assess"),
    ],
    make_personalization("java.access_modifiers", "this reference"),
    ["java.classes.objects.02"]
))

# Inheritance
java_lessons.append((
    "java.inheritance.extends.01", "java.inheritance_java", "Java Inheritance — extends Keyword", 25,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe subclass inheriting superclass members",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("construct", "construct", "code_sandbox", True,
                 "Create subclass using extends", {},
                 ["run_tests", "submit"], "java.inheritance.extends.01.assess"),
    ],
    make_personalization("java.inheritance_java", "class inheritance"),
    ["java.classes.objects.02"]
))

java_lessons.append((
    "java.inheritance.super.01", "java.inheritance_java", "Java super Keyword — Calling Superclass", 20,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe super() calling superclass constructor",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Use super() in subclass constructors", {},
                 ["run_tests", "submit"], "java.inheritance.super.01.assess"),
    ],
    make_personalization("java.inheritance_java", "super constructor call"),
    ["java.inheritance.extends.01"]
))

# Interfaces
java_lessons.append((
    "java.interfaces.01", "java.interfaces", "Java Interfaces — Contract Definition", 20,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe interface method signatures without implementation",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("construct", "construct", "code_sandbox", True,
                 "Implement interface in class", {},
                 ["run_tests", "submit"], "java.interfaces.01.assess"),
    ],
    make_personalization("java.interfaces", "interface contract"),
    ["java.classes.objects.02"]
))

java_lessons.append((
    "java.interfaces.multiple.01", "java.interfaces", "Java Multiple Interface Implementation", 20,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe class implementing multiple interfaces",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Implement multiple interfaces in one class", {},
                 ["run_tests", "submit"], "java.interfaces.multiple.01.assess"),
    ],
    make_personalization("java.interfaces", "multiple interfaces"),
    ["java.interfaces.01"]
))

# Polymorphism
java_lessons.append((
    "java.polymorphism.overriding.01", "java.method_overriding", "Java Method Overriding — Dynamic Dispatch", 25,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe overridden method called through superclass reference",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("debug", "debug", "execution_stepper", False,
                 "Identify missing @Override annotation issues",
                 {"program": []},
                 ["step_forward", "step_backward"], misconception_ids=["java.overriding.missing_annotation"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Override methods with @Override annotation", {},
                 ["run_tests", "submit"], "java.polymorphism.overriding.01.assess"),
    ],
    make_personalization("java.method_overriding", "dynamic method dispatch"),
    ["java.inheritance.extends.01"]
))

java_lessons.append((
    "java.polymorphism.overloading.01", "java.method_overloading", "Java Method Overloading — Same Name Different Params", 15,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe overloaded methods selected by argument types",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Create overloaded methods with different signatures", {},
                 ["run_tests", "submit"], "java.polymorphism.overloading.01.assess"),
    ],
    make_personalization("java.method_overloading", "compile-time binding"),
    ["java.classes.objects.02"]
))

# Abstract classes
java_lessons.append((
    "java.abstract_classes.01", "java.abstract_classes", "Java Abstract Classes — Partial Implementation", 20,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe abstract class with unimplemented methods",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Create abstract class and concrete subclass", {},
                 ["run_tests", "submit"], "java.abstract_classes.01.assess"),
    ],
    make_personalization("java.abstract_classes", "abstract template"),
    ["java.classes.objects.02"]
))

# Exceptions
java_lessons.append((
    "java.exceptions.try_catch.01", "java.exception_handling_java", "Java Exception Handling — try/catch/finally", 20,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe exception caught by matching catch block",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("debug", "debug", "execution_stepper", False,
                 "Identify uncaught exception propagating up call stack",
                 {"program": []},
                 ["step_forward", "step_backward"], misconception_ids=["java.exceptions.uncaught"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Handle exceptions with try/catch/finally", {},
                 ["run_tests", "submit"], "java.exceptions.try_catch.01.assess"),
    ],
    make_personalization("java.exception_handling_java", "exception safety"),
    ["java.classes.objects.02"]
))

java_lessons.append((
    "java.exceptions.checked_vs_unchecked.01", "java.exception_handling_java", "Java Checked vs Unchecked Exceptions", 20,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe compile-time checking of checked exceptions",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Distinguish and handle checked vs unchecked exceptions", {},
                 ["run_tests", "submit"], "java.exceptions.checked_vs_unchecked.01.assess"),
    ],
    make_personalization("java.exception_handling_java", "exception types"),
    ["java.exceptions.try_catch.01"]
))

# Collections
java_lessons.append((
    "java.collections.list.02", "java.collections_framework", "Java ArrayList — Dynamic Array", 20,
    [
        activity("discover", "discover", "array_lab", False,
                 "Observe ArrayList element access and modification",
                 {"algorithm": "traverse", "array": [10, 20, 30, 40, 50]},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Use ArrayList add, get, remove operations", {},
                 ["run_tests", "submit"], "java.collections.list.02.assess"),
    ],
    make_personalization("java.collections_framework", "ArrayList operations"),
    []
))

java_lessons.append((
    "java.collections.hashmap.01", "java.collections_framework", "Java HashMap — Key-Value Storage", 20,
    [
        activity("discover", "discover", "hash_table_lab", False,
                 "Observe hash-based key-value lookup",
                 {"capacity": 16, "load_factor": 0.75, "collision_strategy": "chaining"},
                 ["put", "get"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Use HashMap put, get, containsKey", {},
                 ["run_tests", "submit"], "java.collections.hashmap.01.assess"),
    ],
    make_personalization("java.collections_framework", "HashMap operations"),
    ["java.collections.list.02"]
))

java_lessons.append((
    "java.collections.hashset.01", "java.collections_framework", "Java HashSet — Unique Elements", 15,
    [
        activity("discover", "discover", "hash_table_lab", False,
                 "Observe set deduplication behavior",
                 {"capacity": 16, "load_factor": 0.75, "collision_strategy": "chaining"},
                 ["put"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Use HashSet for unique element storage", {},
                 ["run_tests", "submit"], "java.collections.hashset.01.assess"),
    ],
    make_personalization("java.collections_framework", "HashSet uniqueness"),
    ["java.collections.hashmap.01"]
))

java_lessons.append((
    "java.collections.iterator.01", "java.collections_framework", "Java Iterator — Traversing Collections", 15,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe Iterator hasNext() and next() pattern",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Use Iterator to traverse collection", {},
                 ["run_tests", "submit"], "java.collections.iterator.01.assess"),
    ],
    make_personalization("java.collections_framework", "iterator traversal"),
    ["java.collections.list.02"]
))

# Strings
java_lessons.append((
    "java.strings.immutable.01", "java.classes_objects_java", "Java String Immutability", 15,
    [
        activity("discover", "discover", "memory_pointer", False,
                 "Observe that String objects cannot be modified",
                 {"array_size": 5, "element_size": 2, "base_address": 7000, "initial_values": [72, 101, 108, 108, 111]},
                 ["declare_pointer", "dereference_read"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Use String methods creating new objects", {},
                 ["run_tests", "submit"], "java.strings.immutable.01.assess"),
    ],
    make_personalization("java.classes_objects_java", "string immutability"),
    []
))

java_lessons.append((
    "java.strings.stringbuilder.01", "java.classes_objects_java", "Java StringBuilder — Mutable String", 15,
    [
        activity("discover", "discover", "memory_pointer", False,
                 "Observe StringBuilder append modifying in place",
                 {"array_size": 10, "element_size": 2, "base_address": 8000, "initial_values": [72, 101, 108, 108, 111, 32, 87, 111, 114, 108]},
                 ["declare_pointer", "dereference_read"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Use StringBuilder for efficient string building", {},
                 ["run_tests", "submit"], "java.strings.stringbuilder.01.assess"),
    ],
    make_personalization("java.classes_objects_java", "mutable string building"),
    ["java.strings.immutable.01"]
))

# Access modifiers
java_lessons.append((
    "java.access_modifiers.private.01", "java.access_modifiers", "Java private Modifier — Data Hiding", 15,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe private field inaccessible from outside class",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Use private fields with public getters/setters", {},
                 ["run_tests", "submit"], "java.access_modifiers.private.01.assess"),
    ],
    make_personalization("java.access_modifiers", "data encapsulation"),
    ["java.classes.objects.02"]
))

java_lessons.append((
    "java.access_modifiers.static.01", "java.static_keyword", "Java static — Class-level Members", 20,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe static field shared across all instances",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Use static fields and methods", {},
                 ["run_tests", "submit"], "java.access_modifiers.static.01.assess"),
    ],
    make_personalization("java.static_keyword", "class-level state"),
    ["java.classes.objects.02"]
))

java_lessons.append((
    "java.access_modifiers.final.01", "java.final_keyword", "Java final — Constants and Prevention", 15,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe final field cannot be reassigned",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Use final for constants and preventing override", {},
                 ["run_tests", "submit"], "java.access_modifiers.final.01.assess"),
    ],
    make_personalization("java.final_keyword", "immutability and prevention"),
    ["java.access_modifiers.private.01"]
))

# Arrays
java_lessons.append((
    "java.arrays.02", "coding.arrays", "Java Arrays — Declaration and Access", 15,
    [
        activity("discover", "discover", "array_lab", False,
                 "Observe fixed-size array indexing",
                 {"algorithm": "traverse", "array": [5, 10, 15, 20, 25]},
                 ["step_forward", "step_backward"]),
        activity("debug", "debug", "array_lab", False,
                 "Identify ArrayIndexOutOfBoundsException",
                 {"algorithm": "traverse", "array": [5, 10, 15]},
                 ["step_forward", "step_backward"], misconception_ids=["java.arrays.out_of_bounds"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Declare and access Java arrays", {},
                 ["run_tests", "submit"], "java.arrays.02.assess"),
    ],
    make_personalization("java.arrays", "fixed-size array"),
    []
))

java_lessons.append((
    "java.arrays.multidimensional.01", "coding.arrays", "Java 2D Arrays — Arrays of Arrays", 20,
    [
        activity("discover", "discover", "array_lab", False,
                 "Observe nested array traversal",
                 {"algorithm": "traverse", "array": [1, 2, 3, 4, 5, 6]},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Declare and access 2D arrays", {},
                 ["run_tests", "submit"], "java.arrays.multidimensional.01.assess"),
    ],
    make_personalization("java.arrays", "multi-dimensional arrays"),
    ["java.arrays.02"]
))

# Methods
java_lessons.append((
    "java.methods.01", "java.classes_objects_java", "Java Methods — Definition and Invocation", 15,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Trace method call and return value",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Write methods with parameters and return values", {},
                 ["run_tests", "submit"], "java.methods.01.assess"),
    ],
    make_personalization("java.classes_objects_java", "method definition"),
    ["java.classes.objects.02"]
))

# Packages
java_lessons.append((
    "java.packages.01", "coding.modules", "Java Packages — Organizing Classes", 15,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe package declaration and import",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Create classes in packages with imports", {},
                 ["run_tests", "submit"], "java.packages.01.assess"),
    ],
    make_personalization("java.modules", "package organization"),
    ["java.classes.objects.02"]
))

# JVM
java_lessons.append((
    "java.jvm.architecture.01", "java.jvm_architecture", "Java JVM — Bytecode Execution", 15,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe JVM executing bytecode instructions",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Explain compilation to bytecode and execution", {},
                 ["run_tests", "submit"], "java.jvm.architecture.01.assess"),
    ],
    make_personalization("java.jvm_architecture", "bytecode execution"),
    []
))

for lesson_id, skill_id, title, minutes, activities, pers, prereqs in java_lessons:
    write_lesson(lesson_id, 1, skill_id, title, minutes, "discovery_lab",
                 activities, personalization_metadata=pers, prerequisites=prereqs)

print(f"Java lessons created: {len(java_lessons)}")
