"""
Promoted Lesson: Java Programming Fundamentals
==============================================

Service-company technical foundation. Follows the full content contract.

Provenance: Pattern-relevant for service-company technical aptitude.
Not a claim about any private employer question bank.
"""
from typing import Dict, List, Any

LESSON_ID = "java_fundamentals_01"
VERSION = "1.0.0"
SKILL_ID = "java.fundamentals"
COMPANY_RELEVANCE = ["tcs", "infosys", "wipro", "cognizant", "capgemini", "accenture", "amazon", "microsoft"]
EST_MINUTES = 20
XP_REWARD = 150

JAVA_FUNDAMENTALS_LESSON: Dict[str, Any] = {
    "lesson_id": LESSON_ID,
    "version": VERSION,
    "module_id": "programming:java_fundamentals",
    "title": "Java Programming Fundamentals",
    "description": "Master Java basics — classes, objects, variables, data types, operators, control flow, methods, arrays, strings, and OOP pillars.",
    "difficulty": "beginner",
    "est_minutes": EST_MINUTES,
    "xp_reward": XP_REWARD,
    "skills_taught": ["classes_objects", "variables_data_types", "operators", "control_flow", "methods", "arrays", "strings", "oop_pillars"],
    "srs_concept_tag": SKILL_ID,
    "company_relevance": COMPANY_RELEVANCE,
    "learning_objectives": [
        "Define a class and create objects in Java.",
        "Declare variables and use primitive data types.",
        "Write arithmetic, relational, and logical expressions.",
        "Use if-else and loops for control flow.",
        "Define and call methods.",
        "Work with arrays and strings.",
        "Explain encapsulation, inheritance, polymorphism, abstraction.",
    ],
    "prerequisites": [],
    "concept_explanation": {
        "title": "Java Programming Basics",
        "text": (
            "Java is a class-based, object-oriented, compiled-to-bytecode language. "
            "Every Java program lives inside a class; execution starts at public static void main(String[] args). "
            "System.out.println prints output. The JVM runs bytecode, making Java platform-independent."
        ),
        "key_formula": "public static void main(String[] args)",
    },
    "worked_example": {
        "title": "Hello World in Java",
        "code": "public class Main {\n    public static void main(String[] args) {\n        int age = 21;\n        System.out.println(\"Age: \" + age);\n    }\n}",
        "explanation": "public class Main defines the class. main is the entry point. System.out.println prints output.",
    },
    "interactive_practice": [
        {
            "id": "java_practice_1",
            "type": "mcq",
            "question": "Which keyword defines a class in Java?",
            "options": ["struct", "class", "object", "interface"],
            "correct_index": 1,
            "explanation": "class is the keyword to define a class in Java.",
        },
        {
            "id": "java_practice_2",
            "type": "mcq",
            "question": "What is the entry point of every Java program?",
            "options": ["start()", "main()", "begin()", "init()"],
            "correct_index": 1,
            "explanation": "Execution always begins at public static void main(String[] args).",
        },
    ],
    "misconception_feedback": {
        "string_equality": {
            "title": "Common mistake: Comparing strings with == ",
            "text": "In Java, == compares object references for strings. Use .equals() to compare string contents.",
        },
    },
    "assessment": [
        {
            "id": "java_assess_1",
            "type": "mcq",
            "question": "Which method prints output in Java?",
            "options": ["print()", "println()", "echo()", "write()"],
            "correct_index": 1,
            "explanation": "System.out.println() prints output with a newline.",
        },
        {
            "id": "java_assess_2",
            "type": "mcq",
            "question": "Which keyword creates an object from a class?",
            "options": ["create", "new", "make", "instance"],
            "correct_index": 1,
            "explanation": "new allocates memory and creates an object on the heap.",
        },
    ],
    "transfer_task": {
        "title": "Real-world: Temperature converter",
        "problem": (
            "Write a Java program that reads a temperature in Celsius and prints it in Fahrenheit. "
            "Formula: F = (C * 9/5) + 32."
        ),
        "code": "import java.util.Scanner;\npublic class Main {\n    public static void main(String[] args) {\n        Scanner sc = new Scanner(System.in);\n        double c = sc.nextDouble();\n        double f = (c * 9.0 / 5.0) + 32;\n        System.out.println(f);\n    }\n}",
    },
    "deterministic_answer_key": {
        "java_practice_1": 1,
        "java_practice_2": 1,
        "java_assess_1": 1,
        "java_assess_2": 1,
    },
    "source_provenance": {
        "source": "pattern-relevant",
        "source_urls": [
            "https://www.geeksforgeeks.org/java/",
        ],
        "note": (
            "This preparation path targets commonly reported patterns and role expectations. "
            "It is not a claim about a private employer question bank."
        ),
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
