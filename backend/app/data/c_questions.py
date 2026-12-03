"""C programming language question bank.

Verified assessment questions following the canonical question schema:
{id, domain, skill_id, objective_id, type, format, difficulty, question,
 options, correct_index, answer, explanation, hints, misconception_signals,
 trust_status, source_bank, purpose}

Never written to MongoDB. Trust status: draft until promoted through trust
pipeline.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

C_QUESTIONS: List[Dict[str, Any]] = [
    # ════════════════════════════════════════════════════════════════════════════
    # C VARIABLES AND TYPES
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "c.obj.variables.01",
        "domain": "c",
        "skill_id": "c.variables",
        "objective_id": "c.variables.obj.declare",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "easy",
        "question": "In C, what does int x = 10; do?",
        "options": [
            "Declares x as a pointer to 10",
            "Declares variable x of type int and initializes it to 10",
            "Compares x to 10",
            "Assigns 10 to an undeclared x",
        ],
        "correct_index": 1,
        "answer": "Declares variable x of type int and initializes it to 10",
        "explanation": "int x = 10; declares an integer variable named x and stores the value 10 in it.",
        "hints": [
            "int specifies the type.",
            "x is the variable name.",
            "= 10 is the initialization value.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "c_questions",
        "purpose": "diagnostic",
    },
    {
        "id": "c.obj.variables.02",
        "domain": "c",
        "skill_id": "c.variables",
        "objective_id": "c.variables.obj.types",
        "type": "output_prediction",
        "format": "output_prediction",
        "difficulty": "easy",
        "question": "What is the size of int on most modern 32/64-bit systems?",
        "answer": "4 bytes",
        "explanation": "On most modern systems, int is 4 bytes (32 bits).",
        "hints": [
            "Think about the range of int values.",
            "4 bytes allows values from about -2 billion to +2 billion.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "c_questions",
        "purpose": "diagnostic",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # C OPERATORS AND EXPRESSIONS
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "c.obj.operators.01",
        "domain": "c",
        "skill_id": "c.operators",
        "objective_id": "c.operators.obj.arithmetic",
        "type": "output_prediction",
        "format": "output_prediction",
        "difficulty": "easy",
        "question": "What is 7 / 2 in C when both operands are int?",
        "answer": "3",
        "explanation": "C performs integer division when both operands are int. 7 / 2 = 3 (truncated toward zero).",
        "hints": [
            "Integer division discards the remainder.",
            "7 / 2 = 3 remainder 1, so result is 3.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "c_questions",
        "purpose": "diagnostic",
    },
    {
        "id": "c.obj.operators.02",
        "domain": "c",
        "skill_id": "c.operators",
        "objective_id": "c.operators.obj.modulo",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "What does 10 % 3 evaluate to in C?",
        "options": ["1", "3", "0", "Error"],
        "correct_index": 0,
        "answer": "1",
        "explanation": "The % operator returns the remainder. 10 divided by 3 is 3 remainder 1.",
        "hints": [
            "10 = 3 * 3 + 1.",
            "The remainder is 1.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "c_questions",
        "purpose": "diagnostic",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # C CONDITIONALS
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "c.obj.conditionals.01",
        "domain": "c",
        "skill_id": "c.conditionals",
        "objective_id": "c.conditionals.obj.if_else",
        "type": "output_prediction",
        "format": "output_prediction",
        "difficulty": "medium",
        "question": "What prints?\nint x = 5;\nif (x > 3) printf(\"A\");\nelse printf(\"B\");",
        "answer": "A",
        "explanation": "x > 3 is true (5 > 3), so the if branch executes and prints A.",
        "hints": [
            "Is 5 greater than 3?",
            "When the condition is true, the if branch runs.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "c_questions",
        "purpose": "diagnostic",
    },
    {
        "id": "c.obj.conditionals.02",
        "domain": "c",
        "skill_id": "c.conditionals",
        "objective_id": "c.conditionals.obj.switch",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "What is missing in this switch case that causes fall-through?\nswitch(x) { case 1: printf(\"one\"); case 2: printf(\"two\"); }",
        "answer": "break statement",
        "explanation": "Without break after case 1, execution falls through to case 2, printing both one and two when x is 1.",
        "hints": [
            "What keyword stops execution from continuing to the next case?",
            "break prevents fall-through.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "c_questions",
        "purpose": "diagnostic",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # C LOOPS
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "c.obj.loops.01",
        "domain": "c",
        "skill_id": "c.loops",
        "objective_id": "c.loops.obj.for_loop",
        "type": "output_prediction",
        "format": "output_prediction",
        "difficulty": "medium",
        "question": "How many times does this loop run?\nfor (int i = 0; i < 5; i++) printf(\"x\");",
        "answer": "5 times",
        "explanation": "i starts at 0, runs while i < 5, increments after each iteration. Values: 0,1,2,3,4 — five iterations.",
        "hints": [
            "Count: 0, 1, 2, 3, 4 — how many values?",
            "The loop stops when i reaches 5.",
        ],
        "misconception_signals": ["ct.off_by_one_loop"],
        "trust_status": "draft",
        "source_bank": "c_questions",
        "purpose": "diagnostic",
    },
    {
        "id": "c.obj.loops.02",
        "domain": "c",
        "skill_id": "c.loops",
        "objective_id": "c.loops.obj.while_loop",
        "type": "bug_identification",
        "format": "bug_identification",
        "difficulty": "medium",
        "question": "Find the bug:\nint i = 0;\nwhile (i < 5) { printf(\"%d\", i); }\nWhy is this an infinite loop?",
        "answer": "i is never incremented inside the loop body, so i < 5 is always true.",
        "explanation": "The loop variable i stays at 0 forever because there's no i++ inside the while body.",
        "hints": [
            "Does i change during the loop?",
            "What happens to the condition i < 5 if i never changes?",
        ],
        "misconception_signals": ["ct.forget_loop_update"],
        "trust_status": "draft",
        "source_bank": "c_questions",
        "purpose": "diagnostic",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # C FUNCTIONS
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "c.obj.functions.01",
        "domain": "c",
        "skill_id": "c.functions",
        "objective_id": "c.functions.obj.call",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "C uses what parameter passing mechanism?",
        "options": ["Pass by reference", "Pass by value", "Pass by name", "Pass by pointer"],
        "correct_index": 1,
        "answer": "Pass by value",
        "explanation": "C passes a copy of the argument value to the function parameter. Changes to the parameter don't affect the original argument.",
        "hints": [
            "The function gets a copy, not the original variable.",
            "Changes inside the function don't affect the caller's variable.",
        ],
        "misconception_signals": ["ct.parameters_vs_arguments"],
        "trust_status": "draft",
        "source_bank": "c_questions",
        "purpose": "diagnostic",
    },
    {
        "id": "c.obj.functions.02",
        "domain": "c",
        "skill_id": "c.functions",
        "objective_id": "c.functions.obj.return",
        "type": "output_prediction",
        "format": "output_prediction",
        "difficulty": "medium",
        "question": "What prints?\nint add(int a, int b) { return a + b; }\nint x = 5;\nadd(x, 3);\nprintf(\"%d\", x);",
        "answer": "5",
        "explanation": "add(x, 3) returns 8 but the return value is not stored. x is still 5 because C passes by value and x was not modified.",
        "hints": [
            "Is the return value of add() stored anywhere?",
            "Does calling add() change x?",
        ],
        "misconception_signals": ["ct.ignore_returned_value"],
        "trust_status": "draft",
        "source_bank": "c_questions",
        "purpose": "diagnostic",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # C ARRAYS
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "c.obj.arrays_c.01",
        "domain": "c",
        "skill_id": "c.arrays_c",
        "objective_id": "c.arrays_c.obj.index",
        "type": "output_prediction",
        "format": "output_prediction",
        "difficulty": "medium",
        "question": "What is the last valid index of int arr[10]?",
        "answer": "9",
        "explanation": "C arrays are 0-indexed. arr[10] has valid indices 0 through 9.",
        "hints": [
            "The first element is at index 0.",
            "With 10 elements, indices are 0 to 9.",
        ],
        "misconception_signals": ["ct.off_by_one_loop", "ct.ignore_boundary_conditions"],
        "trust_status": "draft",
        "source_bank": "c_questions",
        "purpose": "diagnostic",
    },
    {
        "id": "c.obj.arrays_c.02",
        "domain": "c",
        "skill_id": "c.arrays_c",
        "objective_id": "c.arrays_c.obj.bounds",
        "type": "bug_identification",
        "format": "bug_identification",
        "difficulty": "hard",
        "question": "Find the bug:\nint arr[5];\nfor (int i = 0; i <= 5; i++) arr[i] = i;\nWhat is wrong?",
        "answer": "The loop condition i <= 5 accesses arr[5], which is out of bounds. Valid indices are 0-4. Should be i < 5.",
        "explanation": "Accessing arr[5] writes past the end of the array — undefined behavior (buffer overflow).",
        "hints": [
            "What is the last valid index of arr[5]?",
            "Does i <= 5 go one step too far?",
        ],
        "misconception_signals": ["ct.off_by_one_loop", "ct.ignore_boundary_conditions"],
        "trust_status": "draft",
        "source_bank": "c_questions",
        "purpose": "diagnostic",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # C STRINGS
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "c.obj.strings_c.01",
        "domain": "c",
        "skill_id": "c.strings_c",
        "objective_id": "c.strings_c.obj.terminator",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "What character terminates a C string?",
        "options": ["' '", "'\\0'", "'$'", "'\\n'"],
        "correct_index": 1,
        "answer": "'\\0'",
        "explanation": "C strings are null-terminated — the '\\0' character marks the end of the string.",
        "hints": [
            "The null character signals end of string.",
            "It's written as \\0 in C.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "c_questions",
        "purpose": "diagnostic",
    },
    {
        "id": "c.obj.strings_c.02",
        "domain": "c",
        "skill_id": "c.strings_c",
        "objective_id": "c.strings_c.obj.length",
        "type": "output_prediction",
        "format": "output_prediction",
        "difficulty": "medium",
        "question": "What is strlen(\"hello\")?",
        "answer": "5",
        "explanation": "strlen counts characters before the null terminator. 'hello' has 5 characters.",
        "hints": [
            "Count the letters in hello.",
            "The null terminator is not counted.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "c_questions",
        "purpose": "diagnostic",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # C POINTERS
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "c.obj.pointers.01",
        "domain": "c",
        "skill_id": "c.pointers",
        "objective_id": "c.pointers.obj.address",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "What does &x give you?",
        "options": ["The value of x", "The memory address of x", "A copy of x", "The size of x"],
        "correct_index": 1,
        "answer": "The memory address of x",
        "explanation": "The & (address-of) operator returns the memory address where x is stored.",
        "hints": [
            "& is the address-of operator.",
            "It gives where x lives in memory, not what x holds.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "c_questions",
        "purpose": "diagnostic",
    },
    {
        "id": "c.obj.pointers.02",
        "domain": "c",
        "skill_id": "c.pointers",
        "objective_id": "c.pointers.obj.dereference",
        "type": "output_prediction",
        "format": "output_prediction",
        "difficulty": "medium",
        "question": "What prints?\nint x = 42;\nint *p = &x;\nprintf(\"%d\", *p);",
        "answer": "42",
        "explanation": "p holds the address of x. *p dereferences p to get the value at that address, which is 42.",
        "hints": [
            "p points to x.",
            "*p follows the pointer to get x's value.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "c_questions",
        "purpose": "diagnostic",
    },
    {
        "id": "c.obj.pointers.03",
        "domain": "c",
        "skill_id": "c.pointers",
        "objective_id": "c.pointers.obj.null_pointer",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "What happens when you dereference a NULL pointer?",
        "options": ["Returns 0", "Returns garbage", "Undefined behavior / crash", "Creates a new variable"],
        "correct_index": 2,
        "answer": "Undefined behavior / crash",
        "explanation": "Dereferencing NULL is undefined behavior — typically a segmentation fault/crash.",
        "hints": [
            "NULL points to address 0, which is not valid memory.",
            "Accessing invalid memory crashes the program.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "c_questions",
        "purpose": "diagnostic",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # C DYNAMIC MEMORY
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "c.obj.dynamic_memory.01",
        "domain": "c",
        "skill_id": "c.dynamic_memory",
        "objective_id": "c.dynamic_memory.obj.malloc",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "What does malloc(100) return on success?",
        "options": ["A pointer to 100 bytes of memory", "The value 100", "NULL", "An array of 100 ints"],
        "correct_index": 0,
        "answer": "A pointer to 100 bytes of memory",
        "explanation": "malloc allocates 100 bytes and returns a void* pointer to the beginning of the block.",
        "hints": [
            "malloc returns a pointer, not a value.",
            "It allocates raw, uninitialized memory.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "c_questions",
        "purpose": "diagnostic",
    },
    {
        "id": "c.obj.dynamic_memory.02",
        "domain": "c",
        "skill_id": "c.dynamic_memory",
        "objective_id": "c.dynamic_memory.obj.free",
        "type": "bug_identification",
        "format": "bug_identification",
        "difficulty": "hard",
        "question": "Find the bug:\nint *p = malloc(100);\nfree(p);\nprintf(\"%d\", *p);\nWhat is wrong?",
        "answer": "Use-after-free: accessing *p after free(p) is undefined behavior.",
        "explanation": "After free(p), the memory p pointed to is deallocated. Reading *p reads freed memory — undefined behavior.",
        "hints": [
            "Can you use memory after freeing it?",
            "What does p point to after free(p)?",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "c_questions",
        "purpose": "diagnostic",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # C PREPROCESSOR
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "c.obj.preprocessor.01",
        "domain": "c",
        "skill_id": "c.preprocessor",
        "objective_id": "c.preprocessor.obj.define",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "easy",
        "question": "What does #define MAX 100 do?",
        "options": ["Declares a variable MAX = 100", "Replaces MAX with 100 before compilation", "Allocates 100 bytes", "Creates a function MAX"],
        "correct_index": 1,
        "answer": "Replaces MAX with 100 before compilation",
        "explanation": "#define is a preprocessor directive that performs text substitution before the compiler runs.",
        "hints": [
            "The preprocessor runs before compilation.",
            "It does text replacement, not variable declaration.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "c_questions",
        "purpose": "diagnostic",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # C UNDEFINED BEHAVIOR
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "c.obj.undefined_behavior.01",
        "domain": "c",
        "skill_id": "c.undefined_behavior",
        "objective_id": "c.undefined_behavior.obj.overflow",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "hard",
        "question": "What happens when a signed int overflows in C?",
        "options": ["Wraps around predictably", "Undefined behavior", "Throws an exception", "Returns 0"],
        "correct_index": 1,
        "answer": "Undefined behavior",
        "explanation": "Signed integer overflow is undefined behavior in C — the compiler may assume it never happens.",
        "hints": [
            "Unsigned overflow wraps, but signed overflow does not.",
            "The C standard says signed overflow is undefined.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "c_questions",
        "purpose": "diagnostic",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # RETEST QUESTIONS (different from diagnostic)
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "c.retest.pointers.01",
        "domain": "c",
        "skill_id": "c.pointers",
        "objective_id": "c.pointers.obj.dereference",
        "type": "variable_trace",
        "format": "variable_state_trace",
        "difficulty": "medium",
        "question": "Trace: int a = 7; int *p = &a; *p = 99; What is a?",
        "answer": "99",
        "explanation": "p points to a. *p = 99 writes 99 to the address p holds, which is a's location. So a becomes 99.",
        "hints": [
            "*p follows the pointer to a.",
            "Writing through *p changes a.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "c_questions",
        "purpose": "retest",
    },
    {
        "id": "c.retest.arrays_c.01",
        "domain": "c",
        "skill_id": "c.arrays_c",
        "objective_id": "c.arrays_c.obj.index",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "What is arr[2] after int arr[5] = {10, 20, 30, 40, 50}?",
        "options": ["10", "20", "30", "40"],
        "correct_index": 2,
        "answer": "30",
        "explanation": "arr[0]=10, arr[1]=20, arr[2]=30 (0-indexed).",
        "hints": [
            "Index 0 is the first element.",
            "Count: arr[0]=10, arr[1]=20, arr[2]=?",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "c_questions",
        "purpose": "retest",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # TRANSFER QUESTIONS
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "c.transfer.pointers.01",
        "domain": "c",
        "skill_id": "c.pointers",
        "objective_id": "c.pointers.obj.swap",
        "type": "short_answer",
        "format": "short_answer",
        "difficulty": "hard",
        "question": "Write a C function swap(int *a, int *b) that exchanges the values of two integers using pointers.",
        "answer": "void swap(int *a, int *b) { int temp = *a; *a = *b; *b = temp; }",
        "explanation": "Dereference both pointers to access the values, use a temp variable to swap them.",
        "hints": [
            "Use *a and *b to access the values at the addresses.",
            "Store one value in temp, then overwrite, then restore.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "c_questions",
        "purpose": "transfer",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # RETENTION QUESTIONS
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "c.retention.variables.01",
        "domain": "c",
        "skill_id": "c.variables",
        "objective_id": "c.variables.obj.declare",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "easy",
        "question": "Which declares an integer variable x in C?",
        "options": ["integer x;", "int x;", "x: int;", "var x = 0;"],
        "correct_index": 1,
        "answer": "int x;",
        "explanation": "In C, int is the keyword for integer type.",
        "hints": [
            "C uses int for integers.",
            "Type comes before the variable name.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "c_questions",
        "purpose": "retention",
    },
]

C_QUESTION_BY_ID: Dict[str, Dict[str, Any]] = {q["id"]: q for q in C_QUESTIONS}


def get_c_questions(skill_id: Optional[str] = None, limit: Optional[int] = None, purpose: Optional[str] = None) -> List[Dict[str, Any]]:
    result = C_QUESTIONS
    if skill_id:
        result = [q for q in result if q.get("skill_id") == skill_id]
    if purpose:
        result = [q for q in result if q.get("purpose", "diagnostic") == purpose]
    if limit:
        result = result[:limit]
    return result


def get_c_question(question_id: str) -> Optional[Dict[str, Any]]:
    return C_QUESTION_BY_ID.get(question_id)


def get_c_questions_by_objective(objective_id: str, purpose: Optional[str] = None) -> List[Dict[str, Any]]:
    result = [q for q in C_QUESTIONS if q.get("objective_id") == objective_id]
    if purpose:
        result = [q for q in result if q.get("purpose", "diagnostic") == purpose]
    return result


__all__ = [
    "C_QUESTIONS",
    "C_QUESTION_BY_ID",
    "get_c_questions",
    "get_c_question",
    "get_c_questions_by_objective",
]
