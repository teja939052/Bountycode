"""Representative vertical examples demonstrating the Foundation 1 architecture.

Six lessons across different subjects, each using the shared lesson runtime
(LessonDefinition / LessonStep schema) and canonical skill IDs from the
curriculum manifest.

Each lesson separates four distinct responsibilities:
- Instructional intent: what the student should learn
- Interaction widget: what the student physically does
- Simulation engine: deterministic state transitions
- Evaluator: how understanding is assessed

Step types use frontend-compatible values from LessonPlayer.tsx.
Simulation engines provide deterministic state transitions.
"""

from __future__ import annotations

from app.content.lesson_definitions import (
    LessonDefinition,
    LessonStep,
)

# ════════════════════════════════════════════════════════════════════════
# EXAMPLE 1 — Programming fundamentals: variable state
# Skill: coding.variables (published)
# Intent: discover → predict → construct
# Widget: decision_card → numerical_entry → code_sandbox
# Engine: programming_state_v1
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
    mastery_evidence=[
        "Can create and initialize a variable",
        "Can predict value after assignment",
    ],
    why_this_matters="Every program stores data in variables before using it.",
    builds_toward="SDE Fundamentals — data storage and state management",
    steps=[
        LessonStep(
            step_type="explain",
            title="The Unlabeled Box",
            content="A crate holds 5 apples but has no label. The program cannot remember it without a name.",
            visual="📦 ??? → 🍎🍎🍎🍎🍎",
            instructional_intent="discover",
            widget_id="decision_card",
            prompt="What should the program remember?",
            values=[5, "apple", "apples = 5"],
            answer="apples = 5",
        ),
        LessonStep(
            step_type="predict_output",
            title="What Does the Program Know?",
            content="After apples = 5, what does the program know?",
            instructional_intent="predict",
            widget_id="decision_card",
            simulation_engine_id="programming_state_v1",
            simulation_parameters={
                "program": [
                    {"op": "assign", "variable": "apples", "expression": {"kind": "literal", "value": 5}}
                ]
            },
            question="The variable apples now holds...",
            options=[
                {"id": "a", "text": "5", "correct": True},
                {"id": "b", "text": "'apples'", "correct": False},
                {"id": "c", "text": "nothing yet", "correct": False},
            ],
            explanation="The variable apples now holds the value 5.",
            misconception_feedback={
                "b": "apples is the name of the variable, not the value it stores.",
                "c": "The assignment apples = 5 stores the value immediately.",
            },
        ),
        LessonStep(
            step_type="code_lab",
            title="Store the Inventory",
            content="Create variables for a shop inventory.",
            instructional_intent="construct",
            widget_id="code_sandbox",
            simulation_engine_id="programming_state_v1",
            function_name="label_inventory",
            signature="def label_inventory() -> dict=",
            description="Return a dict with apples=5, bread=3, milk=2.",
            test_cases=[{"input": [], "expected": {"apples": 5, "bread": 3, "milk": 2}}],
            hidden_tests=3,
            language="python",
            starter="def label_inventory():\n    # Write your code here\n    pass",
            passing_score=70,
            max_attempts=3,
            misconception_feedback={
                "wrong_keys": "Use the exact item names as dictionary keys: 'apples', 'bread', 'milk'.",
                "wrong_values": "Check the quantities: apples=5, bread=3, milk=2.",
            },
        ),
    ],
)


# ════════════════════════════════════════════════════════════════════════
# EXAMPLE 2 — DSA: Two Pointers algorithm manipulation
# Skill: dsa.two_pointers (published)
# Intent: discover → manipulate → predict → construct → transfer
# Widget: array_manipulation → decision_card → code_sandbox
# Engine: array_algorithm_v1
# ════════════════════════════════════════════════════════════════════════

EXAMPLE_TWO_POINTERS = LessonDefinition(
    id="example-two-pointers",
    title="Two Mirrors",
    icon="👉",
    order=1,
    concept="two_pointers",
    mental_model="Two pointers walk from opposite ends — O(n) instead of O(n²).",
    canonical_skill="dsa.two_pointers",
    estimated_minutes=25,
    diamonds=75,
    mastery_evidence=[
        "Can recognize when two pointers apply",
        "Can implement two-sum-sorted",
    ],
    why_this_matters="Two pointers turn brute-force O(n²) into O(n). A common pattern in array interview questions.",
    builds_toward="DSA Interviews — array pattern recognition",
    steps=[
        LessonStep(
            step_type="interactive",
            title="The Mirror Room",
            content="Mirrors show numbers. Find two mirrors that sum to target, walking from both ends.",
            instructional_intent="discover",
            widget_id="array_manipulation",
            simulation_engine_id="array_algorithm_v1",
            simulation_parameters={
                "array": [2, 7, 11, 15],
                "algorithm": "two_sum",
                "target": 9,
                "pointers": {"left": 0, "right": 3},
            },
            prompt="Why does walking from both ends save time?",
            values=["Eliminates candidates safely", "Checks every pair once", "Binary search"],
            answer="Eliminates candidates safely",
            explanation="Two pointers maintain a valid search interval. Each move eliminates candidates that cannot contain the answer, so we never revisit them.",
            misconception_feedback={
                "Checks every pair once": "Two pointers doesn't check every pair — it uses the sorted invariant to eliminate candidates safely.",
                "Binary search": "Binary search halves the search space; two pointers uses problem-specific invariants to eliminate candidates.",
            },
        ),
        LessonStep(
            step_type="predict_output",
            title="Predict the Path",
            content="nums=[2,7,11,15], target=9. First iteration: 2+15=17 > 9, so which pointer moves?",
            instructional_intent="predict",
            widget_id="decision_card",
            simulation_engine_id="array_algorithm_v1",
            question="Which pointer moves first?",
            options=[
                {"id": "a", "text": "right moves inward (position 2)", "correct": True},
                {"id": "b", "text": "left moves inward (position 1)", "correct": False},
                {"id": "c", "text": "both move at once", "correct": False},
            ],
            explanation="2+15=17 > 9, so we need a smaller sum. Moving right inward decreases the sum.",
            misconception_feedback={
                "b": "Moving left increases the sum (7+15=22), making it worse.",
                "c": "Only one pointer moves per iteration to preserve the search invariant.",
            },
        ),
        LessonStep(
            step_type="code_lab",
            title="Two Sum Sorted",
            content="Implement two-sum-sorted with two pointers.",
            instructional_intent="construct",
            widget_id="code_sandbox",
            function_name="two_sum",
            signature="def two_sum(nums: list, target: int) -> list=",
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
            misconception_feedback={
                "both_pointers_move": "Only move the pointer that brings the sum closer to target.",
                "unsorted_array": "Two pointers requires sorted input — it won't work on unsorted data.",
            },
        ),
        LessonStep(
            step_type="practice",
            title="Container With Most Water",
            content="Apply two pointers to maximize area between two lines.",
            instructional_intent="transfer",
            widget_id="array_manipulation",
            simulation_engine_id="array_algorithm_v1",
            simulation_parameters={
                "array": [1, 8, 6, 2, 5, 4, 8, 3, 7],
                "algorithm": "container_most_water",
            },
            question="Given heights [1,8,6,2,5,4,8,3,7], which two lines hold the most water?",
            options=[
                {"id": "a", "text": "Lines at indices 1 and 8 (area=49)", "correct": True},
                {"id": "b", "text": "Lines at indices 1 and 6 (area=48)", "correct": False},
                {"id": "c", "text": "Lines at indices 0 and 7 (area=7)", "correct": False},
            ],
            explanation="Width=7, height=min(8,7)=7, area=49. This is the maximum possible.",
            misconception_feedback={
                "b": "Area = width × min(height). Indices 1 and 6: width=5, height=min(8,8)=8, area=40.",
                "c": "Indices 0 and 7: width=7, height=min(1,7)=1, area=7 — very small.",
            },
        ),
    ],
)


# ════════════════════════════════════════════════════════════════════════
# EXAMPLE 3 — Quantitative aptitude: successive percentage
# Skill: aptitude.percentage_fundamentals (planned)
# Intent: discover → construct → transfer
# Widget: slider → decision_card → numerical_entry
# Engine: mathematical_v1
# ════════════════════════════════════════════════════════════════════════

EXAMPLE_PERCENTAGE = LessonDefinition(
    id="example-percentage",
    title="The Growing Bar",
    icon="📊",
    order=1,
    concept="percentage",
    mental_model="Percentage is a fraction of 100 — successive changes compound, they don't cancel.",
    canonical_skill="aptitude.percentage_fundamentals",
    estimated_minutes=20,
    diamonds=50,
    mastery_evidence=[
        "Can compute percentage change",
        "Can visualize successive percentage as compound operations",
    ],
    why_this_matters="Percentages appear in every aptitude test — TCS NQT, Infosys, Wipro, Accenture.",
    builds_toward="Service company aptitude — quantitative section",
    steps=[
        LessonStep(
            step_type="interactive",
            title="Visualize Percentage",
            content="A bar represents 100%. Adjust the slider to see what percentage changes do.",
            instructional_intent="discover",
            widget_id="slider",
            simulation_engine_id="mathematical_v1",
            simulation_parameters={
                "problem_type": "percentage",
                "base_value": 100,
            },
            prompt="If the bar is 200 units long and 25% is highlighted, how long is the highlighted part?",
            values=[25, 50, 100, 200],
            answer="50",
        ),
        LessonStep(
            step_type="predict_output",
            title="Successive Percentage Trap",
            content="A price increases by 20%, then a 20% discount is applied. Is the final price back to original?",
            instructional_intent="predict",
            widget_id="decision_card",
            simulation_engine_id="mathematical_v1",
            simulation_parameters={
                "problem_type": "successive_percentage",
                "base_value": 100,
                "first_change": 20,
                "second_change": -20,
            },
            question="Final price compared to original ₹1000?",
            options=[
                {"id": "a", "text": "₹1000 (back to original)", "correct": False},
                {"id": "b", "text": "₹960 (4% less than original)", "correct": True},
                {"id": "c", "text": "₹1040 (4% more than original)", "correct": False},
            ],
            explanation="₹1000 × 1.20 = ₹1200, then ₹1200 × 0.80 = ₹960. Net: -4%.",
            misconception_feedback={
                "a": "A 20% increase followed by a 20% decrease does NOT cancel. The discount applies to the higher value (₹1200), not the original (₹1000).",
                "c": "The net change is negative because the discount is applied to the increased amount.",
            },
        ),
        LessonStep(
            step_type="numerical_entry",
            title="Compute Successive Percentage",
            content="A shop increases price by 30%, then offers 20% discount. What is the net percentage change?",
            instructional_intent="construct",
            widget_id="numerical_entry",
            simulation_engine_id="mathematical_v1",
            simulation_parameters={
                "problem_type": "successive_percentage",
                "base_value": 100,
                "first_change": 30,
                "second_change": -20,
            },
            test_cases=[{"input": [], "expected": 4.0}],
            hidden_tests=3,
            language="python",
            starter="",
            passing_score=70,
            max_attempts=3,
            misconception_feedback={
                "wrong_sign": "The net change is positive when increase > decrease in absolute terms applied to different bases.",
                "wrong_value": "Compute: 100 × 1.30 = 130, then 130 × 0.80 = 104. Net: +4%.",
            },
        ),
    ],
)


# ════════════════════════════════════════════════════════════════════════
# EXAMPLE 4 — Pseudocode: execution tracing
# Skill: pseudocode.tracing (planned)
# Intent: discover → predict → debug
# Widget: execution_stepper → decision_card → code_sandbox
# Engine: programming_state_v1
# ════════════════════════════════════════════════════════════════════════

EXAMPLE_TRACE = LessonDefinition(
    id="example-trace",
    title="Trace the Loop",
    icon="🔍",
    order=1,
    concept="execution_trace",
    mental_model="Step through code line by line, watching variable values change.",
    canonical_skill="pseudocode.tracing",
    estimated_minutes=25,
    diamonds=60,
    mastery_evidence=[
        "Can trace loop variables",
        "Can identify off-by-one errors",
    ],
    why_this_matters="Pseudocode tracing is tested in TCS NQT, Infosys, Wipro OAs.",
    builds_toward="Service company aptitude — pseudocode section",
    steps=[
        LessonStep(
            step_type="interactive",
            title="Step Through the Code",
            content="Trace this loop. What is the final value of sum?",
            instructional_intent="discover",
            widget_id="execution_stepper",
            simulation_engine_id="programming_state_v1",
            simulation_parameters={
                "program": [
                    {"op": "assign", "variable": "sum", "expression": {"kind": "literal", "value": 0}},
                    {"op": "assign", "variable": "i", "expression": {"kind": "literal", "value": 1}},
                    {"op": "while", "condition": {"kind": "binary_op", "left": {"kind": "variable", "name": "i"}, "operator": "<", "right": {"kind": "literal", "value": 4}}, "exit_line": 6},
                    {"op": "assign", "variable": "sum", "expression": {"kind": "binary_op", "left": {"kind": "variable", "name": "sum"}, "operator": "+", "right": {"kind": "variable", "name": "i"}}},
                    {"op": "assign", "variable": "i", "expression": {"kind": "binary_op", "left": {"kind": "variable", "name": "i"}, "operator": "+", "right": {"kind": "literal", "value": 1}}},
                    {"op": "jump", "target": 2},
                ]
            },
            prompt="Trace: i=1, sum=0+1=1; i=2, sum=1+2=3; i=3, sum=3+3=6",
            answer="6",
        ),
        LessonStep(
            step_type="predict_output",
            title="Predict the Output",
            content="What does this print?",
            instructional_intent="predict",
            widget_id="decision_card",
            simulation_engine_id="programming_state_v1",
            question="What does this print?",
            code="x = 5\nwhile x > 0:\n    print(x)\n    x = x - 1",
            options=[
                {"id": "a", "text": "5 4 3 2 1", "correct": True},
                {"id": "b", "text": "5 4 3 2 1 0", "correct": False},
                {"id": "c", "text": "0 1 2 3 4 5", "correct": False},
            ],
            explanation="x starts at 5, prints 5, then decrements. Stops when x=0 (not > 0).",
            misconception_feedback={
                "b": "When x=0, the condition x > 0 is false, so 0 is never printed.",
                "c": "The loop counts down from 5, not up from 0.",
            },
        ),
        LessonStep(
            step_type="code_lab",
            title="Fix the Off-by-One",
            content="This loop should print 1 through 5 but prints 0 through 4. Fix it.",
            instructional_intent="debug",
            widget_id="code_sandbox",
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
            misconception_feedback={
                "range_5": "range(5) produces 0,1,2,3,4 — not 1,2,3,4,5. Use range(1,6).",
                "print_0": "The first printed value should be 1, not 0.",
            },
        ),
    ],
)


# ════════════════════════════════════════════════════════════════════════
# EXAMPLE 5 — SQL: relational join
# Skill: sql.inner_join (planned)
# Intent: discover → construct → transfer
# Widget: table_manipulation → code_sandbox
# Engine: relational_table_v1
# ════════════════════════════════════════════════════════════════════════

EXAMPLE_SQL = LessonDefinition(
    id="example-sql-query",
    title="Find Employees by Department",
    icon="🗄️",
    order=1,
    concept="inner_join",
    mental_model="INNER JOIN returns only matching rows; unmatched rows disappear.",
    canonical_skill="sql.inner_join",
    estimated_minutes=25,
    diamonds=60,
    mastery_evidence=[
        "Can write INNER JOIN",
        "Can distinguish INNER from LEFT JOIN",
    ],
    why_this_matters="SQL is tested in TCS NQT, Infosys, Wipro technical OAs.",
    builds_toward="Service company technical assessment — database section",
    steps=[
        LessonStep(
            step_type="interactive",
            title="What Happens to Unmatched Rows?",
            content="Construct the result of an INNER JOIN between students and departments.",
            instructional_intent="discover",
            widget_id="table_manipulation",
            simulation_engine_id="relational_table_v1",
            simulation_parameters={
                "tables": {
                    "students": [
                        {"id": 1, "name": "Arun", "dept_id": 1},
                        {"id": 2, "name": "Priya", "dept_id": 2},
                        {"id": 3, "name": "Ravi", "dept_id": 3},
                    ],
                    "departments": [
                        {"id": 1, "name": "CSE"},
                        {"id": 2, "name": "ECE"},
                    ],
                },
                "operation": "inner_join",
                "on_column": "dept_id",
            },
            prompt="Ravi has dept_id=3, but no department has id=3. What happens to Ravi?",
            options=[
                {"id": "a", "text": "Ravi appears with NULL department", "correct": False},
                {"id": "b", "text": "Ravi disappears from the result", "correct": True},
                {"id": "c", "text": "Ravi causes an error", "correct": False},
            ],
            explanation="INNER JOIN only returns rows with matches in both tables. Ravi's dept_id=3 has no matching department.",
            misconception_feedback={
                "a": "That would be a LEFT JOIN. INNER JOIN drops unmatched rows.",
                "c": "SQL doesn't error on unmatched rows — it simply excludes them.",
            },
        ),
        LessonStep(
            step_type="sql_lab",
            title="Write the Join Query",
            content="List employee names with their department names using INNER JOIN.",
            instructional_intent="construct",
            widget_id="code_sandbox",
            simulation_engine_id="relational_table_v1",
            function_name="employee_department_query",
            signature="def employee_department_query() -> str=",
            description="Return a SQL query string joining employees and departments.",
            test_cases=[{"input": [], "expected": "SELECT e.name, d.name FROM employees e INNER JOIN departments d ON e.department_id = d.id"}],
            hidden_tests=2,
            language="sql",
            starter="-- Write your SQL query here\nSELECT ",
            passing_score=70,
            max_attempts=3,
            misconception_feedback={
                "wrong_join": "Use INNER JOIN to get only matching rows. LEFT JOIN would include unmatched employees.",
                "missing_on": "Always specify the ON condition to tell SQL how to match rows.",
            },
        ),
    ],
)


# ════════════════════════════════════════════════════════════════════════
# EXAMPLE 6 — Logical reasoning: constraint arrangement
# Skill: reasoning.constraint_satisfaction (planned)
# Intent: discover → construct → transfer
# Widget: constraint_puzzle
# Engine: constraint_v1
# ════════════════════════════════════════════════════════════════════════

EXAMPLE_CONSTRAINT = LessonDefinition(
    id="example-constraint-arrangement",
    title="Seating Arrangement",
    icon="🪑",
    order=1,
    concept="constraint_satisfaction",
    mental_model="Place entities in positions satisfying all constraints — eliminate impossible placements.",
    canonical_skill="reasoning.constraint_satisfaction",
    estimated_minutes=20,
    diamonds=50,
    mastery_evidence=[
        "Can apply constraints to eliminate impossible arrangements",
        "Can find a valid arrangement satisfying all constraints",
    ],
    why_this_matters="Constraint satisfaction is core to logical reasoning in placement tests.",
    builds_toward="Service company aptitude — reasoning section",
    steps=[
        LessonStep(
            step_type="interactive",
            title="Place the Students",
            content="Three students (A, B, C) sit in three seats (0, 1, 2). A must sit before B.",
            instructional_intent="discover",
            widget_id="constraint_puzzle",
            simulation_engine_id="constraint_v1",
            simulation_parameters={
                "entities": ["A", "B", "C"],
                "positions": [0, 1, 2],
                "constraints": [{"type": "before", "entity1": "A", "entity2": "B"}],
            },
            prompt="Drag A to a seat before B.",
        ),
        LessonStep(
            step_type="practice",
            title="Solve the Arrangement",
            content="Place all three students satisfying all constraints.",
            instructional_intent="construct",
            widget_id="constraint_puzzle",
            simulation_engine_id="constraint_v1",
            simulation_parameters={
                "entities": ["A", "B", "C"],
                "positions": [0, 1, 2],
                "constraints": [
                    {"type": "before", "entity1": "A", "entity2": "B"},
                    {"type": "adjacent", "entity1": "B", "entity2": "C"},
                ],
            },
            test_cases=[{"input": [], "expected": {"A": 0, "B": 1, "C": 2}}],
            hidden_tests=2,
            language="python",
            starter="",
            passing_score=70,
            max_attempts=3,
            misconception_feedback={
                "constraint_violation": "Check each constraint: A must be before B, and B must be adjacent to C.",
                "incomplete": "All three students must be placed.",
            },
            expected_assignment={"A": 0, "B": 1, "C": 2},
        ),
    ],
)


# ════════════════════════════════════════════════════════════════════════
# EXAMPLE 7 — C memory & pointers laboratory
# Skill: c.pointers (planned)
# Intent: discover → predict → construct → debug
# Widget: execution_stepper → decision_card → code_sandbox
# Engine: c_memory_v1
# ════════════════════════════════════════════════════════════════════════

EXAMPLE_C_MEMORY = LessonDefinition(
    id="example-c-memory",
    title="The Pointer Challenge",
    icon="🧠",
    order=1,
    concept="pointer",
    mental_model="A pointer stores a memory address. Dereferencing (*p) accesses the value at that address. p++ moves to the next address.",
    canonical_skill="c.pointers",
    estimated_minutes=25,
    diamonds=75,
    mastery_evidence=[
        "Can distinguish pointer address from referenced value",
        "Can perform pointer arithmetic within bounds",
        "Can identify invalid dereferencing (NULL, out of bounds)",
    ],
    why_this_matters="Pointers are foundational to C programming and appear in TCS, Infosys, Wipro technical assessments.",
    builds_toward="C Programming — memory management and systems programming",
    steps=[
        LessonStep(
            step_type="explain",
            title="Addresses and Pointers",
            content="Memory is an array of cells, each with an address. A pointer variable stores an address, not a value.",
            instructional_intent="discover",
            widget_id="decision_card",
            prompt="What does a pointer store?",
            options=[
                {"id": "a", "text": "A memory address", "correct": True},
                {"id": "b", "text": "The value itself", "correct": False},
                {"id": "c", "text": "Both address and value", "correct": False},
            ],
            answer="A memory address",
            explanation="A pointer variable holds a memory address. To access the value at that address, you dereference it with *p.",
            misconception_feedback={
                "b": "That's what a regular variable does. A pointer holds the address where the value lives.",
                "c": "A pointer holds one thing: an address. The value is at that address, not in the pointer.",
            },
        ),
        LessonStep(
            step_type="predict_output",
            title="Dereferencing vs Pointer Value",
            content="p points to address 1004, where value 35 is stored. What is p? What is *p?",
            instructional_intent="predict",
            widget_id="decision_card",
            simulation_engine_id="c_memory_v1",
            simulation_parameters={
                "array_size": 5,
                "element_size": 4,
                "base_address": 1000,
                "initial_values": [10, 20, 30, 35, 50],
                "pointer_start": 1004,
            },
            question="p = ? and *p = ?",
            options=[
                {"id": "a", "text": "p=1004, *p=35", "correct": True},
                {"id": "b", "text": "p=35, *p=1004", "correct": False},
                {"id": "c", "text": "p=1004, *p=1004", "correct": False},
            ],
            explanation="p holds the address 1004. *p dereferences p to read the value at address 1004, which is 35.",
            misconception_feedback={
                "b": "This swaps p and *p. p is the address (1004), *p is the value at that address (35).",
                "c": "*p reads from memory at p's address. It doesn't return the address itself.",
            },
        ),
        LessonStep(
            step_type="interactive",
            title="Pointer Arithmetic Challenge",
            content="Change the third array element (index 2) to 35 using pointer operations, then return the pointer to its original position.",
            instructional_intent="construct",
            widget_id="execution_stepper",
            simulation_engine_id="c_memory_v1",
            simulation_parameters={
                "array_size": 5,
                "element_size": 4,
                "base_address": 1000,
                "initial_values": [10, 20, 30, 40, 50],
                "pointer_start": 1000,
            },
            allowed_actions=["pointer_increment", "dereference_write", "pointer_decrement", "print_value", "print_address"],
            challenge={
                "objective": "Set memory[1008] = 35 (third element), then return pointer to 1000",
                "constraints": [
                    "Do not change memory[1000], memory[1004], memory[1012], or memory[1016]",
                    "Pointer must end at address 1000",
                ],
            },
        ),
        LessonStep(
            step_type="code_lab",
            title="Implement Pointer-Based Update",
            content="Write a C function that uses pointer arithmetic to update the third element of an array.",
            instructional_intent="construct",
            widget_id="code_sandbox",
            function_name="update_third_element",
            signature="void update_third_element(int* arr, int n):",
            description="Set arr[2] = 35 using pointer arithmetic, then restore the pointer to arr.",
            test_cases=[{"input": [], "expected": "arr[2] == 35"}],
            hidden_tests=3,
            language="c",
            starter="void update_third_element(int* arr, int n) {\n    // Write your code here\n}",
            passing_score=70,
            max_attempts=3,
            misconception_feedback={
                "arr_plus_2": "arr + 2 advances the pointer by 2 * sizeof(int) bytes, not 2 bytes.",
                "dereference_before_move": "Dereference (*ptr) to access the value, then move the pointer (ptr++).",
            },
        ),
        LessonStep(
            step_type="practice",
            title="Invalid Dereferencing",
            content="What happens when you dereference a NULL pointer or an out-of-bounds pointer?",
            instructional_intent="debug",
            widget_id="decision_card",
            simulation_engine_id="c_memory_v1",
            simulation_parameters={
                "array_size": 5,
                "element_size": 4,
                "base_address": 1000,
                "initial_values": [10, 20, 30, 40, 50],
            },
            question="ptr is NULL (uninitialized). What happens when you execute *ptr = 99?",
            options=[
                {"id": "a", "text": "Sets memory at address 0 to 99", "correct": False},
                {"id": "b", "text": "Runtime error — NULL pointer dereference", "correct": True},
                {"id": "c", "text": "Silently succeeds, nothing happens", "correct": False},
            ],
            explanation="Dereferencing an uninitialized (NULL) pointer is undefined behavior. The simulation reports an error rather than simulating undefined results.",
            misconception_feedback={
                "a": "NULL is address 0, which is not a valid array address. The simulation prevents this.",
                "c": "NULL pointer dereference is undefined behavior — it should never silently succeed.",
            },
        ),
    ],
)


# ════════════════════════════════════════════════════════════════════════
# EXAMPLE 8 — C++ OOP: Classes & Objects
# Skill: cpp.classes_objects (planned)
# Intent: discover → construct → debug
# Widget: decision_card → code_sandbox
# Engine: programming_state_v1
# ════════════════════════════════════════════════════════════════════════

EXAMPLE_CPP_OOP = LessonDefinition(
    id="example-cpp-oop",
    title="Classes & Objects",
    icon="🏗️",
    order=1,
    concept="class",
    mental_model="A class is a blueprint; an object is an instance built from that blueprint.",
    canonical_skill="cpp.classes_objects",
    estimated_minutes=25,
    diamonds=75,
    mastery_evidence=[
        "Can define a class with data members and member functions",
        "Can instantiate objects and call methods",
    ],
    why_this_matters="OOP is fundamental to C++ programming and appears in technical interviews.",
    builds_toward="C++ Programming — object-oriented design",
    steps=[
        LessonStep(
            step_type="explain",
            title="Classes & Objects",
            content="A class is a blueprint for creating objects. An object is an instance of a class with its own state.",
            instructional_intent="discover",
            widget_id="decision_card",
            prompt="What is a class?",
            options=[
                {"id": "a", "text": "A blueprint for creating objects", "correct": True},
                {"id": "b", "text": "An instance of an object", "correct": False},
                {"id": "c", "text": "A built-in data type", "correct": False},
            ],
            answer="A blueprint for creating objects",
            explanation="A class defines the structure and behavior that objects of that class will have.",
        ),
        LessonStep(
            step_type="code_lab",
            title="Implement a Class",
            content="Implement a Rectangle class with width, height, and area() method.",
            instructional_intent="construct",
            widget_id="code_sandbox",
            function_name="rectangle_area",
            signature="class Rectangle=",
            description="Create a Rectangle class with width, height attributes and area() method.",
            test_cases=[{"input": [], "expected": 50}],
            hidden_tests=3,
            language="python",
            starter="class Rectangle:\n    def __init__(self, width, height):\n        pass\n    \n    def area(self):\n        pass",
            passing_score=70,
            max_attempts=3,
            misconception_feedback={
                "wrong_method": "The area() method should return width * height.",
                "wrong_attribute": "Store width and height as self.width and self.height.",
            },
        ),
    ],
)


# ════════════════════════════════════════════════════════════════════════
# EXAMPLE 9 — Python References
# Skill: python.object_references (planned)
# Intent: discover → predict → debug
# Widget: execution_stepper → decision_card
# Engine: programming_state_v1
# ═══════════════════════════════════════════════════════════════════════

EXAMPLE_PYTHON_REFERENCES = LessonDefinition(
    id="example-python-references",
    title="Object References",
    icon="🔗",
    order=1,
    concept="reference",
    mental_model="Python variables are names bound to objects, not boxes containing values.",
    canonical_skill="python.object_references",
    estimated_minutes=20,
    diamonds=60,
    mastery_evidence=[
        "Can distinguish variable assignment from object mutation",
        "Can predict reference behavior",
    ],
    why_this_matters="Understanding references is essential for writing correct Python code.",
    builds_toward="Python Programming — object model",
    steps=[
        LessonStep(
            step_type="explain",
            title="Variables Are Names",
            content="In Python, variables are names bound to objects. Multiple names can refer to the same object.",
            instructional_intent="discover",
            widget_id="decision_card",
            prompt="What happens when you assign a = b?",
            options=[
                {"id": "a", "text": "a becomes a copy of b", "correct": False},
                {"id": "b", "text": "a and b refer to the same object", "correct": True},
                {"id": "c", "text": "a and b are unrelated", "correct": False},
            ],
            answer="a and b refer to the same object",
            explanation="Assignment in Python binds a name to an object. Multiple names can refer to the same object.",
        ),
        LessonStep(
            step_type="predict_output",
            title="Predict Reference Behavior",
            content="What is the output of this code?",
            instructional_intent="predict",
            widget_id="execution_stepper",
            simulation_engine_id="programming_state_v1",
            simulation_parameters={
                "program": [
                    {"op": "assign", "variable": "a", "expression": {"kind": "literal", "value": [1, 2, 3]}},
                    {"op": "assign", "variable": "b", "expression": {"kind": "variable", "name": "a"}},
                    {"op": "array_assign", "array": "a", "index": {"kind": "literal", "value": 0}, "expression": {"kind": "literal", "value": 99}},
                    {"op": "print", "expression": {"kind": "variable", "name": "b"}},
                ]
            },
            question="What does print(b) output?",
            options=[
                {"id": "a", "text": "[1, 2, 3]", "correct": False},
                {"id": "b", "text": "[99, 2, 3]", "correct": True},
                {"id": "c", "text": "[99]", "correct": False},
            ],
            explanation="a and b refer to the same list object. Modifying a[0] affects b[0] too.",
            misconception_feedback={
                "wrong_copy": "Assignment doesn't copy the object — it creates another name for the same object.",
            },
        ),
    ],
)


# ════════════════════════════════════════════════════════════════════════
# EXAMPLE 10 — SQL Normalization
# Skill: sql.normalization (planned)
# Intent: discover → construct
# Widget: table_manipulation → decision_card
# Engine: relational_table_v1
# ═══════════════════════════════════════════════════════════════════════

EXAMPLE_SQL_NORMALIZATION = LessonDefinition(
    id="example-sql-normalization",
    title="Database Normalization",
    icon="🗄️",
    order=1,
    concept="normalization",
    mental_model="Normalization organizes data to reduce redundancy and improve integrity.",
    canonical_skill="sql.normalization",
    estimated_minutes=25,
    diamonds=60,
    mastery_evidence=[
        "Can identify normalization issues",
        "Can decompose tables to 3NF",
    ],
    why_this_matters="Database normalization is essential for database design interviews.",
    builds_toward="SQL and DBMS — database design",
    steps=[
        LessonStep(
            step_type="explain",
            title="Normal Forms",
            content="1NF: atomic values. 2NF: no partial dependencies. 3NF: no transitive dependencies.",
            instructional_intent="discover",
            widget_id="decision_card",
            prompt="What is 3NF?",
            options=[
                {"id": "a", "text": "No transitive dependencies", "correct": True},
                {"id": "b", "text": "All values are atomic", "correct": False},
                {"id": "c", "text": "No partial dependencies", "correct": False},
            ],
            answer="No transitive dependencies",
            explanation="3NF requires 2NF plus no transitive dependencies on non-key attributes.",
        ),
        LessonStep(
            step_type="code_lab",
            title="Normalize a Table",
            content="Given a denormalized orders table, normalize it to 3NF.",
            instructional_intent="construct",
            widget_id="code_sandbox",
            function_name="normalize_orders",
            signature="def normalize_orders(orders):",
            description="Split the denormalized orders table into customers, products, and order_items tables.",
            test_cases=[{"input": [], "expected": 3}],
            hidden_tests=2,
            language="python",
            starter="def normalize_orders(orders):\n    # Split into customers, products, order_items\n    pass",
            passing_score=70,
            max_attempts=3,
            misconception_feedback={
                "wrong_normalization": "Ensure each table has a single primary key and no transitive dependencies.",
            },
        ),
    ],
)


# ════════════════════════════════════════════════════════════════════════
# EXAMPLE 11 — OS Deadlocks
# Skill: os.deadlocks (planned)
# Intent: discover → predict → debug
# Widget: decision_card → code_sandbox
# Engine: constraint_v1
# ═══════════════════════════════════════════════════════════════════════

EXAMPLE_OS_DEADLOCKS = LessonDefinition(
    id="example-os-deadlocks",
    title="Deadlock Detection",
    icon="🔄",
    order=1,
    concept="deadlocks",
    mental_model="A deadlock occurs when processes wait for resources held by each other, creating a cycle.",
    canonical_skill="os.deadlocks",
    estimated_minutes=25,
    diamonds=75,
    mastery_evidence=[
        "Can identify deadlock conditions",
        "Can detect deadlocks using resource allocation graphs",
    ],
    why_this_matters="Deadlocks are a fundamental OS concept tested in interviews.",
    builds_toward="Operating Systems — concurrency",
    steps=[
        LessonStep(
            step_type="explain",
            title="Deadlock Conditions",
            content="Four conditions for deadlock: mutual exclusion, hold and wait, no preemption, circular wait.",
            instructional_intent="discover",
            widget_id="decision_card",
            prompt="Which condition is NOT required for deadlock?",
            options=[
                {"id": "a", "text": "Mutual exclusion", "correct": False},
                {"id": "b", "text": "Resource preemption", "correct": True},
                {"id": "c", "text": "Circular wait", "correct": False},
            ],
            answer="Resource preemption",
            explanation="Deadlocks require that resources cannot be preempted (forcibly taken).",
        ),
        LessonStep(
            step_type="code_lab",
            title="Detect Deadlock",
            content="Implement deadlock detection using a resource allocation graph.",
            instructional_intent="construct",
            widget_id="code_sandbox",
            function_name="detect_deadlock",
            signature="def detect_deadlock(processes, resources, allocation, request):",
            description="Return True if a deadlock exists, False otherwise.",
            test_cases=[{"input": [], "expected": True}],
            hidden_tests=3,
            language="python",
            starter="def detect_deadlock(processes, resources, allocation, request):\n    # Implement deadlock detection\n    pass",
            passing_score=70,
            max_attempts=3,
            misconception_feedback={
                "wrong_detection": "A deadlock exists when there's a cycle in the resource allocation graph.",
            },
        ),
    ],
)


# ════════════════════════════════════════════════════════════════════════
# Registry of all examples


# ════════════════════════════════════════════════════════════════════════
# EXAMPLE 12 — DSA Arrays
# Skill: dsa.arrays (published)
# Intent: discover → manipulate → construct
# Widget: array_manipulation → decision_card
# Engine: array_algorithm_v1
# ═══════════════════════════════════════════════════════════════════════

EXAMPLE_DSA_ARRAYS = LessonDefinition(
    id="example-dsa-arrays",
    title="Array Traversal",
    icon="📋",
    order=1,
    concept="array",
    mental_model="An array is contiguous memory with indexed access.",
    canonical_skill="dsa.arrays",
    estimated_minutes=20,
    diamonds=50,
    mastery_evidence=[
        "Can traverse an array",
        "Can access elements by index",
    ],
    why_this_matters="Arrays are the foundation of all data structures.",
    builds_toward="DSA — all array-based algorithms",
    steps=[
        LessonStep(
            step_type="explain",
            title="Array Basics",
            content="An array stores elements in contiguous memory, indexed from 0.",
            instructional_intent="discover",
            widget_id="decision_card",
            prompt="What is array index 0?",
            options=[
                {"id": "a", "text": "First element", "correct": True},
                {"id": "b", "text": "Last element", "correct": False},
                {"id": "c", "text": "Second element", "correct": False},
            ],
            answer="First element",
            explanation="Arrays use zero-based indexing.",
        ),
        LessonStep(
            step_type="interactive",
            title="Array Traversal",
            content="Traverse the array and find the maximum element.",
            instructional_intent="construct",
            widget_id="array_manipulation",
            simulation_engine_id="array_algorithm_v1",
            simulation_parameters={
                "array": [3, 7, 2, 9, 1, 8],
                "algorithm": "max_element",
            },
            prompt="What is the maximum element?",
            options=[
                {"id": "a", "text": "3", "correct": False},
                {"id": "b", "text": "7", "correct": False},
                {"id": "c", "text": "9", "correct": True},
            ],
            answer="9",
            explanation="The maximum element is 9 at index 3.",
        ),
    ],
)


# ════════════════════════════════════════════════════════════════════════
# EXAMPLE 13 — DSA Sliding Window
# Skill: dsa.sliding_window (planned)
# Intent: discover → manipulate → construct
# Widget: array_manipulation → code_sandbox
# Engine: array_algorithm_v1
# ═══════════════════════════════════════════════════════════════════════

EXAMPLE_DSA_SLIDING_WINDOW = LessonDefinition(
    id="example-dsa-sliding-window",
    title="Sliding Window",
    icon="🪟",
    order=1,
    concept="sliding_window",
    mental_model="A sliding window maintains a subset of elements that moves through the array.",
    canonical_skill="dsa.sliding_window",
    estimated_minutes=25,
    diamonds=75,
    mastery_evidence=[
        "Can maintain a sliding window",
        "Can compute window aggregates",
    ],
    why_this_matters="Sliding window is essential for subarray problems.",
    builds_toward="DSA — array pattern recognition",
    steps=[
        LessonStep(
            step_type="explain",
            title="Sliding Window Concept",
            content="A sliding window of size k moves through an array, maintaining a subset of k consecutive elements.",
            instructional_intent="discover",
            widget_id="decision_card",
            prompt="What does a sliding window of size 3 on [1,2,3,4,5] produce first?",
            options=[
                {"id": "a", "text": "[1,2,3]", "correct": True},
                {"id": "b", "text": "[2,3,4]", "correct": False},
                {"id": "c", "text": "[3,4,5]", "correct": False},
            ],
            answer="[1,2,3]",
            explanation="The first window of size 3 covers indices 0, 1, 2.",
        ),
        LessonStep(
            step_type="interactive",
            title="Sliding Window Sum",
            content="Compute the sum of each sliding window of size 3 on [1,2,3,4,5].",
            instructional_intent="construct",
            widget_id="array_manipulation",
            simulation_engine_id="array_algorithm_v1",
            simulation_parameters={
                "array": [1, 2, 3, 4, 5],
                "algorithm": "sliding_window_sum",
                "window_size": 3,
            },
            prompt="First window sum?",
            options=[
                {"id": "a", "text": "6", "correct": True},
                {"id": "b", "text": "9", "correct": False},
                {"id": "c", "text": "12", "correct": False},
            ],
            answer="6",
            explanation="1+2+3 = 6.",
        ),
    ],
)


# ════════════════════════════════════════════════════════════════════════
# EXAMPLE 14 — CS Complexity
# Skill: cs_fundamentals.complexity (planned)
# Intent: discover → predict → construct
# Widget: decision_card → numerical_entry
# Engine: mathematical_v1
# ═══════════════════════════════════════════════════════════════════════

EXAMPLE_CS_COMPLEXITY = LessonDefinition(
    id="example-cs-complexity",
    title="Big-O Complexity",
    icon="📊",
    order=1,
    concept="big_o",
    mental_model="Big-O describes how runtime grows with input size.",
    canonical_skill="cs_fundamentals.complexity",
    estimated_minutes=20,
    diamonds=50,
    mastery_evidence=[
        "Can classify algorithm complexity",
        "Can compare growth rates",
    ],
    why_this_matters="Complexity analysis is fundamental to algorithm selection.",
    builds_toward="CS Fundamentals — algorithm analysis",
    steps=[
        LessonStep(
            step_type="explain",
            title="Big-O Basics",
            content="Big-O describes the upper bound of growth rate as input size increases.",
            instructional_intent="discover",
            widget_id="decision_card",
            prompt="What is O(n)?",
            options=[
                {"id": "a", "text": "Linear growth", "correct": True},
                {"id": "b", "text": "Quadratic growth", "correct": False},
                {"id": "c", "text": "Constant growth", "correct": False},
            ],
            answer="Linear growth",
            explanation="O(n) means runtime grows linearly with input size.",
        ),
        LessonStep(
            step_type="numerical_entry",
            title="Compare Growth Rates",
            content="For n=1000, how many operations does O(n^2) perform?",
            instructional_intent="construct",
            widget_id="numerical_entry",
            simulation_engine_id="mathematical_v1",
            simulation_parameters={
                "problem_type": "complexity",
                "n": 1000,
            },
            test_cases=[{"input": [], "expected": 1000000}],
            hidden_tests=3,
            language="python",
            starter="",
            passing_score=70,
            max_attempts=3,
            misconception_feedback={
                "wrong_order": "n^2 = n × n = 1000 × 1000 = 1,000,000.",
            },
        ),
    ],
)


# ════════════════════════════════════════════════════════════════════════
# Registry of all examples
# ═══════════════════════════════════════════════════════════════════════

REPRESENTATIVE_EXAMPLES = [
    EXAMPLE_VARIABLE_STATE,
    EXAMPLE_TWO_POINTERS,
    EXAMPLE_PERCENTAGE,
    EXAMPLE_TRACE,
    EXAMPLE_SQL,
    EXAMPLE_CONSTRAINT,
    EXAMPLE_C_MEMORY,
    EXAMPLE_CPP_OOP,
    EXAMPLE_PYTHON_REFERENCES,
    EXAMPLE_SQL_NORMALIZATION,
    EXAMPLE_OS_DEADLOCKS,
    EXAMPLE_DSA_ARRAYS,
    EXAMPLE_DSA_SLIDING_WINDOW,
    EXAMPLE_CS_COMPLEXITY,
]

EXAMPLE_BY_ID = {lesson.id: lesson for lesson in REPRESENTATIVE_EXAMPLES}

EXAMPLE_SKILL_MAP = {
    "example-variable-state": "coding.variables",
    "example-two-pointers": "dsa.two_pointers",
    "example-percentage": "aptitude.percentage_fundamentals",
    "example-trace": "pseudocode.tracing",
    "example-sql-query": "sql.inner_join",
    "example-constraint-arrangement": "reasoning.constraint_satisfaction",
    "example-c-memory": "c.pointers",
    "example-cpp-oop": "cpp.classes_objects",
    "example-python-references": "python.object_references",
    "example-sql-normalization": "sql.normalization",
    "example-os-deadlocks": "os.deadlocks",
    "example-dsa-arrays": "dsa.arrays",
    "example-dsa-sliding-window": "dsa.sliding_window",
    "example-cs-complexity": "cs_fundamentals.complexity",
}


# ════════════════════════════════════════════════════════════════════════
# EXAMPLE 15 — DSA Sorting
# Skill: dsa.sorting (planned)
# Intent: discover → predict → construct
# Widget: decision_card → code_sandbox
# Engine: array_algorithm_v1
# ═══════════════════════════════════════════════════════════════════════

EXAMPLE_DSA_SORTING = LessonDefinition(
    id="example-dsa-sorting",
    title="Sorting Algorithms",
    icon="🔄",
    order=1,
    concept="sorting",
    mental_model="Sorting rearranges elements into order using comparisons.",
    canonical_skill="dsa.sorting",
    estimated_minutes=25,
    diamonds=75,
    mastery_evidence=[
        "Can explain sorting algorithm trade-offs",
        "Can implement a sorting algorithm",
    ],
    why_this_matters="Sorting is fundamental to DSA and appears in many interview questions.",
    builds_toward="DSA — algorithm selection and analysis",
    steps=[
        LessonStep(
            step_type="explain",
            title="Sorting Basics",
            content="Sorting arranges elements in order using comparisons.",
            instructional_intent="discover",
            widget_id="decision_card",
            prompt="Which sorting algorithm has O(n log n) average case?",
            options=[
                {"id": "a", "text": "Bubble sort", "correct": False},
                {"id": "b", "text": "Merge sort", "correct": True},
                {"id": "c", "text": "Selection sort", "correct": False},
            ],
            answer="Merge sort",
            explanation="Merge sort has O(n log n) average and worst case.",
        ),
        LessonStep(
            step_type="code_lab",
            title="Implement Merge Sort",
            content="Implement merge sort algorithm.",
            instructional_intent="construct",
            widget_id="code_sandbox",
            function_name="merge_sort",
            signature="def merge_sort(arr):",
            description="Implement merge sort that returns a sorted array.",
            test_cases=[{"input": [[3, 1, 2]], "expected": [1, 2, 3]}],
            hidden_tests=3,
            language="python",
            starter="def merge_sort(arr):\n    # Implement merge sort\n    pass",
            passing_score=70,
            max_attempts=3,
            misconception_feedback={
                "wrong_merge": "Merge step combines two sorted subarrays.",
            },
        ),
    ],
)


# ════════════════════════════════════════════════════════════════════════
# EXAMPLE 16 — Internet Foundations
# Skill: internet.client_server (planned)
# Intent: discover → predict
# Widget: decision_card → table_manipulation
# Engine: relational_table_v1
# ═══════════════════════════════════════════════════════════════════════

EXAMPLE_INTERNET = LessonDefinition(
    id="example-internet",
    title="Client-Server Interaction",
    icon="🌐",
    order=1,
    concept="http",
    mental_model="Browser sends request, server responds.",
    canonical_skill="internet.client_server",
    estimated_minutes=20,
    diamonds=50,
    mastery_evidence=[
        "Can trace HTTP request/response cycle",
        "Can distinguish request vs response",
    ],
    why_this_matters="Client-server interaction is fundamental to web development.",
    builds_toward="Internet Foundations — web development",
    steps=[
        LessonStep(
            step_type="explain",
            title="HTTP Request/Response",
            content="The browser sends an HTTP request; the server responds.",
            instructional_intent="discover",
            widget_id="decision_card",
            prompt="Who initiates an HTTP request?",
            options=[
                {"id": "a", "text": "Browser (client)", "correct": True},
                {"id": "b", "text": "Server", "correct": False},
                {"id": "c", "text": "DNS server", "correct": False},
            ],
            answer="Browser (client)",
            explanation="The browser always initiates HTTP requests.",
        ),
        LessonStep(
            step_type="interactive",
            title="HTTP Trace",
            content="Trace an HTTP request through the network stack.",
            instructional_intent="discover",
            widget_id="table_manipulation",
            simulation_engine_id="relational_table_v1",
            simulation_parameters={
                "tables": {
                    "layers": [
                        {"layer": "Application", "protocol": "HTTP"},
                        {"layer": "Transport", "protocol": "TCP"},
                        {"layer": "Network", "protocol": "IP"},
                        {"layer": "Link", "protocol": "Ethernet"},
                    ]
                }
            },
            prompt="Which layer handles DNS resolution?",
            options=[
                {"id": "a", "text": "Application", "correct": True},
                {"id": "b", "text": "Transport", "correct": False},
                {"id": "c", "text": "Network", "correct": False},
            ],
            answer="Application",
            explanation="DNS resolution happens at the Application layer.",
        ),
    ],
)


# ════════════════════════════════════════════════════════════════════════
# EXAMPLE 17 — Technical Interview
# Skill: interview.technical (planned)
# Intent: discover → construct → transfer
# Widget: decision_card → code_sandbox
# Engine: programming_state_v1
# ═══════════════════════════════════════════════════════════════════════

EXAMPLE_INTERVIEW = LessonDefinition(
    id="example-interview",
    title="Technical Interview Approach",
    icon="💼",
    order=1,
    concept="approach",
    mental_model="Approach interviews systematically: clarify, plan, implement, verify.",
    canonical_skill="interview.technical",
    estimated_minutes=25,
    diamonds=75,
    mastery_evidence=[
        "Can clarify requirements before coding",
        "Can explain complexity and trade-offs",
    ],
    why_this_matters="Technical interviews test problem-solving approach, not just coding.",
    builds_toward="Interview Preparation — coding interviews",
    steps=[
        LessonStep(
            step_type="explain",
            title="Interview Approach",
            content="Clarify requirements, discuss approach, implement, verify.",
            instructional_intent="discover",
            widget_id="decision_card",
            prompt="What should you do FIRST in a coding interview?",
            options=[
                {"id": "a", "text": "Start coding immediately", "correct": False},
                {"id": "b", "text": "Clarify requirements", "correct": True},
                {"id": "c", "text": "Ask about salary", "correct": False},
            ],
            answer="Clarify requirements",
            explanation="Always clarify requirements before writing code.",
        ),
        LessonStep(
            step_type="code_lab",
            title="Implement Solution",
            content="Implement two-sum: find two numbers that add to target.",
            instructional_intent="construct",
            widget_id="code_sandbox",
            function_name="two_sum",
            signature="def two_sum(nums, target):",
            description="Return indices of two numbers that add to target.",
            test_cases=[{"input": [[2,7,11,15], 9], "expected": [0, 1]}],
            hidden_tests=3,
            language="python",
            starter="def two_sum(nums, target):\n    # Write your solution\n    pass",
            passing_score=70,
            max_attempts=3,
            misconception_feedback={
                "wrong_approach": "Clarify requirements first, then implement.",
            },
        ),
    ],
)


# ════════════════════════════════════════════════════════════════════════
# EXAMPLE 18 — DSA Hashing
# Skill: dsa.hashing (planned)
# Intent: discover → construct → transfer
# Widget: decision_card → code_sandbox
# Engine: array_algorithm_v1
# ═══════════════════════════════════════════════════════════════════════

EXAMPLE_DSA_HASHING = LessonDefinition(
    id="example-dsa-hashing",
    title="Hash Map",
    icon="🗂️",
    order=1,
    concept="hashing",
    mental_model="A hash map maps keys to values using a hash function and array indexing.",
    canonical_skill="dsa.hashing",
    estimated_minutes=25,
    diamonds=75,
    mastery_evidence=[
        "Can implement hash map operations",
        "Can handle collisions",
    ],
    why_this_matters="Hash maps are essential for O(1) lookup in interview problems.",
    builds_toward="DSA — hash-based algorithms",
    steps=[
        LessonStep(
            step_type="explain",
            title="Hash Map Basics",
            content="A hash map maps keys to values using a hash function and array indexing.",
            instructional_intent="discover",
            widget_id="decision_card",
            prompt="What is the average time complexity of hash map lookup?",
            options=[
                {"id": "a", "text": "O(1)", "correct": True},
                {"id": "b", "text": "O(n)", "correct": False},
                {"id": "c", "text": "O(log n)", "correct": False},
            ],
            answer="O(1)",
            explanation="Hash map lookup is O(1) on average.",
        ),
        LessonStep(
            step_type="code_lab",
            title="Implement Hash Map",
            content="Implement a simple hash map with put and get operations.",
            instructional_intent="construct",
            widget_id="code_sandbox",
            function_name="hash_map",
            signature="class HashMap=",
            description="Implement a hash map with put(key, value) and get(key) methods.",
            test_cases=[{"input": [], "expected": None}],
            hidden_tests=3,
            language="python",
            starter="class HashMap:\n    def __init__(self):\n        self.store = {}\n    \n    def put(self, key, value):\n        pass\n    \n    def get(self, key):\n        pass",
            passing_score=70,
            max_attempts=3,
            misconception_feedback={
                "wrong_hash": "Use a hash function to map keys to array indices.",
            },
        ),
    ],
)


# ════════════════════════════════════════════════════════════════════════
# EXAMPLE 18 — DSA Linked List
# Skill: dsa.linked_list (planned)
# Intent: discover → construct → debug
# Widget: array_manipulation → code_sandbox
# Engine: array_algorithm_v1
# ═══════════════════════════════════════════════════════════════════════

EXAMPLE_DSA_LINKED_LIST = LessonDefinition(
    id="example-dsa-linked-list",
    title="Linked List",
    icon="🔗",
    order=1,
    concept="linked_list",
    mental_model="A linked list stores elements in nodes connected by pointers.",
    canonical_skill="dsa.linked_list",
    estimated_minutes=25,
    diamonds=75,
    mastery_evidence=[
        "Can implement linked list operations",
        "Can traverse a linked list",
    ],
    why_this_matters="Linked lists are fundamental data structures tested in interviews.",
    builds_toward="DSA — pointer-based data structures",
    steps=[
        LessonStep(
            step_type="explain",
            title="Linked List Basics",
            content="A linked list stores elements in nodes linked by pointers.",
            instructional_intent="discover",
            widget_id="decision_card",
            prompt="What is the time complexity of accessing element at index i in a linked list?",
            options=[
                {"id": "a", "text": "O(1)", "correct": False},
                {"id": "b", "text": "O(n)", "correct": True},
                {"id": "c", "text": "O(log n)", "correct": False},
            ],
            answer="O(n)",
            explanation="Linked lists require sequential access from the head.",
        ),
        LessonStep(
            step_type="code_lab",
            title="Implement Linked List",
            content="Implement a singly linked list with append and traversal.",
            instructional_intent="construct",
            widget_id="code_sandbox",
            function_name="linked_list",
            signature="class ListNode=",
            description="Implement a singly linked list with append and traverse methods.",
            test_cases=[{"input": [], "expected": None}],
            hidden_tests=3,
            language="python",
            starter="class ListNode:\n    def __init__(self, val=0, next=None):\n        self.val = val\n        self.next = next\n\nclass LinkedList:\n    def __init__(self):\n        self.head = None\n    \n    def append(self, val):\n        pass",
            passing_score=70,
            max_attempts=3,
            misconception_feedback={
                "wrong_pointer": "Remember to update the next pointer when appending.",
            },
        ),
    ],
)


# ════════════════════════════════════════════════════════════════════════
# EXAMPLE 19 — DSA Trees
# Skill: dsa.trees (planned)
# Intent: discover → construct → debug
# Widget: tree_visualizer → code_sandbox
# Engine: constraint_v1
# ═══════════════════════════════════════════════════════════════════════

EXAMPLE_DSA_TREES = LessonDefinition(
    id="example-dsa-trees",
    title="Binary Trees",
    icon="🌳",
    order=1,
    concept="tree",
    mental_model="A tree is a hierarchical structure with parent-child relationships.",
    canonical_skill="dsa.trees",
    estimated_minutes=25,
    diamonds=75,
    mastery_evidence=[
        "Can traverse a binary tree",
        "Can implement tree traversal algorithms",
    ],
    why_this_matters="Trees are fundamental data structures tested in interviews.",
    builds_toward="DSA — tree algorithms",
    steps=[
        LessonStep(
            step_type="explain",
            title="Tree Basics",
            content="A binary tree is a hierarchical structure where each node has at most two children.",
            instructional_intent="discover",
            widget_id="decision_card",
            prompt="What is the maximum number of children a binary tree node can have?",
            options=[
                {"id": "a", "text": "1", "correct": False},
                {"id": "b", "text": "2", "correct": True},
                {"id": "c", "text": "3", "correct": False},
            ],
            answer="2",
            explanation="A binary tree node has at most 2 children: left and right.",
        ),
        LessonStep(
            step_type="code_lab",
            title="Implement Tree Traversal",
            content="Implement in-order traversal of a binary tree.",
            instructional_intent="construct",
            widget_id="code_sandbox",
            function_name="inorder_traversal",
            signature="def inorder_traversal(root):",
            description="Implement in-order traversal of a binary tree.",
            test_cases=[{"input": [], "expected": []}],
            hidden_tests=3,
            language="python",
            starter="def inorder_traversal(root):\n    # Implement in-order traversal\n    pass",
            passing_score=70,
            max_attempts=3,
            misconception_feedback={
                "wrong_order": "In-order traversal visits left subtree, root, then right subtree.",
            },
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
    EXAMPLE_CONSTRAINT,
    EXAMPLE_C_MEMORY,
    EXAMPLE_CPP_OOP,
    EXAMPLE_PYTHON_REFERENCES,
    EXAMPLE_SQL_NORMALIZATION,
    EXAMPLE_OS_DEADLOCKS,
    EXAMPLE_DSA_ARRAYS,
    EXAMPLE_DSA_SLIDING_WINDOW,
    EXAMPLE_CS_COMPLEXITY,
    EXAMPLE_DSA_SORTING,
    EXAMPLE_INTERNET,
    EXAMPLE_INTERVIEW,
    EXAMPLE_DSA_HASHING,
    EXAMPLE_DSA_LINKED_LIST,
    EXAMPLE_DSA_TREES,
]

EXAMPLE_BY_ID = {lesson.id: lesson for lesson in REPRESENTATIVE_EXAMPLES}

EXAMPLE_SKILL_MAP = {
    "example-variable-state": "coding.variables",
    "example-two-pointers": "dsa.two_pointers",
    "example-percentage": "aptitude.percentage_fundamentals",
    "example-trace": "pseudocode.tracing",
    "example-sql-query": "sql.inner_join",
    "example-constraint-arrangement": "reasoning.constraint_satisfaction",
    "example-c-memory": "c.pointers",
    "example-cpp-oop": "cpp.classes_objects",
    "example-python-references": "python.object_references",
    "example-sql-normalization": "sql.normalization",
    "example-os-deadlocks": "os.deadlocks",
    "example-dsa-arrays": "dsa.arrays",
    "example-dsa-sliding-window": "dsa.sliding_window",
    "example-cs-complexity": "cs_fundamentals.complexity",
    "example-dsa-sorting": "dsa.sorting",
    "example-internet": "internet.client_server",
    "example-interview": "interview.technical",
    "example-dsa-hashing": "dsa.hashing",
    "example-dsa-linked-list": "dsa.linked_list",
    "example-dsa-trees": "dsa.trees",
}
