"""Hand-crafted lesson content for Reasoning & Pseudocode.

Lesson ID format: rea-l{level:02d}-{lesson:02d}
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


HAND_CRAFTED_REASONING_LESSONS: dict[str, dict[str, Any]] = {}

HAND_CRAFTED_REASONING_LESSONS.update(dict([

    # =========================================================================
    # NUMBER SERIES (lessons 1-10)
    # =========================================================================
    _lesson(
        lesson_id="rea-l01-01",
        theory=(
            "Number series: find the next number by identifying the pattern "
            "(arithmetic, geometric, squares, cubes, mixed)."
        ),
        analogy=(
            "A number series is like a train — each car follows a rule from the previous one."
        ),
        sections=[
            {
                "heading": "Arithmetic series",
                "body": "2, 4, 6, 8, ? → each term +2 → next = 10",
            },
        ],
        code_example=_code(
            'arr = [2, 4, 6, 8]\nnext_val = arr[-1] + 2\nprint(next_val)  # 10'
        ),
        common_mistakes=[
            {"mistake": "Assuming single pattern", "fix": "Check differences, ratios, squares."},
        ],
        exercise={
            "description": "Find next: 3, 6, 9, 12, ?",
            "starter_code": 'arr = [3, 6, 9, 12]\n# TODO next_val = arr[-1] + 3\n# TODO print(next_val)',
            "hints": "Each term +3. next = 12 + 3 = 15",
            "expected_output": "15",
        },
        quiz={
            "question": "2, 4, 8, 16, next?",
            "options": ["32", "24", "20", "18"],
            "correct": 0,
            "explanation": "Each term doubles: 16×2 = 32.",
        },
        key_takeaways=[
            "Identify the pattern rule",
            "Check differences and ratios",
            "Apply rule to find next term",
        ],
        next_steps="Learn arrangements.",
    ),
    _lesson(
        lesson_id="rea-l01-02",
        theory=(
            "Linear arrangement: arrange n distinct items in a row. Count = n!. "
            "Circular arrangement: (n-1)! because rotations are equivalent."
        ),
        analogy=(
            "Linear arrangement is like people in a line. Circular is like people around a table.",
        ),
        sections=[
            {
                "heading": "Linear vs circular",
                "body": "Linear: n! arrangements\nCircular: (n-1)! arrangements",
            },
        ],
        code_example=_code(
            'import math\nn = 3\nprint(math.factorial(n))      # 6 (linear)\nprint(math.factorial(n - 1))  # 2 (circular)'
        ),
        common_mistakes=[
            {"mistake": "Using linear formula for circular", "fix": "Circular: (n-1)! not n!."},
        ],
        exercise={
            "description": "5 people in a row: how many arrangements?",
            "starter_code": 'import math\nn = 5\n# TODO print(math.factorial(n))',
            "hints": "5! = 120\nprint(math.factorial(5))",
            "expected_output": "120",
        },
        quiz={
            "question": "Circular arrangement of n =?",
            "options": ["(n-1)!", "n!", "2^n", "none"],
            "correct": 0,
            "explanation": "Circular: (n-1)! because rotations are equivalent.",
        },
        key_takeaways=[
            "Linear: n!",
            "Circular: (n-1)!",
            "Rotations are equivalent in circle",
        ],
        next_steps="Learn directions.",
    ),
    _lesson(
        lesson_id="rea-l01-03",
        theory=(
            "Direction sense: track movement on N/E/S/W axes. Right turn = clockwise, "
            "left turn = counter-clockwise."
        ),
        analogy=(
            "Directions are like a compass rose — track each turn from North.",
        ),
        sections=[
            {
                "heading": "Direction tracking",
                "body": "Start North, turn right 90° → East. Turn right again → South.",
            },
        ],
        code_example=_code(
            'dir = 0  # 0=N, 1=E, 2=S, 3=W\ndir = (dir + 1) % 4  # right turn\nprint(dir)  # 1 (East)'
        ),
        common_mistakes=[
            {"mistake": "Confusing left/right", "fix": "Right = +1 mod 4, Left = -1 mod 4."},
        ],
        exercise={
            "description": "Start North, turn right twice. Face?",
            "starter_code": 'dir = 0\n# TODO dir = (dir + 2) % 4\n# TODO print(dir)',
            "hints": "dir = (0 + 2) % 4 = 2 (South)",
            "expected_output": "2",
        },
        quiz={
            "question": "Right turn from North =?",
            "options": ["East", "West", "South", "North"],
            "correct": 0,
            "explanation": "Right 90° from North faces East.",
        },
        key_takeaways=[
            "Right = +1 mod 4",
            "Left = -1 mod 4",
            "Track each turn",
        ],
        next_steps="Learn blood relations.",
    ),
    _lesson(
        lesson_id="rea-l01-04",
        theory=(
            "Blood relations: decode family tree relationships. 'A is father of B' → A is parent of B. "
            "Trace parent-child links through generations."
        ),
        analogy=(
            "Family tree is like a genealogy chart — trace parent-child links.",
        ),
        sections=[
            {
                "heading": "Blood relation",
                "body": "A is father of B, B is father of C → A is grandfather of C.",
            },
        ],
        code_example=_code(
            'relation = "grandfather"\nprint(relation)'
        ),
        common_mistakes=[
            {"mistake": "Confusing maternal/paternal", "fix": "Trace gender and generation carefully."},
        ],
        exercise={
            "description": "A is father of B, B is father of C → A is?",
            "starter_code": '# TODO relation = "grandfather"\n# TODO print(relation)',
            "hints": "A is B's father, B is C's father → A is C's grandfather",
            "expected_output": "grandfather",
        },
        quiz={
            "question": "A is father of B, B is father of C → A is?",
            "options": ["Grandfather", "Father", "Uncle", "Brother"],
            "correct": 0,
            "explanation": "Father's father = grandfather.",
        },
        key_takeaways=[
            "Trace parent-child links",
            "Gender matters",
            "Relation chain",
        ],
        next_steps="Learn ranking.",
    ),
    _lesson(
        lesson_id="rea-l01-05",
        theory=(
            "Ranking: position from top = total - position from bottom + 1. "
            "Ranking from bottom = total - position from top + 1."
        ),
        analogy=(
            "Ranking is like counting from both ends of a line.",
        ),
        sections=[
            {
                "heading": "Ranking formula",
                "body": "Position from top = total - position from bottom + 1",
            },
        ],
        code_example=_code(
            'total = 10\nfrom_bottom = 3\nfrom_top = total - from_bottom + 1\nprint(from_top)  # 8'
        ),
        common_mistakes=[
            {"mistake": "Forgetting +1", "fix": "Add 1 because both ends count the person."},
        ],
        exercise={
            "description": "Total 10, from bottom 3. Position from top?",
            "starter_code": 'total = 10\nfrom_bottom = 3\n# TODO from_top = total - from_bottom + 1\n# TODO print(from_top)',
            "hints": "from_top = 10 - 3 + 1 = 8\nprint(from_top)",
            "expected_output": "8",
        },
        quiz={
            "question": "Position from top =?",
            "options": ["total - from_bottom + 1", "total - from_bottom", "from_bottom - 1", "none"],
            "correct": 0,
            "explanation": "Add 1 because both ends count the person.",
        },
        key_takeaways=[
            "total - pos + 1",
            "Both ends count",
            "Ranking rule",
        ],
        next_steps="Learn syllogism.",
    ),
    _lesson(
        lesson_id="rea-l01-06",
        theory=(
            "Syllogism: two premises → conclusion. All A are B, all B are C → All A are C. "
            "Transitive property of inclusion."
        ),
        analogy=(
            "Syllogism is like logical chaining — if A is inside B and B is inside C, then A is inside C.",
        ),
        sections=[
            {
                "heading": "Syllogism",
                "body": "All men are mortal. Socrates is a man. → Socrates is mortal.",
            },
        ],
        code_example=_code(
            'conclusion = "Socrates is mortal"\nprint(conclusion)'
        ),
        common_mistakes=[
            {"mistake": "Invalid conclusion", "fix": "Ensure terms distribute properly."},
        ],
        exercise={
            "description": "All A are B, all B are C → A is?",
            "starter_code": '# TODO conclusion = "All A are C"\n# TODO print(conclusion)',
            "hints": "A⊆B and B⊆C → A⊆C\nconclusion = \"All A are C\"",
            "expected_output": "All A are C",
        },
        quiz={
            "question": "All A are B, all B are C →?",
            "options": ["All A are C", "All C are A", "Some A are C", "none"],
            "correct": 0,
            "explanation": "Transitive property: A⊆B⊆C → A⊆C.",
        },
        key_takeaways=[
            "Transitive property",
            "Valid syllogism",
            "Syllogism rule",
        ],
        next_steps="Learn constraints.",
    ),
    _lesson(
        lesson_id="rea-l01-07",
        theory=(
            "Constraints: satisfy all conditions simultaneously. Use elimination to find valid arrangement.",
        ),
        analogy=(
            "Constraints are like puzzle rules — all must be true at once.",
        ),
        sections=[
            {
                "heading": "Constraints",
                "body": "A sits next to B, C not at end → find valid seat positions.",
            },
        ],
        code_example=_code(
            'valid = (A_next_to_B) and (C_not_at_end)\nprint(valid)  # True/False'
        ),
        common_mistakes=[
            {"mistake": "Missing a constraint", "fix": "Check every condition simultaneously."},
        ],
        exercise={
            "description": "A next to B AND C not at end → valid?",
            "starter_code": 'A_next_to_B = True\nC_not_at_end = True\n# TODO valid = A_next_to_B and C_not_at_end\n# TODO print(valid)',
            "hints": "valid = True and True = True\nprint(valid)",
            "expected_output": "True",
        },
        quiz={
            "question": "Constraints satisfied?",
            "options": ["All conditions true", "Any condition true", "One condition true", "none"],
            "correct": 0,
            "explanation": "All constraints must hold simultaneously.",
        },
        key_takeaways=[
            "All conditions true",
            "Elimination method",
            "Constraint rule",
        ],
        next_steps="Learn coding-decoding.",
    ),
    _lesson(
        lesson_id="rea-l01-08",
        theory=(
            "Coding-decoding: transform word by rule (shift letters, reverse, substitute). "
            "Apply same rule consistently.",
        ),
        analogy=(
            "Coding is like a secret message — apply rule consistently.",
        ),
        sections=[
            {
                "heading": "Coding-decoding",
                "body": "CAT → shift +1 → DBU. C→D, A→B, T→U.",
            },
        ],
        code_example=_code(
            'c = "C"\nprint(chr(ord(c) + 1))  # D'
        ),
        common_mistakes=[
            {"mistake": "Inconsistent shift", "fix": "Apply same rule to all letters."},
        ],
        exercise={
            "description": "CAT → shift +1 → ?",
            "starter_code": 'c = "C"\n# TODO print(chr(ord(c) + 1))',
            "hints": "C→D, A→B, T→U → DBU",
            "expected_output": "D",
        },
        quiz={
            "question": "CAT shift +1 =?",
            "options": ["DBU", "CBU", "CAT", "none"],
            "correct": 0,
            "explanation": "C→D, A→B, T→U → DBU.",
        },
        key_takeaways=[
            "Consistent rule",
            "Shift each letter",
            "Coding rule",
        ],
        next_steps="Learn pseudocode.",
    ),
    _lesson(
        lesson_id="rea-l01-09",
        theory=(
            "Pseudocode: language-independent algorithm description. Use IF-THEN-ELSE, WHILE, FOR.",
        ),
        analogy=(
            "Pseudocode is like a blueprint — language-neutral logic.",
        ),
        sections=[
            {
                "heading": "Pseudocode",
                "body": "IF x > 0 THEN print 'positive' ELSE print 'non-positive'.",
            },
        ],
        code_example=_code(
            'x = 5\nif x > 0:\n    print("positive")\nelse:\n    print("non-positive")'
        ),
        common_mistakes=[
            {"mistake": "Mixing languages", "fix": "Keep pseudocode language-neutral."},
        ],
        exercise={
            "description": "Write pseudocode for finding max of two numbers.",
            "starter_code": 'IF a > b THEN max = a ELSE max = b',
            "hints": "IF a > b THEN max = a ELSE max = b",
            "expected_output": "IF a > b THEN max = a ELSE max = b",
        },
        quiz={
            "question": "Pseudocode is?",
            "options": ["Language-independent", "Actual code", "Comments only", "none"],
            "correct": 0,
            "explanation": "Pseudocode describes logic without syntax.",
        },
        key_takeaways=[
            "Language-independent",
            "IF-THEN-ELSE",
            "Pseudocode rule",
        ],
        next_steps="Learn flowcharts.",
    ),
    _lesson(
        lesson_id="rea-l01-10",
        theory=(
            "Flowcharts: visual algorithm representation using standard symbols "
            "(oval, rectangle, diamond)."
        ),
        analogy=(
            "Flowchart is like a map — symbols show process flow.",
        ),
        sections=[
            {
                "heading": "Flowcharts",
                "body": "Diamond = decision, Rectangle = process, Oval = start/end.",
            },
        ],
        code_example=_code(
            'symbol = "diamond=decision"\nprint(symbol)'
        ),
        common_mistakes=[
            {"mistake": "Wrong symbol meaning", "fix": "Diamond always = decision point."},
        ],
        exercise={
            "description": "Diamond symbol means?",
            "starter_code": 'symbol = "decision"\n# TODO print(symbol)',
            "hints": "symbol = \"decision\"\nprint(symbol)",
            "expected_output": "decision",
        },
        quiz={
            "question": "Flowchart diamond =?",
            "options": ["Decision", "Process", "Start/end", "Input/output"],
            "correct": 0,
            "explanation": "Diamond represents decision/branching.",
        },
        key_takeaways=[
            "Diamond = decision",
            "Rectangle = process",
            "Flowchart rule",
        ],
        next_steps="Reasoning batch complete.",
    ),
]))