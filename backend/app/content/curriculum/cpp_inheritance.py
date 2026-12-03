"""
C++ Programming Curriculum — Inheritance & Polymorphism
========================================================
Covers: inheritance, base/derived classes, access specifiers,
method overriding, virtual functions, dynamic dispatch, abstract classes,
pure virtual functions.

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
#  C++ INHERITANCE — base/derived, access specifiers — 5 lessons
# ═════════════════════════════════════════════════════════════════════════════

cpp_inheritance_intro_01 = _lesson(
    lesson_id="cpp.inheritance.intro.01",
    title="C++ Inheritance — Base and Derived Classes",
    description="Learn class inheritance, base/derived relationships, and access specifiers.",
    difficulty="intermediate",
    est_minutes=15,
    xp_reward=120,
    skills_taught=["inheritance", "base_class", "derived_class", "access_specifiers"],
    objectives=[
        "Define derived classes inheriting from base classes.",
        "Understand public, protected, private inheritance.",
        "Access base class members from derived classes.",
    ],
    prerequisites=["cpp.classes.objects.01"],
    concept_title="Inheritance in C++",
    concept_text=(
        "Inheritance allows a class (derived/child) to inherit members from another "
        "class (base/parent). Public members of the base remain public in derived; "
        "protected members are accessible in derived but not outside; private members "
        "are not accessible in derived."
    ),
    key_formula="class Derived : public Base { ... };",
    example_title="Animal and Dog Inheritance",
    example_code='#include <iostream>\n#include <string>\nusing namespace std;\n\nclass Animal {\npublic:\n    string name;\n    void eat() { cout << name << " is eating\\n"; }\n};\n\nclass Dog : public Animal {\npublic:\n    void bark() { cout << name << " barks\\n"; }\n};\n\nint main() {\n    Dog d;\n    d.name = \"Buddy\";\n    d.eat();\n    d.bark();\n    return 0;\n}',
    example_explanation="Dog inherits from Animal. Dog d can access name (inherited) and call eat() (inherited) and bark() (own method).",
    practice_questions=[
        {
            "id": "cpp_inherit_q1",
            "type": "mcq",
            "question": "Which access specifier makes base members accessible in derived class?",
            "options": ["private", "public", "protected", "all of the above"],
            "correct_index": 2,
            "explanation": "protected members are accessible in derived classes but not outside.",
            "hints": ["protected is between public and private."],
        },
        {
            "id": "cpp_inherit_q2",
            "type": "mcq",
            "question": "Which inheritance is most common?",
            "options": ["private", "public", "protected", "multiple"],
            "correct_index": 1,
            "explanation": "public inheritance is the most common and represents 'is-a' relationship.",
            "hints": ["public = is-a relationship."],
        },
    ],
    misconceptions=[
        {"id": "cpp_inherit_private_accessible", "title": "Base private members accessible in derived", "text": "Private base members are NOT accessible in derived classes."},
        {"id": "cpp_inherit_constructors_inherited", "title": "Constructors are inherited", "text": "Constructors are NOT inherited; derived class must call base constructor explicitly."},
    ],
    assessment_questions=[
        {
            "id": "cpp_inherit_assess_1",
            "question": "class Base { int x; }; class Derived : public Base {}; Can Derived access x?",
            "options": ["Yes", "No", "Only with friend", "Only with getter"],
            "correct_index": 1,
            "explanation": "x is private in Base, so Derived cannot access it.",
        },
        {
            "id": "cpp_inherit_assess_2",
            "question": "Which keyword is used for inheritance in C++?",
            "options": ["extends", "inherits", ":", "implements"],
            "correct_index": 2,
            "explanation": "C++ uses colon (:) for inheritance.",
            "hints": ["Colon separates derived from base."],
        },
    ],
    transfer_title="Employee Hierarchy",
    transfer_problem="Write a C++ class Employee with protected name(string) and public methods setName(string), getName(). Create class Manager inheriting Employee with addBonus(double) method. Test in main().",
    transfer_code='#include <iostream>\n#include <string>\nusing namespace std;\n\nclass Employee {\nprotected:\n    string name;\npublic:\n    void setName(string n) { name = n; }\n    string getName() { return name; }\n};\n\nclass Manager : public Employee {\npublic:\n    void addBonus(double b) {\n        cout << name << " bonus: $" << b << endl;\n    }\n};\n\nint main() {\n    Manager m;\n    m.setName(\"Alice\");\n    m.addBonus(5000.0);\n    return 0;\n}',
    answer_key={"cpp_inherit_q1": 2, "cpp_inherit_q2": 1, "cpp_inherit_assess_1": 1, "cpp_inherit_assess_2": 2},
    companies=["tcs", "infosys", "wipro", "cognizant", "capgemini", "accenture", "microsoft", "google"],
    topic="inheritance",
)


cpp_virtual_dispatch_01 = _lesson(
    lesson_id="cpp.inheritance.virtual.01",
    title="Virtual Functions and Dynamic Dispatch",
    description="Learn virtual functions, dynamic dispatch, pure virtual functions, and abstract classes.",
    difficulty="intermediate",
    est_minutes=15,
    xp_reward=120,
    skills_taught=["virtual_functions", "dynamic_dispatch", "pure_virtual", "abstract_classes"],
    objectives=[
        "Declare virtual functions for runtime polymorphism.",
        "Understand dynamic dispatch through base pointers.",
        "Create abstract classes with pure virtual functions.",
    ],
    prerequisites=["cpp.inheritance.intro.01"],
    concept_title="Virtual Functions and Dynamic Dispatch",
    concept_text=(
        "Virtual functions enable runtime polymorphism. When a base class pointer "
        "points to a derived object, calling a virtual function invokes the derived "
        "class version. Pure virtual functions (= 0) make a class abstract."
    ),
    key_formula="virtual void func() { ... }\nvirtual void func() = 0; // pure virtual",
    example_title="Virtual Function Dispatch",
    example_code='#include <iostream>\nusing namespace std;\n\nclass Animal {\npublic:\n    virtual void speak() { cout << \"Animal sound\\n\"; }\n};\n\nclass Dog : public Animal {\npublic:\n    void speak() { cout << \"Woof!\\n\"; }\n};\n\nint main() {\n    Animal* a = new Dog();\n    a->speak();  // Prints \"Woof!\" due to dynamic dispatch\n    delete a;\n    return 0;\n}',
    example_explanation="Animal* a points to Dog object. a->speak() calls Dog::speak() due to virtual function dynamic dispatch.",
    practice_questions=[
        {
            "id": "cpp_virt_q1",
            "type": "mcq",
            "question": "What enables dynamic dispatch in C++?",
            "options": ["virtual keyword", "static keyword", "inline keyword", "const keyword"],
            "correct_index": 0,
            "explanation": "The virtual keyword enables dynamic (runtime) dispatch.",
            "hints": ["virtual keyword enables polymorphism."],
        },
        {
            "id": "cpp_virt_q2",
            "type": "mcq",
            "question": "What is a pure virtual function?",
            "options": ["Function with no body", "Function returning void", "Function with = 0", "Function in abstract class"],
            "correct_index": 2,
            "explanation": "Pure virtual function is declared with = 0 and has no implementation.",
            "hints": ["= 0 means pure virtual."],
        },
    ],
    misconceptions=[
        {"id": "cpp_virt_non_virtual_dispatch", "title": "Non-virtual functions use static dispatch", "text": "Non-virtual member functions are resolved at compile time based on pointer type, not object type."},
        {"id": "cpp_virt_abstract_cannot_instantiate", "title": "Abstract classes cannot be instantiated", "text": "Classes with pure virtual functions cannot be instantiated directly."},
    ],
    assessment_questions=[
        {
            "id": "cpp_virt_assess_1",
            "question": "Base* b = new Derived(); b->virtFunc() calls:",
            "options": ["Base::virtFunc()", "Derived::virtFunc()", "Both", "Error"],
            "correct_index": 1,
            "explanation": "Virtual function dispatch uses actual object type (Derived).",
            "hints": ["Dynamic dispatch uses object type."],
        },
        {
            "id": "cpp_virt_assess_2",
            "question": "A class with at least one pure virtual function is:",
            "options": ["Concrete", "Abstract", "Interface", "Template"],
            "correct_index": 1,
            "explanation": "A class with at least one pure virtual function is abstract.",
            "hints": ["Pure virtual = abstract class."],
        },
    ],
    transfer_title="Shape Hierarchy",
    transfer_problem="Write a C++ class Shape with pure virtual double area(). Create Circle and Rectangle classes inheriting Shape with overridden area(). Test with Shape* pointers.",
    transfer_code='#include <iostream>\nusing namespace std;\n\nclass Shape {\npublic:\n    virtual double area() = 0;\n};\n\nclass Circle : public Shape {\n    double r;\npublic:\n    Circle(double r) : r(r) {}\n    double area() override { return 3.14159 * r * r; }\n};\n\nclass Rectangle : public Shape {\n    double l, w;\npublic:\n    Rectangle(double l, double w) : l(l), w(w) {}\n    double area() override { return l * w; }\n};\n\nint main() {\n    Shape* s1 = new Circle(5);\n    Shape* s2 = new Rectangle(4, 6);\n    cout << \"Circle: \" << s1->area() << endl;\n    cout << \"Rectangle: \" << s2->area() << endl;\n    delete s1;\n    delete s2;\n    return 0;\n}',
    answer_key={"cpp_virt_q1": 0, "cpp_virt_q2": 2, "cpp_virt_assess_1": 1, "cpp_virt_assess_2": 1},
    companies=["tcs", "infosys", "wipro", "cognizant", "capgemini", "accenture", "microsoft", "google"],
    topic="inheritance",
)


CPP_INHERITANCE_LESSONS: Dict[str, Dict[str, Any]] = {}
CPP_INHERITANCE_LESSONS["cpp.inheritance.intro.01"] = cpp_inheritance_intro_01
CPP_INHERITANCE_LESSONS["cpp.inheritance.virtual.01"] = cpp_virtual_dispatch_01


__all__ = ["CPP_INHERITANCE_LESSONS"]