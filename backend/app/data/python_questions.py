"""Python programming language question bank."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

PYTHON_QUESTIONS: List[Dict[str, Any]] = [
    # ════════════════════════════════════════════════════════════════════════════
    # PYTHON VARIABLES AND ASSIGNMENT
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "python.obj.variables.01",
        "domain": "python",
        "skill_id": "python.variables",
        "objective_id": "python.variables.obj.reference",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "easy",
        "question": "In Python, what does x = 5 do?",
        "options": ["Declares x as an integer variable", "Binds name x to the object 5", "Allocates memory for x", "Creates a constant x"],
        "correct_index": 1,
        "answer": "Binds name x to the object 5",
        "explanation": "Python variables are names bound to objects, not boxes that hold values. x = 5 binds the name x to the integer object 5.",
        "hints": [
            "Python variables are names, not containers.",
            "The name refers to an object in memory.",
        ],
        "misconception_signals": ["ct.variable_permanent_first_value"],
        "trust_status": "draft",
        "source_bank": "python_questions",
        "purpose": "diagnostic",
    },
    {
        "id": "python.obj.variables.02",
        "domain": "python",
        "skill_id": "python.variables",
        "objective_id": "python.variables.obj.reassignment",
        "type": "output_prediction",
        "format": "output_prediction",
        "difficulty": "easy",
        "question": "What prints?\nx = 5\nx = 10\nprint(x)",
        "answer": "10",
        "explanation": "Rebinding x to 10 replaces the previous binding. x now refers to 10.",
        "hints": [
            "The last assignment wins.",
            "x no longer refers to 5 after x = 10.",
        ],
        "misconception_signals": ["ct.variable_permanent_first_value"],
        "trust_status": "draft",
        "source_bank": "python_questions",
        "purpose": "diagnostic",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # PYTHON MUTABILITY AND ALIASING
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "python.obj.mutable_immutable.01",
        "domain": "python",
        "skill_id": "python.mutable_immutable",
        "objective_id": "python.mutable_immutable.obj.alias",
        "type": "output_prediction",
        "format": "output_prediction",
        "difficulty": "medium",
        "question": "What prints?\na = [1, 2, 3]\nb = a\nb.append(4)\nprint(a)",
        "answer": "[1, 2, 3, 4]",
        "explanation": "a and b refer to the same list object. Appending through b mutates the shared object, so a sees the change too.",
        "hints": [
            "a and b are two names for one list object.",
            "Mutating through one name affects the other.",
        ],
        "misconception_signals": ["ct.variable_permanent_first_value"],
        "trust_status": "draft",
        "source_bank": "python_questions",
        "purpose": "diagnostic",
    },
    {
        "id": "python.obj.mutable_immutable.02",
        "domain": "python",
        "skill_id": "python.mutable_immutable",
        "objective_id": "python.mutable_immutable.obj.copy",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "How do you create an independent copy of a list?",
        "options": ["b = a", "b = a.copy()", "b = list(a)", "Both b and c"],
        "correct_index": 3,
        "answer": "Both b and c",
        "explanation": "b = a.copy() and b = list(a) both create shallow copies — new list objects with the same elements.",
        "hints": [
            "b = a just creates another name for the same list.",
            "copy() or list() creates a new list object.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "python_questions",
        "purpose": "diagnostic",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # PYTHON OBJECT REFERENCES
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "python.obj.object_references.01",
        "domain": "python",
        "skill_id": "python.object_references",
        "objective_id": "python.object_references.obj.reference",
        "type": "output_prediction",
        "format": "output_prediction",
        "difficulty": "medium",
        "question": "What prints?\na = [1, 2]\nb = a\na is b",
        "answer": "True",
        "explanation": "a and b are two names bound to the same list object, so a is b is True (identity).",
        "hints": [
            "is checks identity (same object), not equality.",
            "a and b refer to the same list object.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "python_questions",
        "purpose": "diagnostic",
    },
    {
        "id": "python.obj.object_references.02",
        "domain": "python",
        "skill_id": "python.object_references",
        "objective_id": "python.object_references.obj.mutation",
        "type": "output_prediction",
        "format": "output_prediction",
        "difficulty": "medium",
        "question": "What prints?\na = [1, 2]\nb = [1, 2]\na == b",
        "answer": "True",
        "explanation": "== checks value equality. Two different list objects with the same contents are equal.",
        "hints": [
            "== checks values, not object identity.",
            "Both lists have the same elements [1, 2].",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "python_questions",
        "purpose": "diagnostic",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # PYTHON FUNCTIONS AND SCOPE
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "python.obj.functions.01",
        "domain": "python",
        "skill_id": "python.functions",
        "objective_id": "python.functions.obj.return",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "What does a function without return return?",
        "options": ["0", "None", "Empty string", "Error"],
        "correct_index": 1,
        "answer": "None",
        "explanation": "Python functions always return a value. Without an explicit return, they return None.",
        "hints": [
            "Every Python function returns something.",
            "The default return value is None.",
        ],
        "misconception_signals": ["ct.ignore_returned_value"],
        "trust_status": "draft",
        "source_bank": "python_questions",
        "purpose": "diagnostic",
    },
    {
        "id": "python.obj.functions.02",
        "domain": "python",
        "skill_id": "python.functions",
        "objective_id": "python.functions.obj.default_args",
        "type": "bug_identification",
        "format": "bug_identification",
        "difficulty": "hard",
        "question": "Find the bug:\ndef append_item(item, items=[]):\n    items.append(item)\n    return items\nprint(append_item(1))\nprint(append_item(2))\nWhat is wrong and what does it print?",
        "answer": "Bug: mutable default argument [1] is shared across calls. Prints [1] then [1, 2].",
        "explanation": "Default arguments are evaluated once at function definition time, not each call. The same list object is reused, so items keeps growing.",
        "hints": [
            "When is the default argument created?",
            "Does the same list persist between calls?",
        ],
        "misconception_signals": ["ct.reset_accumulator_inside_loop"],
        "trust_status": "draft",
        "source_bank": "python_questions",
        "purpose": "diagnostic",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # PYTHON DECORATORS
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "python.obj.decorators.01",
        "domain": "python",
        "skill_id": "python.decorators",
        "objective_id": "python.decorators.obj.apply",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "What does @decorator do?",
        "options": ["Calls decorator(func) and replaces func with the result", "Runs decorator before func", "Copies func", "Deletes func"],
        "correct_index": 0,
        "answer": "Calls decorator(func) and replaces func with the result",
        "explanation": "@decorator above a function is syntactic sugar for func = decorator(func).",
        "hints": [
            "A decorator is a function that takes a function and returns a function.",
            "The @ symbol applies the decorator to the function below it.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "python_questions",
        "purpose": "diagnostic",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # PYTHON GENERATORS
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "python.obj.generators.01",
        "domain": "python",
        "skill_id": "python.generators",
        "objective_id": "python.generators.obj.yield",
        "type": "output_prediction",
        "format": "output_prediction",
        "difficulty": "medium",
        "question": "What prints?\ndef gen():\n    yield 1\n    yield 2\nfor x in gen():\n    print(x)",
        "answer": "1\n2",
        "explanation": "yield produces values one at a time. The for loop iterates: first 1, then 2.",
        "hints": [
            "yield produces one value per call.",
            "The function resumes after each yield.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "python_questions",
        "purpose": "diagnostic",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # PYTHON EXCEPTIONS
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "python.obj.exceptions.01",
        "domain": "python",
        "skill_id": "python.debugging",
        "objective_id": "python.debugging.obj.catch",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "easy",
        "question": "Which clause handles exceptions in Python?",
        "options": ["try", "except", "catch", "finally"],
        "correct_index": 1,
        "answer": "except",
        "explanation": "except catches exceptions raised in the try block. catch is not a Python keyword.",
        "hints": [
            "try contains code that might raise.",
            "except handles the exception.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "python_questions",
        "purpose": "diagnostic",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # PYTHON CONTEXT MANAGERS
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "python.obj.context_managers.01",
        "domain": "python",
        "skill_id": "python.context_managers",
        "objective_id": "python.context_managers.obj.with",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "easy",
        "question": "What does with open('f.txt') as f: do?",
        "options": ["Opens f.txt and closes it automatically", "Opens f.txt and never closes it", "Creates f.txt", "Deletes f.txt"],
        "correct_index": 0,
        "answer": "Opens f.txt and closes it automatically",
        "explanation": "The with statement ensures the file is closed when the block exits, even if an exception occurs.",
        "hints": [
            "with guarantees cleanup (file closing).",
            "The file is closed when the with block ends.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "python_questions",
        "purpose": "diagnostic",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # RETEST QUESTIONS
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "python.retest.mutable_immutable.01",
        "domain": "python",
        "skill_id": "python.mutable_immutable",
        "objective_id": "python.mutable_immutable.obj.alias",
        "type": "output_prediction",
        "format": "output_prediction",
        "difficulty": "medium",
        "question": "What prints?\na = [1, 2]\nb = a.copy()\nb.append(3)\nprint(a)",
        "answer": "[1, 2]",
        "explanation": "a.copy() creates a new list object. Appending to b doesn't affect a.",
        "hints": [
            "a and b are now different list objects.",
            "Changes to b don't affect a.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "python_questions",
        "purpose": "retest",
    },
    {
        "id": "python.retest.object_references.01",
        "domain": "python",
        "skill_id": "python.object_references",
        "objective_id": "python.object_references.obj.reference",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "x = [1, 2]; y = x; y.append(3); Is x == y?",
        "options": ["True", "False"],
        "correct_index": 0,
        "answer": "True",
        "explanation": "x and y refer to the same list object. Appending through y mutates the shared object, so x sees the change too.",
        "hints": [
            "x and y are two names for one list.",
            "Mutating through y changes the shared object.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "python_questions",
        "purpose": "retest",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # TRANSFER QUESTIONS
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "python.transfer.decorators.01",
        "domain": "python",
        "skill_id": "python.decorators",
        "objective_id": "python.decorators.obj.apply",
        "type": "short_answer",
        "format": "short_answer",
        "difficulty": "hard",
        "question": "Write a decorator that prints the function name before calling it.",
        "answer": "def log_name(func):\n    def wrapper(*args, **kwargs):\n        print(func.__name__)\n        return func(*args, **kwargs)\n    return wrapper",
        "explanation": "The decorator wraps the function, prints its name, then calls the original function.",
        "hints": [
            "A decorator takes a function and returns a new function.",
            "Use func.__name__ to get the function's name.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "python_questions",
        "purpose": "transfer",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # RETENTION QUESTIONS
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "python.retention.variables.01",
        "domain": "python",
        "skill_id": "python.variables",
        "objective_id": "python.variables.obj.reference",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "easy",
        "question": "Python variables are:",
        "options": ["Boxes that hold values", "Names bound to objects", "Constants", "Pointers to memory addresses"],
        "correct_index": 1,
        "answer": "Names bound to objects",
        "explanation": "Python variables are names that refer to objects in memory.",
        "hints": [
            "Names refer to objects.",
            "Variables don't contain values directly.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "python_questions",
        "purpose": "retention",
    },
]

PYTHON_QUESTION_BY_ID: Dict[str, Dict[str, Any]] = {q["id"]: q for q in PYTHON_QUESTIONS}


def get_python_questions(skill_id: Optional[str] = None, limit: Optional[int] = None, purpose: Optional[str] = None) -> List[Dict[str, Any]]:
    result = PYTHON_QUESTIONS
    if skill_id:
        result = [q for q in result if q.get("skill_id") == skill_id]
    if purpose:
        result = [q for q in result if q.get("purpose", "diagnostic") == purpose]
    if limit:
        result = result[:limit]
    return result


def get_python_question(question_id: str) -> Optional[Dict[str, Any]]:
    return PYTHON_QUESTION_BY_ID.get(question_id)


def get_python_questions_by_objective(objective_id: str, purpose: Optional[str] = None) -> List[Dict[str, Any]]:
    result = [q for q in PYTHON_QUESTIONS if q.get("objective_id") == objective_id]
    if purpose:
        result = [q for q in result if q.get("purpose", "diagnostic") == purpose]
    return result


__all__ = [
    "PYTHON_QUESTIONS",
    "PYTHON_QUESTION_BY_ID",
    "get_python_questions",
    "get_python_question",
    "get_python_questions_by_objective",
]
