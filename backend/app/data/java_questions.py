"""Java programming language question bank."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

JAVA_QUESTIONS: List[Dict[str, Any]] = [
    # ════════════════════════════════════════════════════════════════════════════
    # JAVA CLASSES AND OBJECTS
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "java.obj.classes_objects_java.01",
        "domain": "java",
        "skill_id": "java.classes_objects_java",
        "objective_id": "java.classes_objects_java.obj.define",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "easy",
        "question": "Which keyword defines a class in Java?",
        "options": ["object", "class", "struct", "interface"],
        "correct_index": 1,
        "answer": "class",
        "explanation": "The class keyword defines a blueprint for creating objects with fields and methods.",
        "hints": [
            "class is the Java keyword for defining a class.",
            "Java does not have struct for user-defined types.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "java_questions",
        "purpose": "diagnostic",
    },
    {
        "id": "java.obj.classes_objects_java.02",
        "domain": "java",
        "skill_id": "java.classes_objects_java",
        "objective_id": "java.classes_objects_java.obj.new",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "How do you create an object of class MyClass?",
        "options": ["MyClass obj;", "MyClass obj = new MyClass();", "obj = new MyClass();", "create MyClass obj;"],
        "correct_index": 1,
        "answer": "MyClass obj = new MyClass();",
        "explanation": "new MyClass() allocates memory on the heap and calls the constructor. The reference is stored in obj.",
        "hints": [
            "new allocates memory and calls the constructor.",
            "The type goes before the variable name.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "java_questions",
        "purpose": "diagnostic",
    },

    # ═════════════════════════════════════════════════════════════════════════════
    # JAVA INHERITANCE
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "java.obj.inheritance_java.01",
        "domain": "java",
        "skill_id": "java.inheritance_java",
        "objective_id": "java.inheritance_java.obj.extends",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "easy",
        "question": "Which keyword establishes inheritance in Java?",
        "options": ["inherits", "extends", "implements", "from"],
        "correct_index": 1,
        "answer": "extends",
        "explanation": "extends is used for class inheritance. implements is used for interfaces.",
        "hints": [
            "extends creates an is-a relationship between classes.",
            "implements is for interfaces.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "java_questions",
        "purpose": "diagnostic",
    },
    {
        "id": "java.obj.inheritance_java.02",
        "domain": "java",
        "skill_id": "java.inheritance_java",
        "objective_id": "java.inheritance_java.obj.super",
        "type": "output_prediction",
        "format": "output_prediction",
        "difficulty": "medium",
        "question": "What does super refer to in a subclass?",
        "answer": "The parent class instance",
        "explanation": "super refers to the immediate parent class object and is used to call parent methods and constructors.",
        "hints": [
            "super gives access to the parent class.",
            "Use super.method() to call the parent's version.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "java_questions",
        "purpose": "diagnostic",
    },

    # ═════════════════════════════════════════════════════════════════════════════
    # JAVA INTERFACES
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "java.obj.interfaces.01",
        "domain": "java",
        "skill_id": "java.interfaces",
        "objective_id": "java.interfaces.obj.define",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "What keyword defines an interface in Java?",
        "options": ["class", "interface", "extends", "implements"],
        "correct_index": 1,
        "answer": "interface",
        "explanation": "The interface keyword defines a contract of methods that implementing classes must provide.",
        "hints": [
            "interface defines a type with abstract methods.",
            "Classes use implements to adopt an interface.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "java_questions",
        "purpose": "diagnostic",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # JAVA ABSTRACT CLASSES
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "java.obj.abstract_classes.01",
        "domain": "java",
        "skill_id": "java.abstract_classes",
        "objective_id": "java.abstract_classes.obj.instantiate",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "Can you instantiate an abstract class directly?",
        "options": ["Yes", "No", "Only with static methods", "Only if it has no abstract methods"],
        "correct_index": 1,
        "answer": "No",
        "explanation": "Abstract classes cannot be instantiated directly — they must be subclassed.",
        "hints": [
            "Abstract classes are incomplete by design.",
            "You create a concrete subclass instead.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "java_questions",
        "purpose": "diagnostic",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # JAVA METHOD OVERLOADING VS OVERRIDING
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "java.obj.method_overloading.01",
        "domain": "java",
        "skill_id": "java.method_overloading",
        "objective_id": "java.method_overloading.obj.define",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "Method overloading requires:",
        "options": ["Same method name, different parameters", "Same method name, same parameters", "Different method name, same parameters", "Inheritance"],
        "correct_index": 0,
        "answer": "Same method name, different parameters",
        "explanation": "Overloading means multiple methods with the same name but different parameter lists in the same class.",
        "hints": [
            "Same name, different signature (parameters).",
            "No inheritance needed for overloading.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "java_questions",
        "purpose": "diagnostic",
    },
    {
        "id": "java.obj.method_overriding.01",
        "domain": "java",
        "skill_id": "java.method_overriding",
        "objective_id": "java.method_overriding.obj.define",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "Method overriding requires:",
        "options": ["Same method name and parameters in a subclass", "Different method name", "Static methods only", "Private methods"],
        "correct_index": 0,
        "answer": "Same method name and parameters in a subclass",
        "explanation": "Overriding means a subclass provides a specific implementation of a method already defined in its parent class.",
        "hints": [
            "Same signature as the parent method.",
            "Must be in a subclass (inheritance required).",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "java_questions",
        "purpose": "diagnostic",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # JAVA STATIC VS INSTANCE
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "java.obj.static_keyword.01",
        "domain": "java",
        "skill_id": "java.static_keyword",
        "objective_id": "java.static_keyword.obj.define",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "A static member belongs to:",
        "options": ["Each object instance", "The class itself", "Only the main method", "Nothing"],
        "correct_index": 1,
        "answer": "The class itself",
        "explanation": "static members belong to the class, not to any particular instance. They are shared across all instances.",
        "hints": [
            "static members are shared across all objects.",
            "You can access them without creating an instance.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "java_questions",
        "purpose": "diagnostic",
    },
    {
        "id": "java.obj.static_keyword.02",
        "domain": "java",
        "skill_id": "java.static_keyword",
        "objective_id": "java.static_keyword.obj.instance_vs_static",
        "type": "output_prediction",
        "format": "output_prediction",
        "difficulty": "hard",
        "question": "Can a static method access instance variables directly?",
        "answer": "No",
        "explanation": "Static methods don't have access to 'this' and cannot access instance variables directly — they need an object reference.",
        "hints": [
            "Static methods run without an object instance.",
            "Instance variables exist only inside objects.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "java_questions",
        "purpose": "diagnostic",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # JAVA STRING EQUALITY
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "java.obj.strings.01",
        "domain": "java",
        "skill_id": "java.strings",
        "objective_id": "java.strings.obj.equality",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "How do you compare string values in Java?",
        "options": ["str1 == str2", "str1.equals(str2)", "str1.compareTo(str2) == 0", "Both b and c"],
        "correct_index": 3,
        "answer": "Both b and c",
        "explanation": "== compares object references (whether they're the same object). .equals() compares actual character content. compareTo() returns 0 when equal.",
        "hints": [
            "== checks if two references point to the same object.",
            "equals() checks if the text content is the same.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "java_questions",
        "purpose": "diagnostic",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # JAVA EXCEPTION HANDLING
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "java.obj.exception_handling_java.01",
        "domain": "java",
        "skill_id": "java.exception_handling_java",
        "objective_id": "java.exception_handling_java.obj.try_catch",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "easy",
        "question": "Which block catches exceptions in Java?",
        "options": ["try", "catch", "throw", "finally"],
        "correct_index": 1,
        "answer": "catch",
        "explanation": "catch blocks handle exceptions thrown in the preceding try block.",
        "hints": [
            "try contains risky code.",
            "catch handles the exception.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "java_questions",
        "purpose": "diagnostic",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # JAVA COLLECTIONS FRAMEWORK
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "java.obj.collections_framework.01",
        "domain": "java",
        "skill_id": "java.collections_framework",
        "objective_id": "java.collections_framework.obj.list",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "Which Java collection stores key-value pairs?",
        "options": ["ArrayList", "HashMap", "HashSet", "LinkedList"],
        "correct_index": 1,
        "answer": "HashMap",
        "explanation": "HashMap stores key-value pairs and allows fast lookup by key.",
        "hints": [
            "Map collections store pairs.",
            "ArrayList and LinkedList store single values; Set stores unique values.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "java_questions",
        "purpose": "diagnostic",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # JAVA ACCESS MODIFIERS
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "java.obj.access_modifiers.01",
        "domain": "java",
        "skill_id": "java.access_modifiers",
        "objective_id": "java.access_modifiers.obj.define",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "easy",
        "question": "Which access modifier makes a member visible only within its class?",
        "options": ["public", "private", "protected", "default"],
        "correct_index": 1,
        "answer": "private",
        "explanation": "private members are accessible only within the same class.",
        "hints": [
            "private = class-only access.",
            "public = everywhere, protected = same package + subclasses.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "java_questions",
        "purpose": "diagnostic",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # RETEST QUESTIONS
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "java.retest.classes_objects_java.01",
        "domain": "java",
        "skill_id": "java.classes_objects_java",
        "objective_id": "java.classes_objects_java.obj.new",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "What does new Scanner(System.in) do?",
        "options": ["Creates a Scanner object reading from keyboard input", "Creates a Scanner object reading from a file", "Creates a Scanner object for network input", "Creates a Scanner object for database input"],
        "correct_index": 0,
        "answer": "Creates a Scanner object that reads input from the standard input stream (keyboard).",
        "explanation": "new allocates a Scanner object connected to System.in, allowing the program to read user input.",
        "hints": [
            "new creates the object.",
            "System.in is the keyboard input stream.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "java_questions",
        "purpose": "retest",
    },
    {
        "id": "java.retest.method_overriding.01",
        "domain": "java",
        "skill_id": "java.method_overriding",
        "objective_id": "java.method_overriding.obj.define",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "Can a private method be overridden?",
        "options": ["Yes", "No"],
        "correct_index": 1,
        "answer": "No",
        "explanation": "Private methods are not visible to subclasses, so they cannot be overridden.",
        "hints": [
            "Overriding requires the method to be visible to the subclass.",
            "Private methods are hidden from subclasses.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "java_questions",
        "purpose": "retest",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # TRANSFER QUESTIONS
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "java.transfer.collections_framework.01",
        "domain": "java",
        "skill_id": "java.collections_framework",
        "objective_id": "java.collections_framework.obj.choose",
        "type": "short_answer",
        "format": "short_answer",
        "difficulty": "hard",
        "question": "When would you use ArrayList vs LinkedList vs HashSet?",
        "answer": "ArrayList: fast random access by index, good for most list operations. LinkedList: fast insertions/deletions at ends, slow random access. HashSet: stores unique elements, fast membership testing, no order guarantee.",
        "explanation": "Choose based on access patterns: index-based access → ArrayList, frequent insert/delete at ends → LinkedList, uniqueness/membership → HashSet.",
        "hints": [
            "Think about what operation you do most often.",
            "ArrayList uses an array internally (index access is fast).",
            "HashSet uses hashing (membership test is fast).",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "java_questions",
        "purpose": "transfer",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # RETENTION QUESTIONS
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "java.retention.classes_objects_java.01",
        "domain": "java",
        "skill_id": "java.classes_objects_java",
        "objective_id": "java.classes_objects_java.obj.define",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "easy",
        "question": "Which keyword defines a class in Java?",
        "options": ["object", "class", "struct", "interface"],
        "correct_index": 1,
        "answer": "class",
        "explanation": "The class keyword defines a blueprint for creating objects.",
        "hints": [
            "class is the keyword.",
            "Java doesn't use struct for classes.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "java_questions",
        "purpose": "retention",
    },

    # JAVA JVM ARCHITECTURE
    {
        "id": "java.obj.jvm_architecture.01",
        "domain": "java",
        "skill_id": "java.jvm_architecture",
        "objective_id": "java.jvm_architecture.obj.jvm",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "What does the JVM do?",
        "options": ["Executes Java bytecode and provides runtime services", "Compiles Java source code", "Converts bytecode to source code", "Manages only memory allocation"],
        "correct_index": 0,
        "answer": "Executes Java bytecode and provides runtime services like garbage collection.",
        "explanation": "The JVM (Java Virtual Machine) executes compiled Java bytecode and provides services like memory management, security, and JIT compilation.",
        "hints": [
            "JVM runs bytecode, not Java source code directly.",
            "JVM provides runtime services like garbage collection.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "java_questions",
        "purpose": "diagnostic",
    },
    {
        "id": "java.obj.bytecode.01",
        "domain": "java",
        "skill_id": "java.bytecode",
        "objective_id": "java.bytecode.obj.compile",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "easy",
        "question": "What tool compiles Java source to bytecode?",
        "options": ["javac", "java", "jar", "jdb"],
        "correct_index": 0,
        "answer": "javac",
        "explanation": "javac is the Java compiler that translates .java source files into .class bytecode files.",
        "hints": [
            "javac is the Java compiler.",
            "java runs the compiled bytecode.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "java_questions",
        "purpose": "diagnostic",
    },
    {
        "id": "java.obj.jre_jdk.01",
        "domain": "java",
        "skill_id": "java.jre_jdk",
        "objective_id": "java.jre_jdk.obj.difference",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "easy",
        "question": "What does JDK stand for?",
        "options": ["Java Development Kit", "Java Runtime Environment", "Java Virtual Machine", "Java Standard Library"],
        "correct_index": 0,
        "answer": "Java Development Kit",
        "explanation": "JDK stands for Java Development Kit, which includes the JRE plus development tools like javac.",
        "hints": [
            "JDK includes tools for developing Java programs.",
            "JRE is just for running Java programs.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "java_questions",
        "purpose": "diagnostic",
    },
    {
        "id": "java.obj.streams_lambda.01",
        "domain": "java",
        "skill_id": "java.streams_lambda",
        "objective_id": "java.streams_lambda.obj.stream",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "What is a Java Stream?",
        "options": ["A sequence of elements supporting operations", "A connection to a file", "A type of loop", "A type of exception"],
        "correct_index": 0,
        "answer": "A sequence of elements supporting operations",
        "explanation": "A Java Stream is a sequence of elements that supports aggregate operations like filter, map, and collect.",
        "hints": [
            "Streams process collections of elements.",
            "Streams support operations like filter, map, reduce.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "java_questions",
        "purpose": "diagnostic",
    },
    {
        "id": "java.obj.multithreading.01",
        "domain": "java",
        "skill_id": "java.multithreading",
        "objective_id": "java.multithreading.obj.thread",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "How do you create a thread in Java?",
        "options": ["Implement Runnable", "Extend Thread", "Both a and b", "Neither"],
        "correct_index": 2,
        "answer": "Both a and b",
        "explanation": "You can create threads by implementing Runnable or extending Thread class.",
        "hints": [
            "Implement Runnable interface or extend Thread class.",
            "Both approaches create executable threads.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "java_questions",
        "purpose": "diagnostic",
    },

    {
        "id": "java.obj.garbage_collection_java.01",
        "domain": "java",
        "skill_id": "java.garbage_collection_java",
        "objective_id": "java.garbage_collection_java.obj.collect",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "What does Java garbage collection do?",
        "options": ["Reclaims memory from unreachable objects", "Compiles Java source", "Runs bytecode", "Creates objects"],
        "correct_index": 0,
        "answer": "Reclaims memory from unreachable objects",
        "explanation": "Java GC automatically frees memory occupied by objects that are no longer reachable.",
        "hints": [
            "GC frees memory from unreachable objects.",
            "Programmers don't manually free memory in Java.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "java_questions",
        "purpose": "diagnostic",
    },
    {
        "id": "java.obj.final_keyword.01",
        "domain": "java",
        "skill_id": "java.final_keyword",
        "objective_id": "java.final_keyword.obj.define",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "easy",
        "question": "What does final mean for a variable in Java?",
        "options": ["Cannot be reassigned", "Cannot be accessed", "Cannot be declared", "Cannot be used"],
        "correct_index": 0,
        "answer": "Cannot be reassigned",
        "explanation": "A final variable can only be assigned once - its value cannot be changed after initialization.",
        "hints": [
            "final prevents reassignment.",
            "final variables are constants after initialization.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "java_questions",
        "purpose": "diagnostic",
    },
    {
        "id": "java.obj.arrays.01",
        "domain": "java",
        "skill_id": "java.arrays",
        "objective_id": "java.arrays.obj.access",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "easy",
        "question": "How do you declare an array in Java?",
        "options": ["int[] arr = new int[5];", "array arr = new array[5];", "list arr = new list[5];", "vector arr = new vector[5];"],
        "correct_index": 0,
        "answer": "int[] arr = new int[5];",
        "explanation": "Java arrays are declared with type[] name = new type[size]; syntax.",
        "hints": [
            "Java array syntax: type[] name = new type[size];",
            "int[] arr = new int[5]; creates an array of 5 ints.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "java_questions",
        "purpose": "diagnostic",
    },
    {
        "id": "java.obj.packages.01",
        "domain": "java",
        "skill_id": "java.packages",
        "objective_id": "java.packages.obj.define",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "easy",
        "question": "What does the package keyword do?",
        "options": ["Groups related classes", "Creates objects", "Defines methods", "Allocates memory"],
        "correct_index": 0,
        "answer": "Groups related classes",
        "explanation": "The package keyword groups related classes into a namespace to prevent name collisions.",
        "hints": [
            "packages organize related classes.",
            "package com.example.myapp; groups classes into a namespace.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "java_questions",
        "purpose": "diagnostic",
    },
]

JAVA_QUESTION_BY_ID: Dict[str, Dict[str, Any]] = {q["id"]: q for q in JAVA_QUESTIONS}


def get_java_questions(skill_id: Optional[str] = None, limit: Optional[int] = None, purpose: Optional[str] = None) -> List[Dict[str, Any]]:
    result = JAVA_QUESTIONS
    if skill_id:
        result = [q for q in result if q.get("skill_id") == skill_id]
    if purpose:
        result = [q for q in result if q.get("purpose", "diagnostic") == purpose]
    if limit:
        result = result[:limit]
    return result


def get_java_question(question_id: str) -> Optional[Dict[str, Any]]:
    return JAVA_QUESTION_BY_ID.get(question_id)


def get_java_questions_by_objective(objective_id: str, purpose: Optional[str] = None) -> List[Dict[str, Any]]:
    result = [q for q in JAVA_QUESTIONS if q.get("objective_id") == objective_id]
    if purpose:
        result = [q for q in result if q.get("purpose", "diagnostic") == purpose]
    return result


__all__ = [
    "JAVA_QUESTIONS",
    "JAVA_QUESTION_BY_ID",
    "get_java_questions",
    "get_java_question",
    "get_java_questions_by_objective",
]
