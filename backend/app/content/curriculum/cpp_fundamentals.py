"""
Promoted Lesson: C++ Programming Fundamentals
=============================================

Service-company technical foundation. Follows the full content contract.

Provenance: Pattern-relevant for service-company technical aptitude.
Not a claim about any private employer question bank.
"""
from typing import Dict, List, Any

LESSON_ID = "cpp_fundamentals_01"
VERSION = "1.0.0"
SKILL_ID = "cpp.fundamentals"
COMPANY_RELEVANCE = ["tcs", "infosys", "wipro", "cognizant", "capgemini", "accenture", "amazon", "microsoft"]
EST_MINUTES = 20
XP_REWARD = 150

CPP_FUNDAMENTALS_LESSON: Dict[str, Any] = {
    "lesson_id": LESSON_ID,
    "version": VERSION,
    "module_id": "programming:cpp_fundamentals",
    "title": "C++ Programming Fundamentals",
    "description": "Master C++ basics — variables, data types, operators, control flow, functions, arrays, pointers, classes, objects, and STL vectors.",
    "difficulty": "beginner",
    "est_minutes": EST_MINUTES,
    "xp_reward": XP_REWARD,
    "skills_taught": ["variables_data_types", "operators", "control_flow", "functions", "arrays", "pointers", "classes_objects", "stl_vector"],
    "srs_concept_tag": SKILL_ID,
    "company_relevance": COMPANY_RELEVANCE,
    "learning_objectives": [
        "Declare variables and use basic data types in C++.",
        "Write arithmetic, relational, and logical expressions.",
        "Use if-else and loops for control flow.",
        "Define and call functions with parameters and return values.",
        "Work with arrays and vectors.",
        "Declare and use pointers and references.",
        "Define classes and create objects.",
    ],
    "prerequisites": [],
    "concept_explanation": {
        "title": "C++ Programming Basics",
        "text": (
            "C++ is a multi-paradigm language supporting procedural and object-oriented programming. "
            "It extends C with classes, objects, references, and the Standard Template Library (STL). "
            "cout/cin handle I/O via iostream. The std namespace groups standard library names."
        ),
        "key_formula": "type variable_name = value;",
    },
    "worked_example": {
        "title": "Hello World in C++",
        "code": "#include <iostream>\nusing namespace std;\n\nint main() {\n    int age = 21;\n    cout << \"Age: \" << age << endl;\n    return 0;\n}",
        "explanation": "#include <iostream> brings in I/O. cout prints output. endl inserts a newline. return 0 ends the program.",
    },
    "interactive_practice": [
        {
            "id": "cpp_practice_1",
            "type": "mcq",
            "question": "Which keyword defines a class in C++?",
            "options": ["struct", "class", "object", "interface"],
            "correct_index": 1,
            "explanation": "class is the keyword to define a class in C++.",
        },
        {
            "id": "cpp_practice_2",
            "type": "mcq",
            "question": "Which header provides cin/cout?",
            "options": ["cstdio", "iostream", "cstdlib", "cmath"],
            "correct_index": 1,
            "explanation": "iostream declares cin and cout.",
        },
    ],
    "misconception_feedback": {
        "reference_vs_pointer": {
            "title": "Common mistake: References vs pointers",
            "text": "A reference is an alias that cannot be rebound; a pointer holds an address and can be reassigned.",
        },
    },
    "assessment": [
        {
            "id": "cpp_assess_1",
            "type": "mcq",
            "question": "Which operator accesses a member through a pointer?",
            "options": [".", "->", "::", ".*"],
            "correct_index": 1,
            "explanation": "-> accesses a member through a pointer; . accesses through an object.",
        },
        {
            "id": "cpp_assess_2",
            "type": "mcq",
            "question": "Which container is a dynamic array in STL?",
            "options": ["list", "vector", "set", "map"],
            "correct_index": 1,
            "explanation": "vector is the STL dynamic array.",
        },
    ],
    "transfer_task": {
        "title": "Real-world: Vector sum",
        "problem": (
            "Write a C++ program that reads N integers into a vector and prints their sum."
        ),
        "code": "#include <iostream>\n#include <vector>\nusing namespace std;\n\nint main() {\n    int n;\n    cin >> n;\n    vector<int> v(n);\n    int sum = 0;\n    for (int i = 0; i < n; i++) { cin >> v[i]; sum += v[i]; }\n    cout << sum << endl;\n    return 0;\n}",
    },
    "deterministic_answer_key": {
        "cpp_practice_1": 1,
        "cpp_practice_2": 1,
        "cpp_assess_1": 1,
        "cpp_assess_2": 1,
    },
    "source_provenance": {
        "source": "pattern-relevant",
        "source_urls": [
            "https://www.geeksforgeeks.org/c-plus-plus/",
        ],
        "note": (
            "This preparation path targets commonly reported patterns and role expectations. "
            "It is not a claim about a private employer question bank."
        ),
    },
    "review_state": "human_reviewed",
    "accessibility_metadata": {
        "color_blind_safe": True,
        "screen_reader_friendly": True,
        "font_scale_support": True,
    },
    "spaced_repetition_metadata": {
        "initial_interval_days": 2,
        "ease_factor": 2.5,
        "retention_target": 0.85,
    },
}
