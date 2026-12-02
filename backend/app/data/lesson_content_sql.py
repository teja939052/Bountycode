"""Hand-crafted lesson content for SQL & DBMS.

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
    # SQL BASICS (lessons 1-10)
    # =========================================================================
    _lesson(
        lesson_id="sql-l01-01",
        theory=(
            "SQL SELECT: retrieve columns from table. SELECT col1, col2 FROM table WHERE condition."
        ),
        analogy=(
            "SELECT is like asking a database specific questions.",
        ),
        sections=[
            {
                "heading": "SELECT basics",
                "body": "SELECT name, age FROM students WHERE age > 18;",
            },
        ],
        code_example=_code(
            'SELECT name, age FROM students WHERE age > 18;'
        ),
        common_mistakes=[
            {"mistake": "Forgetting semicolon", "fix": "End SQL statements with semicolon."},
        ],
        exercise={
            "description": "SELECT name FROM employees WHERE department = 'Sales';",
            "starter_code": "SELECT name FROM employees WHERE department = 'Sales';",
            "hints": "SELECT name FROM employees WHERE department = 'Sales';",
            "expected_output": "SELECT name FROM employees WHERE department = 'Sales';",
        },
        quiz={
            "question": "SELECT retrieves?",
            "options": ["columns from table", "entire database", "files", "nothing"],
            "correct": 0,
            "explanation": "SELECT retrieves specified columns from table.",
        },
        key_takeaways=[
            "SELECT col FROM table",
            "WHERE filters rows",
            "SQL rule",
        ],
        next_steps="Learn INSERT.",
    ),
    _lesson(
        lesson_id="sql-l01-02",
        theory=(
            "INSERT INTO: add new row to table. INSERT INTO table(col1, col2) VALUES (v1, v2)."
        ),
        analogy=(
            "INSERT is like adding a new record to a ledger.",
        ),
        sections=[
            {
                "heading": "INSERT basics",
                "body": "INSERT INTO students(name, age) VALUES ('Alice', 20);",
            },
        ],
        code_example=_code(
            "INSERT INTO students(name, age) VALUES ('Alice', 20);"
        ),
        common_mistakes=[
            {"mistake": "Missing column list", "fix": "Specify columns or match order exactly."},
        ],
        exercise={
            "description": "INSERT INTO employees(name, dept) VALUES ('Bob', 'Engineering');",
            "starter_code": "INSERT INTO employees(name, dept) VALUES ('Bob', 'Engineering');",
            "hints": "INSERT INTO employees(name, dept) VALUES ('Bob', 'Engineering');",
            "expected_output": "INSERT INTO employees(name, dept) VALUES ('Bob', 'Engineering');",
        },
        quiz={
            "question": "INSERT adds?",
            "options": ["new row to table", "column to table", "database", "nothing"],
            "correct": 0,
            "explanation": "INSERT adds a new row.",
        },
        key_takeaways=[
            "INSERT INTO table(cols) VALUES (vals)",
            "adds new row",
            "SQL rule",
        ],
        next_steps="Learn UPDATE.",
    ),
    _lesson(
        lesson_id="sql-l01-03",
        theory=(
            "UPDATE: modify existing rows. UPDATE table SET col = val WHERE condition."
        ),
        analogy=(
            "UPDATE is like editing existing records.",
        ),
        sections=[
            {
                "heading": "UPDATE basics",
                "body": "UPDATE students SET age = 21 WHERE name = 'Alice';",
            },
        ],
        code_example=_code(
            "UPDATE students SET age = 21 WHERE name = 'Alice';"
        ),
        common_mistakes=[
            {"mistake": "Missing WHERE clause", "fix": "Always use WHERE to target specific rows."},
        ],
        exercise={
            "description": "UPDATE employees SET dept = 'HR' WHERE name = 'Bob';",
            "starter_code": "UPDATE employees SET dept = 'HR' WHERE name = 'Bob';",
            "hints": "UPDATE employees SET dept = 'HR' WHERE name = 'Bob';",
            "expected_output": "UPDATE employees SET dept = 'HR' WHERE name = 'Bob';",
        },
        quiz={
            "question": "UPDATE modifies?",
            "options": ["existing rows", "new rows", "columns", "nothing"],
            "correct": 0,
            "explanation": "UPDATE modifies existing rows.",
        },
        key_takeaways=[
            "UPDATE table SET col = val WHERE",
            "WHERE targets rows",
            "SQL rule",
        ],
        next_steps="Learn DELETE.",
    ),
    _lesson(
        lesson_id="sql-l01-04",
        theory=(
            "DELETE: remove rows. DELETE FROM table WHERE condition. TRUNCATE removes all rows."
        ),
        analogy=(
            "DELETE is like removing records from a ledger.",
        ),
        sections=[
            {
                "heading": "DELETE basics",
                "body": "DELETE FROM students WHERE age < 18;",
            },
        ],
        code_example=_code(
            "DELETE FROM students WHERE age < 18;"
        ),
        common_mistakes=[
            {"mistake": "Missing WHERE clause", "fix": "WHERE prevents deleting all rows."},
        ],
        exercise={
            "description": "DELETE FROM employees WHERE dept = 'HR';",
            "starter_code": "DELETE FROM employees WHERE dept = 'HR';",
            "hints": "DELETE FROM employees WHERE dept = 'HR';",
            "expected_output": "DELETE FROM employees WHERE dept = 'HR';",
        },
        quiz={
            "question": "DELETE removes?",
            "options": ["rows matching WHERE", "all rows always", "columns", "nothing"],
            "correct": 0,
            "explanation": "DELETE removes rows matching WHERE condition.",
        },
        key_takeaways=[
            "DELETE FROM table WHERE",
            "WHERE prevents mass delete",
            "SQL rule",
        ],
        next_steps="Learn JOIN.",
    ),
    _lesson(
        lesson_id="sql-l01-05",
        theory=(
            "INNER JOIN: combine rows from two tables where join condition matches."
        ),
        analogy=(
            "JOIN is like matching rows from two spreadsheets by common column.",
        ),
        sections=[
            {
                "heading": "INNER JOIN",
                "body": "SELECT s.name, c.course FROM students s INNER JOIN enrollments e ON s.id = e.student_id INNER JOIN courses c ON e.course_id = c.id;",
            },
        ],
        code_example=_code(
            "SELECT s.name, c.course FROM students s INNER JOIN enrollments e ON s.id = e.student_id;"
        ),
        common_mistakes=[
            {"mistake": "Missing ON clause", "fix": "Always specify join condition with ON."},
        ],
        exercise={
            "description": "SELECT s.name, d.name FROM students s INNER JOIN departments d ON s.dept_id = d.id;",
            "starter_code": "SELECT s.name, d.name FROM students s INNER JOIN departments d ON s.dept_id = d.id;",
            "hints": "SELECT s.name, d.name FROM students s INNER JOIN departments d ON s.dept_id = d.id;",
            "expected_output": "SELECT s.name, d.name FROM students s INNER JOIN departments d ON s.dept_id = d.id;",
        },
        quiz={
            "question": "INNER JOIN combines?",
            "options": ["matching rows from two tables", "all rows from both", "random rows", "nothing"],
            "correct": 0,
            "explanation": "INNER JOIN returns matching rows from both tables.",
        },
        key_takeaways=[
            "INNER JOIN ... ON condition",
            "matching rows only",
            "SQL rule",
        ],
        next_steps="Learn GROUP BY.",
    ),
    _lesson(
        lesson_id="sql-l01-06",
        theory=(
            "GROUP BY: group rows by column and apply aggregate (COUNT, SUM, AVG, MAX, MIN)."
        ),
        analogy=(
            "GROUP BY is like sorting rows into buckets and computing stats per bucket.",
        ),
        sections=[
            {
                "heading": "GROUP BY",
                "body": "SELECT dept, COUNT(*) FROM employees GROUP BY dept;",
            },
        ],
        code_example=_code(
            "SELECT dept, COUNT(*) FROM employees GROUP BY dept;"
        ),
        common_mistakes=[
            {"mistake": "Missing GROUP BY column in SELECT", "fix": "Selected columns must be in GROUP BY or aggregate."},
        ],
        exercise={
            "description": "SELECT dept, AVG(salary) FROM employees GROUP BY dept;",
            "starter_code": "SELECT dept, AVG(salary) FROM employees GROUP BY dept;",
            "hints": "SELECT dept, AVG(salary) FROM employees GROUP BY dept;",
            "expected_output": "SELECT dept, AVG(salary) FROM employees GROUP BY dept;",
        },
        quiz={
            "question": "GROUP BY groups?",
            "options": ["rows by column value", "columns by name", "tables by schema", "nothing"],
            "correct": 0,
            "explanation": "GROUP BY groups rows with same column value.",
        },
        key_takeaways=[
            "GROUP BY column",
            "aggregate functions per group",
            "SQL rule",
        ],
        next_steps="Learn HAVING.",
    ),
    _lesson(
        lesson_id="sql-l01-07",
        theory=(
            "HAVING: filter groups after GROUP BY. WHERE filters rows before grouping."
        ),
        analogy=(
            "HAVING is like WHERE but for groups (after GROUP BY).",
        ),
        sections=[
            {
                "heading": "HAVING",
                "body": "SELECT dept, COUNT(*) FROM employees GROUP BY dept HAVING COUNT(*) > 5;",
            },
        ],
        code_example=_code(
            "SELECT dept, COUNT(*) FROM employees GROUP BY dept HAVING COUNT(*) > 5;"
        ),
        common_mistakes=[
            {"mistake": "Using WHERE instead of HAVING", "fix": "Use HAVING for conditions on aggregates."},
        ],
        exercise={
            "description": "SELECT dept, AVG(salary) FROM employees GROUP BY dept HAVING AVG(salary) > 50000;",
            "starter_code": "SELECT dept, AVG(salary) FROM employees GROUP BY dept HAVING AVG(salary) > 50000;",
            "hints": "SELECT dept, AVG(salary) FROM employees GROUP BY dept HAVING AVG(salary) > 50000;",
            "expected_output": "SELECT dept, AVG(salary) FROM employees GROUP BY dept HAVING AVG(salary) > 50000;",
        },
        quiz={
            "question": "HAVING filters?",
            "options": ["groups after GROUP BY", "rows before GROUP BY", "columns", "nothing"],
            "correct": 0,
            "explanation": "HAVING filters groups after aggregation.",
        },
        key_takeaways=[
            "HAVING filters groups",
            "WHERE filters rows",
            "SQL rule",
        ],
        next_steps="Learn subqueries.",
    ),
    _lesson(
        lesson_id="sql-l01-08",
        theory=(
            "Subquery: query nested inside another query. SELECT * FROM table WHERE col IN (SELECT col FROM table2)."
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
        next_steps="Learn indexes.",
    ),
    _lesson(
        lesson_id="sql-l01-09",
        theory=(
            "Indexes: speed up queries on frequently searched columns. CREATE INDEX idx ON table(col)."
        ),
        analogy=(
            "Index is like a book index — fast lookup without scanning all pages.",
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
        next_steps="Learn views.",
    ),
    _lesson(
        lesson_id="sql-l01-10",
        theory=(
            "Views: saved SELECT query. CREATE VIEW name AS SELECT ... . Reuse complex queries."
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
        next_steps="Learn transactions.",
    ),
    _lesson(
        lesson_id="sql-l01-11",
        theory=(
            "Transactions: BEGIN; ... COMMIT; or ROLLBACK;. Ensure all-or-nothing execution."
        ),
        analogy=(
            "Transaction is like an atomic operation — all succeed or all fail.",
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
        next_steps="SQL basics complete.",
    ),
]))