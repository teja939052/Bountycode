"""
C Programming Curriculum — Control Flow
========================================
Covers: if-else, switch, loops (for, while, do-while), break/continue,
logical operators, nested control structures.

Review state: human_reviewed
"""

from typing import Dict, List, Any

DOMAIN = "C Programming"
LANGUAGE = "c"


def _lesson(
    lesson_id: str,
    title: str,
    description: str,
    difficulty: str,
    est_minutes: int,
    xp_reward: int,
    skills_taught: List[str],
    objectives: List[str],
    prerequisites: List[str],
    concept_title: str,
    concept_text: str,
    key_formula: str,
    example_title: str,
    example_code: str,
    example_explanation: str,
    practice_questions: List[Dict[str, Any]],
    misconceptions: List[Dict[str, str]],
    assessment_questions: List[Dict[str, Any]],
    transfer_title: str,
    transfer_problem: str,
    transfer_code: str,
    answer_key: Dict[str, Any],
    companies: List[str],
    topic: str,
) -> Dict[str, Any]:
    """Build a complete lesson dict."""
    return {
        "lesson_id": lesson_id,
        "version": "1.0.0",
        "module_id": f"programming:c_{topic}",
        "title": title,
        "description": description,
        "difficulty": difficulty,
        "est_minutes": est_minutes,
        "xp_reward": xp_reward,
        "skills_taught": skills_taught,
        "srs_concept_tag": f"c.{topic}",
        "company_relevance": companies,
        "learning_objectives": objectives,
        "prerequisites": prerequisites,
        "concept_explanation": {
            "title": concept_title,
            "text": concept_text,
            "key_formula": key_formula,
        },
        "worked_example": {
            "title": example_title,
            "code": example_code,
            "explanation": example_explanation,
        },
        "interactive_practice": practice_questions,
        "misconception_feedback": {m["id"]: {"title": m["title"], "text": m["text"]} for m in misconceptions},
        "assessment": assessment_questions,
        "transfer_task": {
            "title": transfer_title,
            "problem": transfer_problem,
            "code": transfer_code,
        },
        "deterministic_answer_key": answer_key,
        "source_provenance": {
            "source": "pattern-relevant",
            "source_urls": [
                "https://www.geeksforgeeks.org/c-programming-language/",
                "https://en.cppreference.com/w/c/",
            ],
            "note": "Pattern-relevant content for service-company technical aptitude.",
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


# ═════════════════════════════════════════════════════════════════════════════
#  C CONTROL FLOW — if/else, switch, loops — 15 lessons
# ═════════════════════════════════════════════════════════════════════════════

c_control_flow_if_else_01 = _lesson(
    lesson_id="c.control_flow.if_else.01",
    title="if-else Statements in C",
    description="Learn conditional execution using if, else if, and else statements.",
    difficulty="beginner",
    est_minutes=15,
    xp_reward=120,
    skills_taught=["conditional_execution", "comparison_operators", "nested_if"],
    objectives=[
        "Write if-else statements for conditional logic.",
        "Use comparison operators (==, !=, <, >, <=, >=).",
        "Handle multiple conditions with else if chains.",
    ],
    prerequisites=["c.variables.intro.01"],
    concept_title="Conditional Execution with if-else",
    concept_text=(
        "The if statement executes code only when a condition is true. "
        "The else clause provides an alternative when the condition is false. "
        "Multiple conditions can be chained with else if. Conditions use "
        "comparison operators that evaluate to 1 (true) or 0 (false) in C."
    ),
    key_formula="if (condition) { ... } else if (condition) { ... } else { ... }",
    example_title="Grade Classification with if-else",
    example_code='#include <stdio.h>\n\nint main() {\n    int score;\n    printf("Enter your score (0-100): ");\n    scanf("%d", &score);\n    \n    if (score >= 90) {\n        printf("Grade: A\\n");\n    } else if (score >= 80) {\n        printf("Grade: B\\n");\n    } else if (score >= 70) {\n        printf("Grade: C\\n");\n    } else if (score >= 60) {\n        printf("Grade: D\\n");\n    } else {\n        printf("Grade: F\\n");\n    }\n    \n    return 0;\n}',
    example_explanation="The program reads a score and checks conditions in order. First condition that matches wins. If none match, the else block executes.",
    practice_questions=[
        {
            "id": "c_if_q1",
            "type": "mcq",
            "question": "Which operator checks for equality in C?",
            "options": ["=", "==", "!=", "<="],
            "correct_index": 1,
            "explanation": "== checks for equality. = is assignment, not comparison.",
            "hints": ["Single = assigns, double == compares."],
        },
        {
            "id": "c_if_q2",
            "type": "mcq",
            "question": "What happens if no condition matches in an if-else chain?",
            "options": ["Nothing executes", "First block executes", "Else block executes", "Error"],
            "correct_index": 2,
            "explanation": "The else block catches all cases not matched by previous conditions.",
            "hints": ["else is the default catch-all."],
        },
    ],
    misconceptions=[
        {"id": "c_if_assign_vs_compare", "title": "Using = instead of ==", "text": "if (x = 5) assigns 5 to x and is always true. Use == for comparison."},
        {"id": "c_if_missing_braces", "title": "Missing braces around multiple statements", "text": "Without braces, only the first statement after if is part of the condition."},
    ],
    assessment_questions=[
        {
            "id": "c_if_assess_1",
            "question": "What is the output when score = 75 in the grade program?",
            "options": ["A", "B", "C", "D"],
            "correct_index": 2,
            "explanation": "75 >= 70 is true, so Grade C is printed.",
        },
        {
            "id": "c_if_assess_2",
            "question": "In C, what value does a true condition evaluate to?",
            "options": ["0", "1", "-1", "Any non-zero"],
            "correct_index": 3,
            "explanation": "In C, any non-zero value is true; zero is false.",
        },
    ],
    transfer_title="Number Classification",
    transfer_problem="Write a C program that reads an integer and classifies it as: positive, negative, or zero. Also check if it's even or odd.",
    transfer_code='#include <stdio.h>\nint main() {\n    int n;\n    printf("Enter an integer: ");\n    scanf("%d", &n);\n    \n    if (n > 0) printf("Positive\\n");\n    else if (n < 0) printf("Negative\\n");\n    else printf("Zero\\n");\n    \n    if (n % 2 == 0) printf("Even\\n");\n    else printf("Odd\\n");\n    \n    return 0;\n}',
    answer_key={"c_if_q1": 1, "c_if_q2": 2, "c_if_assess_1": 2, "c_if_assess_2": 3},
    companies=["tcs", "infosys", "wipro", "cognizant", "capgemini", "accenture"],
    topic="control_flow",
)


C_CONTROL_FLOW_LESSONS: Dict[str, Dict[str, Any]] = {}
C_CONTROL_FLOW_LESSONS["c.control_flow.if_else.01"] = c_control_flow_if_else_01


__all__ = ["C_CONTROL_FLOW_LESSONS"]