"""Hand-crafted lesson content for SQL & DBMS batch 3 (lessons 21-30).

Lesson ID format: sql-l{level:02d}-{lesson:02d}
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


HAND_CRAFTED_SQL_BATCH3_LESSONS: dict[str, dict[str, Any]] = {}

HAND_CRAFTED_SQL_BATCH3_LESSONS.update(dict([

    # =========================================================================
    # SQL BATCH 3 (lessons 21-30)
    # =========================================================================
    _lesson(
        lesson_id="sql-l03-01",
        theory=(
            "JOIN: combine rows from two tables based on a related column. INNER JOIN returns "
            "only matching rows from both tables."
        ),
        analogy=(
            "JOIN is like matching students to classrooms using their student ID."
        ),
        sections=[
            {
                "heading": "INNER JOIN",
                "body": "SELECT s.name, c.class_name FROM students s INNER JOIN classes c ON s.class_id = c.id;",
            },
        ],
        code_example=_code(
            "SELECT s.name, c.class_name FROM students s INNER JOIN classes c ON s.class_id = c.id;"
        ),
        common_mistakes=[
            {"mistake": "Forgetting ON clause", "fix": "Always specify join condition with ON."},
        ],
        exercise={
            "description": "INNER JOIN students and classes on class_id.",
            "starter_code": "SELECT * FROM students INNER JOIN enrollments ON students.id = enrollments.student_id;",
            "hints": "SELECT * FROM students INNER JOIN enrollments ON students.id = enrollments.student_id;",
            "expected_output": "SELECT * FROM students INNER JOIN enrollments ON students.id = enrollments.student_id;",
        },
        quiz={
            "question": "INNER JOIN returns?",
            "options": ["matching rows from both tables", "all rows from both tables", "only right rows", "nothing"],
            "correct": 0,
            "explanation": "INNER JOIN returns matching rows from both tables.",
        },
        key_takeaways=[
            "INNER JOIN combines rows based on join condition",
            "Always specify ON clause",
            "SQL rule",
        ],
        next_steps="Learn LEFT JOIN.",
    ),
    _lesson(
        lesson_id="sql-l03-02",
        theory=(
            "LEFT JOIN: returns all rows from left table, and matched rows from right table. "
            "Unmatched right columns are NULL."
        ),
        analogy=(
            "LEFT JOIN is like keeping all students, filling right with NULL if no match."
        ),
        sections=[
            {
                "heading": "LEFT JOIN",
                "body": "SELECT * FROM table1 LEFT JOIN table2 ON table1.id = table2.id;",
            },
        ],
        code_example=_code(
            "SELECT * FROM students LEFT JOIN enrollments ON students.id = enrollments.student_id;"
        ),
        common_mistakes=[
            {"mistake": "Thinking LEFT JOIN drops unmatched left rows", "fix": "LEFT JOIN keeps all left table rows."},
        ],
        exercise={
            "description": "LEFT JOIN students and enrollments on student_id.",
            "starter_code": "SELECT * FROM students LEFT JOIN enrollments ON students.id = enrollments.student_id;",
            "hints": "SELECT * FROM students LEFT JOIN enrollments ON students.id = enrollments.student_id;",
            "expected_output": "SELECT * FROM students LEFT JOIN enrollments ON students.id = enrollments.student_id;",
        },
        quiz={
            "question": "LEFT JOIN returns?",
            "options": ["all right rows + matched left rows", "only matching rows", "only left rows", "nothing"],
            "correct": 0,
            "explanation": "RIGHT JOIN keeps all right table rows.",
        },
        key_takeaways=[
            "LEFT JOIN keeps all left table rows",
            "Unmatched right columns are NULL",
            "SQL rule",
        ],
        next_steps="Learn RIGHT JOIN.",
    ),
    _lesson(
        lesson_id="sql-l03-03",
        theory=(
            "RIGHT JOIN: returns all rows from right table, and matched rows from left table. "
            "Unmatched left columns are NULL."
        ),
        analogy=(
            "RIGHT JOIN is like keeping all right table rows, filling left with NULL if no match."
        ),
        sections=[
            {
                "heading": "RIGHT JOIN",
                "body": "SELECT * FROM table1 RIGHT JOIN table2 ON table1.id = table2.id;",
            },
        ],
        code_example=_code(
            "SELECT * FROM students RIGHT JOIN enrollments ON students.id = enrollments.student_id;"
        ),
        common_mistakes=[
            {"mistake": "Thinking RIGHT JOIN drops unmatched right rows", "fix": "RIGHT JOIN keeps all right table rows."},
        ],
        exercise={
            "description": "RIGHT JOIN students and enrollments on student_id.",
            "starter_code": "SELECT * FROM students RIGHT JOIN enrollments ON students.id = enrollments.student_id;",
            "hints": "SELECT * FROM students RIGHT JOIN enrollments ON students.id = enrollments.student_id;",
            "expected_output": "SELECT * FROM students RIGHT JOIN enrollments ON students.id = enrollments.student_id;",
        },
        quiz={
            "question": "RIGHT JOIN returns?",
            "options": ["all right rows + matched left rows", "only matching rows", "only left rows", "nothing"],
            "correct": 0,
            "explanation": "RIGHT JOIN keeps all right table rows.",
        },
        key_takeaways=[
            "RIGHT JOIN keeps all right table rows",
            "Unmatched left columns are NULL",
            "SQL rule",
        ],
        next_steps="Learn FULL OUTER JOIN.",
    ),
    _lesson(
        lesson_id="sql-l03-04",
        theory=(
            "FULL OUTER JOIN: returns all rows when there is a match in either left or right table."
        ),
        analogy=(
            "FULL OUTER JOIN is like keeping all rows from both tables, filling missing with NULL."
        ),
        sections=[
            {
                "heading": "FULL OUTER JOIN",
                "body": "SELECT * FROM table1 FULL OUTER JOIN table2 ON table1.id = table2.id;",
            },
        ],
        code_example=_code(
            "SELECT * FROM students FULL OUTER JOIN enrollments ON students.id = enrollments.student_id;"
        ),
        common_mistakes=[
            {"mistake": "Thinking MySQL supports FULL OUTER JOIN", "fix": "MySQL does not support FULL OUTER JOIN directly."},
        ],
        exercise={
            "description": "FULL OUTER JOIN students and enrollments on student_id.",
            "starter_code": "SELECT * FROM students FULL OUTER JOIN enrollments ON students.id = enrollments.student_id;",
            "hints": "SELECT * FROM students FULL OUTER JOIN enrollments ON students.id = enrollments.student_id;",
            "expected_output": "SELECT * FROM students FULL OUTER JOIN enrollments ON students.id = enrollments.student_id;",
        },
        quiz={
            "question": "FULL OUTER JOIN returns?",
            "options": ["all rows from both tables", "only matching rows", "only left rows", "only right rows"],
            "correct": 0,
            "explanation": "FULL OUTER JOIN returns all rows from both tables.",
        },
        key_takeaways=[
            "FULL OUTER JOIN returns all rows from both tables",
            "Unmatched columns are NULL",
            "SQL rule",
        ],
        next_steps="Learn CROSS JOIN.",
    ),
    _lesson(
        lesson_id="sql-l03-05",
        theory=(
            "CROSS JOIN: returns Cartesian product of two tables — every row from first with every row from second."
        ),
        analogy=(
            "CROSS JOIN is like pairing every item from one list with every item from another."
        ),
        sections=[
            {
                "heading": "CROSS JOIN",
                "body": "SELECT * FROM table1 CROSS JOIN table2;",
            },
        ],
        code_example=_code(
            "SELECT * FROM students CROSS JOIN courses;"
        ),
        common_mistakes=[
            {"mistake": "Forgetting CROSS JOIN can be large", "fix": "CROSS JOIN produces n*m rows."},
        ],
        exercise={
            "description": "CROSS JOIN students and courses.",
            "starter_code": "SELECT * FROM students CROSS JOIN courses;",
            "hints": "SELECT * FROM students CROSS JOIN courses;",
            "expected_output": "SELECT * FROM students CROSS JOIN courses;",
        },
        quiz={
            "question": "CROSS JOIN returns?",
            "options": ["Cartesian product of two tables", "only matching rows", "only left rows", "only right rows"],
            "correct": 0,
            "explanation": "CROSS JOIN returns Cartesian product.",
        },
        key_takeaways=[
            "CROSS JOIN returns Cartesian product",
            "n*m rows",
            "SQL rule",
        ],
        next_steps="Learn self join.",
    ),
    _lesson(
        lesson_id="sql-l03-07",
        theory=(
            "Self JOIN: join a table with itself. Used for hierarchical data like employee-manager."
        ),
        analogy=(
            "Self JOIN is like joining a table with itself — like finding manager-employee pairs."
        ),
        sections=[
            {
                "heading": "Self JOIN",
                "body": "SELECT e1.name, e2.name FROM employees e1 JOIN employees e2 ON e1.manager_id = e2.id;",
            },
        ],
        code_example=_code(
            "SELECT e1.name, e2.name FROM employees e1 JOIN employees e2 ON e1.manager_id = e2.id;"
        ),
        common_mistakes=[
            {"mistake": "Forgetting table aliases", "fix": "Use aliases for self JOIN."},
        ],
        exercise={
            "description": "Self JOIN employees to find manager names.",
            "starter_code": "SELECT e1.name, e2.name FROM employees e1 JOIN employees e2 ON e1.manager_id = e2.id;",
            "hints": "SELECT e1.name, e2.name FROM employees e1 JOIN employees e2 ON e1.manager_id = e2.id;",
            "expected_output": "SELECT e1.name, e2.name FROM employees e1 JOIN employees e2 ON e1.manager_id = e2.id;",
        },
        quiz={
            "question": "Self JOIN joins?",
            "options": ["a table with itself", "two different tables", "three tables", "nothing"],
            "correct": 0,
            "explanation": "Self JOIN joins a table with itself.",
        },
        key_takeaways=[
            "Self JOIN joins table with itself",
            "Use table aliases",
            "SQL rule",
        ],
        next_steps="Learn UNION.",
    ),
    _lesson(
        lesson_id="sql-l03-08",
        theory=(
            "UNION: combines result sets of two SELECT statements. Removes duplicates. "
            "UNION ALL: keeps duplicates."
        ),
        analogy=(
            "UNION is like combining two lists and removing duplicates."
        ),
        sections=[
            {
                "heading": "UNION",
                "body": "SELECT name FROM employees UNION SELECT name FROM contractors;",
            },
        ],
        code_example=_code(
            "SELECT name FROM employees UNION SELECT name FROM contractors;"
        ),
        common_mistakes=[
            {"mistake": "Different column counts", "fix": "Same number of columns in both SELECTs."},
        ],
        exercise={
            "description": "UNION employees and contractors names.",
            "starter_code": "SELECT name FROM employees UNION SELECT name FROM contractors;",
            "hints": "SELECT name FROM employees UNION SELECT name FROM contractors;",
            "expected_output": "SELECT name FROM employees UNION SELECT name FROM contractors;",
        },
        quiz={
            "question": "UNION does?",
            "options": ["combines result sets, removes duplicates", "combines result sets, keeps duplicates", "joins tables", "nothing"],
            "correct": 0,
            "explanation": "UNION combines result sets and removes duplicates.",
        },
        key_takeaways=[
            "UNION combines result sets",
            "Removes duplicates",
            "UNION ALL keeps duplicates",
        ],
        next_steps="SQL complete.",
    ),
    _lesson(
        lesson_id="sql-l03-09",
        theory=(
            "SQL transactions: BEGIN; ... COMMIT; or ROLLBACK;. Ensure all-or-nothing execution."
        ),
        analogy=(
            "Transaction is like an atomic operation — all succeed or all fail."
        ),
        sections=[
            {
                "heading": "Transactions",
                "body": "BEGIN; UPDATE accounts SET bal = bal - 100 WHERE id = 1; UPDATE accounts SET bal = bal + 100 WHERE id = 2; COMMIT;",
            },
        ],
        code_example=_code(
            "BEGIN;\nUPDATE accounts SET bal = bal - 100 WHERE id = 1;\nUPDATE accounts SET bal = bal + 100 WHERE id = 2;\nCOMMIT;"
        ),
        common_mistakes=[
            {"mistake": "Forgetting COMMIT", "fix": "Always COMMIT or ROLLBACK after BEGIN."},
        ],
        exercise={
            "description": "Transfer 100 from account 1 to account 2.",
            "starter_code": "BEGIN;\nUPDATE accounts SET bal = bal - 100 WHERE id = 1;\nUPDATE accounts SET bal = bal + 100 WHERE id = 2;\nCOMMIT;",
            "hints": "BEGIN;\nUPDATE accounts SET bal = bal - 100 WHERE id = 1;\nUPDATE accounts SET bal = bal + 100 WHERE id = 2;\nCOMMIT;",
            "expected_output": "BEGIN;\nUPDATE accounts SET bal = bal - 100 WHERE id = 1;\nUPDATE accounts SET bal = bal + 100 WHERE id = 2;\nCOMMIT;",
        },
        quiz={
            "question": "Transaction ensures?",
            "options": ["all-or-nothing execution", "partial execution", "no rollback", "nothing"],
            "correct": 0,
            "explanation": "Transactions ensure all-or-nothing (atomicity).",
        },
        key_takeaways=[
            "BEGIN; ... COMMIT;",
            "ROLLBACK on error",
            "transaction rule",
        ],
        next_steps="SQL complete.",
    ),
    _lesson(
        lesson_id="sql-l03-10",
        theory=(
            "SQL triggers: automatic actions on INSERT/UPDATE/DELETE. CREATE TRIGGER name AFTER INSERT ON table FOR EACH ROW ..."
        ),
        analogy=(
            "Trigger is like an automatic action that fires on database events."
        ),
        sections=[
            {
                "heading": "Triggers",
                "body": "CREATE TRIGGER name AFTER INSERT ON table FOR EACH ROW ...",
            },
        ],
        code_example=_code(
            "CREATE TRIGGER log_insert AFTER INSERT ON employees FOR EACH ROW ..."
        ),
        common_mistakes=[
            {"mistake": "Forgetting FOR EACH ROW", "fix": "Use FOR EACH ROW for row-level triggers."},
        ],
        exercise={
            "description": "CREATE TRIGGER log_insert AFTER INSERT ON employees FOR EACH ROW ...",
            "starter_code": "CREATE TRIGGER log_insert AFTER INSERT ON employees FOR EACH ROW ...",
            "hints": "CREATE TRIGGER log_insert AFTER INSERT ON employees FOR EACH ROW ...",
            "expected_output": "CREATE TRIGGER log_insert AFTER INSERT ON employees FOR EACH ROW ...",
        },
        quiz={
            "question": "Trigger is?",
            "options": ["automatic action on INSERT/UPDATE/DELETE", "manual action", "view", "nothing"],
            "correct": 0,
            "explanation": "Trigger is automatic action on database events.",
        },
        key_takeaways=[
            "Trigger is automatic action",
            "FOR EACH ROW for row-level triggers",
            "SQL trigger",
        ],
        next_steps="SQL complete.",
    ),
]))