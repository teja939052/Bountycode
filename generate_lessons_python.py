#!/usr/bin/env python3
"""Generate Python lesson packages."""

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

python_lessons = []

# Variables and types
python_lessons.append((
    "python.variables.types.01", "python.object_references", "Python Variables and Dynamic Typing", 15,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe Python variables as references to objects",
                 {"program": [
                     {"op": "assign", "variable": "x", "expression": {"kind": "literal", "value": 10}},
                     {"op": "print", "expression": {"kind": "variable", "name": "x"}},
                     {"op": "assign", "variable": "x", "expression": {"kind": "literal", "value": "hello"}},
                     {"op": "print", "expression": {"kind": "variable", "name": "x"}}
                 ]},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Declare and reassign variables of different types", {},
                 ["run_tests", "submit"], "python.variables.types.01.assess"),
    ],
    make_personalization("python.object_references", "variable binding"),
    []
))

python_lessons.append((
    "python.mutability.01", "python.mutable_immutable", "Python Mutable vs Immutable Objects", 20,
    [
        activity("discover", "discover", "memory_pointer", False,
                 "Observe that immutable objects cannot be changed in place",
                 {"array_size": 3, "element_size": 8, "base_address": 1000, "initial_values": [1, 2, 3]},
                 ["declare_pointer", "assign_pointer", "dereference_read"]),
        activity("debug", "debug", "memory_pointer", False,
                 "Identify unintended mutation of shared immutable objects",
                 {"array_size": 3, "element_size": 8, "base_address": 1000, "initial_values": [1, 2, 3]},
                 ["declare_pointer", "assign_pointer"], misconception_ids=["python.mutability.shared_reference"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Distinguish mutable and immutable types", {},
                 ["run_tests", "submit"], "python.mutability.01.assess"),
    ],
    make_personalization("python.mutable_immutable", "mutability semantics"),
    ["python.variables.types.01"]
))

python_lessons.append((
    "python.collections.lists.01", "python.lists", "Python Lists — Creation and Access", 15,
    [
        activity("discover", "discover", "array_lab", False,
                 "Observe list indexing and element access",
                 {"algorithm": "traverse", "array": [10, 20, 30, 40, 50]},
                 ["step_forward", "step_backward"]),
        activity("construct", "construct", "code_sandbox", True,
                 "Create and index Python lists", {},
                 ["run_tests", "submit"], "python.collections.lists.01.assess"),
    ],
    make_personalization("python.lists", "list indexing"),
    ["python.variables.types.01"]
))

python_lessons.append((
    "python.collections.lists.slicing.01", "python.lists", "Python List Slicing", 15,
    [
        activity("discover", "discover", "array_lab", False,
                 "Observe slice extraction from list",
                 {"algorithm": "traverse", "array": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Use list slicing with start, stop, step", {},
                 ["run_tests", "submit"], "python.collections.lists.slicing.01.assess"),
    ],
    make_personalization("python.lists", "slice notation"),
    ["python.collections.lists.01"]
))

python_lessons.append((
    "python.collections.dicts.01", "python.dicts", "Python Dictionaries — Key-Value Storage", 20,
    [
        activity("discover", "discover", "hash_table_lab", False,
                 "Observe dictionary key-value lookup",
                 {"capacity": 8, "load_factor": 0.75, "collision_strategy": "chaining"},
                 ["put", "get"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Create and query Python dictionaries", {},
                 ["run_tests", "submit"], "python.collections.dicts.01.assess"),
    ],
    make_personalization("python.dicts", "dict operations"),
    ["python.variables.types.01"]
))

python_lessons.append((
    "python.collections.sets.01", "python.sets", "Python Sets — Unique Elements", 15,
    [
        activity("discover", "discover", "hash_table_lab", False,
                 "Observe set deduplication and membership tests",
                 {"capacity": 8, "load_factor": 0.75, "collision_strategy": "chaining"},
                 ["put"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Use Python sets for unique elements", {},
                 ["run_tests", "submit"], "python.collections.sets.01.assess"),
    ],
    make_personalization("python.sets", "set uniqueness"),
    ["python.collections.dicts.01"]
))

# Functions
python_lessons.append((
    "python.functions.def.01", "python.functions", "Python Function Definition and Calls", 15,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Trace function call stack and return values",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Define and call Python functions", {},
                 ["run_tests", "submit"], "python.functions.def.01.assess"),
    ],
    make_personalization("python.functions", "function definition"),
    ["python.variables.types.01"]
))

python_lessons.append((
    "python.functions.scope.01", "python.scope", "Python Variable Scope — Local vs Global", 20,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe local variable shadowing global",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("debug", "debug", "execution_stepper", False,
                 "Identify UnboundLocalError from scope confusion",
                 {"program": []},
                 ["step_forward", "step_backward"], misconception_ids=["python.scope.local_shadows_global"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Use global and nonlocal keywords correctly", {},
                 ["run_tests", "submit"], "python.functions.scope.01.assess"),
    ],
    make_personalization("python.scope", "lexical scoping"),
    ["python.functions.def.01"]
))

python_lessons.append((
    "python.functions.default_args.01", "python.parameters", "Python Default Arguments and Mutable Defaults", 20,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe mutable default argument persistence across calls",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("debug", "debug", "execution_stepper", False,
                 "Identify shared mutable default bug",
                 {"program": []},
                 ["step_forward", "step_backward"], misconception_ids=["python.defaults.mutable_shared"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Use None sentinel for mutable default parameters", {},
                 ["run_tests", "submit"], "python.functions.default_args.01.assess"),
    ],
    make_personalization("python.parameters", "default argument pitfalls"),
    ["python.functions.def.01"]
))

# Conditionals and loops
python_lessons.append((
    "python.conditionals.if_else.01", "python.conditionals", "Python if/elif/else Conditionals", 15,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Trace conditional branch execution",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Write conditional logic with if/elif/else", {},
                 ["run_tests", "submit"], "python.conditionals.if_else.01.assess"),
    ],
    make_personalization("python.conditionals", "branch selection"),
    ["python.variables.types.01"]
))

python_lessons.append((
    "python.loops.for.01", "python.for_loops", "Python for Loops — Iteration over Sequences", 15,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe for loop iterating over list elements",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("construct", "construct", "code_sandbox", True,
                 "Write for loops over sequences", {},
                 ["run_tests", "submit"], "python.loops.for.01.assess"),
    ],
    make_personalization("python.for_loops", "sequence iteration"),
    ["python.collections.lists.01"]
))

python_lessons.append((
    "python.loops.while.01", "python.while", "Python while Loops — Condition-based Iteration", 15,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe while loop with boolean condition",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("debug", "debug", "execution_stepper", False,
                 "Identify infinite loop from missing state change",
                 {"program": []},
                 ["step_forward", "step_backward"], misconception_ids=["python.loops.infinite_while"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Write while loops with proper termination", {},
                 ["run_tests", "submit"], "python.loops.while.01.assess"),
    ],
    make_personalization("python.while", "loop termination"),
    ["python.conditionals.if_else.01"]
))

python_lessons.append((
    "python.loops.break_continue.01", "python.while", "Python break and continue Statements", 15,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe break exiting loop and continue skipping iteration",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Use break and continue in loops", {},
                 ["run_tests", "submit"], "python.loops.break_continue.01.assess"),
    ],
    make_personalization("python.loop_control", "loop control flow"),
    ["python.loops.for.01"]
))

# Strings
python_lessons.append((
    "python.strings.indexing.01", "python.strings", "Python String Indexing and Slicing", 15,
    [
        activity("discover", "discover", "array_lab", False,
                 "Observe string character access by index",
                 {"algorithm": "traverse", "array": [72, 101, 108, 108, 111]},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Index and slice Python strings", {},
                 ["run_tests", "submit"], "python.strings.indexing.01.assess"),
    ],
    make_personalization("python.strings", "string indexing"),
    ["python.variables.types.01"]
))

python_lessons.append((
    "python.strings.immutable.01", "python.mutable_immutable", "Python String Immutability", 15,
    [
        activity("discover", "discover", "memory_pointer", False,
                 "Observe that strings cannot be modified in place",
                 {"array_size": 5, "element_size": 1, "base_address": 6000, "initial_values": [72, 101, 108, 108, 111]},
                 ["declare_pointer", "dereference_read"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Create new strings instead of modifying", {},
                 ["run_tests", "submit"], "python.strings.immutable.01.assess"),
    ],
    make_personalization("python.mutable_immutable", "string immutability"),
    ["python.strings.indexing.01"]
))

# Exceptions
python_lessons.append((
    "python.exceptions.try_except.01", "python.exceptions", "Python Exception Handling — try/except", 20,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe exception catching with try/except",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("debug", "debug", "execution_stepper", False,
                 "Identify bare except masking errors",
                 {"program": []},
                 ["step_forward", "step_backward"], misconception_ids=["python.exceptions.bare_except"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Handle specific exceptions with try/except", {},
                 ["run_tests", "submit"], "python.exceptions.try_except.01.assess"),
    ],
    make_personalization("python.exceptions", "exception handling"),
    ["python.functions.def.01"]
))

python_lessons.append((
    "python.exceptions.raise.01", "python.exceptions", "Python raise Statement — Custom Exceptions", 15,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe raise propagating exceptions",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Raise custom exceptions with meaningful messages", {},
                 ["run_tests", "submit"], "python.exceptions.raise.01.assess"),
    ],
    make_personalization("python.exceptions", "raising exceptions"),
    ["python.exceptions.try_except.01"]
))

# Classes and OOP
python_lessons.append((
    "python.oop.classes.02", "python.oop.classes", "Python Classes — __init__ and Self", 20,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Trace __init__ initializing instance attributes",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Define classes with __init__ and self", {},
                 ["run_tests", "submit"], "python.oop.classes.02.assess"),
    ],
    make_personalization("python.oop.classes", "class initialization"),
    ["python.functions.def.01"]
))

python_lessons.append((
    "python.oop.inheritance.02", "python.oop.inheritance", "Python Inheritance — super() and MRO", 25,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe method resolution order in inheritance",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("construct", "construct", "code_sandbox", True,
                 "Use super() in inherited classes", {},
                 ["run_tests", "submit"], "python.oop.inheritance.02.assess"),
    ],
    make_personalization("python.oop.inheritance", "MRO and super"),
    ["python.oop.classes.02"]
))

python_lessons.append((
    "python.oop.polymorphism.01", "python.oop.polymorphism", "Python Polymorphism — Duck Typing", 20,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe duck typing — objects used by behavior not type",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Write polymorphic functions using duck typing", {},
                 ["run_tests", "submit"], "python.oop.polymorphism.01.assess"),
    ],
    make_personalization("python.oop.polymorphism", "duck typing"),
    ["python.oop.inheritance.02"]
))

python_lessons.append((
    "python.oop.encapsulation.01", "python.oop.encapsulation", "Python Encapsulation — Name Mangling", 15,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe name mangling with double underscore prefix",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Use name mangling for pseudo-private members", {},
                 ["run_tests", "submit"], "python.oop.encapsulation.01.assess"),
    ],
    make_personalization("python.oop.encapsulation", "name mangling"),
    ["python.oop.classes.02"]
))

# Comprehensions
python_lessons.append((
    "python.comprehensions.list.01", "python.list_comprehensions", "Python List Comprehensions", 15,
    [
        activity("discover", "discover", "array_lab", False,
                 "Observe list comprehension building new list",
                 {"algorithm": "traverse", "array": [1, 2, 3, 4, 5]},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Write list comprehensions with conditions", {},
                 ["run_tests", "submit"], "python.comprehensions.list.01.assess"),
    ],
    make_personalization("python.list_comprehensions", "declarative list building"),
    ["python.collections.lists.01"]
))

python_lessons.append((
    "python.comprehensions.dict.01", "python.dicts", "Python Dictionary Comprehensions", 15,
    [
        activity("discover", "discover", "hash_table_lab", False,
                 "Observe dict comprehension building key-value pairs",
                 {"capacity": 8, "load_factor": 0.75, "collision_strategy": "chaining"},
                 ["put"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Write dictionary comprehensions", {},
                 ["run_tests", "submit"], "python.comprehensions.dict.01.assess"),
    ],
    make_personalization("python.dicts", "dict comprehension"),
    ["python.comprehensions.list.01"]
))

# Iterators and generators
python_lessons.append((
    "python.iterators.01", "python.generators", "Python Iterators — __iter__ and __next__", 20,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Trace iterator protocol step by step",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Implement custom iterator class", {},
                 ["run_tests", "submit"], "python.iterators.01.assess"),
    ],
    make_personalization("python.generators", "iterator protocol"),
    ["python.oop.classes.02"]
))

python_lessons.append((
    "python.generators.yield.01", "python.generators", "Python Generators — yield Statement", 20,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe generator function pausing and resuming",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Write generator functions with yield", {},
                 ["run_tests", "submit"], "python.generators.yield.01.assess"),
    ],
    make_personalization("python.generators", "lazy evaluation"),
    ["python.iterators.01"]
))

# Context managers
python_lessons.append((
    "python.context_managers.01", "python.context_managers", "Python Context Managers — with Statement", 15,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe resource acquisition and release with with",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Use with statement for file handling", {},
                 ["run_tests", "submit"], "python.context_managers.01.assess"),
    ],
    make_personalization("python.context_managers", "resource management"),
    ["python.oop.classes.02"]
))

# File I/O
python_lessons.append((
    "python.file_io.02", "python.context_managers", "Python File Reading and Writing", 20,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe file open, read, write, close sequence",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("construct", "construct", "code_sandbox", True,
                 "Read and write text files", {},
                 ["run_tests", "submit"], "python.file_io.02.assess"),
    ],
    make_personalization("python.context_managers", "file operations"),
    ["python.context_managers.01"]
))

# Decorators
python_lessons.append((
    "python.decorators.01", "python.decorators", "Python Decorators — Function Wrapping", 20,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe decorator wrapping function calls",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Write and apply decorators", {},
                 ["run_tests", "submit"], "python.decorators.01.assess"),
    ],
    make_personalization("python.decorators", "higher-order functions"),
    ["python.functions.def.01"]
))

# List methods
python_lessons.append((
    "python.collections.lists.methods.01", "python.lists", "Python List Methods — append, pop, insert", 15,
    [
        activity("discover", "discover", "array_lab", False,
                 "Observe list modification operations",
                 {"algorithm": "traverse", "array": [1, 2, 3]},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Use list methods to modify collections", {},
                 ["run_tests", "submit"], "python.collections.lists.methods.01.assess"),
    ],
    make_personalization("python.lists", "list mutation"),
    ["python.collections.lists.01"]
))

# Tuple
python_lessons.append((
    "python.collections.tuples.01", "python.lists", "Python Tuples — Immutable Sequences", 15,
    [
        activity("discover", "discover", "array_lab", False,
                 "Observe tuple immutability and unpacking",
                 {"algorithm": "traverse", "array": [1, 2, 3]},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Use tuples for fixed data", {},
                 ["run_tests", "submit"], "python.collections.tuples.01.assess"),
    ],
    make_personalization("python.tuples", "immutable sequences"),
    ["python.variables.types.01"]
))

# Modules and imports
python_lessons.append((
    "python.modules.imports.01", "python.modules", "Python Modules and Import Statements", 15,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Observe module import and namespace access",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Import and use standard library modules", {},
                 ["run_tests", "submit"], "python.modules.imports.01.assess"),
    ],
    make_personalization("python.modules", "module system"),
    ["python.variables.types.01"]
))

# Virtual environments
python_lessons.append((
    "python.virtual_environments.01", "python.virtual_environments", "Python Virtual Environments — venv", 15,
    [
        activity("discover", "discover", "execution_stepper", False,
                 "Understand isolated package environments",
                 {"program": []},
                 ["step_forward", "step_backward"]),
        activity("assess", "construct", "code_sandbox", True,
                 "Create and activate virtual environments", {},
                 ["run_tests", "submit"], "python.virtual_environments.01.assess"),
    ],
    make_personalization("python.virtual_environments", "dependency isolation"),
    ["python.modules.imports.01"]
))

for lesson_id, skill_id, title, minutes, activities, pers, prereqs in python_lessons:
    write_lesson(lesson_id, 1, skill_id, title, minutes, "discovery_lab",
                 activities, personalization_metadata=pers, prerequisites=prereqs)

print(f"Python lessons created: {len(python_lessons)}")
