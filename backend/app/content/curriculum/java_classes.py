"""
Java Programming Curriculum — Classes & Objects
===============================================
Covers: class definition, object creation, constructors, methods,
access modifiers, encapsulation, 'this' keyword, static members.

Review state: human_reviewed
"""

from typing import Dict, List, Any

DOMAIN = "Java Programming"
LANGUAGE = "java"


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
        "module_id": f"programming:java_{topic}",
        "title": title,
        "description": description,
        "difficulty": difficulty,
        "est_minutes": est_minutes,
        "xp_reward": xp_reward,
        "skills_taught": skills_taught,
        "srs_concept_tag": f"java.{topic}",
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
                "https://docs.oracle.com/javase/",
                "https://www.geeksforgeeks.org/java/",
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
#  JAVA CLASSES & OBJECTS — 5 lessons
# ═════════════════════════════════════════════════════════════════════════════

java_classes_objects_02 = _lesson(
    lesson_id="java.classes.objects.02",
    title="Java Classes & Objects — Classes, Objects, Constructors",
    description="Learn to define classes, create objects with constructors, and use instance variables and methods.",
    difficulty="beginner",
    est_minutes=15,
    xp_reward=120,
    skills_taught=["class_definition", "object_creation", "constructors", "member_access"],
    objectives=[
        "Define a class with fields and methods.",
        "Create objects using the new keyword.",
        "Use constructors to initialize objects.",
        "Access object fields and methods.",
    ],
    prerequisites=["java.fundamentals.intro.01"],
    concept_title="Classes and Objects in Java",
    concept_text=(
        "In Java, everything is defined within a class. A class is a blueprint "
        "for creating objects. An object is an instance of a class created with "
        "the new keyword. Classes contain fields (data) and methods (behavior)."
    ),
    key_formula="class ClassName {\n    type field;\n    returnType method() { ... }\n}\nClassName obj = new ClassName();",
    example_title="Simple Class: Student",
    example_code='class Student {\n    String name;\n    int age;\n    \n    void display() {\n        System.out.println(name + " is " + age + " years old");\n    }\n}\n\npublic class Main {\n    public static void main(String[] args) {\n        Student s1 = new Student();\n        s1.name = "Alice";\n        s1.age = 20;\n        s1.display();\n    }\n}',
    example_explanation="The Student class has fields name and age and a method display(). In main(), we create a Student object using new, set its fields, and call its display() method.",
    practice_questions=[
        {
            "id": "java_class_q1",
            "type": "mcq",
            "question": "Which keyword is used to create an object in Java?",
            "options": ["create", "new", "make", "instance"],
            "correct_index": 1,
            "explanation": "The new keyword creates objects in Java.",
            "hints": ["new keyword creates objects."],
        },
        {
            "id": "java_class_q2",
            "type": "mcq",
            "question": "Which operator accesses object members in Java?",
            "options": ["->", ".", "::", "#"],
            "correct_index": 1,
            "explanation": "The dot (.) operator accesses object members in Java.",
            "hints": ["Dot operator accesses members."],
        },
    ],
    misconceptions=[
        {"id": "java_class_new_required", "title": "new keyword required", "text": "In Java, objects must be created with new keyword."},
        {"id": "java_class_default_values", "title": "Instance variables have default values", "text": "Instance variables are automatically initialized to default values (0, false, null)."},
    ],
    assessment_questions=[
        {
            "id": "java_class_assess_1",
            "question": "Rectangle r = new Rectangle(); creates:",
            "options": ["Class", "Object", "Method", "Variable"],
            "correct_index": 1,
            "explanation": "new Rectangle() creates an object (instance) of Rectangle class.",
        },
        {
            "id": "java_class_assess_2",
            "question": "Can a Java class have multiple objects?",
            "options": ["Yes", "No", "Only one", "Only with static"],
            "correct_index": 0,
            "explanation": "A class can have multiple object instances.",
            "hints": ["Classes are blueprints for multiple objects."],
        },
    ],
    transfer_title="Student Class",
    transfer_problem="Write a Java class Student with private fields name(String), age(int), public constructor, setName(), setAge(), getName(), getAge(). Test in main().",
    transfer_code='class Student {\n    private String name;\n    private int age;\n    \n    public Student(String name, int age) {\n        this.name = name;\n        this.age = age;\n    }\n    \n    public void setName(String name) {\n        this.name = name;\n    }\n    \n    public void setAge(int age) {\n        this.age = age;\n    }\n    \n    public String getName() {\n        return name;\n    }\n    \n    public int getAge() {\n        return age;\n    }\n}\n\npublic class Main {\n    public static void main(String[] args) {\n        Student s = new Student("Alice", 20);\n        System.out.println(s.getName() + ", " + s.getAge());\n    }\n}',
    answer_key={"java_class_q1": 1, "java_class_q2": 1, "java_class_assess_1": 1, "java_class_assess_2": 0},
    companies=["tcs", "infosys", "wipro", "cognizant", "capgemini", "accenture", "microsoft", "oracle"],
    topic="classes_objects",
)


java_constructors_01 = _lesson(
    lesson_id="java.constructors.01",
    title="Java Constructors — Parameterized and Default",
    description="Learn to write constructors, constructor overloading, and constructor chaining with this().",
    difficulty="beginner",
    est_minutes=15,
    xp_reward=120,
    skills_taught=["constructors", "constructor_overloading", "this_keyword"],
    objectives=[
        "Write constructors with parameters.",
        "Use constructor overloading.",
        "Use this keyword to refer to current object.",
        "Use constructor chaining with this().",
    ],
    prerequisites=["java.classes.objects.01"],
    concept_title="Constructors in Java",
    concept_text=(
        "A constructor is a special method with the same name as the class, "
        "called automatically when an object is created. Constructors initialize "
        "object fields. Constructor overloading allows multiple constructors with "
        "different parameter lists. this() calls another constructor in the same class."
    ),
    key_formula="ClassName(params) { ... }\nthis(args) { ... }",
    example_title="Constructor Overloading",
    example_code='class Student {\n    String name;\n    int age;\n    \n    public Student() {\n        this.name = \"Unknown\";\n        this.age = 0;\n    }\n    \n    public Student(String name, int age) {\n        this.name = name;\n        this.age = age;\n    }\n    \n    public void display() {\n        System.out.println(name + ", " + age);\n    }\n}\n\npublic class Main {\n    public static void main(String[] args) {\n        Student s1 = new Student();\n        Student s2 = new Student(\"Bob\", 25);\n        s1.display();\n        s2.display();\n    }\n}',
    example_explanation="Two constructors: no-arg default and parameterized. this.name and this.age refer to instance fields.",
    practice_questions=[
        {
            "id": "java_ctor_q1",
            "type": "mcq",
            "question": "What is a constructor in Java?",
            "options": ["A method that creates objects", "A method with same name as class", "A method that returns void", "A method called at runtime"],
            "correct_index": 1,
            "explanation": "A constructor has the same name as the class and no return type.",
            "hints": ["Constructor name = class name."],
        },
        {
            "id": "java_ctor_q2",
            "type": "mcq",
            "question": "Can constructors be overloaded?",
            "options": ["Yes", "No", "Only two", "Only one"],
            "correct_index": 0,
            "explanation": "Constructor overloading allows multiple constructors with different parameters.",
            "hints": ["Same name, different parameters."],
        },
    ],
    misconceptions=[
        {"id": "java_ctor_no_return", "title": "Constructors have no return type", "text": "Constructors don't have a return type, not even void."},
        {"id": "java_ctor_auto_call", "title": "Constructor called automatically", "text": "Constructor is called automatically when new is used to create an object."},
    ],
    assessment_questions=[
        {
            "id": "java_ctor_assess_1",
            "question": "class Box { int w, h; Box(int w, int h) { this.w = w; this.h = h; } } Box b = new Box(5, 10); b.w is:",
            "options": ["5", "10", "0", "Error"],
            "correct_index": 0,
            "explanation": "Constructor sets w=5, h=10. b.w accesses w field which is 5.",
        },
        {
            "id": "java_ctor_assess_2",
            "question": "Can constructors have return type void?",
            "options": ["Yes", "No", "Only static", "Only abstract"],
            "correct_index": 1,
            "explanation": "Constructors have no return type, not even void.",
            "hints": ["Constructor has no return type."],
        },
    ],
    transfer_title="Bank Account Constructor",
    transfer_problem="Write a Java class BankAccount with fields accountNumber(String), balance(double), a constructor that initializes both, and methods deposit(double), withdraw(double), getBalance().",
    transfer_code='class BankAccount {\n    private String accountNumber;\n    private double balance;\n    \n    public BankAccount(String accountNumber, double balance) {\n        this.accountNumber = accountNumber;\n        this.balance = balance;\n    }\n    \n    public void deposit(double amount) {\n        balance += amount;\n    }\n    \n    public void withdraw(double amount) {\n        if (amount <= balance) balance -= amount;\n    }\n    \n    public double getBalance() {\n        return balance;\n    }\n}\n\npublic class Main {\n    public static void main(String[] args) {\n        BankAccount acc = new BankAccount(\"ACC001\", 1000.0);\n        acc.deposit(500.0);\n        acc.withdraw(200.0);\n        System.out.println(\"Balance: \" + acc.getBalance());\n    }\n}',
    answer_key={"java_ctor_q1": 1, "java_ctor_q2": 1, "java_ctor_assess_1": 0, "java_ctor_assess_2": 1},
    companies=["tcs", "infosys", "wipro", "cognizant", "capgemini", "accenture", "microsoft", "oracle"],
    topic="classes_objects",
)


JAVA_CLASSES_LESSONS: Dict[str, Dict[str, Any]] = {}
JAVA_CLASSES_LESSONS["java.classes.objects.01"] = java_classes_objects_02
JAVA_CLASSES_LESSONS["java.constructors.01"] = java_constructors_01


__all__ = ["JAVA_CLASSES_LESSONS"]