"""Hand-crafted lesson content for C++ batch2.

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
        _lesson(
            lesson_id="cpp-l04-06",
            theory=(
                "cout and cin are C++ stream objects for output and input, part of <iostream>. Use << for output and >> for input, with std:: namespace or using directive.",
            ),
            analogy=(
                "cout is like a printer that receives data through a pipe; cin is like a keyboard that sends data.",
            ),
            sections=[
            {
                "heading": "iostream output/input",
                "body": (
                    "cout << \"Hello\\n\";\ncin >> x;",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
using namespace std;
int main() {
    cout << "Enter a number: ";
    int x;
    cin >> x;
    cout << "You entered " << x << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Forgetting <iostream> or std::", "fix": 
"Include <iostream> and use std::cout or using namespace std;."},
        ],
        exercise={
            "description": "Print a prompt, read an int with cin, echo it with cout.",
            "starter_code": (
                """
#include <iostream>
using namespace std;
int main() {
    cout << "Enter a number: ";
    int x;
    // TODO
    return 0;
}
""",
            ),
            "hints": "cin >> x;\ncout << \"You entered \" << x << \"\\n\";",
            "expected_output": "(echoes input)",
        },
        quiz={
            "question": "cout uses which operator?",
            "options": [
                ">>",
                "<<",
                "=",
                "==",
            ],
            "correct": 1,
            "explanation": "cout uses the insertion operator <<.",
        },
        key_takeaways=[
            "cout for output, cin for input",
            "Include <iostream>",
            "Use << and >>",
        ],
            next_steps="Learn C++ strings next.",
        ),
        _lesson(
            lesson_id="cpp-l04-07",
            theory=(
                "C++ strings (std::string) are objects that manage memory automatically, unlike C char arrays. Include <string>. Use + to concatenate and .size() for length.",
            ),
            analogy=(
                "A C++ string is like a self-resizing box that grows as you add text.",
            ),
            sections=[
            {
                "heading": "std::string",
                "body": (
                    "string s = \"Hello\";\ns += \" World\";\ncout << s.size();  // 11",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <string>
using namespace std;
int main() {
    string s = "Hello";
    s += " World";
    cout << s << " len=" << s.size() << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Using char array methods on std::string", "fix": 
"std::string has its own methods like .size(), not C string functions."},
        ],
        exercise={
            "description": "Create a string, append \" World\", print it and its length.",
            "starter_code": (
                """
#include <iostream>
#include <string>
using namespace std;
int main() {
    string s = "Hello";
    // TODO s += " World";
    // TODO print s and size
    return 0;
}
""",
            ),
            "hints": "cout << s << \" len=\" << s.size() << \"\\n\";",
            "expected_output": "Hello World len=11",
        },
        quiz={
            "question": "std::string length method?",
            "options": [
                ".length()",
                ".size()",
                "both",
                "strlen",
            ],
            "correct": 2,
            "explanation": "Both .size() and .length() work for std::string.",
        },
        key_takeaways=[
            "std::string manages memory",
            "Use + to concatenate",
            ".size() for length",
        ],
            next_steps="Learn classes next.",
        ),
        _lesson(
            lesson_id="cpp-l05-06",
            theory=(
                "A class bundles data (members) and functions (methods) together. Define with class Name { ... }; members are private by default, use public: to expose them.",
            ),
            analogy=(
                "A class is like a blueprint for an object \u2014 it defines both data and behavior.",
            ),
            sections=[
            {
                "heading": "Class definition",
                "body": (
                    "class Rect { public: int w, h; int area() { return w*h; } };",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
using namespace std;
class Rect { public: int w, h; int area() { return w*h; } };
int main() {
    Rect r; r.w = 4; r.h = 5;
    cout << r.area() << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Accessing private members from outside", "fix": 
"Mark members public: or use public getter/setter methods."},
        ],
        exercise={
            "description": "Define Rect with w, h, area(); create object, set dims, print area.",
            "starter_code": (
                """
#include <iostream>
using namespace std;
class Rect { public: int w, h; int area() { return w*h; } };
int main() {
    Rect r;
    // TODO r.w=4; r.h=5;
    // TODO cout << r.area()
    return 0;
}
""",
            ),
            "hints": "r.w = 4; r.h = 5;\ncout << r.area() << \"\\n\";",
            "expected_output": "20",
        },
        quiz={
            "question": "Class members default to?",
            "options": [
                "public",
                "private",
                "protected",
                "static",
            ],
            "correct": 1,
            "explanation": "Class members are private by default.",
        },
        key_takeaways=[
            "class bundles data and behavior",
            "members private by default",
            "use public: to expose",
        ],
            next_steps="Learn constructors next.",
        ),
        _lesson(
            lesson_id="cpp-l05-07",
            theory=(
                "A constructor is a special method with the same name as the class, no return type, called automatically when an object is created. Use it to initialize members.",
            ),
            analogy=(
                "A constructor is like a factory setup that prepares a new object before you use it.",
            ),
            sections=[
            {
                "heading": "Constructor",
                "body": (
                    "class Rect { public: int w, h; Rect(int a, int b) { w = a; h = b; } };",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
using namespace std;
class Rect { public: int w, h; Rect(int a, int b) { w = a; h = b; } int area() { return w*h; } };
int main() {
    Rect r(4, 5);
    cout << r.area() << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Forgetting to initialize all members", "fix": 
"Initialize every member in the constructor."},
        ],
        exercise={
            "description": "Define Rect with constructor taking w, h; create Rect r(4,5); print area.",
            "starter_code": (
                """
#include <iostream>
using namespace std;
class Rect { public: int w, h; Rect(int a, int b) { /* TODO */ } int area() { return w*h; } };
int main() {
    Rect r(4, 5);
    cout << r.area() << "\n";
    return 0;
}
""",
            ),
            "hints": "w = a; h = b;\ncout << r.area() << \"\\n\";",
            "expected_output": "20",
        },
        quiz={
            "question": "Constructor has no?",
            "options": [
                "name",
                "return type",
                "parameters",
                "body",
            ],
            "correct": 1,
            "explanation": "Constructors have no return type (not even void).",
        },
        key_takeaways=[
            "constructor initializes object",
            "same name as class",
            "no return type",
        ],
            next_steps="Learn destructors next.",
        ),
        _lesson(
            lesson_id="cpp-l05-08",
            theory=(
                "A destructor (~ClassName) cleans up resources when an object is destroyed. Called automatically when the object goes out of scope or delete is called.",
            ),
            analogy=(
                "A destructor is like cleaning up after you leave a room \u2014 automatic when you're done.",
            ),
            sections=[
            {
                "heading": "Destructor",
                "body": (
                    "class Buffer { public: ~Buffer() { cout << \"cleaned\\n\"; } };",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
using namespace std;
class Buffer { public: ~Buffer() { cout << "cleaned\n"; } };
int main() {
    Buffer b;
    return 0;  // destructor runs here
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Forgetting virtual destructor in base class", "fix": 
"Use virtual ~Base() when deleting derived through base pointer."},
        ],
        exercise={
            "description": "Define Buffer with destructor printing \"cleaned\", create in main.",
            "starter_code": (
                """
#include <iostream>
using namespace std;
class Buffer { public: ~Buffer() { /* TODO */ } };
int main() {
    Buffer b;
    return 0;
}
""",
            ),
            "hints": "cout << \"cleaned\\n\";\ncout << \"done\\n\";",
            "expected_output": "cleaned\ndone",
        },
        quiz={
            "question": "Destructor name starts with?",
            "options": [
                ".",
                "~",
                "#",
                "@",
            ],
            "correct": 1,
            "explanation": "Destructor is ~ClassName.",
        },
        key_takeaways=[
            "destructor cleans up resources",
            "called automatically",
            "use virtual in base classes",
        ],
            next_steps="Learn inheritance next.",
        ),
        _lesson(
            lesson_id="cpp-l06-06",
            theory=(
                "Inheritance lets a derived class reuse members of a base class: class Derived : public Base. Derived inherits public and protected members.",
            ),
            analogy=(
                "Inheritance is like a child inheriting traits from a parent.",
            ),
            sections=[
            {
                "heading": "Inheritance",
                "body": (
                    "class Base { public: void show() { cout << \"base\\n\"; } };\nclass Derived : public Base {};",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
using namespace std;
class Base { public: void show() { cout << "base\n"; } };
class Derived : public Base {};
int main() {
    Derived d;
    d.show();
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Using private inheritance by default", "fix": 
"Use public: before Base for public inheritance."},
        ],
        exercise={
            "description": "Define Base with show(), Derived inherits publicly, call d.show().",
            "starter_code": (
                """
#include <iostream>
using namespace std;
class Base { public: void show() { cout << "base\n"; } };
class Derived /* TODO */ Base {};
int main() {
    Derived d;
    d.show();
    return 0;
}
""",
            ),
            "hints": ": public Base\nd.show();",
            "expected_output": "base",
        },
        quiz={
            "question": "Public inheritance keyword?",
            "options": [
                ": public",
                ": private",
                "extends",
                "inherits",
            ],
            "correct": 0,
            "explanation": "class Derived : public Base for public inheritance.",
        },
        key_takeaways=[
            "Derived reuses Base members",
            "public: for public inheritance",
            "IS-A relationship",
        ],
            next_steps="Learn polymorphism next.",
        ),
        _lesson(
            lesson_id="cpp-l06-07",
            theory=(
                "Polymorphism lets a base class pointer refer to a derived object and call overridden methods via virtual functions. Use virtual in base, override in derived.",
            ),
            analogy=(
                "Polymorphism is like a remote that works with different devices \u2014 same button, different result.",
            ),
            sections=[
            {
                "heading": "Virtual function",
                "body": (
                    "class Base { public: virtual void speak() { cout << \"base\\n\"; } };\nclass Derived : public Base { public: void speak() override { cout << \"derived\\n\"; } };",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
using namespace std;
class Base { public: virtual void speak() { cout << "base\n"; } };
class Derived : public Base { public: void speak() override { cout << "derived\n"; } };
int main() {
    Base* p = new Derived();
    p->speak();
    delete p;
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Forgetting virtual in base", "fix": 
"Mark base methods virtual to enable dynamic dispatch."},
        ],
        exercise={
            "description": "Define Base with virtual speak(), Derived overrides, call via Base* pointing to Derived.",
            "starter_code": (
                """
#include <iostream>
using namespace std;
class Base { public: void speak() { cout << "base\n"; } };
class Derived : public Base { public: void speak() { cout << "derived\n"; } };
int main() {
    Base* p = new Derived();
    p->speak();
    delete p;
    return 0;
}
""",
            ),
            "hints": "virtual void speak() {\ncout << \"derived\\n\";\n}\np->speak();",
            "expected_output": "derived",
        },
        quiz={
            "question": "Enable polymorphism with?",
            "options": [
                "virtual",
                "static",
                "const",
                "inline",
            ],
            "correct": 0,
            "explanation": "virtual enables dynamic dispatch through base pointers.",
        },
        key_takeaways=[
            "virtual in base for polymorphism",
            "override in derived",
            "Base* can point to Derived",
        ],
            next_steps="Learn templates next.",
        ),
        _lesson(
            lesson_id="cpp-l07-06",
            theory=(
                "Templates let you write generic code that works with any type: template <typename T> T max(T a, T b). The compiler generates type-specific versions.",
            ),
            analogy=(
                "A template is like a cookie cutter \u2014 one shape, any dough.",
            ),
            sections=[
            {
                "heading": "Function template",
                "body": (
                    "template <typename T> T max(T a, T b) { return a > b ? a : b; }",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
using namespace std;
template <typename T> T max(T a, T b) { return a > b ? a : b; }
int main() {
    cout << max(3, 7) << "\n";
    cout << max(3.5, 2.1) << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Using incompatible types in one call", "fix": 
"Both arguments must be the same type T."},
        ],
        exercise={
            "description": "Define max template, call with ints and doubles.",
            "starter_code": (
                """
#include <iostream>
using namespace std;
template <typename T> T max(T a, T b) { /* TODO */ }
int main() {
    cout << max(3, 7) << "\n";
    return 0;
}
""",
            ),
            "hints": "return a > b ? a : b;\ncout << max(3.5, 2.1) << \"\\n\";",
            "expected_output": "7\n3.5",
        },
        quiz={
            "question": "template <typename T> means?",
            "options": [
                "one type",
                "any type T",
                "two types",
                "class T",
            ],
            "correct": 1,
            "explanation": "T is a placeholder for any type.",
        },
        key_takeaways=[
            "templates generate type-specific code",
            "typename T placeholder",
            "compiler instantiates per type",
        ],
            next_steps="Learn STL next.",
        ),
        _lesson(
            lesson_id="cpp-l07-07",
            theory=(
                "std::vector is a dynamic array from <vector>. It grows automatically. Use push_back, [], size().",
            ),
            analogy=(
                "A vector is like a resizable array \u2014 add items and it grows as needed.",
            ),
            sections=[
            {
                "heading": "std::vector",
                "body": (
                    "vector<int> v;\nv.push_back(10);\nv.push_back(20);\ncout << v[0] << v.size();",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <vector>
using namespace std;
int main() {
    vector<int> v;
    v.push_back(10);
    v.push_back(20);
    cout << v[0] << " " << v.size() << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Accessing index out of range", "fix": 
"Use v.at(i) or check i < v.size() before accessing."},
        ],
        exercise={
            "description": "Create vector<int>, push_back 10 and 20, print v[0] and size.",
            "starter_code": (
                """
#include <iostream>
#include <vector>
using namespace std;
int main() {
    vector<int> v;
    // TODO v.push_back(10); v.push_back(20);
    // TODO print v[0] and v.size()
    return 0;
}
""",
            ),
            "hints": "v.push_back(10); v.push_back(20);\ncout << v[0] << \" \" << v.size() << \"\\n\";",
            "expected_output": "10 2",
        },
        quiz={
            "question": "vector size method?",
            "options": [
                ".length()",
                ".size()",
                ".count()",
                ".len()",
            ],
            "correct": 1,
            "explanation": "vector uses .size().",
        },
        key_takeaways=[
            "vector is dynamic array",
            "push_back adds elements",
            ".size() for count",
        ],
            next_steps="Learn references next.",
        ),
        _lesson(
            lesson_id="cpp-l07-08",
            theory=(
                "A reference (&) is an alias for another variable. Once bound, it always refers to that variable. int &r = x; makes r another name for x.",
            ),
            analogy=(
                "A reference is like a nickname for a person \u2014 same person, different name.",
            ),
            sections=[
            {
                "heading": "Reference",
                "body": (
                    "int x = 5;\nint &r = x;\nr = 10;  // x is now 10",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
using namespace std;
int main() {
    int x = 5;
    int &r = x;
    r = 10;
    cout << x << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Reference must be initialized at declaration", "fix": 
"References cannot be reassigned; init once."},
        ],
        exercise={
            "description": "Declare int x=5, reference r to x, set r=10, print x.",
            "starter_code": (
                """
#include <iostream>
using namespace std;
int main() {
    int x = 5;
    // TODO int &r = x;
    // TODO r = 10; cout << x
    return 0;
}
""",
            ),
            "hints": "int &r = x;\nr = 10;\ncout << x << \"\\n\";",
            "expected_output": "10",
        },
        quiz={
            "question": "Reference must be?",
            "options": [
                "initialized",
                "declared",
                "deleted",
                "copied",
            ],
            "correct": 0,
            "explanation": "References must be initialized when declared.",
        },
        key_takeaways=[
            "reference is an alias",
            "initialized at declaration",
            "cannot be reseated",
        ],
            next_steps="Learn pointers in C++ next.",
        ),
        _lesson(
            lesson_id="cpp-l07-09",
            theory=(
                "C++ pointers store addresses (int *p = &x). Use nullptr instead of NULL. new allocates, delete frees.",
            ),
            analogy=(
                "A C++ pointer is like an address card; new reserves memory, delete releases it.",
            ),
            sections=[
            {
                "heading": "Pointers and new/delete",
                "body": (
                    "int *p = new int(42);\ncout << *p;\ndelete p; p = nullptr;",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
using namespace std;
int main() {
    int *p = new int(42);
    cout << *p << "\n";
    delete p;
    p = nullptr;
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Forgetting delete after new", "fix": 
"Every new needs a matching delete to avoid leaks."},
        ],
        exercise={
            "description": "new int(42), print *p, delete, set nullptr.",
            "starter_code": (
                """
#include <iostream>
using namespace std;
int main() {
    int *p = new int(42);
    // TODO cout << *p
    // TODO delete p; p = nullptr;
    return 0;
}
""",
            ),
            "hints": "cout << *p << \"\\n\";\ndelete p; p = nullptr;",
            "expected_output": "42",
        },
        quiz={
            "question": "C++ null pointer?",
            "options": [
                "NULL",
                "nullptr",
                "0",
                "nil",
            ],
            "correct": 1,
            "explanation": "nullptr is the C++11 null pointer keyword.",
        },
        key_takeaways=[
            "new allocates, delete frees",
            "nullptr instead of NULL",
            "match new with delete",
        ],
            next_steps="Learn exceptions next.",
        ),
        _lesson(
            lesson_id="cpp-l08-06",
            theory=(
                "Exceptions handle errors with try, throw, catch. throw raises an exception; catch blocks handle it.",
            ),
            analogy=(
                "Exceptions are like an alarm \u2014 throw when something goes wrong, catch to handle it.",
            ),
            sections=[
            {
                "heading": "try/catch/throw",
                "body": (
                    "try { throw 42; } catch (int e) { cout << e; }",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
using namespace std;
int main() {
    try { throw 42; }
    catch (int e) { cout << "caught " << e << "\n"; }
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Throwing without a matching catch", "fix": 
"Ensure a catch block exists for the thrown type."},
        ],
        exercise={
            "description": "Throw 42 in try, catch int, print caught value.",
            "starter_code": (
                """
#include <iostream>
using namespace std;
int main() {
    try { /* TODO throw 42; */ }
    catch (int e) { cout << "caught " << e << "\n"; }
    return 0;
}
""",
            ),
            "hints": "throw 42;\ncout << \"caught \" << e << \"\\n\";",
            "expected_output": "caught 42",
        },
        quiz={
            "question": "Raise an exception with?",
            "options": [
                "throw",
                "catch",
                "try",
                "error",
            ],
            "correct": 0,
            "explanation": "throw raises an exception.",
        },
        key_takeaways=[
            "try/catch/throw",
            "throw raises, catch handles",
            "match exception types",
        ],
            next_steps="Learn STL algorithms next.",
        ),
        _lesson(
            lesson_id="cpp-l08-07",
            theory=(
                "std::sort from <algorithm> sorts a range. Use sort(v.begin(), v.end()) for ascending order.",
            ),
            analogy=(
                "std::sort is like arranging books on a shelf by height automatically.",
            ),
            sections=[
            {
                "heading": "std::sort",
                "body": (
                    "sort(v.begin(), v.end());",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <vector>
#include <algorithm>
using namespace std;
int main() {
    vector<int> v = {3, 1, 4, 2};
    sort(v.begin(), v.end());
    for (int x : v) cout << x << " ";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Forgetting <algorithm>", "fix": 
"Include <algorithm> for sort."},
        ],
        exercise={
            "description": "Sort {3,1,4,2} and print.",
            "starter_code": (
                """
#include <iostream>
#include <vector>
#include <algorithm>
using namespace std;
int main() {
    vector<int> v = {3, 1, 4, 2};
    // TODO sort
    // TODO print
    return 0;
}
""",
            ),
            "hints": "sort(v.begin(), v.end());\nfor (int x : v) cout << x << \" \";",
            "expected_output": "1 2 3 4",
        },
        quiz={
            "question": "sort range?",
            "options": [
                "v.begin(), v.end()",
                "v[0], v[n]",
                "v only",
                "none",
            ],
            "correct": 0,
            "explanation": "sort takes begin and end iterators.",
        },
        key_takeaways=[
            "std::sort from <algorithm>",
            "v.begin(), v.end()",
            "range-based for to print",
        ],
            next_steps="C++ fundamentals complete.",
        ),
        _lesson(
            lesson_id="cpp-l08-08",
            theory=(
                "RAII (Resource Acquisition Is Initialization) ties resource lifetime to object lifetime. Constructor acquires, destructor releases \u2014 exceptions safe.",
            ),
            analogy=(
                "RAII is like a hotel key card \u2014 resource active while you're checked in, released when you leave.",
            ),
            sections=[
            {
                "heading": "RAII",
                "body": (
                    "class File { FILE* f; public: File(const char* n) { f = fopen(n, \"r\"); } ~File() { fclose(f); } };",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <cstdio>
class File { FILE* f; public: File(const char* n) { f = fopen(n, "r"); } ~File() { if (f) fclose(f); } };
int main() {
    File f("data.txt");
    return 0;  // auto-fclose
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Manually managing resources", "fix": 
"Let constructors/destructors handle resources automatically."},
        ],
        exercise={
            "description": "Define File class with constructor fopen and destructor fclose.",
            "starter_code": (
                """
#include <cstdio>
class File { FILE* f; public: File(const char* n) { /* TODO */ } ~File() { /* TODO */ } };
int main() { File f("data.txt"); return 0; }
""",
            ),
            "hints": "f = fopen(n, \"r\");\nif (f) fclose(f);",
            "expected_output": "(RAII auto-cleans)",
        },
        quiz={
            "question": "RAII ties resource to?",
            "options": [
                "object lifetime",
                "program start",
                "function scope",
                "thread",
            ],
            "correct": 0,
            "explanation": "Resource lifetime matches object lifetime.",
        },
        key_takeaways=[
            "constructor acquires, destructor releases",
            "exception-safe",
            "no manual cleanup",
        ],
            next_steps="C++ fundamentals complete.",
        ),
        _lesson(
            lesson_id="cpp-l09-06",
            theory=(
                "The this pointer refers to the current object inside a member function. Use it to disambiguate member variables from parameters with the same name.",
            ),
            analogy=(
                "this is like saying \"my own\" \u2014 referring to the current object's members.",
            ),
            sections=[
            {
                "heading": "this pointer",
                "body": (
                    "void setX(int x) { this->x = x; }",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
using namespace std;
class Box { int x; public: void setX(int x) { this->x = x; } int getX() { return x; } };
int main() {
    Box b;
    b.setX(7);
    cout << b.getX() << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Shadowing member with parameter", "fix": 
"Use this->member to refer to the member."},
        ],
        exercise={
            "description": "Define Box with setX using this->x, test setX(7).",
            "starter_code": (
                """
#include <iostream>
using namespace std;
class Box { int x; public: void setX(int x) { /* TODO */ } int getX() { return x; } };
int main() {
    Box b;
    b.setX(7);
    cout << b.getX() << "\n";
    return 0;
}
""",
            ),
            "hints": "this->x = x;\ncout << b.getX() << \"\\n\";",
            "expected_output": "7",
        },
        quiz={
            "question": "this refers to?",
            "options": [
                "current object",
                "base class",
                "parameter",
                "global",
            ],
            "correct": 0,
            "explanation": "this is the current object pointer.",
        },
        key_takeaways=[
            "this = current object",
            "disambiguates members",
            "this->member",
        ],
            next_steps="C++ fundamentals complete.",
        ),
        _lesson(
            lesson_id="cpp-l09-07",
            theory=(
                "const member functions promise not to modify the object: void show() const. Can be called on const objects.",
            ),
            analogy=(
                "const method is like a read-only promise \u2014 it won't change the object.",
            ),
            sections=[
            {
                "heading": "const member function",
                "body": (
                    "void show() const { cout << x; }",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
using namespace std;
class Box { int x = 5; public: void show() const { cout << x << "\n"; } };
int main() {
    const Box b;
    b.show();
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Calling non-const method on const object", "fix": 
"Mark read-only methods const."},
        ],
        exercise={
            "description": "Define Box with const show(), create const Box, call show().",
            "starter_code": (
                """
#include <iostream>
using namespace std;
class Box { int x = 5; public: void show() { /* TODO */ } };
int main() {
    const Box b;
    b.show();
    return 0;
}
""",
            ),
            "hints": "void show() const { cout << x << \"\\n\"; }\nb.show();",
            "expected_output": "5",
        },
        quiz={
            "question": "const method can be called on?",
            "options": [
                "const objects only",
                "any object",
                "non-const only",
                "never",
            ],
            "correct": 1,
            "explanation": "const methods can be called on both const and non-const objects.",
        },
        key_takeaways=[
            "const = read-only promise",
            "callable on const objects",
            "prevents modification",
        ],
            next_steps="C++ fundamentals complete.",
        ),
        _lesson(
            lesson_id="cpp-l09-08",
            theory=(
                "static members belong to the class, not instances. Shared across all objects. static int count; defined outside class.",
            ),
            analogy=(
                "static is like a shared whiteboard \u2014 all instances read/write the same data.",
            ),
            sections=[
            {
                "heading": "static member",
                "body": (
                    "static int count;\nint Counter::count = 0;",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
using namespace std;
class Counter { public: static int count; };
int Counter::count = 0;
int main() {
    Counter::count = 5;
    cout << Counter::count << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Defining static member inside class", "fix": 
"Define static members outside the class."},
        ],
        exercise={
            "description": "Define Counter with static count, set to 5, print.",
            "starter_code": (
                """
#include <iostream>
using namespace std;
class Counter { public: static int count; };
/* TODO int Counter::count = 0; */
int main() {
    Counter::count = 5;
    cout << Counter::count << "\n";
    return 0;
}
""",
            ),
            "hints": "int Counter::count = 0;\ncout << Counter::count << \"\\n\";",
            "expected_output": "5",
        },
        quiz={
            "question": "static members belong to?",
            "options": [
                "class",
                "each object",
                "function",
                "file",
            ],
            "correct": 0,
            "explanation": "static members belong to the class, shared by all objects.",
        },
        key_takeaways=[
            "static shared across instances",
            "define outside class",
            "access with Class::name",
        ],
            next_steps="C++ fundamentals complete.",
        ),
        _lesson(
            lesson_id="cpp-l10-06",
            theory=(
                "std::map from <map> stores key-value pairs sorted by key. Use m[key] = value and m.find(key).",
            ),
            analogy=(
                "A map is like a dictionary \u2014 look up values by key.",
            ),
            sections=[
            {
                "heading": "std::map",
                "body": (
                    "map<string, int> m;\nm[\"alice\"] = 30;\ncout << m[\"alice\"];",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <map>
#include <string>
using namespace std;
int main() {
    map<string, int> m;
    m["alice"] = 30;
    m["bob"] = 25;
    cout << m["alice"] << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Accessing missing key inserts default", "fix": 
"Use m.find(key) to check without inserting."},
        ],
        exercise={
            "description": "Create map<string,int>, add alice=30, bob=25, print alice.",
            "starter_code": (
                """
#include <iostream>
#include <map>
#include <string>
using namespace std;
int main() {
    map<string, int> m;
    // TODO m["alice"] = 30; m["bob"] = 25;
    // TODO cout << m["alice"]
    return 0;
}
""",
            ),
            "hints": "m[\"alice\"] = 30; m[\"bob\"] = 25;\ncout << m[\"alice\"] << \"\\n\";",
            "expected_output": "30",
        },
        quiz={
            "question": "map stores?",
            "options": [
                "key-value pairs",
                "single values",
                "only ints",
                "only strings",
            ],
            "correct": 0,
            "explanation": "map stores key-value pairs.",
        },
        key_takeaways=[
            "std::map key-value sorted by key",
            "m[key] = value",
            "m.find for safe lookup",
        ],
            next_steps="C++ fundamentals complete.",
        ),
        _lesson(
            lesson_id="cpp-l10-07",
            theory=(
                "A lambda is an anonymous function: [] (params) { body; }. Capture variables with [x] or [&].",
            ),
            analogy=(
                "A lambda is like a one-time-use function defined inline.",
            ),
            sections=[
            {
                "heading": "Lambda",
                "body": (
                    "auto f = [](int x) { return x * x; };\ncout << f(5);  // 25",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
using namespace std;
int main() {
    auto f = [](int x) { return x * x; };
    cout << f(5) << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Forgetting return type when complex", "fix": 
"Simple lambdas deduce return type automatically."},
        ],
        exercise={
            "description": "Define lambda squaring x, call f(5).",
            "starter_code": (
                """
#include <iostream>
using namespace std;
int main() {
    auto f = [](int x) { /* TODO */ };
    cout << f(5) << "\n";
    return 0;
}
""",
            ),
            "hints": "return x * x;\ncout << f(5) << \"\\n\";",
            "expected_output": "25",
        },
        quiz={
            "question": "Lambda capture [] means?",
            "options": [
                "nothing captured",
                "all by ref",
                "all by value",
                "error",
            ],
            "correct": 0,
            "explanation": "[] captures nothing.",
        },
        key_takeaways=[
            "[] (params) { body }",
            "anonymous inline function",
            "capture with [x] or [&]",
        ],
            next_steps="C++ fundamentals complete.",
        ),
        _lesson(
            lesson_id="cpp-l10-08",
            theory=(
                "std::unique_ptr from <memory> owns a resource exclusively. Auto-deletes when out of scope. Use make_unique<T>().",
            ),
            analogy=(
                "unique_ptr is like a sole owner \u2014 when it's gone, the resource is freed.",
            ),
            sections=[
            {
                "heading": "std::unique_ptr",
                "body": (
                    "auto p = make_unique<int>(42);\ncout << *p;",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <memory>
using namespace std;
int main() {
    auto p = make_unique<int>(42);
    cout << *p << "\n";
    return 0;  // auto-delete
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Copying unique_ptr", "fix": 
"unique_ptr cannot be copied, only moved."},
        ],
        exercise={
            "description": "make_unique<int>(42), print *p.",
            "starter_code": (
                """
#include <iostream>
#include <memory>
using namespace std;
int main() {
    auto p = make_unique<int>(42);
    // TODO cout << *p
    return 0;
}
""",
            ),
            "hints": "cout << *p << \"\\n\";",
            "expected_output": "42",
        },
        quiz={
            "question": "unique_ptr can be?",
            "options": [
                "copied",
                "moved",
                "deleted manually",
                "shared",
            ],
            "correct": 1,
            "explanation": "unique_ptr is move-only.",
        },
        key_takeaways=[
            "unique ownership",
            "auto-delete on scope exit",
            "make_unique<T>()",
        ],
            next_steps="C++ fundamentals complete.",
        ),
        _lesson(
            lesson_id="cpp-l11-06",
            theory=(
                "std::stringstream from <sstream> converts between strings and numbers. ss << x; then ss.str() gives string.",
            ),
            analogy=(
                "stringstream is like a pipe between strings and other types.",
            ),
            sections=[
            {
                "heading": "stringstream",
                "body": (
                    "stringstream ss;\nss << 42;\nstring s = ss.str();",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <sstream>
#include <string>
using namespace std;
int main() {
    stringstream ss;
    ss << 42;
    cout << ss.str() << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Forgetting <sstream>", "fix": 
"Include <sstream> for stringstream."},
        ],
        exercise={
            "description": "Put 42 into stringstream, print ss.str().",
            "starter_code": (
                """
#include <iostream>
#include <sstream>
#include <string>
using namespace std;
int main() {
    stringstream ss;
    // TODO ss << 42;
    // TODO cout << ss.str()
    return 0;
}
""",
            ),
            "hints": "ss << 42;\ncout << ss.str() << \"\\n\";",
            "expected_output": "42",
        },
        quiz={
            "question": "stringstream header?",
            "options": [
                "<string>",
                "<sstream>",
                "<stream>",
                "<io>",
            ],
            "correct": 1,
            "explanation": "<sstream> provides stringstream.",
        },
        key_takeaways=[
            "convert string\u2194number",
            "ss << x; ss.str()",
            "Include <sstream>",
        ],
            next_steps="C++ fundamentals complete.",
        ),
        _lesson(
            lesson_id="cpp-l11-07",
            theory=(
                "std::pair from <utility> holds two values. std::make_pair(a, b) creates one. .first, .second access.",
            ),
            analogy=(
                "pair is like a two-slot box holding related values.",
            ),
            sections=[
            {
                "heading": "std::pair",
                "body": (
                    "pair<int, string> p = make_pair(1, \"one\");\ncout << p.first << p.second;",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <utility>
#include <string>
using namespace std;
int main() {
    pair<int, string> p = make_pair(1, "one");
    cout << p.first << " " << p.second << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Accessing .third on a pair", "fix": 
"pair only has .first and .second."},
        ],
        exercise={
            "description": "Create pair<int,string>(1,\"one\"), print first and second.",
            "starter_code": (
                """
#include <iostream>
#include <utility>
#include <string>
using namespace std;
int main() {
    pair<int, string> p = make_pair(1, "one");
    // TODO cout << p.first << p.second
    return 0;
}
""",
            ),
            "hints": "cout << p.first << \" \" << p.second << \"\\n\";",
            "expected_output": "1 one",
        },
        quiz={
            "question": "pair members?",
            "options": [
                ".first, .second",
                ".a, .b",
                ".x, .y",
                ".1, .2",
            ],
            "correct": 0,
            "explanation": "pair has .first and .second.",
        },
        key_takeaways=[
            "pair holds two values",
            ".first .second access",
            "make_pair to create",
        ],
            next_steps="C++ fundamentals complete.",
        ),
        _lesson(
            lesson_id="cpp-l11-08",
            theory=(
                "std::stack from <stack> is LIFO. push, pop, top, empty. pop removes without returning; top gives the top value.",
            ),
            analogy=(
                "stack is like a stack of plates \u2014 last one added is first removed.",
            ),
            sections=[
            {
                "heading": "std::stack",
                "body": (
                    "stack<int> s;\ns.push(5);\ns.push(3);\ncout << s.top();\ns.pop();",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <stack>
using namespace std;
int main() {
    stack<int> s;
    s.push(5);
    s.push(3);
    cout << s.top() << "\n";
    s.pop();
    cout << s.top() << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Calling top on empty stack", "fix": 
"Check empty() before top/pop."},
        ],
        exercise={
            "description": "stack push 5, push 3, print top, pop, print top.",
            "starter_code": (
                """
#include <iostream>
#include <stack>
using namespace std;
int main() {
    stack<int> s;
    s.push(5);
    s.push(3);
    // TODO cout << s.top()
    // TODO s.pop(); cout << s.top()
    return 0;
}
""",
            ),
            "hints": "cout << s.top() << \"\\n\";\ns.pop();\ncout << s.top() << \"\\n\";",
            "expected_output": "3\n5",
        },
        quiz={
            "question": "stack top returns?",
            "options": [
                "bottom",
                "top element",
                "size",
                "bool",
            ],
            "correct": 1,
            "explanation": "top() returns the top element.",
        },
        key_takeaways=[
            "stack is LIFO",
            "push/top/pop",
            "check empty() first",
        ],
            next_steps="C++ fundamentals complete.",
        ),
        _lesson(
            lesson_id="cpp-l12-06",
            theory=(
                "std::queue from <queue> is FIFO. push (back), pop (front), front, back, empty.",
            ),
            analogy=(
                "queue is like a line at a store \u2014 first in line is served first.",
            ),
            sections=[
            {
                "heading": "std::queue",
                "body": (
                    "queue<int> q;\nq.push(1);\nq.push(2);\ncout << q.front();\nq.pop();",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <queue>
using namespace std;
int main() {
    queue<int> q;
    q.push(1);
    q.push(2);
    cout << q.front() << "\n";
    q.pop();
    cout << q.front() << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Calling front on empty queue", "fix": 
"Check empty() before front/pop."},
        ],
        exercise={
            "description": "queue push 1, push 2, print front, pop, print front.",
            "starter_code": (
                """
#include <iostream>
#include <queue>
using namespace std;
int main() {
    queue<int> q;
    q.push(1);
    q.push(2);
    // TODO cout << q.front()
    // TODO q.pop(); cout << q.front()
    return 0;
}
""",
            ),
            "hints": "cout << q.front() << \"\\n\";\nq.pop();\ncout << q.front() << \"\\n\";",
            "expected_output": "1\n2",
        },
        quiz={
            "question": "queue is?",
            "options": [
                "FIFO",
                "LIFO",
                "random",
                "sorted",
            ],
            "correct": 0,
            "explanation": "queue is first-in first-out.",
        },
        key_takeaways=[
            "queue is FIFO",
            "push/front/pop",
            "check empty() first",
        ],
            next_steps="C++ fundamentals complete.",
        ),
        _lesson(
            lesson_id="cpp-l12-07",
            theory=(
                "std::set from <set> stores unique sorted elements. insert, find, erase, size.",
            ),
            analogy=(
                "set is like a collection with no duplicates, kept in order.",
            ),
            sections=[
            {
                "heading": "std::set",
                "body": (
                    "set<int> s;\ns.insert(5);\ns.insert(5);\ncout << s.size();  // 1",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <set>
using namespace std;
int main() {
    set<int> s;
    s.insert(5);
    s.insert(5);
    s.insert(3);
    cout << s.size() << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Assuming insert allows duplicates", "fix": 
"set keeps only unique elements."},
        ],
        exercise={
            "description": "set insert 5, 5, 3, print size.",
            "starter_code": (
                """
#include <iostream>
#include <set>
using namespace std;
int main() {
    set<int> s;
    // TODO insert 5, 5, 3
    // TODO cout << s.size()
    return 0;
}
""",
            ),
            "hints": "s.insert(5); s.insert(5); s.insert(3);\ncout << s.size() << \"\\n\";",
            "expected_output": "2",
        },
        quiz={
            "question": "set allows duplicates?",
            "options": [
                "yes",
                "no",
                "only ints",
                "only strings",
            ],
            "correct": 1,
            "explanation": "set stores unique elements only.",
        },
        key_takeaways=[
            "set unique sorted elements",
            "insert/find/erase",
            "no duplicates",
        ],
            next_steps="C++ fundamentals complete.",
        ),
        _lesson(
            lesson_id="cpp-l12-08",
            theory=(
                "std::cout formatting: setw, setprecision from <iomanip>. cout << fixed << setprecision(2) << x;",
            ),
            analogy=(
                "setprecision is like choosing decimal places on a calculator display.",
            ),
            sections=[
            {
                "heading": "I/O formatting",
                "body": (
                    "cout << fixed << setprecision(2) << 3.14159;  // 3.14",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <iomanip>
using namespace std;
int main() {
    cout << fixed << setprecision(2) << 3.14159 << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Forgetting <iomanip>", "fix": 
"Include <iomanip> for setw/setprecision."},
        ],
        exercise={
            "description": "Print 3.14159 with 2 decimal places.",
            "starter_code": (
                """
#include <iostream>
#include <iomanip>
using namespace std;
int main() {
    // TODO cout << fixed << setprecision(2) << 3.14159
    return 0;
}
""",
            ),
            "hints": "cout << fixed << setprecision(2) << 3.14159 << \"\\n\";",
            "expected_output": "3.14",
        },
        quiz={
            "question": "setprecision header?",
            "options": [
                "<iomanip>",
                "<iostream>",
                "<vector>",
                "<string>",
            ],
            "correct": 0,
            "explanation": "<iomanip> provides setprecision/setw.",
        },
        key_takeaways=[
            "fixed << setprecision(n)",
            "Include <iomanip>",
            "decimal places",
        ],
            next_steps="C++ fundamentals complete.",
        ),
        _lesson(
            lesson_id="cpp-l13-06",
            theory=(
                "std::function from <function> stores any callable. Used for callbacks and storing lambdas.",
            ),
            analogy=(
                "function is like a box that can hold any callable object.",
            ),
            sections=[
            {
                "heading": "std::function",
                "body": (
                    "function<int(int,int)> f = [](int a, int b) { return a + b; };",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <functional>
using namespace std;
int main() {
    function<int(int,int)> f = [](int a, int b) { return a + b; };
    cout << f(3, 4) << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Wrong signature in std::function", "fix": 
"Signature must match the callable."},
        ],
        exercise={
            "description": "Store a lambda in std::function<int(int,int)>, call f(3,4).",
            "starter_code": (
                """
#include <iostream>
#include <functional>
using namespace std;
int main() {
    function<int(int,int)> f = /* TODO */;
    cout << f(3, 4) << "\n";
    return 0;
}
""",
            ),
            "hints": "[](int a, int b) { return a + b; };\ncout << f(3, 4) << \"\\n\";",
            "expected_output": "7",
        },
        quiz={
            "question": "std::function stores?",
            "options": [
                "any callable",
                "only functions",
                "only lambdas",
                "only classes",
            ],
            "correct": 0,
            "explanation": "std::function can store lambdas, functions, bind expressions.",
        },
        key_takeaways=[
            "std::function type-erased callable",
            "signature must match",
            "Include <functional>",
        ],
            next_steps="C++ fundamentals complete.",
        ),
        _lesson(
            lesson_id="cpp-l13-07",
            theory=(
                "std::optional from <optional> represents a value that may or may not be present. optional<int> o; o.has_value(); o.value().",
            ),
            analogy=(
                "optional is like a box that might be empty or might contain a value.",
            ),
            sections=[
            {
                "heading": "std::optional",
                "body": (
                    "optional<int> o;\no = 42;\nif (o) cout << o.value();",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <optional>
using namespace std;
int main() {
    optional<int> o = 42;
    if (o) cout << o.value() << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Calling value() on empty optional", "fix": 
"Check has_value() or use if (o) first."},
        ],
        exercise={
            "description": "optional<int> o = 42, print o.value().",
            "starter_code": (
                """
#include <iostream>
#include <optional>
using namespace std;
int main() {
    optional<int> o = 42;
    // TODO if (o) cout << o.value()
    return 0;
}
""",
            ),
            "hints": "if (o) cout << o.value() << \"\\n\";",
            "expected_output": "42",
        },
        quiz={
            "question": "optional represents?",
            "options": [
                "value or nothing",
                "multiple values",
                "only ints",
                "error",
            ],
            "correct": 0,
            "explanation": "optional holds a value or empty state.",
        },
        key_takeaways=[
            "optional = value or nothing",
            "check before value()",
            "Include <optional>",
        ],
            next_steps="C++ fundamentals complete.",
        ),
        _lesson(
            lesson_id="cpp-l13-08",
            theory=(
                "std::move casts an lvalue to an rvalue to enable move semantics. Use with move constructors to transfer resources efficiently.",
            ),
            analogy=(
                "std::move is like handing over a box \u2014 ownership transfers, no copying.",
            ),
            sections=[
            {
                "heading": "std::move",
                "body": (
                    "vector<int> v2 = move(v1);",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <vector>
#include <utility>
using namespace std;
int main() {
    vector<int> v1 = {1, 2, 3};
    vector<int> v2 = move(v1);
    cout << v2.size() << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Using v1 after move", "fix": 
"Don't use moved-from objects except to assign/destroy."},
        ],
        exercise={
            "description": "move v1 to v2, print v2.size().",
            "starter_code": (
                """
#include <iostream>
#include <vector>
#include <utility>
using namespace std;
int main() {
    vector<int> v1 = {1, 2, 3};
    // TODO vector<int> v2 = move(v1);
    // TODO cout << v2.size()
    return 0;
}
""",
            ),
            "hints": "vector<int> v2 = move(v1);\ncout << v2.size() << \"\\n\";",
            "expected_output": "3",
        },
        quiz={
            "question": "std::move transfers?",
            "options": [
                "ownership",
                "copies",
                "deletes",
                "locks",
            ],
            "correct": 0,
            "explanation": "move transfers resources efficiently.",
        },
        key_takeaways=[
            "move transfers ownership",
            "Include <utility>",
            "don't use moved-from",
        ],
            next_steps="C++ fundamentals complete.",
        ),
        _lesson(
            lesson_id="cpp-l14-06",
            theory=(
                "The STL (Standard Template Library) provides containers, algorithms, and iterators. Containers: vector, list, map, set. Algorithms: sort, find, copy.",
            ),
            analogy=(
                "STL is like a toolbox of ready-to-use data structures and algorithms.",
            ),
            sections=[
            {
                "heading": "STL overview",
                "body": (
                    "vector<int> v;\nsort(v.begin(), v.end());",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <vector>
#include <algorithm>
using namespace std;
int main() {
    vector<int> v = {3, 1, 2};
    sort(v.begin(), v.end());
    cout << v[0] << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Mixing container types", "fix": 
"Keep algorithms generic with iterators."},
        ],
        exercise={
            "description": "vector sort, print first element.",
            "starter_code": (
                """
#include <iostream>
#include <vector>
#include <algorithm>
using namespace std;
int main() {
    vector<int> v = {3, 1, 2};
    // TODO sort
    // TODO cout << v[0]
    return 0;
}
""",
            ),
            "hints": "sort(v.begin(), v.end());\ncout << v[0] << \"\\n\";",
            "expected_output": "1",
        },
        quiz={
            "question": "STL provides?",
            "options": [
                "containers and algorithms",
                "only loops",
                "only classes",
                "only macros",
            ],
            "correct": 0,
            "explanation": "STL has containers, algorithms, iterators.",
        },
        key_takeaways=[
            "STL containers + algorithms",
            "iterators connect them",
            "generic and reusable",
        ],
            next_steps="C++ fundamentals complete.",
        ),
        _lesson(
            lesson_id="cpp-l14-07",
            theory=(
                "A struct in C++ is like a class but members are public by default. Use struct for plain data.",
            ),
            analogy=(
                "struct is like a class with the door open \u2014 everything public by default.",
            ),
            sections=[
            {
                "heading": "struct vs class",
                "body": (
                    "struct Point { int x, y; };",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
using namespace std;
struct Point { int x, y; };
int main() {
    Point p;
    p.x = 3; p.y = 4;
    cout << p.x << "," << p.y << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Confusing struct default visibility", "fix": 
"struct = public default, class = private default."},
        ],
        exercise={
            "description": "struct Point {x,y}, set and print.",
            "starter_code": (
                """
#include <iostream>
using namespace std;
struct Point { int x, y; };
int main() {
    Point p;
    // TODO p.x=3; p.y=4;
    // TODO cout
    return 0;
}
""",
            ),
            "hints": "p.x = 3; p.y = 4;\ncout << p.x << \",\" << p.y << \"\\n\";",
            "expected_output": "3,4",
        },
        quiz={
            "question": "struct default visibility?",
            "options": [
                "public",
                "private",
                "protected",
                "internal",
            ],
            "correct": 0,
            "explanation": "struct members are public by default.",
        },
        key_takeaways=[
            "struct = public default",
            "class = private default",
            "struct for plain data",
        ],
            next_steps="C++ fundamentals complete.",
        ),
        _lesson(
            lesson_id="cpp-l14-08",
            theory=(
                "The this pointer with const: const member functions can only call other const methods. Enforces const-correctness.",
            ),
            analogy=(
                "const-correctness is like a contract \u2014 read-only methods stay read-only.",
            ),
            sections=[
            {
                "heading": "const correctness",
                "body": (
                    "void setX(int v) { x = v; }\nvoid getX() const { return x; }",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
using namespace std;
class Box { int x = 0; public: void setX(int v) { x = v; } int getX() const { return x; } };
int main() {
    const Box b;
    // b.setX(5);  // error
    cout << b.getX() << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Calling non-const method on const object", "fix": 
"Only const methods callable on const objects."},
        ],
        exercise={
            "description": "Box with setX and const getX, call getX on const Box.",
            "starter_code": (
                """
#include <iostream>
using namespace std;
class Box { int x = 0; public: void setX(int v) { x = v; } int getX() { /* TODO */ } };
int main() {
    const Box b;
    cout << b.getX() << "\n";
    return 0;
}
""",
            ),
            "hints": "int getX() const { return x; }\ncout << b.getX() << \"\\n\";",
            "expected_output": "0",
        },
        quiz={
            "question": "const method calls?",
            "options": [
                "only const methods",
                "any method",
                "no methods",
                "static only",
            ],
            "correct": 0,
            "explanation": "const methods can only call other const methods.",
        },
        key_takeaways=[
            "const-correctness",
            "const methods callable on const objects",
            "enforces read-only",
        ],
            next_steps="C++ fundamentals complete.",
        ),
        _lesson(
            lesson_id="cpp-l15-01",
            theory=(
                "std::shared_ptr from <memory> allows shared ownership. Multiple shared_ptrs can own the same resource; it's freed when the last one is destroyed. Use make_shared<T>().",
            ),
            analogy=(
                "shared_ptr is like a shared ownership club \u2014 resource freed when the last member leaves.",
            ),
            sections=[
            {
                "heading": "std::shared_ptr",
                "body": (
                    "auto p = make_shared<int>(42);\nauto q = p;  // shared\ncout << *p << *q;",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <memory>
using namespace std;
int main() {
    auto p = make_shared<int>(42);
    auto q = p;
    cout << *p << " " << *q << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Circular references cause leaks", "fix": 
"Use weak_ptr to break cycles."},
        ],
        exercise={
            "description": "make_shared<int>(42), share with q, print both.",
            "starter_code": (
                """
#include <iostream>
#include <memory>
using namespace std;
int main() {
    auto p = make_shared<int>(42);
    // TODO auto q = p;
    // TODO cout << *p << *q
    return 0;
}
""",
            ),
            "hints": "auto q = p;\ncout << *p << \" \" << *q << \"\\n\";",
            "expected_output": "42 42",
        },
        quiz={
            "question": "shared_ptr frees resource when?",
            "options": [
                "last owner destroyed",
                "immediately",
                "never",
                "manually",
            ],
            "correct": 0,
            "explanation": "Reference counting \u2014 freed at last owner.",
        },
        key_takeaways=[
            "shared ownership",
            "make_shared<T>()",
            "use weak_ptr for cycles",
        ],
            next_steps="Learn weak_ptr next.",
        ),
        _lesson(
            lesson_id="cpp-l15-02",
            theory=(
                "std::weak_ptr observes a shared_ptr without owning. Breaks reference cycles. Use lock() to get a shared_ptr temporarily.",
            ),
            analogy=(
                "weak_ptr is like a guest pass \u2014 can visit but doesn't own the house.",
            ),
            sections=[
            {
                "heading": "std::weak_ptr",
                "body": (
                    "weak_ptr<int> w = p;\nif (auto s = w.lock()) cout << *s;",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <memory>
using namespace std;
int main() {
    auto p = make_shared<int>(42);
    weak_ptr<int> w = p;
    if (auto s = w.lock()) cout << *s << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Calling lock on expired weak_ptr", "fix": 
"lock() returns empty shared_ptr if expired."},
        ],
        exercise={
            "description": "weak_ptr<int> w = p, lock and print.",
            "starter_code": (
                """
#include <iostream>
#include <memory>
using namespace std;
int main() {
    auto p = make_shared<int>(42);
    weak_ptr<int> w = p;
    // TODO if (auto s = w.lock()) cout
    return 0;
}
""",
            ),
            "hints": "if (auto s = w.lock()) cout << *s << \"\\n\";",
            "expected_output": "42",
        },
        quiz={
            "question": "weak_ptr lock returns?",
            "options": [
                "shared_ptr",
                "raw pointer",
                "bool",
                "int",
            ],
            "correct": 0,
            "explanation": "lock() returns a shared_ptr (empty if expired).",
        },
        key_takeaways=[
            "weak_ptr observes, doesn't own",
            "lock() to access",
            "breaks cycles",
        ],
            next_steps="Learn constexpr next.",
        ),
        _lesson(
            lesson_id="cpp-l15-03",
            theory=(
                "constexpr evaluates at compile time. constexpr int x = 42; constexpr functions run at compile time when given constant arguments.",
            ),
            analogy=(
                "constexpr is like pre-baking a cake before the party \u2014 done ahead of time.",
            ),
            sections=[
            {
                "heading": "constexpr",
                "body": (
                    "constexpr int sq(int x) { return x*x; }\nconstexpr int r = sq(5);  // 25, compile time",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
using namespace std;
constexpr int sq(int x) { return x * x; }
int main() {
    constexpr int r = sq(5);
    cout << r << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Using non-constexpr function in constexpr", "fix": 
"constexpr function body must be limited (C++14 relaxed)."},
        ],
        exercise={
            "description": "constexpr sq(int), constexpr int r = sq(5), print.",
            "starter_code": (
                """
#include <iostream>
using namespace std;
constexpr int sq(int x) { /* TODO */ }
int main() {
    constexpr int r = sq(5);
    cout << r << "\n";
    return 0;
}
""",
            ),
            "hints": "return x * x;\ncout << r << \"\\n\";",
            "expected_output": "25",
        },
        quiz={
            "question": "constexpr evaluates at?",
            "options": [
                "compile time",
                "runtime",
                "load time",
                "never",
            ],
            "correct": 0,
            "explanation": "constexpr is evaluated at compile time.",
        },
        key_takeaways=[
            "compile-time evaluation",
            "constexpr functions",
            "no runtime cost",
        ],
            next_steps="Learn auto next.",
        ),
        _lesson(
            lesson_id="cpp-l15-04",
            theory=(
                "auto deduces the type from the initializer: auto x = 42; (int), auto s = \"hi\"; (const char*). Reduces verbosity with complex types.",
            ),
            analogy=(
                "auto is like a type detective \u2014 figures out the type from the value.",
            ),
            sections=[
            {
                "heading": "auto type deduction",
                "body": (
                    "auto x = 42;\nauto v = vector<int>{1,2,3};",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <vector>
using namespace std;
int main() {
    auto x = 42;
    auto v = vector<int>{1, 2, 3};
    cout << x << " " << v.size() << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"auto requires initializer", "fix": 
"Always initialize auto variables."},
        ],
        exercise={
            "description": "auto x = 42, auto v = vector, print.",
            "starter_code": (
                """
#include <iostream>
#include <vector>
using namespace std;
int main() {
    auto x = 42;
    auto v = vector<int>{1, 2, 3};
    // TODO cout
    return 0;
}
""",
            ),
            "hints": "cout << x << \" \" << v.size() << \"\\n\";",
            "expected_output": "42 3",
        },
        quiz={
            "question": "auto needs?",
            "options": [
                "initializer",
                "type name",
                "pointer",
                "reference",
            ],
            "correct": 0,
            "explanation": "auto deduces type from initializer (required).",
        },
        key_takeaways=[
            "auto deduces from initializer",
            "must initialize",
            "less verbose",
        ],
            next_steps="Learn range-based for next.",
        ),
        _lesson(
            lesson_id="cpp-l15-05",
            theory=(
                "Range-based for loops iterate over containers: for (auto x : v) { ... }. Cleaner than index loops.",
            ),
            analogy=(
                "Range-based for is like walking through a list item by item.",
            ),
            sections=[
            {
                "heading": "Range-based for",
                "body": (
                    "for (int x : v) cout << x << \" \";",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <vector>
using namespace std;
int main() {
    vector<int> v = {1, 2, 3};
    for (int x : v) cout << x << " ";
    cout << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Modifying elements needs reference", "fix": 
"Use auto& x to modify elements."},
        ],
        exercise={
            "description": "vector {1,2,3}, range-for print.",
            "starter_code": (
                """
#include <iostream>
#include <vector>
using namespace std;
int main() {
    vector<int> v = {1, 2, 3};
    // TODO for loop
    return 0;
}
""",
            ),
            "hints": "for (int x : v) cout << x << \" \";\ncout << \"\\n\";",
            "expected_output": "1 2 3",
        },
        quiz={
            "question": "Range-based for syntax?",
            "options": [
                "for (x : v)",
                "for (auto x : v)",
                "for each",
                "forall",
            ],
            "correct": 1,
            "explanation": "for (declaration : container).",
        },
        key_takeaways=[
            "cleaner iteration",
            "use auto& to modify",
            "works on containers",
        ],
            next_steps="Learn structured bindings next.",
        ),
        _lesson(
            lesson_id="cpp-l15-06",
            theory=(
                "Structured bindings (C++17) unpack pairs/tuples: auto [a, b] = p; or auto [a, b] = mypair;",
            ),
            analogy=(
                "Structured bindings are like unpacking a suitcase \u2014 each item to its own variable.",
            ),
            sections=[
            {
                "heading": "Structured bindings",
                "body": (
                    "auto [name, age] = make_pair(string(\"Ada\"), 30);",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <utility>
#include <string>
using namespace std;
int main() {
    auto p = make_pair(string("Ada"), 30);
    auto [name, age] = p;
    cout << name << " " << age << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"C++17 required", "fix": 
"Compile with -std=c++17."},
        ],
        exercise={
            "description": "pair, structured binding auto [name, age], print.",
            "starter_code": (
                """
#include <iostream>
#include <utility>
#include <string>
using namespace std;
int main() {
    auto p = make_pair(string("Ada"), 30);
    // TODO auto [name, age] = p;
    // TODO cout
    return 0;
}
""",
            ),
            "hints": "auto [name, age] = p;\ncout << name << \" \" << age << \"\\n\";",
            "expected_output": "Ada 30",
        },
        quiz={
            "question": "Structured bindings need?",
            "options": [
                "C++17",
                "C++11",
                "C99",
                "Java",
            ],
            "correct": 0,
            "explanation": "Structured bindings are C++17.",
        },
        key_takeaways=[
            "unpack pair/tuple",
            "auto [a, b] = p",
            "C++17",
        ],
            next_steps="Learn tuple next.",
        ),
        _lesson(
            lesson_id="cpp-l15-07",
            theory=(
                "std::tuple from <tuple> holds fixed-size heterogeneous collection. make_tuple, get<0>, get<1>.",
            ),
            analogy=(
                "tuple is like a labeled multi-slot box for mixed types.",
            ),
            sections=[
            {
                "heading": "std::tuple",
                "body": (
                    "tuple<int, string, double> t = make_tuple(1, \"hi\", 3.14);\ncout << get<0>(t);",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <tuple>
#include <string>
using namespace std;
int main() {
    auto t = make_tuple(1, string("hi"), 3.14);
    cout << get<0>(t) << " " << get<1>(t) << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"get index out of range", "fix": 
"get<N> must be < tuple size."},
        ],
        exercise={
            "description": "make_tuple(1, \"hi\", 3.14), print get<0> and get<1>.",
            "starter_code": (
                """
#include <iostream>
#include <tuple>
#include <string>
using namespace std;
int main() {
    auto t = make_tuple(1, string("hi"), 3.14);
    // TODO cout << get<0>(t) << get<1>(t)
    return 0;
}
""",
            ),
            "hints": "cout << get<0>(t) << \" \" << get<1>(t) << \"\\n\";",
            "expected_output": "1 hi",
        },
        quiz={
            "question": "tuple get index starts at?",
            "options": [
                "0",
                "1",
                "any",
                "last",
            ],
            "correct": 0,
            "explanation": "get<0> is the first element.",
        },
        key_takeaways=[
            "tuple heterogeneous fixed-size",
            "get<N> to access",
            "make_tuple to create",
        ],
            next_steps="Learn string_view next.",
        ),
        _lesson(
            lesson_id="cpp-l15-08",
            theory=(
                "std::string_view from <string_view> is a non-owning view of a string. Read-only, no allocation.",
            ),
            analogy=(
                "string_view is like a window into a string \u2014 no copy, just reference.",
            ),
            sections=[
            {
                "heading": "std::string_view",
                "body": (
                    "string_view sv = \"hello\";\ncout << sv.size();",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <string_view>
using namespace std;
int main() {
    string_view sv = "hello";
    cout << sv.size() << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"string_view outliving its source", "fix": 
"Ensure the underlying string lives longer than the view."},
        ],
        exercise={
            "description": "string_view sv = \"hello\", print size.",
            "starter_code": (
                """
#include <iostream>
#include <string_view>
using namespace std;
int main() {
    string_view sv = "hello";
    // TODO cout << sv.size()
    return 0;
}
""",
            ),
            "hints": "cout << sv.size() << \"\\n\";",
            "expected_output": "5",
        },
        quiz={
            "question": "string_view owns?",
            "options": [
                "nothing",
                "the string",
                "a copy",
                "memory",
            ],
            "correct": 0,
            "explanation": "string_view is non-owning.",
        },
        key_takeaways=[
            "non-owning view",
            "no allocation",
            "watch lifetime",
        ],
            next_steps="Learn filesystem next.",
        ),
        _lesson(
            lesson_id="cpp-l16-01",
            theory=(
                "std::filesystem from <filesystem> (C++17) manipulates paths and files: current_path, exists, create_directory, iterate directory.",
            ),
            analogy=(
                "filesystem is like a file manager API for your program.",
            ),
            sections=[
            {
                "heading": "std::filesystem",
                "body": (
                    "if (exists(\"data.txt\")) cout << \"found\\n\";",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <filesystem>
using namespace std;
int main() {
    if (filesystem::exists("data.txt")) cout << "found\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Forgetting <filesystem> or linker flag", "fix": 
"Include <filesystem>, may need -lstdc++fs."},
        ],
        exercise={
            "description": "Check exists(\"data.txt\"), print found.",
            "starter_code": (
                """
#include <iostream>
#include <filesystem>
using namespace std;
int main() {
    // TODO if (filesystem::exists("data.txt"))
    return 0;
}
""",
            ),
            "hints": "if (filesystem::exists(\"data.txt\")) cout << \"found\\n\";",
            "expected_output": "(found or nothing)",
        },
        quiz={
            "question": "filesystem header?",
            "options": [
                "<filesystem>",
                "<fs>",
                "<file>",
                "<sys>",
            ],
            "correct": 0,
            "explanation": "<filesystem> is the header.",
        },
        key_takeaways=[
            "path and file operations",
            "exists/create_directory",
            "C++17",
        ],
            next_steps="Learn threading next.",
        ),
        _lesson(
            lesson_id="cpp-l16-02",
            theory=(
                "std::thread from <thread> runs a function concurrently. t.join() waits for completion. Pass callable and args.",
            ),
            analogy=(
                "A thread is like hiring an assistant to work alongside you.",
            ),
            sections=[
            {
                "heading": "std::thread",
                "body": (
                    "thread t([]{ cout << \"hi\\n\" });\nt.join();",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <thread>
using namespace std;
int main() {
    thread t([]{ cout << "thread\n"; });
    t.join();
    cout << "main\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Forgetting join or detach", "fix": 
"Join or detach every thread before it's destroyed."},
        ],
        exercise={
            "description": "thread with lambda, join, print.",
            "starter_code": (
                """
#include <iostream>
#include <thread>
using namespace std;
int main() {
    thread t([]{ /* TODO */ });
    // TODO t.join();
    return 0;
}
""",
            ),
            "hints": "cout << \"thread\\n\";\nt.join();\ncout << \"main\\n\";",
            "expected_output": "thread\nmain",
        },
        quiz={
            "question": "Before thread destruction,?",
            "options": [
                "join or detach",
                "delete",
                "sleep",
                "nothing",
            ],
            "correct": 0,
            "explanation": "Join or detach to avoid terminate().",
        },
        key_takeaways=[
            "thread runs callable",
            "join/detach required",
            "Include <thread>",
        ],
            next_steps="Learn mutex next.",
        ),
        _lesson(
            lesson_id="cpp-l16-03",
            theory=(
                "std::mutex from <mutex> protects shared data. lock/unlock manually, or use lock_guard for RAII.",
            ),
            analogy=(
                "mutex is like a bathroom key \u2014 only one person uses the resource at a time.",
            ),
            sections=[
            {
                "heading": "std::mutex",
                "body": (
                    "mutex m;\nm.lock();\n// critical section\nm.unlock();",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <mutex>
using namespace std;
mutex m;
int main() {
    m.lock();
    cout << "locked\n";
    m.unlock();
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Forgetting to unlock", "fix": 
"Use lock_guard for automatic unlock."},
        ],
        exercise={
            "description": "mutex m, lock, print, unlock.",
            "starter_code": (
                """
#include <iostream>
#include <mutex>
using namespace std;
mutex m;
int main() {
    // TODO m.lock(); cout; m.unlock();
    return 0;
}
""",
            ),
            "hints": "m.lock();\ncout << \"locked\\n\";\nm.unlock();",
            "expected_output": "locked",
        },
        quiz={
            "question": "mutex purpose?",
            "options": [
                "protect shared data",
                "sort data",
                "allocate memory",
                "print",
            ],
            "correct": 0,
            "explanation": "mutex protects shared data from concurrent access.",
        },
        key_takeaways=[
            "protect shared data",
            "lock/unlock",
            "prefer lock_guard",
        ],
            next_steps="Learn lock_guard next.",
        ),
        _lesson(
            lesson_id="cpp-l16-04",
            theory=(
                "std::lock_guard from <mutex> locks in constructor, unlocks in destructor. RAII for mutexes.",
            ),
            analogy=(
                "lock_guard is like an auto-locking door \u2014 locks on entry, unlocks on exit.",
            ),
            sections=[
            {
                "heading": "std::lock_guard",
                "body": (
                    "lock_guard<mutex> guard(m);",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <mutex>
using namespace std;
mutex m;
int main() {
    lock_guard<mutex> guard(m);
    cout << "guarded\n";
    return 0;  // auto-unlock
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Manually unlocking lock_guard", "fix": 
"Never manually unlock a lock_guard."},
        ],
        exercise={
            "description": "lock_guard<mutex> guard(m), print guarded.",
            "starter_code": (
                """
#include <iostream>
#include <mutex>
using namespace std;
mutex m;
int main() {
    // TODO lock_guard<mutex> guard(m);
    // TODO cout
    return 0;
}
""",
            ),
            "hints": "lock_guard<mutex> guard(m);\ncout << \"guarded\\n\";",
            "expected_output": "guarded",
        },
        quiz={
            "question": "lock_guard unlocks?",
            "options": [
                "in destructor",
                "manually",
                "never",
                "at return only",
            ],
            "correct": 0,
            "explanation": "Destructor unlocks automatically.",
        },
        key_takeaways=[
            "RAII mutex",
            "auto unlock",
            "no manual unlock",
        ],
            next_steps="Learn atomic next.",
        ),
        _lesson(
            lesson_id="cpp-l16-05",
            theory=(
                "std::atomic from <atomic> provides lock-free thread-safe operations. atomic<int> with ++, load, store.",
            ),
            analogy=(
                "atomic is like an indivisible operation \u2014 no intermediate state visible.",
            ),
            sections=[
            {
                "heading": "std::atomic",
                "body": (
                    "atomic<int> counter(0);\ncounter++;\ncout << counter.load();",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <atomic>
using namespace std;
int main() {
    atomic<int> counter(0);
    counter++;
    cout << counter.load() << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Assuming atomic makes complex ops safe", "fix": 
"Only single operations are atomic; compounds need care."},
        ],
        exercise={
            "description": "atomic<int> counter(0), counter++, print load.",
            "starter_code": (
                """
#include <iostream>
#include <atomic>
using namespace std;
int main() {
    atomic<int> counter(0);
    // TODO counter++; cout << counter.load()
    return 0;
}
""",
            ),
            "hints": "counter++;\ncout << counter.load() << \"\\n\";",
            "expected_output": "1",
        },
        quiz={
            "question": "atomic provides?",
            "options": [
                "lock-free thread safety",
                "sorting",
                "memory alloc",
                "IO",
            ],
            "correct": 0,
            "explanation": "atomic gives lock-free thread-safe access.",
        },
        key_takeaways=[
            "lock-free thread-safe",
            "single ops atomic",
            "Include <atomic>",
        ],
            next_steps="C++ fundamentals complete.",
        ),
        _lesson(
            lesson_id="cpp-l16-06",
            theory=(
                "constexpr if (C++17) compiles only the taken branch. if constexpr (cond) { ... } else { ... }. Great for templates.",
            ),
            analogy=(
                "constexpr if is like choosing a path at compile time \u2014 unused branch is discarded.",
            ),
            sections=[
            {
                "heading": "constexpr if",
                "body": (
                    "if constexpr (std::is_integral_v<T>) { return x + 1; }",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <type_traits>
using namespace std;
template <typename T> T f(T x) {
    if constexpr (is_integral_v<T>) return x + 1;
    else return x;
}
int main() {
    cout << f(5) << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Using runtime values in constexpr if", "fix": 
"Condition must be compile-time constant."},
        ],
        exercise={
            "description": "template f with constexpr if, print f(5).",
            "starter_code": (
                """
#include <iostream>
#include <type_traits>
using namespace std;
template <typename T> T f(T x) {
    // TODO if constexpr
    return x;
}
int main() {
    cout << f(5) << "\n";
    return 0;
}
""",
            ),
            "hints": "if constexpr (is_integral_v<T>) return x + 1;\nelse return x;\ncout << f(5) << \"\\n\";",
            "expected_output": "6",
        },
        quiz={
            "question": "constexpr if condition?",
            "options": [
                "compile-time",
                "runtime",
                "random",
                "always true",
            ],
            "correct": 0,
            "explanation": "constexpr if condition evaluated at compile time.",
        },
        key_takeaways=[
            "compile-time branch selection",
            "unused branch discarded",
            "C++17",
        ],
            next_steps="Learn fold expressions next.",
        ),
        _lesson(
            lesson_id="cpp-l16-07",
            theory=(
                "Fold expressions (C++17) reduce parameter packs: (args + ...) sums all arguments.",
            ),
            analogy=(
                "Fold expressions are like folding a paper strip \u2014 combine all into one.",
            ),
            sections=[
            {
                "heading": "Fold expressions",
                "body": (
                    "template <typename... Args> auto sum(Args... args) { return (args + ...); }",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
using namespace std;
template <typename... Args> auto sum(Args... args) { return (args + ...); }
int main() {
    cout << sum(1, 2, 3, 4) << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Empty pack with some folds", "fix": 
"Use (args + ...) with default for empty."},
        ],
        exercise={
            "description": "sum(1,2,3,4) with fold, print.",
            "starter_code": (
                """
#include <iostream>
using namespace std;
template <typename... Args> auto sum(Args... args) { /* TODO */ }
int main() {
    cout << sum(1, 2, 3, 4) << "\n";
    return 0;
}
""",
            ),
            "hints": "return (args + ...);\ncout << sum(1, 2, 3, 4) << \"\\n\";",
            "expected_output": "10",
        },
        quiz={
            "question": "Fold expression combines?",
            "options": [
                "parameter pack",
                "single value",
                "array",
                "loop",
            ],
            "correct": 0,
            "explanation": "Folds reduce a parameter pack with an operator.",
        },
        key_takeaways=[
            "reduce parameter pack",
            "(args + ...)",
            "C++17",
        ],
            next_steps="Learn standard algorithms next.",
        ),
        _lesson(
            lesson_id="cpp-l16-08",
            theory=(
                "The C++ standard library provides <numeric> for accumulate, <iterator> for begin/end. accumulate(v.begin(), v.end(), 0) sums a vector.",
            ),
            analogy=(
                "Standard algorithms are like ready-made building blocks.",
            ),
            sections=[
            {
                "heading": "Standard algorithms",
                "body": (
                    "accumulate(v.begin(), v.end(), 0);",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <vector>
#include <numeric>
using namespace std;
int main() {
    vector<int> v = {1, 2, 3, 4};
    cout << accumulate(v.begin(), v.end(), 0) << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Wrong initial value type", "fix": 
"Initial value type determines result type."},
        ],
        exercise={
            "description": "accumulate {1,2,3,4}, print sum.",
            "starter_code": (
                """
#include <iostream>
#include <vector>
#include <numeric>
using namespace std;
int main() {
    vector<int> v = {1, 2, 3, 4};
    // TODO cout << accumulate
    return 0;
}
""",
            ),
            "hints": "cout << accumulate(v.begin(), v.end(), 0) << \"\\n\";",
            "expected_output": "10",
        },
        quiz={
            "question": "accumulate header?",
            "options": [
                "<numeric>",
                "<math>",
                "<sum>",
                "<total>",
            ],
            "correct": 0,
            "explanation": "<numeric> provides accumulate.",
        },
        key_takeaways=[
            "accumulate sums range",
            "Include <numeric>",
            "initial value sets type",
        ],
            next_steps="C++ fundamentals complete.",
        ),
        _lesson(
            lesson_id="cpp-l16-09",
            theory=(
                "std::find from <algorithm> searches for a value: find(v.begin(), v.end(), val). Returns end() if not found.",
            ),
            analogy=(
                "find is like searching a list item by item.",
            ),
            sections=[
            {
                "heading": "std::find",
                "body": (
                    "auto it = find(v.begin(), v.end(), 3);",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <vector>
#include <algorithm>
using namespace std;
int main() {
    vector<int> v = {1, 2, 3, 4};
    auto it = find(v.begin(), v.end(), 3);
    cout << (it != v.end() ? *it : -1) << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Dereferencing end() iterator", "fix": 
"Check it != v.end() before dereferencing."},
        ],
        exercise={
            "description": "find 3 in {1,2,3,4}, print it or -1.",
            "starter_code": (
                """
#include <iostream>
#include <vector>
#include <algorithm>
using namespace std;
int main() {
    vector<int> v = {1, 2, 3, 4};
    // TODO auto it = find(...)
    // TODO cout
    return 0;
}
""",
            ),
            "hints": "auto it = find(v.begin(), v.end(), 3);\ncout << (it != v.end() ? *it : -1) << \"\\n\";",
            "expected_output": "3",
        },
        quiz={
            "question": "find returns end() when?",
            "options": [
                "not found",
                "found",
                "always",
                "never",
            ],
            "correct": 0,
            "explanation": "end() means not found.",
        },
        key_takeaways=[
            "find searches range",
            "check end()",
            "Include <algorithm>",
        ],
            next_steps="Learn transform next.",
        ),
        _lesson(
            lesson_id="cpp-l16-10",
            theory=(
                "std::transform from <algorithm> applies an operation to each element: transform(in.begin(), in.end(), out.begin(), op).",
            ),
            analogy=(
                "transform is like applying a filter to every item.",
            ),
            sections=[
            {
                "heading": "std::transform",
                "body": (
                    "transform(v.begin(), v.end(), v.begin(), [](int x){ return x*2; });",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <vector>
#include <algorithm>
using namespace std;
int main() {
    vector<int> v = {1, 2, 3};
    transform(v.begin(), v.end(), v.begin(), [](int x){ return x * 2; });
    for (int x : v) cout << x << " ";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Output range too small", "fix": 
"Ensure output range fits results."},
        ],
        exercise={
            "description": "transform double each element, print.",
            "starter_code": (
                """
#include <iostream>
#include <vector>
#include <algorithm>
using namespace std;
int main() {
    vector<int> v = {1, 2, 3};
    // TODO transform
    // TODO print
    return 0;
}
""",
            ),
            "hints": "transform(v.begin(), v.end(), v.begin(), [](int x){ return x * 2; });\nfor (int x : v) cout << x << \" \";",
            "expected_output": "2 4 6",
        },
        quiz={
            "question": "transform applies?",
            "options": [
                "operation to each element",
                "sorts",
                "finds min",
                "counts",
            ],
            "correct": 0,
            "explanation": "transform applies an operation to each element.",
        },
        key_takeaways=[
            "transform applies operation",
            "output range sized",
            "Include <algorithm>",
        ],
            next_steps="Learn unordered_map next.",
        ),
        _lesson(
            lesson_id="cpp-l16-11",
            theory=(
                "std::unordered_map from <unordered_map> is a hash map \u2014 average O(1) insert/lookup, unordered.",
            ),
            analogy=(
                "unordered_map is like a hash table \u2014 fast lookups by key.",
            ),
            sections=[
            {
                "heading": "std::unordered_map",
                "body": (
                    "unordered_map<string, int> m;\nm[\"a\"] = 1;\ncout << m[\"a\"];",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <unordered_map>
#include <string>
using namespace std;
int main() {
    unordered_map<string, int> m;
    m["a"] = 1;
    m["b"] = 2;
    cout << m["a"] << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Hash collisions degrade performance", "fix": 
"Use good hash or switch to map for ordering."},
        ],
        exercise={
            "description": "unordered_map a=1, b=2, print m[\"a\"].",
            "starter_code": (
                """
#include <iostream>
#include <unordered_map>
#include <string>
using namespace std;
int main() {
    unordered_map<string, int> m;
    // TODO m["a"]=1; m["b"]=2;
    // TODO cout
    return 0;
}
""",
            ),
            "hints": "m[\"a\"] = 1; m[\"b\"] = 2;\ncout << m[\"a\"] << \"\\n\";",
            "expected_output": "1",
        },
        quiz={
            "question": "unordered_map average lookup?",
            "options": [
                "O(1)",
                "O(n)",
                "O(log n)",
                "O(n\u00b2)",
            ],
            "correct": 0,
            "explanation": "Average O(1) for unordered_map.",
        },
        key_takeaways=[
            "hash map average O(1)",
            "no ordering",
            "Include <unordered_map>",
        ],
            next_steps="Learn unordered_set next.",
        ),
        _lesson(
            lesson_id="cpp-l16-12",
            theory=(
                "std::unordered_set from <unordered_set> stores unique elements with O(1) average insert/lookup.",
            ),
            analogy=(
                "unordered_set is like a hash set \u2014 unique items, fast checks.",
            ),
            sections=[
            {
                "heading": "std::unordered_set",
                "body": (
                    "unordered_set<int> s;\ns.insert(5);\ns.insert(5);\ncout << s.size();  // 1",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <unordered_set>
using namespace std;
int main() {
    unordered_set<int> s;
    s.insert(5);
    s.insert(5);
    s.insert(3);
    cout << s.size() << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Assuming duplicates allowed", "fix": 
"set/unordered_set store unique elements."},
        ],
        exercise={
            "description": "unordered_set insert 5,5,3, print size.",
            "starter_code": (
                """
#include <iostream>
#include <unordered_set>
using namespace std;
int main() {
    unordered_set<int> s;
    // TODO insert 5, 5, 3
    // TODO cout << s.size()
    return 0;
}
""",
            ),
            "hints": "s.insert(5); s.insert(5); s.insert(3);\ncout << s.size() << \"\\n\";",
            "expected_output": "2",
        },
        quiz={
            "question": "unordered_set unique?",
            "options": [
                "yes",
                "no",
                "only ints",
                "always sorted",
            ],
            "correct": 0,
            "explanation": "unordered_set stores unique elements.",
        },
        key_takeaways=[
            "unique elements",
            "average O(1)",
            "Include <unordered_set>",
        ],
            next_steps="Learn deque next.",
        ),
        _lesson(
            lesson_id="cpp-l16-13",
            theory=(
                "std::deque from <deque> is double-ended queue \u2014 push/pop both ends. push_front, push_back, pop_front, pop_back.",
            ),
            analogy=(
                "deque is like a line where you can join or leave from either end.",
            ),
            sections=[
            {
                "heading": "std::deque",
                "body": (
                    "deque<int> d;\nd.push_back(1);\nd.push_front(0);\ncout << d.front();",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <deque>
using namespace std;
int main() {
    deque<int> d;
    d.push_back(1);
    d.push_front(0);
    cout << d.front() << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Accessing empty deque", "fix": 
"Check empty() before front/back."},
        ],
        exercise={
            "description": "deque push_back 1, push_front 0, print front.",
            "starter_code": (
                """
#include <iostream>
#include <deque>
using namespace std;
int main() {
    deque<int> d;
    d.push_back(1);
    d.push_front(0);
    // TODO cout << d.front()
    return 0;
}
""",
            ),
            "hints": "cout << d.front() << \"\\n\";",
            "expected_output": "0",
        },
        quiz={
            "question": "deque allows?",
            "options": [
                "push both ends",
                "only back",
                "only front",
                "middle only",
            ],
            "correct": 0,
            "explanation": "deque supports push/pop both ends.",
        },
        key_takeaways=[
            "double-ended queue",
            "push_front/push_back",
            "check empty()",
        ],
            next_steps="Learn list next.",
        ),
        _lesson(
            lesson_id="cpp-l16-14",
            theory=(
                "std::list from <list> is doubly-linked list \u2014 O(1) insert/erase anywhere, O(n) access. push_back, push_front, insert, erase.",
            ),
            analogy=(
                "list is like a train \u2014 easy to add/remove cars anywhere, slow to jump to a car.",
            ),
            sections=[
            {
                "heading": "std::list",
                "body": (
                    "list<int> l;\nl.push_back(2);\nl.push_front(1);\nl.push_back(3);",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <list>
using namespace std;
int main() {
    list<int> l;
    l.push_back(2);
    l.push_front(1);
    l.push_back(3);
    for (int x : l) cout << x << " ";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Random access not supported", "fix": 
"list has no operator[]; use iterators."},
        ],
        exercise={
            "description": "list push_front 1, push_back 2, push_back 3, print.",
            "starter_code": (
                """
#include <iostream>
#include <list>
using namespace std;
int main() {
    list<int> l;
    // TODO push_front 1, push_back 2, push_back 3
    // TODO print
    return 0;
}
""",
            ),
            "hints": "l.push_front(1); l.push_back(2); l.push_back(3);\nfor (int x : l) cout << x << \" \";",
            "expected_output": "1 2 3",
        },
        quiz={
            "question": "list random access?",
            "options": [
                "no",
                "yes",
                "only front",
                "only back",
            ],
            "correct": 0,
            "explanation": "list has no random access (no operator[]).",
        },
        key_takeaways=[
            "doubly-linked list",
            "O(1) insert/erase",
            "no operator[]",
        ],
            next_steps="Learn priority_queue next.",
        ),
        _lesson(
            lesson_id="cpp-l16-15",
            theory=(
                "std::priority_queue from <queue> always pops the largest element. push, pop, top, empty.",
            ),
            analogy=(
                "priority_queue is like a triage \u2014 most urgent always served first.",
            ),
            sections=[
            {
                "heading": "std::priority_queue",
                "body": (
                    "priority_queue<int> pq;\npq.push(5);\npq.push(10);\ncout << pq.top();  // 10",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <queue>
using namespace std;
int main() {
    priority_queue<int> pq;
    pq.push(5);
    pq.push(10);
    cout << pq.top() << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"priority_queue pops smallest by default", "fix": 
"It pops largest by default (max-heap)."},
        ],
        exercise={
            "description": "push 5, push 10, print top.",
            "starter_code": (
                """
#include <iostream>
#include <queue>
using namespace std;
int main() {
    priority_queue<int> pq;
    pq.push(5);
    pq.push(10);
    // TODO cout << pq.top()
    return 0;
}
""",
            ),
            "hints": "cout << pq.top() << \"\\n\";",
            "expected_output": "10",
        },
        quiz={
            "question": "priority_queue top returns?",
            "options": [
                "largest",
                "smallest",
                "first inserted",
                "last",
            ],
            "correct": 0,
            "explanation": "Default max-heap pops largest.",
        },
        key_takeaways=[
            "max-heap by default",
            "top/pop/push",
            "Include <queue>",
        ],
            next_steps="Learn bitset next.",
        ),
        _lesson(
            lesson_id="cpp-l16-16",
            theory=(
                "std::bitset from <bitset> is a fixed-size sequence of bits. bitset<8> b; b.set(3); b.test(3).",
            ),
            analogy=(
                "bitset is like a row of switches you flip individually.",
            ),
            sections=[
            {
                "heading": "std::bitset",
                "body": (
                    "bitset<8> b;\nb.set(3);\ncout << b.test(3);  // 1",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <bitset>
using namespace std;
int main() {
    bitset<8> b;
    b.set(3);
    cout << b.test(3) << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"test index out of range", "fix": 
"Index must be < bitset size."},
        ],
        exercise={
            "description": "bitset<8>, set(3), print test(3).",
            "starter_code": (
                """
#include <iostream>
#include <bitset>
using namespace std;
int main() {
    bitset<8> b;
    // TODO b.set(3); cout << b.test(3)
    return 0;
}
""",
            ),
            "hints": "b.set(3);\ncout << b.test(3) << \"\\n\";",
            "expected_output": "1",
        },
        quiz={
            "question": "bitset size?",
            "options": [
                "fixed at compile time",
                "runtime",
                "dynamic",
                "unlimited",
            ],
            "correct": 0,
            "explanation": "bitset size is fixed at compile time.",
        },
        key_takeaways=[
            "fixed-size bits",
            "set/test/flip",
            "Include <bitset>",
        ],
            next_steps="Learn fstream next.",
        ),
        _lesson(
            lesson_id="cpp-l16-17",
            theory=(
                "std::fstream from <fstream> reads/writes files: ofstream (write), ifstream (read), fstream (both).",
            ),
            analogy=(
                "fstream is like a file handle for reading and writing.",
            ),
            sections=[
            {
                "heading": "std::fstream",
                "body": (
                    "ofstream out(\"data.txt\");\nout << \"hello\\n\";\nout.close();",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <fstream>
using namespace std;
int main() {
    ofstream out("data.txt");
    out << "hello\n";
    out.close();
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Not checking if file opened", "fix": 
"Check out.is_open() or use constructor bool."},
        ],
        exercise={
            "description": "ofstream write \"hello\" to data.txt.",
            "starter_code": (
                """
#include <iostream>
#include <fstream>
using namespace std;
int main() {
    ofstream out("data.txt");
    // TODO out << "hello\n"; out.close();
    return 0;
}
""",
            ),
            "hints": "out << \"hello\\n\";\nout.close();",
            "expected_output": "(writes hello)",
        },
        quiz={
            "question": "ofstream is for?",
            "options": [
                "writing",
                "reading",
                "both",
                "deleting",
            ],
            "correct": 0,
            "explanation": "ofstream = output file stream (write).",
        },
        key_takeaways=[
            "ofstream write, ifstream read",
            "check is_open()",
            "Include <fstream>",
        ],
            next_steps="Learn exception hierarchy next.",
        ),
        _lesson(
            lesson_id="cpp-l16-18",
            theory=(
                "C++ exception hierarchy: std::exception base, derived: std::runtime_error, std::logic_error, std::out_of_range, std::invalid_argument. Throw these instead of raw ints.",
            ),
            analogy=(
                "Exception types are like error categories \u2014 pick the right one.",
            ),
            sections=[
            {
                "heading": "Exception types",
                "body": (
                    "throw std::out_of_range(\"index bad\");",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <stdexcept>
using namespace std;
int main() {
    try { throw out_of_range("bad index"); }
    catch (const exception& e) { cout << e.what() << "\n"; }
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Throwing raw types", "fix": 
"Throw std::exception derivatives, catch by const ref."},
        ],
        exercise={
            "description": "throw out_of_range, catch const exception&, print what().",
            "starter_code": (
                """
#include <iostream>
#include <stdexcept>
using namespace std;
int main() {
    try { /* TODO throw out_of_range("bad index"); */ }
    catch (const exception& e) { cout << e.what() << "\n"; }
    return 0;
}
""",
            ),
            "hints": "throw out_of_range(\"bad index\");\ncout << e.what() << \"\\n\";",
            "expected_output": "bad index",
        },
        quiz={
            "question": "Catch exception by?",
            "options": [
                "const reference",
                "value",
                "pointer",
                "nothing",
            ],
            "correct": 0,
            "explanation": "Catch by const reference to avoid slicing.",
        },
        key_takeaways=[
            "std::exception hierarchy",
            "catch const exception&",
            "e.what() message",
        ],
            next_steps="Learn RTTI next.",
        ),
        _lesson(
            lesson_id="cpp-l16-19",
            theory=(
                "typeid from <typeid> returns type information at runtime. typeid(x).name() gives type name. Requires polymorphic types for dynamic info.",
            ),
            analogy=(
                "typeid is like asking \"what type are you?\" at runtime.",
            ),
            sections=[
            {
                "heading": "typeid",
                "body": (
                    "cout << typeid(42).name();",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <typeid>
using namespace std;
int main() {
    cout << typeid(42).name() << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"typeid on non-polymorphic gives static type", "fix": 
"Use polymorphic base for dynamic type."},
        ],
        exercise={
            "description": "typeid(42).name() print.",
            "starter_code": (
                """
#include <iostream>
#include <typeinfo>
using namespace std;
int main() {
    // TODO cout << typeid(42).name()
    return 0;
}
""",
            ),
            "hints": "cout << typeid(42).name() << \"\\n\";",
            "expected_output": "(compiler type name)",
        },
        quiz={
            "question": "typeid header?",
            "options": [
                "<typeinfo>",
                "<typeid>",
                "<rtti>",
                "<type>",
            ],
            "correct": 0,
            "explanation": "<typeinfo> provides typeid.",
        },
        key_takeaways=[
            "runtime type info",
            "typeid(x).name()",
            "Include <typeinfo>",
        ],
            next_steps="Learn type traits next.",
        ),
        _lesson(
            lesson_id="cpp-l16-20",
            theory=(
                "std::is_integral_v<T> from <type_traits> is a compile-time type trait. is_integral_v<int> is true, is_integral_v<double> is false.",
            ),
            analogy=(
                "type traits are like asking questions about types at compile time.",
            ),
            sections=[
            {
                "heading": "Type traits",
                "body": (
                    "static_assert(is_integral_v<int>);",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <type_traits>
using namespace std;
int main() {
    static_assert(is_integral_v<int>);
    cout << is_integral_v<double> << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Using type traits at runtime", "fix": 
"They are compile-time only."},
        ],
        exercise={
            "description": "static_assert is_integral_v<int>, print is_integral_v<double>.",
            "starter_code": (
                """
#include <iostream>
#include <type_traits>
using namespace std;
int main() {
    // TODO static_assert
    // TODO cout << is_integral_v<double>
    return 0;
}
""",
            ),
            "hints": "static_assert(is_integral_v<int>);\ncout << is_integral_v<double> << \"\\n\";",
            "expected_output": "0",
        },
        quiz={
            "question": "type traits are?",
            "options": [
                "compile-time",
                "runtime",
                "both",
                "never",
            ],
            "correct": 0,
            "explanation": "Type traits are evaluated at compile time.",
        },
        key_takeaways=[
            "compile-time type queries",
            "static_assert",
            "Include <type_traits>",
        ],
            next_steps="C++ fundamentals complete.",
        ),
        _lesson(
            lesson_id="cpp-l16-21",
            theory=(
                "std::variant from <variant> holds one of several types. variant<int, string> v; v = 5; v = \"hi\"; std::get<int>(v) accesses.",
            ),
            analogy=(
                "variant is like a box holding one of several types at a time.",
            ),
            sections=[
            {
                "heading": "std::variant",
                "body": (
                    "variant<int, string> v;\nv = 42;\ncout << get<int>(v);",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <variant>
#include <string>
using namespace std;
int main() {
    variant<int, string> v;
    v = 42;
    cout << get<int>(v) << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"std::get wrong type throws", "fix": 
"get<T> throws bad_variant_access if wrong type."},
        ],
        exercise={
            "description": "variant<int,string>, set 42, print get<int>.",
            "starter_code": (
                """
#include <iostream>
#include <variant>
#include <string>
using namespace std;
int main() {
    variant<int, string> v;
    // TODO v = 42; cout << get<int>(v)
    return 0;
}
""",
            ),
            "hints": "v = 42;\ncout << get<int>(v) << \"\\n\";",
            "expected_output": "42",
        },
        quiz={
            "question": "variant holds?",
            "options": [
                "one of several types",
                "all types at once",
                "only int",
                "only string",
            ],
            "correct": 0,
            "explanation": "variant holds one alternative at a time.",
        },
        key_takeaways=[
            "one of several types",
            "get<T> access",
            "Include <variant>",
        ],
            next_steps="Learn optional (covered) next.",
        ),
        _lesson(
            lesson_id="cpp-l16-22",
            theory=(
                "std::span from <span> (C++20) is a non-owning view of a contiguous sequence. span<int> s(arr, n); no allocation.",
            ),
            analogy=(
                "span is like a window over an array \u2014 no copy, just reference.",
            ),
            sections=[
            {
                "heading": "std::span",
                "body": (
                    "span<int> s(arr, 3);\ncout << s[1];",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <span>
using namespace std;
int main() {
    int arr[3] = {1, 2, 3};
    span<int> s(arr, 3);
    cout << s[1] << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"span outliving its data", "fix": 
"Ensure underlying data outlives the span."},
        ],
        exercise={
            "description": "span<int> s(arr, 3), print s[1].",
            "starter_code": (
                """
#include <iostream>
#include <span>
using namespace std;
int main() {
    int arr[3] = {1, 2, 3};
    // TODO span<int> s(arr, 3); cout << s[1]
    return 0;
}
""",
            ),
            "hints": "span<int> s(arr, 3);\ncout << s[1] << \"\\n\";",
            "expected_output": "2",
        },
        quiz={
            "question": "span is?",
            "options": [
                "non-owning view",
                "owner",
                "container",
                "iterator",
            ],
            "correct": 0,
            "explanation": "span is a non-owning view.",
        },
        key_takeaways=[
            "non-owning contiguous view",
            "C++20",
            "no allocation",
        ],
            next_steps="C++ fundamentals complete.",
        ),
        _lesson(
            lesson_id="cpp-l16-23",
            theory=(
                "std::format from <format> (C++20) is type-safe formatting: format(\"{} {}\", name, age).",
            ),
            analogy=(
                "format is like printf but type-safe and extensible.",
            ),
            sections=[
            {
                "heading": "std::format",
                "body": (
                    "cout << format(\"Hello {}\", \"Ada\");",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <format>
#include <string>
using namespace std;
int main() {
    cout << format("Hello {}", "Ada") << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"format args mismatch placeholders", "fix": 
"Ensure placeholders match argument count/types."},
        ],
        exercise={
            "description": "format(\"Hello {}\", \"Ada\"), print.",
            "starter_code": (
                """
#include <iostream>
#include <format>
#include <string>
using namespace std;
int main() {
    // TODO cout << format("Hello {}", "Ada")
    return 0;
}
""",
            ),
            "hints": "cout << format(\"Hello {}\", \"Ada\") << \"\\n\";",
            "expected_output": "Hello Ada",
        },
        quiz={
            "question": "format header?",
            "options": [
                "<format>",
                "<fmt>",
                "<string>",
                "<io>",
            ],
            "correct": 0,
            "explanation": "<format> provides std::format.",
        },
        key_takeaways=[
            "type-safe formatting",
            "C++20",
            "{} placeholders",
        ],
            next_steps="C++ fundamentals complete.",
        ),
        _lesson(
            lesson_id="cpp-l16-24",
            theory=(
                "std::jthread from <thread> (C++20) automatically joins on destruction. No need to call join() manually.",
            ),
            analogy=(
                "jthread is like a thread with an auto-cleanup clause.",
            ),
            sections=[
            {
                "heading": "std::jthread",
                "body": (
                    "jthread t([]{ cout << \"hi\\n\" });  // auto-joins",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <thread>
using namespace std;
int main() {
    jthread t([]{ cout << "thread\n"; });
    cout << "main\n";
    return 0;  // t auto-joins
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Forgetting <thread> header", "fix": 
"Include <thread> for jthread."},
        ],
        exercise={
            "description": "jthread with lambda, auto-join, print.",
            "starter_code": (
                """
#include <iostream>
#include <thread>
using namespace std;
int main() {
    // TODO jthread t(...)
    // TODO cout << main
    return 0;
}
""",
            ),
            "hints": "jthread t([]{ cout << \"thread\\n\"; });\ncout << \"main\\n\";",
            "expected_output": "thread\nmain",
        },
        quiz={
            "question": "jthread auto?",
            "options": [
                "joins on destruction",
                "detaches",
                "leaks",
                "nothing",
            ],
            "correct": 0,
            "explanation": "jthread joins in destructor.",
        },
        key_takeaways=[
            "auto-joins on destruction",
            "C++20",
            "Include <thread>",
        ],
            next_steps="C++ fundamentals complete.",
        ),
        _lesson(
            lesson_id="cpp-l16-25",
            theory=(
                "std::stop_token with jthread enables cooperative cancellation. request_stop() and stop_token.",
            ),
            analogy=(
                "stop_token is like a cancel button for a thread.",
            ),
            sections=[
            {
                "heading": "std::stop_token",
                "body": (
                    "jthread t([](stop_token st){ while (!st.stop_requested()) {} });\nt.request_stop();",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <thread>
using namespace std;
int main() {
    jthread t([](stop_token st) {
        while (!st.stop_requested()) {}
    });
    t.request_stop();
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Ignoring stop_requested", "fix": 
"Check stop_token in loop for clean exit."},
        ],
        exercise={
            "description": "jthread with stop_token, request_stop.",
            "starter_code": (
                """
#include <iostream>
#include <thread>
using namespace std;
int main() {
    // TODO jthread t([](stop_token st){});
    // TODO t.request_stop()
    return 0;
}
""",
            ),
            "hints": "jthread t([](stop_token st) {\n        while (!st.stop_requested()) {}\n    });\n    t.request_stop();",
            "expected_output": "(clean exit)",
        },
        quiz={
            "question": "request_stop does?",
            "options": [
                "requests cancellation",
                "starts thread",
                "deletes thread",
                "sleeps",
            ],
            "correct": 0,
            "explanation": "request_stop() signals the thread to stop.",
        },
        key_takeaways=[
            "cooperative cancellation",
            "stop_token check",
            "C++20 jthread",
        ],
            next_steps="C++ complete.",
        ),
        _lesson(
            lesson_id="cpp-l17-01",
            theory=(
                "std::array from <array> is a fixed-size stack array: array<int, 5> a = {1,2,3,4,5}; a.size(), a[i], a.at(i).",
            ),
            analogy=(
                "array is like a fixed box \u2014 size known at compile time.",
            ),
            sections=[
            {
                "heading": "std::array",
                "body": (
                    "array<int, 5> a = {1,2,3,4,5};\ncout << a.size();  // 5",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <array>
using namespace std;
int main() {
    array<int, 5> a = {1, 2, 3, 4, 5};
    cout << a.size() << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"array size is fixed", "fix": 
"Cannot grow array after creation."},
        ],
        exercise={
            "description": "array<int,5> {1,2,3,4,5}, print size.",
            "starter_code": (
                """
#include <iostream>
#include <array>
using namespace std;
int main() {
    array<int, 5> a = {1, 2, 3, 4, 5};
    // TODO cout << a.size()
    return 0;
}
""",
            ),
            "hints": "cout << a.size() << \"\\n\";",
            "expected_output": "5",
        },
        quiz={
            "question": "array size?",
            "options": [
                "fixed",
                "dynamic",
                "growable",
                "unlimited",
            ],
            "correct": 0,
            "explanation": "std::array size is fixed at compile time.",
        },
        key_takeaways=[
            "fixed-size stack array",
            "a.size()",
            "Include <array>",
        ],
            next_steps="Learn forward_list next.",
        ),
        _lesson(
            lesson_id="cpp-l17-02",
            theory=(
                "std::forward_list from <forward_list> is a singly-linked list \u2014 only forward iteration, O(1) insert_front. push_front, insert_after, erase_after.",
            ),
            analogy=(
                "forward_list is like a train with one-way connections.",
            ),
            sections=[
            {
                "heading": "std::forward_list",
                "body": (
                    "forward_list<int> fl;\nfl.push_front(1);\nfl.push_front(0);",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <forward_list>
using namespace std;
int main() {
    forward_list<int> fl;
    fl.push_front(1);
    fl.push_front(0);
    for (int x : fl) cout << x << " ";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"No back() or push_back", "fix": 
"forward_list only supports front operations."},
        ],
        exercise={
            "description": "forward_list push_front 1, push_front 0, print.",
            "starter_code": (
                """
#include <iostream>
#include <forward_list>
using namespace std;
int main() {
    forward_list<int> fl;
    // TODO push_front 1, push_front 0
    // TODO print
    return 0;
}
""",
            ),
            "hints": "fl.push_front(1); fl.push_front(0);\nfor (int x : fl) cout << x << \" \";",
            "expected_output": "0 1",
        },
        quiz={
            "question": "forward_list direction?",
            "options": [
                "forward only",
                "both directions",
                "random",
                "none",
            ],
            "correct": 0,
            "explanation": "forward_list is singly-linked (forward only).",
        },
        key_takeaways=[
            "singly-linked list",
            "push_front O(1)",
            "no push_back",
        ],
            next_steps="Learn copy algorithm next.",
        ),
        _lesson(
            lesson_id="cpp-l17-03",
            theory=(
                "std::copy from <algorithm> copies a range: copy(src.begin(), src.end(), dest.begin()). Destination must have space.",
            ),
            analogy=(
                "copy is like photocopying a range into another.",
            ),
            sections=[
            {
                "heading": "std::copy",
                "body": (
                    "copy(v.begin(), v.end(), d.begin());",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <vector>
#include <algorithm>
using namespace std;
int main() {
    vector<int> v = {1, 2, 3};
    vector<int> d(3);
    copy(v.begin(), v.end(), d.begin());
    for (int x : d) cout << x << " ";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Destination too small", "fix": 
"Ensure dest has enough space."},
        ],
        exercise={
            "description": "copy v to d, print d.",
            "starter_code": (
                """
#include <iostream>
#include <vector>
#include <algorithm>
using namespace std;
int main() {
    vector<int> v = {1, 2, 3};
    vector<int> d(3);
    // TODO copy
    // TODO print
    return 0;
}
""",
            ),
            "hints": "copy(v.begin(), v.end(), d.begin());\nfor (int x : d) cout << x << \" \";",
            "expected_output": "1 2 3",
        },
        quiz={
            "question": "copy needs?",
            "options": [
                "dest with space",
                "sorted src",
                "unique src",
                "empty dest",
            ],
            "correct": 0,
            "explanation": "Destination must accommodate copied elements.",
        },
        key_takeaways=[
            "copy range to dest",
            "dest sized correctly",
            "Include <algorithm>",
        ],
            next_steps="Learn copy_if next.",
        ),
        _lesson(
            lesson_id="cpp-l17-04",
            theory=(
                "std::copy_if from <algorithm> copies elements matching a predicate: copy_if(v.begin(), v.end(), d.begin(), pred).",
            ),
            analogy=(
                "copy_if is like copying only the items that pass a test.",
            ),
            sections=[
            {
                "heading": "std::copy_if",
                "body": (
                    "copy_if(v.begin(), v.end(), d.begin(), [](int x){ return x % 2 == 0; });",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <vector>
#include <algorithm>
using namespace std;
int main() {
    vector<int> v = {1, 2, 3, 4};
    vector<int> d;
    copy_if(v.begin(), v.end(), back_inserter(d), [](int x){ return x % 2 == 0; });
    for (int x : d) cout << x << " ";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Using back_inserter needed for growable dest", "fix": 
"Use back_inserter(d) when dest grows."},
        ],
        exercise={
            "description": "copy_if even numbers from {1,2,3,4} to d, print.",
            "starter_code": (
                """
#include <iostream>
#include <vector>
#include <algorithm>
using namespace std;
int main() {
    vector<int> v = {1, 2, 3, 4};
    vector<int> d;
    // TODO copy_if even to d with back_inserter
    // TODO print
    return 0;
}
""",
            ),
            "hints": "copy_if(v.begin(), v.end(), back_inserter(d), [](int x){ return x % 2 == 0; });\nfor (int x : d) cout << x << \" \";",
            "expected_output": "2 4",
        },
        quiz={
            "question": "copy_if copies?",
            "options": [
                "matching elements",
                "all elements",
                "none",
                "first only",
            ],
            "correct": 0,
            "explanation": "copy_if copies elements where predicate is true.",
        },
        key_takeaways=[
            "copy_if with predicate",
            "back_inserter for growable dest",
            "Include <algorithm>",
        ],
            next_steps="Learn remove_if next.",
        ),
        _lesson(
            lesson_id="cpp-l17-05",
            theory=(
                "std::remove_if from <algorithm> moves non-matching elements forward, returns new end. Pair with erase: v.erase(remove_if(...), v.end()); \u2014 the erase-remove idiom.",
            ),
            analogy=(
                "remove_if is like marking items for removal, then erasing them.",
            ),
            sections=[
            {
                "heading": "erase-remove idiom",
                "body": (
                    "v.erase(remove_if(v.begin(), v.end(), [](int x){ return x % 2 == 0; }), v.end());",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <vector>
#include <algorithm>
using namespace std;
int main() {
    vector<int> v = {1, 2, 3, 4};
    v.erase(remove_if(v.begin(), v.end(), [](int x){ return x % 2 == 0; }), v.end());
    for (int x : v) cout << x << " ";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"remove_if alone doesn't erase", "fix": 
"Always follow with v.erase(new_end, v.end())."},
        ],
        exercise={
            "description": "erase evens from {1,2,3,4}, print v.",
            "starter_code": (
                """
#include <iostream>
#include <vector>
#include <algorithm>
using namespace std;
int main() {
    vector<int> v = {1, 2, 3, 4};
    // TODO erase remove_if evens
    // TODO print
    return 0;
}
""",
            ),
            "hints": "v.erase(remove_if(v.begin(), v.end(), [](int x){ return x % 2 == 0; }), v.end());\nfor (int x : v) cout << x << \" \";",
            "expected_output": "1 3",
        },
        quiz={
            "question": "erase-remove idiom?",
            "options": [
                "remove_if then erase",
                "erase then remove",
                "just erase",
                "just remove",
            ],
            "correct": 0,
            "explanation": "remove_if moves keepers forward, erase removes the rest.",
        },
        key_takeaways=[
            "erase-remove idiom",
            "remove_if + erase",
            "Include <algorithm>",
        ],
            next_steps="Learn is_sorted next.",
        ),
        _lesson(
            lesson_id="cpp-l17-06",
            theory=(
                "std::is_sorted from <algorithm> checks if a range is sorted: is_sorted(v.begin(), v.end()).",
            ),
            analogy=(
                "is_sorted is like checking if a row is already ordered.",
            ),
            sections=[
            {
                "heading": "std::is_sorted",
                "body": (
                    "bool s = is_sorted(v.begin(), v.end());",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <vector>
#include <algorithm>
using namespace std;
int main() {
    vector<int> v = {1, 2, 3};
    cout << is_sorted(v.begin(), v.end()) << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Assumes ascending by default", "fix": 
"Pass comparator for custom order."},
        ],
        exercise={
            "description": "is_sorted {1,2,3}, print bool.",
            "starter_code": (
                """
#include <iostream>
#include <vector>
#include <algorithm>
using namespace std;
int main() {
    vector<int> v = {1, 2, 3};
    // TODO cout << is_sorted
    return 0;
}
""",
            ),
            "hints": "cout << is_sorted(v.begin(), v.end()) << \"\\n\";",
            "expected_output": "1",
        },
        quiz={
            "question": "is_sorted returns?",
            "options": [
                "bool",
                "int",
                "iterator",
                "void",
            ],
            "correct": 0,
            "explanation": "is_sorted returns true/false.",
        },
        key_takeaways=[
            "checks sorted order",
            "bool result",
            "Include <algorithm>",
        ],
            next_steps="Learn minmax_element next.",
        ),
        _lesson(
            lesson_id="cpp-l17-07",
            theory=(
                "std::minmax_element from <algorithm> returns pair of iterators to min and max in one pass.",
            ),
            analogy=(
                "minmax_element is like finding shortest and tallest in one scan.",
            ),
            sections=[
            {
                "heading": "std::minmax_element",
                "body": (
                    "auto [mn, mx] = minmax_element(v.begin(), v.end());",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <vector>
#include <algorithm>
using namespace std;
int main() {
    vector<int> v = {3, 1, 4, 2};
    auto [mn, mx] = minmax_element(v.begin(), v.end());
    cout << *mn << " " << *mx << "\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"C++17 structured bindings", "fix": 
"Compile with -std=c++17."},
        ],
        exercise={
            "description": "minmax_element {3,1,4,2}, print min and max.",
            "starter_code": (
                """
#include <iostream>
#include <vector>
#include <algorithm>
using namespace std;
int main() {
    vector<int> v = {3, 1, 4, 2};
    // TODO auto [mn, mx] = minmax_element(...)
    // TODO cout
    return 0;
}
""",
            ),
            "hints": "auto [mn, mx] = minmax_element(v.begin(), v.end());\ncout << *mn << \" \" << *mx << \"\\n\";",
            "expected_output": "1 4",
        },
        quiz={
            "question": "minmax_element returns?",
            "options": [
                "pair of iterators",
                "single value",
                "bool",
                "vector",
            ],
            "correct": 0,
            "explanation": "pair<iterator, iterator> to min and max.",
        },
        key_takeaways=[
            "min and max in one pass",
            "pair of iterators",
            "C++17 bindings",
        ],
            next_steps="C++ complete.",
        ),
        _lesson(
            lesson_id="cpp-l17-08",
            theory=(
                "The C++ standard library is vast \u2014 containers, algorithms, iterators, strings, numerics, concurrency, filesystem. Master the core: vector, string, map, sort, find, accumulate.",
            ),
            analogy=(
                "STL mastery is like knowing your toolbox \u2014 pick the right tool for the job.",
            ),
            sections=[
            {
                "heading": "STL mastery summary",
                "body": (
                    "vector, string, map, sort, find, accumulate.",
                ),
            },
        ],
        code_example=_code(
            """
#include <iostream>
#include <vector>
#include <string>
#include <map>
#include <algorithm>
#include <numeric>
using namespace std;
int main() {
    cout << "STL core mastered\n";
    return 0;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Trying to memorize everything", "fix": 
"Learn core patterns, look up details."},
        ],
        exercise={
            "description": "Print STL core mastered.",
            "starter_code": (
                """
#include <iostream>
using namespace std;
int main() {
    // TODO cout << "STL core mastered\n"
    return 0;
}
""",
            ),
            "hints": "cout << \"STL core mastered\\n\";",
            "expected_output": "STL core mastered",
        },
        quiz={
            "question": "STL core includes?",
            "options": [
                "vector, string, map, sort, find",
                "only loops",
                "only classes",
                "only macros",
            ],
            "correct": 0,
            "explanation": "Core STL: containers, algorithms, strings, maps.",
        },
        key_takeaways=[
            "master core STL",
            "vector/string/map/sort/find",
            "look up details",
        ],
            next_steps="C++ complete.",
        ),    ]))
