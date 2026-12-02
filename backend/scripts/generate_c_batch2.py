"""Generator for C lessons levels 4-6. Produces substantive, distinct lessons."""
import json

LESSONS = []

def lesson(lid, theory, analogy, sections, code, mistakes, exercise, quiz, takeaways, next_steps):
    LESSONS.append({
        "lesson_id": lid,
        "theory": theory,
        "analogy": analogy,
        "sections": sections,
        "code_example": {"code": code} if code else None,
        "common_mistakes": mistakes,
        "exercise": exercise,
        "quiz": quiz,
        "key_takeaways": takeaways,
        "next_steps": next_steps,
    })

# ---- POINTERS ----
lesson("c-l07-01",
    "A pointer is a variable that stores a memory address instead of a value. "
    "You declare a pointer with * (int *p), get an address with & (&x), and "
    "dereference with * (*p gives the value at the address).",
    "A pointer is like a slip of paper with a house address written on it. "
    "The paper isn't the house — it tells you where to find the house.",
    [{"heading": "Declare and use", "body": "int x = 42;\nint *p = &x;  // p holds address of x\nprintf(\"%d\", *p);  // 42 (dereference)"}],
    '#include <stdio.h>\nint main() {\n    int x = 42;\n    int *p = &x;\n    printf("value=%d addr=%p\\n", x, (void*)&x);\n    printf("*p=%d\\n", *p);\n    return 0;\n}',
    [{"mistake":"Using *p without initializing p","fix":"Always initialize pointers (to &var or NULL)."}],
    {"description":"Declare int x=7, a pointer p to x, and print *p.","starter_code":"#include <stdio.h>\nint main() {\n    int x = 7;\n    // TODO\n    return 0;\n}","hints":"int *p = &x;\nprintf(\"%d\\n\", *p);","expected_output":"7"},
    {"question":"What does &x give?","options":["value of x","address of x","a copy of x","nothing"],"correct":1,"explanation":"& is the address-of operator."},
    ["Pointers store memory addresses","& gets the address, * dereferences","Initialize pointers before use"],"Learn pointer arithmetic next."
)

lesson("c-l07-02",
    "Pointer arithmetic: adding an integer to a pointer moves it by that many elements "
    "(not bytes). For int *p, p+1 advances by sizeof(int) bytes. This is how arrays "
    "and pointers are interchangeable in C.",
    "Pointer arithmetic is like skipping hotel rooms by number. Room 101 to room 102 "
    "is one step, regardless of how big each room is.",
    [{"heading":"p and p+1","body":"int arr[3] = {10,20,30};\nint *p = arr;\nprintf(\"%d %d\", *p, *(p+1));  // 10 20"}] ,
    '#include <stdio.h>\nint main() {\n    int arr[3] = {10,20,30};\n    int *p = arr;\n    printf("%d %d\\n", *p, *(p+1));\n    return 0;\n}',
    [{"mistake":"Thinking p+1 moves by 1 byte","fix":"p+1 moves by sizeof(int) elements."}],
    {"description":"Print *p and *(p+1) for arr={5,15,25}.","starter_code":"#include <stdio.h>\nint main() {\n    int arr[3] = {5,15,25};\n    int *p = arr;\n    // TODO\n    return 0;\n}","hints":"printf(\"%d %d\\n\", *p, *(p+1));","expected_output":"5 15"},
    {"question":"For int *p, what does p+1 point to?","options":["next byte","next int","previous int","same int"],"correct":1,"explanation":"Pointer arithmetic scales by element size."},
    ["p+1 advances by sizeof(int)","Pointers and arrays are closely related","Be careful with bounds"],"Learn NULL pointers and void pointers next."
)

lesson("c-l07-03",
    "NULL is a special pointer value meaning \"points to nothing\" (address 0). "
    "Always check for NULL before dereferencing to avoid crashes. A void pointer "
    "(void *) can point to any data type but must be cast before dereferencing.",
    "NULL is like an envelope with no address written on it. "
    "A void pointer is like an unlabelled package — you must know what's inside before opening.",
    [{"heading":"NULL check","body":"if (p != NULL) { printf(\"%d\", *p); }"}] ,
    '#include <stdio.h>\nint main() {\n    int *p = NULL;\n    if (p != NULL) printf("%d\\n", *p);\n    else printf("p is NULL\\n");\n    return 0;\n}',
    [{"mistake":"Dereferencing NULL","fix":"Always check p != NULL before *p."}],
    {"description":"Declare p=NULL, check it, print a message.","starter_code":"#include <stdio.h>\nint main() {\n    int *p = NULL;\n    // TODO\n    return 0;\n}","hints":"if (p != NULL) ... else printf(\"NULL\\n\");","expected_output":"p is NULL"},
    {"question":"What does NULL represent?","options":["0 value","no address","empty string","false"],"correct":1,"explanation":"NULL means the pointer points to nothing."},
    ["NULL means no valid address","Check for NULL before dereferencing","void * needs casting to dereference"],"Learn pointers and arrays together next."
)

lesson("c-l07-04",
    "The name of an array decays to a pointer to its first element in most expressions. "
    "So arr and &arr[0] are the same address, and arr[i] is equivalent to *(arr + i).",
    "The array name is like a nickname for the first house on the street — it points to where the row begins.",
    [{"heading":"Array equals pointer","body":"int arr[3] = {1,2,3};\nprintf(\"%d\", arr[0]);  // same as *arr\nprintf(\"%d\", arr[1]);  // same as *(arr+1)"}] ,
    '#include <stdio.h>\nint main() {\n    int arr[3] = {1,2,3};\n    printf("%d %d\\n", arr[0], *arr);\n    printf("%d %d\\n", arr[1], *(arr+1));\n    return 0;\n}',
    [{"mistake":"Thinking arr is a pointer variable you can reassign","fix":"arr is a fixed address; you cannot do arr++."}],
    {"description":"Print arr[0] and *arr to show they are equal.","starter_code":"#include <stdio.h>\nint main() {\n    int arr[3] = {10,20,30};\n    // TODO\n    return 0;\n}","hints":"printf(\"%d %d\\n\", arr[0], *arr);","expected_output":"10 10"},
    {"question":"arr[i] is equivalent to?","options":["*(arr+i)","&arr[i]","arr+i","*arr+i"],"correct":0,"explanation":"Array subscript is pointer dereference with offset."},
    ["Array name decays to pointer to first element","arr[i] == *(arr+i)","You cannot reassign the array name"],"Learn function pointers next."
)

lesson("c-l07-05",
    "A function pointer stores the address of a function. You can pass functions as arguments, "
    "store them in arrays, and call them indirectly. Declaration: int (*fp)(int, int);",
    "A function pointer is like a business card for a specialist — you hold their contact and can call them when needed.",
    [{"heading":"Declare and call","body":"int add(int a, int b){return a+b;}\nint (*fp)(int,int) = add;\nprintf(\"%d\", fp(3,4));  // 7"}] ,
    '#include <stdio.h>\nint add(int a,int b){return a+b;}\nint main() {\n    int (*fp)(int,int) = add;\n    printf("%d\\n", fp(3,4));\n    return 0;\n}',
    [{"mistake":"Forgetting parentheses around *fp","fix":"Write int (*fp)(int,int), not int *fp(int,int)."}],
    {"description":"Declare fp pointing to add, call fp(2,3), print.","starter_code":"#include <stdio.h>\nint add(int a,int b){return a+b;}\nint main() {\n    // TODO\n    return 0;\n}","hints":"int (*fp)(int,int) = add;\nprintf(\"%d\\n\", fp(2,3));","expected_output":"5"},
    {"question":"Correct declaration of a function pointer taking two ints and returning int?","options":["int *fp(int,int)","int (*fp)(int,int)","int fp*(int,int)","int *fp(int,int)"],"correct":1,"explanation":"Parentheses are needed to make fp a pointer, not a function returning a pointer."},
    ["Function pointers store function addresses","Use (*fp)(args) to call","Useful for callbacks and dispatch tables"],"Learn structures next."
)

# ---- STRUCTURES ----
lesson("c-l08-01",
    "A struct (structure) groups related variables of different types under one name. "
    "Define with struct Tag { members; }; declare variables, access members with . (dot).",
    "A struct is like a folder that holds related documents: name, age, and score together.",
    [{"heading":"Define and use","body":"struct Student { char name[20]; int age; };\nstruct Student s = {\"Ada\", 20};\nprintf(\"%s\", s.name);"}] ,
    '#include <stdio.h>\nstruct Student { char name[20]; int age; };\nint main() {\n    struct Student s = {"Ada", 20};\n    printf("%s %d\\n", s.name, s.age);\n    return 0;\n}',
    [{"mistake":"Using -> instead of . for struct variables","fix":"Use . for struct objects, -> for pointers to structs."}],
    {"description":"Create a struct Student, set name and age, print both.","starter_code":"#include <stdio.h>\nstruct Student { char name[20]; int age; };\nint main() {\n    struct Student s;\n    // TODO\n    return 0;\n}","hints":"s = (struct Student){\"Ada\", 20};\nor set s.name and s.age separately","expected_output":"Ada 20"},
    {"question":"Access member of struct variable s?","options":["s->name","s.name","s*.name","name.s"],"correct":1,"explanation":"Use dot (.) for struct variables, arrow (->) for pointers."},
    ["structs group related data","Use . to access members","Initialize with brace list"],"Learn struct pointers and typedef next."
)

lesson("c-l08-02",
    "typedef creates an alias for a type. typedef struct Student Student; lets you write "
    "Student s; instead of struct Student s;. Cleaner code.",
    "typedef is like giving a nickname to a long title so you can refer to it more easily.",
    [{"heading":"typedef example","body":"typedef struct { char name[20]; int age; } Student;\nStudent s = {\"Ada\", 20};"}] ,
    '#include <stdio.h>\ntypedef struct { char name[20]; int age; } Student;\nint main() {\n    Student s = {"Ada", 20};\n    printf("%s %d\\n", s.name, s.age);\n    return 0;\n}',
    [{"mistake":"Forgetting the semicolon after typedef struct","fix":"End with } Alias;"}],
    {"description":"Use typedef to make an alias Point for {int x; int y;}, create one, print.","starter_code":"#include <stdio.h>\n// TODO typedef\nint main() {\n    // TODO\n    return 0;\n}","hints":"typedef struct { int x; int y; } Point;\nPoint p = {3, 4};\nprintf(\"%d %d\\n\", p.x, p.y);","expected_output":"3 4"},
    {"question":"What does typedef do?","options":["creates a new type","creates an alias for a type","deletes a type","converts types"],"correct":1,"explanation":"typedef creates an alias (alternative name) for an existing type."},
    ["typedef creates type aliases","Makes struct usage cleaner","Write Point p; instead of struct Point p;"],"Learn arrays of structs next."
)

lesson("c-l08-03",
    "You can make an array of structs to store multiple records. Each element is a full struct. "
    "Access: students[i].name. Useful for tables of data like employee records.",
    "An array of structs is like a filing cabinet — each folder is a complete record, and they are stored in order.",
    [{"heading":"Array of structs","body":"struct Student s[2];\ns[0] = (struct Student){\"Ada\", 20};\ns[1] = (struct Student){\"Bob\", 22};"}] ,
    '#include <stdio.h>\nstruct Student { char name[20]; int age; };\nint main() {\n    struct Student s[2] = {{\"Ada\", 20}, {\"Bob\", 22}};\n    printf("%s %d\\n", s[1].name, s[1].age);\n    return 0;\n}',
    [{"mistake":"Forgetting braces for each struct in the array","fix":"Use {{...}, {...}} for array of structs."}],
    {"description":"Array of 2 structs, print the second student's name and age.","starter_code":"#include <stdio.h>\nstruct Student { char name[20]; int age; };\nint main() {\n    struct Student s[2];\n    // TODO\n    return 0;\n}","hints":"s[0] = (struct Student){\"Ada\", 20};\ns[1] = (struct Student){\"Bob\", 22};","expected_output":"Bob 22"},
    {"question":"Access age of students[1]?","options":["students->age","students[1].age","students.age[1]","students(1).age"],"correct":1,"explanation":"Index first, then dot member access."},
    ["Array of structs holds multiple records","students[i].member accesses a field","Use double braces for initialization"],"Learn passing structs to functions next."
)

lesson("c-l08-04",
    "You can pass a struct to a function by value (a copy is made) or by pointer (efficient, "
    "allows modification). For large structs, prefer passing a pointer.",
    "Passing by value is like photocopying a folder; passing by pointer is like giving the folder's address.",
    [{"heading":"Pass by pointer","body":"void print_student(struct Student *s) {\n    printf(\"%s %d\\n\", s->name, s->age);\n}"}] ,
    '#include <stdio.h>\nstruct Student { char name[20]; int age; };\nvoid print_student(struct Student *s) {\n    printf(\"%s %d\\n\", s->name, s->age);\n}\nint main() {\n    struct Student s = {\"Ada\", 20};\n    print_student(&s);\n    return 0;\n}',
    [{"mistake":"Using . instead of -> with a pointer","fix":"Use s->member for pointer to struct."}],
    {"description":"Write print_student taking struct Student*, call with &s.","starter_code":"#include <stdio.h>\nstruct Student { char name[20]; int age; };\n// TODO print_student\nint main() {\n    struct Student s = {\"Ada\", 20};\n    // TODO\n    return 0;\n}","hints":"void print_student(struct Student *s){ printf(\"%s %d\\n\", s->name, s->age); }\nprint_student(&s);","expected_output":"Ada 20"},
    {"question":"Arrow operator -> is used with?","options":["struct variables","pointers to structs","arrays","functions"],"correct":1,"explanation":"s->member is shorthand for (*s).member when s is a pointer."},
    ["Pass structs by pointer for efficiency","Use -> with struct pointers","&s passes the address"],"Learn unions next."
)

lesson("c-l08-05",
    "A union is like a struct but all members share the same memory location. Only one member "
    "can hold a value at a time. Size of a union = size of its largest member.",
    "A union is like a single box that can hold either a hammer or a screwdriver, but not both at once.",
    [{"heading":"Union example","body":"union Data { int i; float f; char c; };\nunion Data d;\nd.i = 10;  // now d.i is valid"}] ,
    '#include <stdio.h>\nunion Data { int i; float f; char c; };\nint main() {\n    union Data d;\n    d.i = 10;\n    printf("%d\\n", d.i);\n    return 0;\n}',
    [{"mistake":"Reading a different member than last written","fix":"Only read the member you last assigned."}],
    {"description":"Create union Data, set i=10, print i.","starter_code":"#include <stdio.h>\nunion Data { int i; float f; char c; };\nint main() {\n    union Data d;\n    // TODO\n    return 0;\n}","hints":"d.i = 10;\nprintf(\"%d\\n\", d.i);","expected_output":"10"},
    {"question":"Union size equals?","options":["sum of members","largest member","smallest member","always 4"],"correct":1,"explanation":"All members share the same memory, so size = largest member."},
    ["Unions share memory among members","Only one member valid at a time","Size = largest member"],"Learn dynamic memory next."
)

# ---- DYNAMIC MEMORY ----
lesson("c-l09-01",
    "malloc(size_t size) allocates bytes on the heap and returns a void* to the start, or NULL on failure. "
    "Always cast to your pointer type and check for NULL. Remember to free() when done.",
    "malloc is like reserving a storage unit of a specific size. You get a key (pointer) and must return it (free) when done.",
    [{"heading":"malloc example","body":"int *p = (int *)malloc(5 * sizeof(int));\nif (p == NULL) { /* handle failure */ }\nfree(p);"}] ,
    '#include <stdio.h>\n#include <stdlib.h>\nint main() {\n    int *p = (int *)malloc(5 * sizeof(int));\n    if (p == NULL) return 1;\n    p[0] = 10;\n    printf(\"%d\\n\", p[0]);\n    free(p);\n    return 0;\n}',
    [{"mistake":"Forgetting to free allocated memory","fix":"Call free() for every malloc() to avoid leaks."}],
    {"description":"malloc space for 5 ints, set p[0]=42, print, free.","starter_code":"#include <stdio.h>\n#include <stdlib.h>\nint main() {\n    int *p = NULL;\n    // TODO\n    return 0;\n}","hints":"p = (int *)malloc(5 * sizeof(int));\nif (p != NULL) { p[0]=42; printf(\"%d\\n\", p[0]); free(p); }","expected_output":"42"},
    {"question":"malloc returns NULL when?","options":["always","allocation fails","size is 0","program starts"],"correct":1,"explanation":"NULL signals allocation failure; always check."},
    ["malloc allocates heap memory","Check for NULL","free to avoid leaks"],"Learn calloc and realloc next."
)

lesson("c-l09-02",
    "calloc(count, size) allocates memory for an array of count elements each of size bytes, "
    "and initializes all bytes to zero. Unlike malloc, memory is zeroed.",
    "calloc is like a storage unit that comes pre-cleaned and empty (all zeros), "
    "whereas malloc gives you a unit with whatever was left behind.",
    [{"heading":"calloc example","body":"int *arr = (int *)calloc(5, sizeof(int));\n// all 5 ints are 0"}] ,
    '#include <stdio.h>\n#include <stdlib.h>\nint main() {\n    int *arr = (int *)calloc(5, sizeof(int));\n    if (arr == NULL) return 1;\n    printf(\"%d\\n\", arr[2]);  // 0\n    free(arr);\n    return 0;\n}',
    [{"mistake":"Assuming malloc zeroes memory","fix":"Use calloc if you need zero-initialized memory."}],
    {"description":"calloc 5 ints, print arr[2] (should be 0), free.","starter_code":"#include <stdio.h>\n#include <stdlib.h>\nint main() {\n    int *arr = NULL;\n    // TODO\n    return 0;\n}","hints":"arr = (int *)calloc(5, sizeof(int));\nprintf(\"%d\\n\", arr[2]);","expected_output":"0"},
    {"question":"Difference between malloc and calloc?","options":["calloc zeroes memory","malloc is faster","calloc is larger","no difference"],"correct":0,"explanation":"calloc initializes to zero; malloc leaves garbage."},
    ["calloc zero-initializes","Use for arrays needing zero start","free when done"],"Learn realloc next."
)

lesson("c-l09-03",
    "realloc(ptr, new_size) changes the size of a previously allocated block. It may move the block "
    "to a new address. Always assign realloc's result to a temporary pointer to avoid losing the original on failure.",
    "realloc is like resizing a storage unit — your belongings might be moved to a bigger unit elsewhere.",
    [{"heading":"realloc safe pattern","body":"int *tmp = (int *)realloc(p, 10 * sizeof(int));\nif (tmp != NULL) { p = tmp; } else { /* p still valid */ }"}] ,
    '#include <stdio.h>\n#include <stdlib.h>\nint main() {\n    int *p = (int *)malloc(5 * sizeof(int));\n    int *tmp = (int *)realloc(p, 10 * sizeof(int));\n    if (tmp != NULL) p = tmp;\n    p[7] = 77;\n    printf(\"%d\\n\", p[7]);\n    free(p);\n    return 0;\n}',
    [{"mistake":"p = realloc(p, ...) directly","fix":"Use a temporary pointer to avoid leaking p on failure."}],
    {"description":"malloc 5 ints, realloc to 10, set p[7]=77, print, free.","starter_code":"#include <stdio.h>\n#include <stdlib.h>\nint main() {\n    int *p = NULL;\n    // TODO\n    return 0;\n}","hints":"p = malloc(5*sizeof(int));\nint *tmp = realloc(p, 10*sizeof(int));\nif (tmp) p = tmp;","expected_output":"77"},
    {"question":"Safe realloc pattern uses?","options":["direct assignment","temporary pointer","malloc again","free first"],"correct":1,"explanation":"Temporary pointer prevents losing the original block if realloc fails."},
    ["realloc resizes heap blocks","Use temporary pointer","May move to new address"],"Learn file handling next."
)

# ---- FILE HANDLING ----
lesson("c-l10-01",
    "FILE * is a stream type for file I/O. fopen(filename, mode) opens a file (modes: \"r\", \"w\", \"a\"). "
    "Always check for NULL, and fclose() when done to flush and release resources.",
    "fopen is like opening a door to a room. Mode \"r\" is read-only, \"w\" is write (creates/truncates), \"a\" is append.",
    [{"heading":"fopen/fclose","body":"FILE *f = fopen(\"data.txt\", \"w\");\nif (f == NULL) { /* error */ }\nfclose(f);"}] ,
    '#include <stdio.h>\nint main() {\n    FILE *f = fopen(\"output.txt\", \"w\");\n    if (f == NULL) return 1;\n    fprintf(f, \"Hello file\\n\");\n    fclose(f);\n    return 0;\n}',
    [{"mistake":"Forgetting fclose","fix":"Always fclose to flush buffers and close the file."}],
    {"description":"Open \"output.txt\" in write mode, write a line, close.","starter_code":"#include <stdio.h>\nint main() {\n    FILE *f = NULL;\n    // TODO\n    return 0;\n}","hints":"f = fopen(\"output.txt\", \"w\");\nif (f != NULL) { fprintf(f, \"Hello\\n\"); fclose(f); }","expected_output":"writes Hello to output.txt"},
    {"question":"Mode \"a\" means?","options":["read","write (truncate)","append","read+write"],"correct":2,"explanation":"\"a\" opens for appending at end of file."},
    ["fopen opens a file stream","Check for NULL","fclose when done"],"Learn fprintf and fscanf next."
)

lesson("c-l10-02",
    "fprintf writes formatted text to a file (like printf to a FILE*). fscanf reads formatted input from a file. "
    "Use feof() to detect end-of-file when reading.",
    "fprintf is like speaking into a microphone connected to a file; fscanf is like listening to a file.",
    [{"heading":"fprintf/fscanf","body":"fprintf(f, \"%d %s\\n\", 42, \"answer\");\nfscanf(f, \"%d %s\", &n, str);"}] ,
    '#include <stdio.h>\nint main() {\n    FILE *f = fopen(\"data.txt\", \"w\");\n    fprintf(f, \"42 answer\\n\");\n    fclose(f);\n    f = fopen(\"data.txt\", \"r\");\n    int n; char s[20];\n    fscanf(f, \"%d %s\", &n, s);\n    printf(\"%d %s\\n\", n, s);\n    fclose(f);\n    return 0;\n}',
    [{"mistake":"Using printf instead of fprintf for files","fix":"Use fprintf with the FILE* as first argument."}],
    {"description":"Write \"7 lucky\" to data.txt with fprintf, then read back and print.","starter_code":"#include <stdio.h>\nint main() {\n    FILE *f = NULL;\n    // TODO\n    return 0;\n}","hints":"fprintf(f, \"7 lucky\\n\");\nfscanf(f, \"%d %s\", &n, s);","expected_output":"7 lucky"},
    {"question":"fprintf first argument is?","options":["format string","FILE pointer","value","filename"],"correct":1,"explanation":"fprintf(stream, format, ...) — stream first."},
    ["fprintf writes to file","fscanf reads from file","Check for NULL"],"Learn preprocessor directives next."
)

# ---- PREPROCESSOR ----
lesson("c-l11-01",
    "The preprocessor runs before compilation. #include inserts header contents. "
    "#define MACRO value defines a constant. #ifndef guards prevent multiple inclusion.",
    "The preprocessor is like an editor that rewrites your code before the compiler sees it.",
    [{"heading":"#define and #include","body":"#define MAX 100\n#include <stdio.h>"}] ,
    '#include <stdio.h>\n#define PI 3.14\nint main() {\n    printf(\"%f\\n\", PI);\n    return 0;\n}',
    [{"mistake":"Putting a semicolon in #define value","fix":"#define MAX 100 (no semicolon)."}],
    {"description":"Define PI as 3.14 and print it.","starter_code":"#include <stdio.h>\n// TODO\nint main() {\n    // TODO\n    return 0;\n}","hints":"#define PI 3.14\nprintf(\"%f\\n\", PI);","expected_output":"3.140000"},
    {"question":"#define is handled by?","options":["compiler","preprocessor","linker","loader"],"correct":1,"explanation":"The preprocessor handles # directives before compilation."},
    ["#include inserts headers","#define defines constants","Preprocessor runs first"],"Learn header guards next."
)

lesson("c-l11-02",
    "Header guards (#ifndef / #define / #endif) prevent a header file from being included multiple times, "
    "which would cause redefinition errors.",
    "A header guard is like a \"seal\" on a bottle — once opened (included), it won't be processed again.",
    [{"heading":"Header guard","body":"#ifndef MYHEADER_H\n#define MYHEADER_H\n// declarations\n#endif"}] ,
    '#ifndef UTILS_H\n#define UTILS_H\nint add(int, int);\n#endif',
    [{"mistake":"Forgetting #endif","fix":"Always close the guard with #endif."}],
    {"description":"Write a header guard around int add(int, int);","starter_code":"// TODO\nint add(int, int);\n// TODO","hints":"#ifndef UTILS_H\n#define UTILS_H\n... \n#endif","expected_output":"(header file, no output)"},
    {"question":"Header guards prevent?","options":["multiple inclusion","compiler warnings","linker errors","runtime crashes"],"correct":0,"explanation":"They prevent a header from being processed more than once."},
    ["#ifndef/#define/#endif pattern","Prevents redefinition errors","Use unique guard names"],"Learn storage classes next."
)

# ---- STORAGE CLASSES ----
lesson("c-l12-01",
    "Storage classes determine lifetime and scope: auto (local, default), static (persists between calls), "
    "register (hint for CPU storage), extern (global across files).",
    "Storage classes are like rental agreements: auto is a daily rental (gone after the function), "
    "static is a long-term lease (stays until program ends).",
    [{"heading":"static example","body":"void count() {\n    static int n = 0;\n    n++;\n    printf(\"%d\", n);\n}"}] ,
    '#include <stdio.h>\nvoid count() {\n    static int n = 0;\n    n++;\n    printf(\"%d \", n);\n}\nint main() {\n    count(); count(); count();\n    return 0;\n}',
    [{"mistake":"Thinking static resets each call","fix":"static variables keep their value between calls."}],
    {"description":"Call count() three times and observe static incrementing.","starter_code":"#include <stdio.h>\nvoid count() {\n    // TODO static int n = 0; n++; printf\n}\nint main() { count(); count(); count(); return 0; }","hints":"static int n = 0;\nn++;\nprintf(\"%d \", n);","expected_output":"1 2 3 "},
    {"question":"static local variable keeps value?","options":["between calls","forever","never","only once"],"correct":0,"explanation":"static local variables persist across function calls."},
    ["auto = local default","static = persists between calls","extern = across files"],"Learn extern and register next."
)

lesson("c-l12-02",
    "extern declares a variable defined in another file, enabling multi-file programs. "
    "register suggests storing in a CPU register (modern compilers often ignore it).",
    "extern is like a reference to a file kept in another office — you declare it exists elsewhere.",
    [{"heading":"extern declaration","body":"// file1.c: int shared = 5;\n// file2.c: extern int shared;"}] ,
    '// file2.c\nextern int shared;\n#include <stdio.h>\nint main() {\n    printf(\"%d\\n\", shared);\n    return 0;\n}',
    [{"mistake":"Defining instead of declaring with extern","fix":"extern int x; is a declaration, not a definition."}],
    {"description":"Write extern declaration for an int shared defined elsewhere.","starter_code":"// TODO extern\ni
nt main() { return 0; }","hints":"extern int shared;","expected_output":"(declaration only)"},
    {"question":"extern keyword means?","options":["define locally","declare defined elsewhere","make static","register"],"correct":1,"explanation":"extern tells the compiler the variable exists in another translation unit."},
    ["extern shares variables across files","Declaration not definition","register is a hint to compiler"],"Learn bit manipulation next."
)

# ---- BIT MANIPULATION ----
lesson("c-l13-01",
    "Bitwise operators work on individual bits: & (AND), | (OR), ^ (XOR), ~ (NOT), << (left shift), >> (right shift). "
    "Useful for flags, low-level hardware, and optimization.",
    "Bitwise operators are like tiny switches you flip individually rather than the whole light at once.",
    [{"heading":"Bitwise ops","body":"5 & 3  // 1\n5 | 3  // 7\n5 ^ 3  // 6\n1 << 2 // 4"}] ,
    '#include <stdio.h>\nint main() {\n    printf(\"%d %d %d\\n\", 5 & 3, 5 | 3, 5 ^ 3);\n    printf(\"%d\\n\", 1 << 2);\n    return 0;\n}',
    [{"mistake":"Confusing & with &&","fix":"& is bitwise AND, && is logical AND."}],
    {"description":"Print 5 & 3, 5 | 3, 1 << 2.","starter_code":"#include <stdio.h>\nint main() {\n    // TODO\n    return 0;\n}","hints":"printf(\"%d %d %d\\n\", 5&3, 5|3, 1<<2);","expected_output":"1 7 4"},
    {"question":"1 << 2 equals?","options":["1","2","4","8"],"correct":2,"explanation":"Left shift by 2 multiplies by 4 (2^2)."},
    ["& | ^ ~ << >> bitwise","& != &&","Shifts multiply/divide by powers of 2"],"Learn bit flags next."
)

lesson("c-l13-02",
    "Bit flags let you pack multiple boolean options into a single integer using bit masks. "
    "Set: flags |= MASK; Clear: flags &= ~MASK; Test: flags & MASK.",
    "Bit flags are like a row of light switches on one panel — each switch controls one option, all in one number.",
    [{"heading":"Bit flags","body":"#define READ 1   // 0001\n#define WRITE 2  // 0010\nflags |= READ;   // set\nif (flags & READ) // test"}] ,
    '#include <stdio.h>\n#define READ 1\n#define WRITE 2\nint main() {\n    unsigned flags = 0;\n    flags |= READ;\n    printf(\"%d\\n\", flags & READ);  // 1\n    return 0;\n}',
    [{"mistake":"Using + instead of | to set flags","fix":"Use |= to set without affecting other bits."}],
    {"description":"Set READ flag, test it, print result.","starter_code":"#include <stdio.h>\n#define READ 1\nint main() {\n    unsigned flags = 0;\n    // TODO\n    return 0;\n}","hints":"flags |= READ;\nprintf(\"%d\\n\", flags & READ);","expected_output":"1"},
    {"question":"Clear a flag using?","options":["flags |= MASK","flags &= ~MASK","flags ^ MASK","flags + MASK"],"correct":1,"explanation":"&= ~MASK clears the bit while leaving others unchanged."},
    ["|= sets flags","&= ~MASK clears flags","& MASK tests flags"],"Learn command line arguments next."
)

# ---- COMMAND LINE ARGUMENTS ----
lesson("c-l14-01",
    "main can take arguments: int main(int argc, char *argv[]). argc is the argument count, "
    "argv is an array of C-strings. argv[0] is the program name.",
    "Command-line arguments are like options you tell a program when launching it, just like flags in a terminal.",
    [{"heading":"argc/argv","body":"int main(int argc, char *argv[]) {\n    printf(\"%s\\n\", argv[1]);\n}"}] ,
    '#include <stdio.h>\nint main(int argc, char *argv[]) {\n    if (argc > 1) printf(\"%s\\n\", argv[1]);\n    return 0;\n}',
    [{"mistake":"Accessing argv[1] without checking argc","fix":"Always check argc > 1 before using argv[1]."}],
    {"description":"Print argv[1] if provided.","starter_code":"#include <stdio.h>\nint main(int argc, char *argv[]) {\n    // TODO\n    return 0;\n}","hints":"if (argc > 1) printf(\"%s\\n\", argv[1]);","expected_output":"(depends on argument)"},
    {"question":"argv[0] is?","options":["first user argument","program name","argument count","NULL"],"correct":1,"explanation":"argv[0] holds the program name."},
    ["argc = argument count","argv = array of argument strings","argv[0] = program name"],"Learn argc validation next."
)

# ---- STANDARD LIBRARIES ----
lesson("c-l14-02",
    "Common headers: <stdio.h> (I/O), <stdlib.h> (malloc, exit), <string.h> (strings), "
    "<ctype.h> (character tests), <math.h> (math functions). Link with -lm for math.",
    "Standard libraries are toolboxes — each header groups related tools for a job.",
    [{"heading":"Headers","body":"#include <stdio.h>\n#include <math.h>\n// compile: gcc file.c -lm"}] ,
    '#include <stdio.h>\n#include <math.h>\nint main() {\n    printf(\"%f\\n\", sqrt(16.0));\n    return 0;\n}',
    [{"mistake":"Forgetting -lm when using math.h","fix":"Compile with gcc file.c -lm."}],
    {"description":"Print sqrt(16.0) using math.h.","starter_code":"#include <stdio.h>\n#include <math.h>\nint main() {\n    // TODO\n    return 0;\n}","hints":"printf(\"%f\\n\", sqrt(16.0));","expected_output":"4.000000"},
    {"question":"<string.h> provides?","options":["math functions","string functions","file I/O","memory allocation"],"correct":1,"explanation":"string.h has strcpy, strlen, strcmp, etc."},
    ["stdio.h = I/O","stdlib.h = malloc/exit","string.h = strings","math.h needs -lm"],"Learn error handling next."
)

# ---- ERROR HANDLING ----
lesson("c-l15-01",
    "C uses return codes and errno for errors. Functions return -1 or NULL on failure and set errno. "
    "Check return values before using results. perror() prints an error message.",
    "C error handling is like checking if a key turns — if it doesn't (returns -1), look at the error tag (errno).",
    [{"heading":"errno check","body":"if (f == NULL) { perror(\"fopen\"); return 1; }"}] ,
    '#include <stdio.h>\n#include <errno.h>\nint main() {\n    FILE *f = fopen(\"nonexistent.txt\", \"r\");\n    if (f == NULL) { perror(\"fopen\"); return 1; }\n    fclose(f);\n    return 0;\n}',
    [{"mistake":"Ignoring return values","fix":"Always check if a function succeeded."}],
    {"description":"Open a missing file, use perror on failure.","starter_code":"#include <stdio.h>\nint main() {\n    FILE *f = fopen(\"missing.txt\", \"r\");\n    // TODO\n    return 0;\n}","hints":"if (f == NULL) { perror(\"fopen\"); return 1; }","expected_output":"(prints error message)"},
    {"question":"perror does?","options":["prints error message","exits program","clears errno","allocates memory"],"correct":0,"explanation":"perror prints a descriptive error message for errno."},
    ["Check return values","errno holds error code","perror prints message"],"Learn debugging next."
)

# ---- DEBUGGING ----
lesson("c-l15-02",
    "Debugging techniques: use printf to trace values, compile with -g for debug symbols, "
    "use a debugger (gdb), and enable warnings with -Wall -Wextra.",
    "Debugging is like detective work — gather clues (print output), examine evidence (debugger), and find the culprit (bug).",
    [{"heading":"Debug flags","body":"gcc -g -Wall -Wextra program.c -o program"}] ,
    '#include <stdio.h>\nint main() {\n    int x = 5;\n    printf(\"debug: x=%d\\n\", x);\n    return 0;\n}',
    [{"mistake":"Ignoring compiler warnings","fix":"Treat warnings as errors; fix them all."}],
    {"description":"Add a printf debug statement printing x=5.","starter_code":"#include <stdio.h>\nint main() {\n    int x = 5;\n    // TODO\n    return 0;\n}","hints":"printf(\"debug: x=%d\\n\", x);","expected_output":"debug: x=5"},
    {"question":"-g flag does?","options":["optimizes","adds debug symbols","links math","warnings only"],"correct":1,"explanation":"-g adds debugging information for gdb."},
    ["printf for tracing","-g for debug symbols","-Wall -Wextra for warnings"],"Learn practical programs next."
)

# ---- PRACTICAL PROGRAMS ----
lesson("c-l16-01",
    "A practical program combines concepts: input, processing, output. Build a temperature converter "
    "Celsius to Fahrenheit: F = C * 9/5 + 32.",
    "Practical programs are like recipes — take input, follow steps, produce output.",
    [{"heading":"Converter","body":"double c, f;\nprintf(\"Enter Celsius: \");\nscanf(\"%lf\", &c);\nf = c * 9.0 / 5.0 + 32;\nprintf(\"F = %.2f\\n\", f);"}] ,
    '#include <stdio.h>\nint main() {\n    double c, f;\n    printf(\"Enter Celsius: \");\n    scanf(\"%lf\", &c);\n    f = c * 9.0 / 5.0 + 32;\n    printf(\"F = %.2f\\n\", f);\n    return 0;\n}',
    [{"mistake":"Using integer division 9/5","fix":"Use 9.0/5.0 for floating-point division."}],
    {"description":"Convert Celsius to Fahrenheit.","starter_code":"#include <stdio.h>\nint main() {\n    double c, f;\n    // TODO\n    return 0;\n}","hints":"scanf(\"%lf\", &c);\nf = c * 9.0 / 5.0 + 32;","expected_output":"(depends on input)"},
    {"question":"Celsius to Fahrenheit formula?","options":["C*9/5+32","C+32","C*5/9","C-32"],"correct":0,"explanation":"F = C × 9/5 + 32."},
    ["Combine input/process/output","Watch integer division","Use %.2f for 2 decimals"],"Learn more practical problems next."
)

lesson("c-l16-02",
    "Build a program that reads N integers into an array, finds the maximum, and prints it. "
    "Combines arrays, loops, and conditionals.",
    "Finding a maximum is like comparing runners — keep track of the fastest so far.",
    [{"heading":"Find max","body":"int max = arr[0];\nfor (int i = 1; i < n; i++)\n    if (arr[i] > max) max = arr[i];"}] ,
    '#include <stdio.h>\nint main() {\n    int arr[5] = {3, 9, 1, 7, 5};\n    int max = arr[0];\n    for (int i = 1; i < 5; i++)\n        if (arr[i] > max) max = arr[i];\n    printf(\"%d\\n\", max);\n    return 0;\n}',
    [{"mistake":"Initializing max to 0","fix":"Initialize to arr[0] to handle negatives."}],
    {"description":"Find max in {3,9,1,7,5}.","starter_code":"#include <stdio.h>\nint main() {\n    int arr[5] = {3, 9, 1, 7, 5};\n    // TODO\n    return 0;\n}","hints":"int max = arr[0];\nloop and compare","expected_output":"9"},
    {"question":"Initialize max to?","options":["0","arr[0]","1","-1"],"correct":1,"explanation":"Start with the first element so negatives work."},
    ["Arrays + loops + conditionals","Initialize max=arr[0]","Handle all-negative arrays"],"C language fundamentals complete."
]))

# Build the output file
header = '''"""Hand-crafted lesson content for C levels 4-6.

Generated batch. Lesson ID format: c-l{level:02d}-{lesson:02d}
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
'''

footer = '''    ]))
'''

import os
out_path = "D:\\Project-Fremen\\backend\\app\\data\\lesson_content_c_batch2.py"
with open(out_path, "w", encoding="utf-8") as f:
    f.write(header)
    for idx, l in enumerate(LESSONS):
        f.write("    _lesson(\n")
        f.write(f'        lesson_id="{l["lesson_id"]}",\n')
        f.write("        theory=(\n")
        f.write('            "')
        f.write(l["theory"].replace("\\", "\\\\").replace('"', '\\"') + "\",\n")
        f.write("        ),\n")
        f.write("        analogy=(\n")
        f.write('            "')
        f.write(l["analogy"].replace("\\", "\\\\").replace('"', '\\"') + "\",\n")
        f.write("        ),\n")
        f.write("        sections=[\n")
        for s in l["sections"]:
            f.write('            {\n')
            f.write(f'                "heading": "{s["heading"].replace(chr(10), " ").replace(chr(34), "\\\\")}",\n')
            f.write('                "body": (\n')
            body = s["body"]
            # escape backslashes and quotes, split into lines
            f.write('                    "')
            f.write(body.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '",\n')
            f.write('                ),\n')
            f.write('            },\n')
        f.write("        ],\n")
        if l["code_example"]:
            f.write("        code_example=_code(\n")
            code = l["code_example"]["code"]
            f.write('            """\n')
            f.write(code)
            f.write('"""\n')
            f.write("        ),\n")
        if l["common_mistakes"]:
            f.write("        common_mistakes=[\n")
            for m in l["common_mistakes"]:
                f.write('            {"mistake": "')
                f.write(m["mistake"].replace("\\", "\\\\").replace('"', '\\"') + '", "fix": "')
                f.write(m["fix"].replace("\\", "\\\\").replace('"', '\\"') + '"},\n')
            f.write("        ],\n")
        if l["exercise"]:
            f.write("        exercise={\n")
            ex = l["exercise"]
            f.write(f'            "description": "')
            f.write(ex["description"].replace("\\", "\\\\").replace('"', '\\"') + '",\n')
            f.write('            "starter_code": (\n')
            f.write('                """\n')
            f.write(ex["starter_code"])
            f.write('"""\n')
            f.write("            ),\n")
            f.write(f'            "hints": "')
            f.write(ex["hints"].replace("\\", "\\\\").replace('"', '\\"') + '",\n')
            f.write(f'            "expected_output": "')
            f.write(ex["expected_output"].replace("\\", "\\\\").replace('"', '\\"') + '",\n')
            f.write("        },\n")
        if l["quiz"]:
            f.write("        quiz={\n")
            q = l["quiz"]
            f.write(f'            "question": "')
            f.write(q["question"].replace("\\", "\\\\").replace('"', '\\"') + '",\n')
            f.write("            \"options\": [\n")
            for o in q["options"]:
                f.write(f'                "{o.replace("\\", "\\\\").replace(chr(34), "\\\\")}",\n')
            f.write("            ],\n")
            f.write(f'            "correct": {q["correct"]},\n')
            f.write(f'            "explanation": "')
            f.write(q["explanation"].replace("\\", "\\\\").replace('"', '\\"') + '",\n')
            f.write("        },\n")
        f.write("        key_takeaways=[\n")
        for t in l["key_takeaways"]:
            f.write(f'            "{t.replace("\\", "\\\\").replace(chr(34), "\\\\")}",\n')
        f.write("        ],\n")
        f.write(f'        next_steps="{l["next_steps"].replace("\\", "\\\\").replace(chr(34), "\\\\")}",\n')
        f.write("    ),\n")
    f.write(footer)

print(f"Wrote {len(LESSONS)} lessons to {out_path}")
