"""Representative vertical examples demonstrating the Foundation 1 architecture.

Six lessons across different subjects, each using the shared lesson runtime
(LessonDefinition / LessonStep schema) and canonical skill IDs from the
curriculum manifest. Each lesson has:

- A clear learning objective
- Meaningful interaction (not passive article + MCQ)
- Correct feedback
- Canonical skill mapping
- Independent assessment opportunity

These are reference implementations — not production content. They show
content authors what a valid lesson looks like across subjects.
"""

from __future__ import annotations

from app.content.lesson_definitions import (
    LessonDefinition,
    LessonStep,
    TownDefinition,
    WorldDefinition,
)

# ════════════════════════════════════════════════════════════════════════
# EXAMPLE 1 — Programming fundamentals: variable state
# Skill: coding.variables (published)
# Interaction: discover → manipulate → predict → build
# ════════════════════════════════════════════════════════════════════════

EXAMPLE_VARIABLE_STATE = LessonDefinition(
    id="example-variable-state",
    title="The Labeled Box",
    icon="📦",
    order=1,
    concept="variable",
    mental_model="A variable is a named box that holds a value.",
    canonical_skill="coding.variables",
    estimated_minutes=12,
    diamonds=50,
    mastery_evidence=["Can create and initialize a variable", "Can predict value after assignment"],
    why_this_matters="Every program stores data in variables before using it.",
    builds_toward="SDE Fundamentals — data storage and state management",
    steps=[
        LessonStep(
            step_type="discover",
            title="The Unlabeled Box",
            content="A crate holds 5 apples but has no label. The program cannot remember it without a name.",
            visual="📦 ??? → 🍎🍎🍎🍎🍎",
            interaction="select-value",
            prompt="What should the program remember?",
            values=[5, "apple", "apples = 5"],
            answer="apples = 5",
        ),
        LessonStep(
            step_type="manipulate",
            title="Label the Box",
            content="Give the box a name and store the value inside.",
            template="apples = ?",
            answer="apples = 5",
            hint="Three parts: name (apples), = (store), value (5).",
        ),
        LessonStep(
            step_type="predict",
            title="What Does the Program Know?",
            content="After apples = 5, what does the program know?",
            question="The variable apples now holds...",
            options=[
                {"id": "a", "text": "5", "correct": True},
                {"id": "b", "text": "'apples'", "correct": False},
                {"id": "c", "text": "nothing yet", "correct": False},
            ],
            explanation="The variable apples now holds the value 5.",
        ),
        LessonStep(
            step_type="build",
            title="Store the Inventory",
            content="Create variables for a shop inventory.",
            function_name="label_inventory",
            signature="def label_inventory() -> dict:",
            description="Return a dict with apples=5, bread=3, milk=2.",
            test_cases=[{"input": [], "expected": {"apples": 5, "bread": 3, "milk": 2}}],
            hidden_tests=3,
            language="python",
            starter="def label_inventory():\n    # Write your code here\n    pass",
            passing_score=70,
            max_attempts=3,
        ),
    ],
)


# ════════════════════════════════════════════════════════════════════════
# EXAMPLE 2 — DSA: algorithm recognition and correctness
# Skill: dsa.two_pointers (published)
# Interaction: discover → manipulate → predict → build → transfer
# ════════════════════════════════════════════════════════════════════════

EXAMPLE_TWO_POINTERS = LessonDefinition(
    id="example-two-pointers",
    title="Two Mirrors",
    icon="👉",
    order=1,
    concept="two_pointers",
    mental_model="Two pointers walk from opposite ends — O(n) instead of O(n^2).",
    canonical_skill="dsa.two_pointers",
    estimated_minutes=25,
    diamonds=75,
    mastery_evidence=["Can recognize when two pointers apply", "Can implement two-sum-sorted"],
    why_this_matters="Two pointers turn brute-force O(n^2) into O(n). Appears in 30% of array interview questions.",
    builds_toward="DSA Interviews — array pattern recognition",
    steps=[
        LessonStep(
            step_type="discover",
            title="The Mirror Room",
            content="Mirrors show numbers. Find two mirrors that sum to target, walking from both ends.",
            visual="[2, 7, 11, 15]  L     R → 2+15=17 (too big)\n                 L  R → 2+7=9 (found!)",
            interaction="select-value",
            prompt="Why does walking from both ends save time?",
            values=["Each pair checked once", "Skip half the array", "Binary search"],
            answer="Each pair checked once",
        ),
        LessonStep(
            step_type="manipulate",
            title="Trace the Pointers",
            content="Trace the two-pointer walk step by step.",
            template="nums=[2,7,11,15], target=9\nleft=0, right=3\nsum=17 > 9 → right--\nsum=13 > 9 → right--\nsum=9 == 9 → FOUND",
            answer="right moves to 2, then 1, sum=9, return [1,2]",
        ),
        LessonStep(
            step_type="predict",
            title="Predict the Path",
            question="nums=[2,7,11,15], target=9. First iteration?",
            options=[
                {"id": "a", "text": "left=0, right=3, sum=17 → right moves to 2", "correct": True},
                {"id": "b", "text": "left=0, right=3, sum=17 → left moves to 1", "correct": False},
                {"id": "c", "text": "Found immediately", "correct": False},
            ],
            explanation="2+15=17 > 9, so right moves inward. Now sum=9, found in one comparison.",
        ),
        LessonStep(
            step_type="build",
            title="Two Sum Sorted",
            content="Implement two-sum-sorted with two pointers.",
            function_name="two_sum",
            signature="def two_sum(nums: list, target: int) -> list:",
            description="Return 1-based indices of two numbers that add to target.",
            test_cases=[
                {"input": [[2, 7, 11, 15], 9], "expected": [1, 2]},
                {"input": [[2, 3, 4], 6], "expected": [1, 3]},
                {"input": [[-1, 0], -1], "expected": [1, 2]},
            ],
            hidden_tests=3,
            languages=["python", "java", "cpp", "c"],
            starter="def two_sum(nums, target):\n    # Write your code here\n    pass",
            passing_score=70,
            max_attempts=3,
        ),
        LessonStep(
            step_type="transfer",
            title="New Problem: Container With Most Water",
            content="Apply two pointers to maximize area between two lines.",
            question="Given heights [1,8,6,2,5,4,8,3,7], which two lines hold the most water?",
            options=[
                {"id": "a", "text": "Lines 1 and 8 (indices 1 and 8)", "correct": True},
                {"id": "b", "text": "Lines 2 and 7 (indices 1 and 6)", "correct": False},
                {"id": "c", "text": "Lines 0 and 7 (indices 0 and 7)", "correct": False},
            ],
            explanation="Width=7, height=7, area=49. This is the maximum.",
        ),
    ],
)


# ════════════════════════════════════════════════════════════════════════
# EXAMPLE 3 — Aptitude: interactive mathematical relationship
# Skill: aptitude.quantitative (planned)
# Interaction: numerical → discover → predict
# ════════════════════════════════════════════════════════════════════════

EXAMPLE_PERCENTAGE = LessonDefinition(
    id="example-percentage",
    title="The Growing Bar",
    icon="📊",
    order=1,
    concept="percentage",
    mental_model="Percentage is a fraction of 100 — a bar whose full length is the whole.",
    canonical_skill="aptitude.quantitative",
    estimated_minutes=20,
    diamonds=50,
    mastery_evidence=["Can compute percentage change", "Can visualize percentage as bar model"],
    why_this_matters="Percentages appear in every aptitude test — TCS NQT, Infosys, Wipro, Accenture.",
    builds_toward="Service company aptitude — quantitative section",
    steps=[
        LessonStep(
            step_type="numerical",
            title="Visualize Percentage",
            content="A bar represents 100%. Drag the slider to see what 25%, 50%, 75% look like.",
            interaction="select-value",
            prompt="If the bar is 200 units long and 25% is highlighted, how long is the highlighted part?",
            values=["25", "50", "100", "200"],
            answer="50",
        ),
        LessonStep(
            step_type="discover",
            title="Percentage Change",
            content="Price goes from 100 to 125. What is the percentage change?",
            interaction="numerical",
            prompt="((125 - 100) / 100) * 100 = ?",
            answer="25",
        ),
        LessonStep(
            step_type="predict",
            title="Predict the Result",
            question="A shirt costs ₹800. After 25% discount, what is the price?",
            options=[
                {"id": "a", "text": "₹600", "correct": True},
                {"id": "b", "text": "₹650", "correct": False},
                {"id": "c", "text": "₹700", "correct": False},
            ],
            explanation="25% of 800 = 200. 800 - 200 = 600.",
        ),
        LessonStep(
            step_type="build",
            title="Compute Percentage Change",
            content="Write a function that computes percentage change from old to new value.",
            function_name="percentage_change",
            signature="def percentage_change(old: float, new: float) -> float:",
            description="Return ((new - old) / old) * 100.",
            test_cases=[
                {"input": [100, 125], "expected": 25.0},
                {"input": [200, 150], "expected": -25.0},
                {"input": [50, 50], "expected": 0.0},
            ],
            hidden_tests=3,
            languages=["python", "java", "cpp", "c"],
            starter="def percentage_change(old, new):\n    # Write your code here\n    pass",
            passing_score=70,
            max_attempts=3,
        ),
    ],
)


# ════════════════════════════════════════════════════════════════════════
# EXAMPLE 4 — Pseudocode: prediction and execution tracing
# Skill: pseudocode.tracing (planned)
# Interaction: trace → predict → debug
# ════════════════════════════════════════════════════════════════════════

EXAMPLE_TRACE = LessonDefinition(
    id="example-trace",
    title="Trace the Loop",
    icon="🔍",
    order=1,
    concept="execution trace",
    mental_model="Step through code line by line, watching variable values change.",
    canonical_skill="pseudocode.tracing",
    estimated_minutes=25,
    diamonds=60,
    mastery_evidence=["Can trace loop variables", "Can identify off-by-one errors"],
    why_this_matters="Pseudocode tracing is tested in TCS NQT, Infosys, Wipro OAs.",
    builds_toward="Service company aptitude — pseudocode section",
    steps=[
        LessonStep(
            step_type="trace",
            title="Step Through the Code",
            content="Trace this loop. What is the final value of sum?",
            code="sum = 0\nfor i in range(1, 4):\n    sum = sum + i\nprint(sum)",
            language="python",
            prompt="Trace: i=1, sum=0+1=1; i=2, sum=1+2=3; i=3, sum=3+3=6",
            answer="6",
        ),
        LessonStep(
            step_type="predict",
            title="Predict the Output",
            question="What does this print?",
            code="x = 5\nwhile x > 0:\n    print(x)\n    x = x - 1",
            options=[
                {"id": "a", "text": "5 4 3 2 1", "correct": True},
                {"id": "b", "text": "5 4 3 2 1 0", "correct": False},
                {"id": "c", "text": "0 1 2 3 4 5", "correct": False},
            ],
            explanation="x starts at 5, prints 5, then decrements. Stops when x=0 (not > 0).",
        ),
        LessonStep(
            step_type="debug",
            title="Find the Off-by-One",
            content="This loop should print 1 through 5 but prints 0 through 4. Find the bug.",
            buggy_code="for i in range(5):\n    print(i)",
            fix_steps=["range(5) produces 0-4, use range(1, 6) for 1-5"],
            function_name="print_one_to_five",
            signature="def print_one_to_five():",
            description="Print numbers 1 through 5, one per line.",
            test_cases=[{"input": [], "expected": "1\n2\n3\n4\n5"}],
            hidden_tests=1,
            language="python",
            starter="def print_one_to_five():\n    # Write your code here\n    pass",
            passing_score=70,
            max_attempts=3,
        ),
    ],
)


# ════════════════════════════════════════════════════════════════════════
# EXAMPLE 5 — SQL: relational query behavior
# Skill: sql.queries (planned)
# Interaction: sql → discover → build
# ════════════════════════════════════════════════════════════════════════

EXAMPLE_SQL = LessonDefinition(
    id="example-sql-query",
    title="Find Employees by Department",
    icon="🗄️",
    order=1,
    concept="select",
    mental_model="SQL retrieves and transforms relational data using declarative queries.",
    canonical_skill="sql.queries",
    estimated_minutes=25,
    diamonds=60,
    mastery_evidence=["Can write SELECT with WHERE", "Can write INNER JOIN"],
    why_this_matters="SQL is tested in TCS NQT, Infosys, Wipro technical OAs.",
    builds_toward="Service company technical assessment — database section",
    steps=[
        LessonStep(
            step_type="sql",
            title="Query the Employees Table",
            content="Table: employees(id, name, department, salary). Find all employees in 'Sales'.",
            schema_preview="employees(id INTEGER, name TEXT, department TEXT, salary INTEGER)",
            sample_data="1 | Alice | Sales | 50000\n2 | Bob | Engineering | 70000\n3 | Carol | Sales | 55000",
            prompt="SELECT * FROM employees WHERE department = 'Sales';",
            answer_placeholder="SELECT ...",
        ),
        LessonStep(
            step_type="discover",
            title="INNER JOIN",
            content="Combine employees with departments using INNER JOIN.",
            visual="employees ⋈ departments ON employees.department = departments.name",
            interaction="select-value",
            prompt="What does INNER JOIN return?",
            values=["Only matching rows from both tables", "All rows from left table", "All rows from both tables"],
            answer="Only matching rows from both tables",
        ),
        LessonStep(
            step_type="build",
            title="Write a Join Query",
            content="List employee names with their department names.",
            function_name="employee_department_query",
            signature="def employee_department_query() -> str:",
            description="Return a SQL query string joining employees and departments.",
            test_cases=[{"input": [], "expected": "SELECT e.name, d.name FROM employees e INNER JOIN departments d ON e.department = d.name"}],
            hidden_tests=2,
            language="sql",
            starter="-- Write your SQL query here\nSELECT ",
            passing_score=70,
            max_attempts=3,
        ),
    ],
)


# ════════════════════════════════════════════════════════════════════════
# EXAMPLE 6 — Internet foundations: client-server interaction
# Skill: internet.client_server (planned)
# Interaction: network_sim → discover → predict
# ════════════════════════════════════════════════════════════════════════

EXAMPLE_CLIENT_SERVER = LessonDefinition(
    id="example-client-server",
    title="The HTTP Round Trip",
    icon="🌐",
    order=1,
    concept="http",
    mental_model="The browser sends a request; the server responds. The server never pushes without a request.",
    canonical_skill="internet.client_server",
    estimated_minutes=20,
    diamonds=50,
    mastery_evidence=["Can trace an HTTP request/response cycle", "Can identify request vs response"],
    why_this_matters="Understanding client-server interaction is foundational for web development and debugging.",
    builds_toward="Service company technical assessment — CS fundamentals",
    steps=[
        LessonStep(
            step_type="network_sim",
            title="Trace the Request",
            content="User types a URL. Trace what happens from browser to server and back.",
            visual="Browser → DNS → TCP → HTTP Request → Server → HTTP Response → Browser",
            interaction="select-value",
            prompt="Who initiates the HTTP request?",
            values=["Browser (client)", "Server", "DNS server"],
            answer="Browser (client)",
        ),
        LessonStep(
            step_type="discover",
            title="Request vs Response",
            content="The browser sends an HTTP request; the server sends back an HTTP response.",
            visual="Request: GET /index.html HTTP/1.1\nResponse: 200 OK + HTML body",
            prompt="Which contains the status code (200, 404, 500)?",
            values=["Request", "Response", "Both"],
            answer="Response",
        ),
        LessonStep(
            step_type="predict",
            title="What Happens Next?",
            question="The user clicks a link. The browser sends...",
            options=[
                {"id": "a", "text": "A new HTTP request to the server", "correct": True},
                {"id": "b", "text": "Nothing, the server pushes the page", "correct": False},
                {"id": "c", "text": "An email to the webmaster", "correct": False},
            ],
            explanation="The browser always initiates. The server never pushes without a request.",
        ),
    ],
)


# ════════════════════════════════════════════════════════════════════════
# Registry of all examples
# ════════════════════════════════════════════════════════════════════════

REPRESENTATIVE_EXAMPLES = [
    EXAMPLE_VARIABLE_STATE,
    EXAMPLE_TWO_POINTERS,
    EXAMPLE_PERCENTAGE,
    EXAMPLE_TRACE,
    EXAMPLE_SQL,
    EXAMPLE_CLIENT_SERVER,
]

EXAMPLE_BY_ID = {lesson.id: lesson for lesson in REPRESENTATIVE_EXAMPLES}

EXAMPLE_SKILL_MAP = {
    "example-variable-state": "coding.variables",
    "example-two-pointers": "dsa.two_pointers",
    "example-percentage": "aptitude.quantitative",
    "example-trace": "pseudocode.tracing",
    "example-sql-query": "sql.queries",
    "example-client-server": "internet.client_server",
}
