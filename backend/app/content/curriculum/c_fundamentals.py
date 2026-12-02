"""
Promoted Lesson: C Programming Fundamentals
============================================

Service-company technical foundation. Follows the full content contract.

Provenance: Pattern-relevant for service-company technical aptitude.
Not a claim about any private employer question bank.
"""
from typing import Dict, List, Any

LESSON_ID = "c_fundamentals_01"
VERSION = "1.0.0"
SKILL_ID = "c.fundamentals"
COMPANY_RELEVANCE = ["tcs", "infosys", "wipro", "cognizant", "capgemini", "accenture"]
EST_MINUTES = 20
XP_REWARD = 150

C_FUNDAMENTALS_LESSON: Dict[str, Any] = {
    "lesson_id": LESSON_ID,
    "version": VERSION,
    "module_id": "programming:c_fundamentals",
    "title": "C Programming Fundamentals",
    "description": "Master C basics — variables, data types, operators, control flow, functions, arrays, pointers, and memory.",
    "difficulty": "beginner",
    "est_minutes": EST_MINUTES,
    "xp_reward": XP_REWARD,
    "skills_taught": ["variables_data_types", "operators", "control_flow", "functions", "arrays", "pointers", "memory_management"],
    "srs_concept_tag": SKILL_ID,
    "company_relevance": COMPANY_RELEVANCE,
    "learning_objectives": [
        "Declare variables and use basic data types in C.",
        "Write arithmetic, relational, and logical expressions.",
        "Use if-else and loops for control flow.",
        "Define and call functions with parameters and return values.",
        "Work with 1D and 2D arrays.",
        "Declare and use pointers.",
        "Explain stack vs heap memory.",
    ],
    "prerequisites": [],
    "concept_explanation": {
        "title": "C Programming Basics",
        "text": (
            "C is a procedural, compiled language that gives direct memory access through pointers. "
            "Every C program starts execution at main(). Statements end with semicolons. "
            "Code blocks are enclosed in braces { }. Variables must be declared before use with a type."
        ),
        "key_formula": "type variable_name = value;",
    },
    "worked_example": {
        "title": "Hello World in C",
        "code": "#include <stdio.h>\n\nint main() {\n    int age = 21;\n    printf(\"Age: %d\\n\", age);\n    return 0;\n}",
        "explanation": "#include brings in standard I/O. int main() is the entry point. printf prints formatted output. return 0 ends the program.",
    },
    "interactive_practice": [
        {
            "id": "c_practice_1",
            "type": "mcq",
            "question": "Which format specifier prints an integer in printf?",
            "options": ["%f", "%c", "%d", "%s"],
            "correct_index": 2,
            "explanation": "%d is for integers, %f for floats, %c for characters, %s for strings.",
        },
        {
            "id": "c_practice_2",
            "type": "mcq",
            "question": "What is the entry point of every C program?",
            "options": ["start()", "main()", "begin()", "init()"],
            "correct_index": 1,
            "explanation": "Execution always begins at main() in C.",
        },
    ],
    "misconception_feedback": {
        "array_index": {
            "title": "Common mistake: Array index starts at 1",
            "text": "C arrays are 0-indexed. arr[0] is the first element; arr[n-1] is the last for size n.",
        },
    },
    "assessment": [
        {
            "id": "c_assess_1",
            "type": "mcq",
            "question": "Which operator gives the address of a variable?",
            "options": ["*", "&", "%", "#"],
            "correct_index": 1,
            "explanation": "& is the address-of operator; * is the dereference operator.",
        },
        {
            "id": "c_assess_2",
            "type": "mcq",
            "question": "Which header is required for printf?",
            "options": ["conio.h", "stdio.h", "stdlib.h", "math.h"],
            "correct_index": 1,
            "explanation": "stdio.h declares printf and scanf.",
        },
    ],
    "transfer_task": {
        "title": "Real-world: Temperature converter",
        "problem": (
            "Write a C program that reads a temperature in Celsius and prints it in Fahrenheit. "
            "Formula: F = (C * 9/5) + 32."
        ),
        "code": "#include <stdio.h>\nint main() {\n    float c, f;\n    scanf(\"%f\", &c);\n    f = (c * 9.0 / 5.0) + 32;\n    printf(\"%.2f\\n\", f);\n    return 0;\n}",
    },
    "deterministic_answer_key": {
        "c_practice_1": 2,
        "c_practice_2": 1,
        "c_assess_1": 1,
        "c_assess_2": 1,
    },
    "source_provenance": {
        "source": "pattern-relevant",
        "source_urls": [
            "https://www.geeksforgeeks.org/c-programming-language/",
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
