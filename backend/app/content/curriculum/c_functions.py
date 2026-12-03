"""
C Programming Curriculum — Functions
======================================
Covers: function declaration, definition, call, parameters (value/pointer),
return values, recursion, scope, storage classes.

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
#  C FUNCTIONS — declaration, call, parameters — 5 lessons
# ═════════════════════════════════════════════════════════════════════════════

c_functions_intro_01 = _lesson(
    lesson_id="c.functions.intro.02",
    title="Functions in C — Introduction",
    description="Learn to declare, define, and call functions with parameters and return values.",
    difficulty="beginner",
    est_minutes=15,
    xp_reward=120,
    skills_taught=["function_declaration", "function_call", "parameters", "return_value"],
    objectives=[
        "Declare and define functions in C.",
        "Call functions with arguments.",
        "Return values from functions.",
    ],
    prerequisites=["c.control_flow.if_else.01"],
    concept_title="Functions in C",
    concept_text=(
        "A function is a block of code that performs a specific task and can be reused. "
        "Functions take parameters (inputs), perform operations, and may return a value. "
        "Every C program must have a main() function where execution begins."
    ),
    key_formula="return_type function_name(parameters) { ... }",
    example_title="Simple Function: Add Two Numbers",
    example_code='#include <stdio.h>\n\nint add(int a, int b) {\n    return a + b;\n}\n\nint main() {\n    int result = add(5, 3);\n    printf("5 + 3 = %d\\n", result);\n    return 0;\n}',
    example_explanation="add() takes two int parameters, returns their sum. main() calls add(5,3) and prints the result (8).",
    practice_questions=[
        {
            "id": "c_func_q1",
            "type": "mcq",
            "question": "Which keyword is used to return a value from a function?",
            "options": ["return", "give", "yield", "output"],
            "correct_index": 0,
            "explanation": "return sends a value back to the caller.",
            "hints": ["The keyword starts with 'r'."],
        },
        {
            "id": "c_func_q2",
            "type": "mcq",
            "question": "What must every C program have?",
            "options": ["main()", "printf()", "scanf()", "stdlib.h"],
            "correct_index": 0,
            "explanation": "Every C program execution starts at main().",
            "hints": ["Execution begins at main."],
        },
    ],
    misconceptions=[
        {"id": "c_func_no_return", "title": "Forgetting return statement", "text": "A function declared to return a value must have a return statement on all paths."},
        {"id": "c_func_args_by_value", "title": "C passes arguments by value", "text": "C copies argument values. Changes to parameters don't affect the caller's variables."},
    ],
    assessment_questions=[
        {
            "id": "c_func_assess_1",
            "question": "What does int add(int a, int b) declare?",
            "options": ["A function returning int", "An int variable", "A pointer", "A struct"],
            "correct_index": 0,
            "explanation": "int before the name means the function returns an int.",
        },
        {
            "id": "c_func_assess_2",
            "question": "Can a C function return multiple values directly?",
            "options": ["Yes", "No", "Only with pointers", "Only with structs"],
            "correct_index": 1,
            "explanation": "C functions return only one value directly. Use pointers or structs for multiple values.",
        },
    ],
    transfer_title="Temperature Converter Function",
    transfer_problem="Write a C function float celsius_to_fahrenheit(float c) that converts Celsius to Fahrenheit. Call it from main() and print the result.",
    transfer_code='#include <stdio.h>\nfloat celsius_to_fahrenheit(float c) {\n    return (c * 9.0f / 5.0f) + 32.0f;\n}\n\nint main() {\n    float c = 25.0f;\n    printf("%.1f C = %.1f F\\n", c, celsius_to_fahrenheit(c));\n    return 0;\n}',
    answer_key={"c_func_q1": 0, "c_func_q2": 0, "c_func_assess_1": 0, "c_func_assess_2": 1},
    companies=["tcs", "infosys", "wipro", "cognizant", "capgemini", "accenture"],
    topic="functions",
)


c_functions_pass_by_value_01 = _lesson(
    lesson_id="c.functions.pass_by_value.02",
    title="Pass by Value vs Pass by Reference",
    description="Understand how C passes arguments to functions and how to modify caller variables using pointers.",
    difficulty="beginner",
    est_minutes=15,
    xp_reward=120,
    skills_taught=["pass_by_value", "pass_by_pointer", "function_parameters"],
    objectives=[
        "Understand that C passes arguments by value (copies).",
        "Use pointers to modify caller variables from functions.",
        "Write swap functions using pointers.",
    ],
    prerequisites=["c.functions.intro.02", "c.pointers.intro.01"],
    concept_title="Pass by Value vs Pass by Reference (Pointers)",
    concept_text=(
        "In C, function arguments are passed by value — the function receives a copy. "
        "Changes to the parameter inside the function don't affect the caller's variable. "
        "To modify the caller's variable, pass its address (pointer) and dereference inside the function."
    ),
    key_formula="void func(int *ptr) { *ptr = new_value; }",
    example_title="Swap Two Numbers Using Pointers",
    example_code='#include <stdio.h>\n\nvoid swap(int *a, int *b) {\n    int temp = *a;\n    *a = *b;\n    *b = temp;\n}\n\nint main() {\n    int x = 10, y = 20;\n    printf("Before: x=%d, y=%d\\n", x, y);\n    swap(&x, &y);\n    printf("After: x=%d, y=%d\\n", x, y);\n    return 0;\n}',
    example_explanation="swap() takes pointers, dereferences them with * to access and modify the caller's variables.",
    practice_questions=[
        {
            "id": "c_pbv_q1",
            "type": "mcq",
            "question": "In C, function arguments are passed by:",
            "options": ["Reference", "Value", "Both", "Neither"],
            "correct_index": 1,
            "explanation": "C always passes a copy of the value. To modify the original, pass a pointer.",
            "hints": ["C makes a copy of each argument."],
        },
        {
            "id": "c_pbv_q2",
            "type": "mcq",
            "question": "What does &x pass to a function?",
            "options": ["The value of x", "The address of x", "A copy of x", "Nothing"],
            "correct_index": 1,
            "explanation": "&x is the address-of operator; it passes the memory address of x.",
            "hints": ["& gets the address, not the value."],
        },
    ],
    misconceptions=[
        {"id": "c_pbv_modify_param", "title": "Thinking parameter changes affect caller", "text": "Changing a parameter inside a function only changes the local copy, not the caller's variable."},
        {"id": "c_pbv_forget_ampersand", "title": "Forgetting & when passing address", "text": "Forgetting & when calling a function that expects a pointer causes a compilation error or crash."},
    ],
    assessment_questions=[
        {
            "id": "c_pbv_assess_1",
            "question": "After swap(&a, &b) where a=5, b=10, what are a and b?",
            "options": ["a=5, b=10", "a=10, b=5", "a=0, b=0", "Error"],
            "correct_index": 1,
            "explanation": "swap() exchanges the values using pointers, so a=10, b=5.",
        },
        {
            "id": "c_pbv_assess_2",
            "question": "Which symbol is used to dereference a pointer?",
            "options": ["&", "*", "#", "%"],
            "correct_index": 1,
            "explanation": "* is the dereference operator; it accesses the value at the address.",
            "hints": ["* reads the value at the pointer's address."],
        },
    ],
    transfer_title="Array Element Swap",
    transfer_problem="Write a C function void swap_elements(int *arr, int i, int j) that swaps two elements of an integer array using pointers.",
    transfer_code='#include <stdio.h>\nvoid swap_elements(int *arr, int i, int j) {\n    int temp = arr[i];\n    arr[i] = arr[j];\n    arr[j] = temp;\n}\n\nint main() {\n    int arr[] = {10, 20, 30, 40};\n    swap_elements(arr, 0, 3);\n    printf("arr[0]=%d, arr[3]=%d\\n", arr[0], arr[3]);\n    return 0;\n}',
    answer_key={"c_pbv_q1": 1, "c_pbv_q2": 1, "c_pbv_assess_1": 1, "c_pbv_assess_2": 1},
    companies=["tcs", "infosys", "wipro", "cognizant", "capgemini", "accenture"],
    topic="functions",
)


C_FUNCTIONS_LESSONS: Dict[str, Dict[str, Any]] = {}
C_FUNCTIONS_LESSONS["c.functions.intro.02"] = c_functions_intro_01
C_FUNCTIONS_LESSONS["c.functions.pass_by_value.02"] = c_functions_pass_by_value_01


__all__ = ["C_FUNCTIONS_LESSONS"]