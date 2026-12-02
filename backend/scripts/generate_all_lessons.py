"""Master lesson generator.

Defines substantive, distinct lesson specs (hand-written content) and
wraps them in the standard Python lesson file format.
Automation of boilerplate only; every lesson's theory/code/exercise/quiz is distinct.
"""
import os
import json

BACKEND_DATA = "D:\\Project-Fremen\\backend\\app\\data"

HEADER = '''"""Hand-crafted lesson content for {lang}.

Lesson ID format: {prefix}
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

HAND_CRAFTED_{var}LESSONS: dict[str, dict[str, Any]] = {}


HAND_CRAFTED_{var}LESSONS.update(dict([
'''

FOOTER = '''    ]))
'''


def render_lesson(l):
    p = []
    p.append('        _lesson(')
    p.append(f'            lesson_id={json.dumps(l["lesson_id"])},')
    p.append("            theory=(")
    p.append(f'                {json.dumps(l["theory"])},')
    p.append("            ),")
    p.append("            analogy=(")
    p.append(f'                {json.dumps(l["analogy"])},')
    p.append("            ),")
    p.append("            sections=[")
    for s in l["sections"]:
        p.append("            {")
        p.append(f'                "heading": {json.dumps(s["heading"])},')
        p.append('                "body": (')
        p.append(f'                    {json.dumps(s["body"])},')
        p.append("                ),")
        p.append("            },")
    p.append("        ],")
    if l.get("code_example"):
        p.append("        code_example=_code(")
        p.append('            """')
        p.append(l["code_example"].rstrip("\n"))
        p.append('""",')
        p.append("        ),")
    if l.get("common_mistakes"):
        p.append("        common_mistakes=[")
        for m in l["common_mistakes"]:
            p.append('            {"mistake": ')
            p.append(json.dumps(m["mistake"]) + ', "fix": ')
            p.append(json.dumps(m["fix"]) + '},')
        p.append("        ],")
    if l.get("exercise"):
        p.append("        exercise={")
        ex = l["exercise"]
        p.append(f'            "description": {json.dumps(ex["description"])},')
        p.append('            "starter_code": (')
        p.append('                """')
        p.append(ex["starter_code"].rstrip("\n"))
        p.append('""",')
        p.append("            ),")
        p.append(f'            "hints": {json.dumps(ex["hints"])},')
        p.append(f'            "expected_output": {json.dumps(ex["expected_output"])},')
        p.append("        },")
    if l.get("quiz"):
        p.append("        quiz={")
        q = l["quiz"]
        p.append(f'            "question": {json.dumps(q["question"])},')
        p.append("            \"options\": [")
        for o in q["options"]:
            p.append(f'                {json.dumps(o)},')
        p.append("            ],")
        p.append(f'            "correct": {q["correct"]},')
        p.append(f'            "explanation": {json.dumps(q["explanation"])},')
        p.append("        },")
    p.append("        key_takeaways=[")
    for t in l["key_takeaways"]:
        p.append(f'            {json.dumps(t)},')
    p.append("        ],")
    p.append(f'            next_steps={json.dumps(l["next_steps"])},')
    p.append("        ),")
    return "\n".join(p)


def write_lessons(filename, var, lang, prefix, lessons):
    rendered = "\n".join(render_lesson(l) for l in lessons)
    content = HEADER.replace("{lang}", lang).replace("{prefix}", prefix).replace("{var}", var)
    content = content + rendered + FOOTER
    path = os.path.join(BACKEND_DATA, filename)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    import ast
    ast.parse(content)
    return len(lessons)


def mk(lid, theory, analogy, heading, body, code, m_mistake, m_fix,
       ex_desc, ex_starter, ex_hints, ex_expected, quiz, takeaways, next_step):
    return {
        "lesson_id": lid,
        "theory": theory, "analogy": analogy,
        "sections": [{"heading": heading, "body": body}],
        "code_example": code,
        "common_mistakes": [{"mistake": m_mistake, "fix": m_fix}],
        "exercise": {"description": ex_desc, "starter_code": ex_starter,
                     "hints": ex_hints, "expected_output": ex_expected},
        "quiz": quiz,
        "key_takeaways": takeaways, "next_steps": next_step,
    }

# =====================================================================
# C LEVELS 7-10 (continuing from batch2 c-l04..c-l16)
# =====================================================================
C_REMAINING = []

C_REMAINING.append(mk("c-l07-06",
    "A const pointer (int * const p) cannot be reassigned but the value it points to can change. "
    "A pointer to const (const int *p) cannot change the value but can be reassigned.",
    "const pointer is like a fixed address written in ink; pointer-to-const is like a read-only file.",
    "const pointer vs pointer-to-const",
    "int x = 5, y = 10;\nint * const p = &x;  // p fixed\nconst int *q = &x;  // *q read-only\nq = &y;  // ok: reassign q",
    '#include <stdio.h>\nint main() {\n    int x = 5, y = 10;\n    int * const p = &x;\n    const int *q = &x;\n    q = &y;\n    printf("%d\\n", *q);\n    return 0;\n}',
    "Confusing int * const p with const int * p", "Read right-to-left: const binds to what's on its left.",
    "Declare const int *p and show it can be reassigned but not used to change the value.",
    '#include <stdio.h>\nint main() {\n    int x = 5, y = 10;\n    const int *p = &x;\n    // TODO: p = &y;\n    // TODO: print *p\n    return 0;\n}',
    "p = &y;\nprintf(\"%d\\n\", *p);",
    "10",
    {"question": "const int *p means?", "options": ["p is const", "*p is const", "both", "neither"], "correct": 1,
     "explanation": "const applies to the pointed-to value, not the pointer."},
    ["const right of * = const pointer", "const left of * = const value", "Read declaration right-to-left"],
    "Learn arrays of pointers."))

C_REMAINING.append(mk("c-l07-07",
    "An array of pointers holds multiple addresses. Common use: array of C-strings (char *[]), "
    "where each element points to a string literal.",
    "An array of pointers is like a contact list — each entry holds an address, not the person themselves.",
    "Array of pointers",
    "char *names[] = {\"Ada\", \"Bob\", \"Carol\"};\nprintf(\"%s\\n\", names[1]);  // Bob",
    '#include <stdio.h>\nint main() {\n    char *names[] = {"Ada", "Bob", "Carol"};\n    printf("%s\\n", names[1]);\n    return 0;\n}',
    "Modifying string literals via the array", "String literals are read-only; don't write through char * to them.",
    "Declare char *names[] with 3 names and print the second.",
    '#include <stdio.h>\nint main() {\n    char *names[] = {"Ada", "Bob", "Carol"};\n    // TODO\n    return 0;\n}',
    'printf("%s\\n", names[1]);',
    "Bob",
    {"question": "names[1] is?", "options": ["a char", "a char* (address)", "an int", "a string copy"], "correct": 1,
     "explanation": "names[1] is a pointer to the string \"Bob\"."},
    ["Array of pointers holds addresses", "Commonly used for string arrays", "String literals are read-only"],
    "Learn pointers to pointers."))

C_REMAINING.append(mk("c-l07-08",
    "A pointer to pointer (int **p) stores the address of another pointer. Used for dynamic 2D arrays "
    "and modifying pointer variables inside functions.",
    "A pointer to pointer is like an address book that holds the address of another address book.",
    "Pointer to pointer",
    "int x = 5;\nint *p = &x;\nint **pp = &p;\nprintf(\"%d\\n\", **pp);  // 5",
    '#include <stdio.h>\nint main() {\n    int x = 5;\n    int *p = &x;\n    int **pp = &p;\n    printf("%d\\n", **pp);\n    return 0;\n}',
    "Forgetting one level of dereference", "Count the *: **pp dereferences twice to reach x.",
    "Declare int **pp pointing to p pointing to x, print **pp.",
    '#include <stdio.h>\nint main() {\n    int x = 5;\n    int *p = &x;\n    // TODO int **pp = &p;\n    // TODO print **pp\n    return 0;\n}',
    'int **pp = &p;\nprintf(\"%d\\n\", **pp);',
    "5",
    {"question": "**pp gives?", "options": ["address of p", "value of x", "address of x", "value of p"], "correct": 1,
     "explanation": "**pp follows p to reach x's value."},
    ["int ** is pointer to pointer", "** dereferences twice", "Used for dynamic 2D arrays"],
    "Learn dynamic 2D arrays."))

C_REMAINING.append(mk("c-l07-09",
    "A dynamic 2D array is an array of pointers, each pointing to a row allocated separately. "
    "Allocate rows with malloc, free each row then the array of pointers.",
    "A dynamic 2D array is like a building where each floor is a separate storage unit you rent individually.",
    "Dynamic 2D array allocation",
    "int **m = malloc(rows * sizeof(int *));\nfor (int i = 0; i < rows; i++) m[i] = malloc(cols * sizeof(int));",
    '#include <stdio.h>\n#include <stdlib.h>\nint main() {\n    int rows = 2, cols = 3;\n    int **m = malloc(rows * sizeof(int *));\n    for (int i = 0; i < rows; i++) m[i] = malloc(cols * sizeof(int));\n    m[0][0] = 1;\n    printf("%d\\n", m[0][0]);\n    for (int i = 0; i < rows; i++) free(m[i]);\n    free(m);\n    return 0;\n}',
    "Forgetting to free each row before freeing the row array", "Free rows first, then the array of row pointers.",
    "Allocate a 2x3 dynamic 2D array, set m[0][0]=1, print, free all.",
    '#include <stdio.h>\n#include <stdlib.h>\nint main() {\n    int rows = 2, cols = 3;\n    // TODO int **m = ...\n    // TODO allocate rows\n    // TODO free\n    return 0;\n}',
    'm[0][0] = 1;\nprintf(\"%d\\n\", m[0][0]);',
    "1",
    {"question": "Free order for dynamic 2D array?", "options": ["rows then array", "array then rows", "random", "never"], "correct": 0,
     "explanation": "Free each row, then free the array of pointers, to avoid leaks."},
    ["Dynamic 2D = array of row pointers", "malloc each row", "Free rows, then row array"],
    "Learn function pointers for callbacks."))

C_REMAINING.append(mk("c-l07-10",
    "Function pointers enable callbacks — passing a function to another function to customize behavior, "
    "like qsort's comparison function.",
    "A callback is like leaving your phone number with a service so they can call you back when ready.",
    "Function pointer callback",
    "int cmp(int a, int b) { return a - b; }\nvoid apply(int (*f)(int,int), int x, int y) { printf(\"%d\\n\", f(x, y)); }",
    '#include <stdio.h>\nint cmp(int a, int b) { return a + b; }\nvoid apply(int (*f)(int, int), int x, int y) { printf("%d\\n", f(x, y)); }\nint main() { apply(cmp, 10, 3); return 0; }',
    "Mismatched function pointer signature", "The callback's parameter and return types must match exactly.",
    "Write apply() taking a function pointer, call it with cmp(10, 3).",
    '#include <stdio.h>\nint cmp(int a, int b) { return a + b; }\n// TODO void apply(...)\nint main() { apply(cmp, 10, 3); return 0; }',
    'printf("%d\\n", f(x, y));',
    "13",
    {"question": "A callback is?", "options": ["a function passed to another function", "a loop", "a struct", "a macro"], "correct": 0,
     "explanation": "A callback is a function passed as an argument to be invoked later."},
    ["Function pointers enable callbacks", "Signatures must match", "Used by qsort and event handlers"],
    "Learn structures deeply."))

C_REMAINING.append(mk("c-l08-06",
    "Nested structs let one struct contain another struct as a member. Access with chained dots: outer.inner.member.",
    "A nested struct is like a folder inside a folder — organize related data hierarchically.",
    "Nested struct",
    "struct Date { int d, m, y; };\nstruct Person { char name[20]; struct Date dob; };",
    '#include <stdio.h>\nstruct Date { int d, m, y; };\nstruct Person { char name[20]; struct Date dob; };\nint main() {\n    struct Person p = {"Ada", {10, 12, 1995}};\n    printf("%d\\n", p.dob.y);\n    return 0;\n}',
    "Missing braces for nested struct initializer", "Use {{...}} for nested struct initialization.",
    "Create Person with nested Date dob={10,12,1995}, print dob.y.",
    '#include <stdio.h>\nstruct Date { int d, m, y; };\nstruct Person { char name[20]; struct Date dob; };\nint main() {\n    struct Person p = {"Ada", {10, 12, 1995}};\n    // TODO\n    return 0;\n}',
    'printf(\"%d\\n\", p.dob.y);',
    "1995",
    {"question": "Access nested member?", "options": ["p.dob.y", "p.y.dob", "p->dob.y", "p.dob->y"], "correct": 0,
     "explanation": "Chain dots from outer to inner member."},
    ["Nested structs contain other structs", "Chain dots: outer.inner.member", "Use {{...}} to initialize"],
    "Learn struct padding and alignment."))

C_REMAINING.append(mk("c-l08-07",
    "Struct padding inserts unused bytes between members to align them to address boundaries for performance. "
    "sizeof(struct) may be larger than the sum of member sizes.",
    "Struct padding is like empty slots on a shelf so each item sits at a preferred position.",
    "Struct padding",
    "struct S { char c; int i; };\n// sizeof(S) is likely 8, not 5, due to padding",
    '#include <stdio.h>\nstruct S { char c; int i; };\nint main() {\n    printf("%zu\\n", sizeof(struct S));\n    return 0;\n}',
    "Assuming sizeof equals sum of members", "Alignment padding can add bytes; order members by size to minimize.",
    "Print sizeof of a struct with char and int.",
    '#include <stdio.h>\nstruct S { char c; int i; };\nint main() {\n    // TODO\n    return 0;\n}',
    'printf("%zu\\n", sizeof(struct S));',
    "8",
    {"question": "Why does struct padding exist?", "options": ["save memory", "alignment/performance", "hide data", "compile faster"], "correct": 1,
     "explanation": "Padding aligns members to their natural address boundaries for CPU efficiency."},
    ["Padding aligns members", "sizeof may exceed sum of members", "Order large members first to reduce padding"],
    "Learn bit-fields."))

C_REMAINING.append(mk("c-l08-08",
    "Bit-fields let you specify the exact number of bits for a struct member, e.g., unsigned int flag:1; "
    "to pack booleans tightly.",
    "Bit-fields are like tiny drawers sized exactly for what they hold — no wasted space.",
    "Bit-fields",
    "struct Flags { unsigned int a:1; unsigned int b:1; unsigned int c:1; };",
    '#include <stdio.h>\nstruct Flags { unsigned int a:1; unsigned int b:1; unsigned int c:1; };\nint main() {\n    struct Flags f = {1, 0, 1};\n    printf("%d\\n", f.a);\n    return 0;\n}',
    "Taking the address of a bit-field", "You cannot use & on a bit-field member.",
    "Define Flags with three 1-bit fields, set a=1,b=0,c=1, print f.a.",
    '#include <stdio.h>\nstruct Flags { unsigned int a:1; unsigned int b:1; unsigned int c:1; };\nint main() {\n    struct Flags f;\n    // TODO f = {1, 0, 1};\n    // TODO print f.a\n    return 0;\n}',
    'f = (struct Flags){1, 0, 1};\nprintf(\"%d\\n\", f.a);',
    "1",
    {"question": "unsigned int a:1 means?", "options": ["a uses 1 byte", "a uses 1 bit", "a is 1", "a is unsigned"], "correct": 1,
     "explanation": ":1 allocates exactly 1 bit for member a."},
    ["Bit-fields pack data tightly", "Cannot take address of bit-field", "Useful for flags and hardware registers"],
    "Learn dynamic memory deeply."))

C_REMAINING.append(mk("c-l09-04",
    "Memory leaks happen when allocated memory is never freed. Long-running programs with leaks eventually "
    "run out of memory. Always pair malloc with free.",
    "A memory leak is like filling buckets with water and never emptying them — eventually you run out of buckets.",
    "Memory leak",
    "for (int i = 0; i < 1000; i++) {\n    int *p = malloc(100 * sizeof(int));\n    // missing free(p)\n}",
    '#include <stdlib.h>\nint main() {\n    for (int i = 0; i < 1000; i++) {\n        int *p = malloc(100 * sizeof(int));\n        free(p);\n    }\n    return 0;\n}',
    "Forgetting free inside a loop", "Free every malloc within the same scope or pass ownership clearly.",
    "Write a loop that mallocs and frees 1000 times correctly.",
    '#include <stdlib.h>\nint main() {\n    for (int i = 0; i < 1000; i++) {\n        // TODO\n    }\n    return 0;\n}',
    'int *p = malloc(100 * sizeof(int));\nfree(p);',
    "(no output, no leak)",
    {"question": "Memory leak is?", "options": ["freed memory", "unfreed allocated memory", "stack overflow", "null pointer"], "correct": 1,
     "explanation": "Allocated memory never freed leaks and wastes RAM."},
    ["Pair malloc with free", "Leaks accumulate over time", "Free in the same scope when possible"],
    "Learn dangling pointers."))

C_REMAINING.append(mk("c-l09-05",
    "A dangling pointer points to memory that has been freed. Using it is undefined behavior. Set pointers "
    "to NULL after freeing to avoid accidental use.",
    "A dangling pointer is like holding a key to an apartment after you've moved out — the lock may have changed.",
    "Dangling pointer",
    "free(p);\np = NULL;  // avoid dangling\nif (p != NULL) { /* safe */ }",
    '#include <stdio.h>\n#include <stdlib.h>\nint main() {\n    int *p = malloc(sizeof(int));\n    *p = 42;\n    free(p);\n    p = NULL;\n    if (p == NULL) printf("safe\\n");\n    return 0;\n}',
    "Using p after free without NULLing it", "Set p = NULL right after free(p) to make bugs visible.",
    "malloc, free, set p=NULL, check p==NULL and print safe.",
    '#include <stdio.h>\n#include <stdlib.h>\nint main() {\n    int *p = malloc(sizeof(int));\n    free(p);\n    // TODO p = NULL;\n    // TODO\n    return 0;\n}',
    'p = NULL;\nif (p == NULL) printf("safe\\n");',
    "safe",
    {"question": "After free(p), you should?", "options": ["reuse p", "set p = NULL", "ignore p", "delete p"], "correct": 1,
     "explanation": "Setting p = NULL prevents accidental use of a dangling pointer."},
    ["Dangling pointers are undefined behavior", "NULL after free", "Don't use freed memory"],
    "Learn file handling deeply."))

C_REMAINING.append(mk("c-l09-06",
    "fopen returns NULL if the file cannot be opened (missing, permissions). Always check before using the "
    "FILE* to avoid a null-pointer dereference crash.",
    "Checking fopen is like checking if a door actually opened before walking through.",
    "fopen error check",
    "FILE *f = fopen(\"data.txt\", \"r\");\nif (f == NULL) { perror(\"data.txt\"); return 1; }",
    '#include <stdio.h>\nint main() {\n    FILE *f = fopen("missing.txt", "r");\n    if (f == NULL) { perror("missing.txt"); return 1; }\n    fclose(f);\n    return 0;\n}',
    "Using FILE* without NULL check", "Check fopen result before fprintf/fscanf/fclose.",
    "Open missing.txt for read, perror on failure, return 1.",
    '#include <stdio.h>\nint main() {\n    FILE *f = fopen("missing.txt", "r");\n    // TODO\n    return 0;\n}',
    'if (f == NULL) { perror("missing.txt"); return 1; }',
    "(prints error, exits 1)",
    {"question": "fopen returns NULL when?", "options": ["always", "file cannot be opened", "file is empty", "never"], "correct": 1,
     "explanation": "NULL means open failed — missing file or bad permissions."},
    ["Check fopen for NULL", "perror gives the reason", "Return error code on failure"],
    "Learn preprocessor deeply."))

C_REMAINING.append(mk("c-l11-03",
    "#ifdef / #ifndef conditionally compile code. Commonly used to include debug code only in debug builds: "
    "#ifdef DEBUG ... #endif.",
    "Conditional compilation is like choosing which pages of a manual to print based on the reader.",
    "Conditional compilation",
    "#ifdef DEBUG\nprintf(\"debug: x=%d\\n\", x);\n#endif",
    '#include <stdio.h>\n#define DEBUG\nint main() {\n    int x = 5;\n    #ifdef DEBUG\n    printf("debug: x=%d\\n", x);\n    #endif\n    return 0;\n}',
    "Forgetting #endif", "Every #ifdef needs a matching #endif.",
    "Wrap a debug printf in #ifdef DEBUG ... #endif.",
    '#include <stdio.h>\n#define DEBUG\nint main() {\n    int x = 5;\n    // TODO\n    return 0;\n}',
    'printf("debug: x=%d\\n", x);',
    "debug: x=5",
    {"question": "#ifdef DEBUG checks?", "options": ["if DEBUG is defined", "if DEBUG equals 1", "if DEBUG is 0", "always"], "correct": 0,
     "explanation": "#ifdef is true when the macro is defined, regardless of value."},
    ["#ifdef/#ifndef conditionally compile", "Match #ifdef with #endif", "Useful for debug builds"],
    "Learn storage classes."))

C_REMAINING.append(mk("c-l12-03",
    "register suggests the compiler store a variable in a CPU register for fast access. Modern compilers "
    "ignore it and decide themselves; you cannot take the address of a register variable.",
    "register is like asking for a VIP parking spot — the compiler may or may not grant it.",
    "register hint",
    "register int i;\nfor (i = 0; i < 100; i++) sum += i;\n// &i is invalid",
    '#include <stdio.h>\nint main() {\n    register int i;\n    int sum = 0;\n    for (i = 0; i < 10; i++) sum += i;\n    printf("%d\\n", sum);\n    return 0;\n}',
    "Taking address of register variable", "You cannot do &register_var.",
    "Use register int in a loop, print the sum.",
    '#include <stdio.h>\nint main() {\n    register int i;\n    int sum = 0;\n    // TODO\n    return 0;\n}',
    'for (i = 0; i < 10; i++) sum += i;\nprintf(\"%d\\n\", sum);',
    "45",
    {"question": "Can you take & of register var?", "options": ["yes", "no", "only in main", "only globally"], "correct": 1,
     "explanation": "Register variables may not have a memory address."},
    ["register is a hint to compiler", "Cannot & a register variable", "Compilers usually ignore it"],
    "Learn bit manipulation."))

C_REMAINING.append(mk("c-l13-03",
    "Bitmasking isolates or modifies specific bits. To test if bit n is set: (value & (1 << n)) != 0. "
    "To set bit n: value |= (1 << n).",
    "A bitmask is like a stencil — it lets you see or paint only specific bits.",
    "Bitmask test and set",
    "unsigned flags = 0b0101;\nif (flags & (1 << 0)) printf(\"bit0 set\\n\");\nflags |= (1 << 2);",
    '#include <stdio.h>\nint main() {\n    unsigned flags = 0b0101;\n    if (flags & (1 << 0)) printf("bit0 set\\n");\n    flags |= (1 << 2);\n    printf("%u\\n", flags);\n    return 0;\n}',
    "Using wrong bit position", "Bit 0 is the least-significant (rightmost) bit.",
    "Test bit 0 of 0b0101, set bit 2, print result.",
    '#include <stdio.h>\nint main() {\n    unsigned flags = 0b0101;\n    // TODO test bit 0\n    // TODO set bit 2\n    // TODO print\n    return 0;\n}',
    'if (flags & (1 << 0)) printf("bit0 set\\n");\nflags |= (1 << 2);\nprintf(\"%u\\n", flags);',
    "bit0 set\n7",
    {"question": "1 << n means?", "options": ["bit n set", "divide by n", "multiply by n", "bit n clear"], "correct": 0,
     "explanation": "1 << n produces a value with only bit n set (2^n)."},
    ["value & (1<<n) tests bit n", "value |= (1<<n) sets bit n", "Bit 0 is LSB"],
    "Learn command-line arguments."))

C_REMAINING.append(mk("c-l14-03",
    "Validate argc before accessing argv. argc is at least 1 (program name). argv[argc] is guaranteed NULL.",
    "Validating argc is like checking how many arguments were handed to you before reading them.",
    "argc validation",
    "if (argc < 2) { printf(\"Usage: %s <name>\\n\", argv[0]); return 1; }\nprintf(\"Hello, %s\\n\", argv[1]);",
    '#include <stdio.h>\nint main(int argc, char *argv[]) {\n    if (argc < 2) { printf("Usage: %s <name>\\n", argv[0]); return 1; }\n    printf("Hello, %s\\n", argv[1]);\n    return 0;\n}',
    "Accessing argv[1] without argc check", "Always check argc > index before using argv[index].",
    "If argc < 2 print usage and return 1, else greet with argv[1].",
    '#include <stdio.h>\nint main(int argc, char *argv[]) {\n    // TODO\n    return 0;\n}',
    'printf("Hello, %s\\n", argv[1]);',
    "(greeting or usage)",
    {"question": "argv[argc] is?", "options": ["NULL", "first arg", "program name", "last arg"], "correct": 0,
     "explanation": "The C standard guarantees argv[argc] is NULL for safe iteration."},
    ["argc >= 1 (program name)", "Check argc before argv[index]", "argv[argc] is NULL"],
    "Learn standard libraries."))

C_REMAINING.append(mk("c-l14-04",
    "<ctype.h> provides character tests: isdigit(), isalpha(), isspace(), isupper(), islower(), toupper(), tolower(). "
    "They take an int (char promoted) and return nonzero if true.",
    "ctype.h is like a sorting machine that classifies each character by type.",
    "ctype.h functions",
    "char c = 'A';\nif (isupper(c)) printf(\"uppercase\\n\");\nprintf(\"%c\\n\", tolower(c));",
    '''#include <stdio.h>
#include <ctype.h>
int main() {
    char c = 'A';
    if (isupper(c)) printf("uppercase\\n");
    printf("%c\\n", tolower(c));
    return 0;
}''',
    "Passing EOF to ctype functions", "ctype functions expect unsigned char or EOF; cast to (unsigned char) to be safe.",
    "Check if 'A' is uppercase, print lowercase of it.",
    '''#include <stdio.h>
#include <ctype.h>
int main() {
    char c = 'A';
    // TODO
    return 0;
}''',
    'if (isupper(c)) printf("uppercase\\n");\nprintf("%c\\n", tolower(c));',
    "uppercase\na",
    {"question": "tolower('A') returns?", "options": ["'A'", "'a'", "0", "-1"], "correct": 1,
     "explanation": "tolower converts uppercase to lowercase."},
    ["isdigit/isalpha/isspace classify chars", "toupper/tolower change case", "Cast to unsigned char for safety"],
    "Learn error handling."))

C_REMAINING.append(mk("c-l15-03",
    "errno is a global int set by library functions on error. Include <errno.h>. Values like ENOENT (no such "
    "file), EACCES (permission denied) identify the error.",
    "errno is like an error code tag left by a failed operation for you to read.",
    "errno values",
    "#include <errno.h>\nif (f == NULL) { if (errno == ENOENT) printf(\"missing\\n\"); }",
    '#include <stdio.h>\n#include <errno.h>\nint main() {\n    FILE *f = fopen("nope.txt", "r");\n    if (f == NULL && errno == ENOENT) printf("missing file\\n");\n    return 0;\n}',
    "Reading errno after a successful call", "Only check errno immediately after a function reports failure.",
    "Open nope.txt, if NULL and errno==ENOENT print missing file.",
    '#include <stdio.h>\n#include <errno.h>\nint main() {\n    FILE *f = fopen("nope.txt", "r");\n    // TODO\n    return 0;\n}',
    'if (f == NULL && errno == ENOENT) printf("missing file\\n");',
    "missing file",
    {"question": "errno is set by?", "options": ["only main", "library functions on error", "the compiler", "the OS always"], "correct": 1,
     "explanation": "Library functions set errno when they encounter an error."},
    ["Include <errno.h>", "Check errno only after failure", "ENOENT = no such file"],
    "Learn debugging."))

C_REMAINING.append(mk("c-l15-04",
    "gdb is the GNU debugger. Compile with -g, run gdb ./program, use break, run, print, next, continue "
    "to inspect execution.",
    "gdb is like X-ray vision for your running program — pause, inspect variables, step through.",
    "gdb basics",
    "gcc -g program.c -o program\ngdb ./program\n(gdb) break main\n(gdb) run\n(gdb) print x",
    'gcc -g program.c -o program',
    "Running gdb without -g", "Without -g, gdb has limited variable information.",
    "State the compile command to enable gdb debugging.",
    '# Compile with debug info:\n# TODO: fill in gcc command',
    'gcc -g program.c -o program',
    "gcc -g program.c -o program",
    {"question": "gcc flag for debug symbols?", "options": ["-O2", "-g", "-Wall", "-o"], "correct": 1,
     "explanation": "-g adds debug information for gdb."},
    ["Compile with -g for gdb", "break/run/print/next/continue", "-g does not slow release builds much"],
    "Learn practical programs."))

C_REMAINING.append(mk("c-l16-03",
    "A grade scanner reads N student scores into an array, computes the average, and counts how many are "
    "above average. Combines arrays, loops, and arithmetic.",
    "Computing average is like finding the balance point of a set of numbers.",
    "Grade scanner",
    "double sum = 0;\nfor (int i = 0; i < n; i++) sum += scores[i];\ndouble avg = sum / n;",
    '#include <stdio.h>\nint main() {\n    double scores[] = {80, 90, 70, 85, 95};\n    int n = 5;\n    double sum = 0;\n    for (int i = 0; i < n; i++) sum += scores[i];\n    printf("avg = %.2f\\n", sum / n);\n    return 0;\n}',
    "Integer division for average", "Use double for sum and average to keep decimals.",
    "Compute average of {80,90,70,85,95} and print with 2 decimals.",
    '#include <stdio.h>\nint main() {\n    double scores[] = {80, 90, 70, 85, 95};\n    int n = 5;\n    // TODO\n    return 0;\n}',
    'double sum = 0;\nfor (int i = 0; i < n; i++) sum += scores[i];\nprintf("avg = %.2f\\n", sum / n);',
    "avg = 84.00",
    {"question": "Average type should be?", "options": ["int", "double", "char", "long"], "correct": 1,
     "explanation": "double keeps decimal precision for averages."},
    ["Use double for averages", "Sum then divide by n", "Watch integer division"],
    "C language complete."))

C_REMAINING.append(mk("c-l16-04",
    "A palindrome checker reads a string and compares characters from both ends moving inward. "
    "If all match, it's a palindrome.",
    "Checking a palindrome is like reading a word forward and backward simultaneously.",
    "Palindrome checker",
    "int i = 0, j = len - 1;\nwhile (i < j) { if (s[i] != s[j]) { is_pal = 0; break; } i++; j--; }",
    '#include <stdio.h>\n#include <string.h>\nint main() {\n    char s[] = "radar";\n    int len = strlen(s);\n    int i = 0, j = len - 1, is_pal = 1;\n    while (i < j) { if (s[i] != s[j]) { is_pal = 0; break; } i++; j--; }\n    printf("%d\\n", is_pal);\n    return 0;\n}',
    "Not handling empty/single-char strings", "Empty and single-char strings are palindromes by definition.",
    "Check if \"radar\" is a palindrome, print 1 or 0.",
    '#include <stdio.h>\n#include <string.h>\nint main() {\n    char s[] = "radar";\n    // TODO\n    return 0;\n}',
    'int len = strlen(s);\nint i = 0, j = len - 1, is_pal = 1;\nwhile (i < j) { if (s[i] != s[j]) { is_pal = 0; break; } i++; j--; }\nprintf(\"%d\\n", is_pal);',
    "1",
    {"question": "Empty string is palindrome?", "options": ["yes", "no", "only if space", "error"], "correct": 0,
     "explanation": "An empty string reads the same forward and backward."},
    ["Compare from both ends inward", "Stop when i >= j", "Empty/single-char are palindromes"],
    "C language complete."))

print(f"Defined {len(C_REMAINING)} C remaining lessons")

n = write_lessons("lesson_content_c_batch3.py", "C_", "C", "c-lXX-XX", C_REMAINING)
print(f"Wrote {n} C lessons to lesson_content_c_batch3.py")
