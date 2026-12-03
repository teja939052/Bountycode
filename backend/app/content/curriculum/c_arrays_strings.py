"""
C Programming Curriculum — Arrays & Strings
=============================================
Covers: array declaration, initialization, access, multidimensional arrays,
strings, string functions, character arrays, string input/output.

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
#  C ARRAYS — declaration, access, multidimensional — 5 lessons
# ═════════════════════════════════════════════════════════════════════════════

c_arrays_declaration_01 = _lesson(
    lesson_id="c.arrays.declaration.02",
    title="Arrays in C — Declaration and Access",
    description="Learn to declare, initialize, and access array elements.",
    difficulty="beginner",
    est_minutes=15,
    xp_reward=120,
    skills_taught=["array_declaration", "array_access", "array_indexing"],
    objectives=[
        "Declare and initialize arrays in C.",
        "Access array elements using index notation.",
        "Understand 0-based indexing.",
    ],
    prerequisites=["c.variables.intro.01"],
    concept_title="Arrays in C",
    concept_text=(
        "An array is a collection of elements of the same type stored in contiguous "
        "memory locations. Arrays are 0-indexed: the first element is at index 0, "
        "the last at index n-1 for an array of size n."
    ),
    key_formula="type array_name[size];",
    example_title="Declare and Access Array Elements",
    example_code='#include <stdio.h>\n\nint main() {\n    int numbers[5] = {10, 20, 30, 40, 50};\n    printf("First: %d\\n", numbers[0]);\n    printf("Third: %d\\n", numbers[2]);\n    printf("Last: %d\\n", numbers[4]);\n    return 0;\n}',
    example_explanation="numbers[0] is 10 (first), numbers[2] is 30 (third), numbers[4] is 50 (last).",
    practice_questions=[
        {
            "id": "c_arr_q1",
            "type": "mcq",
            "question": "What is the index of the first element in a C array?",
            "options": ["0", "1", "-1", "Any"],
            "correct_index": 0,
            "explanation": "C arrays are 0-indexed; the first element is at index 0.",
            "hints": ["C starts counting from 0."],
        },
        {
            "id": "c_arr_q2",
            "type": "mcq",
            "question": "What is the valid index range for an array of size 5?",
            "options": ["0 to 5", "1 to 5", "0 to 4", "1 to 4"],
            "correct_index": 2,
            "explanation": "Indices are 0, 1, 2, 3, 4 for an array of size 5.",
            "hints": ["Size 5 means indices 0 through 4."],
        },
    ],
    misconceptions=[
        {"id": "c_arr_off_by_one", "title": "Accessing index equal to size", "text": "Accessing arr[5] for an array of size 5 is out of bounds (valid: 0-4)."},
        {"id": "c_arr_uninitialized", "title": "Uninitialized array elements", "text": "Local array elements are not automatically initialized; they contain garbage values."},
    ],
    assessment_questions=[
        {
            "id": "c_arr_assess_1",
            "question": "int arr[3] = {10, 20}; what is arr[2]?",
            "options": ["0", "20", "10", "Garbage"],
            "correct_index": 0,
            "explanation": "Uninitialized elements are set to 0.",
        },
        {
            "id": "c_arr_assess_2",
            "question": "What is the output: int arr[3] = {1, 2, 3}; printf(\"%d\", arr[1]);",
            "options": ["1", "2", "3", "Error"],
            "correct_index": 1,
            "explanation": "arr[1] is the second element, which is 2.",
        },
    ],
    transfer_title="Array Sum",
    transfer_problem="Write a C program that reads 5 integers into an array and calculates their sum using a for loop.",
    transfer_code='#include <stdio.h>\nint main() {\n    int arr[5], sum = 0;\n    printf("Enter 5 numbers: ");\n    for (int i = 0; i < 5; i++) scanf("%d", &arr[i]);\n    for (int i = 0; i < 5; i++) sum += arr[i];\n    printf("Sum = %d\\n", sum);\n    return 0;\n}',
    answer_key={"c_arr_q1": 0, "c_arr_q2": 2, "c_arr_assess_1": 0, "c_arr_assess_2": 1},
    companies=["tcs", "infosys", "wipro", "cognizant", "capgemini", "accenture"],
    topic="arrays",
)


c_arrays_multidimensional_01 = _lesson(
    lesson_id="c.arrays.multidimensional.02",
    title="Multidimensional Arrays in C",
    description="Learn to declare, initialize, and access 2D arrays (matrices).",
    difficulty="beginner",
    est_minutes=15,
    xp_reward=120,
    skills_taught=["2d_array", "nested_loops", "matrix_operations"],
    objectives=[
        "Declare and initialize 2D arrays.",
        "Access elements using two indices (row, column).",
        "Use nested loops to traverse 2D arrays.",
    ],
    prerequisites=["c.arrays.declaration.02"],
    concept_title="Multidimensional Arrays",
    concept_text=(
        "A 2D array is an array of arrays. It's declared as type name[rows][cols]. "
        "Elements are accessed with arr[row][col]. Use nested loops to traverse all elements."
    ),
    key_formula="type array_name[rows][cols];",
    example_title="3x3 Matrix Initialization and Access",
    example_code='#include <stdio.h>\n\nint main() {\n    int matrix[2][3] = {\n        {1, 2, 3},\n        {4, 5, 6}\n    };\n    printf("Element [0][2]: %d\\n", matrix[0][2]);\n    printf("Element [1][1]: %d\\n", matrix[1][1]);\n    return 0;\n}',
    example_explanation="matrix[0][2] is 3 (row 0, col 2), matrix[1][1] is 5 (row 1, col 1).",
    practice_questions=[
        {
            "id": "c_2d_q1",
            "type": "mcq",
            "question": "int mat[3][4] has how many total elements?",
            "options": ["7", "12", "3", "4"],
            "correct_index": 1,
            "explanation": "3 rows × 4 columns = 12 elements.",
            "hints": ["Multiply rows by columns."],
        },
        {
            "id": "c_2d_q2",
            "type": "mcq",
            "question": "To access row i, column j, use:",
            "options": ["arr[i][j]", "arr[j][i]", "arr[i,j]", "arr(i,j)"],
            "correct_index": 0,
            "explanation": "In C, 2D array access is arr[row][col].",
            "hints": ["Row index first, then column index."],
        },
    ],
    misconceptions=[
        {"id": "c_2d_row_col_order", "title": "Row vs column order", "text": "In C, arr[i][j] means row i, column j. Swapping them accesses a different element."},
        {"id": "c_2d_bounds", "title": "2D array bounds checking", "text": "C does not check array bounds. Accessing beyond dimensions causes undefined behavior."},
    ],
    assessment_questions=[
        {
            "id": "c_2d_assess_1",
            "question": "int mat[2][3] = {{1,2,3},{4,5,6}}; what is mat[1][2]?",
            "options": ["3", "5", "6", "4"],
            "correct_index": 2,
            "explanation": "Row 1, column 2 is 6 (0-indexed).",
        },
        {
            "id": "c_2d_assess_2",
            "question": "Which loop structure is used to traverse a 2D array?",
            "options": ["Single loop", "Nested loops", "While only", "Recursion"],
            "correct_index": 1,
            "explanation": "Nested loops: outer for rows, inner for columns.",
            "hints": ["One loop for rows, another for columns."],
        },
    ],
    transfer_title="Matrix Addition",
    transfer_problem="Write a C program that reads two 2x2 matrices, adds them element-wise, and prints the result.",
    transfer_code='#include <stdio.h>\nint main() {\n    int a[2][2], b[2][2], sum[2][2];\n    printf("Enter matrix A:\\n");\n    for (int i = 0; i < 2; i++)\n        for (int j = 0; j < 2; j++)\n            scanf("%d", &a[i][j]);\n    printf("Enter matrix B:\\n");\n    for (int i = 0; i < 2; i++)\n        for (int j = 0; j < 2; j++)\n            scanf("%d", &b[i][j]);\n    for (int i = 0; i < 2; i++)\n        for (int j = 0; j < 2; j++)\n            sum[i][j] = a[i][j] + b[i][j];\n    printf("Sum:\\n");\n    for (int i = 0; i < 2; i++) {\n        for (int j = 0; j < 2; j++)\n            printf("%d ", sum[i][j]);\n        printf("\\n");\n    }\n    return 0;\n}',
    answer_key={"c_2d_q1": 1, "c_2d_q2": 0, "c_2d_assess_1": 2, "c_2d_assess_2": 1},
    companies=["tcs", "infosys", "wipro", "cognizant", "capgemini", "accenture"],
    topic="arrays",
)


C_ARRAYS_LESSONS: Dict[str, Dict[str, Any]] = {}
C_ARRAYS_LESSONS["c.arrays.declaration.02"] = c_arrays_declaration_01
C_ARRAYS_LESSONS["c.arrays.multidimensional.02"] = c_arrays_multidimensional_01


__all__ = ["C_ARRAYS_LESSONS"]