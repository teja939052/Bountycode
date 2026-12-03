"""
C Programming Curriculum — Structs, Unions, File I/O, Preprocessor
===================================================================
Covers: structs, unions, typedef, file operations, preprocessor directives,
command-line arguments.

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
#  C STRUCTS — definition, access, nested structs — 3 lessons
# ═════════════════════════════════════════════════════════════════════════════

c_structs_definition_01 = _lesson(
    lesson_id="c.structs.definition.02",
    title="Structs in C — Definition and Access",
    description="Learn to define structs, declare struct variables, and access members.",
    difficulty="beginner",
    est_minutes=15,
    xp_reward=120,
    skills_taught=["struct_declaration", "struct_access", "dot_operator"],
    objectives=[
        "Define a struct with multiple members.",
        "Declare struct variables and initialize them.",
        "Access struct members using the dot operator.",
    ],
    prerequisites=["c.variables.intro.01"],
    concept_title="Structs in C",
    concept_text=(
        "A struct (structure) is a user-defined type that groups related variables "
        "of different types under one name. Members are accessed with the dot (.) operator."
    ),
    key_formula="struct name { type member1; type member2; }; struct name var;",
    example_title="Student Struct Definition and Access",
    example_code='#include <stdio.h>\n\nstruct Student {\n    char name[50];\n    int age;\n    float gpa;\n};\n\nint main() {\n    struct Student s1;\n    s1.age = 20;\n    s1.gpa = 3.5f;\n    printf("Age: %d, GPA: %.2f\\n", s1.age, s1.gpa);\n    return 0;\n}',
    example_explanation="struct Student defines three members. s1 is a struct variable. s1.age and s1.gpa access members using the dot operator.",
    practice_questions=[
        {
            "id": "c_struct_q1",
            "type": "mcq",
            "question": "Which operator accesses struct members?",
            "options": ["->", ".", "::", "#"],
            "correct_index": 1,
            "explanation": "The dot (.) operator accesses struct members for struct variables.",
            "hints": ["Use . for struct variables, -> for pointers."],
        },
        {
            "id": "c_struct_q2",
            "type": "mcq",
            "question": "Can struct members have different data types?",
            "options": ["Yes", "No", "Only same type", "Only int"],
            "correct_index": 0,
            "explanation": "Structs can group different data types (int, char, float, etc.).",
            "hints": ["Structs group heterogeneous data."],
        },
    ],
    misconceptions=[
        {"id": "c_struct_dot_vs_arrow", "title": "Using . instead of -> for pointer", "text": "Use . for struct variables, -> for struct pointers (ptr->member)."},
        {"id": "c_struct_uninitialized", "title": "Uninitialized struct members", "text": "Local struct members contain garbage values until initialized."},
    ],
    assessment_questions=[
        {
            "id": "c_struct_assess_1",
            "question": "struct Point { int x; int y; }; struct Point p = {3, 4}; What is p.x?",
            "options": ["3", "4", "7", "Error"],
            "correct_index": 0,
            "explanation": "p.x is the first member, initialized to 3.",
        },
        {
            "id": "c_struct_assess_2",
            "question": "Can two struct variables be assigned to each other?",
            "options": ["Yes", "No", "Only same type", "Only with pointers"],
            "correct_index": 0,
            "explanation": "Struct variables of the same type can be assigned to each other (member-wise copy).",
            "hints": ["struct a = struct b copies all members."],
        },
    ],
    transfer_title="Student Record",
    transfer_problem="Write a C program that defines a struct Employee with char name[50], int id, float salary. Read values for one employee and print them.",
    transfer_code='#include <stdio.h>\nstruct Employee {\n    char name[50];\n    int id;\n    float salary;\n};\n\nint main() {\n    struct Employee e;\n    printf(\"Enter name: \");\n    scanf(\"%s\", e.name);\n    printf(\"Enter ID: \");\n    scanf(\"%d\", &e.id);\n    printf(\"Enter salary: \");\n    scanf(\"%f\", &e.salary);\n    printf(\"ID: %d, Name: %s, Salary: %.2f\\n\", e.id, e.name, e.salary);\n    return 0;\n}',
    answer_key={"c_struct_q1": 1, "c_struct_q2": 0, "c_struct_assess_1": 0, "c_struct_assess_2": 0},
    companies=["tcs", "infosys", "wipro", "cognizant", "capgemini", "accenture"],
    topic="structs",
)


c_structs_fileio_01 = _lesson(
    lesson_id="c.structs.fileio.01",
    title="File I/O in C — Reading and Writing Files",
    description="Learn to open, read, write, and close files using FILE* and fopen/fclose.",
    difficulty="beginner",
    est_minutes=15,
    xp_reward=120,
    skills_taught=["file_open", "file_read", "file_write", "file_close"],
    objectives=[
        "Open files using fopen().",
        "Read and write data using fprintf/fscanf.",
        "Close files using fclose().",
    ],
    prerequisites=["c.structs.definition.02"],
    concept_title="File I/O in C",
    concept_text=(
        "C uses FILE* (file pointer) to work with files. fopen() opens a file and returns "
        "a FILE*. fprintf() writes formatted data, fscanf() reads formatted data. "
        "fclose() closes the file and releases resources."
    ),
    key_formula="FILE *fp = fopen(\"filename\", \"mode\"); ... fclose(fp);",
    example_title="Write and Read a Text File",
    example_code='#include <stdio.h>\n\nint main() {\n    FILE *fp;\n    fp = fopen(\"data.txt\", \"w\");\n    fprintf(fp, \"Hello, File I/O!\\n\");\n    fclose(fp);\n    \n    fp = fopen(\"data.txt\", \"r\");\n    char buffer[100];\n    fscanf(fp, \"%s\", buffer);\n    printf(\"Read: %s\\n\", buffer);\n    fclose(fp);\n    return 0;\n}',
    example_explanation="fopen with \"w\" opens for writing, \"r\" for reading. fprintf writes to file, fscanf reads from file, fclose closes the file.",
    practice_questions=[
        {
            "id": "c_file_q1",
            "type": "mcq",
            "question": "Which mode opens a file for writing?",
            "options": ["\"r\"", "\"w\"", "\"a\"", "\"r+\""],
            "correct_index": 1,
            "explanation": "\"w\" opens a file for writing (creates if not exists, truncates if exists).",
            "hints": ["w = write mode."],
        },
        {
            "id": "c_file_q2",
            "type": "mcq",
            "question": "Which function closes an open file?",
            "options": ["close()", "fclose()", "end()", "stop()"],
            "correct_index": 1,
            "explanation": "fclose() closes an open file.",
            "hints": ["fclose closes file."],
        },
    ],
    misconceptions=[
        {"id": "c_file_forget_close", "title": "Forgetting to close file", "text": "Not closing files can cause resource leaks and data loss."},
        {"id": "c_file_null_check", "title": "Not checking if fopen returned NULL", "text": "Always check if fopen returned NULL before using the file pointer."},
    ],
    assessment_questions=[
        {
            "id": "c_file_assess_1",
            "question": "fopen(\"data.txt\", \"r\") returns NULL if:",
            "options": ["File exists", "File does not exist", "File is empty", "File is read-only"],
            "correct_index": 1,
            "explanation": "\"r\" mode fails if the file does not exist.",
            "hints": ["Read mode requires existing file."],
        },
        {
            "id": "c_file_assess_2",
            "question": "fprintf writes to:",
            "options": ["Console", "File", "Network", "Database"],
            "correct_index": 1,
            "explanation": "fprintf writes formatted output to a file stream.",
            "hints": ["fprintf is file printf."],
        },
    ],
    transfer_title="Student Grade File",
    transfer_problem="Write a C program that asks for a student's name and grade, then writes them to a file \"grades.txt\". Then read and print the contents.",
    transfer_code='#include <stdio.h>\nint main() {\n    FILE *fp;\n    char name[50];\n    float grade;\n    \n    fp = fopen(\"grades.txt\", \"w\");\n    printf(\"Enter name: \");\n    scanf(\"%s\", name);\n    printf(\"Enter grade: \");\n    scanf(\"%f\", &grade);\n    fprintf(fp, \"Name: %s, Grade: %.2f\\n\", name, grade);\n    fclose(fp);\n    \n    fp = fopen(\"grades.txt\", \"r\");\n    char buffer[200];\n    fscanf(fp, \"%s %f\", name, &grade);\n    printf(\"Saved: %s, %.2f\\n\", name, grade);\n    fclose(fp);\n    return 0;\n}',
    answer_key={"c_file_q1": 1, "c_file_q2": 1, "c_file_assess_1": 1, "c_file_assess_2": 1},
    companies=["tcs", "infosys", "wipro", "cognizant", "capgemini", "accenture"],
    topic="structs",
)


C_STRUCTS_LESSONS: Dict[str, Dict[str, Any]] = {}
C_STRUCTS_LESSONS["c.structs.definition.02"] = c_structs_definition_01
C_STRUCTS_LESSONS["c.structs.fileio.01"] = c_structs_fileio_01


__all__ = ["C_STRUCTS_LESSONS"]