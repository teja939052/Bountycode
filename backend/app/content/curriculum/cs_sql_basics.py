"""
Unpublished candidate: SQL Basics
===========================

Service-company technical foundation. Formative candidate; independent and live-runtime gates remain open.

Provenance: Pattern-relevant for service-company technical aptitude (TCS NQT, Wipro, Cognizant, etc.).
Not a claim about any private employer question bank.
"""
from typing import Dict, List, Any

LESSON_ID = "cs_sql_basics_01"
VERSION = "1.2.0"
SKILL_ID = "cs.sql_basics"
COMPANY_RELEVANCE = ["tcs", "wipro", "cognizant", "accenture", "capgemini", "infosys"]
EST_MINUTES = 15
XP_REWARD = 0

SQL_BASICS_LESSON: Dict[str, Any] = {
    "lesson_id": LESSON_ID,
    "version": VERSION,
    "skill_id": "sql.queries",  # Existing curriculum manifest identity; legacy SRS tag retained.
    "domain": "sql",
    "teaching_mode": "interactive_lab",
    "trust_status": "UNVERIFIED",
    "publication_status": "UNPUBLISHED",
    "module_id": "computer_science:sql_basics",
    "title": "SQL Basics",
    "description": "Master fundamental SQL — SELECT, WHERE, JOIN, GROUP BY for technical aptitude.",
    "difficulty": "beginner",
    "est_minutes": EST_MINUTES,
    "xp_reward": XP_REWARD,
    "skills_taught": ["select_query", "where_clause", "inner_join", "group_by", "aggregate_functions"],
    "srs_concept_tag": SKILL_ID,
    "company_relevance": COMPANY_RELEVANCE,
    "learning_objectives": [
        "Write a basic SELECT query with WHERE clause.",
        "Use INNER and LEFT JOIN; explain one-to-many multiplicity and NULL extension.",
        "Preserve unmatched left rows by placing right-side match conditions in ON; contrast COUNT(*) with COUNT(right_key).",
        "Apply GROUP BY with aggregate functions (COUNT, SUM, AVG).",
        "Filter grouped results with HAVING.",
    ],
    "prerequisites": [],
    "concept_explanation": {
        "title": "SQL Fundamentals",
        "text": (
            "SQL (Structured Query Language) manages relational databases. A table has rows "
            "(records) and columns (fields). SELECT retrieves data, WHERE filters rows, "
            "JOIN combines tables, and GROUP BY aggregates. The original SELECT example: SELECT name FROM employees WHERE department = 'Sales'; projects names for matching employee rows."
        ),
        "key_formula": "SELECT columns FROM table JOIN other_table ON condition WHERE row_condition GROUP BY column HAVING group_condition ORDER BY column;",
    },
    "worked_example": {'title': 'Join rows, then count: an isolated SQLite teaching fixture',
     'problem': 'Show the number of orders per customer, including those without orders. Predict each '
                'result as id | count before revealing.',
     'explanation': 'Public formative example adapted from PRD J5.9, not an official SQL item.\n'
                    'Fixture (SQLite; no production database): customers(id): 1, 2, 3. orders(id, '
                    'customer_id, amount): (10,1,80), (11,1,NULL), (12,2,20).\n'
                    'Logical row pairs for LEFT JOIN: (1,10), (1,11), (2,12), (3,NULL); INNER JOIN '
                    'omits (3,NULL). The FK can repeat; order id is non-null and unique. The amount '
                    'itself may be NULL.\n'
                    'Group by customer id after joining. Compare counting all joined rows with '
                    'counting non-null order ids. Then change filter placement and predict again. '
                    'ORDER BY id is included for reproducible display.\n'
                    'The comparison widget reveals authored results, not live SQL execution. Try the '
                    'query in a local isolated SQLite fixture only.\n'
                    'Transfer: the existing sales report uses GROUP BY category and HAVING '
                    'SUM(amount)>1000 to filter groups; unlike WHERE, HAVING runs after grouping. '
                    'Return rule: choose the preserved relation and matching predicate first, count a '
                    'non-null right key for real matches, and use HAVING for aggregate conditions.',
     'teaching_cases': [{'label': 'Preserve every customer',
                         'code': 'SELECT c.id, COUNT(o.id) AS matched\n'
                                 'FROM customers AS c LEFT JOIN orders AS o ON o.customer_id = c.id\n'
                                 'GROUP BY c.id ORDER BY c.id;',
                         'illustrative_output': '1 | 2\n2 | 1\n3 | 0',
                         'reasoning': 'Customer 1 has two matching orders; 2 has one; 3 is NULL-extended. '
                                      'COUNT(o.id) ignores the synthetic NULL.'},
                        {'label': 'Count joined rows instead',
                         'code': 'SELECT c.id, COUNT(*) AS joined_rows\n'
                                 'FROM customers AS c LEFT JOIN orders AS o ON o.customer_id = c.id\n'
                                 'GROUP BY c.id ORDER BY c.id;',
                         'illustrative_output': '1 | 2\n2 | 1\n3 | 1',
                         'reasoning': 'COUNT(*) counts the NULL-extended row for customer 3. It does '
                                      'not count only orders.'},
                        {'label': 'Filter matches in ON',
                         'code': 'SELECT c.id, COUNT(o.id) AS matched\n'
                                 'FROM customers AS c LEFT JOIN orders AS o ON o.customer_id = c.id '
                                 'AND o.amount >= 50\n'
                                 'GROUP BY c.id ORDER BY c.id;',
                         'illustrative_output': '1 | 1\n2 | 0\n3 | 0',
                         'reasoning': 'Only order 10 qualifies; customers 2 and 3 are preserved with '
                                      'NULL-extended rows.'},
                        {'label': 'Filter after join in WHERE',
                         'code': 'SELECT c.id, COUNT(o.id) AS matched\n'
                                 'FROM customers AS c LEFT JOIN orders AS o ON o.customer_id = c.id\n'
                                 'WHERE o.amount >= 50\n'
                                 'GROUP BY c.id ORDER BY c.id;',
                         'illustrative_output': '1 | 1',
                         'reasoning': "WHERE removes rows unless its predicate is TRUE. Customer 2's 20 fails "
                                      "and customer 3's NULL comparison is UNKNOWN; neither group survives."}]},
    "formative_sql_labs": [{'enforce_order': True,
      'expected_query': 'SELECT c.id,COUNT(o.id) FROM customers c LEFT JOIN orders o ON '
                        'o.customer_id=c.id GROUP BY c.id ORDER BY c.id',
      'explanation': 'LEFT JOIN preserves each left entity; COUNT(o.id) skips null-extended '
                     'placeholders.',
      'prompt': 'Return each customer id and count of their actual orders, including zero, ordered by '
                'customer id.',
      'sample_data': 'customers: (1,Asha), (2,Ben), (3,Chen), (4,Asha)\n'
                     'orders: (10,1,80,paid), (11,1,NULL,pending), (12,2,20,paid), (13,4,80,paid)',
      'schema_ddl': 'CREATE TABLE customers(id INTEGER PRIMARY KEY, name TEXT NOT NULL);\n'
                    'CREATE TABLE orders(id INTEGER PRIMARY KEY, customer_id INTEGER REFERENCES '
                    'customers(id), amount INTEGER, status TEXT NOT NULL);',
      'schema_preview': 'customers(id PK, name); orders(id PK, customer_id FK → customers.id, amount '
                        'nullable, status)',
      'seed_inserts': "INSERT INTO customers VALUES (1,'Asha'),(2,'Ben'),(3,'Chen'),(4,'Asha');\n"
                      'INSERT INTO orders VALUES '
                      "(10,1,80,'paid'),(11,1,NULL,'pending'),(12,2,20,'paid'),(13,4,80,'paid');",
      'sql_dialect': 'sqlite',
      'title': 'Preserve left entities'},
     {'enforce_order': True,
      'expected_query': 'SELECT c.id,COUNT(o.id) FROM customers c LEFT JOIN orders o ON '
                        "c.id=o.customer_id AND o.status='paid' AND o.amount>=50 GROUP BY c.id ORDER "
                        'BY c.id',
      'explanation': 'Match predicates in ON preserve customers without qualifying orders.',
      'prompt': 'Return all customer ids and counts of paid orders with amount >=50, including zero '
                'counts, ordered by customer id.',
      'sample_data': 'customers: (1,Asha), (2,Ben), (3,Chen), (4,Asha)\n'
                     'orders: (10,1,80,paid), (11,1,NULL,pending), (12,2,20,paid), (13,4,80,paid)',
      'schema_ddl': 'CREATE TABLE customers(id INTEGER PRIMARY KEY, name TEXT NOT NULL);\n'
                    'CREATE TABLE orders(id INTEGER PRIMARY KEY, customer_id INTEGER REFERENCES '
                    'customers(id), amount INTEGER, status TEXT NOT NULL);',
      'schema_preview': 'customers(id PK, name); orders(id PK, customer_id FK → customers.id, amount '
                        'nullable, status)',
      'seed_inserts': "INSERT INTO customers VALUES (1,'Asha'),(2,'Ben'),(3,'Chen'),(4,'Asha');\n"
                      'INSERT INTO orders VALUES '
                      "(10,1,80,'paid'),(11,1,NULL,'pending'),(12,2,20,'paid'),(13,4,80,'paid');",
      'sql_dialect': 'sqlite',
      'title': 'Filter matches in ON'}],
    "interactive_practice": [
        {
            "id": "sql_practice_1",
            "type": "mcq",
            "question": "Which SQL clause filters rows before grouping?",
            "options": ["HAVING", "WHERE", "GROUP BY", "ORDER BY"],
            "correct_index": 1,
            "explanation": "WHERE filters individual rows before any GROUP BY aggregation.",
            "hints": ["Distinguish a row predicate from a condition on an aggregate.", "Think about the logical order of FROM, filtering, grouping, and group filtering."],
        },
        {
            "id": "sql_practice_2",
            "type": "mcq",
            "question": "Which JOIN returns only matching rows from both tables?",
            "options": ["LEFT JOIN", "RIGHT JOIN", "INNER JOIN", "FULL JOIN"],
            "correct_index": 2,
            "explanation": "INNER JOIN returns only rows with matches in both tables.",
            "hints": ["Imagine a source row with no matching key.", "Compare the row-preservation guarantees of different joins."],
        },
    ],
    "misconception_feedback": {
        "where_vs_having": {
            "title": "Common mistake: WHERE vs HAVING",
            "text": "WHERE filters rows before aggregation; HAVING filters groups after aggregation.",
        },
    },
    "assessment": [
        {
            "id": "sql_assess_1",
            "type": "mcq",
            "question": "SELECT COUNT(*) FROM orders counts what?",
            "options": ["All columns", "All rows", "Distinct orders", "Non-null values"],
            "correct_index": 1,
            "explanation": "COUNT(*) counts all rows in the table.",
        },
        {
            "id": "sql_assess_2",
            "type": "mcq",
            "question": "Which keyword removes duplicate rows?",
            "options": ["UNIQUE", "DISTINCT", "DIFFERENT", "NO DUPLICATES"],
            "correct_index": 1,
            "explanation": "DISTINCT eliminates duplicate projected result tuples, not necessarily duplicate values in each individual column.",
        },
    ],
    "transfer_task": {
        "title": "Real-world: Sales report",
        "problem": (
            "Write a query to find total sales per product category from a sales table "
            "(columns: category, amount). Show only categories with total > 1000."
        ),
        "query": "SELECT category, SUM(amount) AS total FROM sales GROUP BY category HAVING SUM(amount) > 1000;",
        "expected_columns": ["category", "total"],
    },
    "deterministic_answer_key": {
        "sql_practice_1": 1,
        "sql_practice_2": 2,
        "sql_assess_1": 1,
        "sql_assess_2": 1,
        "transfer_task": "SELECT category, SUM(amount) AS total FROM sales GROUP BY category HAVING SUM(amount) > 1000;",
    },
    "source_provenance": {
        "source": "pattern-relevant",
        "teaching_case_source": "PRD v1.5 J5.9 and A10; public synthetic SQLite fixture, not an official item",
        "source_urls": [
            "https://www.w3schools.com/sql/",
        ],
        "note": (
            "This preparation path targets commonly reported patterns and role expectations. "
            "It is not a claim about a private employer question bank."
        ),
    },
    "review_state": "unverified",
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
