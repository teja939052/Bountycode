"""Hand-crafted lesson content for C.

Lesson ID format: c-lXX-XX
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

HAND_CRAFTED_C_LESSONS: dict[str, dict[str, Any]] = {}


HAND_CRAFTED_C_LESSONS.update(dict([
        _lesson(
            lesson_id="c-l07-06",
            theory=(
                "A const pointer (int * const p) cannot be reassigned but the value it points to can change. A pointer to const (const int *p) cannot change the value but can be reassigned.",
            ),
            analogy=(
                "const pointer is like a fixed address written in ink; pointer-to-const is like a read-only file.",
            ),
            sections=[
            {
                "heading": "const pointer vs pointer-to-const",
                "body": (
                    "int x = 5, y = 10;\nint * const p = &x;  // p fixed\nconst int *q = &x;  // *q read-only\nq = &y;  // ok: reassign q",
                ),
            },
        ],
        code_example=_code(
            """
#include <stdio.h>
int main() {
    int x = 5, y = 10;
    int * const p = &x;
    const int *q = &x;
    q = &y;
    printf("%d\n", *q);
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Confusing int * const p with const int * p", "fix": 
"Read right-to-left: const binds to what's on its left."},
        ],
        exercise={
            "description": "Declare const int *p and show it can be reassigned but not used to change the value.",
            "starter_code": (
                """
#include <stdio.h>
int main() {
    int x = 5, y = 10;
    const int *p = &x;
    // TODO: p = &y;
    // TODO: print *p
    return 0;
}
""",
            ),
            "hints": "p = &y;\nprintf(\"%d\\n\", *p);",
            "expected_output": "10",
        },
        quiz={
            "question": "const int *p means?",
            "options": [
                "p is const",
                "*p is const",
                "both",
                "neither",
            ],
            "correct": 1,
            "explanation": "const applies to the pointed-to value, not the pointer.",
        },
        key_takeaways=[
            "const right of * = const pointer",
            "const left of * = const value",
            "Read declaration right-to-left",
        ],
            next_steps="Learn arrays of pointers.",
        ),
        _lesson(
            lesson_id="c-l07-07",
            theory=(
                "An array of pointers holds multiple addresses. Common use: array of C-strings (char *[]), where each element points to a string literal.",
            ),
            analogy=(
                "An array of pointers is like a contact list \u2014 each entry holds an address, not the person themselves.",
            ),
            sections=[
            {
                "heading": "Array of pointers",
                "body": (
                    "char *names[] = {\"Ada\", \"Bob\", \"Carol\"};\nprintf(\"%s\\n\", names[1]);  // Bob",
                ),
            },
        ],
        code_example=_code(
            """
#include <stdio.h>
int main() {
    char *names[] = {"Ada", "Bob", "Carol"};
    printf("%s\n", names[1]);
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Modifying string literals via the array", "fix": 
"String literals are read-only; don't write through char * to them."},
        ],
        exercise={
            "description": "Declare char *names[] with 3 names and print the second.",
            "starter_code": (
                """
#include <stdio.h>
int main() {
    char *names[] = {"Ada", "Bob", "Carol"};
    // TODO
    return 0;
}
""",
            ),
            "hints": "printf(\"%s\\n\", names[1]);",
            "expected_output": "Bob",
        },
        quiz={
            "question": "names[1] is?",
            "options": [
                "a char",
                "a char* (address)",
                "an int",
                "a string copy",
            ],
            "correct": 1,
            "explanation": "names[1] is a pointer to the string \"Bob\".",
        },
        key_takeaways=[
            "Array of pointers holds addresses",
            "Commonly used for string arrays",
            "String literals are read-only",
        ],
            next_steps="Learn pointers to pointers.",
        ),
        _lesson(
            lesson_id="c-l07-08",
            theory=(
                "A pointer to pointer (int **p) stores the address of another pointer. Used for dynamic 2D arrays and modifying pointer variables inside functions.",
            ),
            analogy=(
                "A pointer to pointer is like an address book that holds the address of another address book.",
            ),
            sections=[
            {
                "heading": "Pointer to pointer",
                "body": (
                    "int x = 5;\nint *p = &x;\nint **pp = &p;\nprintf(\"%d\\n\", **pp);  // 5",
                ),
            },
        ],
        code_example=_code(
            """
#include <stdio.h>
int main() {
    int x = 5;
    int *p = &x;
    int **pp = &p;
    printf("%d\n", **pp);
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Forgetting one level of dereference", "fix": 
"Count the *: **pp dereferences twice to reach x."},
        ],
        exercise={
            "description": "Declare int **pp pointing to p pointing to x, print **pp.",
            "starter_code": (
                """
#include <stdio.h>
int main() {
    int x = 5;
    int *p = &x;
    // TODO int **pp = &p;
    // TODO print **pp
    return 0;
}
""",
            ),
            "hints": "int **pp = &p;\nprintf(\"%d\\n\", **pp);",
            "expected_output": "5",
        },
        quiz={
            "question": "**pp gives?",
            "options": [
                "address of p",
                "value of x",
                "address of x",
                "value of p",
            ],
            "correct": 1,
            "explanation": "**pp follows p to reach x's value.",
        },
        key_takeaways=[
            "int ** is pointer to pointer",
            "** dereferences twice",
            "Used for dynamic 2D arrays",
        ],
            next_steps="Learn dynamic 2D arrays.",
        ),
        _lesson(
            lesson_id="c-l07-09",
            theory=(
                "A dynamic 2D array is an array of pointers, each pointing to a row allocated separately. Allocate rows with malloc, free each row then the array of pointers.",
            ),
            analogy=(
                "A dynamic 2D array is like a building where each floor is a separate storage unit you rent individually.",
            ),
            sections=[
            {
                "heading": "Dynamic 2D array allocation",
                "body": (
                    "int **m = malloc(rows * sizeof(int *));\nfor (int i = 0; i < rows; i++) m[i] = malloc(cols * sizeof(int));",
                ),
            },
        ],
        code_example=_code(
            """
#include <stdio.h>
#include <stdlib.h>
int main() {
    int rows = 2, cols = 3;
    int **m = malloc(rows * sizeof(int *));
    for (int i = 0; i < rows; i++) m[i] = malloc(cols * sizeof(int));
    m[0][0] = 1;
    printf("%d\n", m[0][0]);
    for (int i = 0; i < rows; i++) free(m[i]);
    free(m);
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Forgetting to free each row before freeing the row array", "fix": 
"Free rows first, then the array of row pointers."},
        ],
        exercise={
            "description": "Allocate a 2x3 dynamic 2D array, set m[0][0]=1, print, free all.",
            "starter_code": (
                """
#include <stdio.h>
#include <stdlib.h>
int main() {
    int rows = 2, cols = 3;
    // TODO int **m = ...
    // TODO allocate rows
    // TODO free
    return 0;
}
""",
            ),
            "hints": "m[0][0] = 1;\nprintf(\"%d\\n\", m[0][0]);",
            "expected_output": "1",
        },
        quiz={
            "question": "Free order for dynamic 2D array?",
            "options": [
                "rows then array",
                "array then rows",
                "random",
                "never",
            ],
            "correct": 0,
            "explanation": "Free each row, then free the array of pointers, to avoid leaks.",
        },
        key_takeaways=[
            "Dynamic 2D = array of row pointers",
            "malloc each row",
            "Free rows, then row array",
        ],
            next_steps="Learn function pointers for callbacks.",
        ),
        _lesson(
            lesson_id="c-l07-10",
            theory=(
                "Function pointers enable callbacks \u2014 passing a function to another function to customize behavior, like qsort's comparison function.",
            ),
            analogy=(
                "A callback is like leaving your phone number with a service so they can call you back when ready.",
            ),
            sections=[
            {
                "heading": "Function pointer callback",
                "body": (
                    "int cmp(int a, int b) { return a - b; }\nvoid apply(int (*f)(int,int), int x, int y) { printf(\"%d\\n\", f(x, y)); }",
                ),
            },
        ],
        code_example=_code(
            """
#include <stdio.h>
int cmp(int a, int b) { return a + b; }
void apply(int (*f)(int, int), int x, int y) { printf("%d\n", f(x, y)); }
int main() { apply(cmp, 10, 3); return 0; }
""",
        ),
        common_mistakes=[
            {"mistake": 
"Mismatched function pointer signature", "fix": 
"The callback's parameter and return types must match exactly."},
        ],
        exercise={
            "description": "Write apply() taking a function pointer, call it with cmp(10, 3).",
            "starter_code": (
                """
#include <stdio.h>
int cmp(int a, int b) { return a + b; }
// TODO void apply(...)
int main() { apply(cmp, 10, 3); return 0; }
""",
            ),
            "hints": "printf(\"%d\\n\", f(x, y));",
            "expected_output": "13",
        },
        quiz={
            "question": "A callback is?",
            "options": [
                "a function passed to another function",
                "a loop",
                "a struct",
                "a macro",
            ],
            "correct": 0,
            "explanation": "A callback is a function passed as an argument to be invoked later.",
        },
        key_takeaways=[
            "Function pointers enable callbacks",
            "Signatures must match",
            "Used by qsort and event handlers",
        ],
            next_steps="Learn structures deeply.",
        ),
        _lesson(
            lesson_id="c-l08-06",
            theory=(
                "Nested structs let one struct contain another struct as a member. Access with chained dots: outer.inner.member.",
            ),
            analogy=(
                "A nested struct is like a folder inside a folder \u2014 organize related data hierarchically.",
            ),
            sections=[
            {
                "heading": "Nested struct",
                "body": (
                    "struct Date { int d, m, y; };\nstruct Person { char name[20]; struct Date dob; };",
                ),
            },
        ],
        code_example=_code(
            """
#include <stdio.h>
struct Date { int d, m, y; };
struct Person { char name[20]; struct Date dob; };
int main() {
    struct Person p = {"Ada", {10, 12, 1995}};
    printf("%d\n", p.dob.y);
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Missing braces for nested struct initializer", "fix": 
"Use {{...}} for nested struct initialization."},
        ],
        exercise={
            "description": "Create Person with nested Date dob={10,12,1995}, print dob.y.",
            "starter_code": (
                """
#include <stdio.h>
struct Date { int d, m, y; };
struct Person { char name[20]; struct Date dob; };
int main() {
    struct Person p = {"Ada", {10, 12, 1995}};
    // TODO
    return 0;
}
""",
            ),
            "hints": "printf(\"%d\\n\", p.dob.y);",
            "expected_output": "1995",
        },
        quiz={
            "question": "Access nested member?",
            "options": [
                "p.dob.y",
                "p.y.dob",
                "p->dob.y",
                "p.dob->y",
            ],
            "correct": 0,
            "explanation": "Chain dots from outer to inner member.",
        },
        key_takeaways=[
            "Nested structs contain other structs",
            "Chain dots: outer.inner.member",
            "Use {{...}} to initialize",
        ],
            next_steps="Learn struct padding and alignment.",
        ),
        _lesson(
            lesson_id="c-l08-07",
            theory=(
                "Struct padding inserts unused bytes between members to align them to address boundaries for performance. sizeof(struct) may be larger than the sum of member sizes.",
            ),
            analogy=(
                "Struct padding is like empty slots on a shelf so each item sits at a preferred position.",
            ),
            sections=[
            {
                "heading": "Struct padding",
                "body": (
                    "struct S { char c; int i; };\n// sizeof(S) is likely 8, not 5, due to padding",
                ),
            },
        ],
        code_example=_code(
            """
#include <stdio.h>
struct S { char c; int i; };
int main() {
    printf("%zu\n", sizeof(struct S));
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Assuming sizeof equals sum of members", "fix": 
"Alignment padding can add bytes; order members by size to minimize."},
        ],
        exercise={
            "description": "Print sizeof of a struct with char and int.",
            "starter_code": (
                """
#include <stdio.h>
struct S { char c; int i; };
int main() {
    // TODO
    return 0;
}
""",
            ),
            "hints": "printf(\"%zu\\n\", sizeof(struct S));",
            "expected_output": "8",
        },
        quiz={
            "question": "Why does struct padding exist?",
            "options": [
                "save memory",
                "alignment/performance",
                "hide data",
                "compile faster",
            ],
            "correct": 1,
            "explanation": "Padding aligns members to their natural address boundaries for CPU efficiency.",
        },
        key_takeaways=[
            "Padding aligns members",
            "sizeof may exceed sum of members",
            "Order large members first to reduce padding",
        ],
            next_steps="Learn bit-fields.",
        ),
        _lesson(
            lesson_id="c-l08-08",
            theory=(
                "Bit-fields let you specify the exact number of bits for a struct member, e.g., unsigned int flag:1; to pack booleans tightly.",
            ),
            analogy=(
                "Bit-fields are like tiny drawers sized exactly for what they hold \u2014 no wasted space.",
            ),
            sections=[
            {
                "heading": "Bit-fields",
                "body": (
                    "struct Flags { unsigned int a:1; unsigned int b:1; unsigned int c:1; };",
                ),
            },
        ],
        code_example=_code(
            """
#include <stdio.h>
struct Flags { unsigned int a:1; unsigned int b:1; unsigned int c:1; };
int main() {
    struct Flags f = {1, 0, 1};
    printf("%d\n", f.a);
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Taking the address of a bit-field", "fix": 
"You cannot use & on a bit-field member."},
        ],
        exercise={
            "description": "Define Flags with three 1-bit fields, set a=1,b=0,c=1, print f.a.",
            "starter_code": (
                """
#include <stdio.h>
struct Flags { unsigned int a:1; unsigned int b:1; unsigned int c:1; };
int main() {
    struct Flags f;
    // TODO f = {1, 0, 1};
    // TODO print f.a
    return 0;
}
""",
            ),
            "hints": "f = (struct Flags){1, 0, 1};\nprintf(\"%d\\n\", f.a);",
            "expected_output": "1",
        },
        quiz={
            "question": "unsigned int a:1 means?",
            "options": [
                "a uses 1 byte",
                "a uses 1 bit",
                "a is 1",
                "a is unsigned",
            ],
            "correct": 1,
            "explanation": ":1 allocates exactly 1 bit for member a.",
        },
        key_takeaways=[
            "Bit-fields pack data tightly",
            "Cannot take address of bit-field",
            "Useful for flags and hardware registers",
        ],
            next_steps="Learn dynamic memory deeply.",
        ),
        _lesson(
            lesson_id="c-l09-04",
            theory=(
                "Memory leaks happen when allocated memory is never freed. Long-running programs with leaks eventually run out of memory. Always pair malloc with free.",
            ),
            analogy=(
                "A memory leak is like filling buckets with water and never emptying them \u2014 eventually you run out of buckets.",
            ),
            sections=[
            {
                "heading": "Memory leak",
                "body": (
                    "for (int i = 0; i < 1000; i++) {\n    int *p = malloc(100 * sizeof(int));\n    // missing free(p)\n}",
                ),
            },
        ],
        code_example=_code(
            """
#include <stdlib.h>
int main() {
    for (int i = 0; i < 1000; i++) {
        int *p = malloc(100 * sizeof(int));
        free(p);
    }
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Forgetting free inside a loop", "fix": 
"Free every malloc within the same scope or pass ownership clearly."},
        ],
        exercise={
            "description": "Write a loop that mallocs and frees 1000 times correctly.",
            "starter_code": (
                """
#include <stdlib.h>
int main() {
    for (int i = 0; i < 1000; i++) {
        // TODO
    }
    return 0;
}
""",
            ),
            "hints": "int *p = malloc(100 * sizeof(int));\nfree(p);",
            "expected_output": "(no output, no leak)",
        },
        quiz={
            "question": "Memory leak is?",
            "options": [
                "freed memory",
                "unfreed allocated memory",
                "stack overflow",
                "null pointer",
            ],
            "correct": 1,
            "explanation": "Allocated memory never freed leaks and wastes RAM.",
        },
        key_takeaways=[
            "Pair malloc with free",
            "Leaks accumulate over time",
            "Free in the same scope when possible",
        ],
            next_steps="Learn dangling pointers.",
        ),
        _lesson(
            lesson_id="c-l09-05",
            theory=(
                "A dangling pointer points to memory that has been freed. Using it is undefined behavior. Set pointers to NULL after freeing to avoid accidental use.",
            ),
            analogy=(
                "A dangling pointer is like holding a key to an apartment after you've moved out \u2014 the lock may have changed.",
            ),
            sections=[
            {
                "heading": "Dangling pointer",
                "body": (
                    "free(p);\np = NULL;  // avoid dangling\nif (p != NULL) { /* safe */ }",
                ),
            },
        ],
        code_example=_code(
            """
#include <stdio.h>
#include <stdlib.h>
int main() {
    int *p = malloc(sizeof(int));
    *p = 42;
    free(p);
    p = NULL;
    if (p == NULL) printf("safe\n");
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Using p after free without NULLing it", "fix": 
"Set p = NULL right after free(p) to make bugs visible."},
        ],
        exercise={
            "description": "malloc, free, set p=NULL, check p==NULL and print safe.",
            "starter_code": (
                """
#include <stdio.h>
#include <stdlib.h>
int main() {
    int *p = malloc(sizeof(int));
    free(p);
    // TODO p = NULL;
    // TODO
    return 0;
}
""",
            ),
            "hints": "p = NULL;\nif (p == NULL) printf(\"safe\\n\");",
            "expected_output": "safe",
        },
        quiz={
            "question": "After free(p), you should?",
            "options": [
                "reuse p",
                "set p = NULL",
                "ignore p",
                "delete p",
            ],
            "correct": 1,
            "explanation": "Setting p = NULL prevents accidental use of a dangling pointer.",
        },
        key_takeaways=[
            "Dangling pointers are undefined behavior",
            "NULL after free",
            "Don't use freed memory",
        ],
            next_steps="Learn file handling deeply.",
        ),
        _lesson(
            lesson_id="c-l09-06",
            theory=(
                "fopen returns NULL if the file cannot be opened (missing, permissions). Always check before using the FILE* to avoid a null-pointer dereference crash.",
            ),
            analogy=(
                "Checking fopen is like checking if a door actually opened before walking through.",
            ),
            sections=[
            {
                "heading": "fopen error check",
                "body": (
                    "FILE *f = fopen(\"data.txt\", \"r\");\nif (f == NULL) { perror(\"data.txt\"); return 1; }",
                ),
            },
        ],
        code_example=_code(
            """
#include <stdio.h>
int main() {
    FILE *f = fopen("missing.txt", "r");
    if (f == NULL) { perror("missing.txt"); return 1; }
    fclose(f);
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Using FILE* without NULL check", "fix": 
"Check fopen result before fprintf/fscanf/fclose."},
        ],
        exercise={
            "description": "Open missing.txt for read, perror on failure, return 1.",
            "starter_code": (
                """
#include <stdio.h>
int main() {
    FILE *f = fopen("missing.txt", "r");
    // TODO
    return 0;
}
""",
            ),
            "hints": "if (f == NULL) { perror(\"missing.txt\"); return 1; }",
            "expected_output": "(prints error, exits 1)",
        },
        quiz={
            "question": "fopen returns NULL when?",
            "options": [
                "always",
                "file cannot be opened",
                "file is empty",
                "never",
            ],
            "correct": 1,
            "explanation": "NULL means open failed \u2014 missing file or bad permissions.",
        },
        key_takeaways=[
            "Check fopen for NULL",
            "perror gives the reason",
            "Return error code on failure",
        ],
            next_steps="Learn preprocessor deeply.",
        ),
        _lesson(
            lesson_id="c-l11-03",
            theory=(
                "#ifdef / #ifndef conditionally compile code. Commonly used to include debug code only in debug builds: #ifdef DEBUG ... #endif.",
            ),
            analogy=(
                "Conditional compilation is like choosing which pages of a manual to print based on the reader.",
            ),
            sections=[
            {
                "heading": "Conditional compilation",
                "body": (
                    "#ifdef DEBUG\nprintf(\"debug: x=%d\\n\", x);\n#endif",
                ),
            },
        ],
        code_example=_code(
            """
#include <stdio.h>
#define DEBUG
int main() {
    int x = 5;
    #ifdef DEBUG
    printf("debug: x=%d\n", x);
    #endif
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Forgetting #endif", "fix": 
"Every #ifdef needs a matching #endif."},
        ],
        exercise={
            "description": "Wrap a debug printf in #ifdef DEBUG ... #endif.",
            "starter_code": (
                """
#include <stdio.h>
#define DEBUG
int main() {
    int x = 5;
    // TODO
    return 0;
}
""",
            ),
            "hints": "printf(\"debug: x=%d\\n\", x);",
            "expected_output": "debug: x=5",
        },
        quiz={
            "question": "#ifdef DEBUG checks?",
            "options": [
                "if DEBUG is defined",
                "if DEBUG equals 1",
                "if DEBUG is 0",
                "always",
            ],
            "correct": 0,
            "explanation": "#ifdef is true when the macro is defined, regardless of value.",
        },
        key_takeaways=[
            "#ifdef/#ifndef conditionally compile",
            "Match #ifdef with #endif",
            "Useful for debug builds",
        ],
            next_steps="Learn storage classes.",
        ),
        _lesson(
            lesson_id="c-l12-03",
            theory=(
                "register suggests the compiler store a variable in a CPU register for fast access. Modern compilers ignore it and decide themselves; you cannot take the address of a register variable.",
            ),
            analogy=(
                "register is like asking for a VIP parking spot \u2014 the compiler may or may not grant it.",
            ),
            sections=[
            {
                "heading": "register hint",
                "body": (
                    "register int i;\nfor (i = 0; i < 100; i++) sum += i;\n// &i is invalid",
                ),
            },
        ],
        code_example=_code(
            """
#include <stdio.h>
int main() {
    register int i;
    int sum = 0;
    for (i = 0; i < 10; i++) sum += i;
    printf("%d\n", sum);
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Taking address of register variable", "fix": 
"You cannot do &register_var."},
        ],
        exercise={
            "description": "Use register int in a loop, print the sum.",
            "starter_code": (
                """
#include <stdio.h>
int main() {
    register int i;
    int sum = 0;
    // TODO
    return 0;
}
""",
            ),
            "hints": "for (i = 0; i < 10; i++) sum += i;\nprintf(\"%d\\n\", sum);",
            "expected_output": "45",
        },
        quiz={
            "question": "Can you take & of register var?",
            "options": [
                "yes",
                "no",
                "only in main",
                "only globally",
            ],
            "correct": 1,
            "explanation": "Register variables may not have a memory address.",
        },
        key_takeaways=[
            "register is a hint to compiler",
            "Cannot & a register variable",
            "Compilers usually ignore it",
        ],
            next_steps="Learn bit manipulation.",
        ),
        _lesson(
            lesson_id="c-l13-03",
            theory=(
                "Bitmasking isolates or modifies specific bits. To test if bit n is set: (value & (1 << n)) != 0. To set bit n: value |= (1 << n).",
            ),
            analogy=(
                "A bitmask is like a stencil \u2014 it lets you see or paint only specific bits.",
            ),
            sections=[
            {
                "heading": "Bitmask test and set",
                "body": (
                    "unsigned flags = 0b0101;\nif (flags & (1 << 0)) printf(\"bit0 set\\n\");\nflags |= (1 << 2);",
                ),
            },
        ],
        code_example=_code(
            """
#include <stdio.h>
int main() {
    unsigned flags = 0b0101;
    if (flags & (1 << 0)) printf("bit0 set\n");
    flags |= (1 << 2);
    printf("%u\n", flags);
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Using wrong bit position", "fix": 
"Bit 0 is the least-significant (rightmost) bit."},
        ],
        exercise={
            "description": "Test bit 0 of 0b0101, set bit 2, print result.",
            "starter_code": (
                """
#include <stdio.h>
int main() {
    unsigned flags = 0b0101;
    // TODO test bit 0
    // TODO set bit 2
    // TODO print
    return 0;
}
""",
            ),
            "hints": "if (flags & (1 << 0)) printf(\"bit0 set\\n\");\nflags |= (1 << 2);\nprintf(\"%u\\n\", flags);",
            "expected_output": "bit0 set\n7",
        },
        quiz={
            "question": "1 << n means?",
            "options": [
                "bit n set",
                "divide by n",
                "multiply by n",
                "bit n clear",
            ],
            "correct": 0,
            "explanation": "1 << n produces a value with only bit n set (2^n).",
        },
        key_takeaways=[
            "value & (1<<n) tests bit n",
            "value |= (1<<n) sets bit n",
            "Bit 0 is LSB",
        ],
            next_steps="Learn command-line arguments.",
        ),
        _lesson(
            lesson_id="c-l14-03",
            theory=(
                "Validate argc before accessing argv. argc is at least 1 (program name). argv[argc] is guaranteed NULL.",
            ),
            analogy=(
                "Validating argc is like checking how many arguments were handed to you before reading them.",
            ),
            sections=[
            {
                "heading": "argc validation",
                "body": (
                    "if (argc < 2) { printf(\"Usage: %s <name>\\n\", argv[0]); return 1; }\nprintf(\"Hello, %s\\n\", argv[1]);",
                ),
            },
        ],
        code_example=_code(
            """
#include <stdio.h>
int main(int argc, char *argv[]) {
    if (argc < 2) { printf("Usage: %s <name>\n", argv[0]); return 1; }
    printf("Hello, %s\n", argv[1]);
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Accessing argv[1] without argc check", "fix": 
"Always check argc > index before using argv[index]."},
        ],
        exercise={
            "description": "If argc < 2 print usage and return 1, else greet with argv[1].",
            "starter_code": (
                """
#include <stdio.h>
int main(int argc, char *argv[]) {
    // TODO
    return 0;
}
""",
            ),
            "hints": "printf(\"Hello, %s\\n\", argv[1]);",
            "expected_output": "(greeting or usage)",
        },
        quiz={
            "question": "argv[argc] is?",
            "options": [
                "NULL",
                "first arg",
                "program name",
                "last arg",
            ],
            "correct": 0,
            "explanation": "The C standard guarantees argv[argc] is NULL for safe iteration.",
        },
        key_takeaways=[
            "argc >= 1 (program name)",
            "Check argc before argv[index]",
            "argv[argc] is NULL",
        ],
            next_steps="Learn standard libraries.",
        ),
        _lesson(
            lesson_id="c-l14-04",
            theory=(
                "<ctype.h> provides character tests: isdigit(), isalpha(), isspace(), isupper(), islower(), toupper(), tolower(). They take an int (char promoted) and return nonzero if true.",
            ),
            analogy=(
                "ctype.h is like a sorting machine that classifies each character by type.",
            ),
            sections=[
            {
                "heading": "ctype.h functions",
                "body": (
                    "char c = 'A';\nif (isupper(c)) printf(\"uppercase\\n\");\nprintf(\"%c\\n\", tolower(c));",
                ),
            },
        ],
        code_example=_code(
            """
#include <stdio.h>
#include <ctype.h>
int main() {
    char c = 'A';
    if (isupper(c)) printf("uppercase\n");
    printf("%c\n", tolower(c));
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Passing EOF to ctype functions", "fix": 
"ctype functions expect unsigned char or EOF; cast to (unsigned char) to be safe."},
        ],
        exercise={
            "description": "Check if 'A' is uppercase, print lowercase of it.",
            "starter_code": (
                """
#include <stdio.h>
#include <ctype.h>
int main() {
    char c = 'A';
    // TODO
    return 0;
}
""",
            ),
            "hints": "if (isupper(c)) printf(\"uppercase\\n\");\nprintf(\"%c\\n\", tolower(c));",
            "expected_output": "uppercase\na",
        },
        quiz={
            "question": "tolower('A') returns?",
            "options": [
                "'A'",
                "'a'",
                "0",
                "-1",
            ],
            "correct": 1,
            "explanation": "tolower converts uppercase to lowercase.",
        },
        key_takeaways=[
            "isdigit/isalpha/isspace classify chars",
            "toupper/tolower change case",
            "Cast to unsigned char for safety",
        ],
            next_steps="Learn error handling.",
        ),
        _lesson(
            lesson_id="c-l15-03",
            theory=(
                "errno is a global int set by library functions on error. Include <errno.h>. Values like ENOENT (no such file), EACCES (permission denied) identify the error.",
            ),
            analogy=(
                "errno is like an error code tag left by a failed operation for you to read.",
            ),
            sections=[
            {
                "heading": "errno values",
                "body": (
                    "#include <errno.h>\nif (f == NULL) { if (errno == ENOENT) printf(\"missing\\n\"); }",
                ),
            },
        ],
        code_example=_code(
            """
#include <stdio.h>
#include <errno.h>
int main() {
    FILE *f = fopen("nope.txt", "r");
    if (f == NULL && errno == ENOENT) printf("missing file\n");
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Reading errno after a successful call", "fix": 
"Only check errno immediately after a function reports failure."},
        ],
        exercise={
            "description": "Open nope.txt, if NULL and errno==ENOENT print missing file.",
            "starter_code": (
                """
#include <stdio.h>
#include <errno.h>
int main() {
    FILE *f = fopen("nope.txt", "r");
    // TODO
    return 0;
}
""",
            ),
            "hints": "if (f == NULL && errno == ENOENT) printf(\"missing file\\n\");",
            "expected_output": "missing file",
        },
        quiz={
            "question": "errno is set by?",
            "options": [
                "only main",
                "library functions on error",
                "the compiler",
                "the OS always",
            ],
            "correct": 1,
            "explanation": "Library functions set errno when they encounter an error.",
        },
        key_takeaways=[
            "Include <errno.h>",
            "Check errno only after failure",
            "ENOENT = no such file",
        ],
            next_steps="Learn debugging.",
        ),
        _lesson(
            lesson_id="c-l15-04",
            theory=(
                "gdb is the GNU debugger. Compile with -g, run gdb ./program, use break, run, print, next, continue to inspect execution.",
            ),
            analogy=(
                "gdb is like X-ray vision for your running program \u2014 pause, inspect variables, step through.",
            ),
            sections=[
            {
                "heading": "gdb basics",
                "body": (
                    "gcc -g program.c -o program\ngdb ./program\n(gdb) break main\n(gdb) run\n(gdb) print x",
                ),
            },
        ],
        code_example=_code(
            """
gcc -g program.c -o program
""",
        ),
        common_mistakes=[
            {"mistake": 
"Running gdb without -g", "fix": 
"Without -g, gdb has limited variable information."},
        ],
        exercise={
            "description": "State the compile command to enable gdb debugging.",
            "starter_code": (
                """
# Compile with debug info:
# TODO: fill in gcc command
""",
            ),
            "hints": "gcc -g program.c -o program",
            "expected_output": "gcc -g program.c -o program",
        },
        quiz={
            "question": "gcc flag for debug symbols?",
            "options": [
                "-O2",
                "-g",
                "-Wall",
                "-o",
            ],
            "correct": 1,
            "explanation": "-g adds debug information for gdb.",
        },
        key_takeaways=[
            "Compile with -g for gdb",
            "break/run/print/next/continue",
            "-g does not slow release builds much",
        ],
            next_steps="Learn practical programs.",
        ),
        _lesson(
            lesson_id="c-l16-03",
            theory=(
                "A grade scanner reads N student scores into an array, computes the average, and counts how many are above average. Combines arrays, loops, and arithmetic.",
            ),
            analogy=(
                "Computing average is like finding the balance point of a set of numbers.",
            ),
            sections=[
            {
                "heading": "Grade scanner",
                "body": (
                    "double sum = 0;\nfor (int i = 0; i < n; i++) sum += scores[i];\ndouble avg = sum / n;",
                ),
            },
        ],
        code_example=_code(
            """
#include <stdio.h>
int main() {
    double scores[] = {80, 90, 70, 85, 95};
    int n = 5;
    double sum = 0;
    for (int i = 0; i < n; i++) sum += scores[i];
    printf("avg = %.2f\n", sum / n);
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Integer division for average", "fix": 
"Use double for sum and average to keep decimals."},
        ],
        exercise={
            "description": "Compute average of {80,90,70,85,95} and print with 2 decimals.",
            "starter_code": (
                """
#include <stdio.h>
int main() {
    double scores[] = {80, 90, 70, 85, 95};
    int n = 5;
    // TODO
    return 0;
}
""",
            ),
            "hints": "double sum = 0;\nfor (int i = 0; i < n; i++) sum += scores[i];\nprintf(\"avg = %.2f\\n\", sum / n);",
            "expected_output": "avg = 84.00",
        },
        quiz={
            "question": "Average type should be?",
            "options": [
                "int",
                "double",
                "char",
                "long",
            ],
            "correct": 1,
            "explanation": "double keeps decimal precision for averages.",
        },
        key_takeaways=[
            "Use double for averages",
            "Sum then divide by n",
            "Watch integer division",
        ],
            next_steps="C language complete.",
        ),
        _lesson(
            lesson_id="c-l16-04",
            theory=(
                "A palindrome checker reads a string and compares characters from both ends moving inward. If all match, it's a palindrome.",
            ),
            analogy=(
                "Checking a palindrome is like reading a word forward and backward simultaneously.",
            ),
            sections=[
            {
                "heading": "Palindrome checker",
                "body": (
                    "int i = 0, j = len - 1;\nwhile (i < j) { if (s[i] != s[j]) { is_pal = 0; break; } i++; j--; }",
                ),
            },
        ],
        code_example=_code(
            """
#include <stdio.h>
#include <string.h>
int main() {
    char s[] = "radar";
    int len = strlen(s);
    int i = 0, j = len - 1, is_pal = 1;
    while (i < j) { if (s[i] != s[j]) { is_pal = 0; break; } i++; j--; }
    printf("%d\n", is_pal);
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Not handling empty/single-char strings", "fix": 
"Empty and single-char strings are palindromes by definition."},
        ],
        exercise={
            "description": "Check if \"radar\" is a palindrome, print 1 or 0.",
            "starter_code": (
                """
#include <stdio.h>
#include <string.h>
int main() {
    char s[] = "radar";
    // TODO
    return 0;
}
""",
            ),
            "hints": "int len = strlen(s);\nint i = 0, j = len - 1, is_pal = 1;\nwhile (i < j) { if (s[i] != s[j]) { is_pal = 0; break; } i++; j--; }\nprintf(\"%d\\n\", is_pal);",
            "expected_output": "1",
        },
        quiz={
            "question": "Empty string is palindrome?",
            "options": [
                "yes",
                "no",
                "only if space",
                "error",
            ],
            "correct": 0,
            "explanation": "An empty string reads the same forward and backward.",
        },
        key_takeaways=[
            "Compare from both ends inward",
            "Stop when i >= j",
            "Empty/single-char are palindromes",
        ],
            next_steps="C language complete.",
        ),    ]))
