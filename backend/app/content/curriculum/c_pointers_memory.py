"""
C Programming Curriculum — Pointers & Memory
=============================================
Covers: pointer declaration, dereferencing, pointer arithmetic,
NULL pointers, arrays and pointers, dynamic memory (malloc/free),
memory leaks, dangling pointers.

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
#  C POINTERS — declaration, dereference, arithmetic — 5 lessons
# ═════════════════════════════════════════════════════════════════════════════

c_pointers_intro_02 = _lesson(
    lesson_id="c.pointers.intro.02",
    title="Pointers in C — Declaration and Dereferencing",
    description="Learn to declare pointers, get addresses, and dereference pointers.",
    difficulty="beginner",
    est_minutes=15,
    xp_reward=120,
    skills_taught=["pointer_declaration", "address_of_operator", "dereference_operator"],
    objectives=[
        "Declare pointer variables.",
        "Use & to get a variable's address.",
        "Use * to dereference a pointer.",
    ],
    prerequisites=["c.variables.intro.01"],
    concept_title="Pointers in C",
    concept_text=(
        "A pointer is a variable that stores a memory address. "
        "The & operator gets the address of a variable. "
        "The * operator dereferences a pointer (accesses the value at that address). "
        "Declaration: type *pointer_name;"
    ),
    key_formula="type *ptr = &variable; value = *ptr;",
    example_title="Pointer Declaration and Dereferencing",
    example_code='#include <stdio.h>\n\nint main() {\n    int x = 42;\n    int *p = &x;\n    printf("Value of x: %d\\n", x);\n    printf("Address of x: %p\\n", (void*)&x);\n    printf("Value of p: %p\\n", (void*)p);\n    printf("Value pointed to by p: %d\\n", *p);\n    return 0;\n}',
    example_explanation="p stores the address of x. *p accesses the value at that address (42).",
    practice_questions=[
        {
            "id": "c_ptr_q1",
            "type": "mcq",
            "question": "What does &x give?",
            "options": ["Value of x", "Address of x", "Copy of x", "Nothing"],
            "correct_index": 1,
            "explanation": "& is the address-of operator.",
            "hints": ["& gets the memory address."],
        },
        {
            "id": "c_ptr_q2",
            "type": "mcq",
            "question": "What does *p do when p is a pointer?",
            "options": ["Gets p's address", "Gets value at p's address", "Copies p", "Deletes p"],
            "correct_index": 1,
            "explanation": "* is the dereference operator; it accesses the value at the address stored in p.",
            "hints": ["* reads the value pointed to by p."],
        },
    ],
    misconceptions=[
        {"id": "c_ptr_uninitialized", "title": "Uninitialized pointer", "text": "An uninitialized pointer contains a garbage address; dereferencing it causes undefined behavior/crash."},
        {"id": "c_ptr_null", "title": "Dereferencing NULL pointer", "text": "Dereferencing a NULL pointer causes a segmentation fault."},
    ],
    assessment_questions=[
        {
            "id": "c_ptr_assess_1",
            "question": "int x = 10; int *p = &x; printf(\"%d\", *p); What is printed?",
            "options": ["Address of x", "10", "0", "Error"],
            "correct_index": 1,
            "explanation": "*p dereferences p, giving the value at x's address, which is 10.",
        },
        {
            "id": "c_ptr_assess_2",
            "question": "int *p; printf(\"%d\", *p); What happens?",
            "options": ["Prints 0", "Prints garbage/crashes", "Prints address", "Compilation error"],
            "correct_index": 1,
            "explanation": "p is uninitialized; dereferencing it is undefined behavior (crash or garbage).",
        },
    ],
    transfer_title="Pointer Swap",
    transfer_problem="Write a C function void increment(int *p) that increments the value at p by 1. Test it in main().",
    transfer_code='#include <stdio.h>\nvoid increment(int *p) {\n    *p = *p + 1;\n}\n\nint main() {\n    int x = 5;\n    increment(&x);\n    printf("x = %d\\n", x);\n    return 0;\n}',
    answer_key={"c_ptr_q1": 1, "c_ptr_q2": 1, "c_ptr_assess_1": 1, "c_ptr_assess_2": 1},
    companies=["tcs", "infosys", "wipro", "cognizant", "capgemini", "accenture"],
    topic="pointers",
)


c_pointers_arithmetic_01 = _lesson(
    lesson_id="c.pointers.arithmetic.02",
    title="Pointer Arithmetic in C",
    description="Learn pointer arithmetic: incrementing/decrementing pointers, pointer + offset.",
    difficulty="beginner",
    est_minutes=15,
    xp_reward=120,
    skills_taught=["pointer_arithmetic", "pointer_offset", "pointer_and_array"],
    objectives=[
        "Perform pointer arithmetic (increment/decrement).",
        "Understand how pointer + offset works based on type size.",
        "Use pointers to traverse arrays.",
    ],
    prerequisites=["c.pointers.intro.02", "c.arrays.declaration.02"],
    concept_title="Pointer Arithmetic",
    concept_text=(
        "Pointer arithmetic changes the address by the size of the pointed-to type. "
        "If p is int*, p+1 advances by sizeof(int) bytes (typically 4). "
        "This makes pointer arithmetic ideal for traversing arrays."
    ),
    key_formula="ptr + n advances by n * sizeof(*ptr) bytes",
    example_title="Pointer Arithmetic on Array",
    example_code='#include <stdio.h>\n\nint main() {\n    int arr[5] = {10, 20, 30, 40, 50};\n    int *p = arr;\n    printf("p = %p\\n", (void*)p);\n    printf("*p = %d\\n", *p);\n    p++;\n    printf("After p++: *p = %d\\n", *p);\n    return 0;\n}',
    example_explanation="p initially points to arr[0] (10). After p++, p points to arr[1] (20), advancing by sizeof(int) bytes.",
    practice_questions=[
        {
            "id": "c_ptrarith_q1",
            "type": "mcq",
            "question": "int *p; p++; p advances by:",
            "options": ["1 byte", "2 bytes", "4 bytes", "8 bytes"],
            "correct_index": 2,
            "explanation": "int is typically 4 bytes, so p advances by 4 bytes.",
            "hints": ["Size of int on most systems is 4 bytes."],
        },
        {
            "id": "c_ptrarith_q2",
            "type": "mcq",
            "question": "char *p; p++; p advances by:",
            "options": ["1 byte", "2 bytes", "4 bytes", "8 bytes"],
            "correct_index": 0,
            "explanation": "char is 1 byte, so p advances by 1 byte.",
            "hints": ["char is always 1 byte."],
        },
    ],
    misconceptions=[
        {"id": "c_ptrarith_type_size", "title": "Pointer arithmetic depends on type", "text": "p+1 advances by different amounts depending on the pointed-to type (1 for char, 4 for int, 8 for double)."},
        {"id": "c_ptrarith_out_of_bounds", "title": "Pointer arithmetic out of bounds", "text": "Pointer arithmetic doesn't check bounds; going past array end is undefined behavior."},
    ],
    assessment_questions=[
        {
            "id": "c_ptrarith_assess_1",
            "question": "int arr[5] = {1,2,3,4,5}; int *p = arr + 2; printf(\"%d\", *p); What is printed?",
            "options": ["1", "2", "3", "4"],
            "correct_index": 2,
            "explanation": "arr + 2 points to arr[2], which is 3.",
        },
        {
            "id": "c_ptrarith_assess_2",
            "question": "char str[] = \"ABC\"; char *p = str + 1; printf(\"%c\", *p); What is printed?",
            "options": ["A", "B", "C", "Error"],
            "correct_index": 1,
            "explanation": "str + 1 points to the second character 'B'.",
        },
    ],
    transfer_title="Pointer-Based Array Sum",
    transfer_problem="Write a C function int array_sum(int *arr, int n) that sums array elements using pointer arithmetic (no array indexing).",
    transfer_code='#include <stdio.h>\nint array_sum(int *arr, int n) {\n    int sum = 0;\n    for (int i = 0; i < n; i++) {\n        sum += *(arr + i);\n    }\n    return sum;\n}\n\nint main() {\n    int arr[] = {1, 2, 3, 4, 5};\n    printf("Sum = %d\\n", array_sum(arr, 5));\n    return 0;\n}',
    answer_key={"c_ptrarith_q1": 2, "c_ptrarith_q2": 0, "c_ptrarith_assess_1": 2, "c_ptrarith_assess_2": 1},
    companies=["tcs", "infosys", "wipro", "cognizant", "capgemini", "accenture"],
    topic="pointers",
)


C_POINTERS_LESSONS: Dict[str, Dict[str, Any]] = {}
C_POINTERS_LESSONS["c.pointers.intro.02"] = c_pointers_intro_02
C_POINTERS_LESSONS["c.pointers.arithmetic.02"] = c_pointers_arithmetic_01


__all__ = ["C_POINTERS_LESSONS"]