"""
Promoted Lesson: Pseudocode Fundamentals
=========================================

Service-company technical foundation. Follows the full content contract.

Provenance: Pattern-relevant for service-company technical aptitude.
Not a claim about any private employer question bank.
"""
from typing import Dict, List, Any

LESSON_ID = "pseudocode_fundamentals_01"
VERSION = "1.0.0"
SKILL_ID = "pseudocode.fundamentals"
COMPANY_RELEVANCE = ["tcs", "infosys", "wipro", "cognizant", "capgemini", "accenture"]
EST_MINUTES = 15
XP_REWARD = 120

PSEUDOCODE_FUNDAMENTALS_LESSON: Dict[str, Any] = {
    "lesson_id": LESSON_ID,
    "version": VERSION,
    "module_id": "programming:pseudocode_fundamentals",
    "title": "Pseudocode Fundamentals",
    "description": "Learn to write language-independent pseudocode — variables, input/output, assignment, conditionals, loops, functions, and arrays.",
    "difficulty": "beginner",
    "est_minutes": EST_MINUTES,
    "xp_reward": XP_REWARD,
    "skills_taught": ["variables_assignment", "input_output", "conditionals", "loops", "functions", "arrays", "algorithm_design"],
    "srs_concept_tag": SKILL_ID,
    "company_relevance": COMPANY_RELEVANCE,
    "learning_objectives": [
        "Write variable declarations and assignments in pseudocode.",
        "Use INPUT and OUTPUT statements.",
        "Write IF-THEN-ELSE conditionals.",
        "Write FOR and WHILE loops.",
        "Define and call functions/procedures.",
        "Work with arrays in pseudocode.",
        "Translate a problem statement into pseudocode.",
    ],
    "prerequisites": [],
    "concept_explanation": {
        "title": "What is Pseudocode?",
        "text": (
            "Pseudocode is a language-independent way to describe an algorithm. "
            "It uses plain-English statements mixed with programming-like structure. "
            "It has no strict syntax rules — clarity matters most. "
            "It bridges the gap between problem statement and actual code."
        ),
        "key_formula": "INPUT → PROCESS → OUTPUT",
    },
    "worked_example": {
        "title": "Find the larger of two numbers",
        "code": "INPUT a, b\nIF a > b THEN\n    OUTPUT \"a is larger\"\nELSE\n    OUTPUT \"b is larger\"\nEND IF",
        "explanation": "Reads two values, compares them with IF-THEN-ELSE, and prints the result.",
    },
    "interactive_practice": [
        {
            "id": "pseudo_practice_1",
            "type": "mcq",
            "question": "Which keyword reads input in pseudocode?",
            "options": ["PRINT", "OUTPUT", "INPUT", "READ"],
            "correct_index": 2,
            "explanation": "INPUT reads values from the user.",
        },
        {
            "id": "pseudo_practice_2",
            "type": "mcq",
            "question": "Which keyword writes output in pseudocode?",
            "options": ["INPUT", "GET", "OUTPUT", "SHOW"],
            "correct_index": 2,
            "explanation": "OUTPUT displays results to the user.",
        },
    ],
    "misconception_feedback": {
        "syntax_rigid": {
            "title": "Common mistake: Pseudocode has strict syntax",
            "text": "Pseudocode is not a real programming language. It has no compiler — focus on clear logic, not exact syntax.",
        },
    },
    "assessment": [
        {
            "id": "pseudo_assess_1",
            "type": "mcq",
            "question": "Which loop repeats while a condition is true?",
            "options": ["FOR", "WHILE", "REPEAT-UNTIL", "DO-WHILE"],
            "correct_index": 1,
            "explanation": "WHILE repeats as long as the condition remains true.",
        },
        {
            "id": "pseudo_assess_2",
            "type": "mcq",
            "question": "Which statement makes a decision in pseudocode?",
            "options": ["LOOP", "IF-THEN-ELSE", "FUNCTION", "ARRAY"],
            "correct_index": 1,
            "explanation": "IF-THEN-ELSE chooses between two paths based on a condition.",
        },
    ],
    "transfer_task": {
        "title": "Real-world: Grade calculator",
        "problem": (
            "Write pseudocode that reads a student's score (0-100) and prints their grade: "
            "A for 90+, B for 80-89, C for 70-79, D for 60-69, F otherwise."
        ),
        "code": "INPUT score\nIF score >= 90 THEN\n    OUTPUT \"Grade: A\"\nELSE IF score >= 80 THEN\n    OUTPUT \"Grade: B\"\nELSE IF score >= 70 THEN\n    OUTPUT \"Grade: C\"\nELSE IF score >= 60 THEN\n    OUTPUT \"Grade: D\"\nELSE\n    OUTPUT \"Grade: F\"\nEND IF",
    },
    "deterministic_answer_key": {
        "pseudo_practice_1": 2,
        "pseudo_practice_2": 2,
        "pseudo_assess_1": 1,
        "pseudo_assess_2": 1,
    },
    "source_provenance": {
        "source": "pattern-relevant",
        "source_urls": [
            "https://www.geeksforgeeks.org/pseudocode/",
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
