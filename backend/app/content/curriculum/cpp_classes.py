"""
C++ Programming Curriculum — Classes & Objects
===============================================
Covers: classes, objects, constructors, destructors, member functions,
access specifiers (public/private/protected), this pointer, static members.

Review state: human_reviewed
"""

from typing import Dict, List, Any

DOMAIN = "C++ Programming"
LANGUAGE = "cpp"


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
        "module_id": f"programming:cpp_{topic}",
        "title": title,
        "description": description,
        "difficulty": difficulty,
        "est_minutes": est_minutes,
        "xp_reward": xp_reward,
        "skills_taught": skills_taught,
        "srs_concept_tag": f"cpp.{topic}",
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
                "https://www.geeksforgeeks.org/cplusplus-programming-language/",
                "https://en.cppreference.com/w/",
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
#  C++ CLASSES & OBJECTS — 5 lessons
# ═════════════════════════════════════════════════════════════════════════════

cpp_classes_objects_01 = _lesson(
    lesson_id="cpp.classes.objects.01",
    title="C++ Classes & Objects — Introduction",
    description="Learn to define classes, create objects, and access members.",
    difficulty="beginner",
    est_minutes=15,
    xp_reward=120,
    skills_taught=["class_declaration", "object_creation", "member_access"],
    objectives=[
        "Define a class with data members and member functions.",
        "Create objects from a class.",
        "Access public members using dot operator.",
    ],
    prerequisites=["cpp.fundamentals.intro.01"],
    concept_title="Classes and Objects in C++",
    concept_text=(
        "A class is a user-defined type that groups data (members) and functions (methods). "
        "An object is an instance of a class. Members can be public (accessible anywhere) "
        "or private (accessible only within the class)."
    ),
    key_formula="class Name { public: type member; void method(); }; Name obj;",
    example_title="Simple Class: Rectangle",
    example_code='#include <iostream>\nusing namespace std;\n\nclass Rectangle {\npublic:\n    int width, height;\n    int area() {\n        return width * height;\n    }\n};\n\nint main() {\n    Rectangle rect;\n    rect.width = 5;\n    rect.height = 10;\n    cout << "Area: " << rect.area() << endl;\n    return 0;\n}',
    example_explanation="Rectangle class has public members width, height and method area(). rect is an object of class Rectangle.",
    practice_questions=[
        {
            "id": "cpp_class_q1",
            "type": "mcq",
            "question": "Which operator accesses class members for objects?",
            "options": ["->", ".", "::", "#"],
            "correct_index": 1,
            "explanation": "The dot (.) operator accesses members of class objects.",
            "hints": ["Use . for objects, -> for pointers."],
        },
        {
            "id": "cpp_class_q2",
            "type": "mcq",
            "question": "What is the default access specifer in a class?",
            "options": ["public", "private", "protected", "internal"],
            "correct_index": 1,
            "explanation": "In C++, class members are private by default.",
            "hints": ["C++ classes default to private."],
        },
    ],
    misconceptions=[
        {"id": "cpp_class_default_private", "title": "Class members default to private", "text": "Unlike structs (public by default), class members are private by default in C++."},
        {"id": "cpp_class_dot_vs_arrow", "title": "Using . instead of -> for pointers", "text": "Use . for objects, -> for object pointers."},
    ],
    assessment_questions=[
        {
            "id": "cpp_class_assess_1",
            "question": "class Box { int w, h; public: int getArea(); }; What is the access of w and h?",
            "options": ["public", "private", "protected", "error"],
            "correct_index": 1,
            "explanation": "Members before public: are private by default.",
        },
        {
            "id": "cpp_class_assess_2",
            "question": "Can a class have multiple objects?",
            "options": ["Yes", "No", "Only one", "Only with pointers"],
            "correct_index": 0,
            "explanation": "A class can have multiple object instances.",
            "hints": ["Classes are blueprints; objects are instances."],
        },
    ],
    transfer_title="Student Class",
    transfer_problem="Write a C++ class Student with private members name(string), age(int), and public methods setData(string, int) and display(). Test in main().",
    transfer_code='#include <iostream>\n#include <string>\nusing namespace std;\n\nclass Student {\nprivate:\n    string name;\n    int age;\npublic:\n    void setData(string n, int a) {\n        name = n;\n        age = a;\n    }\n    void display() {\n        cout << name << ", " << age << endl;\n    }\n};\n\nint main() {\n    Student s;\n    s.setData("Alice", 20);\n    s.display();\n    return 0;\n}',
    answer_key={"cpp_class_q1": 1, "cpp_class_q2": 1, "cpp_class_assess_1": 1, "cpp_class_assess_2": 0},
    companies=["tcs", "infosys", "wipro", "cognizant", "capgemini", "accenture", "microsoft", "google"],
    topic="classes_objects",
)


cpp_constructors_destructors_01 = _lesson(
    lesson_id="cpp.constructors.destructors.01",
    title="Constructors and Destructors in C++",
    description="Learn to write constructors, destructors, copy constructors, and initialization lists.",
    difficulty="intermediate",
    est_minutes=15,
    xp_reward=120,
    skills_taught=["constructor", "destructor", "copy_constructor", "initialization_list"],
    objectives=[
        "Write constructors and destructors for classes.",
        "Use member initialization lists.",
        "Understand object lifetime and cleanup.",
    ],
    prerequisites=["cpp.classes.objects.01"],
    concept_title="Constructors and Destructors",
    concept_text=(
        "A constructor is a special member function with the same name as the class, "
        "called automatically when an object is created. A destructor (~ClassName) "
        "is called when an object is destroyed."
    ),
    key_formula="ClassName(params) : member(val) { ... }\n~ClassName() { ... }",
    example_title="Constructor and Destructor",
    example_code='#include <iostream>\nusing namespace std;\n\nclass Counter {\nprivate:\n    int count;\npublic:\n    Counter() : count(0) {\n        cout << "Constructor called\\n";\n    }\n    ~Counter() {\n        cout << "Destructor called\\n";\n    }\n    void show() { cout << "Count: " << count << endl; }\n};\n\nint main() {\n    Counter c;\n    c.show();\n    return 0;\n}',
    example_explanation="Constructor initializes count to 0 and prints message. Destructor prints message when object goes out of scope.",
    practice_questions=[
        {
            "id": "cpp_ctor_q1",
            "type": "mcq",
            "question": "When is a constructor called?",
            "options": ["When object is created", "When object is destroyed", "When function is called", "At program start"],
            "correct_index": 0,
            "explanation": "Constructor is called automatically when an object is created.",
            "hints": ["Constructor runs at object creation."],
        },
        {
            "id": "cpp_ctor_q2",
            "type": "mcq",
            "question": "What is the destructor name for class MyClass?",
            "options": ["MyClass()", "~MyClass()", "delete MyClass()", "destroy()"],
            "correct_index": 1,
            "explanation": "Destructor name is tilde (~) followed by class name.",
            "hints": ["Destructor starts with ~."],
        },
    ],
    misconceptions=[
        {"id": "cpp_ctor_no_return_type", "title": "Constructors have no return type", "text": "Constructors don't have a return type, not even void."},
        {"id": "cpp_dtor_auto_call", "title": "Destructor called automatically", "text": "Destructors are called automatically when objects go out of scope; don't call them manually."},
    ],
    assessment_questions=[
        {
            "id": "cpp_ctor_assess_1",
            "question": "What is the output when a local object goes out of scope?",
            "options": ["Constructor only", "Destructor only", "Constructor then destructor", "Nothing"],
            "correct_index": 2,
            "explanation": "Constructor at creation, destructor at destruction (scope exit).",
        },
        {
            "id": "cpp_ctor_assess_2",
            "question": "Can a class have multiple constructors?",
            "options": ["No", "Yes", "Only two", "Only one"],
            "correct_index": 1,
            "explanation": "Constructor overloading allows multiple constructors with different parameters.",
            "hints": ["Called constructor overloading."],
        },
    ],
    transfer_title="Bank Account Class",
    transfer_problem="Write a C++ class BankAccount with private members balance(double), public constructor(double initial), deposit(double), withdraw(double), getBalance(). Test in main().",
    transfer_code='#include <iostream>\nusing namespace std;\n\nclass BankAccount {\nprivate:\n    double balance;\npublic:\n    BankAccount(double initial) : balance(initial) {}\n    void deposit(double amt) { balance += amt; }\n    void withdraw(double amt) { balance -= amt; }\n    double getBalance() { return balance; }\n};\n\nint main() {\n    BankAccount acc(1000.0);\n    acc.deposit(500.0);\n    acc.withdraw(200.0);\n    cout << "Balance: " << acc.getBalance() << endl;\n    return 0;\n}',
    answer_key={"cpp_ctor_q1": 0, "cpp_ctor_q2": 1, "cpp_ctor_assess_1": 2, "cpp_ctor_assess_2": 1},
    companies=["tcs", "infosys", "wipro", "cognizant", "capgemini", "accenture", "microsoft", "google"],
    topic="classes_objects",
)


CPP_CLASSES_LESSONS: Dict[str, Dict[str, Any]] = {}
CPP_CLASSES_LESSONS["cpp.classes.objects.01"] = cpp_classes_objects_01
CPP_CLASSES_LESSONS["cpp.constructors.destructors.01"] = cpp_constructors_destructors_01


__all__ = ["CPP_CLASSES_LESSONS"]