"""
Python Programming Curriculum — Object-Oriented Programming
=============================================================
Covers: classes, objects, __init__, self, methods, inheritance,
method overriding, super(), encapsulation, properties.

Review state: human_reviewed
"""

from typing import Dict, List, Any

DOMAIN = "Python Programming"
LANGUAGE = "python"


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
        "module_id": f"programming:python_{topic}",
        "title": title,
        "description": description,
        "difficulty": difficulty,
        "est_minutes": est_minutes,
        "xp_reward": xp_reward,
        "skills_taught": skills_taught,
        "srs_concept_tag": f"python.{topic}",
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
                "https://docs.python.org/3/",
                "https://realpython.com/",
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
#  PYTHON OOP — classes, objects, __init__, self — 5 lessons
# ═════════════════════════════════════════════════════════════════════════════

python_oop_classes_01 = _lesson(
    lesson_id="python.oop.classes.01",
    title="Python Classes & Objects — Introduction",
    description="Learn to define classes, create objects, use __init__ and self.",
    difficulty="beginner",
    est_minutes=15,
    xp_reward=120,
    skills_taught=["class_definition", "object_creation", "init_method", "self_parameter"],
    objectives=[
        "Define a class with __init__ constructor.",
        "Create objects (instances) from a class.",
        "Use self to access instance attributes.",
    ],
    prerequisites=["python.basics.intro.01"],
    concept_title="Classes and Objects in Python",
    concept_text=(
        "A class is a blueprint for creating objects. __init__ is the initializer "
        "method called when an object is created. self refers to the current instance. "
        "Everything in Python is an object."
    ),
    key_formula="class Name:\n    def __init__(self, param):\n        self.attr = param",
    example_title="Simple Class: Person",
    example_code='''class Person:
    def __init__(self, name, age):
        self.name = name
        self.age = age

    def greet(self):
        return f"Hello, I am {self.name} and I am {self.age} years old"

p = Person("Alice", 25)
print(p.greet())  # Hello, I am Alice and I am 25 years old''',
    example_explanation="self refers to the current instance. __init__ initializes attributes. p is an instance of Person.",
    practice_questions=[
        {
            "id": "py_oop_q1",
            "type": "mcq",
            "question": "What is the first parameter of instance methods?",
            "options": ["self", "this", "cls", "object"],
            "correct_index": 0,
            "explanation": "self is the conventional first parameter for instance methods.",
            "hints": ["self refers to the instance."],
        },
        {
            "id": "py_oop_q2",
            "type": "mcq",
            "question": "What does __init__ do?",
            "options": ["Creates class", "Initializes object", "Deletes object", "Copies object"],
            "correct_index": 1,
            "explanation": "__init__ initializes the object when created.",
            "hints": ["__init__ is the initializer."],
        },
    ],
    misconceptions=[
        {"id": "py_oop_self_required", "title": "self is required in instance methods", "text": "Instance methods must have self as first parameter."},
        {"id": "py_oop_class_vs_instance", "title": "Class vs instance attributes", "text": "Class attributes are shared; instance attributes are per-object."},
    ],
    assessment_questions=[
        {
            "id": "py_oop_assess_1",
            "question": 'class Person: def __init__(self, name): self.name = name. p = Person("Bob"). p.name is:',
            "options": ['"Bob"', "None", "Error", '"self.name"'],
            "correct_index": 0,
            "explanation": "p.name is set to \"Bob\" in __init__.",
        },
        {
            "id": "py_oop_assess_2",
            "question": "Can a class have multiple objects?",
            "options": ["Yes", "No", "Only one", "Only with parameters"],
            "correct_index": 0,
            "explanation": "Multiple objects can be created from one class.",
            "hints": ["Classes are blueprints for multiple objects."],
        },
    ],
    transfer_title="Bank Account Class",
    transfer_problem="Write a Python class BankAccount with __init__(self, balance), deposit(amount), withdraw(amount), get_balance(). Test in main.",
    transfer_code='''class BankAccount:
    def __init__(self, balance=0):
        self.balance = balance

    def deposit(self, amount):
        self.balance += amount

    def withdraw(self, amount):
        if amount <= self.balance:
            self.balance -= amount
        else:
            print("Insufficient funds")

    def get_balance(self):
        return self.balance

acc = BankAccount(100)
acc.deposit(50)
acc.withdraw(30)
print(acc.get_balance())  # 120''',
    answer_key={"py_oop_q1": 0, "py_oop_q2": 1, "py_oop_assess_1": 0, "py_oop_assess_2": 0},
    companies=["google", "microsoft", "meta", "netflix", "tcs", "infosys"],
    topic="classes_objects",
)
python_oop_classes_01["review_state"] = "unverified"

python_inheritance_01 = _lesson(
    lesson_id="python.oop.inheritance.01",
    title="Python Inheritance & Method Overriding",
    description="Learn class inheritance, method overriding, super(), and isinstance.",
    difficulty="intermediate",
    est_minutes=15,
    xp_reward=120,
    skills_taught=["inheritance", "method_overriding", "super", "isinstance"],
    objectives=[
        "Create subclasses that inherit from parent classes.",
        "Override parent methods in subclasses.",
        "Use super() to call parent methods.",
    ],
    prerequisites=["python.oop.classes.01"],
    concept_title="Inheritance in Python",
    concept_text=(
        "Inheritance allows a class (subclass/child) to inherit attributes and methods "
        "from another class (base/parent class). Method overriding lets subclasses "
        "provide their own implementation. super() calls parent class methods."
    ),
    key_formula="class Child(Parent):\n    def method(self):\n        super().method()\n        # additional code",
    example_title="Animal and Dog Inheritance",
    example_code='''class Animal:
    def __init__(self, name):
        self.name = name

    def speak(self):
        return f"{self.name} makes a sound"

class Dog(Animal):
    def speak(self):
        return f"{self.name} barks: Woof!"

d = Dog("Buddy")
print(d.speak())  # Buddy barks: Woof!''',
    example_explanation="Dog inherits from Animal and overrides speak(). d.speak() calls Dog's version.",
    practice_questions=[
        {
            "id": "py_inherit_q1",
            "type": "mcq",
            "question": "Which syntax creates a subclass in Python?",
            "options": ["class Child: Parent", "class Child(Parent):", "class Child extends Parent:", "class Child: inherits Parent"],
            "correct_index": 1,
            "explanation": "class Child(Parent): creates a subclass.",
            "hints": ["Parent class in parentheses."],
        },
        {
            "id": "py_inherit_q2",
            "type": "mcq",
            "question": "What does super() do?",
            "options": ["Calls parent method", "Creates parent object", "Deletes parent", "Copies parent"],
            "correct_index": 0,
            "explanation": "super() calls parent class methods.",
            "hints": ["super references parent class."],
        },
    ],
    misconceptions=[
        {"id": "py_oop_super_required", "title": "super() not required", "text": "super() is optional; you can call parent method directly with Parent.method(self)."},
        {"id": "py_oop_all_inherited", "title": "Not all members inherited", "text": "Private attributes (double underscore) are not directly accessible in subclasses."},
    ],
    assessment_questions=[
        {
            "id": "py_oop_assess_1",
            "question": 'class A: def method(self): print("A"). class B(A): def method(self): print("B"). d = B(); d.method() prints:',
            "options": ["A", "B", "A then B", "Error"],
            "correct_index": 1,
            "explanation": "Method overriding: B.method() overrides A.method().",
        },
        {
            "id": "py_oop_assess_2",
            "question": "isinstance(obj, Class) returns:",
            "options": ["True/False", "Object", "Class", "None"],
            "correct_index": 0,
            "explanation": "isinstance returns True if obj is instance of Class or subclass.",
            "hints": ["isinstance returns boolean."],
        },
    ],
    transfer_title="Shape Hierarchy",
    transfer_problem="Write a Python class Shape with area() method. Create Circle and Rectangle subclasses that override area(). Test with shape objects.",
    transfer_code='''import math

class Shape:
    def area(self):
        return 0

class Circle(Shape):
    def __init__(self, radius):
        self.radius = radius

    def area(self):
        return math.pi * self.radius ** 2

class Rectangle(Shape):
    def __init__(self, width, height):
        self.width = width
        self.height = height

    def area(self):
        return self.width * self.height

shapes = [Circle(5), Rectangle(4, 6)]
for s in shapes:
    print(f"Area: {s.area():.2f}")''',
    answer_key={"py_oop_q1": 0, "py_oop_q2": 1, "py_oop_assess_1": 1, "py_oop_assess_2": 0},
    companies=["google", "microsoft", "meta", "netflix", "tcs", "infosys"],
    topic="classes_objects",
)


PYTHON_OOP_LESSONS: Dict[str, Dict[str, Any]] = {}
PYTHON_OOP_LESSONS["python.oop.classes.01"] = python_oop_classes_01
PYTHON_OOP_LESSONS["python.oop.inheritance.01"] = python_inheritance_01


__all__ = ["PYTHON_OOP_LESSONS"]
