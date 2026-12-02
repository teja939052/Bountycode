"""Hand-crafted lesson content for SQL & DBMS (batch 2).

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


HAND_CRAFTED_SQL_LESSONS: dict[str, dict[str, Any]] = {}

HAND_CRAFTED_SQL_LESSONS.update(dict([

    # =========================================================================
    # SQL JOINS (lessons 11-20)
    # =========================================================================
    _lesson(
        lesson_id="sql-l02-01",
        theory=(
            "INNER JOIN: returns rows with matching values in both tables."
        ),
        analogy=(
            "INNER JOIN is like matching ID cards — only people with ID in both lists.",
        ),
        sections=[
            {
                "heading": "INNER JOIN",
                "body": "SELECT * FROM table1 INNER JOIN table2 ON table1.id = table2.id;",
            },
        ],
        code_example=_code(
            "SELECT * FROM students INNER JOIN enrollments ON students.id = enrollments.student_id;"
        ),
        common_mistakes=[
            {"mistake": "Forgetting ON clause", "fix": "Always specify join condition with ON."},
        ],
        exercise={
            "description": "INNER JOIN students and enrollments on student_id.",
            "starter_code": "SELECT * FROM students INNER JOIN enrollments ON students.id = enrollments.student_id;",
            "hints": "SELECT * FROM students INNER JOIN enrollments ON students.id = enrollments.student_id;",
            "expected_output": "SELECT * FROM students INNER JOIN enrollments ON students.id = enrollments.student_id;",
        },
        quiz={
            "question": "INNER JOIN returns?",
            "options": ["matching rows from both tables", "all rows from both", "random rows", "nothing"],
            "correct": 0,
            "explanation": "INNER JOIN returns matching rows from both tables.",
        },
        key_takeaways=[
            "INNER JOIN ... ON condition",
            "matching rows only",
            "SQL rule",
        ],
        next_steps="Learn LEFT JOIN.",
    ),
    _lesson(
        lesson_id="sql-l02-02",
        theory=(
            "LEFT JOIN: returns all rows from left table, and matched rows from right table. "
            "Unmatched right columns are NULL."
        ),
        analogy=(
            "LEFT JOIN is like keeping all left table rows, filling right with NULL if no match.",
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
            {"mistake": "Thinking LEFT JOIN drops unmatched left rows", "fix": "LEFT JOIN keeps all left rows."},
        ],
        exercise={
            "description": "LEFT JOIN students and enrollments on student_id.",
            "starter_code": "SELECT * FROM students LEFT JOIN enrollments ON students.id = enrollments.student_id;",
            "hints": "SELECT * FROM students LEFT JOIN enrollments ON students.id = enrollments.student_id;",
            "expected_output": "SELECT * FROM students LEFT JOIN enrollments ON students.id = enrollments.student_id;",
        },
        quiz={
            "question": "LEFT JOIN returns?",
            "options": ["all left rows + matched right rows", "only matching rows", "only right rows", "nothing"],
            "correct": 0,
            "explanation": "LEFT JOIN keeps all left table rows.",
        },
        key_takeaways=[
            "LEFT JOIN keeps all left rows",
            "Unmatched right columns are NULL",
            "SQL rule",
        ],
        next_steps="Learn RIGHT JOIN.",
    ),
    _lesson(
        lesson_id="sql-l02-03",
        theory=(
            "RIGHT JOIN: returns all rows from right table, and matched rows from left table. "
            "Unmatched left columns are NULL."
        ),
        analogy=(
            "RIGHT JOIN is like keeping all right table rows, filling left with NULL if no match.",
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
            "RIGHT JOIN keeps all right rows",
            "Unmatched left columns are NULL",
            "SQL rule",
        ],
        next_steps="Learn FULL JOIN.",
    ),
    _lesson(
        lesson_id="sql-l02-04",
        theory=(
            "FULL OUTER JOIN: returns all rows when there is a match in either left or right table."
        ),
        analogy=(
            "FULL OUTER JOIN is like keeping all rows from both tables, filling missing with NULL.",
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
            {"mistake": "Thinking MySQL supports FULL OUTER JOIN", "fix": "MySQL doesn't support FULL OUTER JOIN directly."},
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
        lesson_id="sql-l02-05",
        theory=(
            "CROSS JOIN: returns Cartesian product of two tables — every row from first with every row from second."
        ),
        analogy=(
            "CROSS JOIN is like pairing every item from one list with every item from another.",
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
        lesson_id="sql-l02-06",
        theory=(
            "Self JOIN: join a table with itself. Used for hierarchical data like employee-manager."
        ),
        analogy=(
            "Self JOIN is like joining a table with itself — like finding manager-employee pairs.",
        ),
        sections=[
            {
                "heading": "Self JOIN",
                "body": "SELECT e1.name, e2.name FROM employees e1 INNER JOIN employees e2 ON e1.manager_id = e2.id;",
            },
        ],
        code_example=_code(
            "SELECT e1.name, e2.name FROM employees e1 INNER JOIN employees e2 ON e1.manager_id = e2.id;"
        ),
        common_mistakes=[
            {"mistake": "Forgetting table aliases", "fix": "Use aliases for self JOIN."},
        ],
        exercise={
            "description": "Self JOIN employees to find manager names.",
            "starter_code": "SELECT e1.name, e2.name FROM employees e1 INNER JOIN employees e2 ON e1.manager_id = e2.id;",
            "hints": "SELECT e1.name, e2.name FROM employees e1 INNER JOIN employees e2 ON e1.manager_id = e2.id;",
            "expected_output": "SELECT e1.name, e2.name FROM employees e1 INNER JOIN employees e2 ON e1.manager_id = e2.id;",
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
        lesson_id="sql-l02-07",
        theory=(
            "UNION: combines result sets of two SELECT statements. Removes duplicates. "
            "UNION ALL: keeps duplicates."
        ),
        analogy=(
            "UNION is like combining two lists and removing duplicates.",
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
        next_steps="Learn JOIN types.",
    ),
    _lesson(
        lesson_id="sql-l02-08",
        theory=(
            "JOIN types: INNER, LEFT, RIGHT, FULL, CROSS, SELF. Each serves different purpose."
        ),
        analogy=(
            "JOIN types are like different ways to combine tables.",
        ),
        sections=[
            {
                "heading": "JOIN types",
                "body": "INNER, LEFT, RIGHT, FULL, CROSS, SELF.",
            },
        ],
        code_example=_code(
            "joins = ['INNER', 'LEFT', 'RIGHT', 'FULL', 'CROSS', 'SELF']\nprint(joins)"
        ),
        common_mistakes=[
            {"mistake": "Confusing JOIN types", "fix": "Learn each JOIN type purpose."},
        ],
        exercise={
            "description": "List JOIN types.",
            "starter_code": "joins = ['INNER', 'LEFT', 'RIGHT', 'FULL', 'CROSS', 'SELF']\n# TODO print(joins)",
            "hints": "INNER, LEFT, RIGHT, FULL, CROSS, SELF",
            "expected_output": "['INNER', 'LEFT', 'RIGHT', 'FULL', 'CROSS', 'SELF']",
        },
        quiz={
            "question": "JOIN types include?",
            "options": ["INNER, LEFT, RIGHT, FULL, CROSS, SELF", "only INNER", "only LEFT", "nothing"],
            "correct": 0,
            "explanation": "Multiple JOIN types exist.",
        },
        key_takeaways=[
            "INNER, LEFT, RIGHT, FULL, CROSS, SELF",
            "Each serves different purpose",
            "SQL rule",
        ],
        next_steps="Learn JOIN optimization.",
    ),
    _lesson(
        lesson_id="sql-l02-09",
        theory=(
            "JOIN optimization: use indexes on join columns, avoid SELECT *, limit result set."
        ),
        analogy=(
            "JOIN optimization is like organizing files for quick access.",
        ),
        sections=[
            {
                "heading": "JOIN optimization",
                "body": "Use indexes on join columns, avoid SELECT *, limit result set.",
            },
        ],
        code_example=_code(
            "CREATE INDEX idx_dept ON employees(dept);\nSELECT name, dept FROM employees WHERE dept = 'Sales';"
        ),
        common_mistakes=[
            {"mistake": "SELECT * on large tables", "fix": "Select only needed columns."},
        ],
        exercise={
            "description": "CREATE INDEX idx_dept ON employees(dept);",
            "starter_code": "CREATE INDEX idx_dept ON employees(dept);",
            "hints": "CREATE INDEX idx_dept ON employees(dept);",
            "expected_output": "CREATE INDEX idx_dept ON employees(dept);",
        },
        quiz={
            "question": "JOIN optimization uses?",
            "options": ["indexes on join columns", "no indexes", "random indexes", "nothing"],
            "correct": 0,
            "explanation": "Indexes on join columns speed up JOINs.",
        },
        key_takeaways=[
            "Index join columns",
            "Avoid SELECT *",
            "Limit result set",
        ],
        next_steps="Learn self join.",
    ),
    _lesson(
        lesson_id="sql-l02-10",
        theory=(
            "Self JOIN example: find employees and their managers.",
        ),
        analogy=(
            "Self JOIN for employee-manager is like finding parent-child relationships.",
        ),
        sections=[
            {
                "heading": "Self JOIN example",
                "body": "SELECT e1.name AS employee, e2.name AS manager FROM employees e1 JOIN employees e2 ON e1.manager_id = e2.id;",
            },
        ],
        code_example=_code(
            "SELECT e1.name AS employee, e2.name AS manager FROM employees e1 JOIN employees e2 ON e1.manager_id = e2.id;"
        ),
        common_mistakes=[
            {"mistake": "Forgetting table aliases", "fix": "Use aliases for self JOIN."},
        ],
        exercise={
            "description": "Self JOIN employees to find manager names.",
            "starter_code": "SELECT e1.name AS employee, e2.name AS manager FROM employees e1 JOIN employees e2 ON e1.manager_id = e2.id;",
            "hints": "SELECT e1.name AS employee, e2.name AS manager FROM employees e1 JOIN employees e2 ON e1.manager_id = e2.id;",
            "expected_output": "SELECT e1.name AS employee, e2.name AS manager FROM employees e1 JOIN employees e2 ON e1.manager_id = e2.id;",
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
        next_steps="SQL JOINs complete.",
    ),
]))