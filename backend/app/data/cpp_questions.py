"""C++ programming language question bank."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

CPP_QUESTIONS: List[Dict[str, Any]] = [
    # ════════════════════════════════════════════════════════════════════════════
    # C++ CLASSES AND OBJECTS
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "cpp.obj.classes_objects.01",
        "domain": "cpp",
        "skill_id": "cpp.classes_objects",
        "objective_id": "cpp.classes_objects.obj.define",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "easy",
        "question": "Which keyword defines a class in C++?",
        "options": ["struct", "class", "object", "interface"],
        "correct_index": 1,
        "answer": "class",
        "explanation": "The class keyword defines a user-defined type with data members and member functions.",
        "hints": [
            "class is the C++ keyword for defining a class.",
            "struct can also define classes but class is more common for OOP.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "cpp_questions",
        "purpose": "diagnostic",
    },
    {
        "id": "cpp.obj.classes_objects.02",
        "domain": "cpp",
        "skill_id": "cpp.classes_objects",
        "objective_id": "cpp.classes_objects.obj.access",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "What is the default access level for class members in C++?",
        "options": ["public", "private", "protected", "internal"],
        "correct_index": 1,
        "answer": "private",
        "explanation": "Unlike struct (default public), class members default to private access.",
        "hints": [
            "class and struct differ in default access.",
            "class members are private by default.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "cpp_questions",
        "purpose": "diagnostic",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # C++ INHERITANCE
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "cpp.obj.inheritance.01",
        "domain": "cpp",
        "skill_id": "cpp.inheritance",
        "objective_id": "cpp.inheritance.obj.public",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "In public inheritance, the derived class is-a kind of base class:",
        "options": ["True", "False", "Only if virtual", "Only if abstract"],
        "correct_index": 0,
        "answer": "True",
        "explanation": "Public inheritance models an is-a relationship — derived objects can be used wherever base objects are expected.",
        "hints": [
            "Public inheritance means is-a.",
            "A derived object can be treated as a base object.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "cpp_questions",
        "purpose": "diagnostic",
    },
    {
        "id": "cpp.obj.inheritance.02",
        "domain": "cpp",
        "skill_id": "cpp.inheritance",
        "objective_id": "cpp.inheritance.obj.slicing",
        "type": "output_prediction",
        "format": "output_prediction",
        "difficulty": "hard",
        "question": "What happens when a Derived object is assigned to a Base object by value?",
        "answer": "Object slicing — only the Base portion is copied, Derived-specific data is lost.",
        "explanation": "Assigning a Derived object to a Base variable by value slices off the Derived-specific parts — only the Base sub-object is copied.",
        "hints": [
            "By-value assignment copies only the Base sub-object.",
            "Derived-specific members are not copied.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "cpp_questions",
        "purpose": "diagnostic",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # C++ POLYMORPHISM
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "cpp.obj.polymorphism.01",
        "domain": "cpp",
        "skill_id": "cpp.polymorphism",
        "objective_id": "cpp.polymorphism.obj.virtual",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "What keyword enables dynamic dispatch in C++?",
        "options": ["static", "virtual", "override", "final"],
        "correct_index": 1,
        "answer": "virtual",
        "explanation": "The virtual keyword enables runtime polymorphism through the vtable mechanism.",
        "hints": [
            "virtual functions are resolved at runtime.",
            "Without virtual, calls are resolved at compile time (static binding).",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "cpp_questions",
        "purpose": "diagnostic",
    },
    {
        "id": "cpp.obj.polymorphism.02",
        "domain": "cpp",
        "skill_id": "cpp.polymorphism",
        "objective_id": "cpp.polymorphism.obj.vtable",
        "type": "output_prediction",
        "format": "output_prediction",
        "difficulty": "hard",
        "question": "What prints?\nclass Base { public: virtual void show() { printf(\"Base\\n\"); } };\nclass Derived : public Base { public: void show() { printf(\"Derived\\n\"); } };\nBase *b = new Derived();\nb->show();",
        "answer": "Derived",
        "explanation": "Because show() is virtual, the call b->show() is resolved at runtime based on the actual object type (Derived), not the pointer type (Base*).",
        "hints": [
            "show() is virtual — runtime dispatch.",
            "The actual object is Derived, so Derived::show() runs.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "cpp_questions",
        "purpose": "diagnostic",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # C++ CONSTRUCTORS AND DESTRUCTORS
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "cpp.obj.constructors_destructors.01",
        "domain": "cpp",
        "skill_id": "cpp.constructors_destructors",
        "objective_id": "cpp.constructors_destructors.obj.order",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "In what order are destructors called for a derived class object?",
        "options": ["Derived first, then Base", "Base first, then Derived", "Only Derived", "Only Base"],
        "correct_index": 0,
        "answer": "Derived first, then Base",
        "explanation": "Destruction is the reverse of construction: derived class destructor runs first, then base class destructor.",
        "hints": [
            "Construction: base first, then derived.",
            "Destruction is the exact reverse order.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "cpp_questions",
        "purpose": "diagnostic",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # C++ OPERATOR OVERLOADING
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "cpp.obj.operator_overloading.01",
        "domain": "cpp",
        "skill_id": "cpp.operator_overloading",
        "objective_id": "cpp.operator_overloading.obj.syntax",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "Which operator CANNOT be overloaded in C++?",
        "options": ["+", "::", "()", "->"],
        "correct_index": 1,
        "answer": "::",
        "explanation": "The scope resolution operator :: cannot be overloaded in C++.",
        "hints": [
            ":: is the scope resolution operator.",
            "Most operators can be overloaded, but :: cannot.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "cpp_questions",
        "purpose": "diagnostic",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # C++ TEMPLATES
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "cpp.obj.templates.01",
        "domain": "cpp",
        "skill_id": "cpp.templates",
        "objective_id": "cpp.templates.obj.function",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "What does template <typename T> do?",
        "options": ["Defines a class", "Declares a type parameter for generic code", "Creates a new type", "Defines a macro"],
        "correct_index": 1,
        "answer": "Declares a type parameter for generic code",
        "explanation": "template <typename T> introduces a type parameter T that can be used to write generic functions and classes.",
        "hints": [
            "Templates enable generic programming.",
            "T is a placeholder for any type.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "cpp_questions",
        "purpose": "diagnostic",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # C++ STL CONTAINERS
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "cpp.obj.stl_containers.01",
        "domain": "cpp",
        "skill_id": "cpp.stl_containers",
        "objective_id": "cpp.stl_containers.obj.vector",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "easy",
        "question": "Which STL container provides dynamic arrays?",
        "options": ["std::list", "std::vector", "std::map", "std::set"],
        "correct_index": 1,
        "answer": "std::vector",
        "explanation": "std::vector is a dynamic array that can grow and shrink at runtime.",
        "hints": [
            "vector is the dynamic array container.",
            "list is a linked list, map is key-value, set is unique elements.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "cpp_questions",
        "purpose": "diagnostic",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # C++ SMART POINTERS
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "cpp.obj.smart_pointers.01",
        "domain": "cpp",
        "skill_id": "cpp.smart_pointers",
        "objective_id": "cpp.smart_pointers.obj.unique",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "Which smart pointer enforces sole ownership?",
        "options": ["std::shared_ptr", "std::unique_ptr", "std::weak_ptr", "std::auto_ptr"],
        "correct_index": 1,
        "answer": "std::unique_ptr",
        "explanation": "std::unique_ptr owns the resource exclusively — it cannot be copied, only moved.",
        "hints": [
            "unique_ptr = one owner at a time.",
            "shared_ptr allows multiple owners.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "cpp_questions",
        "purpose": "diagnostic",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # C++ EXCEPTION HANDLING
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "cpp.obj.exception_handling_cpp.01",
        "domain": "cpp",
        "skill_id": "cpp.exception_handling_cpp",
        "objective_id": "cpp.exception_handling_cpp.obj.try_catch",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "easy",
        "question": "Which block catches exceptions in C++?",
        "options": ["try", "catch", "throw", "finally"],
        "correct_index": 1,
        "answer": "catch",
        "explanation": "catch blocks handle exceptions thrown in the preceding try block. C++ has no finally keyword.",
        "hints": [
            "try contains code that might throw.",
            "catch handles the exception.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "cpp_questions",
        "purpose": "diagnostic",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # RETEST QUESTIONS
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "cpp.retest.classes_objects.01",
        "domain": "cpp",
        "skill_id": "cpp.classes_objects",
        "objective_id": "cpp.classes_objects.obj.define",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "What is the difference between struct and class default access in C++?",
        "options": ["struct members are public by default; class members are private by default", "struct members are private by default; class members are public by default", "Both are public by default", "Both are private by default"],
        "correct_index": 0,
        "answer": "struct members are public by default; class members are private by default.",
        "explanation": "The only difference between struct and class in C++ is default member access: struct = public, class = private.",
        "hints": [
            "Think about default access levels.",
            "struct was inherited from C where all members are public.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "cpp_questions",
        "purpose": "retest",
    },
    {
        "id": "cpp.retest.polymorphism.01",
        "domain": "cpp",
        "skill_id": "cpp.polymorphism",
        "objective_id": "cpp.polymorphism.obj.virtual",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "Without virtual, b->show() calls Base::show() even if b points to Derived:",
        "options": ["True", "False"],
        "correct_index": 0,
        "answer": "True",
        "explanation": "Without virtual, the call is resolved at compile time based on the pointer type (Base*), so Base::show() is called.",
        "hints": [
            "Non-virtual functions use static binding.",
            "The pointer type determines which function runs.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "cpp_questions",
        "purpose": "retest",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # TRANSFER QUESTIONS
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "cpp.transfer.smart_pointers.01",
        "domain": "cpp",
        "skill_id": "cpp.smart_pointers",
        "objective_id": "cpp.smart_pointers.obj.memory_management",
        "type": "short_answer",
        "format": "short_answer",
        "difficulty": "hard",
        "question": "Explain when to use unique_ptr vs shared_ptr vs weak_ptr.",
        "answer": "unique_ptr: sole ownership, automatic cleanup when it goes out of scope. shared_ptr: shared ownership with reference counting, cleanup when last owner releases. weak_ptr: non-owning observer of a shared_ptr, breaks reference cycles.",
        "explanation": "Choose based on ownership semantics: unique for exclusive, shared for shared, weak for observing without owning.",
        "hints": [
            "Think about who owns the resource.",
            "shared_ptr uses reference counting.",
            "weak_ptr doesn't increase the reference count.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "cpp_questions",
        "purpose": "transfer",
    },

    # ════════════════════════════════════════════════════════════════════════════
    # RETENTION QUESTIONS
    # ════════════════════════════════════════════════════════════════════════════
    {
        "id": "cpp.retention.classes_objects.01",
        "domain": "cpp",
        "skill_id": "cpp.classes_objects",
        "objective_id": "cpp.classes_objects.obj.define",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "easy",
        "question": "What is the default access specifier for class members?",
        "options": ["public", "private", "protected"],
        "correct_index": 1,
        "answer": "private",
        "explanation": "Class members are private by default in C++.",
        "hints": [
            "class defaults to private access.",
            "struct defaults to public access.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "cpp_questions",
        "purpose": "retention",
    },

    # C++ object_lifetime
    {
        "id": "cpp.obj.object_lifetime.01",
        "domain": "cpp",
        "skill_id": "cpp.object_lifetime",
        "objective_id": "cpp.object_lifetime.obj.lifetime",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "When is a local object destroyed?",
        "options": ["When the function returns", "When the program ends", "Never", "When it goes out of scope"],
        "correct_index": 3,
        "answer": "When it goes out of scope",
        "explanation": "Local objects are destroyed when they go out of scope, which for block-local variables is at the closing brace of the block.",
        "hints": [
            "Local objects live in the enclosing block.",
            "The destructor runs when the block ends.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "cpp_questions",
        "purpose": "diagnostic",
    },
    {
        "id": "cpp.obj.move_semantics.01",
        "domain": "cpp",
        "skill_id": "cpp.move_semantics",
        "objective_id": "cpp.move_semantics.obj.move",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "What does std::move do?",
        "options": ["Moves data immediately", "Casts to rvalue reference", "Copies data", "Deletes the object"],
        "correct_index": 1,
        "answer": "Casts to rvalue reference",
        "explanation": "std::move doesn't move anything by itself — it casts its argument to an rvalue reference, enabling move constructors/assignment.",
        "hints": [
            "std::move is a cast, not a move operation.",
            "It enables the move constructor to be selected.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "cpp_questions",
        "purpose": "diagnostic",
    },
    {
        "id": "cpp.obj.namespaces.01",
        "domain": "cpp",
        "skill_id": "cpp.namespaces",
        "objective_id": "cpp.namespaces.obj.define",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "easy",
        "question": "What is a namespace used for?",
        "options": ["Grouping related identifiers", "Creating objects", "Defining functions", "Allocating memory"],
        "correct_index": 0,
        "answer": "Grouping related identifiers",
        "explanation": "Namespaces group related identifiers into a named scope to prevent name collisions.",
        "hints": [
            "Namespaces organize code into logical groups.",
            "They prevent name collisions between libraries.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "cpp_questions",
        "purpose": "diagnostic",
    },
    # C++ retest questions
    {
        "id": "cpp.retest.object_lifetime.01",
        "domain": "cpp",
        "skill_id": "cpp.object_lifetime",
        "objective_id": "cpp.object_lifetime.obj.lifetime",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "When is a static local variable destroyed?",
        "options": ["When the function returns", "When the program ends", "Never", "When it goes out of scope"],
        "correct_index": 1,
        "answer": "When the program ends",
        "explanation": "Static local variables persist for the lifetime of the program — they're initialized once and destroyed at program exit.",
        "hints": [
            "Static locals persist across function calls.",
            "They're destroyed when the program terminates.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "cpp_questions",
        "purpose": "retest",
    },
    # C++ transfer question
    {
        "id": "cpp.transfer.move_semantics.01",
        "domain": "cpp",
        "skill_id": "cpp.move_semantics",
        "objective_id": "cpp.move_semantics.obj.move",
        "type": "short_answer",
        "format": "short_answer",
        "difficulty": "hard",
        "question": "Explain the difference between copy and move semantics in C++.",
        "answer": "Copy semantics duplicate the entire object (deep or shallow copy). Move semantics transfer ownership of resources from a temporary object to another, leaving the source in a valid but unspecified state. Move is more efficient for expensive-to-copy resources.",
        "explanation": "Copy creates an independent duplicate; move transfers ownership, avoiding expensive copies.",
        "hints": [
            "Copy duplicates; move transfers ownership.",
            "Move leaves the source in a valid but unspecified state.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "cpp_questions",
        "purpose": "transfer",
    },
    # C++ retention question
    {
        "id": "cpp.retention.classes_objects.02",
        "domain": "cpp",
        "skill_id": "cpp.classes_objects",
        "objective_id": "cpp.classes_objects.obj.define",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "easy",
        "question": "What is the default access for class members?",
        "options": ["public", "private", "protected", "internal"],
        "correct_index": 1,
        "answer": "private",
        "explanation": "Class members are private by default in C++.",
        "hints": [
            "class defaults to private access.",
            "struct defaults to public access.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "cpp_questions",
        "purpose": "retention",
    },

    # C++ encapsulation
    {
        "id": "cpp.obj.encapsulation.01",
        "domain": "cpp",
        "skill_id": "cpp.encapsulation",
        "objective_id": "cpp.encapsulation.obj.define",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "What is encapsulation in C++?",
        "options": ["Hiding data inside a class", "Inheriting from another class", "Using templates", "Using pointers"],
        "correct_index": 0,
        "answer": "Hiding data inside a class",
        "explanation": "Encapsulation bundles data and methods together, hiding internal state and requiring access through methods.",
        "hints": [
            "Encapsulation bundles data and methods together.",
            "Private members are hidden from outside access.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "cpp_questions",
        "purpose": "diagnostic",
    },
    {
        "id": "cpp.obj.stl_algorithms.01",
        "domain": "cpp",
        "skill_id": "cpp.stl_algorithms",
        "objective_id": "cpp.stl_algorithms.obj.use",
        "type": "mcq",
        "format": "conceptual_mcq",
        "difficulty": "medium",
        "question": "Which header provides std::sort?",
        "options": ["<algorithm>", "<vector>", "<iostream>", "<string>"],
        "correct_index": 0,
        "answer": "<algorithm>",
        "explanation": "std::sort is defined in the <algorithm> header.",
        "hints": [
            "std::sort is in the <algorithm> header.",
            "Include <algorithm> to use sorting algorithms.",
        ],
        "misconception_signals": [],
        "trust_status": "draft",
        "source_bank": "cpp_questions",
        "purpose": "diagnostic",
    },
]

CPP_QUESTION_BY_ID: Dict[str, Dict[str, Any]] = {q["id"]: q for q in CPP_QUESTIONS}


def get_cpp_questions(skill_id: Optional[str] = None, limit: Optional[int] = None, purpose: Optional[str] = None) -> List[Dict[str, Any]]:
    result = CPP_QUESTIONS
    if skill_id:
        result = [q for q in result if q.get("skill_id") == skill_id]
    if purpose:
        result = [q for q in result if q.get("purpose", "diagnostic") == purpose]
    if limit:
        result = result[:limit]
    return result


def get_cpp_question(question_id: str) -> Optional[Dict[str, Any]]:
    return CPP_QUESTION_BY_ID.get(question_id)


def get_cpp_questions_by_objective(objective_id: str, purpose: Optional[str] = None) -> List[Dict[str, Any]]:
    result = [q for q in CPP_QUESTIONS if q.get("objective_id") == objective_id]
    if purpose:
        result = [q for q in result if q.get("purpose", "diagnostic") == purpose]
    return result


__all__ = [
    "CPP_QUESTIONS",
    "CPP_QUESTION_BY_ID",
    "get_cpp_questions",
    "get_cpp_question",
    "get_cpp_questions_by_objective",
]
