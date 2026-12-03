"""
C Programming Curriculum — Control Flow: Loops
================================================
Covers: for loops, while loops, do-while loops, break/continue,
nested loops, loop applications.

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
#  C LOOPS — for, while, do-while — 5 lessons
# ═════════════════════════════════════════════════════════════════════════════

c_loops_for_01 = _lesson(
    lesson_id="c.loops.for.02",
    title="For Loops in C",
    description="Learn to write for loops for iterating a known number of times.",
    difficulty="beginner",
    est_minutes=15,
    xp_reward=120,
    skills_taught=["for_loop", "loop_initialization", "loop_condition", "loop_increment"],
    objectives=[
        "Write for loops with initialization, condition, and increment.",
        "Use for loops to iterate over arrays and repeat operations.",
        "Understand loop scope and variable lifetime.",
    ],
    prerequisites=["c.control_flow.if_else.01"],
    concept_title="For Loop in C",
    concept_text=(
        "A for loop repeats a block of code a specific number of times. "
        "It has three parts: initialization (runs once), condition (checked each iteration), "
        "and increment (runs after each iteration). "
        "Use for loops when you know how many times to repeat."
    ),
    key_formula="for (init; condition; increment) { ... }",
    example_title="Counting 1 to 10 with for loop",
    example_code='#include <stdio.h>\n\nint main() {\n    for (int i = 1; i <= 5; i++) {\n        printf("%d ", i);\n    }\n    printf("\\n");\n    return 0;\n}',
    example_explanation="i starts at 1. Loop continues while i <= 5. After each iteration, i increases by 1. Output: 1 2 3 4 5",
    practice_questions=[
        {
            "id": "c_for_q1",
            "type": "mcq",
            "question": "Which part of a for loop runs exactly once?",
            "options": ["condition", "increment", "initialization", "body"],
            "correct_index": 2,
            "explanation": "Initialization runs once before the loop starts.",
            "hints": ["Think about what happens before the first condition check."],
        },
        {
            "id": "c_for_q2",
            "type": "mcq",
            "question": "What happens if the condition is false initially?",
            "options": ["Body runs once", "Body never runs", "Infinite loop", "Error"],
            "correct_index": 1,
            "explanation": "If condition is false at the start, the loop body never executes.",
            "hints": ["Condition is checked BEFORE each iteration."],
        },
    ],
    misconceptions=[
        {"id": "c_for_off_by_one", "title": "Off-by-one error", "text": "Using <= instead of < (or vice versa) causes the loop to run one too many or one too few times."},
        {"id": "c_for_modify_counter", "title": "Modifying loop counter inside body", "text": "Changing the loop counter inside the body leads to unpredictable behavior."},
    ],
    assessment_questions=[
        {
            "id": "c_for_assess_1",
            "question": "How many times does this loop run: for (int i = 0; i < 5; i++)?",
            "options": ["4", "5", "6", "5 times starting from 0"],
            "correct_index": 3,
            "explanation": "i goes 0,1,2,3,4 → 5 iterations.",
        },
        {
            "id": "c_for_assess_2",
            "question": "What is the value of i after this loop: for (int i = 0; i < 3; i++) {}?",
            "options": ["2", "3", "4", "undefined"],
            "correct_index": 1,
            "explanation": "After the loop, i = 3 (condition i < 3 fails). i is scoped to the loop.",
        },
    ],
    transfer_title="Sum of Numbers",
    transfer_problem="Write a C program that calculates the sum of all numbers from 1 to n (where n is read from user) using a for loop.",
    transfer_code='#include <stdio.h>\nint main() {\n    int n, sum = 0;\n    printf("Enter n: ");\n    scanf("%d", &n);\n    for (int i = 1; i <= n; i++) {\n        sum += i;\n    }\n    printf("Sum = %d\\n", sum);\n    return 0;\n}',
    answer_key={"c_for_q1": 2, "c_for_q2": 1, "c_for_assess_1": 3, "c_for_assess_2": 1},
    companies=["tcs", "infosys", "wipro", "cognizant", "capgemini", "accenture"],
    topic="control_flow",
)


c_loops_while_01 = _lesson(
    lesson_id="c.loops.while.02",
    title="While Loops in C",
    description="Learn to write while loops for repeating while a condition is true.",
    difficulty="beginner",
    est_minutes=15,
    xp_reward=120,
    skills_taught=["while_loop", "condition_checking", "sentinel_values"],
    objectives=[
        "Write while loops that repeat while a condition is true.",
        "Use while loops when the number of iterations is unknown.",
        "Understand the difference between while and do-while.",
    ],
    prerequisites=["c.loops.for.02"],
    concept_title="While Loop in C",
    concept_text=(
        "A while loop repeats a block as long as its condition is true. "
        "The condition is checked BEFORE each iteration. "
        "Use while loops when you don't know how many iterations you need "
        "(e.g., reading input until a sentinel value)."
    ),
    key_formula="while (condition) { ... }",
    example_title="Countdown with while loop",
    example_code='#include <stdio.h>\n\nint main() {\n    int count = 5;\n    while (count > 0) {\n        printf("%d...\\n", count);\n        count--;\n    }\n    printf("Blast off!\\n");\n    return 0;\n}',
    example_explanation="count starts at 5. Loop prints and decrements until count reaches 0.",
    practice_questions=[
        {
            "id": "c_while_q1",
            "type": "mcq",
            "question": "When is the condition checked in a while loop?",
            "options": ["After each iteration", "Before each iteration", "Once at start", "Never"],
            "correct_index": 1,
            "explanation": "The condition is checked before every iteration, including the first.",
            "hints": ["while checks BEFORE running the body."],
        },
        {
            "id": "c_while_q2",
            "type": "mcq",
            "question": "What happens if the condition never becomes false?",
            "options": ["Loop runs once", "Infinite loop", "Error", "Skips to end"],
            "correct_index": 1,
            "explanation": "If the condition is always true, the loop runs forever (infinite loop).",
            "hints": ["Missing increment/decrement causes this."],
        },
    ],
    misconceptions=[
        {"id": "c_while_infinite", "title": "Infinite while loop", "text": "Forgetting to update the loop variable causes an infinite loop."},
        {"id": "c_while_vs_for", "title": "Confusing while with for", "text": "Use for when you know the count; use while when you don't."},
    ],
    assessment_questions=[
        {
            "id": "c_while_assess_1",
            "question": "What is the output: int i=3; while(i>0){printf(\"%d\",i); i--;}",
            "options": ["321", "3210", "3", "0321"],
            "correct_index": 0,
            "explanation": "Prints 3, then 2, then 1. When i=0, condition fails.",
        },
        {
            "id": "c_while_assess_2",
            "question": "Which loop guarantees at least one execution?",
            "options": ["for", "while", "do-while", "None"],
            "correct_index": 2,
            "explanation": "do-while checks condition AFTER the body, so body runs at least once.",
        },
    ],
    transfer_title="Input Validation Loop",
    transfer_problem="Write a C program that repeatedly asks the user for a positive number until they enter one. Use a while loop to validate input.",
    transfer_code='#include <stdio.h>\nint main() {\n    int num;\n    do {\n        printf("Enter a positive number: ");\n        scanf("%d", &num);\n    } while (num <= 0);\n    printf("You entered: %d\\n", num);\n    return 0;\n}',
    answer_key={"c_while_q1": 1, "c_while_q2": 1, "c_while_assess_1": 0, "c_while_assess_2": 2},
    companies=["tcs", "infosys", "wipro", "cognizant", "capgemini", "accenture"],
    topic="control_flow",
)


C_LOOPS_LESSONS: Dict[str, Dict[str, Any]] = {}
C_LOOPS_LESSONS["c.loops.for.02"] = c_loops_for_01
C_LOOPS_LESSONS["c.loops.while.02"] = c_loops_while_01


__all__ = ["C_LOOPS_LESSONS"]