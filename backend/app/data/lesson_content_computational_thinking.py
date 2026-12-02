"""Hand-crafted lesson content for Computational Thinking.

Computational thinking: abstraction, decomposition, pattern recognition,
algorithms, debugging, logic, evaluation. Lesson ID format: ct-l{level:02d}-{lesson:02d}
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


HAND_CRAFTED_CT_LESSONS: dict[str, dict[str, Any]] = {}

HAND_CRAFTED_CT_LESSONS.update(dict([

    # =========================================================================
    # ABSTRACTION
    # =========================================================================
    _lesson(
        lesson_id="ct-l01-01",
        theory=(
            "Abstraction means focusing on essential details and ignoring irrelevant ones. "
            "It lets you model a problem at the right level of detail."
        ),
        analogy=(
            "A subway map abstracts geography — it shows stations and lines, not streets and buildings."
        ),
        sections=[
            {
                "heading": "Abstraction example",
                "body": "A car driver abstracts the engine: pedals and steering wheel, not pistons and spark plugs."
            },
        ],
        code_example=_code(
            'class Car:\n'
            '    def drive(self):\n'
            '        print("moving")\n'
            '# Driver uses drive(), not engine internals'
        ),
        common_mistakes=[
            {"mistake": "Including every detail", "fix": "Keep only what matters for the task."},
        ],
        exercise={
            "description": "List 3 essential details and 2 irrelevant details for modeling a bank account.",
            "starter_code": "# Essential: balance, owner\n# Irrelevant: color, seat count",
            "hints": "Focus on what a bank account does: hold money, identify owner.",
            "expected_output": "(written list)",
        },
        quiz={
            "question": "Abstraction means?",
            "options": ["essential details only", "all details", "no details", "random details"],
            "correct": 0,
            "explanation": "Abstraction keeps essential details, hides the rest.",
        },
        key_takeaways=[
            "Focus on essentials",
            "Ignore irrelevant detail",
            "Model at the right level",
        ],
        next_steps="Learn decomposition.",
    ),
    _lesson(
        lesson_id="ct-l01-02",
        theory=(
            "Abstraction in programming uses functions, classes, and interfaces to hide implementation. "
            "Users interact through a clean interface."
        ),
        analogy=(
            "A remote control abstracts the TV: buttons change channels, you don't see the circuit board."
        ),
        sections=[
            {
                "heading": "Function abstraction",
                "body": "def compute_area(shape): hides how area is computed; caller just calls it."
            },
        ],
        code_example=_code(
            'def compute_area(shape):\n'
            '    # complex logic hidden\n'
            '    return result\n'
            '\n'
            '# caller:\n'
            'a = compute_area(my_shape)'
        ),
        common_mistakes=[
            {"mistake": "Leaking internals in interface", "fix": "Expose only what callers need."},
        ],
        exercise={
            "description": "Write a function send_email(to, subject, body) that hides sending details.",
            "starter_code": "def send_email(to, subject, body):\n    # TODO hide SMTP details\n    pass",
            "hints": "Function signature is the interface; body hides implementation.",
            "expected_output": "(function defined)",
        },
        quiz={
            "question": "Function abstraction hides?",
            "options": ["implementation", "name", "arguments", "return value"],
            "correct": 0,
            "explanation": "Callers see name/args/return, not how it works inside.",
        },
        key_takeaways=[
            "Functions/classes are abstractions",
            "Clean interface, hidden internals",
            "Change implementation freely",
        ],
        next_steps="Continue decomposition.",
    ),
    # =========================================================================
    # DECOMPOSITION
    # =========================================================================
    _lesson(
        lesson_id="ct-l02-01",
        theory=(
            "Decomposition breaks a complex problem into smaller, manageable sub-problems. "
            "Solve each sub-problem, then combine solutions."
        ),
        analogy=(
            "Decomposition is like cooking a meal: prep ingredients, cook each dish, then plate together."
        ),
        sections=[
            {
                "heading": "Decompose a task",
                "body": "Build a website: design, HTML, CSS, JavaScript, test, deploy — each a sub-problem."
            },
        ],
        code_example=_code(
            'def build_website():\n'
            '    design()\n'
            '    write_html()\n'
            '    write_css()\n'
            '    write_js()\n'
            '    test_and_deploy()'
        ),
        common_mistakes=[
            {"mistake": "Sub-problems still too big", "fix": "Break down until each piece is simple."},
        ],
        exercise={
            "description": "Decompose 'plan a party' into 5 sub-tasks.",
            "starter_code": "# 1. choose date\n# 2. invite guests\n# ...",
            "hints": "Think: venue, food, invites, music, cleanup.",
            "expected_output": "(5 sub-tasks listed)",
        },
        quiz={
            "question": "Decomposition means?",
            "options": ["break into sub-problems", "ignore problem", "copy solution", "guess"],
            "correct": 0,
            "explanation": "Break a big problem into smaller ones.",
        },
        key_takeaways=[
            "Break big problems into small ones",
            "Solve each sub-problem",
            "Combine solutions",
        ],
        next_steps="Learn pattern recognition.",
    ),
    _lesson(
        lesson_id="ct-l02-02",
        theory=(
            "Recursive decomposition: break a problem into smaller versions of itself until reaching "
            "a trivial base case, then combine results.",
        ),
        analogy=(
            "Russian nesting dolls: open each doll until you reach the tiniest, then close them back up."
        ),
        sections=[
            {
                "heading": "Recursive decomposition",
                "body": "factorial(n) = n * factorial(n-1), base case factorial(1) = 1."
            },
        ],
        code_example=_code(
            'def factorial(n):\n'
            '    if n <= 1: return 1\n'
            '    return n * factorial(n - 1)'
        ),
        common_mistakes=[
            {"mistake": "Missing base case", "fix": "Always define a stopping condition."},
        ],
        exercise={
            "description": "Write factorial(5) recursively and show it equals 120.",
            "starter_code": "def factorial(n):\n    # TODO\n    pass",
            "hints": "Base: n<=1 return 1. Else: n * factorial(n-1).",
            "expected_output": "120",
        },
        quiz={
            "question": "Recursive decomposition needs?",
            "options": ["base case", "loop only", "random guess", "no end"],
            "correct": 0,
            "explanation": "A base case stops the recursion.",
        },
        key_takeaways=[
            "Reduce to smaller version of itself",
            "Base case stops recursion",
            "Combine results",
        ],
        next_steps="Learn pattern recognition.",
    ),
    # =========================================================================
    # PATTERN RECOGNITION
    # =========================================================================
    _lesson(
        lesson_id="ct-l03-01",
        theory=(
            "Pattern recognition finds similarities among problems or data. Reusing known solutions "
            "saves time and avoids reinventing."
        ),
        analogy=(
            "Recognizing a song's melody lets you predict the next note — you've heard the pattern before."
        ),
        sections=[
            {
                "heading": "Pattern example",
                "body": "Sorting numbers, sorting strings, sorting dates — all use the same compare-and-swap pattern."
            },
        ],
        code_example=_code(
            'def sort_items(items, compare):\n'
            '    # same compare-and-swap pattern for any type\n'
            '    pass'
        ),
        common_mistakes=[
            {"mistake": "Treating every problem as new", "fix": "Look for familiar structure."},
        ],
        exercise={
            "description": "Name 3 real-world problems that share the 'search' pattern.",
            "starter_code": "# finding a contact, finding a book, finding a file",
            "hints": "Search = look for a target in a collection.",
            "expected_output": "(3 examples listed)",
        },
        quiz={
            "question": "Pattern recognition is?",
            "options": ["finding similarities", "ignoring similarities", "random guessing", "copying"],
            "correct": 0,
            "explanation": "Spot similarities to reuse known solutions.",
        },
        key_takeaways=[
            "Spot similarities across problems",
            "Reuse known solutions",
            "Don't reinvent the wheel",
        ],
        next_steps="Learn algorithms.",
    ),
    # =========================================================================
    # ALGORITHMS
    # =========================================================================
    _lesson(
        lesson_id="ct-l04-01",
        theory=(
            "An algorithm is a step-by-step procedure to solve a problem. It must be unambiguous, "
            "effective, and terminate."
        ),
        analogy=(
            "A recipe is an algorithm: steps, ingredients, and a finished dish."
        ),
        sections=[
            {
                "heading": "Algorithm properties",
                "body": "Input, output, definiteness, finiteness, effectiveness."
            },
        ],
        code_example=_code(
            'def find_max(items):\n'
            '    best = items[0]\n'
            '    for x in items:\n'
            '        if x > best: best = x\n'
            '    return best'
        ),
        common_mistakes=[
            {"mistake": "Ambiguous steps", "fix": "Make each step precise and executable."},
        ],
        exercise={
            "description": "Write steps to find the smallest number in a list.",
            "starter_code": "# best = first item\n# for each item: if item < best: best = item\n# return best",
            "hints": "Mirror the find_max algorithm but use < instead of >.",
            "expected_output": "(steps written)",
        },
        quiz={
            "question": "An algorithm must?",
            "options": ["terminate", "run forever", "be vague", "use magic"],
            "correct": 0,
            "explanation": "Algorithms must finish in finite time.",
        },
        key_takeaways=[
            "Step-by-step procedure",
            "Unambiguous and effective",
            "Terminates",
        ],
        next_steps="Learn efficiency.",
    ),
    _lesson(
        lesson_id="ct-l04-02",
        theory=(
            "Efficiency measures how an algorithm's cost grows with input size. "
            "Focus on growth rate, not exact seconds."
        ),
        analogy=(
            "Walking 1 mile vs 100 miles: time grows with distance, not your shoe size."
        ),
        sections=[
            {
                "heading": "Growth example",
                "body": "Checking every item (linear) grows with n; checking half (binary) grows with log n."
            },
        ],
        code_example=_code(
            'def linear_search(items, target):\n'
            '    for x in items:  # grows with n\n'
            '        if x == target: return True\n'
            '    return False'
        ),
        common_mistakes=[
            {"mistake": "Optimizing tiny inputs", "fix": "Care about large-input growth."},
        ],
        exercise={
            "description": "Which grows faster: checking every item (n) or halving each time (log n)?",
            "starter_code": "# answer: halving each time grows slower",
            "hints": "Logarithmic growth is much slower than linear.",
            "expected_output": "log n grows slower",
        },
        quiz={
            "question": "Efficiency cares about?",
            "options": ["growth with input size", "exact seconds", "computer brand", "luck"],
            "correct": 0,
            "explanation": "We measure how cost grows as input grows.",
        },
        key_takeaways=[
            "Growth rate matters most",
            "Large inputs dominate",
            "Compare algorithms by growth",
        ],
        next_steps="Learn debugging.",
    ),
    # =========================================================================
    # DEBUGGING
    # =========================================================================
    _lesson(
        lesson_id="ct-l05-01",
        theory=(
            "Debugging finds and fixes errors. Steps: reproduce, isolate, identify cause, fix, verify.",
        ),
        analogy=(
            "Debugging is detective work: gather evidence, find the culprit, fix it."
        ),
        sections=[
            {
                "heading": "Debug cycle",
                "body": "Reproduce → isolate → diagnose → fix → verify."
            },
        ],
        code_example=_code(
            '# print intermediate values\n'
            '# check assumptions\n'
            '# test after fix'
        ),
        common_mistakes=[
            {"mistake": "Changing code randomly", "fix": "Make one change at a time and test."},
        ],
        exercise={
            "description": "Describe how you'd debug a program that gives wrong totals.",
            "starter_code": "# 1. reproduce with known input\n# 2. print running total\n# ...",
            "hints": "Reproduce reliably, then narrow down where total goes wrong.",
            "expected_output": "(debug steps written)",
        },
        quiz={
            "question": "First debugging step?",
            "options": ["reproduce the bug", "rewrite everything", "ignore it", "guess"],
            "correct": 0,
            "explanation": "You must reliably reproduce before you can fix.",
        },
        key_takeaways=[
            "Reproduce reliably",
            "Change one thing at a time",
            "Verify the fix",
        ],
        next_steps="Learn testing.",
    ),
    # =========================================================================
    # TESTING
    # =========================================================================
    _lesson(
        lesson_id="ct-l06-01",
        theory=(
            "Testing checks that a program behaves correctly. Use normal cases, edge cases, and invalid input.",
        ),
        analogy=(
            "Testing a bridge: drive normal cars, heavy trucks, and check wind resistance."
        ),
        sections=[
            {
                "heading": "Test cases",
                "body": "normal input, edge cases (empty, single item), invalid input (negative where positive expected)."
            },
        ],
        code_example=_code(
            'assert add(2, 3) == 5\n'
            'assert add(0, 0) == 0      # edge\n'
            'try: add(-1, -2)         # invalid domain\n'
        ),
        common_mistakes=[
            {"mistake": "Testing only happy path", "fix": "Always test edge and invalid cases."},
        ],
        exercise={
            "description": "List 3 test cases for a function that computes average of a list.",
            "starter_code": "# [1,2,3] -> 2\n# [] -> ?\n# [5] -> 5",
            "hints": "Normal, empty, single-element.",
            "expected_output": "(3 cases listed)",
        },
        quiz={
            "question": "Edge cases are?",
            "options": ["boundary inputs", "only normal inputs", "invalid code", "comments"],
            "correct": 0,
            "explanation": "Edge cases are boundaries like empty or single-item input.",
        },
        key_takeaways=[
            "Test normal, edge, invalid",
            "Empty and single-item are common edges",
            "Automate with assertions",
        ],
        next_steps="Learn evaluation.",
    ),
    # =========================================================================
    # EVALUATION
    # =========================================================================
    _lesson(
        lesson_id="ct-l07-01",
        theory=(
            "Evaluation judges whether a solution actually solves the problem and meets requirements.",
        ),
        analogy=(
            "Evaluating a cake: does it taste good? Is it cooked through? Did we use right ingredients?"
        ),
        sections=[
            {
                "heading": "Evaluation criteria",
                "body": "Correctness, efficiency, readability, maintainability, meets requirements."
            },
        ],
        code_example=_code(
            '# does solve() produce right answer?\n'
            '# is it fast enough?\n'
            '# is it readable?'
        ),
        common_mistakes=[
            {"mistake": "Only checking correctness", "fix": "Also check efficiency and readability."},
        ],
        exercise={
            "description": "List 3 criteria to evaluate a sorting program.",
            "starter_code": "# correct output, fast enough, readable code",
            "hints": "Correctness, speed, clarity.",
            "expected_output": "(3 criteria listed)",
        },
        quiz={
            "question": "Evaluation checks?",
            "options": ["requirements met", "only speed", "only looks", "nothing"],
            "correct": 0,
            "explanation": "Check whether the solution meets all requirements.",
        },
        key_takeaways=[
            "Correctness + efficiency + readability",
            "Meets requirements",
            "Holistic judgment",
        ],
        next_steps="Learn mental models.",
    ),
    # =========================================================================
    # MENTAL MODELS
    # =========================================================================
    _lesson(
        lesson_id="ct-l07-02",
        theory=(
            "A mental model is how you understand a system works. Good models help predict behavior.",
        ),
        analogy=(
            "A mental model of a car: press gas → go; press brake → stop."
        ),
        sections=[
            {
                "heading": "Model example",
                "body": "Variable = labeled box holding a value. Assignment = put value in box."
            },
        ],
        code_example=_code(
            'x = 5        # box labeled x holds 5\n'
            'x = x + 1    # box x now holds 6'
        ),
        common_mistakes=[
            {"mistake": "Wrong mental model", "fix": "Test your model with small examples."},
        ],
        exercise={
            "description": "Draw the mental model for x=3; y=x; x=7; what is y?",
            "starter_code": "# x box=3, y box=3 (copy), x box=7, y still 3",
            "hints": "Assignment copies the value into a new box.",
            "expected_output": "y is 3",
        },
        quiz={
            "question": "A mental model is?",
            "options": ["how you understand a system", "a physical model", "a computer", "nothing"],
            "correct": 0,
            "explanation": "Your internal understanding of how something works.",
        },
        key_takeaways=[
            "Models predict behavior",
            "Test models with examples",
            "Update wrong models",
        ],
        next_steps="Learn logical thinking.",
    ),
    # =========================================================================
    # LOGICAL THINKING
    # =========================================================================
    _lesson(
        lesson_id="ct-l08-01",
        theory=(
            "Logical thinking uses AND, OR, NOT to combine conditions. Truth tables show all outcomes.",
        ),
        analogy=(
            "Logic is like switches: AND needs both, OR needs either, NOT flips."
        ),
        sections=[
            {
                "heading": "Boolean logic",
                "body": "True AND False = False; True OR False = True; NOT True = False."
            },
        ],
        code_example=_code(
            'if has_ticket and not banned:\n    print("board")'
        ),
        common_mistakes=[
            {"mistake": "Confusing AND and OR", "fix": "Write truth tables to check."},
        ],
        exercise={
            "description": "Evaluate: True and (False or True).",
            "starter_code": "# False or True = True\n# True and True = True",
            "hints": "Evaluate inner parentheses first.",
            "expected_output": "True",
        },
        quiz={
            "question": "NOT True is?",
            "options": ["False", "True", "None", "0"],
            "correct": 0,
            "explanation": "NOT flips the value.",
        },
        key_takeaways=[
            "AND/OR/NOT combine conditions",
            "Truth tables show all outcomes",
            "Evaluate inner first",
        ],
        next_steps="Learn algorithmic thinking.",
    ),
    # =========================================================================
    # ALGORITHMIC THINKING
    # =========================================================================
    _lesson(
        lesson_id="ct-l08-02",
        theory=(
            "Algorithmic thinking designs step-by-step solutions. Input → process → output.",
        ),
        analogy=(
            "An algorithm is like assembly instructions: follow steps, get result."
        ),
        sections=[
            {
                "heading": "Algorithm structure",
                "body": "Input data → sequence of operations → output result."
            },
        ],
        code_example=_code(
            'def celsius_to_fahrenheit(c):\n'
            '    return c * 9/5 + 32   # input c → process → output f'
        ),
        common_mistakes=[
            {"mistake": "Skipping steps", "fix": "List every operation explicitly."},
        ],
        exercise={
            "description": "Write an algorithm to convert Fahrenheit to Celsius.",
            "starter_code": "# c = (f - 32) * 5/9\n# return c",
            "hints": "Inverse of Celsius to Fahrenheit.",
            "expected_output": "(algorithm written)",
        },
        quiz={
            "question": "Algorithm has?",
            "options": ["input, process, output", "only output", "only input", "nothing"],
            "correct": 0,
            "explanation": "Algorithms take input, process, produce output.",
        },
        key_takeaways=[
            "Input → process → output",
            "Explicit steps",
            "Reusable procedure",
        ],
        next_steps="Learn abstraction decomposition recap.",
    ),
    # =========================================================================
    # EVALUATION & DEBUGGING PRACTICE
    # =========================================================================
    _lesson(
        lesson_id="ct-l09-01",
        theory=(
            "Trace code by hand: track variable values line by line to find where behavior diverges.",
        ),
        analogy=(
            "Tracing is like following a recipe step by step, checking each result."
        ),
        sections=[
            {
                "heading": "Trace example",
                "body": "x=2; x=x*3; x=x-1 → x starts 2, becomes 6, becomes 5."
            },
        ],
        code_example=_code(
            'x = 2\nx = x * 3   # x is 6\nx = x - 1   # x is 5'
        ),
        common_mistakes=[
            {"mistake": "Skipping lines", "fix": "Trace every line in order."},
        ],
        exercise={
            "description": "Trace: a=4; b=a+2; a=b-1; what are a and b?",
            "starter_code": "# a=4, b=6, a=5",
            "hints": "Track each variable after each line.",
            "expected_output": "a=5, b=6",
        },
        quiz={
            "question": "Tracing means?",
            "options": ["track variables line by line", "skip code", "guess output", "delete code"],
            "correct": 0,
            "explanation": "Follow execution and record variable values.",
        },
        key_takeaways=[
            "Track every line",
            "Record variable values",
            "Find divergence point",
        ],
        next_steps="Learn divide and conquer.",
    ),
    # =========================================================================
    # DIVIDE AND CONQUER
    # =========================================================================
    _lesson(
        lesson_id="ct-l09-02",
        theory=(
            "Divide and conquer: split problem into sub-problems, solve each, combine. "
            "E.g., binary search halves the search space each step."
        ),
        analogy=(
            "Finding a name in a phone book: open to middle, decide which half, repeat."
        ),
        sections=[
            {
                "heading": "Binary search",
                "body": "Compare middle, discard half, repeat on remaining half."
            },
        ],
        code_example=_code(
            'def binary_search(items, target):\n'
            '    lo, hi = 0, len(items)-1\n'
            '    while lo <= hi:\n'
            '        mid = (lo+hi)//2\n'
            '        if items[mid] == target: return mid\n'
            '        elif items[mid] < target: lo = mid+1\n'
            '        else: hi = mid-1\n'
            '    return -1'
        ),
        common_mistakes=[
            {"mistake": "Off-by-one indices", "fix": "Carefully manage lo/hi bounds."},
        ],
        exercise={
            "description": "Trace binary search for target 7 in [1,3,5,7,9].",
            "starter_code": "# mid index 2 value 5, 7>5 so lo=3\n# mid index 3 value 7, found",
            "hints": "Halve the range each step.",
            "expected_output": "index 3",
        },
        quiz={
            "question": "Binary search needs?",
            "options": ["sorted data", "unsorted data", "random data", "nothing"],
            "correct": 0,
            "explanation": "Data must be sorted to discard halves safely.",
        },
        key_takeaways=[
            "Split into halves",
            "Discard one half each step",
            "Data must be sorted",
        ],
        next_steps="Learn heuristics.",
    ),
    # =========================================================================
    # HEURISTICS
    # =========================================================================
    _lesson(
        lesson_id="ct-l10-01",
        theory=(
            "Heuristics are rules of thumb that give good-enough solutions quickly, not always optimal.",
        ),
        analogy=(
            "Choosing the shortest checkout line is a heuristic — usually fast, not guaranteed best."
        ),
        sections=[
            {
                "heading": "Heuristic example",
                "body": "Nearest-neighbor for routing: always go to the closest unvisited stop."
            },
        ],
        code_example=_code(
            'def nearest_neighbor(stops):\n'
            '    current = stops[0]\n'
            '    while stops:\n'
            '        next = closest(current, stops)\n'
            '        current = next'
        ),
        common_mistakes=[
            {"mistake": "Expecting optimal", "fix": "Heuristics give good, not perfect, answers."},
        ],
        exercise={
            "description": "Name a heuristic for picking a checkout line.",
            "starter_code": "# choose the line with fewest items",
            "hints": "Fewest items ≈ fastest.",
            "expected_output": "(heuristic described)",
        },
        quiz={
            "question": "Heuristics guarantee?",
            "options": ["good-enough, not optimal", "always optimal", "always wrong", "nothing"],
            "correct": 0,
            "explanation": "Heuristics trade optimality for speed.",
        },
        key_takeaways=[
            "Good-enough quickly",
            "Not always optimal",
            "Useful for hard problems",
        ],
        next_steps="Learn recursion vs iteration.",
    ),
    # =========================================================================
    # RECURSION VS ITERATION
    # =========================================================================
    _lesson(
        lesson_id="ct-l10-02",
        theory=(
            "Recursion solves via self-reference; iteration via loops. Choose based on clarity and cost.",
        ),
        analogy=(
            "Recursion = nested dolls; iteration = repeating a loop."
        ),
        sections=[
            {
                "heading": "Compare",
                "body": "Factorial: recursive = elegant but uses stack; iterative = loop, less memory."
            },
        ],
        code_example=_code(
            'def fact_rec(n): return 1 if n<=1 else n*fact_rec(n-1)\n'
            'def fact_it(n):\n    r=1\n    for i in range(2,n+1): r*=i\n    return r'
        ),
        common_mistakes=[
            {"mistake": "Recursion without base case", "fix": "Always stop at base case."},
        ],
        exercise={
            "description": "Write sum of 1..n both recursively and iteratively.",
            "starter_code": "# rec: n + sum(n-1) base n<=1\n# it: loop add to total",
            "hints": "Recursive reduces n each call; iterative adds in loop.",
            "expected_output": "(both written)",
        },
        quiz={
            "question": "Recursion needs?",
            "options": ["base case", "infinite loop", "global var", "nothing"],
            "correct": 0,
            "explanation": "A base case ends the recursion.",
        },
        key_takeaways=[
            "Recursion = self-reference",
            "Iteration = loops",
            "Pick clarity/cost",
        ],
        next_steps="Computational thinking core complete.",
    ),
    # =========================================================================
    # FINAL PRACTICE
    # =========================================================================
    _lesson(
        lesson_id="ct-l11-01",
        theory=(
            "Apply all four pillars: decompose, abstract, recognize patterns, design algorithm. "
            "Then test, debug, evaluate.",
        ),
        analogy=(
            "Solving any problem: break it down, model essentials, reuse patterns, step-by-step solve."
        ),
        sections=[
            {
                "heading": "Full cycle",
                "body": "Decompose → Abstract → Pattern-match → Algorithm → Test → Debug → Evaluate."
            },
        ],
        code_example=_code(
            '# full problem-solving cycle in code',
        ),
        common_mistakes=[
            {"mistake": "Skipping evaluation", "fix": "Always verify the solution works."},
        ],
        exercise={
            "description": "Apply all pillars to: 'find the most common word in a text'.",
            "starter_code": "# decompose: read, split, count, find max\n# abstract: word→count map\n# ...",
            "hints": "Use all four pillars in order.",
            "expected_output": "(cycle applied)",
        },
        quiz={
            "question": "Computational thinking pillars?",
            "options": ["decomposition, abstraction, patterns, algorithms", "only coding", "only math", "nothing"],
            "correct": 0,
            "explanation": "The four pillars: decomposition, abstraction, pattern recognition, algorithms.",
        },
        key_takeaways=[
            "Apply all four pillars",
            "Test, debug, evaluate",
            "Solve systematically",
        ],
        next_steps="Computational thinking complete.",
    ),
    _lesson(
        lesson_id="ct-l01-03",
        theory=(
            "Abstract data types (ADTs) define behavior without implementation. "
            "A stack ADT specifies push/pop, not how it's stored."
        ),
        analogy=(
            "An ADT is like a vending machine interface: press button, get item, no internals."
        ),
        sections=[
            {
                "heading": "Stack ADT",
                "body": "Operations: push, pop, peek, isEmpty. Implementation: array or linked list."
            },
        ],
        code_example=_code(
            'class StackADT:\n'
            '    def push(self, item): pass\n'
            '    def pop(self): pass\n'
            '    def peek(self): pass\n'
            '    def is_empty(self): pass'
        ),
        common_mistakes=[
            {"mistake": "Exposing internal storage", "fix": "Hide the array/list; expose only ADT ops."},
        ],
        exercise={
            "description": "List ADT operations for a queue.",
            "starter_code": "# enqueue, dequeue, front, is_empty",
            "hints": "Queue = FIFO: enqueue at back, dequeue from front.",
            "expected_output": "(4 operations listed)",
        },
        quiz={
            "question": "ADT specifies?",
            "options": ["behavior not implementation", "implementation only", "nothing", "random"],
            "correct": 0,
            "explanation": "ADT = what operations do, not how.",
        },
        key_takeaways=[
            "ADT = behavior not implementation",
            "Multiple implementations possible",
            "Hide internals",
        ],
        next_steps="Continue decomposition.",
    ),
    _lesson(
        lesson_id="ct-l01-04",
        theory=(
            "Abstraction layers stack: hardware → OS → language → application. "
            "Each layer hides the one below."
        ),
        analogy=(
            "Layers like a cake: each layer sits on the one below, hiding complexity."
        ),
        sections=[
            {
                "heading": "Layers",
                "body": "Python program → Python interpreter → OS → hardware."
            },
        ],
        code_example=_code(
            '# Python code → interpreter → OS syscalls → hardware instructions'
        ),
        common_mistakes=[
            {"mistake": "Assuming one layer", "fix": "Recognize multiple abstraction layers."},
        ],
        exercise={
            "description": "Name 4 layers from your code to hardware.",
            "starter_code": "# your code → language → OS → hardware",
            "hints": "Each layer hides the one below it.",
            "expected_output": "(4 layers listed)",
        },
        quiz={
            "question": "Abstraction layers?",
            "options": ["stack of hiding layers", "one flat layer", "random", "none"],
            "correct": 0,
            "explanation": "Each layer abstracts the one below.",
        },
        key_takeaways=[
            "Layers hide complexity",
            "Multiple levels exist",
            "Each builds on below",
        ],
        next_steps="Deepen decomposition.",
    ),
    _lesson(
        lesson_id="ct-l02-03",
        theory=(
            "Functional decomposition: split a program into functions, each with one responsibility."
        ),
        analogy=(
            "A factory: each station does one task, then passes to next station."
        ),
        sections=[
            {
                "heading": "Responsibilities",
                "body": "read_input(), validate(), compute(), display() — each one job."
            },
        ],
        code_example=_code(
            'def main():\n'
            '    data = read_input()\n'
            '    if not validate(data): return\n'
            '    result = compute(data)\n'
            '    display(result)'
        ),
        common_mistakes=[
            {"mistake": "One giant function", "fix": "Split into single-responsibility functions."},
        ],
        exercise={
            "description": "Decompose 'make a sandwich' into 4 functions.",
            "starter_code": "# get_bread(), add_filling(), close(), serve()",
            "hints": "Each function = one step.",
            "expected_output": "(4 functions listed)",
        },
        quiz={
            "question": "Single responsibility means?",
            "options": ["one job per function", "do everything", "no functions", "random"],
            "correct": 0,
            "explanation": "Each function does one thing well.",
        },
        key_takeaways=[
            "One responsibility per function",
            "Compose small functions",
            "Easier to test",
        ],
        next_steps="Continue pattern recognition.",
    ),
    _lesson(
        lesson_id="ct-l02-04",
        theory=(
            "Data decomposition: split data into structures that match the problem. "
            "Choose the right structure for the operations needed."
        ),
        analogy=(
            "Data decomposition = choosing the right container for your belongings."
        ),
        sections=[
            {
                "heading": "Structure choice",
                "body": "Use a dict for lookups, a list for order, a set for uniqueness."
            },
        ],
        code_example=_code(
            'contacts = {}   # name → phone, fast lookup\n'
            'log = []        # ordered events\n'
            'unique = set()  # no duplicates'
        ),
        common_mistakes=[
            {"mistake": "Using wrong structure", "fix": "Match structure to operation."},
        ],
        exercise={
            "description": "Choose structure for: storing unique usernames.",
            "starter_code": "# answer: set",
            "hints": "Unique usernames → set.",
            "expected_output": "set",
        },
        quiz={
            "question": "Data decomposition means?",
            "options": ["choose right structure", "use one structure", "ignore data", "random"],
            "correct": 0,
            "explanation": "Pick the data structure that fits the operations.",
        },
        key_takeaways=[
            "Match structure to operations",
            "Right structure simplifies code",
            "dict/list/set have different strengths",
        ],
        next_steps="Continue decomposition.",
    ),
    _lesson(
        lesson_id="ct-l02-05",
        theory=(
            "Problem decomposition: identify sub-problems that are independent and can be solved separately."
        ),
        analogy=(
            "Moving house: pack boxes, rent truck, load, drive, unload — independent steps."
        ),
        sections=[
            {
                "heading": "Independent sub-problems",
                "body": "Read config, process data, write report — each independent step."
            },
        ],
        code_example=_code(
            'config = read_config()\n'
            'data = process_data(config)\n'
            'write_report(data)'
        ),
        common_mistakes=[
            {"mistake": "Coupling independent steps", "fix": "Keep sub-problems separate."},
        ],
        exercise={
            "description": "Decompose 'build a login page' into independent steps.",
            "starter_code": "# show form, validate input, check credentials, create session",
            "hints": "Each step can be tested separately.",
            "expected_output": "(steps listed)",
        },
        quiz={
            "question": "Independent sub-problems?",
            "options": ["can solve separately", "must solve together", "random", "none"],
            "correct": 0,
            "explanation": "Independent steps can be solved and tested separately.",
        },
        key_takeaways=[
            "Identify independent steps",
            "Solve and test separately",
            "Combine at the end",
        ],
        next_steps="Deepen pattern recognition.",
    ),
    _lesson(
        lesson_id="ct-l03-02",
        theory=(
            "Pattern recognition in data: find repeated values, sequences, or structures. "
            "Used in compression, mining, and prediction."
        ),
        analogy=(
            "Recognizing a repeated chorus in a song — you've heard that pattern before."
        ),
        sections=[
            {
                "heading": "Repeated values",
                "body": "[1, 2, 3, 1, 2, 3] — pattern [1,2,3] repeats."
            },
        ],
        code_example=_code(
            'from collections import Counter\n'
            'Counter([1, 2, 3, 1, 2, 3])  # {1: 2, 2: 2, 3: 2}'
        ),
        common_mistakes=[
            {"mistake": "Seeing patterns in noise", "fix": "Verify with data, not assumption."},
        ],
        exercise={
            "description": "Find the pattern in [5, 10, 15, 20, 25].",
            "starter_code": "# answer: multiples of 5, add 5 each time",
            "hints": "Each value increases by 5.",
            "expected_output": "add 5 each time",
        },
        quiz={
            "question": "Pattern recognition finds?",
            "options": ["repeated structure", "random noise", "only numbers", "nothing"],
            "correct": 0,
            "explanation": "Spot repeated structures or similarities.",
        },
        key_takeaways=[
            "Spot repeated structures",
            "Verify with data",
            "Reuse solutions",
        ],
        next_steps="Deepen algorithms.",
    ),
    _lesson(
        lesson_id="ct-l03-03",
        theory=(
            "Pattern libraries: collect solutions to common problems (design patterns, idioms). "
            "Reuse instead of reinventing."
        ),
        analogy=(
            "A cookbook: proven recipes you reuse instead of inventing each meal."
        ),
        sections=[
            {
                "heading": "Pattern library",
                "body": "Singleton, Factory, Observer — reusable software design patterns."
            },
        ],
        code_example=_code(
            '# apply known pattern instead of inventing',
        ),
        common_mistakes=[
            {"mistake": "Forcing a pattern where it doesn't fit", "fix": "Use patterns only when appropriate."},
        ],
        exercise={
            "description": "Name 2 design patterns you've heard of.",
            "starter_code": "# Singleton, Factory, Observer, Iterator...",
            "hints": "Common software design patterns.",
            "expected_output": "(2 patterns named)",
        },
        quiz={
            "question": "Pattern libraries contain?",
            "options": ["reusable solutions", "one-time hacks", "random code", "nothing"],
            "correct": 0,
            "explanation": "Libraries hold proven, reusable solutions.",
        },
        key_takeaways=[
            "Collect reusable solutions",
            "Apply when appropriate",
            "Don't reinvent",
        ],
        next_steps="Deepen algorithms.",
    ),
    _lesson(
        lesson_id="ct-l04-03",
        theory=(
            "Search algorithms: linear (check each) vs binary (halve sorted data). "
            "Choose based on data structure."
        ),
        analogy=(
            "Linear = read every page; binary = open to middle, discard half."
        ),
        sections=[
            {
                "heading": "Compare",
                "body": "Linear O(n) on any data; binary O(log n) on sorted data."
            },
        ],
        code_example=_code(
            'def linear_search(items, target):\n'
            '    for x in items:\n'
            '        if x == target: return True\n'
            '    return False'
        ),
        common_mistakes=[
            {"mistake": "Binary search on unsorted data", "fix": "Sort first, or use linear."},
        ],
        exercise={
            "description": "When to use binary search?",
            "starter_code": "# when data is sorted",
            "hints": "Binary search requires sorted data.",
            "expected_output": "when data is sorted",
        },
        quiz={
            "question": "Linear search works on?",
            "options": ["any data", "only sorted", "only numbers", "nothing"],
            "correct": 0,
            "explanation": "Linear search works on any data, sorted or not.",
        },
        key_takeaways=[
            "Linear = any data, O(n)",
            "Binary = sorted data, O(log n)",
            "Choose by data structure",
        ],
        next_steps="Continue sorting.",
    ),
    _lesson(
        lesson_id="ct-l04-04",
        theory=(
            "Sorting algorithms: bubble (simple, slow), merge (fast, stable), quick (fast, in-place)."
        ),
        analogy=(
            "Sorting cards: bubble = swap neighbors; merge = split and combine."
        ),
        sections=[
            {
                "heading": "Compare",
                "body": "Bubble O(n²), merge O(n log n), quick O(n log n) average."
            },
        ],
        code_example=_code(
            'sorted(items)  # Python uses Timsort, a hybrid'
        ),
        common_mistakes=[
            {"mistake": "Writing bubble for large data", "fix": "Use built-in sorted() for real code."},
        ],
        exercise={
            "description": "Name 2 sorting algorithms and their rough cost.",
            "starter_code": "# bubble O(n²), merge O(n log n)",
            "hints": "Common sorts: bubble, merge, quick.",
            "expected_output": "(2 sorts with costs)",
        },
        quiz={
            "question": "Bubble sort cost?",
            "options": ["O(n²)", "O(n log n)", "O(n)", "O(1)"],
            "correct": 0,
            "explanation": "Bubble sort is quadratic O(n²).",
        },
        key_takeaways=[
            "Bubble simple but slow",
            "Merge/quick faster",
            "Use built-in sorted()",
        ],
        next_steps="Continue debugging.",
    ),
    _lesson(
        lesson_id="ct-l05-02",
        theory=(
            "Debugging finds and fixes errors. Steps: reproduce, isolate, identify cause, fix, verify."
        ),
        analogy=(
            "Debugging is detective work: gather evidence, find the culprit, fix it."
        ),
        sections=[
            {
                "heading": "Debug cycle",
                "body": "Reproduce → isolate → diagnose → fix → verify."
            },
        ],
        code_example=_code(
            '# print intermediate values\n'
            '# check assumptions\n'
            '# test after fix'
        ),
        common_mistakes=[
            {"mistake": "Changing code randomly", "fix": "Make one change at a time and test."},
        ],
        exercise={
            "description": "Describe how you'd debug a program that gives wrong totals.",
            "starter_code": "# 1. reproduce with known input\n# 2. print running total\n# ...",
            "hints": "Reproduce reliably, then narrow down where total goes wrong.",
            "expected_output": "(debug steps written)",
        },
        quiz={
            "question": "First debugging step?",
            "options": ["reproduce the bug", "rewrite everything", "ignore it", "guess"],
            "correct": 0,
            "explanation": "You must reliably reproduce before you can fix.",
        },
        key_takeaways=[
            "Reproduce reliably",
            "Change one thing at a time",
            "Verify the fix",
        ],
        next_steps="Continue testing.",
    ),
    _lesson(
        lesson_id="ct-l06-02",
        theory=(
            "Testing checks that a program behaves correctly. Use normal cases, edge cases, and invalid input."
        ),
        analogy=(
            "Testing a bridge: drive normal cars, heavy trucks, and check wind resistance."
        ),
        sections=[
            {
                "heading": "Test cases",
                "body": "normal input, edge cases (empty, single item), invalid input (negative where positive expected)."
            },
        ],
        code_example=_code(
            'assert add(2, 3) == 5\n'
            'assert add(0, 0) == 0      # edge\n'
            'try: add(-1, -2)         # invalid domain\n'
        ),
        common_mistakes=[
            {"mistake": "Testing only happy path", "fix": "Always test edge and invalid cases."},
        ],
        exercise={
            "description": "List 3 test cases for a function that computes average of a list.",
            "starter_code": "# [1,2,3] -> 2\n# [] -> ?\n# [5] -> 5",
            "hints": "Normal, empty, single-element.",
            "expected_output": "(3 cases listed)",
        },
        quiz={
            "question": "Edge cases are?",
            "options": ["boundary inputs", "only normal inputs", "invalid code", "comments"],
            "correct": 0,
            "explanation": "Edge cases are boundaries like empty or single-item input.",
        },
        key_takeaways=[
            "Test normal, edge, invalid",
            "Empty and single-item are common edges",
            "Automate with assertions",
        ],
        next_steps="Continue evaluation.",
    ),
    _lesson(
        lesson_id="ct-l07-03",
        theory=(
            "Evaluation judges whether a solution actually solves the problem and meets requirements."
        ),
        analogy=(
            "Evaluating a cake: does it taste good? Is it cooked through? Did we use right ingredients?"
        ),
        sections=[
            {
                "heading": "Evaluation criteria",
                "body": "Correctness, efficiency, readability, maintainability, meets requirements."
            },
        ],
        code_example=_code(
            '# does solve() produce right answer?\n'
            '# is it fast enough?\n'
            '# is it readable?'
        ),
        common_mistakes=[
            {"mistake": "Only checking correctness", "fix": "Also check efficiency and readability."},
        ],
        exercise={
            "description": "List 3 criteria to evaluate a sorting program.",
            "starter_code": "# correct output, fast enough, readable code",
            "hints": "Correctness, speed, clarity.",
            "expected_output": "(3 criteria listed)",
        },
        quiz={
            "question": "Evaluation checks?",
            "options": ["requirements met", "only speed", "only looks", "nothing"],
            "correct": 0,
            "explanation": "Check whether the solution meets all requirements.",
        },
        key_takeaways=[
            "Correctness + efficiency + readability",
            "Meets requirements",
            "Holistic judgment",
        ],
        next_steps="Learn mental models.",
    ),
    _lesson(
        lesson_id="ct-l07-04",
        theory=(
            "A mental model is how you understand a system works. Good models help predict behavior."
        ),
        analogy=(
            "A mental model of a car: press gas → go; press brake → stop."
        ),
        sections=[
            {
                "heading": "Model example",
                "body": "Variable = labeled box holding a value. Assignment = put value in box."
            },
        ],
        code_example=_code(
            'x = 5        # box labeled x holds 5\n'
            'x = x + 1    # box x now holds 6'
        ),
        common_mistakes=[
            {"mistake": "Wrong mental model", "fix": "Test your model with small examples."},
        ],
        exercise={
            "description": "Draw the mental model for x=3; y=x; x=7; what is y?",
            "starter_code": "# x box=3, y box=3 (copy), x box=7, y still 3",
            "hints": "Assignment copies the value into a new box.",
            "expected_output": "y is 3",
        },
        quiz={
            "question": "A mental model is?",
            "options": ["how you understand a system", "a physical model", "a computer", "nothing"],
            "correct": 0,
            "explanation": "Your internal understanding of how something works.",
        },
        key_takeaways=[
            "Models predict behavior",
            "Test models with examples",
            "Update wrong models",
        ],
        next_steps="Continue logical thinking.",
    ),
    _lesson(
        lesson_id="ct-l08-02",
        theory=(
            "Logical thinking uses AND, OR, NOT to combine conditions. Truth tables show all outcomes."
        ),
        analogy=(
            "Logic is like switches: AND needs both, OR needs either, NOT flips."
        ),
        sections=[
            {
                "heading": "Boolean logic",
                "body": "True AND False = False; True OR False = True; NOT True = False."
            },
        ],
        code_example=_code(
            'if has_ticket and not banned:\n    print("board")'
        ),
        common_mistakes=[
            {"mistake": "Confusing AND and OR", "fix": "Write truth tables to check."},
        ],
        exercise={
            "description": "Evaluate: True and (False or True).",
            "starter_code": "# False or True = True\n# True and True = True",
            "hints": "Evaluate inner parentheses first.",
            "expected_output": "True",
        },
        quiz={
            "question": "NOT True is?",
            "options": ["False", "True", "None", "0"],
            "correct": 0,
            "explanation": "NOT flips the value.",
        },
        key_takeaways=[
            "AND/OR/NOT combine conditions",
            "Truth tables show all outcomes",
            "Evaluate inner first",
        ],
        next_steps="Continue algorithmic thinking.",
    ),
    _lesson(
        lesson_id="ct-l08-03",
        theory=(
            "Algorithmic thinking designs step-by-step solutions. Input → process → output."
        ),
        analogy=(
            "An algorithm is like assembly instructions: follow steps, get result."
        ),
        sections=[
            {
                "heading": "Algorithm structure",
                "body": "Input data → sequence of operations → output result."
            },
        ],
        code_example=_code(
            'def celsius_to_fahrenheit(c):\n'
            '    return c * 9/5 + 32   # input c → process → output f'
        ),
        common_mistakes=[
            {"mistake": "Skipping steps", "fix": "List every operation explicitly."},
        ],
        exercise={
            "description": "Write an algorithm to convert Fahrenheit to Celsius.",
            "starter_code": "# c = (f - 32) * 5/9\n# return c",
            "hints": "Inverse of Celsius to Fahrenheit.",
            "expected_output": "(algorithm written)",
        },
        quiz={
            "question": "Algorithm has?",
            "options": ["input, process, output", "only output", "only input", "nothing"],
            "correct": 0,
            "explanation": "Algorithms take input, process, produce output.",
        },
        key_takeaways=[
            "Input → process → output",
            "Explicit steps",
            "Reusable procedure",
        ],
        next_steps="Learn abstraction decomposition recap.",
    ),
    _lesson(
        lesson_id="ct-l09-01",
        theory=(
            "Trace code by hand: track variable values line by line to find where behavior diverges."
        ),
        analogy=(
            "Tracing is like following a recipe step by step, checking each result."
        ),
        sections=[
            {
                "heading": "Trace example",
                "body": "x=2; x=x*3; x=x-1 → x starts 2, becomes 6, becomes 5."
            },
        ],
        code_example=_code(
            'x = 2\nx = x * 3   # x is 6\nx = x - 1   # x is 5'
        ),
        common_mistakes=[
            {"mistake": "Skipping lines", "fix": "Trace every line in order."},
        ],
        exercise={
            "description": "Trace: a=4; b=a+2; a=b-1; what are a and b?",
            "starter_code": "# a=4, b=6, a=5",
            "hints": "Track each variable after each line.",
            "expected_output": "a=5, b=6",
        },
        quiz={
            "question": "Tracing means?",
            "options": ["track variables line by line", "skip code", "guess output", "delete code"],
            "correct": 0,
            "explanation": "Follow execution and record variable values.",
        },
        key_takeaways=[
            "Track every line",
            "Record variable values",
            "Find divergence point",
        ],
        next_steps="Learn divide and conquer.",
    ),
    _lesson(
        lesson_id="ct-l09-02",
        theory=(
            "Divide and conquer: split problem into sub-problems, solve each, combine. "
            "E.g., binary search halves the search space each step."
        ),
        analogy=(
            "Finding a name in a phone book: open to middle, decide which half, repeat."
        ),
        sections=[
            {
                "heading": "Binary search",
                "body": "Compare middle, discard half, repeat on remaining half."
            },
        ],
        code_example=_code(
            'def binary_search(items, target):\n'
            '    lo, hi = 0, len(items)-1\n'
            '    while lo <= hi:\n'
            '        mid = (lo+hi)//2\n'
            '        if items[mid] == target: return mid\n'
            '        elif items[mid] < target: lo = mid+1\n'
            '        else: hi = mid-1\n'
            '    return -1'
        ),
        common_mistakes=[
            {"mistake": "Off-by-one indices", "fix": "Carefully manage lo/hi bounds."},
        ],
        exercise={
            "description": "Trace binary search for target 7 in [1,3,5,7,9].",
            "starter_code": "# mid index 2 value 5, 7>5 so lo=3\n# mid index 3 value 7, found",
            "hints": "Halve the range each step.",
            "expected_output": "index 3",
        },
        quiz={
            "question": "Binary search needs?",
            "options": ["sorted data", "unsorted data", "random data", "nothing"],
            "correct": 0,
            "explanation": "Data must be sorted to discard halves safely.",
        },
        key_takeaways=[
            "Split into halves",
            "Discard one half each step",
            "Data must be sorted",
        ],
        next_steps="Learn heuristics.",
    ),
    _lesson(
        lesson_id="ct-l10-01",
        theory=(
            "Heuristics are rules of thumb that give good-enough solutions quickly, not always optimal."
        ),
        analogy=(
            "Choosing the shortest checkout line is a heuristic — usually fast, not guaranteed best."
        ),
        sections=[
            {
                "heading": "Heuristic example",
                "body": "Nearest-neighbor for routing: always go to the closest unvisited stop."
            },
        ],
        code_example=_code(
            'def nearest_neighbor(stops):\n'
            '    current = stops[0]\n'
            '    while stops:\n'
            '        next = closest(current, stops)\n'
            '        current = next'
        ),
        common_mistakes=[
            {"mistake": "Expecting optimal", "fix": "Heuristics give good, not perfect, answers."},
        ],
        exercise={
            "description": "Name a heuristic for picking a checkout line.",
            "starter_code": "# choose the line with fewest items",
            "hints": "Fewest items ≈ fastest.",
            "expected_output": "(heuristic described)",
        },
        quiz={
            "question": "Heuristics guarantee?",
            "options": ["good-enough, not optimal", "always optimal", "always wrong", "nothing"],
            "correct": 0,
            "explanation": "Heuristics trade optimality for speed.",
        },
        key_takeaways=[
            "Good-enough quickly",
            "Not always optimal",
            "Useful for hard problems",
        ],
        next_steps="Learn recursion vs iteration.",
    ),
    _lesson(
        lesson_id="ct-l10-02",
        theory=(
            "Recursion solves via self-reference; iteration via loops. Choose based on clarity and cost."
        ),
        analogy=(
            "Recursion = nested dolls; iteration = repeating a loop."
        ),
        sections=[
            {
                "heading": "Compare",
                "body": "Factorial: recursive = elegant but uses stack; iterative = loop, less memory."
            },
        ],
        code_example=_code(
            'def fact_rec(n): return 1 if n<=1 else n*fact_rec(n-1)\n'
            'def fact_it(n):\n    r=1\n    for i in range(2,n+1): r*=i\n    return r'
        ),
        common_mistakes=[
            {"mistake": "Recursion without base case", "fix": "Always stop at base case."},
        ],
        exercise={
            "description": "Write sum of 1..n both recursively and iteratively.",
            "starter_code": "# rec: n + sum(n-1) base n<=1\n# it: loop add to total",
            "hints": "Recursive reduces n each call; iterative adds in loop.",
            "expected_output": "(both written)",
        },
        quiz={
            "question": "Recursion needs?",
            "options": ["base case", "infinite loop", "global var", "nothing"],
            "correct": 0,
            "explanation": "A base case ends the recursion.",
        },
        key_takeaways=[
            "Recursion = self-reference",
            "Iteration = loops",
            "Pick clarity/cost",
        ],
        next_steps="Computational thinking core complete.",
    ),
    _lesson(
        lesson_id="ct-l11-01",
        theory=(
            "Apply all four pillars: decompose, abstract, recognize patterns, design algorithm. "
            "Then test, debug, evaluate."
        ),
        analogy=(
            "Solving any problem: break it down, model essentials, reuse patterns, step-by-step solve."
        ),
        sections=[
            {
                "heading": "Full cycle",
                "body": "Decompose → Abstract → Pattern-match → Algorithm → Test → Debug → Evaluate."
            },
        ],
        code_example=_code(
            '# full problem-solving cycle in code',
        ),
        common_mistakes=[
            {"mistake": "Skipping evaluation", "fix": "Always verify the solution works."},
        ],
        exercise={
            "description": "Apply all pillars to: 'find the most common word in a text'.",
            "starter_code": "# decompose: read, split, count, find max\n# abstract: word→count map\n# ...",
            "hints": "Use all four pillars in order.",
            "expected_output": "(cycle applied)",
        },
        quiz={
            "question": "Computational thinking pillars?",
            "options": ["decomposition, abstraction, patterns, algorithms", "only coding", "only math", "nothing"],
            "correct": 0,
            "explanation": "The four pillars: decomposition, abstraction, pattern recognition, algorithms.",
        },
        key_takeaways=[
            "Apply all four pillars",
            "Test, debug, evaluate",
            "Solve systematically",
        ],
        next_steps="Computational thinking complete.",
    ),
    _lesson(
        lesson_id="ct-l11-02",
        theory=(
            "Computational thinking in practice: write pseudocode first, then code, "
            "then test and refine. Pseudocode is language-independent."
        ),
        analogy=(
            "Pseudocode is like architectural blueprint before building the house."
        ),
        sections=[
            {
                "heading": "Pseudocode",
                "body": "GET input\nIF valid THEN PROCESS ELSE REPORT ERROR\nDISPLAY output"
            },
        ],
        code_example=_code(
            '# pseudocode → real code\n'
            'if valid:\n    result = process(data)\n    display(result)'
        ),
        common_mistakes=[
            {"mistake": "Skipping pseudocode", "fix": "Plan before coding."},
        ],
        exercise={
            "description": "Write pseudocode for 'find largest of 3 numbers'.",
            "starter_code": "# INPUT a,b,c\n# IF a>=b and a>=c: result=a ...",
            "hints": "Compare pairs, keep largest.",
            "expected_output": "(pseudocode written)",
        },
        quiz={
            "question": "Pseudocode is?",
            "options": ["language-independent plan", "actual code", "comments only", "nothing"],
            "correct": 0,
            "explanation": "Pseudocode plans logic without language syntax.",
        },
        key_takeaways=[
            "Pseudocode first, code second",
            "Language-independent planning",
            "Test and refine",
        ],
        next_steps="Computational thinking complete.",
    ),
    _lesson(
        lesson_id="ct-l11-03",
        theory=(
            "Capstone: apply all pillars to a real problem — build a grade analyzer. "
            "Decompose (read, compute, report), abstract (student→grade), "
            "pattern-match (counting loop), algorithm (average, min, max)."
        ),
        analogy=(
            "Capstone = final project using every tool you've learned."
        ),
        sections=[
            {
                "heading": "Grade analyzer",
                "body": "Read scores → compute average/min/max → report → test with edge cases."
            },
        ],
        code_example=_code(
            'scores = [85, 92, 78, 90]\n'
            'avg = sum(scores)/len(scores)\n'
            'print(f"avg={avg}, min={min(scores)}, max={max(scores)}")'
        ),
        common_mistakes=[
            {"mistake": "Empty scores list", "fix": "Check len(scores) > 0 before dividing."},
        ],
        exercise={
            "description": "Write the grade analyzer for scores = [85, 92, 78, 90].",
            "starter_code": "# avg, min, max of scores",
            "hints": "Use sum/len/min/max, guard empty list.",
            "expected_output": "avg=86.25, min=78, max=92",
        },
        quiz={
            "question": "Computational thinking =?",
            "options": ["problem-solving thought process", "only coding", "only math", "nothing"],
            "correct": 0,
            "explanation": "CT is a general problem-solving thought process.",
        },
        key_takeaways=[
            "Apply all four pillars",
            "Test, debug, evaluate",
            "General problem-solving",
        ],
        next_steps="Computational thinking complete.",
    ),
]))

