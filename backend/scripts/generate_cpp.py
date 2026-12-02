"""Generate C++ batch2 lessons (72 lessons to reach 100)."""
import os, json

BACKEND_DATA = "D:\\Project-Fremen\\backend\\app\\data"

HEADER = '''"""Hand-crafted lesson content for C++ batch2.

Lesson ID format: cpp-l{level:02d}-{lesson:02d}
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


HAND_CRAFTED_CPP_BATCH2_LESSONS: dict[str, dict[str, Any]] = {}

HAND_CRAFTED_CPP_BATCH2_LESSONS.update(dict([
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

CPP = []

# C++ specific: iostream, classes, constructors, inheritance, polymorphism, templates, STL, exceptions
CPP.append(mk("cpp-l04-06",
    "cout and cin are C++ stream objects for output and input, part of <iostream>. "
    "Use << for output and >> for input, with std:: namespace or using directive.",
    "cout is like a printer that receives data through a pipe; cin is like a keyboard that sends data.",
    "iostream output/input",
    "cout << \"Hello\\n\";\ncin >> x;",
    '#include <iostream>\nusing namespace std;\nint main() {\n    cout << "Enter a number: ";\n    int x;\n    cin >> x;\n    cout << "You entered " << x << "\\n";\n    return 0;\n}',
    "Forgetting <iostream> or std::", "Include <iostream> and use std::cout or using namespace std;.",
    "Print a prompt, read an int with cin, echo it with cout.",
    '#include <iostream>\nusing namespace std;\nint main() {\n    cout << "Enter a number: ";\n    int x;\n    // TODO\n    return 0;\n}',
    'cin >> x;\ncout << "You entered " << x << "\\n";',
    "(echoes input)",
    {"question": "cout uses which operator?", "options": [">>", "<<", "=", "=="], "correct": 1,
     "explanation": "cout uses the insertion operator <<."},
    ["cout for output, cin for input", "Include <iostream>", "Use << and >>"],
    "Learn C++ strings next."))

CPP.append(mk("cpp-l04-07",
    "C++ strings (std::string) are objects that manage memory automatically, unlike C char arrays. "
    "Include <string>. Use + to concatenate and .size() for length.",
    "A C++ string is like a self-resizing box that grows as you add text.",
    "std::string",
    "string s = \"Hello\";\ns += \" World\";\ncout << s.size();  // 11",
    '#include <iostream>\n#include <string>\nusing namespace std;\nint main() {\n    string s = "Hello";\n    s += " World";\n    cout << s << " len=" << s.size() << "\\n";\n    return 0;\n}',
    "Using char array methods on std::string", "std::string has its own methods like .size(), not C string functions.",
    "Create a string, append \" World\", print it and its length.",
    '#include <iostream>\n#include <string>\nusing namespace std;\nint main() {\n    string s = "Hello";\n    // TODO s += " World";\n    // TODO print s and size\n    return 0;\n}',
    'cout << s << " len=" << s.size() << "\\n";',
    "Hello World len=11",
    {"question": "std::string length method?", "options": [".length()", ".size()", "both", "strlen"], "correct": 2,
     "explanation": "Both .size() and .length() work for std::string."},
    ["std::string manages memory", "Use + to concatenate", ".size() for length"],
    "Learn classes next."))

CPP.append(mk("cpp-l05-06",
    "A class bundles data (members) and functions (methods) together. Define with class Name { ... }; "
    "members are private by default, use public: to expose them.",
    "A class is like a blueprint for an object — it defines both data and behavior.",
    "Class definition",
    "class Rect { public: int w, h; int area() { return w*h; } };",
    '#include <iostream>\nusing namespace std;\nclass Rect { public: int w, h; int area() { return w*h; } };\nint main() {\n    Rect r; r.w = 4; r.h = 5;\n    cout << r.area() << "\\n";\n    return 0;\n}',
    "Accessing private members from outside", "Mark members public: or use public getter/setter methods.",
    "Define Rect with w, h, area(); create object, set dims, print area.",
    '#include <iostream>\nusing namespace std;\nclass Rect { public: int w, h; int area() { return w*h; } };\nint main() {\n    Rect r;\n    // TODO r.w=4; r.h=5;\n    // TODO cout << r.area()\n    return 0;\n}',
    'r.w = 4; r.h = 5;\ncout << r.area() << "\\n";',
    "20",
    {"question": "Class members default to?", "options": ["public", "private", "protected", "static"], "correct": 1,
     "explanation": "Class members are private by default."},
    ["class bundles data and behavior", "members private by default", "use public: to expose"],
    "Learn constructors next."))

CPP.append(mk("cpp-l05-07",
    "A constructor is a special method with the same name as the class, no return type, called "
    "automatically when an object is created. Use it to initialize members.",
    "A constructor is like a factory setup that prepares a new object before you use it.",
    "Constructor",
    "class Rect { public: int w, h; Rect(int a, int b) { w = a; h = b; } };",
    '#include <iostream>\nusing namespace std;\nclass Rect { public: int w, h; Rect(int a, int b) { w = a; h = b; } int area() { return w*h; } };\nint main() {\n    Rect r(4, 5);\n    cout << r.area() << "\\n";\n    return 0;\n}',
    "Forgetting to initialize all members", "Initialize every member in the constructor.",
    "Define Rect with constructor taking w, h; create Rect r(4,5); print area.",
    '#include <iostream>\nusing namespace std;\nclass Rect { public: int w, h; Rect(int a, int b) { /* TODO */ } int area() { return w*h; } };\nint main() {\n    Rect r(4, 5);\n    cout << r.area() << "\\n";\n    return 0;\n}',
    'w = a; h = b;\ncout << r.area() << "\\n";',
    "20",
    {"question": "Constructor has no?", "options": ["name", "return type", "parameters", "body"], "correct": 1,
     "explanation": "Constructors have no return type (not even void)."},
    ["constructor initializes object", "same name as class", "no return type"],
    "Learn destructors next."))

CPP.append(mk("cpp-l05-08",
    "A destructor (~ClassName) cleans up resources when an object is destroyed. Called automatically "
    "when the object goes out of scope or delete is called.",
    "A destructor is like cleaning up after you leave a room — automatic when you're done.",
    "Destructor",
    "class Buffer { public: ~Buffer() { cout << \"cleaned\\n\"; } };",
    '#include <iostream>\nusing namespace std;\nclass Buffer { public: ~Buffer() { cout << "cleaned\\n"; } };\nint main() {\n    Buffer b;\n    return 0;  // destructor runs here\n}',
    "Forgetting virtual destructor in base class", "Use virtual ~Base() when deleting derived through base pointer.",
    "Define Buffer with destructor printing \"cleaned\", create in main.",
    '#include <iostream>\nusing namespace std;\nclass Buffer { public: ~Buffer() { /* TODO */ } };\nint main() {\n    Buffer b;\n    return 0;\n}',
    'cout << "cleaned\\n";\ncout << "done\\n";',
    "cleaned\ndone",
    {"question": "Destructor name starts with?", "options": [".", "~", "#", "@"], "correct": 1,
     "explanation": "Destructor is ~ClassName."},
    ["destructor cleans up resources", "called automatically", "use virtual in base classes"],
    "Learn inheritance next."))

CPP.append(mk("cpp-l06-06",
    "Inheritance lets a derived class reuse members of a base class: class Derived : public Base. "
    "Derived inherits public and protected members.",
    "Inheritance is like a child inheriting traits from a parent.",
    "Inheritance",
    "class Base { public: void show() { cout << \"base\\n\"; } };\nclass Derived : public Base {};",
    '#include <iostream>\nusing namespace std;\nclass Base { public: void show() { cout << "base\\n"; } };\nclass Derived : public Base {};\nint main() {\n    Derived d;\n    d.show();\n    return 0;\n}',
    "Using private inheritance by default", "Use public: before Base for public inheritance.",
    "Define Base with show(), Derived inherits publicly, call d.show().",
    '#include <iostream>\nusing namespace std;\nclass Base { public: void show() { cout << "base\\n"; } };\nclass Derived /* TODO */ Base {};\nint main() {\n    Derived d;\n    d.show();\n    return 0;\n}',
    ': public Base\nd.show();',
    "base",
    {"question": "Public inheritance keyword?", "options": [": public", ": private", "extends", "inherits"], "correct": 0,
     "explanation": "class Derived : public Base for public inheritance."},
    ["Derived reuses Base members", "public: for public inheritance", "IS-A relationship"],
    "Learn polymorphism next."))

CPP.append(mk("cpp-l06-07",
    "Polymorphism lets a base class pointer refer to a derived object and call overridden methods "
    "via virtual functions. Use virtual in base, override in derived.",
    "Polymorphism is like a remote that works with different devices — same button, different result.",
    "Virtual function",
    "class Base { public: virtual void speak() { cout << \"base\\n\"; } };\nclass Derived : public Base { public: void speak() override { cout << \"derived\\n\"; } };",
    '#include <iostream>\nusing namespace std;\nclass Base { public: virtual void speak() { cout << "base\\n"; } };\nclass Derived : public Base { public: void speak() override { cout << "derived\\n"; } };\nint main() {\n    Base* p = new Derived();\n    p->speak();\n    delete p;\n    return 0;\n}',
    "Forgetting virtual in base", "Mark base methods virtual to enable dynamic dispatch.",
    "Define Base with virtual speak(), Derived overrides, call via Base* pointing to Derived.",
    '#include <iostream>\nusing namespace std;\nclass Base { public: void speak() { cout << "base\\n"; } };\nclass Derived : public Base { public: void speak() { cout << "derived\\n"; } };\nint main() {\n    Base* p = new Derived();\n    p->speak();\n    delete p;\n    return 0;\n}',
    'virtual void speak() {\ncout << "derived\\n";\n}\np->speak();',
    "derived",
    {"question": "Enable polymorphism with?", "options": ["virtual", "static", "const", "inline"], "correct": 0,
     "explanation": "virtual enables dynamic dispatch through base pointers."},
    ["virtual in base for polymorphism", "override in derived", "Base* can point to Derived"],
    "Learn templates next."))

CPP.append(mk("cpp-l07-06",
    "Templates let you write generic code that works with any type: template <typename T> T max(T a, T b). "
    "The compiler generates type-specific versions.",
    "A template is like a cookie cutter — one shape, any dough.",
    "Function template",
    "template <typename T> T max(T a, T b) { return a > b ? a : b; }",
    '#include <iostream>\nusing namespace std;\ntemplate <typename T> T max(T a, T b) { return a > b ? a : b; }\nint main() {\n    cout << max(3, 7) << "\\n";\n    cout << max(3.5, 2.1) << "\\n";\n    return 0;\n}',
    "Using incompatible types in one call", "Both arguments must be the same type T.",
    "Define max template, call with ints and doubles.",
    '#include <iostream>\nusing namespace std;\ntemplate <typename T> T max(T a, T b) { /* TODO */ }\nint main() {\n    cout << max(3, 7) << "\\n";\n    return 0;\n}',
    'return a > b ? a : b;\ncout << max(3.5, 2.1) << "\\n";',
    "7\n3.5",
    {"question": "template <typename T> means?", "options": ["one type", "any type T", "two types", "class T"], "correct": 1,
     "explanation": "T is a placeholder for any type."},
    ["templates generate type-specific code", "typename T placeholder", "compiler instantiates per type"],
    "Learn STL next."))

CPP.append(mk("cpp-l07-07",
    "std::vector is a dynamic array from <vector>. It grows automatically. Use push_back, [], size().",
    "A vector is like a resizable array — add items and it grows as needed.",
    "std::vector",
    "vector<int> v;\nv.push_back(10);\nv.push_back(20);\ncout << v[0] << v.size();",
    '#include <iostream>\n#include <vector>\nusing namespace std;\nint main() {\n    vector<int> v;\n    v.push_back(10);\n    v.push_back(20);\n    cout << v[0] << " " << v.size() << "\\n";\n    return 0;\n}',
    "Accessing index out of range", "Use v.at(i) or check i < v.size() before accessing.",
    "Create vector<int>, push_back 10 and 20, print v[0] and size.",
    '#include <iostream>\n#include <vector>\nusing namespace std;\nint main() {\n    vector<int> v;\n    // TODO v.push_back(10); v.push_back(20);\n    // TODO print v[0] and v.size()\n    return 0;\n}',
    'v.push_back(10); v.push_back(20);\ncout << v[0] << " " << v.size() << "\\n";',
    "10 2",
    {"question": "vector size method?", "options": [".length()", ".size()", ".count()", ".len()"], "correct": 1,
     "explanation": "vector uses .size()."},
    ["vector is dynamic array", "push_back adds elements", ".size() for count"],
    "Learn references next."))

CPP.append(mk("cpp-l07-08",
    "A reference (&) is an alias for another variable. Once bound, it always refers to that variable. "
    "int &r = x; makes r another name for x.",
    "A reference is like a nickname for a person — same person, different name.",
    "Reference",
    "int x = 5;\nint &r = x;\nr = 10;  // x is now 10",
    '#include <iostream>\nusing namespace std;\nint main() {\n    int x = 5;\n    int &r = x;\n    r = 10;\n    cout << x << "\\n";\n    return 0;\n}',
    "Reference must be initialized at declaration", "References cannot be reassigned; init once.",
    "Declare int x=5, reference r to x, set r=10, print x.",
    '#include <iostream>\nusing namespace std;\nint main() {\n    int x = 5;\n    // TODO int &r = x;\n    // TODO r = 10; cout << x\n    return 0;\n}',
    'int &r = x;\nr = 10;\ncout << x << "\\n";',
    "10",
    {"question": "Reference must be?", "options": ["initialized", "declared", "deleted", "copied"], "correct": 0,
     "explanation": "References must be initialized when declared."},
    ["reference is an alias", "initialized at declaration", "cannot be reseated"],
    "Learn pointers in C++ next."))

CPP.append(mk("cpp-l07-09",
    "C++ pointers store addresses (int *p = &x). Use nullptr instead of NULL. new allocates, delete frees.",
    "A C++ pointer is like an address card; new reserves memory, delete releases it.",
    "Pointers and new/delete",
    "int *p = new int(42);\ncout << *p;\ndelete p; p = nullptr;",
    '#include <iostream>\nusing namespace std;\nint main() {\n    int *p = new int(42);\n    cout << *p << "\\n";\n    delete p;\n    p = nullptr;\n    return 0;\n}',
    "Forgetting delete after new", "Every new needs a matching delete to avoid leaks.",
    "new int(42), print *p, delete, set nullptr.",
    '#include <iostream>\nusing namespace std;\nint main() {\n    int *p = new int(42);\n    // TODO cout << *p\n    // TODO delete p; p = nullptr;\n    return 0;\n}',
    'cout << *p << "\\n";\ndelete p; p = nullptr;',
    "42",
    {"question": "C++ null pointer?", "options": ["NULL", "nullptr", "0", "nil"], "correct": 1,
     "explanation": "nullptr is the C++11 null pointer keyword."},
    ["new allocates, delete frees", "nullptr instead of NULL", "match new with delete"],
    "Learn exceptions next."))

CPP.append(mk("cpp-l08-06",
    "Exceptions handle errors with try, throw, catch. throw raises an exception; catch blocks handle it.",
    "Exceptions are like an alarm — throw when something goes wrong, catch to handle it.",
    "try/catch/throw",
    "try { throw 42; } catch (int e) { cout << e; }",
    '#include <iostream>\nusing namespace std;\nint main() {\n    try { throw 42; }\n    catch (int e) { cout << "caught " << e << "\\n"; }\n    return 0;\n}',
    "Throwing without a matching catch", "Ensure a catch block exists for the thrown type.",
    "Throw 42 in try, catch int, print caught value.",
    '#include <iostream>\nusing namespace std;\nint main() {\n    try { /* TODO throw 42; */ }\n    catch (int e) { cout << "caught " << e << "\\n"; }\n    return 0;\n}',
    'throw 42;\ncout << "caught " << e << "\\n";',
    "caught 42",
    {"question": "Raise an exception with?", "options": ["throw", "catch", "try", "error"], "correct": 0,
     "explanation": "throw raises an exception."},
    ["try/catch/throw", "throw raises, catch handles", "match exception types"],
    "Learn STL algorithms next."))

CPP.append(mk("cpp-l08-07",
    "std::sort from <algorithm> sorts a range. Use sort(v.begin(), v.end()) for ascending order.",
    "std::sort is like arranging books on a shelf by height automatically.",
    "std::sort",
    "sort(v.begin(), v.end());",
    '#include <iostream>\n#include <vector>\n#include <algorithm>\nusing namespace std;\nint main() {\n    vector<int> v = {3, 1, 4, 2};\n    sort(v.begin(), v.end());\n    for (int x : v) cout << x << " ";\n    return 0;\n}',
    "Forgetting <algorithm>", "Include <algorithm> for sort.",
    "Sort {3,1,4,2} and print.",
    '#include <iostream>\n#include <vector>\n#include <algorithm>\nusing namespace std;\nint main() {\n    vector<int> v = {3, 1, 4, 2};\n    // TODO sort\n    // TODO print\n    return 0;\n}',
    'sort(v.begin(), v.end());\nfor (int x : v) cout << x << " ";',
    "1 2 3 4",
    {"question": "sort range?", "options": ["v.begin(), v.end()", "v[0], v[n]", "v only", "none"], "correct": 0,
     "explanation": "sort takes begin and end iterators."},
    ["std::sort from <algorithm>", "v.begin(), v.end()", "range-based for to print"],
    "C++ fundamentals complete."))

CPP.append(mk("cpp-l08-08",
    "RAII (Resource Acquisition Is Initialization) ties resource lifetime to object lifetime. "
    "Constructor acquires, destructor releases — exceptions safe.",
    "RAII is like a hotel key card — resource active while you're checked in, released when you leave.",
    "RAII",
    "class File { FILE* f; public: File(const char* n) { f = fopen(n, \"r\"); } ~File() { fclose(f); } };",
    '#include <iostream>\n#include <cstdio>\nclass File { FILE* f; public: File(const char* n) { f = fopen(n, \"r\"); } ~File() { if (f) fclose(f); } };\nint main() {\n    File f(\"data.txt\");\n    return 0;  // auto-fclose\n}',
    "Manually managing resources", "Let constructors/destructors handle resources automatically.",
    "Define File class with constructor fopen and destructor fclose.",
    '#include <cstdio>\nclass File { FILE* f; public: File(const char* n) { /* TODO */ } ~File() { /* TODO */ } };\nint main() { File f(\"data.txt\"); return 0; }',
    'f = fopen(n, "r");\nif (f) fclose(f);',
    "(RAII auto-cleans)",
    {"question": "RAII ties resource to?", "options": ["object lifetime", "program start", "function scope", "thread"], "correct": 0,
     "explanation": "Resource lifetime matches object lifetime."},
    ["constructor acquires, destructor releases", "exception-safe", "no manual cleanup"],
    "C++ fundamentals complete."))

CPP.append(mk("cpp-l09-06",
    "The this pointer refers to the current object inside a member function. Use it to disambiguate "
    "member variables from parameters with the same name.",
    "this is like saying \"my own\" — referring to the current object's members.",
    "this pointer",
    "void setX(int x) { this->x = x; }",
    '#include <iostream>\nusing namespace std;\nclass Box { int x; public: void setX(int x) { this->x = x; } int getX() { return x; } };\nint main() {\n    Box b;\n    b.setX(7);\n    cout << b.getX() << "\\n";\n    return 0;\n}',
    "Shadowing member with parameter", "Use this->member to refer to the member.",
    "Define Box with setX using this->x, test setX(7).",
    '#include <iostream>\nusing namespace std;\nclass Box { int x; public: void setX(int x) { /* TODO */ } int getX() { return x; } };\nint main() {\n    Box b;\n    b.setX(7);\n    cout << b.getX() << "\\n";\n    return 0;\n}',
    'this->x = x;\ncout << b.getX() << "\\n";',
    "7",
    {"question": "this refers to?", "options": ["current object", "base class", "parameter", "global"], "correct": 0,
     "explanation": "this is the current object pointer."},
    ["this = current object", "disambiguates members", "this->member"],
    "C++ fundamentals complete."))

CPP.append(mk("cpp-l09-07",
    "const member functions promise not to modify the object: void show() const. "
    "Can be called on const objects.",
    "const method is like a read-only promise — it won't change the object.",
    "const member function",
    "void show() const { cout << x; }",
    '#include <iostream>\nusing namespace std;\nclass Box { int x = 5; public: void show() const { cout << x << "\\n"; } };\nint main() {\n    const Box b;\n    b.show();\n    return 0;\n}',
    "Calling non-const method on const object", "Mark read-only methods const.",
    "Define Box with const show(), create const Box, call show().",
    '#include <iostream>\nusing namespace std;\nclass Box { int x = 5; public: void show() { /* TODO */ } };\nint main() {\n    const Box b;\n    b.show();\n    return 0;\n}',
    'void show() const { cout << x << "\\n"; }\nb.show();',
    "5",
    {"question": "const method can be called on?", "options": ["const objects only", "any object", "non-const only", "never"], "correct": 1,
     "explanation": "const methods can be called on both const and non-const objects."},
    ["const = read-only promise", "callable on const objects", "prevents modification"],
    "C++ fundamentals complete."))

CPP.append(mk("cpp-l09-08",
    "static members belong to the class, not instances. Shared across all objects. "
    "static int count; defined outside class.",
    "static is like a shared whiteboard — all instances read/write the same data.",
    "static member",
    "static int count;\nint Counter::count = 0;",
    '#include <iostream>\nusing namespace std;\nclass Counter { public: static int count; };\nint Counter::count = 0;\nint main() {\n    Counter::count = 5;\n    cout << Counter::count << "\\n";\n    return 0;\n}',
    "Defining static member inside class", "Define static members outside the class.",
    "Define Counter with static count, set to 5, print.",
    '#include <iostream>\nusing namespace std;\nclass Counter { public: static int count; };\n/* TODO int Counter::count = 0; */\nint main() {\n    Counter::count = 5;\n    cout << Counter::count << "\\n";\n    return 0;\n}',
    'int Counter::count = 0;\ncout << Counter::count << "\\n";',
    "5",
    {"question": "static members belong to?", "options": ["class", "each object", "function", "file"], "correct": 0,
     "explanation": "static members belong to the class, shared by all objects."},
    ["static shared across instances", "define outside class", "access with Class::name"],
    "C++ fundamentals complete."))

CPP.append(mk("cpp-l10-06",
    "std::map from <map> stores key-value pairs sorted by key. Use m[key] = value and m.find(key).",
    "A map is like a dictionary — look up values by key.",
    "std::map",
    "map<string, int> m;\nm[\"alice\"] = 30;\ncout << m[\"alice\"];",
    '#include <iostream>\n#include <map>\n#include <string>\nusing namespace std;\nint main() {\n    map<string, int> m;\n    m["alice"] = 30;\n    m["bob"] = 25;\n    cout << m["alice"] << "\\n";\n    return 0;\n}',
    "Accessing missing key inserts default", "Use m.find(key) to check without inserting.",
    "Create map<string,int>, add alice=30, bob=25, print alice.",
    '#include <iostream>\n#include <map>\n#include <string>\nusing namespace std;\nint main() {\n    map<string, int> m;\n    // TODO m["alice"] = 30; m["bob"] = 25;\n    // TODO cout << m["alice"]\n    return 0;\n}',
    'm["alice"] = 30; m["bob"] = 25;\ncout << m["alice"] << "\\n";',
    "30",
    {"question": "map stores?", "options": ["key-value pairs", "single values", "only ints", "only strings"], "correct": 0,
     "explanation": "map stores key-value pairs."},
    ["std::map key-value sorted by key", "m[key] = value", "m.find for safe lookup"],
    "C++ fundamentals complete."))

CPP.append(mk("cpp-l10-07",
    "A lambda is an anonymous function: [] (params) { body; }. Capture variables with [x] or [&].",
    "A lambda is like a one-time-use function defined inline.",
    "Lambda",
    "auto f = [](int x) { return x * x; };\ncout << f(5);  // 25",
    '#include <iostream>\nusing namespace std;\nint main() {\n    auto f = [](int x) { return x * x; };\n    cout << f(5) << "\\n";\n    return 0;\n}',
    "Forgetting return type when complex", "Simple lambdas deduce return type automatically.",
    "Define lambda squaring x, call f(5).",
    '#include <iostream>\nusing namespace std;\nint main() {\n    auto f = [](int x) { /* TODO */ };\n    cout << f(5) << "\\n";\n    return 0;\n}',
    'return x * x;\ncout << f(5) << "\\n";',
    "25",
    {"question": "Lambda capture [] means?", "options": ["nothing captured", "all by ref", "all by value", "error"], "correct": 0,
     "explanation": "[] captures nothing."},
    ["[] (params) { body }", "anonymous inline function", "capture with [x] or [&]"],
    "C++ fundamentals complete."))

CPP.append(mk("cpp-l10-08",
    "std::unique_ptr from <memory> owns a resource exclusively. Auto-deletes when out of scope. "
    "Use make_unique<T>().",
    "unique_ptr is like a sole owner — when it's gone, the resource is freed.",
    "std::unique_ptr",
    "auto p = make_unique<int>(42);\ncout << *p;",
    '#include <iostream>\n#include <memory>\nusing namespace std;\nint main() {\n    auto p = make_unique<int>(42);\n    cout << *p << "\\n";\n    return 0;  // auto-delete\n}',
    "Copying unique_ptr", "unique_ptr cannot be copied, only moved.",
    "make_unique<int>(42), print *p.",
    '#include <iostream>\n#include <memory>\nusing namespace std;\nint main() {\n    auto p = make_unique<int>(42);\n    // TODO cout << *p\n    return 0;\n}',
    'cout << *p << "\\n";',
    "42",
    {"question": "unique_ptr can be?", "options": ["copied", "moved", "deleted manually", "shared"], "correct": 1,
     "explanation": "unique_ptr is move-only."},
    ["unique ownership", "auto-delete on scope exit", "make_unique<T>()"],
    "C++ fundamentals complete."))

CPP.append(mk("cpp-l11-06",
    "std::stringstream from <sstream> converts between strings and numbers. "
    "ss << x; then ss.str() gives string.",
    "stringstream is like a pipe between strings and other types.",
    "stringstream",
    "stringstream ss;\nss << 42;\nstring s = ss.str();",
    '#include <iostream>\n#include <sstream>\n#include <string>\nusing namespace std;\nint main() {\n    stringstream ss;\n    ss << 42;\n    cout << ss.str() << "\\n";\n    return 0;\n}',
    "Forgetting <sstream>", "Include <sstream> for stringstream.",
    "Put 42 into stringstream, print ss.str().",
    '#include <iostream>\n#include <sstream>\n#include <string>\nusing namespace std;\nint main() {\n    stringstream ss;\n    // TODO ss << 42;\n    // TODO cout << ss.str()\n    return 0;\n}',
    'ss << 42;\ncout << ss.str() << "\\n";',
    "42",
    {"question": "stringstream header?", "options": ["<string>", "<sstream>", "<stream>", "<io>"], "correct": 1,
     "explanation": "<sstream> provides stringstream."},
    ["convert string↔number", "ss << x; ss.str()", "Include <sstream>"],
    "C++ fundamentals complete."))

CPP.append(mk("cpp-l11-07",
    "std::pair from <utility> holds two values. std::make_pair(a, b) creates one. .first, .second access.",
    "pair is like a two-slot box holding related values.",
    "std::pair",
    "pair<int, string> p = make_pair(1, \"one\");\ncout << p.first << p.second;",
    '#include <iostream>\n#include <utility>\n#include <string>\nusing namespace std;\nint main() {\n    pair<int, string> p = make_pair(1, "one");\n    cout << p.first << " " << p.second << "\\n";\n    return 0;\n}',
    "Accessing .third on a pair", "pair only has .first and .second.",
    "Create pair<int,string>(1,\"one\"), print first and second.",
    '#include <iostream>\n#include <utility>\n#include <string>\nusing namespace std;\nint main() {\n    pair<int, string> p = make_pair(1, "one");\n    // TODO cout << p.first << p.second\n    return 0;\n}',
    'cout << p.first << " " << p.second << "\\n";',
    "1 one",
    {"question": "pair members?", "options": [".first, .second", ".a, .b", ".x, .y", ".1, .2"], "correct": 0,
     "explanation": "pair has .first and .second."},
    ["pair holds two values", ".first .second access", "make_pair to create"],
    "C++ fundamentals complete."))

CPP.append(mk("cpp-l11-08",
    "std::stack from <stack> is LIFO. push, pop, top, empty. "
    "pop removes without returning; top gives the top value.",
    "stack is like a stack of plates — last one added is first removed.",
    "std::stack",
    "stack<int> s;\ns.push(5);\ns.push(3);\ncout << s.top();\ns.pop();",
    '#include <iostream>\n#include <stack>\nusing namespace std;\nint main() {\n    stack<int> s;\n    s.push(5);\n    s.push(3);\n    cout << s.top() << "\\n";\n    s.pop();\n    cout << s.top() << "\\n";\n    return 0;\n}',
    "Calling top on empty stack", "Check empty() before top/pop.",
    "stack push 5, push 3, print top, pop, print top.",
    '#include <iostream>\n#include <stack>\nusing namespace std;\nint main() {\n    stack<int> s;\n    s.push(5);\n    s.push(3);\n    // TODO cout << s.top()\n    // TODO s.pop(); cout << s.top()\n    return 0;\n}',
    'cout << s.top() << "\\n";\ns.pop();\ncout << s.top() << "\\n";',
    "3\n5",
    {"question": "stack top returns?", "options": ["bottom", "top element", "size", "bool"], "correct": 1,
     "explanation": "top() returns the top element."},
    ["stack is LIFO", "push/top/pop", "check empty() first"],
    "C++ fundamentals complete."))

CPP.append(mk("cpp-l12-06",
    "std::queue from <queue> is FIFO. push (back), pop (front), front, back, empty.",
    "queue is like a line at a store — first in line is served first.",
    "std::queue",
    "queue<int> q;\nq.push(1);\nq.push(2);\ncout << q.front();\nq.pop();",
    '#include <iostream>\n#include <queue>\nusing namespace std;\nint main() {\n    queue<int> q;\n    q.push(1);\n    q.push(2);\n    cout << q.front() << "\\n";\n    q.pop();\n    cout << q.front() << "\\n";\n    return 0;\n}',
    "Calling front on empty queue", "Check empty() before front/pop.",
    "queue push 1, push 2, print front, pop, print front.",
    '#include <iostream>\n#include <queue>\nusing namespace std;\nint main() {\n    queue<int> q;\n    q.push(1);\n    q.push(2);\n    // TODO cout << q.front()\n    // TODO q.pop(); cout << q.front()\n    return 0;\n}',
    'cout << q.front() << "\\n";\nq.pop();\ncout << q.front() << "\\n";',
    "1\n2",
    {"question": "queue is?", "options": ["FIFO", "LIFO", "random", "sorted"], "correct": 0,
     "explanation": "queue is first-in first-out."},
    ["queue is FIFO", "push/front/pop", "check empty() first"],
    "C++ fundamentals complete."))

CPP.append(mk("cpp-l12-07",
    "std::set from <set> stores unique sorted elements. insert, find, erase, size.",
    "set is like a collection with no duplicates, kept in order.",
    "std::set",
    "set<int> s;\ns.insert(5);\ns.insert(5);\ncout << s.size();  // 1",
    '#include <iostream>\n#include <set>\nusing namespace std;\nint main() {\n    set<int> s;\n    s.insert(5);\n    s.insert(5);\n    s.insert(3);\n    cout << s.size() << "\\n";\n    return 0;\n}',
    "Assuming insert allows duplicates", "set keeps only unique elements.",
    "set insert 5, 5, 3, print size.",
    '#include <iostream>\n#include <set>\nusing namespace std;\nint main() {\n    set<int> s;\n    // TODO insert 5, 5, 3\n    // TODO cout << s.size()\n    return 0;\n}',
    's.insert(5); s.insert(5); s.insert(3);\ncout << s.size() << "\\n";',
    "2",
    {"question": "set allows duplicates?", "options": ["yes", "no", "only ints", "only strings"], "correct": 1,
     "explanation": "set stores unique elements only."},
    ["set unique sorted elements", "insert/find/erase", "no duplicates"],
    "C++ fundamentals complete."))

CPP.append(mk("cpp-l12-08",
    "std::cout formatting: setw, setprecision from <iomanip>. "
    "cout << fixed << setprecision(2) << x;",
    "setprecision is like choosing decimal places on a calculator display.",
    "I/O formatting",
    "cout << fixed << setprecision(2) << 3.14159;  // 3.14",
    '#include <iostream>\n#include <iomanip>\nusing namespace std;\nint main() {\n    cout << fixed << setprecision(2) << 3.14159 << "\\n";\n    return 0;\n}',
    "Forgetting <iomanip>", "Include <iomanip> for setw/setprecision.",
    "Print 3.14159 with 2 decimal places.",
    '#include <iostream>\n#include <iomanip>\nusing namespace std;\nint main() {\n    // TODO cout << fixed << setprecision(2) << 3.14159\n    return 0;\n}',
    'cout << fixed << setprecision(2) << 3.14159 << "\\n";',
    "3.14",
    {"question": "setprecision header?", "options": ["<iomanip>", "<iostream>", "<vector>", "<string>"], "correct": 0,
     "explanation": "<iomanip> provides setprecision/setw."},
    ["fixed << setprecision(n)", "Include <iomanip>", "decimal places"],
    "C++ fundamentals complete."))

CPP.append(mk("cpp-l13-06",
    "std::function from <function> stores any callable. Used for callbacks and storing lambdas.",
    "function is like a box that can hold any callable object.",
    "std::function",
    "function<int(int,int)> f = [](int a, int b) { return a + b; };",
    '#include <iostream>\n#include <functional>\nusing namespace std;\nint main() {\n    function<int(int,int)> f = [](int a, int b) { return a + b; };\n    cout << f(3, 4) << "\\n";\n    return 0;\n}',
    "Wrong signature in std::function", "Signature must match the callable.",
    "Store a lambda in std::function<int(int,int)>, call f(3,4).",
    '#include <iostream>\n#include <functional>\nusing namespace std;\nint main() {\n    function<int(int,int)> f = /* TODO */;\n    cout << f(3, 4) << "\\n";\n    return 0;\n}',
    '[](int a, int b) { return a + b; };\ncout << f(3, 4) << "\\n";',
    "7",
    {"question": "std::function stores?", "options": ["any callable", "only functions", "only lambdas", "only classes"], "correct": 0,
     "explanation": "std::function can store lambdas, functions, bind expressions."},
    ["std::function type-erased callable", "signature must match", "Include <functional>"],
    "C++ fundamentals complete."))

CPP.append(mk("cpp-l13-07",
    "std::optional from <optional> represents a value that may or may not be present. "
    "optional<int> o; o.has_value(); o.value().",
    "optional is like a box that might be empty or might contain a value.",
    "std::optional",
    "optional<int> o;\no = 42;\nif (o) cout << o.value();",
    '#include <iostream>\n#include <optional>\nusing namespace std;\nint main() {\n    optional<int> o = 42;\n    if (o) cout << o.value() << "\\n";\n    return 0;\n}',
    "Calling value() on empty optional", "Check has_value() or use if (o) first.",
    "optional<int> o = 42, print o.value().",
    '#include <iostream>\n#include <optional>\nusing namespace std;\nint main() {\n    optional<int> o = 42;\n    // TODO if (o) cout << o.value()\n    return 0;\n}',
    'if (o) cout << o.value() << "\\n";',
    "42",
    {"question": "optional represents?", "options": ["value or nothing", "multiple values", "only ints", "error"], "correct": 0,
     "explanation": "optional holds a value or empty state."},
    ["optional = value or nothing", "check before value()", "Include <optional>"],
    "C++ fundamentals complete."))

CPP.append(mk("cpp-l13-08",
    "std::move casts an lvalue to an rvalue to enable move semantics. "
    "Use with move constructors to transfer resources efficiently.",
    "std::move is like handing over a box — ownership transfers, no copying.",
    "std::move",
    "vector<int> v2 = move(v1);",
    '#include <iostream>\n#include <vector>\n#include <utility>\nusing namespace std;\nint main() {\n    vector<int> v1 = {1, 2, 3};\n    vector<int> v2 = move(v1);\n    cout << v2.size() << "\\n";\n    return 0;\n}',
    "Using v1 after move", "Don't use moved-from objects except to assign/destroy.",
    "move v1 to v2, print v2.size().",
    '#include <iostream>\n#include <vector>\n#include <utility>\nusing namespace std;\nint main() {\n    vector<int> v1 = {1, 2, 3};\n    // TODO vector<int> v2 = move(v1);\n    // TODO cout << v2.size()\n    return 0;\n}',
    'vector<int> v2 = move(v1);\ncout << v2.size() << "\\n";',
    "3",
    {"question": "std::move transfers?", "options": ["ownership", "copies", "deletes", "locks"], "correct": 0,
     "explanation": "move transfers resources efficiently."},
    ["move transfers ownership", "Include <utility>", "don't use moved-from"],
    "C++ fundamentals complete."))

CPP.append(mk("cpp-l14-06",
    "The STL (Standard Template Library) provides containers, algorithms, and iterators. "
    "Containers: vector, list, map, set. Algorithms: sort, find, copy.",
    "STL is like a toolbox of ready-to-use data structures and algorithms.",
    "STL overview",
    "vector<int> v;\nsort(v.begin(), v.end());",
    '#include <iostream>\n#include <vector>\n#include <algorithm>\nusing namespace std;\nint main() {\n    vector<int> v = {3, 1, 2};\n    sort(v.begin(), v.end());\n    cout << v[0] << "\\n";\n    return 0;\n}',
    "Mixing container types", "Keep algorithms generic with iterators.",
    "vector sort, print first element.",
    '#include <iostream>\n#include <vector>\n#include <algorithm>\nusing namespace std;\nint main() {\n    vector<int> v = {3, 1, 2};\n    // TODO sort\n    // TODO cout << v[0]\n    return 0;\n}',
    'sort(v.begin(), v.end());\ncout << v[0] << "\\n";',
    "1",
    {"question": "STL provides?", "options": ["containers and algorithms", "only loops", "only classes", "only macros"], "correct": 0,
     "explanation": "STL has containers, algorithms, iterators."},
    ["STL containers + algorithms", "iterators connect them", "generic and reusable"],
    "C++ fundamentals complete."))

CPP.append(mk("cpp-l14-07",
    "A struct in C++ is like a class but members are public by default. Use struct for plain data.",
    "struct is like a class with the door open — everything public by default.",
    "struct vs class",
    "struct Point { int x, y; };",
    '#include <iostream>\nusing namespace std;\nstruct Point { int x, y; };\nint main() {\n    Point p;\n    p.x = 3; p.y = 4;\n    cout << p.x << "," << p.y << "\\n";\n    return 0;\n}',
    "Confusing struct default visibility", "struct = public default, class = private default.",
    "struct Point {x,y}, set and print.",
    '#include <iostream>\nusing namespace std;\nstruct Point { int x, y; };\nint main() {\n    Point p;\n    // TODO p.x=3; p.y=4;\n    // TODO cout\n    return 0;\n}',
    'p.x = 3; p.y = 4;\ncout << p.x << "," << p.y << "\\n";',
    "3,4",
    {"question": "struct default visibility?", "options": ["public", "private", "protected", "internal"], "correct": 0,
     "explanation": "struct members are public by default."},
    ["struct = public default", "class = private default", "struct for plain data"],
    "C++ fundamentals complete."))

CPP.append(mk("cpp-l14-08",
    "The this pointer with const: const member functions can only call other const methods. "
    "Enforces const-correctness.",
    "const-correctness is like a contract — read-only methods stay read-only.",
    "const correctness",
    "void setX(int v) { x = v; }\nvoid getX() const { return x; }",
    '#include <iostream>\nusing namespace std;\nclass Box { int x = 0; public: void setX(int v) { x = v; } int getX() const { return x; } };\nint main() {\n    const Box b;\n    // b.setX(5);  // error\n    cout << b.getX() << "\\n";\n    return 0;\n}',
    "Calling non-const method on const object", "Only const methods callable on const objects.",
    "Box with setX and const getX, call getX on const Box.",
    '#include <iostream>\nusing namespace std;\nclass Box { int x = 0; public: void setX(int v) { x = v; } int getX() { /* TODO */ } };\nint main() {\n    const Box b;\n    cout << b.getX() << "\\n";\n    return 0;\n}',
    'int getX() const { return x; }\ncout << b.getX() << "\\n";',
    "0",
    {"question": "const method calls?", "options": ["only const methods", "any method", "no methods", "static only"], "correct": 0,
     "explanation": "const methods can only call other const methods."},
    ["const-correctness", "const methods callable on const objects", "enforces read-only"],
    "C++ fundamentals complete."))

CPP.append(mk("cpp-l15-01",
    "std::shared_ptr from <memory> allows shared ownership. Multiple shared_ptrs can own the same "
    "resource; it's freed when the last one is destroyed. Use make_shared<T>().",
    "shared_ptr is like a shared ownership club — resource freed when the last member leaves.",
    "std::shared_ptr",
    "auto p = make_shared<int>(42);\nauto q = p;  // shared\ncout << *p << *q;",
    '#include <iostream>\n#include <memory>\nusing namespace std;\nint main() {\n    auto p = make_shared<int>(42);\n    auto q = p;\n    cout << *p << " " << *q << "\\n";\n    return 0;\n}',
    "Circular references cause leaks", "Use weak_ptr to break cycles.",
    "make_shared<int>(42), share with q, print both.",
    '#include <iostream>\n#include <memory>\nusing namespace std;\nint main() {\n    auto p = make_shared<int>(42);\n    // TODO auto q = p;\n    // TODO cout << *p << *q\n    return 0;\n}',
    'auto q = p;\ncout << *p << " " << *q << "\\n";',
    "42 42",
    {"question": "shared_ptr frees resource when?", "options": ["last owner destroyed", "immediately", "never", "manually"], "correct": 0,
     "explanation": "Reference counting — freed at last owner."},
    ["shared ownership", "make_shared<T>()", "use weak_ptr for cycles"],
    "Learn weak_ptr next."))

CPP.append(mk("cpp-l15-02",
    "std::weak_ptr observes a shared_ptr without owning. Breaks reference cycles. Use lock() to get "
    "a shared_ptr temporarily.",
    "weak_ptr is like a guest pass — can visit but doesn't own the house.",
    "std::weak_ptr",
    "weak_ptr<int> w = p;\nif (auto s = w.lock()) cout << *s;",
    '#include <iostream>\n#include <memory>\nusing namespace std;\nint main() {\n    auto p = make_shared<int>(42);\n    weak_ptr<int> w = p;\n    if (auto s = w.lock()) cout << *s << "\\n";\n    return 0;\n}',
    "Calling lock on expired weak_ptr", "lock() returns empty shared_ptr if expired.",
    "weak_ptr<int> w = p, lock and print.",
    '#include <iostream>\n#include <memory>\nusing namespace std;\nint main() {\n    auto p = make_shared<int>(42);\n    weak_ptr<int> w = p;\n    // TODO if (auto s = w.lock()) cout\n    return 0;\n}',
    'if (auto s = w.lock()) cout << *s << "\\n";',
    "42",
    {"question": "weak_ptr lock returns?", "options": ["shared_ptr", "raw pointer", "bool", "int"], "correct": 0,
     "explanation": "lock() returns a shared_ptr (empty if expired)."},
    ["weak_ptr observes, doesn't own", "lock() to access", "breaks cycles"],
    "Learn constexpr next."))

CPP.append(mk("cpp-l15-03",
    "constexpr evaluates at compile time. constexpr int x = 42; constexpr functions run at compile "
    "time when given constant arguments.",
    "constexpr is like pre-baking a cake before the party — done ahead of time.",
    "constexpr",
    "constexpr int sq(int x) { return x*x; }\nconstexpr int r = sq(5);  // 25, compile time",
    '#include <iostream>\nusing namespace std;\nconstexpr int sq(int x) { return x * x; }\nint main() {\n    constexpr int r = sq(5);\n    cout << r << "\\n";\n    return 0;\n}',
    "Using non-constexpr function in constexpr", "constexpr function body must be limited (C++14 relaxed).",
    "constexpr sq(int), constexpr int r = sq(5), print.",
    '#include <iostream>\nusing namespace std;\nconstexpr int sq(int x) { /* TODO */ }\nint main() {\n    constexpr int r = sq(5);\n    cout << r << "\\n";\n    return 0;\n}',
    'return x * x;\ncout << r << "\\n";',
    "25",
    {"question": "constexpr evaluates at?", "options": ["compile time", "runtime", "load time", "never"], "correct": 0,
     "explanation": "constexpr is evaluated at compile time."},
    ["compile-time evaluation", "constexpr functions", "no runtime cost"],
    "Learn auto next."))

CPP.append(mk("cpp-l15-04",
    "auto deduces the type from the initializer: auto x = 42; (int), auto s = \"hi\"; (const char*). "
    "Reduces verbosity with complex types.",
    "auto is like a type detective — figures out the type from the value.",
    "auto type deduction",
    "auto x = 42;\nauto v = vector<int>{1,2,3};",
    '#include <iostream>\n#include <vector>\nusing namespace std;\nint main() {\n    auto x = 42;\n    auto v = vector<int>{1, 2, 3};\n    cout << x << " " << v.size() << "\\n";\n    return 0;\n}',
    "auto requires initializer", "Always initialize auto variables.",
    "auto x = 42, auto v = vector, print.",
    '#include <iostream>\n#include <vector>\nusing namespace std;\nint main() {\n    auto x = 42;\n    auto v = vector<int>{1, 2, 3};\n    // TODO cout\n    return 0;\n}',
    'cout << x << " " << v.size() << "\\n";',
    "42 3",
    {"question": "auto needs?", "options": ["initializer", "type name", "pointer", "reference"], "correct": 0,
     "explanation": "auto deduces type from initializer (required)."},
    ["auto deduces from initializer", "must initialize", "less verbose"],
    "Learn range-based for next."))

CPP.append(mk("cpp-l15-05",
    "Range-based for loops iterate over containers: for (auto x : v) { ... }. Cleaner than index loops.",
    "Range-based for is like walking through a list item by item.",
    "Range-based for",
    "for (int x : v) cout << x << \" \";",
    '#include <iostream>\n#include <vector>\nusing namespace std;\nint main() {\n    vector<int> v = {1, 2, 3};\n    for (int x : v) cout << x << " ";\n    cout << "\\n";\n    return 0;\n}',
    "Modifying elements needs reference", "Use auto& x to modify elements.",
    "vector {1,2,3}, range-for print.",
    '#include <iostream>\n#include <vector>\nusing namespace std;\nint main() {\n    vector<int> v = {1, 2, 3};\n    // TODO for loop\n    return 0;\n}',
    'for (int x : v) cout << x << " ";\ncout << "\\n";',
    "1 2 3",
    {"question": "Range-based for syntax?", "options": ["for (x : v)", "for (auto x : v)", "for each", "forall"], "correct": 1,
     "explanation": "for (declaration : container)."},
    ["cleaner iteration", "use auto& to modify", "works on containers"],
    "Learn structured bindings next."))

CPP.append(mk("cpp-l15-06",
    "Structured bindings (C++17) unpack pairs/tuples: auto [a, b] = p; or auto [a, b] = mypair;",
    "Structured bindings are like unpacking a suitcase — each item to its own variable.",
    "Structured bindings",
    "auto [name, age] = make_pair(string(\"Ada\"), 30);",
    '#include <iostream>\n#include <utility>\n#include <string>\nusing namespace std;\nint main() {\n    auto p = make_pair(string(\"Ada\"), 30);\n    auto [name, age] = p;\n    cout << name << " " << age << "\\n";\n    return 0;\n}',
    "C++17 required", "Compile with -std=c++17.",
    "pair, structured binding auto [name, age], print.",
    '#include <iostream>\n#include <utility>\n#include <string>\nusing namespace std;\nint main() {\n    auto p = make_pair(string(\"Ada\"), 30);\n    // TODO auto [name, age] = p;\n    // TODO cout\n    return 0;\n}',
    'auto [name, age] = p;\ncout << name << " " << age << "\\n";',
    "Ada 30",
    {"question": "Structured bindings need?", "options": ["C++17", "C++11", "C99", "Java"], "correct": 0,
     "explanation": "Structured bindings are C++17."},
    ["unpack pair/tuple", "auto [a, b] = p", "C++17"],
    "Learn tuple next."))

CPP.append(mk("cpp-l15-07",
    "std::tuple from <tuple> holds fixed-size heterogeneous collection. make_tuple, get<0>, get<1>.",
    "tuple is like a labeled multi-slot box for mixed types.",
    "std::tuple",
    "tuple<int, string, double> t = make_tuple(1, \"hi\", 3.14);\ncout << get<0>(t);",
    '#include <iostream>\n#include <tuple>\n#include <string>\nusing namespace std;\nint main() {\n    auto t = make_tuple(1, string(\"hi\"), 3.14);\n    cout << get<0>(t) << " " << get<1>(t) << "\\n";\n    return 0;\n}',
    "get index out of range", "get<N> must be < tuple size.",
    "make_tuple(1, \"hi\", 3.14), print get<0> and get<1>.",
    '#include <iostream>\n#include <tuple>\n#include <string>\nusing namespace std;\nint main() {\n    auto t = make_tuple(1, string(\"hi\"), 3.14);\n    // TODO cout << get<0>(t) << get<1>(t)\n    return 0;\n}',
    'cout << get<0>(t) << " " << get<1>(t) << "\\n";',
    "1 hi",
    {"question": "tuple get index starts at?", "options": ["0", "1", "any", "last"], "correct": 0,
     "explanation": "get<0> is the first element."},
    ["tuple heterogeneous fixed-size", "get<N> to access", "make_tuple to create"],
    "Learn string_view next."))

CPP.append(mk("cpp-l15-08",
    "std::string_view from <string_view> is a non-owning view of a string. Read-only, no allocation.",
    "string_view is like a window into a string — no copy, just reference.",
    "std::string_view",
    "string_view sv = \"hello\";\ncout << sv.size();",
    '#include <iostream>\n#include <string_view>\nusing namespace std;\nint main() {\n    string_view sv = \"hello\";\n    cout << sv.size() << "\\n";\n    return 0;\n}',
    "string_view outliving its source", "Ensure the underlying string lives longer than the view.",
    "string_view sv = \"hello\", print size.",
    '#include <iostream>\n#include <string_view>\nusing namespace std;\nint main() {\n    string_view sv = \"hello\";\n    // TODO cout << sv.size()\n    return 0;\n}',
    'cout << sv.size() << "\\n";',
    "5",
    {"question": "string_view owns?", "options": ["nothing", "the string", "a copy", "memory"], "correct": 0,
     "explanation": "string_view is non-owning."},
    ["non-owning view", "no allocation", "watch lifetime"],
    "Learn filesystem next."))

CPP.append(mk("cpp-l16-01",
    "std::filesystem from <filesystem> (C++17) manipulates paths and files: current_path, exists, "
    "create_directory, iterate directory.",
    "filesystem is like a file manager API for your program.",
    "std::filesystem",
    "if (exists(\"data.txt\")) cout << \"found\\n\";",
    '#include <iostream>\n#include <filesystem>\nusing namespace std;\nint main() {\n    if (filesystem::exists(\"data.txt\")) cout << "found\\n";\n    return 0;\n}',
    "Forgetting <filesystem> or linker flag", "Include <filesystem>, may need -lstdc++fs.",
    "Check exists(\"data.txt\"), print found.",
    '#include <iostream>\n#include <filesystem>\nusing namespace std;\nint main() {\n    // TODO if (filesystem::exists(\"data.txt\"))\n    return 0;\n}',
    'if (filesystem::exists(\"data.txt\")) cout << "found\\n";',
    "(found or nothing)",
    {"question": "filesystem header?", "options": ["<filesystem>", "<fs>", "<file>", "<sys>"], "correct": 0,
     "explanation": "<filesystem> is the header."},
    ["path and file operations", "exists/create_directory", "C++17"],
    "Learn threading next."))

CPP.append(mk("cpp-l16-02",
    "std::thread from <thread> runs a function concurrently. t.join() waits for completion. "
    "Pass callable and args.",
    "A thread is like hiring an assistant to work alongside you.",
    "std::thread",
    "thread t([]{ cout << \"hi\\n\" });\nt.join();",
    '#include <iostream>\n#include <thread>\nusing namespace std;\nint main() {\n    thread t([]{ cout << "thread\\n"; });\n    t.join();\n    cout << "main\\n";\n    return 0;\n}',
    "Forgetting join or detach", "Join or detach every thread before it's destroyed.",
    "thread with lambda, join, print.",
    '#include <iostream>\n#include <thread>\nusing namespace std;\nint main() {\n    thread t([]{ /* TODO */ });\n    // TODO t.join();\n    return 0;\n}',
    'cout << "thread\\n";\nt.join();\ncout << "main\\n";',
    "thread\nmain",
    {"question": "Before thread destruction,?", "options": ["join or detach", "delete", "sleep", "nothing"], "correct": 0,
     "explanation": "Join or detach to avoid terminate()."},
    ["thread runs callable", "join/detach required", "Include <thread>"],
    "Learn mutex next."))

CPP.append(mk("cpp-l16-03",
    "std::mutex from <mutex> protects shared data. lock/unlock manually, or use lock_guard for RAII.",
    "mutex is like a bathroom key — only one person uses the resource at a time.",
    "std::mutex",
    "mutex m;\nm.lock();\n// critical section\nm.unlock();",
    '#include <iostream>\n#include <mutex>\nusing namespace std;\nmutex m;\nint main() {\n    m.lock();\n    cout << "locked\\n";\n    m.unlock();\n    return 0;\n}',
    "Forgetting to unlock", "Use lock_guard for automatic unlock.",
    "mutex m, lock, print, unlock.",
    '#include <iostream>\n#include <mutex>\nusing namespace std;\nmutex m;\nint main() {\n    // TODO m.lock(); cout; m.unlock();\n    return 0;\n}',
    'm.lock();\ncout << "locked\\n";\nm.unlock();',
    "locked",
    {"question": "mutex purpose?", "options": ["protect shared data", "sort data", "allocate memory", "print"], "correct": 0,
     "explanation": "mutex protects shared data from concurrent access."},
    ["protect shared data", "lock/unlock", "prefer lock_guard"],
    "Learn lock_guard next."))

CPP.append(mk("cpp-l16-04",
    "std::lock_guard from <mutex> locks in constructor, unlocks in destructor. RAII for mutexes.",
    "lock_guard is like an auto-locking door — locks on entry, unlocks on exit.",
    "std::lock_guard",
    "lock_guard<mutex> guard(m);",
    '#include <iostream>\n#include <mutex>\nusing namespace std;\nmutex m;\nint main() {\n    lock_guard<mutex> guard(m);\n    cout << "guarded\\n";\n    return 0;  // auto-unlock\n}',
    "Manually unlocking lock_guard", "Never manually unlock a lock_guard.",
    "lock_guard<mutex> guard(m), print guarded.",
    '#include <iostream>\n#include <mutex>\nusing namespace std;\nmutex m;\nint main() {\n    // TODO lock_guard<mutex> guard(m);\n    // TODO cout\n    return 0;\n}',
    'lock_guard<mutex> guard(m);\ncout << "guarded\\n";',
    "guarded",
    {"question": "lock_guard unlocks?", "options": ["in destructor", "manually", "never", "at return only"], "correct": 0,
     "explanation": "Destructor unlocks automatically."},
    ["RAII mutex", "auto unlock", "no manual unlock"],
    "Learn atomic next."))

CPP.append(mk("cpp-l16-05",
    "std::atomic from <atomic> provides lock-free thread-safe operations. atomic<int> with ++, load, store.",
    "atomic is like an indivisible operation — no intermediate state visible.",
    "std::atomic",
    "atomic<int> counter(0);\ncounter++;\ncout << counter.load();",
    '#include <iostream>\n#include <atomic>\nusing namespace std;\nint main() {\n    atomic<int> counter(0);\n    counter++;\n    cout << counter.load() << "\\n";\n    return 0;\n}',
    "Assuming atomic makes complex ops safe", "Only single operations are atomic; compounds need care.",
    "atomic<int> counter(0), counter++, print load.",
    '#include <iostream>\n#include <atomic>\nusing namespace std;\nint main() {\n    atomic<int> counter(0);\n    // TODO counter++; cout << counter.load()\n    return 0;\n}',
    'counter++;\ncout << counter.load() << "\\n";',
    "1",
    {"question": "atomic provides?", "options": ["lock-free thread safety", "sorting", "memory alloc", "IO"], "correct": 0,
     "explanation": "atomic gives lock-free thread-safe access."},
    ["lock-free thread-safe", "single ops atomic", "Include <atomic>"],
    "C++ fundamentals complete."))

CPP.append(mk("cpp-l16-06",
    "constexpr if (C++17) compiles only the taken branch. if constexpr (cond) { ... } else { ... }. "
    "Great for templates.",
    "constexpr if is like choosing a path at compile time — unused branch is discarded.",
    "constexpr if",
    "if constexpr (std::is_integral_v<T>) { return x + 1; }",
    '#include <iostream>\n#include <type_traits>\nusing namespace std;\ntemplate <typename T> T f(T x) {\n    if constexpr (is_integral_v<T>) return x + 1;\n    else return x;\n}\nint main() {\n    cout << f(5) << "\\n";\n    return 0;\n}',
    "Using runtime values in constexpr if", "Condition must be compile-time constant.",
    "template f with constexpr if, print f(5).",
    '#include <iostream>\n#include <type_traits>\nusing namespace std;\ntemplate <typename T> T f(T x) {\n    // TODO if constexpr\n    return x;\n}\nint main() {\n    cout << f(5) << "\\n";\n    return 0;\n}',
    'if constexpr (is_integral_v<T>) return x + 1;\nelse return x;\ncout << f(5) << "\\n";',
    "6",
    {"question": "constexpr if condition?", "options": ["compile-time", "runtime", "random", "always true"], "correct": 0,
     "explanation": "constexpr if condition evaluated at compile time."},
    ["compile-time branch selection", "unused branch discarded", "C++17"],
    "Learn fold expressions next."))

CPP.append(mk("cpp-l16-07",
    "Fold expressions (C++17) reduce parameter packs: (args + ...) sums all arguments.",
    "Fold expressions are like folding a paper strip — combine all into one.",
    "Fold expressions",
    "template <typename... Args> auto sum(Args... args) { return (args + ...); }",
    '#include <iostream>\nusing namespace std;\ntemplate <typename... Args> auto sum(Args... args) { return (args + ...); }\nint main() {\n    cout << sum(1, 2, 3, 4) << "\\n";\n    return 0;\n}',
    "Empty pack with some folds", "Use (args + ...) with default for empty.",
    "sum(1,2,3,4) with fold, print.",
    '#include <iostream>\nusing namespace std;\ntemplate <typename... Args> auto sum(Args... args) { /* TODO */ }\nint main() {\n    cout << sum(1, 2, 3, 4) << "\\n";\n    return 0;\n}',
    'return (args + ...);\ncout << sum(1, 2, 3, 4) << "\\n";',
    "10",
    {"question": "Fold expression combines?", "options": ["parameter pack", "single value", "array", "loop"], "correct": 0,
     "explanation": "Folds reduce a parameter pack with an operator."},
    ["reduce parameter pack", "(args + ...)", "C++17"],
    "Learn standard algorithms next."))

CPP.append(mk("cpp-l16-08",
    "The C++ standard library provides <numeric> for accumulate, <iterator> for begin/end. "
    "accumulate(v.begin(), v.end(), 0) sums a vector.",
    "Standard algorithms are like ready-made building blocks.",
    "Standard algorithms",
    "accumulate(v.begin(), v.end(), 0);",
    '#include <iostream>\n#include <vector>\n#include <numeric>\nusing namespace std;\nint main() {\n    vector<int> v = {1, 2, 3, 4};\n    cout << accumulate(v.begin(), v.end(), 0) << "\\n";\n    return 0;\n}',
    "Wrong initial value type", "Initial value type determines result type.",
    "accumulate {1,2,3,4}, print sum.",
    '#include <iostream>\n#include <vector>\n#include <numeric>\nusing namespace std;\nint main() {\n    vector<int> v = {1, 2, 3, 4};\n    // TODO cout << accumulate\n    return 0;\n}',
    'cout << accumulate(v.begin(), v.end(), 0) << "\\n";',
    "10",
    {"question": "accumulate header?", "options": ["<numeric>", "<math>", "<sum>", "<total>"], "correct": 0,
     "explanation": "<numeric> provides accumulate."},
    ["accumulate sums range", "Include <numeric>", "initial value sets type"],
    "C++ fundamentals complete."))

CPP.append(mk("cpp-l16-09",
    "std::find from <algorithm> searches for a value: find(v.begin(), v.end(), val). Returns end() if not found.",
    "find is like searching a list item by item.",
    "std::find",
    "auto it = find(v.begin(), v.end(), 3);",
    '#include <iostream>\n#include <vector>\n#include <algorithm>\nusing namespace std;\nint main() {\n    vector<int> v = {1, 2, 3, 4};\n    auto it = find(v.begin(), v.end(), 3);\n    cout << (it != v.end() ? *it : -1) << "\\n";\n    return 0;\n}',
    "Dereferencing end() iterator", "Check it != v.end() before dereferencing.",
    "find 3 in {1,2,3,4}, print it or -1.",
    '#include <iostream>\n#include <vector>\n#include <algorithm>\nusing namespace std;\nint main() {\n    vector<int> v = {1, 2, 3, 4};\n    // TODO auto it = find(...)\n    // TODO cout\n    return 0;\n}',
    'auto it = find(v.begin(), v.end(), 3);\ncout << (it != v.end() ? *it : -1) << "\\n";',
    "3",
    {"question": "find returns end() when?", "options": ["not found", "found", "always", "never"], "correct": 0,
     "explanation": "end() means not found."},
    ["find searches range", "check end()", "Include <algorithm>"],
    "Learn transform next."))

CPP.append(mk("cpp-l16-10",
    "std::transform from <algorithm> applies an operation to each element: transform(in.begin(), in.end(), out.begin(), op).",
    "transform is like applying a filter to every item.",
    "std::transform",
    "transform(v.begin(), v.end(), v.begin(), [](int x){ return x*2; });",
    '#include <iostream>\n#include <vector>\n#include <algorithm>\nusing namespace std;\nint main() {\n    vector<int> v = {1, 2, 3};\n    transform(v.begin(), v.end(), v.begin(), [](int x){ return x * 2; });\n    for (int x : v) cout << x << " ";\n    return 0;\n}',
    "Output range too small", "Ensure output range fits results.",
    "transform double each element, print.",
    '#include <iostream>\n#include <vector>\n#include <algorithm>\nusing namespace std;\nint main() {\n    vector<int> v = {1, 2, 3};\n    // TODO transform\n    // TODO print\n    return 0;\n}',
    'transform(v.begin(), v.end(), v.begin(), [](int x){ return x * 2; });\nfor (int x : v) cout << x << " ";',
    "2 4 6",
    {"question": "transform applies?", "options": ["operation to each element", "sorts", "finds min", "counts"], "correct": 0,
     "explanation": "transform applies an operation to each element."},
    ["transform applies operation", "output range sized", "Include <algorithm>"],
    "Learn unordered_map next."))

CPP.append(mk("cpp-l16-11",
    "std::unordered_map from <unordered_map> is a hash map — average O(1) insert/lookup, unordered.",
    "unordered_map is like a hash table — fast lookups by key.",
    "std::unordered_map",
    "unordered_map<string, int> m;\nm[\"a\"] = 1;\ncout << m[\"a\"];",
    '#include <iostream>\n#include <unordered_map>\n#include <string>\nusing namespace std;\nint main() {\n    unordered_map<string, int> m;\n    m["a"] = 1;\n    m["b"] = 2;\n    cout << m["a"] << "\\n";\n    return 0;\n}',
    "Hash collisions degrade performance", "Use good hash or switch to map for ordering.",
    "unordered_map a=1, b=2, print m[\"a\"].",
    '#include <iostream>\n#include <unordered_map>\n#include <string>\nusing namespace std;\nint main() {\n    unordered_map<string, int> m;\n    // TODO m["a"]=1; m["b"]=2;\n    // TODO cout\n    return 0;\n}',
    'm["a"] = 1; m["b"] = 2;\ncout << m["a"] << "\\n";',
    "1",
    {"question": "unordered_map average lookup?", "options": ["O(1)", "O(n)", "O(log n)", "O(n²)"], "correct": 0,
     "explanation": "Average O(1) for unordered_map."},
    ["hash map average O(1)", "no ordering", "Include <unordered_map>"],
    "Learn unordered_set next."))

CPP.append(mk("cpp-l16-12",
    "std::unordered_set from <unordered_set> stores unique elements with O(1) average insert/lookup.",
    "unordered_set is like a hash set — unique items, fast checks.",
    "std::unordered_set",
    "unordered_set<int> s;\ns.insert(5);\ns.insert(5);\ncout << s.size();  // 1",
    '#include <iostream>\n#include <unordered_set>\nusing namespace std;\nint main() {\n    unordered_set<int> s;\n    s.insert(5);\n    s.insert(5);\n    s.insert(3);\n    cout << s.size() << "\\n";\n    return 0;\n}',
    "Assuming duplicates allowed", "set/unordered_set store unique elements.",
    "unordered_set insert 5,5,3, print size.",
    '#include <iostream>\n#include <unordered_set>\nusing namespace std;\nint main() {\n    unordered_set<int> s;\n    // TODO insert 5, 5, 3\n    // TODO cout << s.size()\n    return 0;\n}',
    's.insert(5); s.insert(5); s.insert(3);\ncout << s.size() << "\\n";',
    "2",
    {"question": "unordered_set unique?", "options": ["yes", "no", "only ints", "always sorted"], "correct": 0,
     "explanation": "unordered_set stores unique elements."},
    ["unique elements", "average O(1)", "Include <unordered_set>"],
    "Learn deque next."))

CPP.append(mk("cpp-l16-13",
    "std::deque from <deque> is double-ended queue — push/pop both ends. push_front, push_back, pop_front, pop_back.",
    "deque is like a line where you can join or leave from either end.",
    "std::deque",
    "deque<int> d;\nd.push_back(1);\nd.push_front(0);\ncout << d.front();",
    '#include <iostream>\n#include <deque>\nusing namespace std;\nint main() {\n    deque<int> d;\n    d.push_back(1);\n    d.push_front(0);\n    cout << d.front() << "\\n";\n    return 0;\n}',
    "Accessing empty deque", "Check empty() before front/back.",
    "deque push_back 1, push_front 0, print front.",
    '#include <iostream>\n#include <deque>\nusing namespace std;\nint main() {\n    deque<int> d;\n    d.push_back(1);\n    d.push_front(0);\n    // TODO cout << d.front()\n    return 0;\n}',
    'cout << d.front() << "\\n";',
    "0",
    {"question": "deque allows?", "options": ["push both ends", "only back", "only front", "middle only"], "correct": 0,
     "explanation": "deque supports push/pop both ends."},
    ["double-ended queue", "push_front/push_back", "check empty()"],
    "Learn list next."))

CPP.append(mk("cpp-l16-14",
    "std::list from <list> is doubly-linked list — O(1) insert/erase anywhere, O(n) access. "
    "push_back, push_front, insert, erase.",
    "list is like a train — easy to add/remove cars anywhere, slow to jump to a car.",
    "std::list",
    "list<int> l;\nl.push_back(2);\nl.push_front(1);\nl.push_back(3);",
    '#include <iostream>\n#include <list>\nusing namespace std;\nint main() {\n    list<int> l;\n    l.push_back(2);\n    l.push_front(1);\n    l.push_back(3);\n    for (int x : l) cout << x << " ";\n    return 0;\n}',
    "Random access not supported", "list has no operator[]; use iterators.",
    "list push_front 1, push_back 2, push_back 3, print.",
    '#include <iostream>\n#include <list>\nusing namespace std;\nint main() {\n    list<int> l;\n    // TODO push_front 1, push_back 2, push_back 3\n    // TODO print\n    return 0;\n}',
    'l.push_front(1); l.push_back(2); l.push_back(3);\nfor (int x : l) cout << x << " ";',
    "1 2 3",
    {"question": "list random access?", "options": ["no", "yes", "only front", "only back"], "correct": 0,
     "explanation": "list has no random access (no operator[])."},
    ["doubly-linked list", "O(1) insert/erase", "no operator[]"],
    "Learn priority_queue next."))

CPP.append(mk("cpp-l16-15",
    "std::priority_queue from <queue> always pops the largest element. push, pop, top, empty.",
    "priority_queue is like a triage — most urgent always served first.",
    "std::priority_queue",
    "priority_queue<int> pq;\npq.push(5);\npq.push(10);\ncout << pq.top();  // 10",
    '#include <iostream>\n#include <queue>\nusing namespace std;\nint main() {\n    priority_queue<int> pq;\n    pq.push(5);\n    pq.push(10);\n    cout << pq.top() << "\\n";\n    return 0;\n}',
    "priority_queue pops smallest by default", "It pops largest by default (max-heap).",
    "push 5, push 10, print top.",
    '#include <iostream>\n#include <queue>\nusing namespace std;\nint main() {\n    priority_queue<int> pq;\n    pq.push(5);\n    pq.push(10);\n    // TODO cout << pq.top()\n    return 0;\n}',
    'cout << pq.top() << "\\n";',
    "10",
    {"question": "priority_queue top returns?", "options": ["largest", "smallest", "first inserted", "last"], "correct": 0,
     "explanation": "Default max-heap pops largest."},
    ["max-heap by default", "top/pop/push", "Include <queue>"],
    "Learn bitset next."))

CPP.append(mk("cpp-l16-16",
    "std::bitset from <bitset> is a fixed-size sequence of bits. bitset<8> b; b.set(3); b.test(3).",
    "bitset is like a row of switches you flip individually.",
    "std::bitset",
    "bitset<8> b;\nb.set(3);\ncout << b.test(3);  // 1",
    '#include <iostream>\n#include <bitset>\nusing namespace std;\nint main() {\n    bitset<8> b;\n    b.set(3);\n    cout << b.test(3) << "\\n";\n    return 0;\n}',
    "test index out of range", "Index must be < bitset size.",
    "bitset<8>, set(3), print test(3).",
    '#include <iostream>\n#include <bitset>\nusing namespace std;\nint main() {\n    bitset<8> b;\n    // TODO b.set(3); cout << b.test(3)\n    return 0;\n}',
    'b.set(3);\ncout << b.test(3) << "\\n";',
    "1",
    {"question": "bitset size?", "options": ["fixed at compile time", "runtime", "dynamic", "unlimited"], "correct": 0,
     "explanation": "bitset size is fixed at compile time."},
    ["fixed-size bits", "set/test/flip", "Include <bitset>"],
    "Learn fstream next."))

CPP.append(mk("cpp-l16-17",
    "std::fstream from <fstream> reads/writes files: ofstream (write), ifstream (read), fstream (both).",
    "fstream is like a file handle for reading and writing.",
    "std::fstream",
    "ofstream out(\"data.txt\");\nout << \"hello\\n\";\nout.close();",
    '#include <iostream>\n#include <fstream>\nusing namespace std;\nint main() {\n    ofstream out(\"data.txt\");\n    out << "hello\\n";\n    out.close();\n    return 0;\n}',
    "Not checking if file opened", "Check out.is_open() or use constructor bool.",
    "ofstream write \"hello\" to data.txt.",
    '#include <iostream>\n#include <fstream>\nusing namespace std;\nint main() {\n    ofstream out(\"data.txt\");\n    // TODO out << "hello\\n"; out.close();\n    return 0;\n}',
    'out << "hello\\n";\nout.close();',
    "(writes hello)",
    {"question": "ofstream is for?", "options": ["writing", "reading", "both", "deleting"], "correct": 0,
     "explanation": "ofstream = output file stream (write)."},
    ["ofstream write, ifstream read", "check is_open()", "Include <fstream>"],
    "Learn exception hierarchy next."))

CPP.append(mk("cpp-l16-18",
    "C++ exception hierarchy: std::exception base, derived: std::runtime_error, std::logic_error, "
    "std::out_of_range, std::invalid_argument. Throw these instead of raw ints.",
    "Exception types are like error categories — pick the right one.",
    "Exception types",
    "throw std::out_of_range(\"index bad\");",
    '#include <iostream>\n#include <stdexcept>\nusing namespace std;\nint main() {\n    try { throw out_of_range(\"bad index\"); }\n    catch (const exception& e) { cout << e.what() << "\\n"; }\n    return 0;\n}',
    "Throwing raw types", "Throw std::exception derivatives, catch by const ref.",
    "throw out_of_range, catch const exception&, print what().",
    '#include <iostream>\n#include <stdexcept>\nusing namespace std;\nint main() {\n    try { /* TODO throw out_of_range(\"bad index\"); */ }\n    catch (const exception& e) { cout << e.what() << "\\n"; }\n    return 0;\n}',
    'throw out_of_range("bad index");\ncout << e.what() << "\\n";',
    "bad index",
    {"question": "Catch exception by?", "options": ["const reference", "value", "pointer", "nothing"], "correct": 0,
     "explanation": "Catch by const reference to avoid slicing."},
    ["std::exception hierarchy", "catch const exception&", "e.what() message"],
    "Learn RTTI next."))

CPP.append(mk("cpp-l16-19",
    "typeid from <typeid> returns type information at runtime. typeid(x).name() gives type name. "
    "Requires polymorphic types for dynamic info.",
    "typeid is like asking \"what type are you?\" at runtime.",
    "typeid",
    "cout << typeid(42).name();",
    '#include <iostream>\n#include <typeid>\nusing namespace std;\nint main() {\n    cout << typeid(42).name() << "\\n";\n    return 0;\n}',
    "typeid on non-polymorphic gives static type", "Use polymorphic base for dynamic type.",
    "typeid(42).name() print.",
    '#include <iostream>\n#include <typeinfo>\nusing namespace std;\nint main() {\n    // TODO cout << typeid(42).name()\n    return 0;\n}',
    'cout << typeid(42).name() << "\\n";',
    "(compiler type name)",
    {"question": "typeid header?", "options": ["<typeinfo>", "<typeid>", "<rtti>", "<type>"], "correct": 0,
     "explanation": "<typeinfo> provides typeid."},
    ["runtime type info", "typeid(x).name()", "Include <typeinfo>"],
    "Learn type traits next."))

CPP.append(mk("cpp-l16-20",
    "std::is_integral_v<T> from <type_traits> is a compile-time type trait. "
    "is_integral_v<int> is true, is_integral_v<double> is false.",
    "type traits are like asking questions about types at compile time.",
    "Type traits",
    "static_assert(is_integral_v<int>);",
    '#include <iostream>\n#include <type_traits>\nusing namespace std;\nint main() {\n    static_assert(is_integral_v<int>);\n    cout << is_integral_v<double> << "\\n";\n    return 0;\n}',
    "Using type traits at runtime", "They are compile-time only.",
    "static_assert is_integral_v<int>, print is_integral_v<double>.",
    '#include <iostream>\n#include <type_traits>\nusing namespace std;\nint main() {\n    // TODO static_assert\n    // TODO cout << is_integral_v<double>\n    return 0;\n}',
    'static_assert(is_integral_v<int>);\ncout << is_integral_v<double> << "\\n";',
    "0",
    {"question": "type traits are?", "options": ["compile-time", "runtime", "both", "never"], "correct": 0,
     "explanation": "Type traits are evaluated at compile time."},
    ["compile-time type queries", "static_assert", "Include <type_traits>"],
    "C++ fundamentals complete."))

CPP.append(mk("cpp-l16-21",
    "std::variant from <variant> holds one of several types. variant<int, string> v; v = 5; v = \"hi\"; "
    "std::get<int>(v) accesses.",
    "variant is like a box holding one of several types at a time.",
    "std::variant",
    "variant<int, string> v;\nv = 42;\ncout << get<int>(v);",
    '#include <iostream>\n#include <variant>\n#include <string>\nusing namespace std;\nint main() {\n    variant<int, string> v;\n    v = 42;\n    cout << get<int>(v) << "\\n";\n    return 0;\n}',
    "std::get wrong type throws", "get<T> throws bad_variant_access if wrong type.",
    "variant<int,string>, set 42, print get<int>.",
    '#include <iostream>\n#include <variant>\n#include <string>\nusing namespace std;\nint main() {\n    variant<int, string> v;\n    // TODO v = 42; cout << get<int>(v)\n    return 0;\n}',
    'v = 42;\ncout << get<int>(v) << "\\n";',
    "42",
    {"question": "variant holds?", "options": ["one of several types", "all types at once", "only int", "only string"], "correct": 0,
     "explanation": "variant holds one alternative at a time."},
    ["one of several types", "get<T> access", "Include <variant>"],
    "Learn optional (covered) next."))

CPP.append(mk("cpp-l16-22",
    "std::span from <span> (C++20) is a non-owning view of a contiguous sequence. "
    "span<int> s(arr, n); no allocation.",
    "span is like a window over an array — no copy, just reference.",
    "std::span",
    "span<int> s(arr, 3);\ncout << s[1];",
    '#include <iostream>\n#include <span>\nusing namespace std;\nint main() {\n    int arr[3] = {1, 2, 3};\n    span<int> s(arr, 3);\n    cout << s[1] << "\\n";\n    return 0;\n}',
    "span outliving its data", "Ensure underlying data outlives the span.",
    "span<int> s(arr, 3), print s[1].",
    '#include <iostream>\n#include <span>\nusing namespace std;\nint main() {\n    int arr[3] = {1, 2, 3};\n    // TODO span<int> s(arr, 3); cout << s[1]\n    return 0;\n}',
    'span<int> s(arr, 3);\ncout << s[1] << "\\n";',
    "2",
    {"question": "span is?", "options": ["non-owning view", "owner", "container", "iterator"], "correct": 0,
     "explanation": "span is a non-owning view."},
    ["non-owning contiguous view", "C++20", "no allocation"],
    "C++ fundamentals complete."))

CPP.append(mk("cpp-l16-23",
    "std::format from <format> (C++20) is type-safe formatting: format(\"{} {}\", name, age).",
    "format is like printf but type-safe and extensible.",
    "std::format",
    "cout << format(\"Hello {}\", \"Ada\");",
    '#include <iostream>\n#include <format>\n#include <string>\nusing namespace std;\nint main() {\n    cout << format(\"Hello {}\", \"Ada\") << "\\n";\n    return 0;\n}',
    "format args mismatch placeholders", "Ensure placeholders match argument count/types.",
    "format(\"Hello {}\", \"Ada\"), print.",
    '#include <iostream>\n#include <format>\n#include <string>\nusing namespace std;\nint main() {\n    // TODO cout << format(\"Hello {}\", \"Ada\")\n    return 0;\n}',
    'cout << format(\"Hello {}\", \"Ada\") << "\\n";',
    "Hello Ada",
    {"question": "format header?", "options": ["<format>", "<fmt>", "<string>", "<io>"], "correct": 0,
     "explanation": "<format> provides std::format."},
    ["type-safe formatting", "C++20", "{} placeholders"],
    "C++ fundamentals complete."))

CPP.append(mk("cpp-l16-24",
    "std::jthread from <thread> (C++20) automatically joins on destruction. No need to call join() manually.",
    "jthread is like a thread with an auto-cleanup clause.",
    "std::jthread",
    "jthread t([]{ cout << \"hi\\n\" });  // auto-joins",
    '#include <iostream>\n#include <thread>\nusing namespace std;\nint main() {\n    jthread t([]{ cout << "thread\\n"; });\n    cout << "main\\n";\n    return 0;  // t auto-joins\n}',
    "Forgetting <thread> header", "Include <thread> for jthread.",
    "jthread with lambda, auto-join, print.",
    '#include <iostream>\n#include <thread>\nusing namespace std;\nint main() {\n    // TODO jthread t(...)\n    // TODO cout << main\n    return 0;\n}',
    'jthread t([]{ cout << "thread\\n"; });\ncout << "main\\n";',
    "thread\nmain",
    {"question": "jthread auto?", "options": ["joins on destruction", "detaches", "leaks", "nothing"], "correct": 0,
     "explanation": "jthread joins in destructor."},
    ["auto-joins on destruction", "C++20", "Include <thread>"],
    "C++ fundamentals complete."))

CPP.append(mk("cpp-l16-25",
    "std::stop_token with jthread enables cooperative cancellation. request_stop() and stop_token.",
    "stop_token is like a cancel button for a thread.",
    "std::stop_token",
    "jthread t([](stop_token st){ while (!st.stop_requested()) {} });\nt.request_stop();",
    '#include <iostream>\n#include <thread>\nusing namespace std;\nint main() {\n    jthread t([](stop_token st) {\n        while (!st.stop_requested()) {}\n    });\n    t.request_stop();\n    return 0;\n}',
    "Ignoring stop_requested", "Check stop_token in loop for clean exit.",
    "jthread with stop_token, request_stop.",
    '#include <iostream>\n#include <thread>\nusing namespace std;\nint main() {\n    // TODO jthread t([](stop_token st){});\n    // TODO t.request_stop()\n    return 0;\n}',
    'jthread t([](stop_token st) {\n        while (!st.stop_requested()) {}\n    });\n    t.request_stop();',
    "(clean exit)",
    {"question": "request_stop does?", "options": ["requests cancellation", "starts thread", "deletes thread", "sleeps"], "correct": 0,
     "explanation": "request_stop() signals the thread to stop."},
    ["cooperative cancellation", "stop_token check", "C++20 jthread"],
    "C++ complete."))

print(f"Defined {len(CPP)} C++ lessons")

def write_lessons(filename, var, lessons):
    rendered = "\n".join(render_lesson(l) for l in lessons)
    content = (HEADER.replace("{var}", var) + rendered + FOOTER)
    path = os.path.join(BACKEND_DATA, filename)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    import ast
    ast.parse(content)
    return len(lessons)

CPP.append(mk("cpp-l17-01",
    "std::array from <array> is a fixed-size stack array: array<int, 5> a = {1,2,3,4,5}; "
    "a.size(), a[i], a.at(i).",
    "array is like a fixed box — size known at compile time.",
    "std::array",
    "array<int, 5> a = {1,2,3,4,5};\ncout << a.size();  // 5",
    '#include <iostream>\n#include <array>\nusing namespace std;\nint main() {\n    array<int, 5> a = {1, 2, 3, 4, 5};\n    cout << a.size() << "\\n";\n    return 0;\n}',
    "array size is fixed", "Cannot grow array after creation.",
    "array<int,5> {1,2,3,4,5}, print size.",
    '#include <iostream>\n#include <array>\nusing namespace std;\nint main() {\n    array<int, 5> a = {1, 2, 3, 4, 5};\n    // TODO cout << a.size()\n    return 0;\n}',
    'cout << a.size() << "\\n";',
    "5",
    {"question": "array size?", "options": ["fixed", "dynamic", "growable", "unlimited"], "correct": 0,
     "explanation": "std::array size is fixed at compile time."},
    ["fixed-size stack array", "a.size()", "Include <array>"],
    "Learn forward_list next."))

CPP.append(mk("cpp-l17-02",
    "std::forward_list from <forward_list> is a singly-linked list — only forward iteration, "
    "O(1) insert_front. push_front, insert_after, erase_after.",
    "forward_list is like a train with one-way connections.",
    "std::forward_list",
    "forward_list<int> fl;\nfl.push_front(1);\nfl.push_front(0);",
    '#include <iostream>\n#include <forward_list>\nusing namespace std;\nint main() {\n    forward_list<int> fl;\n    fl.push_front(1);\n    fl.push_front(0);\n    for (int x : fl) cout << x << " ";\n    return 0;\n}',
    "No back() or push_back", "forward_list only supports front operations.",
    "forward_list push_front 1, push_front 0, print.",
    '#include <iostream>\n#include <forward_list>\nusing namespace std;\nint main() {\n    forward_list<int> fl;\n    // TODO push_front 1, push_front 0\n    // TODO print\n    return 0;\n}',
    'fl.push_front(1); fl.push_front(0);\nfor (int x : fl) cout << x << " ";',
    "0 1",
    {"question": "forward_list direction?", "options": ["forward only", "both directions", "random", "none"], "correct": 0,
     "explanation": "forward_list is singly-linked (forward only)."},
    ["singly-linked list", "push_front O(1)", "no push_back"],
    "Learn copy algorithm next."))

CPP.append(mk("cpp-l17-03",
    "std::copy from <algorithm> copies a range: copy(src.begin(), src.end(), dest.begin()). "
    "Destination must have space.",
    "copy is like photocopying a range into another.",
    "std::copy",
    "copy(v.begin(), v.end(), d.begin());",
    '#include <iostream>\n#include <vector>\n#include <algorithm>\nusing namespace std;\nint main() {\n    vector<int> v = {1, 2, 3};\n    vector<int> d(3);\n    copy(v.begin(), v.end(), d.begin());\n    for (int x : d) cout << x << " ";\n    return 0;\n}',
    "Destination too small", "Ensure dest has enough space.",
    "copy v to d, print d.",
    '#include <iostream>\n#include <vector>\n#include <algorithm>\nusing namespace std;\nint main() {\n    vector<int> v = {1, 2, 3};\n    vector<int> d(3);\n    // TODO copy\n    // TODO print\n    return 0;\n}',
    'copy(v.begin(), v.end(), d.begin());\nfor (int x : d) cout << x << " ";',
    "1 2 3",
    {"question": "copy needs?", "options": ["dest with space", "sorted src", "unique src", "empty dest"], "correct": 0,
     "explanation": "Destination must accommodate copied elements."},
    ["copy range to dest", "dest sized correctly", "Include <algorithm>"],
    "Learn copy_if next."))

CPP.append(mk("cpp-l17-04",
    "std::copy_if from <algorithm> copies elements matching a predicate: "
    "copy_if(v.begin(), v.end(), d.begin(), pred).",
    "copy_if is like copying only the items that pass a test.",
    "std::copy_if",
    "copy_if(v.begin(), v.end(), d.begin(), [](int x){ return x % 2 == 0; });",
    '#include <iostream>\n#include <vector>\n#include <algorithm>\nusing namespace std;\nint main() {\n    vector<int> v = {1, 2, 3, 4};\n    vector<int> d;\n    copy_if(v.begin(), v.end(), back_inserter(d), [](int x){ return x % 2 == 0; });\n    for (int x : d) cout << x << " ";\n    return 0;\n}',
    "Using back_inserter needed for growable dest", "Use back_inserter(d) when dest grows.",
    "copy_if even numbers from {1,2,3,4} to d, print.",
    '#include <iostream>\n#include <vector>\n#include <algorithm>\nusing namespace std;\nint main() {\n    vector<int> v = {1, 2, 3, 4};\n    vector<int> d;\n    // TODO copy_if even to d with back_inserter\n    // TODO print\n    return 0;\n}',
    'copy_if(v.begin(), v.end(), back_inserter(d), [](int x){ return x % 2 == 0; });\nfor (int x : d) cout << x << " ";',
    "2 4",
    {"question": "copy_if copies?", "options": ["matching elements", "all elements", "none", "first only"], "correct": 0,
     "explanation": "copy_if copies elements where predicate is true."},
    ["copy_if with predicate", "back_inserter for growable dest", "Include <algorithm>"],
    "Learn remove_if next."))

CPP.append(mk("cpp-l17-05",
    "std::remove_if from <algorithm> moves non-matching elements forward, returns new end. "
    "Pair with erase: v.erase(remove_if(...), v.end()); — the erase-remove idiom.",
    "remove_if is like marking items for removal, then erasing them.",
    "erase-remove idiom",
    "v.erase(remove_if(v.begin(), v.end(), [](int x){ return x % 2 == 0; }), v.end());",
    '#include <iostream>\n#include <vector>\n#include <algorithm>\nusing namespace std;\nint main() {\n    vector<int> v = {1, 2, 3, 4};\n    v.erase(remove_if(v.begin(), v.end(), [](int x){ return x % 2 == 0; }), v.end());\n    for (int x : v) cout << x << " ";\n    return 0;\n}',
    "remove_if alone doesn't erase", "Always follow with v.erase(new_end, v.end()).",
    "erase evens from {1,2,3,4}, print v.",
    '#include <iostream>\n#include <vector>\n#include <algorithm>\nusing namespace std;\nint main() {\n    vector<int> v = {1, 2, 3, 4};\n    // TODO erase remove_if evens\n    // TODO print\n    return 0;\n}',
    'v.erase(remove_if(v.begin(), v.end(), [](int x){ return x % 2 == 0; }), v.end());\nfor (int x : v) cout << x << " ";',
    "1 3",
    {"question": "erase-remove idiom?", "options": ["remove_if then erase", "erase then remove", "just erase", "just remove"], "correct": 0,
     "explanation": "remove_if moves keepers forward, erase removes the rest."},
    ["erase-remove idiom", "remove_if + erase", "Include <algorithm>"],
    "Learn is_sorted next."))

CPP.append(mk("cpp-l17-06",
    "std::is_sorted from <algorithm> checks if a range is sorted: is_sorted(v.begin(), v.end()).",
    "is_sorted is like checking if a row is already ordered.",
    "std::is_sorted",
    "bool s = is_sorted(v.begin(), v.end());",
    '#include <iostream>\n#include <vector>\n#include <algorithm>\nusing namespace std;\nint main() {\n    vector<int> v = {1, 2, 3};\n    cout << is_sorted(v.begin(), v.end()) << "\\n";\n    return 0;\n}',
    "Assumes ascending by default", "Pass comparator for custom order.",
    "is_sorted {1,2,3}, print bool.",
    '#include <iostream>\n#include <vector>\n#include <algorithm>\nusing namespace std;\nint main() {\n    vector<int> v = {1, 2, 3};\n    // TODO cout << is_sorted\n    return 0;\n}',
    'cout << is_sorted(v.begin(), v.end()) << "\\n";',
    "1",
    {"question": "is_sorted returns?", "options": ["bool", "int", "iterator", "void"], "correct": 0,
     "explanation": "is_sorted returns true/false."},
    ["checks sorted order", "bool result", "Include <algorithm>"],
    "Learn minmax_element next."))

CPP.append(mk("cpp-l17-07",
    "std::minmax_element from <algorithm> returns pair of iterators to min and max in one pass.",
    "minmax_element is like finding shortest and tallest in one scan.",
    "std::minmax_element",
    "auto [mn, mx] = minmax_element(v.begin(), v.end());",
    '#include <iostream>\n#include <vector>\n#include <algorithm>\nusing namespace std;\nint main() {\n    vector<int> v = {3, 1, 4, 2};\n    auto [mn, mx] = minmax_element(v.begin(), v.end());\n    cout << *mn << " " << *mx << "\\n";\n    return 0;\n}',
    "C++17 structured bindings", "Compile with -std=c++17.",
    "minmax_element {3,1,4,2}, print min and max.",
    '#include <iostream>\n#include <vector>\n#include <algorithm>\nusing namespace std;\nint main() {\n    vector<int> v = {3, 1, 4, 2};\n    // TODO auto [mn, mx] = minmax_element(...)\n    // TODO cout\n    return 0;\n}',
    'auto [mn, mx] = minmax_element(v.begin(), v.end());\ncout << *mn << " " << *mx << "\\n";',
    "1 4",
    {"question": "minmax_element returns?", "options": ["pair of iterators", "single value", "bool", "vector"], "correct": 0,
     "explanation": "pair<iterator, iterator> to min and max."},
    ["min and max in one pass", "pair of iterators", "C++17 bindings"],
    "C++ complete."))

CPP.append(mk("cpp-l17-08",
    "The C++ standard library is vast — containers, algorithms, iterators, strings, numerics, "
    "concurrency, filesystem. Master the core: vector, string, map, sort, find, accumulate.",
    "STL mastery is like knowing your toolbox — pick the right tool for the job.",
    "STL mastery summary",
    "vector, string, map, sort, find, accumulate.",
    '#include <iostream>\n#include <vector>\n#include <string>\n#include <map>\n#include <algorithm>\n#include <numeric>\nusing namespace std;\nint main() {\n    cout << "STL core mastered\\n";\n    return 0;\n}',
    "Trying to memorize everything", "Learn core patterns, look up details.",
    "Print STL core mastered.",
    '#include <iostream>\nusing namespace std;\nint main() {\n    // TODO cout << "STL core mastered\\n"\n    return 0;\n}',
    'cout << "STL core mastered\\n";',
    "STL core mastered",
    {"question": "STL core includes?", "options": ["vector, string, map, sort, find", "only loops", "only classes", "only macros"], "correct": 0,
     "explanation": "Core STL: containers, algorithms, strings, maps."},
    ["master core STL", "vector/string/map/sort/find", "look up details"],
    "C++ complete."))

n = write_lessons("lesson_content_cpp_batch2.py", "CPP_", CPP)
print(f"Wrote {n} C++ lessons to lesson_content_cpp_batch2.py")