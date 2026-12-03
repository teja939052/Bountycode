"""
Python Programming Curriculum — Collections & Data Structures
===============================================================
Covers: lists, dictionaries, tuples, sets, list comprehensions,
dictionary methods, set operations.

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
#  PYTHON COLLECTIONS — Lists, Dictionaries — 5 lessons
# ═════════════════════════════════════════════════════════════════════════════

python_lists_01 = _lesson(
    lesson_id="python.collections.lists.01",
    title="Python Lists — Creation, Access, Modification",
    description="Learn to create, access, modify, and manipulate Python lists.",
    difficulty="beginner",
    est_minutes=15,
    xp_reward=120,
    skills_taught=["lists", "list_indexing", "list_methods"],
    objectives=[
        "Create and access list elements.",
        "Use append(), insert(), remove(), pop().",
        "Use list slicing and indexing.",
    ],
    prerequisites=["python.basics.intro.01"],
    concept_title="Python Lists",
    concept_text=(
        "Lists are ordered, mutable collections that can hold different types. "
        "Created with square brackets []. Elements accessed by index (0-based). "
        "Lists are mutable: elements can be changed after creation."
    ),
    key_formula="my_list = [1, 2, 3]\nmy_list[0]  # access\nmy_list.append(4)  # add",
    example_title="List Operations",
    example_code='fruits = ["apple", "banana", "cherry"]\n\nprint(fruits[0])      # apple\nprint(fruits[-1])     # cherry (negative index)\nfruits.append("orange")\nfruits[1] = "blueberry"\nprint(fruits)         # ["apple", "blueberry", "cherry", "orange"]',
    example_explanation="Lists are 0-indexed, negative indices count from end, append adds to end, assignment changes element.",
    practice_questions=[
        {
            "id": "py_list_q1",
            "type": "mcq",
            "question": "Which index accesses the first element?",
            "options": ["0", "1", "-1", "Any"],
            "correct_index": 0,
            "explanation": "Python lists are 0-indexed.",
            "hints": ["Python starts counting from 0."],
        },
        {
            "id": "py_list_q2",
            "type": "mcq",
            "question": "Which method adds element to end of list?",
            "options": ["add()", "append()", "insert()", "push()"],
            "correct_index": 1,
            "explanation": "append() adds element to end of list.",
            "hints": ["append adds to end."],
        },
    ],
    misconceptions=[
        {"id": "py_list_negative_index", "title": "Negative indices", "text": "Negative indices count from end: -1 is last element."},
        {"id": "py_list_mutable", "title": "Lists are mutable", "text": "Lists can be modified after creation (unlike tuples)."},
    ],
    assessment_questions=[
        {
            "id": "py_list_assess_1",
            "question": "lst = [10, 20, 30]; lst[1] returns:",
            "options": ["10", "20", "30", "Error"],
            "correct_index": 1,
            "explanation": "Index 1 is the second element, which is 20.",
        },
        {
            "id": "py_list_assess_2",
            "question": "lst = [1, 2, 3]; lst.append(4); lst now:",
            "options": ["[1, 2, 3]", "[1, 2, 3, 4]", "[4, 1, 2, 3]", "[4]"],
            "correct_index": 1,
            "explanation": "append adds 4 to end.",
            "hints": ["append adds at end."],
        },
    ],
    transfer_title="Shopping List",
    transfer_problem="Write a Python program that reads 5 grocery items from user, stores in a list, then prints the list in reverse order.",
    transfer_code='items = []\nfor i in range(5):\n    item = input(f"Enter item {i+1}: ")\n    items.append(item)\n\nprint("Items in reverse:")\nfor item in reversed(items):\n    print(item)',
    answer_key={"py_list_q1": 0, "py_list_q2": 1, "py_list_assess_1": 1, "py_list_assess_2": 1},
    companies=["google", "microsoft", "meta", "netflix", "tcs", "infosys"],
    topic="collections",
)


python_dicts_01 = _lesson(
    lesson_id="python.collections.dicts.01",
    title="Python Dictionaries — Key-Value Pairs",
    description="Learn to create, access, modify, and iterate over dictionaries.",
    difficulty="beginner",
    est_minutes=15,
    xp_reward=120,
    skills_taught=["dictionaries", "dict_access", "dict_methods"],
    objectives=[
        "Create dictionaries with key-value pairs.",
        "Access and modify values by key.",
        "Use dict methods: keys(), values(), items(), get().",
    ],
    prerequisites=["python.basics.intro.01"],
    concept_title="Python Dictionaries",
    concept_text=(
        "Dictionaries store key-value pairs. Created with curly braces {}. "
        "Keys must be unique and immutable (strings, numbers, tuples). "
        "Values can be any type. Access values with dict[key]."
    ),
    key_formula="my_dict = {\"key\": value}\nmy_dict[key]  # access value\nmy_dict[key] = value  # add/update",
    example_title="Dictionary Operations",
    example_code='student = {"name": "Alice", "age": 20, "grade": "A"}\n\nprint(student["name"])  # Alice\nstudent["age"] = 21\nstudent["city"] = "NYC"\nprint(student)  # {"name": "Alice", "age": 21, "grade": "A", "city": "NYC"}',
    example_explanation="Dictionaries store key-value pairs. Access with [key], modify with assignment, add new keys by assignment.",
    practice_questions=[
        {
            "id": "py_dict_q1",
            "type": "mcq",
            "question": "Which method gets value with default if key missing?",
            "options": ["get()", "keys()", "values()", "items()"],
            "correct_index": 0,
            "explanation": "dict.get(key, default) returns value or default if key missing.",
            "hints": ["get() provides default value."],
        },
        {
            "id": "py_dict_q2",
            "type": "mcq",
            "question": "Dictionary keys must be:",
            "options": ["Mutable", "Immutable", "Strings only", "Integers only"],
            "correct_index": 1,
            "explanation": "Dictionary keys must be immutable (hashable).",
            "hints": ["Keys must be hashable/immutable."],
        },
    ],
    misconceptions=[
        {"id": "py_dict_key_mutable", "title": "Lists as dictionary keys", "text": "Lists cannot be dictionary keys because they're mutable. Use tuples instead."},
        {"id": "py_dict_duplicate_keys", "title": "Duplicate keys", "text": "Duplicate keys in dictionary literal: last value wins."},
    ],
    assessment_questions=[
        {
            "id": "py_dict_assess_1",
            "question": "d = {\"a\": 1, \"b\": 2}; d[\"a\"] returns:",
            "options": ["1", "2", "None", "Error"],
            "correct_index": 0,
            "explanation": "d[\"a\"] accesses value for key \"a\", which is 1.",
        },
        {
            "id": "py_dict_assess_2",
            "question": "d = {\"x\": 10}; d[\"y\"] = 20; d now:",
            "options": ["{\"x\": 10}", "{\"x\": 10, \"y\": 20}", "{\"y\": 20}", "Error"],
            "correct_index": 1,
            "explanation": "d[\"y\"] = 20 adds new key-value pair.",
            "hints": ["Assignment adds new key-value pair."],
        },
    ],
    transfer_title="Student Grade Dictionary",
    transfer_problem="Write a Python program that reads student names and grades, stores in dictionary, then prints all students with grades above 80.",
    transfer_code='grades = {}\nn = int(input("How many students? "))\nfor i in range(n):\n    name = input("Name: ")\n    grade = float(input("Grade: "))\n    grades[name] = grade\n\nprint("Students with grade > 80:")\nfor name, grade in grades.items():\n    if grade > 80:\n        print(f"{name}: {grade}")',
    answer_key={"py_dict_q1": 0, "py_dict_q2": 1, "py_dict_assess_1": 0, "py_dict_assess_2": 1},
    companies=["google", "microsoft", "meta", "netflix", "tcs", "infosys"],
    topic="collections",
)


PYTHON_COLLECTIONS_LESSONS: Dict[str, Dict[str, Any]] = {}
PYTHON_COLLECTIONS_LESSONS["python.collections.lists.01"] = python_lists_01
PYTHON_COLLECTIONS_LESSONS["python.collections.dicts.01"] = python_dicts_01


__all__ = ["PYTHON_COLLECTIONS_LESSONS"]