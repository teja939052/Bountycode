"""Hand-crafted lesson content for C levels 4-6.

Continues from lesson_content.py (levels 1-3). Lesson ID format: c-l{level:02d}-{lesson:02d}
Target: bring C total to 100 lessons (existing 33 + these).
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


HAND_CRAFTED_C_BATCH2_LESSONS: dict[str, dict[str, Any]] = {}

HAND_CRAFTED_C_BATCH2_LESSONS.update(dict([

    # =========================================================================
    # LEVEL 4: FUNCTIONS
    # =========================================================================
    _lesson(
        lesson_id="c-l04-01",
        theory=(
            "A function is a named block of code that performs a specific task. Functions let you break a "
            "large program into smaller, reusable pieces. Every C program must have at least one function: "
            "main(). You can define your own functions and call them from main or from other functions."
        ),
        analogy=(
            "Think of a function like a kitchen appliance. A blender has one job: blend. You don't rewrite "
            "the blending logic every time you make a smoothie; you just call the blender."
        ),
        sections=[
            {
                "heading": "Function anatomy",
                "body": "A function has four parts: return type, name, parameter list, and body."
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            'int add(int a, int b) {\n'
            '    return a + b;\n'
            '}\n'
            '\n'
            'int main() {\n'
            '    int sum = add(5, 3);\n'
            '    printf("Sum = %d\\n", sum);\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Forgetting the return type", "fix": "Always specify return type (use void if none)."},
        ],
        exercise={
            "description": "Write multiply(int a, int b) returning the product; call it from main with 7 and 6.",
            "starter_code": '#include <stdio.h>\nint multiply(int a, int b) {\n    // TODO\n}\nint main() {\n    // TODO\n    return 0;\n}',
            "hints": "Use return a * b;\nCall multiply(7, 6) and print",
            "expected_output": "42",
        },
        quiz={
            "question": "What keyword indicates a function returns no value?",
            "options": ["null", "none", "void", "empty"],
            "correct": 2,
            "explanation": "void means the function does not return a value.",
        },
        key_takeaways=[
            "Functions break programs into reusable pieces",
            "Every C program needs main()",
            "Specify return type, name, parameters, and body",
        ],
        next_steps="Learn about function prototypes and declarations.",
    ),
    _lesson(
        lesson_id="c-l04-02",
        theory=(
            "A function prototype tells the compiler about a function's name, return type, and parameters "
            "before the function is defined. This lets you call a function defined later in the file."
        ),
        analogy=(
            "A prototype is like a restaurant menu — it tells you what dishes are available before the "
            "kitchen prepares them."
        ),
        sections=[
            {
                "heading": "Prototype syntax",
                "body": "return_type function_name(parameter_types);\nExample: int add(int, int);"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            'int add(int, int);\n'
            '\n'
            'int main() {\n'
            '    printf("%d\\n", add(5, 3));\n'
            '    return 0;\n'
            '}\n'
            'int add(int a, int b) {\n'
            '    return a + b;\n'
            '}'
        ),
        exercise={
            "description": "Declare a prototype for int power(int, int) before main; define after; call power(2, 3).",
            "starter_code": '#include <stdio.h>\n// TODO: prototype\nint main() {\n    // TODO\n    return 0;\n}\n// TODO: define power',
            "hints": "Prototype: int power(int, int);\nUse a loop to multiply base by itself exp times",
            "expected_output": "8",
        },
        quiz={
            "question": "Where must a prototype appear relative to its call?",
            "options": ["After", "Before", "Anywhere", "Never"],
            "correct": 1,
            "explanation": "The compiler must see the prototype before the call.",
        },
        key_takeaways=[
            "Prototypes let you call functions defined later",
            "Prototype matches the function signature",
            "Place prototypes before main or in headers",
        ],
        next_steps="Learn about passing arguments by value vs. reference.",
    ),
    _lesson(
        lesson_id="c-l04-03",
        theory=(
            "C passes arguments to functions by value — the function receives a copy. Changes inside the "
            "function do not affect the caller's variable. To modify the original, pass a pointer."
        ),
        analogy=(
            "Passing by value is like photocopying a document — write on the copy, the original stays unchanged."
        ),
        sections=[
            {
                "heading": "By value example",
                "body": "int x = 5;\nmodify(x);  // x is still 5 after the call"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            'void modify(int n) {\n    n = 99;\n}\n'
            '\n'
            'int main() {\n'
            '    int x = 5;\n'
            '    modify(x);\n'
            '    printf("%d\\n", x);  // prints 5\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Expecting changes inside a function to persist", "fix": "Pass a pointer to modify the original."},
        ],
        exercise={
            "description": "Write double_it(int n) that doubles by value; print x before and after to confirm unchanged.",
            "starter_code": '#include <stdio.h>\nvoid double_it(int n) {\n    n = n * 2;\n}\nint main() {\n    int x = 10;\n    // TODO\n    return 0;\n}',
            "hints": "Print x before and after calling double_it(x)",
            "expected_output": "Before: 10\nAfter: 10",
        },
        quiz={
            "question": "C passes arguments by?",
            "options": ["reference", "value", "name", "pointer"],
            "correct": 1,
            "explanation": "C always passes by value (a copy).",
        },
        key_takeaways=[
            "C passes arguments by value (copies)",
            "Changes inside a function do not affect the caller",
            "Use pointers to modify the original variable",
        ],
        next_steps="Learn about pointers and pass-by-reference.",
    ),
    _lesson(
        lesson_id="c-l04-04",
        theory=(
            "Recursion is when a function calls itself. Each recursive call creates a new stack frame. "
            "A recursive function must have a base case that stops recursion, otherwise stack overflow."
        ),
        analogy=(
            "Recursion is like Russian nesting dolls — open one to find another, until the smallest doll "
            "(the base case), then close them back up."
        ),
        sections=[
            {
                "heading": "Factorial recursively",
                "body": "factorial(n) = n * factorial(n-1), base case factorial(0) = 1."
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            'int factorial(int n) {\n'
            '    if (n <= 1) return 1;\n'
            '    return n * factorial(n - 1);\n'
            '}\n'
            '\n'
            'int main() {\n'
            '    printf("%d\\n", factorial(5));\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Missing base case", "fix": "Always include a condition that stops recursion."},
        ],
        exercise={
            "description": "Write recursive int fib(int n); fib(0)=0, fib(1)=1; print fib(6).",
            "starter_code": '#include <stdio.h>\nint fib(int n) {\n    // TODO\n}\nint main() {\n    printf("%d\\n", fib(6));\n    return 0;\n}',
            "hints": "Base: if n==0 return 0; if n==1 return 1;\nRecursive: return fib(n-1) + fib(n-2);",
            "expected_output": "8",
        },
        quiz={
            "question": "Every recursive function needs a?",
            "options": ["loop", "base case", "pointer", "struct"],
            "correct": 1,
            "explanation": "A base case stops the recursion.",
        },
        key_takeaways=[
            "A function can call itself",
            "Every recursive function needs a base case",
            "Each call uses stack memory",
        ],
        next_steps="Learn about recursion risks vs. iteration.",
    ),
    # =========================================================================
    # LEVEL 5: ARRAYS
    # =========================================================================
    _lesson(
        lesson_id="c-l05-01",
        theory=(
            "An array is a collection of elements of the same type stored in contiguous memory. "
            "Access by index starting at 0. Arrays have fixed size declared at creation."
        ),
        analogy=(
            "An array is like a row of mailboxes — each has a number (index) and holds one item."
        ),
        sections=[
            {
                "heading": "Declaration",
                "body": "int arr[5] = {10, 20, 30, 40, 50};\narr[0] is 10, arr[4] is 50."
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            'int main() {\n'
            '    int arr[5] = {10, 20, 30, 40, 50};\n'
            '    printf("%d\\n", arr[2]);\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Accessing index out of bounds", "fix": "Valid indices are 0 to size-1."},
        ],
        exercise={
            "description": "Declare an array of 5 integers and print each using a loop.",
            "starter_code": '#include <stdio.h>\nint main() {\n    int arr[5] = {1, 2, 3, 4, 5};\n    // TODO\n    return 0;\n}',
            "hints": "for (int i = 0; i < 5; i++)\nPrint arr[i]",
            "expected_output": "1 2 3 4 5",
        },
        quiz={
            "question": "Array indices start at?",
            "options": ["1", "0", "size-1", "any"],
            "correct": 1,
            "explanation": "C arrays are zero-indexed.",
        },
        key_takeaways=[
            "Arrays store same-type elements contiguously",
            "Indices start at 0",
            "Fixed size once declared",
        ],
        next_steps="Learn about passing arrays to functions.",
    ),
    _lesson(
        lesson_id="c-l05-02",
        theory=(
            "When you pass an array to a function, C passes a pointer to the first element. The function "
            "can modify the original array. Pass the size separately because C does not carry length."
        ),
        analogy=(
            "Passing an array is like giving someone a building's address — they can change the rooms inside."
        ),
        sections=[
            {
                "heading": "Array parameter",
                "body": "void print_array(int arr[], int size) { for (int i = 0; i < size; i++) printf(\"%d \", arr[i]); }"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            'void print_array(int arr[], int size) {\n'
            '    for (int i = 0; i < size; i++)\n'
            '        printf("%d ", arr[i]);\n'
            '    printf("\\n");\n'
            '}\n'
            '\n'
            'int main() {\n'
            '    int nums[] = {1, 2, 3, 4, 5};\n'
            '    print_array(nums, 5);\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Forgetting to pass the size", "fix": "Always pass array length separately."},
        ],
        exercise={
            "description": "Write sum_array(int arr[], int size) returning the sum; test with {10, 20, 30}.",
            "starter_code": '#include <stdio.h>\nint sum_array(int arr[], int size) {\n    // TODO\n}\nint main() {\n    int nums[] = {10, 20, 30};\n    // TODO\n    return 0;\n}',
            "hints": "sum=0, loop add arr[i]\nReturn sum",
            "expected_output": "60",
        },
        quiz={
            "question": "When passed to a function, an array becomes?",
            "options": ["a copy", "a pointer", "a struct", "nothing"],
            "correct": 1,
            "explanation": "Arrays decay to a pointer to their first element.",
        },
        key_takeaways=[
            "Arrays decay to pointers when passed to functions",
            "Pass size separately",
            "Functions can modify original array elements",
        ],
        next_steps="Learn about multidimensional arrays.",
    ),
    _lesson(
        lesson_id="c-l05-03",
        theory=(
            "A multidimensional array is an array of arrays. A 2D array is useful for matrices and grids. "
            "Declaration: int matrix[rows][cols]. Access: matrix[row][col]."
        ),
        analogy=(
            "A 2D array is like a spreadsheet — rows and columns, each cell holding one value."
        ),
        sections=[
            {
                "heading": "2D array",
                "body": "int matrix[3][3] = {{1,2,3},{4,5,6},{7,8,9}};\nAccess: matrix[row][col]"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            'int main() {\n'
            '    int matrix[2][3] = {{1, 2, 3}, {4, 5, 6}};\n'
            '    printf("%d\\n", matrix[1][2]);\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Confusing row and column order", "fix": "matrix[row][col] — row first."},
        ],
        exercise={
            "description": "Declare a 2x3 array and print element at row 1, column 2.",
            "starter_code": '#include <stdio.h>\nint main() {\n    int matrix[2][3] = {{1, 2, 3}, {4, 5, 6}};\n    // TODO\n    return 0;\n}',
            "hints": "printf with matrix[1][2]",
            "expected_output": "6",
        },
        quiz={
            "question": "Access element at row r, column c?",
            "options": ["matrix[c][r]", "matrix[r][c]", "matrix(r,c)", "matrix[c,r]"],
            "correct": 1,
            "explanation": "Row index first, then column index.",
        },
        key_takeaways=[
            "2D arrays are arrays of arrays",
            "Declaration: type[name][cols]",
            "Access: array[row][col]",
        ],
        next_steps="Learn about strings as character arrays.",
    ),
    # =========================================================================
    # LEVEL 6: STRINGS
    # =========================================================================
    _lesson(
        lesson_id="c-l06-01",
        theory=(
            "C has no built-in string type. Strings are character arrays terminated by a null character "
            "'\\0'. String literals automatically include '\\0'."
        ),
        analogy=(
            "A C string is like a train of boxcars — each holds one character, and the last has a "
            "special marker ('\\0') that marks the end."
        ),
        sections=[
            {
                "heading": "String declaration",
                "body": "char name[] = \"Alice\";  // {'A','l','i','c','e','\\\\0'}"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            'int main() {\n'
            '    char name[] = "Alice";\n'
            '    printf("%s\\n", name);\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Forgetting the null terminator", "fix": "String literals add it; manual arrays need it."},
        ],
        exercise={
            "description": "Declare a char array with your name and print it using %s.",
            "starter_code": '#include <stdio.h>\nint main() {\n    char name[] = "YOUR_NAME";\n    // TODO\n    return 0;\n}',
            "hints": "printf(\"%s\\n\", name);",
            "expected_output": "YOUR_NAME",
        },
        quiz={
            "question": "C strings are terminated by?",
            "options": ["\\\\0", "\\\\n", "NULL", "space"],
            "correct": 0,
            "explanation": "The null character '\\\\0' marks the end of a C string.",
        },
        key_takeaways=[
            "Strings are char arrays with '\\\\0' terminator",
            "Use %s format specifier",
            "String literals include '\\\\0' automatically",
        ],
        next_steps="Learn about string library functions.",
    ),
    _lesson(
        lesson_id="c-l06-02",
        theory=(
            "The <string.h> library provides string functions: strcpy (copy), strcat (concatenate), "
            "strcmp (compare), strlen (length). Ensure destination buffers are large enough."
        ),
        analogy=(
            "String functions are tools for working with trains — couple cars (strcat), copy "
            "the train (strcpy), compare trains (strcmp), count cars (strlen)."
        ),
        sections=[
            {
                "heading": "Common functions",
                "body": "strlen(s) — length\nstrcpy(d, s) — copy\nstrcat(d, s) — append\nstrcmp(s1, s2) — compare (0 if equal)"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            '#include <string.h>\n'
            'int main() {\n'
            '    char a[20] = "Hello";\n'
            '    char b[20] = "World";\n'
            '    strcat(a, " ");\n'
            '    strcat(a, b);\n'
            '    printf("%s\\n", a);\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Buffer overflow", "fix": "Make destination arrays large enough."},
        ],
        exercise={
            "description": "strcpy \"Hello\" into an array, strcat \" World\", print result.",
            "starter_code": '#include <stdio.h>\n#include <string.h>\nint main() {\n    char result[30];\n    // TODO\n    return 0;\n}',
            "hints": "strcpy(result, \"Hello\");\nstrcat(result, \" World\");\nprintf(\"%s\\n\", result);",
            "expected_output": "Hello World",
        },
        quiz={
            "question": "strcmp returns 0 when strings are?",
            "options": ["different", "equal", "empty", "long"],
            "correct": 1,
            "explanation": "strcmp returns 0 when the strings are equal.",
        },
        key_takeaways=[
            "<string.h> provides string functions",
            "Watch buffer sizes",
            "strcmp returns 0 when equal",
        ],
        next_steps="Learn about pointers.",
    ),
    # =========================================================================
    # LEVEL 7: POINTERS
    # =========================================================================
    _lesson(
        lesson_id="c-l07-01",
        theory=(
            "A pointer is a variable that stores a memory address instead of a value. Declare with * "
            "(int *p), get an address with & (&x), dereference with * (*p gives the value at the address)."
        ),
        analogy=(
            "A pointer is like a slip of paper with a house address — the paper isn't the house, it tells "
            "you where to find it."
        ),
        sections=[
            {
                "heading": "Declare and use",
                "body": "int x = 42;\nint *p = &x;  // p holds address of x\nprintf(\"%d\", *p);  // 42 (dereference)"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            'int main() {\n'
            '    int x = 42;\n'
            '    int *p = &x;\n'
            '    printf("*p=%d\\n", *p);\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Using *p without initializing p", "fix": "Always initialize pointers (to &var or NULL)."},
        ],
        exercise={
            "description": "Declare int x=7, pointer p to x, print *p.",
            "starter_code": '#include <stdio.h>\nint main() {\n    int x = 7;\n    // TODO\n    return 0;\n}',
            "hints": "int *p = &x;\nprintf(\"%d\\n\", *p);",
            "expected_output": "7",
        },
        quiz={
            "question": "What does &x give?",
            "options": ["value of x", "address of x", "a copy of x", "nothing"],
            "correct": 1,
            "explanation": "& is the address-of operator.",
        },
        key_takeaways=[
            "Pointers store memory addresses",
            "& gets the address, * dereferences",
            "Initialize pointers before use",
        ],
        next_steps="Learn pointer arithmetic.",
    ),
    _lesson(
        lesson_id="c-l07-02",
        theory=(
            "Pointer arithmetic: adding an integer to a pointer moves it by that many elements (not bytes). "
            "For int *p, p+1 advances by sizeof(int) bytes. Arrays and pointers are interchangeable."
        ),
        analogy=(
            "Pointer arithmetic is like skipping hotel rooms by number — room 101 to 102 is one step."
        ),
        sections=[
            {
                "heading": "p and p+1",
                "body": "int arr[3] = {10,20,30};\nint *p = arr;\nprintf(\"%d %d\", *p, *(p+1));  // 10 20"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            'int main() {\n'
            '    int arr[3] = {10,20,30};\n'
            '    int *p = arr;\n'
            '    printf("%d %d\\n", *p, *(p+1));\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Thinking p+1 moves by 1 byte", "fix": "p+1 moves by sizeof(int) elements."},
        ],
        exercise={
            "description": "Print *p and *(p+1) for arr={5,15,25}.",
            "starter_code": '#include <stdio.h>\nint main() {\n    int arr[3] = {5,15,25};\n    int *p = arr;\n    // TODO\n    return 0;\n}',
            "hints": "printf(\"%d %d\\n\", *p, *(p+1));",
            "expected_output": "5 15",
        },
        quiz={
            "question": "For int *p, p+1 points to?",
            "options": ["next byte", "next int", "previous int", "same int"],
            "correct": 1,
            "explanation": "Pointer arithmetic scales by element size.",
        },
        key_takeaways=[
            "p+1 advances by sizeof(int)",
            "Pointers and arrays are closely related",
            "Be careful with bounds",
        ],
        next_steps="Learn NULL pointers and void pointers.",
    ),
    _lesson(
        lesson_id="c-l07-03",
        theory=(
            "NULL is a special pointer value meaning \"points to nothing\" (address 0). Always check for NULL "
            "before dereferencing. A void pointer (void *) can point to any type but must be cast before use."
        ),
        analogy=(
            "NULL is like an envelope with no address. A void pointer is like an unlabelled package — know "
            "what's inside before opening."
        ),
        sections=[
            {
                "heading": "NULL check",
                "body": "if (p != NULL) { printf(\"%d\", *p); }"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            'int main() {\n'
            '    int *p = NULL;\n'
            '    if (p != NULL) printf("%d\\n", *p);\n'
            '    else printf("p is NULL\\n");\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Dereferencing NULL", "fix": "Check p != NULL before *p."},
        ],
        exercise={
            "description": "Declare p=NULL, check it, print a message.",
            "starter_code": '#include <stdio.h>\nint main() {\n    int *p = NULL;\n    // TODO\n    return 0;\n}',
            "hints": "if (p != NULL) ... else printf(\"NULL\\n\");",
            "expected_output": "p is NULL",
        },
        quiz={
            "question": "NULL represents?",
            "options": ["0 value", "no address", "empty string", "false"],
            "correct": 1,
            "explanation": "NULL means the pointer points to nothing valid.",
        },
        key_takeaways=[
            "NULL means no valid address",
            "Check for NULL before dereferencing",
            "void * needs casting to dereference",
        ],
        next_steps="Learn pointers and arrays together.",
    ),
    _lesson(
        lesson_id="c-l07-04",
        theory=(
            "The name of an array decays to a pointer to its first element. So arr and &arr[0] are the same "
            "address, and arr[i] is equivalent to *(arr + i). You cannot reassign arr."
        ),
        analogy=(
            "The array name is like a nickname for the first house on the street — it points to where the row begins."
        ),
        sections=[
            {
                "heading": "Array equals pointer",
                "body": "int arr[3] = {1,2,3};\narr[0] == *arr\narr[1] == *(arr+1)"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            'int main() {\n'
            '    int arr[3] = {1,2,3};\n'
            '    printf("%d %d\\n", arr[0], *arr);\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Thinking arr can be reassigned", "fix": "arr is a fixed address; you cannot do arr++."},
        ],
        exercise={
            "description": "Print arr[0] and *arr to show they are equal.",
            "starter_code": '#include <stdio.h>\nint main() {\n    int arr[3] = {10,20,30};\n    // TODO\n    return 0;\n}',
            "hints": "printf(\"%d %d\\n\", arr[0], *arr);",
            "expected_output": "10 10",
        },
        quiz={
            "question": "arr[i] is equivalent to?",
            "options": ["*(arr+i)", "&arr[i]", "arr+i", "*arr+i"],
            "correct": 0,
            "explanation": "Array subscript is pointer dereference with offset.",
        },
        key_takeaways=[
            "Array name decays to pointer to first element",
            "arr[i] == *(arr+i)",
            "Cannot reassign the array name",
        ],
        next_steps="Learn function pointers.",
    ),
    _lesson(
        lesson_id="c-l07-05",
        theory=(
            "A function pointer stores the address of a function. You can pass functions as arguments, "
            "store them in arrays, and call them indirectly. Declaration: int (*fp)(int, int);"
        ),
        analogy=(
            "A function pointer is like a business card for a specialist — you hold their contact and call them when needed."
        ),
        sections=[
            {
                "heading": "Declare and call",
                "body": "int add(int a, int b){return a+b;}\nint (*fp)(int,int) = add;\nfp(3,4)  // 7"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            'int add(int a, int b) { return a + b; }\n'
            'int main() {\n'
            '    int (*fp)(int, int) = add;\n'
            '    printf("%d\\n", fp(3, 4));\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Forgetting parentheses around *fp", "fix": "Write int (*fp)(int,int), not int *fp(int,int)."},
        ],
        exercise={
            "description": "Declare fp pointing to add, call fp(2,3), print.",
            "starter_code": '#include <stdio.h>\nint add(int a, int b) { return a + b; }\nint main() {\n    // TODO\n    return 0;\n}',
            "hints": "int (*fp)(int,int) = add;\nprintf(\"%d\\n\", fp(2,3));",
            "expected_output": "5",
        },
        quiz={
            "question": "Correct declaration of function pointer (two ints, returns int)?",
            "options": ["int *fp(int,int)", "int (*fp)(int,int)", "int fp*(int,int)", "int *fp(int,int)"],
            "correct": 1,
            "explanation": "Parentheses make fp a pointer, not a function returning a pointer.",
        },
        key_takeaways=[
            "Function pointers store function addresses",
            "Use (*fp)(args) to call",
            "Useful for callbacks and dispatch tables",
        ],
        next_steps="Learn structures.",
    ),
    # =========================================================================
    # LEVEL 8: STRUCTURES
    # =========================================================================
    _lesson(
        lesson_id="c-l08-01",
        theory=(
            "A struct groups related variables of different types under one name. Define with "
            "struct Tag { members; }; access members with . (dot) for variables."
        ),
        analogy=(
            "A struct is like a folder holding related documents — name, age, score together."
        ),
        sections=[
            {
                "heading": "Define and use",
                "body": "struct Student { char name[20]; int age; };\nstruct Student s = {\"Ada\", 20};\ns.name"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            'struct Student { char name[20]; int age; };\n'
            'int main() {\n'
            '    struct Student s = {"Ada", 20};\n'
            '    printf("%s %d\\n", s.name, s.age);\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Using -> instead of . for struct variables", "fix": "Use . for struct objects, -> for pointers."},
        ],
        exercise={
            "description": "Create struct Student, set name and age, print both.",
            "starter_code": '#include <stdio.h>\nstruct Student { char name[20]; int age; };\nint main() {\n    struct Student s;\n    // TODO\n    return 0;\n}',
            "hints": "s = (struct Student){\"Ada\", 20};\nor set s.name and s.age",
            "expected_output": "Ada 20",
        },
        quiz={
            "question": "Access member of struct variable s?",
            "options": ["s->name", "s.name", "s*.name", "name.s"],
            "correct": 1,
            "explanation": "Use dot (.) for struct variables, arrow (->) for pointers.",
        },
        key_takeaways=[
            "structs group related data",
            "Use . to access members",
            "Initialize with brace list",
        ],
        next_steps="Learn struct pointers and typedef.",
    ),
    _lesson(
        lesson_id="c-l08-02",
        theory=(
            "typedef creates an alias for a type. typedef struct Student Student; lets you write "
            "Student s; instead of struct Student s;."
        ),
        analogy=(
            "typedef is like giving a nickname to a long title so you can refer to it more easily."
        ),
        sections=[
            {
                "heading": "typedef example",
                "body": "typedef struct { char name[20]; int age; } Student;\nStudent s = {\"Ada\", 20};"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            'typedef struct { char name[20]; int age; } Student;\n'
            'int main() {\n'
            '    Student s = {"Ada", 20};\n'
            '    printf("%s %d\\n", s.name, s.age);\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Forgetting semicolon after typedef struct", "fix": "End with } Alias;"},
        ],
        exercise={
            "description": "typedef Point for {int x; int y;}, create one, print.",
            "starter_code": '#include <stdio.h>\n// TODO typedef\nint main() {\n    // TODO\n    return 0;\n}',
            "hints": "typedef struct { int x; int y; } Point;\nPoint p = {3, 4};\nprintf(\"%d %d\\n\", p.x, p.y);",
            "expected_output": "3 4",
        },
        quiz={
            "question": "What does typedef do?",
            "options": ["creates a new type", "creates an alias for a type", "deletes a type", "converts types"],
            "correct": 1,
            "explanation": "typedef creates an alias for an existing type.",
        },
        key_takeaways=[
            "typedef creates type aliases",
            "Makes struct usage cleaner",
            "Write Point p; instead of struct Point p;",
        ],
        next_steps="Learn arrays of structs.",
    ),
    _lesson(
        lesson_id="c-l08-03",
        theory=(
            "An array of structs stores multiple records. Each element is a full struct. Access: "
            "students[i].name. Useful for tables like employee records."
        ),
        analogy=(
            "An array of structs is like a filing cabinet — each folder is a complete record."
        ),
        sections=[
            {
                "heading": "Array of structs",
                "body": "struct Student s[2];\ns[0] = (struct Student){\"Ada\", 20};"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            'struct Student { char name[20]; int age; };\n'
            'int main() {\n'
            '    struct Student s[2] = {{"Ada", 20}, {"Bob", 22}};\n'
            '    printf("%s %d\\n", s[1].name, s[1].age);\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Forgetting braces for each struct", "fix": "Use {{...}, {...}} for array of structs."},
        ],
        exercise={
            "description": "Array of 2 structs, print second student's name and age.",
            "starter_code": '#include <stdio.h>\nstruct Student { char name[20]; int age; };\nint main() {\n    struct Student s[2];\n    // TODO\n    return 0;\n}',
            "hints": "s[0] = (struct Student){\"Ada\", 20};\ns[1] = (struct Student){\"Bob\", 22};",
            "expected_output": "Bob 22",
        },
        quiz={
            "question": "Access age of students[1]?",
            "options": ["students->age", "students[1].age", "students.age[1]", "students(1).age"],
            "correct": 1,
            "explanation": "Index first, then dot member access.",
        },
        key_takeaways=[
            "Array of structs holds multiple records",
            "students[i].member accesses a field",
            "Use double braces for initialization",
        ],
        next_steps="Learn passing structs to functions.",
    ),
    _lesson(
        lesson_id="c-l08-04",
        theory=(
            "Pass a struct to a function by value (copy) or by pointer (efficient, allows modification). "
            "For large structs, prefer passing a pointer."
        ),
        analogy=(
            "Passing by value is photocopying a folder; passing by pointer is giving the folder's address."
        ),
        sections=[
            {
                "heading": "Pass by pointer",
                "body": "void print_student(struct Student *s) { printf(\"%s %d\\n\", s->name, s->age); }"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            'struct Student { char name[20]; int age; };\n'
            'void print_student(struct Student *s) {\n'
            '    printf("%s %d\\n", s->name, s->age);\n'
            '}\n'
            'int main() {\n'
            '    struct Student s = {"Ada", 20};\n'
            '    print_student(&s);\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Using . instead of -> with a pointer", "fix": "Use s->member for pointer to struct."},
        ],
        exercise={
            "description": "Write print_student taking struct Student*, call with &s.",
            "starter_code": '#include <stdio.h>\nstruct Student { char name[20]; int age; };\n// TODO print_student\nint main() {\n    struct Student s = {"Ada", 20};\n    // TODO\n    return 0;\n}',
            "hints": "void print_student(struct Student *s){ printf(\"%s %d\\n\", s->name, s->age); }\nprint_student(&s);",
            "expected_output": "Ada 20",
        },
        quiz={
            "question": "Arrow -> is used with?",
            "options": ["struct variables", "pointers to structs", "arrays", "functions"],
            "correct": 1,
            "explanation": "s->member is shorthand for (*s).member when s is a pointer.",
        },
        key_takeaways=[
            "Pass structs by pointer for efficiency",
            "Use -> with struct pointers",
            "&s passes the address",
        ],
        next_steps="Learn unions.",
    ),
    _lesson(
        lesson_id="c-l08-05",
        theory=(
            "A union is like a struct but all members share the same memory location. Only one member "
            "holds a value at a time. Size = largest member."
        ),
        analogy=(
            "A union is like a single box holding either a hammer or a screwdriver, not both at once."
        ),
        sections=[
            {
                "heading": "Union example",
                "body": "union Data { int i; float f; char c; };\nunion Data d;\nd.i = 10;"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            'union Data { int i; float f; char c; };\n'
            'int main() {\n'
            '    union Data d;\n'
            '    d.i = 10;\n'
            '    printf("%d\\n", d.i);\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Reading a different member than last written", "fix": "Only read the member last assigned."},
        ],
        exercise={
            "description": "Create union Data, set i=10, print i.",
            "starter_code": '#include <stdio.h>\nunion Data { int i; float f; char c; };\nint main() {\n    union Data d;\n    // TODO\n    return 0;\n}',
            "hints": "d.i = 10;\nprintf(\"%d\\n\", d.i);",
            "expected_output": "10",
        },
        quiz={
            "question": "Union size equals?",
            "options": ["sum of members", "largest member", "smallest member", "always 4"],
            "correct": 1,
            "explanation": "All members share memory, so size = largest member.",
        },
        key_takeaways=[
            "Unions share memory among members",
            "Only one member valid at a time",
            "Size = largest member",
        ],
        next_steps="Learn dynamic memory.",
    ),
    # =========================================================================
    # LEVEL 9: DYNAMIC MEMORY
    # =========================================================================
    _lesson(
        lesson_id="c-l09-01",
        theory=(
            "malloc(size_t size) allocates bytes on the heap and returns void*, or NULL on failure. "
            "Cast to your pointer type, check for NULL, and free() when done."
        ),
        analogy=(
            "malloc is like reserving a storage unit of a specific size — get a key (pointer), return it (free) when done."
        ),
        sections=[
            {
                "heading": "malloc example",
                "body": "int *p = (int *)malloc(5 * sizeof(int));\nif (p == NULL) { /* handle */ }\nfree(p);"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            '#include <stdlib.h>\n'
            'int main() {\n'
            '    int *p = (int *)malloc(5 * sizeof(int));\n'
            '    if (p == NULL) return 1;\n'
            '    p[0] = 10;\n'
            '    printf("%d\\n", p[0]);\n'
            '    free(p);\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Forgetting to free allocated memory", "fix": "Call free() for every malloc()."},
        ],
        exercise={
            "description": "malloc space for 5 ints, set p[0]=42, print, free.",
            "starter_code": '#include <stdio.h>\n#include <stdlib.h>\nint main() {\n    int *p = NULL;\n    // TODO\n    return 0;\n}',
            "hints": "p = (int *)malloc(5 * sizeof(int));\nif (p != NULL) { p[0]=42; printf(\"%d\\n\", p[0]); free(p); }",
            "expected_output": "42",
        },
        quiz={
            "question": "malloc returns NULL when?",
            "options": ["always", "allocation fails", "size is 0", "program starts"],
            "correct": 1,
            "explanation": "NULL signals allocation failure; always check.",
        },
        key_takeaways=[
            "malloc allocates heap memory",
            "Check for NULL",
            "free to avoid leaks",
        ],
        next_steps="Learn calloc and realloc.",
    ),
    _lesson(
        lesson_id="c-l09-02",
        theory=(
            "calloc(count, size) allocates memory for count elements of size bytes and zero-initializes "
            "all bytes. Unlike malloc, memory starts at zero."
        ),
        analogy=(
            "calloc is like a storage unit pre-cleaned and empty (all zeros); malloc gives whatever was left behind."
        ),
        sections=[
            {
                "heading": "calloc example",
                "body": "int *arr = (int *)calloc(5, sizeof(int));\n// all 5 ints are 0"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            '#include <stdlib.h>\n'
            'int main() {\n'
            '    int *arr = (int *)calloc(5, sizeof(int));\n'
            '    if (arr == NULL) return 1;\n'
            '    printf("%d\\n", arr[2]);\n'
            '    free(arr);\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Assuming malloc zeroes memory", "fix": "Use calloc if you need zero-initialized memory."},
        ],
        exercise={
            "description": "calloc 5 ints, print arr[2] (should be 0), free.",
            "starter_code": '#include <stdio.h>\n#include <stdlib.h>\nint main() {\n    int *arr = NULL;\n    // TODO\n    return 0;\n}',
            "hints": "arr = (int *)calloc(5, sizeof(int));\nprintf(\"%d\\n\", arr[2]);",
            "expected_output": "0",
        },
        quiz={
            "question": "Difference between malloc and calloc?",
            "options": ["calloc zeroes memory", "malloc is faster", "calloc is larger", "no difference"],
            "correct": 0,
            "explanation": "calloc initializes to zero; malloc leaves garbage.",
        },
        key_takeaways=[
            "calloc zero-initializes",
            "Use for arrays needing zero start",
            "free when done",
        ],
        next_steps="Learn realloc.",
    ),
    _lesson(
        lesson_id="c-l09-03",
        theory=(
            "realloc(ptr, new_size) changes the size of an allocated block. It may move the block to a "
            "new address. Always assign to a temporary pointer to avoid losing the original on failure."
        ),
        analogy=(
            "realloc is like resizing a storage unit — your belongings might move to a bigger unit elsewhere."
        ),
        sections=[
            {
                "heading": "realloc safe pattern",
                "body": "int *tmp = realloc(p, 10 * sizeof(int));\nif (tmp != NULL) p = tmp;"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            '#include <stdlib.h>\n'
            'int main() {\n'
            '    int *p = (int *)malloc(5 * sizeof(int));\n'
            '    int *tmp = (int *)realloc(p, 10 * sizeof(int));\n'
            '    if (tmp != NULL) p = tmp;\n'
            '    p[7] = 77;\n'
            '    printf("%d\\n", p[7]);\n'
            '    free(p);\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "p = realloc(p, ...) directly", "fix": "Use a temporary pointer to avoid leaking p on failure."},
        ],
        exercise={
            "description": "malloc 5 ints, realloc to 10, set p[7]=77, print, free.",
            "starter_code": '#include <stdio.h>\n#include <stdlib.h>\nint main() {\n    int *p = NULL;\n    // TODO\n    return 0;\n}',
            "hints": "p = malloc(5*sizeof(int));\nint *tmp = realloc(p, 10*sizeof(int));\nif (tmp) p = tmp;",
            "expected_output": "77",
        },
        quiz={
            "question": "Safe realloc pattern uses?",
            "options": ["direct assignment", "temporary pointer", "malloc again", "free first"],
            "correct": 1,
            "explanation": "Temporary pointer prevents losing the original block if realloc fails.",
        },
        key_takeaways=[
            "realloc resizes heap blocks",
            "Use temporary pointer",
            "May move to new address",
        ],
        next_steps="Learn file handling.",
    ),
    # =========================================================================
    # LEVEL 10: FILE HANDLING
    # =========================================================================
    _lesson(
        lesson_id="c-l10-01",
        theory=(
            "FILE * is a stream type for file I/O. fopen(filename, mode) opens a file (modes: \"r\", \"w\", \"a\"). "
            "Check for NULL, fclose() when done."
        ),
        analogy=(
            "fopen is like opening a door to a room. \"r\" read-only, \"w\" write (creates/truncates), \"a\" append."
        ),
        sections=[
            {
                "heading": "fopen/fclose",
                "body": "FILE *f = fopen(\"data.txt\", \"w\");\nif (f == NULL) { /* error */ }\nfclose(f);"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            'int main() {\n'
            '    FILE *f = fopen("output.txt", "w");\n'
            '    if (f == NULL) return 1;\n'
            '    fprintf(f, "Hello file\\n");\n'
            '    fclose(f);\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Forgetting fclose", "fix": "Always fclose to flush buffers and close."},
        ],
        exercise={
            "description": "Open \"output.txt\" in write mode, write a line, close.",
            "starter_code": '#include <stdio.h>\nint main() {\n    FILE *f = NULL;\n    // TODO\n    return 0;\n}',
            "hints": "f = fopen(\"output.txt\", \"w\");\nif (f != NULL) { fprintf(f, \"Hello\\n\"); fclose(f); }",
            "expected_output": "writes Hello to output.txt",
        },
        quiz={
            "question": "Mode \"a\" means?",
            "options": ["read", "write (truncate)", "append", "read+write"],
            "correct": 2,
            "explanation": "\"a\" opens for appending at end of file.",
        },
        key_takeaways=[
            "fopen opens a file stream",
            "Check for NULL",
            "fclose when done",
        ],
        next_steps="Learn fprintf and fscanf.",
    ),
    _lesson(
        lesson_id="c-l10-02",
        theory=(
            "fprintf writes formatted text to a file; fscanf reads formatted input from a file. Use feof() "
            "to detect end-of-file when reading."
        ),
        analogy=(
            "fprintf is speaking into a microphone connected to a file; fscanf is listening to a file."
        ),
        sections=[
            {
                "heading": "fprintf/fscanf",
                "body": "fprintf(f, \"%d %s\\n\", 42, \"answer\");\nfscanf(f, \"%d %s\", &n, str);"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            'int main() {\n'
            '    FILE *f = fopen("data.txt", "w");\n'
            '    fprintf(f, "42 answer\\n");\n'
            '    fclose(f);\n'
            '    f = fopen("data.txt", "r");\n'
            '    int n; char s[20];\n'
            '    fscanf(f, "%d %s", &n, s);\n'
            '    printf("%d %s\\n", n, s);\n'
            '    fclose(f);\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Using printf instead of fprintf for files", "fix": "Use fprintf with FILE* as first arg."},
        ],
        exercise={
            "description": "Write \"7 lucky\" to data.txt with fprintf, read back and print.",
            "starter_code": '#include <stdio.h>\nint main() {\n    FILE *f = NULL;\n    // TODO\n    return 0;\n}',
            "hints": "fprintf(f, \"7 lucky\\n\");\nfscanf(f, \"%d %s\", &n, s);",
            "expected_output": "7 lucky",
        },
        quiz={
            "question": "fprintf first argument is?",
            "options": ["format string", "FILE pointer", "value", "filename"],
            "correct": 1,
            "explanation": "fprintf(stream, format, ...) — stream first.",
        },
        key_takeaways=[
            "fprintf writes to file",
            "fscanf reads from file",
            "Check for NULL",
        ],
        next_steps="Learn preprocessor directives.",
    ),
    # =========================================================================
    # LEVEL 11: PREPROCESSOR
    # =========================================================================
    _lesson(
        lesson_id="c-l11-01",
        theory=(
            "The preprocessor runs before compilation. #include inserts header contents. #define MACRO value "
            "defines a constant."
        ),
        analogy=(
            "The preprocessor is like an editor that rewrites your code before the compiler sees it."
        ),
        sections=[
            {
                "heading": "#define and #include",
                "body": "#define MAX 100\n#include <stdio.h>"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            '#define PI 3.14\n'
            'int main() {\n'
            '    printf("%f\\n", PI);\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Putting semicolon in #define value", "fix": "#define MAX 100 (no semicolon)."},
        ],
        exercise={
            "description": "Define PI as 3.14 and print it.",
            "starter_code": '#include <stdio.h>\n// TODO\nint main() {\n    // TODO\n    return 0;\n}',
            "hints": "#define PI 3.14\nprintf(\"%f\\n\", PI);",
            "expected_output": "3.140000",
        },
        quiz={
            "question": "#define is handled by?",
            "options": ["compiler", "preprocessor", "linker", "loader"],
            "correct": 1,
            "explanation": "The preprocessor handles # directives before compilation.",
        },
        key_takeaways=[
            "#include inserts headers",
            "#define defines constants",
            "Preprocessor runs first",
        ],
        next_steps="Learn header guards.",
    ),
    _lesson(
        lesson_id="c-l11-02",
        theory=(
            "Header guards (#ifndef / #define / #endif) prevent a header from being included multiple times, "
            "avoiding redefinition errors."
        ),
        analogy=(
            "A header guard is like a seal on a bottle — once opened, it won't be processed again."
        ),
        sections=[
            {
                "heading": "Header guard",
                "body": "#ifndef MYHEADER_H\n#define MYHEADER_H\n// declarations\n#endif"
            },
        ],
        code_example=_code(
            '#ifndef UTILS_H\n'
            '#define UTILS_H\n'
            'int add(int, int);\n'
            '#endif'
        ),
        common_mistakes=[
            {"mistake": "Forgetting #endif", "fix": "Always close the guard with #endif."},
        ],
        exercise={
            "description": "Write a header guard around int add(int, int);",
            "starter_code": "// TODO\nint add(int, int);\n// TODO",
            "hints": "#ifndef UTILS_H\n#define UTILS_H\n... \n#endif",
            "expected_output": "(header file, no output)",
        },
        quiz={
            "question": "Header guards prevent?",
            "options": ["multiple inclusion", "compiler warnings", "linker errors", "runtime crashes"],
            "correct": 0,
            "explanation": "They prevent a header from being processed more than once.",
        },
        key_takeaways=[
            "#ifndef/#define/#endif pattern",
            "Prevents redefinition errors",
            "Use unique guard names",
        ],
        next_steps="Learn storage classes.",
    ),
    # =========================================================================
    # LEVEL 12: STORAGE CLASSES
    # =========================================================================
    _lesson(
        lesson_id="c-l12-01",
        theory=(
            "Storage classes determine lifetime and scope: auto (local, default), static (persists between "
            "calls), register (CPU storage hint), extern (global across files)."
        ),
        analogy=(
            "Storage classes are like rental agreements: auto is a daily rental, static is a long-term lease."
        ),
        sections=[
            {
                "heading": "static example",
                "body": "void count() { static int n = 0; n++; printf(\"%d\", n); }"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            'void count() {\n'
            '    static int n = 0;\n'
            '    n++;\n'
            '    printf("%d ", n);\n'
            '}\n'
            'int main() {\n'
            '    count(); count(); count();\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Thinking static resets each call", "fix": "static variables keep value between calls."},
        ],
        exercise={
            "description": "Call count() three times; observe static incrementing.",
            "starter_code": '#include <stdio.h>\nvoid count() {\n    // TODO static int n = 0; n++; printf\n}\nint main() { count(); count(); count(); return 0; }',
            "hints": "static int n = 0;\nn++;\nprintf(\"%d \", n);",
            "expected_output": "1 2 3 ",
        },
        quiz={
            "question": "static local variable keeps value?",
            "options": ["between calls", "forever", "never", "only once"],
            "correct": 0,
            "explanation": "static local variables persist across function calls.",
        },
        key_takeaways=[
            "auto = local default",
            "static = persists between calls",
            "extern = across files",
        ],
        next_steps="Learn extern and register.",
    ),
    _lesson(
        lesson_id="c-l12-02",
        theory=(
            "extern declares a variable defined in another file, enabling multi-file programs. register "
            "suggests CPU storage (modern compilers often ignore)."
        ),
        analogy=(
            "extern is like a reference to a file kept in another office — you declare it exists elsewhere."
        ),
        sections=[
            {
                "heading": "extern declaration",
                "body": "// file1.c: int shared = 5;\n// file2.c: extern int shared;"
            },
        ],
        code_example=_code(
            '// file2.c\nextern int shared;\n#include <stdio.h>\nint main() {\n    printf("%d\\n", shared);\n    return 0;\n}'
        ),
        common_mistakes=[
            {"mistake": "Defining instead of declaring with extern", "fix": "extern int x; is a declaration, not a definition."},
        ],
        exercise={
            "description": "Write extern declaration for int shared defined elsewhere.",
            "starter_code": "// TODO extern\nint main() { return 0; }",
            "hints": "extern int shared;",
            "expected_output": "(declaration only)",
        },
        quiz={
            "question": "extern keyword means?",
            "options": ["define locally", "declare defined elsewhere", "make static", "register"],
            "correct": 1,
            "explanation": "extern tells the compiler the variable exists in another translation unit.",
        },
        key_takeaways=[
            "extern shares variables across files",
            "Declaration not definition",
            "register is a hint to compiler",
        ],
        next_steps="Learn bit manipulation.",
    ),
    # =========================================================================
    # LEVEL 13: BIT MANIPULATION
    # =========================================================================
    _lesson(
        lesson_id="c-l13-01",
        theory=(
            "Bitwise operators work on individual bits: & (AND), | (OR), ^ (XOR), ~ (NOT), << (left shift), "
            ">> (right shift). Useful for flags, hardware, optimization."
        ),
        analogy=(
            "Bitwise operators are like tiny switches you flip individually rather than the whole light at once."
        ),
        sections=[
            {
                "heading": "Bitwise ops",
                "body": "5 & 3  // 1\n5 | 3  // 7\n5 ^ 3  // 6\n1 << 2 // 4"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            'int main() {\n'
            '    printf("%d %d %d\\n", 5 & 3, 5 | 3, 5 ^ 3);\n'
            '    printf("%d\\n", 1 << 2);\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Confusing & with &&", "fix": "& is bitwise AND, && is logical AND."},
        ],
        exercise={
            "description": "Print 5 & 3, 5 | 3, 1 << 2.",
            "starter_code": '#include <stdio.h>\nint main() {\n    // TODO\n    return 0;\n}',
            "hints": "printf(\"%d %d %d\\n\", 5&3, 5|3, 1<<2);",
            "expected_output": "1 7 4",
        },
        quiz={
            "question": "1 << 2 equals?",
            "options": ["1", "2", "4", "8"],
            "correct": 2,
            "explanation": "Left shift by 2 multiplies by 4 (2^2).",
        },
        key_takeaways=[
            "& | ^ ~ << >> bitwise",
            "& != &&",
            "Shifts multiply/divide by powers of 2",
        ],
        next_steps="Learn bit flags.",
    ),
    _lesson(
        lesson_id="c-l13-02",
        theory=(
            "Bit flags pack multiple boolean options into a single integer using masks. Set: flags \u02c7= MASK; "
            "Clear: flags &= ~MASK; Test: flags & MASK."
        ),
        analogy=(
            "Bit flags are like a row of light switches on one panel — each switch controls one option."
        ),
        sections=[
            {
                "heading": "Bit flags",
                "body": "#define READ 1   // 0001\n#define WRITE 2  // 0010\nflags |= READ;   // set\nif (flags & READ) // test"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            '#define READ 1\n'
            '#define WRITE 2\n'
            'int main() {\n'
            '    unsigned flags = 0;\n'
            '    flags |= READ;\n'
            '    printf("%d\\n", flags & READ);\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Using + instead of | to set flags", "fix": "Use |= to set without affecting other bits."},
        ],
        exercise={
            "description": "Set READ flag, test it, print result.",
            "starter_code": '#include <stdio.h>\n#define READ 1\nint main() {\n    unsigned flags = 0;\n    // TODO\n    return 0;\n}',
            "hints": "flags |= READ;\nprintf(\"%d\\n\", flags & READ);",
            "expected_output": "1",
        },
        quiz={
            "question": "Clear a flag using?",
            "options": ["flags |= MASK", "flags &= ~MASK", "flags ^ MASK", "flags + MASK"],
            "correct": 1,
            "explanation": "&= ~MASK clears the bit while leaving others unchanged.",
        },
        key_takeaways=[
            "|= sets flags",
            "&= ~MASK clears flags",
            "& MASK tests flags",
        ],
        next_steps="Learn command line arguments.",
    ),
    # =========================================================================
    # LEVEL 14: COMMAND LINE & LIBRARIES
    # =========================================================================
    _lesson(
        lesson_id="c-l14-01",
        theory=(
            "main can take arguments: int main(int argc, char *argv[]). argc is argument count, argv is an "
            "array of C-strings. argv[0] is the program name."
        ),
        analogy=(
            "Command-line arguments are like options you tell a program when launching it in a terminal."
        ),
        sections=[
            {
                "heading": "argc/argv",
                "body": "int main(int argc, char *argv[]) { printf(\"%s\\n\", argv[1]); }"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            'int main(int argc, char *argv[]) {\n'
            '    if (argc > 1) printf("%s\\n", argv[1]);\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Accessing argv[1] without checking argc", "fix": "Check argc > 1 before using argv[1]."},
        ],
        exercise={
            "description": "Print argv[1] if provided.",
            "starter_code": '#include <stdio.h>\nint main(int argc, char *argv[]) {\n    // TODO\n    return 0;\n}',
            "hints": "if (argc > 1) printf(\"%s\\n\", argv[1]);",
            "expected_output": "(depends on argument)",
        },
        quiz={
            "question": "argv[0] is?",
            "options": ["first user argument", "program name", "argument count", "NULL"],
            "correct": 1,
            "explanation": "argv[0] holds the program name.",
        },
        key_takeaways=[
            "argc = argument count",
            "argv = array of argument strings",
            "argv[0] = program name",
        ],
        next_steps="Learn standard libraries.",
    ),
    _lesson(
        lesson_id="c-l14-02",
        theory=(
            "Common headers: <stdio.h> (I/O), <stdlib.h> (malloc, exit), <string.h> (strings), "
            "<ctype.h> (char tests), <math.h> (math). Link with -lm for math."
        ),
        analogy=(
            "Standard libraries are toolboxes — each header groups related tools for a job."
        ),
        sections=[
            {
                "heading": "Headers",
                "body": "#include <stdio.h>\n#include <math.h>\n// compile: gcc file.c -lm"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            '#include <math.h>\n'
            'int main() {\n'
            '    printf("%f\\n", sqrt(16.0));\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Forgetting -lm with math.h", "fix": "Compile with gcc file.c -lm."},
        ],
        exercise={
            "description": "Print sqrt(16.0) using math.h.",
            "starter_code": '#include <stdio.h>\n#include <math.h>\nint main() {\n    // TODO\n    return 0;\n}',
            "hints": "printf(\"%f\\n\", sqrt(16.0));",
            "expected_output": "4.000000",
        },
        quiz={
            "question": "<string.h> provides?",
            "options": ["math functions", "string functions", "file I/O", "memory allocation"],
            "correct": 1,
            "explanation": "string.h has strcpy, strlen, strcmp, etc.",
        },
        key_takeaways=[
            "stdio.h = I/O",
            "stdlib.h = malloc/exit",
            "string.h = strings",
            "math.h needs -lm",
        ],
        next_steps="Learn error handling.",
    ),
    # =========================================================================
    # LEVEL 15: ERROR HANDLING & DEBUGGING
    # =========================================================================
    _lesson(
        lesson_id="c-l15-01",
        theory=(
            "C uses return codes and errno for errors. Functions return -1 or NULL on failure and set errno. "
            "Check return values before using results. perror() prints an error message."
        ),
        analogy=(
            "C error handling is like checking if a key turns — if it doesn't (-1), look at the error tag (errno)."
        ),
        sections=[
            {
                "heading": "errno check",
                "body": "if (f == NULL) { perror(\"fopen\"); return 1; }"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            '#include <errno.h>\n'
            'int main() {\n'
            '    FILE *f = fopen("nonexistent.txt", "r");\n'
            '    if (f == NULL) { perror("fopen"); return 1; }\n'
            '    fclose(f);\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Ignoring return values", "fix": "Always check if a function succeeded."},
        ],
        exercise={
            "description": "Open a missing file, use perror on failure.",
            "starter_code": '#include <stdio.h>\nint main() {\n    FILE *f = fopen("missing.txt", "r");\n    // TODO\n    return 0;\n}',
            "hints": "if (f == NULL) { perror(\"fopen\"); return 1; }",
            "expected_output": "(prints error message)",
        },
        quiz={
            "question": "perror does?",
            "options": ["prints error message", "exits program", "clears errno", "allocates memory"],
            "correct": 0,
            "explanation": "perror prints a descriptive error message for errno.",
        },
        key_takeaways=[
            "Check return values",
            "errno holds error code",
            "perror prints message",
        ],
        next_steps="Learn debugging.",
    ),
    _lesson(
        lesson_id="c-l15-02",
        theory=(
            "Debugging: use printf to trace values, compile with -g for debug symbols, use gdb, enable "
            "warnings with -Wall -Wextra."
        ),
        analogy=(
            "Debugging is detective work — gather clues (print output), examine evidence (debugger), find the culprit."
        ),
        sections=[
            {
                "heading": "Debug flags",
                "body": "gcc -g -Wall -Wextra program.c -o program"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            'int main() {\n'
            '    int x = 5;\n'
            '    printf("debug: x=%d\\n", x);\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Ignoring compiler warnings", "fix": "Fix all warnings."},
        ],
        exercise={
            "description": "Add printf debug statement printing x=5.",
            "starter_code": '#include <stdio.h>\nint main() {\n    int x = 5;\n    // TODO\n    return 0;\n}',
            "hints": "printf(\"debug: x=%d\\n\", x);",
            "expected_output": "debug: x=5",
        },
        quiz={
            "question": "-g flag does?",
            "options": ["optimizes", "adds debug symbols", "links math", "warnings only"],
            "correct": 1,
            "explanation": "-g adds debugging information for gdb.",
        },
        key_takeaways=[
            "printf for tracing",
            "-g for debug symbols",
            "-Wall -Wextra for warnings",
        ],
        next_steps="Learn practical programs.",
    ),
    # =========================================================================
    # LEVEL 16: PRACTICAL PROGRAMS
    # =========================================================================
    _lesson(
        lesson_id="c-l16-01",
        theory=(
            "Practical programs combine input, processing, output. Temperature converter: F = C * 9/5 + 32."
        ),
        analogy=(
            "Practical programs are like recipes — take input, follow steps, produce output."
        ),
        sections=[
            {
                "heading": "Converter",
                "body": "double c, f;\nf = c * 9.0 / 5.0 + 32;\nprintf(\"F = %.2f\\n\", f);"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            'int main() {\n'
            '    double c, f;\n'
            '    printf("Enter Celsius: ");\n'
            '    scanf("%lf", &c);\n'
            '    f = c * 9.0 / 5.0 + 32;\n'
            '    printf("F = %.2f\\n", f);\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Integer division 9/5", "fix": "Use 9.0/5.0 for floating-point division."},
        ],
        exercise={
            "description": "Convert Celsius to Fahrenheit.",
            "starter_code": '#include <stdio.h>\nint main() {\n    double c, f;\n    // TODO\n    return 0;\n}',
            "hints": "scanf(\"%lf\", &c);\nf = c * 9.0 / 5.0 + 32;",
            "expected_output": "(depends on input)",
        },
        quiz={
            "question": "Celsius to Fahrenheit formula?",
            "options": ["C*9/5+32", "C+32", "C*5/9", "C-32"],
            "correct": 0,
            "explanation": "F = C × 9/5 + 32.",
        },
        key_takeaways=[
            "Combine input/process/output",
            "Watch integer division",
            "Use %.2f for 2 decimals",
        ],
        next_steps="Learn more practical problems.",
    ),
    _lesson(
        lesson_id="c-l16-02",
        theory=(
            "Read N integers into an array, find the maximum, print it. Combines arrays, loops, conditionals."
        ),
        analogy=(
            "Finding a maximum is like comparing runners — keep track of the fastest so far."
        ),
        sections=[
            {
                "heading": "Find max",
                "body": "int max = arr[0];\nfor (int i = 1; i < n; i++)\n    if (arr[i] > max) max = arr[i];"
            },
        ],
        code_example=_code(
            '#include <stdio.h>\n'
            'int main() {\n'
            '    int arr[5] = {3, 9, 1, 7, 5};\n'
            '    int max = arr[0];\n'
            '    for (int i = 1; i < 5; i++)\n'
            '        if (arr[i] > max) max = arr[i];\n'
            '    printf("%d\\n", max);\n'
            '    return 0;\n'
            '}'
        ),
        common_mistakes=[
            {"mistake": "Initializing max to 0", "fix": "Initialize to arr[0] to handle negatives."},
        ],
        exercise={
            "description": "Find max in {3,9,1,7,5}.",
            "starter_code": '#include <stdio.h>\nint main() {\n    int arr[5] = {3, 9, 1, 7, 5};\n    // TODO\n    return 0;\n}',
            "hints": "int max = arr[0];\nloop and compare",
            "expected_output": "9",
        },
        quiz={
            "question": "Initialize max to?",
            "options": ["0", "arr[0]", "1", "-1"],
            "correct": 1,
            "explanation": "Start with the first element so negatives work.",
        },
        key_takeaways=[
            "Arrays + loops + conditionals",
            "Initialize max=arr[0]",
            "Handle all-negative arrays",
        ],
        next_steps="C language fundamentals complete.",
    ),
]))
