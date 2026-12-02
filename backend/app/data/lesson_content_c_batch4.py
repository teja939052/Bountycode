"""Hand-crafted lesson content for C batch4 (final stretch to 100).

Lesson ID format: c-l{level:02d}-{lesson:02d}
"""

from typing import Any


def _lesson(
    lesson_id: str,
    theory: str,
    analogy: str,
    sections: list[dict[str, Any]],
    code_example: dict[str, Any] | None = None,
    common_mistakes: list[dict[str, Any]] | None = None,
    exercise: dict[str, Any] | None = None,
    quiz: dict[str, Any] | None = None,
    key_takeaways: list[str] | None = None,
    next_steps: str = "",
) -> tuple[str, dict[str, Any]]:
    content: dict[str, Any] = {
        "theory": theory,
        "analogy": analogy,
        "sections": sections,
    }
    if code_example:
        content["code_example"] = code_example
    if common_mistakes:
        content["common_mistakes"] = common_mistakes
    if exercise:
        content["exercise"] = exercise
    if quiz:
        content["quiz"] = quiz
    if key_takeaways:
        content["key_takeaways"] = key_takeaways
    if next_steps:
        content["next_steps"] = next_steps
    return lesson_id, content


def _code(code: str, annotations: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    result: dict[str, Any] = {"code": code}
    if annotations:
        result["annotations"] = annotations
    return result


HAND_CRAFTED_C_BATCH4_LESSONS: dict[str, dict[str, Any]] = {}

HAND_CRAFTED_C_BATCH4_LESSONS.update(dict([
    _lesson(
        lesson_id="c-l09-07",
        theory=(
            "fflush(stdout) forces buffered output to be written immediately. "
            "Without it, printf output may appear delayed or missing before a crash."
        ),
        analogy=(
            "fflush is like pushing the send button on an email instead of waiting for auto-send."
        ),
        sections=[
            {
                "heading": "fflush",
                "body": "printf(\"Loading... \");\nfflush(stdout);\n// long computation here"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            'int main() {\n'
            '    printf("Before crash: ");\n'
            '    fflush(stdout);\n'
            '    int *p = NULL;\n'
            '    *p = 1;  // crash\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Assuming printf output appears immediately", "fix": "Use fflush(stdout) before critical sections."},
        ],
        exercise={
            "description": "Print a message, fflush, then intentionally crash to see the message appear.",
            "starter_code": '#include <stdio.h>\nint main() {\n    printf("debug: ");\n    // TODO fflush\n    // TODO crash\n    return 0;\n}',
            "hints": "fflush(stdout);\nint *p=NULL; *p=1;",
            "expected_output": "debug: (then crash)",
        },
        quiz={
            "question": "fflush(stdout) does?",
            "options": ["clears input", "forces output write", "closes file", "clears screen"],
            "correct": 1,
            "explanation": "fflush forces buffered stdout to be written now.",
        },
        key_takeaways=[
            "stdout is often line-buffered or fully buffered",
            "fflush forces immediate output",
            "Use before crashes or long computations",
        ],
        next_steps="C language complete.",
    ),
    _lesson(
        lesson_id="c-l10-03",
        theory=(
            "fgetc reads one character from a file; fputc writes one character. "
            "Use them in a loop to copy a file character by character."
        ),
        analogy=(
            "fgetc/fputc are like reading/writing one letter at a time from a book."
        ),
        sections=[
            {
                "heading": "Copy file char by char",
                "body": "int c;\nwhile ((c = fgetc(src)) != EOF)\n    fputc(c, dst);"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            'int main() {\n'
            '    FILE *src = fopen("in.txt", "r");\n'
            '    FILE *dst = fopen("out.txt", "w");\n'
            '    int c;\n'
            '    while ((c = fgetc(src)) != EOF)\n'
            '        fputc(c, dst);\n'
            '    fclose(src); fclose(dst);\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Using char instead of int for fgetc result", "fix": "Use int c to hold EOF (-1) properly."},
        ],
        exercise={
            "description": "Copy in.txt to out.txt using fgetc/fputc in a loop.",
            "starter_code": '#include <stdio.h>\nint main() {\n    FILE *src = fopen("in.txt", "r");\n    FILE *dst = fopen("out.txt", "w");\n    // TODO\n    return 0;\n}',
            "hints": "int c;\nwhile ((c = fgetc(src)) != EOF) fputc(c, dst);",
            "expected_output": "(copies file)",
        },
        quiz={
            "question": "fgetc returns EOF when?",
            "options": ["end of file", "start of file", "every char", "never"], "correct": 0,
            "explanation": "EOF signals end of file or read error.",
        },
        key_takeaways=[
            "fgetc reads one char as int",
            "EOF marks end of file",
            "Use int for fgetc result",
        ],
        next_steps="C language complete.",
    ),
    _lesson(
        lesson_id="c-l11-04",
        theory=(
            "Undefine a macro with #undef. After #undef MAX, the identifier MAX no longer "
            "expands and can be redefined."
        ),
        analogy=(
            "#undef is like erasing a definition so the name can be reused or removed."
        ),
        sections=[
            {
                "heading": "#undef",
                "body": "#define MAX 100\n#undef MAX\n// MAX no longer defined"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            '#define LIMIT 50\n'
            '#undef LIMIT\n'
            '#ifdef LIMIT\nprintf("still defined\\n");\n'
            '#else\nprintf("undefined\\n");\n'
            '#endif\n'
            'int main() { return 0; }'
        ),
        common_mistakes=[
            {"mistake": "Using #undef on a non-macro", "fix": "#undef only affects macros defined with #define."},
        ],
        exercise={
            "description": "Define LIMIT, undef it, print \"undefined\" if not defined.",
            "starter_code": '#include <stdio.h>\n#define LIMIT 50\n#undef LIMIT\nint main() {\n    // TODO\n    return 0;\n}',
            "hints": "#ifdef LIMIT ... #else ... #endif",
            "expected_output": "undefined",
        },
        quiz={
            "question": "#undef does?",
            "options": ["defines a macro", "removes a macro definition", "includes a file", "compiles code"], "correct": 1,
            "explanation": "#undef removes a macro definition.",
        },
        key_takeaways=[
            "#undef removes a macro",
            "Use #ifdef to test if defined",
            "Allows redefinition after undef",
        ],
        next_steps="C language complete.",
    ),
    _lesson(
        lesson_id="c-l12-04",
        theory=(
            "extern is used to declare functions and variables defined in another translation unit. "
            "For functions, extern is implicit; for variables it is required to avoid redefinition."
        ),
        analogy=(
            "extern is like a signpost saying \"this thing lives over there,\" not the thing itself."
        ),
        sections=[
            {
                "heading": "extern variable",
                "body": "// file1.c: int count = 0;\n// file2.c: extern int count;"
            },
        ],
        code_example=_code(
            '// file1.c\nint count = 0;\n// file2.c\nextern int count;\n#include <stdio.h>\nint main() { printf("%d\\n", count); return 0; }'
        ),
        common_mistakes=[
            {"mistake": "Defining the variable in both files", "fix": "Define in one file, extern-declare in others."},
        ],
        exercise={
            "description": "Write extern int count; declaration for a variable defined in file1.c.",
            "starter_code": "// file2.c\n// TODO extern\nint main() { return 0; }",
            "hints": "extern int count;",
            "expected_output": "(declaration)",
        },
        quiz={
            "question": "extern for variables is?",
            "options": ["a definition", "a declaration", "both", "neither"], "correct": 1,
            "explanation": "extern int x; declares x exists elsewhere without defining storage.",
        },
        key_takeaways=[
            "extern declares cross-file symbols",
            "Define once, declare extern elsewhere",
            "Functions are extern by default",
        ],
        next_steps="C language complete.",
    ),
    _lesson(
        lesson_id="c-l13-04",
        theory=(
            "The complement operator ~ flips all bits. ~0 is all-ones (-1 in two's complement). "
            "Use ~ to create masks: ~0 creates a mask of all 1s."
        ),
        analogy=(
            "~ is like a photo negative — every bit flips."
        ),
        sections=[
            {
                "heading": "Bit complement",
                "body": "unsigned mask = ~0;  // all bits 1\nunsigned m = mask & 0xFF;  // low byte"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            'int main() {\n'
            '    unsigned x = 0b1010;\n'
            '    printf("%u\\n", ~x);\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Expecting ~x to be positive", "fix": "~x on signed int can be negative (two's complement)."},
        ],
        exercise={
            "description": "Print ~0b1010 as unsigned.",
            "starter_code": '#include <stdio.h>\nint main() {\n    unsigned x = 0b1010;\n    // TODO\n    return 0;\n}',
            "hints": "printf(\"%u\\n\", ~x);",
            "expected_output": "4294967285",
        },
        quiz={
            "question": "~0 as unsigned is?",
            "options": ["0", "all bits 1", "1", "undefined"], "correct": 1,
            "explanation": "~0 flips all bits of 0 to 1.",
        },
        key_takeaways=[
            "~ flips every bit",
            "~0 is all-ones mask",
            "Watch signed vs unsigned",
        ],
        next_steps="C language complete.",
    ),
    _lesson(
        lesson_id="c-l14-05",
        theory=(
            "Getopt-style argument parsing loops over argv using argc, handling options like -o, -v, "
            "and treating non-option strings as operands."
        ),
        analogy=(
            "Argument parsing is like sorting mail — options go one way, operands another."
        ),
        sections=[
            {
                "heading": "Simple option loop",
                "body": "for (int i = 1; i < argc; i++) {\n    if (argv[i][0] == '-') handle_option(argv[i]);\n    else process_operand(argv[i]);\n}"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            'int main(int argc, char *argv[]) {\n'
            '    for (int i = 1; i < argc; i++) {\n'
            '        if (argv[i][0] == \"-\") printf("opt: %s\\n", argv[i]);\n'
            '        else printf("arg: %s\\n", argv[i]);\n'
            '    }\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Accessing argv[i][1] without checking length", "fix": "Check argv[i][0] == '-' and string length."},
        ],
        exercise={
            "description": "Loop argv, print options and operands separately.",
            "starter_code": '#include <stdio.h>\nint main(int argc, char *argv[]) {\n    for (int i = 1; i < argc; i++) {\n        // TODO\n    }\n    return 0;\n}',
            "hints": "if (argv[i][0] == '-') ... else ...",
            "expected_output": "(depends on args)",
        },
        quiz={
            "question": "argv loop starts at index?",
            "options": ["0", "1", "argc", "2"], "correct": 1,
            "explanation": "argv[0] is the program name; user args start at index 1.",
        },
        key_takeaways=[
            "argv[0] is program name",
            "Loop from i=1 for user args",
            "Distinguish options from operands",
        ],
        next_steps="C language complete.",
    ),
    _lesson(
        lesson_id="c-l15-05",
        theory=(
            "strerror(errno) returns a human-readable string for the error code in errno. "
            "Include <string.h> and <errno.h>."
        ),
        analogy=(
            "strerror is like translating an error code into plain English."
        ),
        sections=[
            {
                "heading": "strerror",
                "body": "if (f == NULL) { fprintf(stderr, \"Error: %s\\n\", strerror(errno)); }"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            '#include <errno.h>\n'
            '#include <string.h>\n'
            'int main() {\n'
            '    FILE *f = fopen("nope.txt", "r");\n'
            '    if (f == NULL) fprintf(stderr, "%s\\n", strerror(errno));\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Using errno without including <errno.h>", "fix": "Include <errno.h> for errno."},
        ],
        exercise={
            "description": "Open nope.txt, print strerror(errno) on failure.",
            "starter_code": '#include <stdio.h>\n#include <errno.h>\n#include <string.h>\nint main() {\n    FILE *f = fopen("nope.txt", "r");\n    // TODO\n    return 0;\n}',
            "hints": "if (f == NULL) fprintf(stderr, \"%s\\n\", strerror(errno));",
            "expected_output": "No such file or directory",
        },
        quiz={
            "question": "strerror returns?",
            "options": ["error code", "error message string", "file name", "line number"], "correct": 1,
            "explanation": "strerror(errno) returns a descriptive error message.",
        },
        key_takeaways=[
            "strerror(errno) gives message string",
            "Include <errno.h> and <string.h>",
            "Print to stderr for errors",
        ],
        next_steps="C language complete.",
    ),
    _lesson(
        lesson_id="c-l16-05",
        theory=(
            "A Sudoku row validator checks that a 9-element array contains digits 1-9 with no repeats. "
            "Use a boolean seen[10] array to track which digits appeared."
        ),
        analogy=(
            "Validating Sudoku is like checking a guest list — each name should appear once."
        ),
        sections=[
            {
                "heading": "Row validator",
                "body": "int seen[10] = {0};\nfor (int i = 0; i < 9; i++) {\n    if (row[i] < 1 || row[i] > 9 || seen[row[i]]) return 0;\n    seen[row[i]] = 1;\n}"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            'int valid_row(int row[9]) {\n'
            '    int seen[10] = {0};\n'
            '    for (int i = 0; i < 9; i++) {\n'
            '        if (row[i] < 1 || row[i] > 9 || seen[row[i]]) return 0;\n'
            '        seen[row[i]] = 1;\n    }\n'
            '    return 1;\n'
            '}\n'
            'int main() {\n'
            '    int r[9] = {5,3,4,6,7,8,9,1,2};\n'
            '    printf("%d\\n", valid_row(r));\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Not checking digit range 1-9", "fix": "Verify each digit is 1-9 before checking seen."},
        ],
        exercise={
            "description": "Write valid_row checking digits 1-9 no repeats; test with 1-9 in order.",
            "starter_code": '#include <stdio.h>\nint valid_row(int row[9]) {\n    // TODO\n}\nint main() {\n    int r[9] = {5,3,4,6,7,8,9,1,2};\n    // TODO\n    return 0;\n}',
            "hints": "int seen[10] = {0};\ncheck range and seen[]",
            "expected_output": "1",
        },
        quiz={
            "question": "seen[] tracks?",
            "options": ["which digits appeared", "sum of digits", "row index", "file position"], "correct": 0,
            "explanation": "seen[d] = 1 means digit d has appeared.",
        },
        key_takeaways=[
            "Use seen[] to detect duplicates",
            "Validate range 1-9",
            "Return 1 valid, 0 invalid",
        ],
        next_steps="C language complete.",
    ),
    _lesson(
        lesson_id="c-l16-06",
        theory=(
            "A word counter reads characters until EOF, counting a word on transitions from whitespace "
            "to non-whitespace using in_word flag."
        ),
        analogy=(
            "Counting words is like counting groups of people separated by gaps."
        ),
        sections=[
            {
                "heading": "Word counter",
                "body": "int c, words = 0, in_word = 0;\nwhile ((c = getchar()) != EOF) {\n    if (c == ' ' || c == '\\n' || c == '\\t') in_word = 0;\n    else if (!in_word) { in_word = 1; words++; }\n}"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            'int main() {\n'
            '    int c, words = 0, in_word = 0;\n'
            '    while ((c = getchar()) != EOF) {\n'
            '        if (c == \' \' || c == \'\\n\' || c == \'\\t\') in_word = 0;\n'
            '        else if (!in_word) { in_word = 1; words++; }\n'
            '    }\n'
            '    printf("%d\\n", words);\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Counting every non-space char as a word", "fix": "Count only the transition into a word."},
        ],
        exercise={
            "description": "Count words in input using getchar and in_word flag.",
            "starter_code": '#include <stdio.h>\nint main() {\n    int c, words = 0, in_word = 0;\n    // TODO\n    return 0;\n}',
            "hints": "getchar() loop, whitespace flag, count transitions",
            "expected_output": "(word count)",
        },
        quiz={
            "question": "in_word flag tracks?",
            "options": ["inside a word", "total words", "line number", "char count"], "correct": 0,
            "explanation": "in_word is 1 while inside a word, 0 between words.",
        },
        key_takeaways=[
            "Detect word boundaries via transitions",
            "getchar reads until EOF",
            "Count once per word start",
        ],
        next_steps="C language complete.",
    ),
    _lesson(
        lesson_id="c-l16-07",
        theory=(
            "A line reverser reads a line with fgets, then prints it backwards by indexing from the end. "
            "fgets includes the newline, so account for it."
        ),
        analogy=(
            "Reversing a line is like reading a sentence from right to left."
        ),
        sections=[
            {
                "heading": "Reverse line",
                "body": "char buf[100];\nfgets(buf, 100, stdin);\nint len = strlen(buf);\nfor (int i = len - 1; i >= 0; i--) putchar(buf[i]);"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            '#include <string.h>\n'
            'int main() {\n'
            '    char buf[100];\n'
            '    if (fgets(buf, 100, stdin)) {\n'
            '        int len = strlen(buf);\n'
            '        for (int i = len - 1; i >= 0; i--)\n'
            '            putchar(buf[i]);\n'
            '    }\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Forgetting fgets keeps the newline", "fix": "The newline is part of buf; it prints first when reversed."},
        ],
        exercise={
            "description": "Read a line with fgets and print it reversed.",
            "starter_code": '#include <stdio.h>\n#include <string.h>\nint main() {\n    char buf[100];\n    // TODO\n    return 0;\n}',
            "hints": "fgets(buf, 100, stdin);\nloop from len-1 down to 0",
            "expected_output": "(reversed input)",
        },
        quiz={
            "question": "fgets reads up to?",
            "options": ["n-1 chars", "n chars", "whole file", "one word"], "correct": 0,
            "explanation": "fgets reads at most n-1 chars plus null terminator.",
        },
        key_takeaways=[
            "fgets reads a line with newline",
            "Index backwards to reverse",
            "fgets limit is n-1 chars",
        ],
        next_steps="C language complete.",
    ),
    _lesson(
        lesson_id="c-l16-09",
        theory=(
            "enum defines a set of named integer constants. By default they start at 0 and increment. "
            "Use enums for related constants like days, states, or error codes.",
        ),
        analogy=(
            "An enum is like a numbered menu — each item has a name and a fixed number."
        ),
        sections=[
            {
                "heading": "enum",
                "body": "enum Status { PENDING, OK, FAILED };\nenum Status s = OK;"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            'enum Status { PENDING, OK, FAILED };\n'
            'int main() {\n'
            '    enum Status s = OK;\n'
            '    printf("%d\\n", s);\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Assuming enum starts at 1", "fix": "Enum constants start at 0 unless specified."},
        ],
        exercise={
            "description": "Define enum Day {MON,TUE,WED,THU,FRI}; print WED.",
            "starter_code": '#include <stdio.h>\n// TODO enum Day\nint main() {\n    // TODO\n    return 0;\n}',
            "hints": "enum Day {MON,TUE,WED,THU,FRI};\nprintf(\"%d\\n\", WED);",
            "expected_output": "2",
        },
        quiz={
            "question": "enum constants start at?",
            "options": ["1", "0", "10", "undefined"], "correct": 1,
            "explanation": "Enum constants default to 0, 1, 2, ...",
        },
        key_takeaways=[
            "enum defines named integer constants",
            "Defaults start at 0",
            "Use for related states/options",
        ],
        next_steps="C language complete.",
    ),
    _lesson(
        lesson_id="c-l16-10",
        theory=(
            "Variadic functions accept a variable number of arguments using <stdarg.h>: va_list, "
            "va_start, va_arg, va_end. printf is a variadic function."
        ),
        analogy=(
            "Variadic functions are like a tray that holds any number of dishes."
        ),
        sections=[
            {
                "heading": "Variadic sum",
                "body": "int sum(int count, ...) {\n    va_list ap;\n    va_start(ap, count);\n    int total = 0;\n    for (int i = 0; i < count; i++) total += va_arg(ap, int);\n    va_end(ap);\n    return total;\n}"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            '#include <stdarg.h>\n'
            'int sum(int count, ...) {\n'
            '    va_list ap;\n    va_start(ap, count);\n    int total = 0;\n'
            '    for (int i = 0; i < count; i++) total += va_arg(ap, int);\n'
            '    va_end(ap);\n    return total;\n'
            '}\n'
            'int main() { printf("%d\\n", sum(3, 1, 2, 3)); return 0; }'
        ),
        common_mistakes=[
            {"mistake": "Forgetting va_end", "fix": "Always call va_end after va_start."},
        ],
        exercise={
            "description": "Write sum(count, ...) and call sum(3, 1, 2, 3).",
            "starter_code": '#include <stdio.h>\n#include <stdarg.h>\nint sum(int count, ...) {\n    // TODO\n}\nint main() { printf("%d\\n", sum(3, 1, 2, 3)); return 0; }',
            "hints": "va_list ap; va_start(ap, count);\nloop va_arg(ap, int);\nva_end(ap);",
            "expected_output": "6",
        },
        quiz={
            "question": "va_arg retrieves?",
            "options": ["next argument", "all arguments", "first argument", "count"], "correct": 0,
            "explanation": "va_arg gets the next argument of the specified type.",
        },
        key_takeaways=[
            "<stdarg.h> for variadic functions",
            "va_start/va_arg/va_end",
            "Always call va_end",
        ],
        next_steps="C language complete.",
    ),
    _lesson(
        lesson_id="c-l16-11",
        theory=(
            "qsort from <stdlib.h> sorts an array using a comparison function pointer you provide. "
            "It works on any type because it operates on raw bytes (void *)."
        ),
        analogy=(
            "qsort is like a sorting machine where you provide the comparison rule."
        ),
        sections=[
            {
                "heading": "qsort with comparator",
                "body": "int cmp(const void *a, const void *b) {\n    return (*(int*)a - *(int*)b);\n}\nqsort(arr, n, sizeof(int), cmp);"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            '#include <stdlib.h>\n'
            'int cmp(const void *a, const void *b) {\n'
            '    return (*(int*)a - *(int*)b);\n'
            '}\n'
            'int main() {\n'
            '    int arr[4] = {3, 1, 4, 2};\n'
            '    qsort(arr, 4, sizeof(int), cmp);\n'
            '    for (int i = 0; i < 4; i++) printf("%d ", arr[i]);\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Casting void* incorrectly", "fix": "Cast to (int*) then dereference."},
        ],
        exercise={
            "description": "Sort {3,1,4,2} with qsort and print.",
            "starter_code": '#include <stdio.h>\n#include <stdlib.h>\nint cmp(const void *a, const void *b) {\n    // TODO\n}\nint main() {\n    int arr[4] = {3, 1, 4, 2};\n    // TODO\n    return 0;\n}',
            "hints": "return (*(int*)a - *(int*)b);\nqsort(arr, 4, sizeof(int), cmp);",
            "expected_output": "1 2 3 4",
        },
        quiz={
            "question": "qsort comparison returns?",
            "options": ["bool", "negative/zero/positive", "always 1", "index"], "correct": 1,
            "explanation": "Comparator returns <0, 0, or >0 for ordering.",
        },
        key_takeaways=[
            "qsort uses a function pointer comparator",
            "Operates on void * (any type)",
            "Pass element size",
        ],
        next_steps="C language complete.",
    ),
    _lesson(
        lesson_id="c-l16-12",
        theory=(
            "A self-referential struct contains a pointer to its own type. This is the foundation of "
            "linked lists and trees. struct Node { int data; struct Node *next; };"
        ),
        analogy=(
            "A self-referential struct is like a chain — each link points to the next link."
        ),
        sections=[
            {
                "heading": "Linked list node",
                "body": "struct Node { int data; struct Node *next; };\nstruct Node *head = NULL;"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            'struct Node { int data; struct Node *next; };\n'
            'int main() {\n'
            '    struct Node n1 = {10, NULL};\n'
            '    struct Node n2 = {20, &n1};\n'
            '    printf("%d\\n", n2.next->data);\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Forgetting to initialize next to NULL", "fix": "Always set next = NULL for the last node."},
        ],
        exercise={
            "description": "Create two nodes where n2.next points to n1, print n2.next->data.",
            "starter_code": '#include <stdio.h>\nstruct Node { int data; struct Node *next; };\nint main() {\n    struct Node n1 = {10, NULL};\n    // TODO n2\n    return 0;\n}',
            "hints": "struct Node n2 = {20, &n1};\nprintf(\"%d\\n\", n2.next->data);",
            "expected_output": "10",
        },
        quiz={
            "question": "Self-referential struct contains?",
            "options": ["pointer to same type", "array of same type", "copy of itself", "nothing"], "correct": 0,
            "explanation": "A pointer to the same struct type enables linked structures.",
        },
        key_takeaways=[
            "Self-referential struct has pointer to own type",
            "Foundation of linked lists and trees",
            "Initialize next to NULL",
        ],
        next_steps="C language complete.",
    ),
    _lesson(
        lesson_id="c-l16-13",
        theory=(
            "Binary file I/O uses fopen with \"rb\"/\"wb\" modes and fread/fwrite to read/write raw bytes. "
            "Useful for saving structs or non-text data."
        ),
        analogy=(
            "Binary mode reads/writes exact bytes without text translation."
        ),
        sections=[
            {
                "heading": "Write/read binary",
                "body": "FILE *f = fopen(\"data.bin\", \"wb\");\nfwrite(&x, sizeof(x), 1, f);\nfclose(f);"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            'int main() {\n'
            '    int x = 42;\n'
            '    FILE *f = fopen("data.bin", "wb");\n'
            '    fwrite(&x, sizeof(x), 1, f);\n'
            '    fclose(f);\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Using text mode for binary data", "fix": "Use \"rb\"/\"wb\" for binary files."},
        ],
        exercise={
            "description": "Write int x=42 to data.bin in binary mode.",
            "starter_code": '#include <stdio.h>\nint main() {\n    int x = 42;\n    FILE *f = NULL;\n    // TODO\n    return 0;\n}',
            "hints": "f = fopen(\"data.bin\", \"wb\");\nfwrite(&x, sizeof(x), 1, f);\nfclose(f);",
            "expected_output": "(writes binary)",
        },
        quiz={
            "question": "Binary write mode is?",
            "options": ["\"w\"", "\"wb\"", "\"bt\"", "\"x\""], "correct": 1,
            "explanation": "\"wb\" opens for writing in binary mode.",
        },
        key_takeaways=[
            "Use \"rb\"/\"wb\" for binary files",
            "fwrite/fread handle raw bytes",
            "sizeof gives byte count",
        ],
        next_steps="C language complete.",
    ),
    _lesson(
        lesson_id="c-l16-08",
        theory=(
            "A prime checker tests divisibility up to sqrt(n). If no divisor found, n is prime. "
            "Handle n < 2 as non-prime."
        ),
        analogy=(
            "Checking primality is like testing if a number can be evenly split into groups."
        ),
        sections=[
            {
                "heading": "Prime check",
                "body": "int is_prime(int n) {\n    if (n < 2) return 0;\n    for (int i = 2; i*i <= n; i++)\n        if (n % i == 0) return 0;\n    return 1;\n}"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            'int is_prime(int n) {\n'
            '    if (n < 2) return 0;\n'
            '    for (int i = 2; i*i <= n; i++)\n'
            '        if (n % i == 0) return 0;\n'
            '    return 1;\n'
            '}\n'
            'int main() {\n'
            '    printf("%d\\n", is_prime(17));\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Looping to n instead of sqrt(n)", "fix": "Loop while i*i <= n for efficiency."},
        ],
        exercise={
            "description": "Write is_prime; test 17 (prime) and 1 (not).",
            "starter_code": '#include <stdio.h>\nint is_prime(int n) {\n    // TODO\n}\nint main() {\n    printf("%d\\n", is_prime(17));\n    return 0;\n}',
            "hints": "if n<2 return 0;\nloop i*i <= n, check n%i",
            "expected_output": "1",
        },
        quiz={
            "question": "Loop condition for prime check?",
            "options": ["i < n", "i*i <= n", "i <= n/2", "i > n"], "correct": 1,
            "explanation": "i*i <= n checks up to sqrt(n) without floating point.",
        },
        key_takeaways=[
            "n < 2 is not prime",
            "Check divisors up to sqrt(n)",
            "Return 1 prime, 0 not",
        ],
        next_steps="C language complete.",
    ),
]))
