"""Hand-crafted lesson content for SQL & DBMS batch 3.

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
        next_steps="SQL JOINs complete.",
    ),
    _lesson(
        lesson_id="sql-l03-02",
        theory=(
            "SQL JOIN types: INNER, LEFT, RIGHT, FULL, CROSS, SELF. Each serves different purpose."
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
        next_steps="SQL JOINs complete.",
    ),
    _lesson(
        lesson_id="sql-l03-03",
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
        next_steps="JOIN complete.",
    ),
    _lesson(
        lesson_id="sql-l03-04",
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
        lesson_id="sql-l03-05",
        theory=(
            "SQL subquery: query nested inside another query. SELECT * FROM table WHERE col IN (SELECT col FROM table2)."
        ),
        analogy=(
            "Subquery is like a query inside another query.",
        ),
        sections=[
            {
                "heading": "Subquery",
                "body": "SELECT name FROM employees WHERE dept_id IN (SELECT id FROM departments WHERE name = 'Sales');",
            },
        ],
        code_example=_code(
            "SELECT name FROM employees WHERE dept_id IN (SELECT id FROM departments WHERE name = 'Sales');"
        ),
        common_mistakes=[
            {"mistake": "Missing parentheses", "fix": "Subquery must be in parentheses."},
        ],
        exercise={
            "description": "SELECT name FROM employees WHERE dept_id IN (SELECT id FROM departments WHERE name = 'HR');",
            "starter_code": "SELECT name FROM employees WHERE dept_id IN (SELECT id FROM departments WHERE name = 'HR');",
            "hints": "SELECT name FROM employees WHERE dept_id IN (SELECT id FROM departments WHERE name = 'HR');",
            "expected_output": "SELECT name FROM employees WHERE dept_id IN (SELECT id FROM departments WHERE name = 'HR');",
        },
        quiz={
            "question": "Subquery is?",
            "options": ["query inside another query", "two queries joined", "single query", "nothing"],
            "correct": 0,
            "explanation": "Subquery nests one query inside another.",
        },
        key_takeaways=[
            "subquery in parentheses",
            "used with IN/EXISTS/ANY",
            "SQL rule",
        ],
        next_steps="SQL complete.",
    ),
    _lesson(
        lesson_id="sql-l03-06",
        theory=(
            "SQL indexes: speed up queries on frequently searched columns. CREATE INDEX idx ON table(col)."
        ),
        analogy=(
            "Index is like a book index — fast lookup without scanning all pages."
        ),
        sections=[
            {
                "heading": "Indexes",
                "body": "CREATE INDEX idx_dept ON employees(dept);",
            },
        ],
        code_example=_code(
            "CREATE INDEX idx_dept ON employees(dept);"
        ),
        common_mistakes=[
            {"mistake": "Over-indexing", "fix": "Index only frequently queried columns."},
        ],
        exercise={
            "description": "CREATE INDEX idx_name ON employees(name);",
            "starter_code": "CREATE INDEX idx_name ON employees(name);",
            "hints": "CREATE INDEX idx_name ON employees(name);",
            "expected_output": "CREATE INDEX idx_name ON employees(name);",
        },
        quiz={
            "question": "Indexes speed up?",
            "options": ["SELECT queries on indexed columns", "INSERT queries", "all queries equally", "nothing"],
            "correct": 0,
            "explanation": "Indexes speed up SELECT on indexed columns.",
        },
        key_takeaways=[
            "CREATE INDEX idx ON table(col)",
            "speeds up SELECT",
            "index rule",
        ],
        next_steps="SQL complete.",
    ),
    _lesson(
        lesson_id="sql-l03-07",
        theory=(
            "SQL views: saved SELECT query. CREATE VIEW name AS SELECT ... . Reuse complex queries."
        ),
        analogy=(
            "View is like a saved query you can reuse.",
        ),
        sections=[
            {
                "heading": "Views",
                "body": "CREATE VIEW high_salary AS SELECT * FROM employees WHERE salary > 50000;",
            },
        ],
        code_example=_code(
            "CREATE VIEW high_salary AS SELECT * FROM employees WHERE salary > 50000;"
        ),
        common_mistakes=[
            {"mistake": "Forgetting AS keyword", "fix": "Use AS between view name and SELECT."},
        ],
        exercise={
            "description": "CREATE VIEW dept_summary AS SELECT dept, COUNT(*) FROM employees GROUP BY dept;",
            "starter_code": "CREATE VIEW dept_summary AS SELECT dept, COUNT(*) FROM employees GROUP BY dept;",
            "hints": "CREATE VIEW dept_summary AS SELECT dept, COUNT(*) FROM employees GROUP BY dept;",
            "expected_output": "CREATE VIEW dept_summary AS SELECT dept, COUNT(*) FROM employees GROUP BY dept;",
        },
        quiz={
            "question": "View is?",
            "options": ["saved SELECT query", "physical table", "index", "nothing"],
            "correct": 0,
            "explanation": "View stores a SELECT query for reuse.",
        },
        key_takeaways=[
            "CREATE VIEW name AS SELECT ...",
            "reusable query",
            "SQL rule",
        ],
        next_steps="SQL complete.",
    ),
    _lesson(
        lesson_id="sql-l03-08",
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
        lesson_id="sql-l03-09",
        theory=(
            "SQL UNION: combines result sets of two SELECT statements. Removes duplicates. "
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
        lesson_id="sql-l03-10",
        theory=(
            "SQL triggers: automatic actions on INSERT/UPDATE/DELETE. CREATE TRIGGER name AFTER INSERT ON table FOR EACH ROW ..."
        ),
        analogy=(
            "Trigger is like an automatic action that fires on database events.",
        ),
        sections=[
            {
                "heading": "Triggers",
                "body": "CREATE TRIGGER name AFTER INSERT ON table FOR EACH ROW ...",
            },
        ],
        code_example=_code(
            "CREATE TRIGGER log_insert AFTER INSERT ON employees FOR EACH ROW BEGIN ... END;"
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