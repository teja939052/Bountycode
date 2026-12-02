import sys, json
sys.path.insert(0, 'D:\\Project-Fremen\\backend')

# Read existing CT file
with open('D:\\Project-Fremen\\backend/app/data/lesson_content_computational_thinking.py', 'r') as f:
    content = f.read()

# New lessons to add (16 lessons to reach 50)
new_lessons = []

def mk(lid, theory, analogy, heading, body, code, m_mistake, m_fix,
       ex_desc, ex_starter, ex_hints, ex_expected, quiz, takeaways, next_step):
    return {
        "lesson_id": lid,
        "theory": theory, "analogy": analogy,
        "sections": [{"heading": heading, "body": body}],
        "code_example": code,
        "common_mistakes": [{"mistake": m_mistake, "fix": m_fix}],
        "exercise": {"description": ex_desc, "starter_code": ex_starter,
                     "hints": ex_hints, "expected_output": ex_expected},
        "quiz": quiz,
        "key_takeaways": takeaways, "next_steps": next_step,
    }

# Add 16 more CT lessons
new_lessons.append(mk("ct-l01-06",
    "Abstraction in OOP: classes define blueprints with encapsulated data and behavior. Interfaces define contracts without implementation.",
    "A remote control abstracts the TV — buttons change channels, you don't see the circuit board.",
    "Abstraction in OOP",
    "class Shape:\n    def area(self): pass\nclass Circle(Shape):\n    def __init__(self, r): self.r = r\n    def area(self): return 3.14 * self.r * self.r",
    'class Shape:\n    def area(self): pass\n\nclass Circle(Shape):\n    def __init__(self, r): self.r = r\n    def area(self): return 3.14 * self.r * self.r',
    "Exposing internal state", "Use private attributes and public methods.",
    "Create Shape base class and Circle subclass with area method.",
    'class Shape:\n    def area(self): pass\n\nclass Circle(Shape):\n    # TODO\n    pass',
    "Circle needs __init__ with radius and area method returning 3.14*r*r",
    "(Circle class with area method)",
    {"question": "Abstraction in OOP hides?", "options": ["implementation details", "method names", "class names", "nothing"], "correct": 0,
     "explanation": "Abstraction hides implementation, exposes interface."},
    ["Classes are blueprints", "Interfaces define contracts", "Hide implementation details"],"Continue decomposition."))

new_lessons.append(mk("ct-l02-08",
    "Functional decomposition: split code into functions with single responsibilities.",
    "A factory assembly line: each station does one task.",
    "Functional decomposition",
    "read_data() → validate() → process() → save() — each one job.",
    'def process_pipeline(data):\n    cleaned = clean(data)\n    validated = validate(cleaned)\n    result = compute(validated)\n    return result\n',
    "God function doing everything", "Split into single-purpose functions.",
    "Decompose 'make coffee' into 4 functions.",
    '# TODO: boil_water(), grind_beans(), brew(), pour()',
    "boil_water(), grind_beans(), brew(), pour()",
    "(4 functions listed)",
    {"question": "Single responsibility means?", "options": ["one job per function", "do everything", "no functions", "random"], "correct": 0,
     "explanation": "Each function does one thing well."},
    ["One responsibility per function", "Compose small functions", "Easier to test"],"Continue pattern recognition."))

new_lessons.append(mk("ct-l03-05",
    "Pattern recognition in algorithms: identify common solution patterns (greedy, divide and conquer, dynamic programming, backtracking).",
    "Pattern recognition is like recognizing musical themes — you've heard this structure before.",
    "Pattern examples",
    "Greedy: make change. Divide and conquer: merge sort. DP: Fibonacci with memo.",
    '# Greedy: always take largest coin\n# Divide and conquer: split array, sort halves, merge\n# DP: store results of subproblems',
    "Applying wrong pattern", "Match pattern to problem structure.",
    "Identify pattern for: find shortest path in grid.",
    '# TODO: BFS/DFS/dynamic programming?',
    "BFS",
    "BFS",
    {"question": "Pattern recognition finds?", "options": ["reusable solution patterns", "random code", "only syntax", "nothing"], "correct": 0,
     "explanation": "Spot common solution patterns across problems."},
    ["Spot solution patterns", "Match pattern to problem", "Reuse proven approaches"],"Continue algorithms."))

new_lessons.append(mk("ct-l04-06",
    "Algorithm design: input → process → output. Steps must be unambiguous, effective, finite.",
    "An algorithm is like a recipe — precise steps, guaranteed result.",
    "Algorithm properties",
    "Input, output, definiteness, effectiveness, finiteness.",
    'def find_max(items):\n    best = items[0]\n    for x in items:\n        if x > best: best = x\n    return best\n',
    "Ambiguous steps", "Make each step precise and executable.",
    "Write algorithm to find minimum in a list.",
    '# best = first item\n# for each item: if item < best: best = item\n# return best',
    "Mirror find_max but use < instead of >",
    "(algorithm steps)",
    {"question": "Algorithm must be?", "options": ["unambiguous and finite", "vague and infinite", "random", "complex"], "correct": 0,
     "explanation": "Algorithms must be precise and terminate."},
    ["Input → process → output", "Unambiguous steps", "Terminates"],"Continue debugging."))

new_lessons.append(mk("ct-l05-04",
    "Debugging strategies: reproduce, isolate, binary search through code, fix, verify.",
    "Debugging is like troubleshooting a circuit — find where signal breaks.",
    "Debug strategies",
    "Print statements, debugger breakpoints, rubber duck explanation.",
    '# print intermediate values\n# use debugger breakpoints\n# explain code to rubber duck',
    "Changing multiple things at once", "One change at a time, test after each.",
    "Debug: function returns wrong sum. List 3 debugging steps.",
    '# TODO: add print statements\n# TODO: use debugger\n# TODO: check edge cases',
    "Print intermediate sums, check loop bounds, test empty list",
    "(3 debugging steps)",
    {"question": "First debugging step?", "options": ["reproduce the bug", "rewrite code", "ignore it", "blame others"], "correct": 0,
     "explanation": "You must reliably reproduce before you can fix."},
    ["Reproduce reliably", "Change one thing at a time", "Verify the fix"],"Continue testing."))

new_lessons.append(mk("ct-l06-04",
    "Testing types: unit (single function), integration (multiple components), system (whole application). Test normal, edge, invalid cases.",
    "Testing is like quality control — check individual parts, assembled product, final use.",
    "Test types",
    "Unit: test one function. Integration: test components together. System: test whole app.",
    'assert add(2, 3) == 5\nassert add(-1, -2) == -3\nassert add(0, 0) == 0',
    "Testing only happy path", "Test edge and invalid cases too.",
    "Write 3 test cases for is_prime(n).",
    '# is_prime(2) = True\n# is_prime(1) = False\n# is_prime(17) = True',
    "Test prime, non-prime, edge cases (0, 1, 2)",
    "(3 test cases)",
    {"question": "Unit tests test?", "options": ["single functions", "whole system", "network", "nothing"], "correct": 0,
     "explanation": "Unit tests isolate individual functions."},
    ["Unit tests individual functions", "Test normal, edge, invalid", "Automate with assertions"],"Continue evaluation."))

new_lessons.append(mk("ct-l07-05",
    "Evaluation metrics: accuracy (correct/total), precision, recall, F1 score. Choose metric based on cost of errors.",
    "Evaluation is like grading — different criteria for different purposes.",
    "Metrics",
    "accuracy = correct/total. precision = tp/(tp+fp). recall = tp/(tp+fn).",
    'accuracy = correct / total\nprecision = tp / (tp + fp)\nrecall = tp / (tp + fn)',
    "Only optimizing accuracy", "Consider precision/recall trade-off.",
    "Calculate accuracy: 85 correct out of 100 predictions.",
    '# accuracy = 85 / 100',
    "85 / 100",
    "0.85",
    {"question": "Accuracy =?", "options": ["correct / total", "correct × total", "correct + total", "none"], "correct": 0,
     "explanation": "Accuracy = correct predictions / total predictions."},
    ["accuracy = correct/total", "Choose metric based on error cost", "Balance precision/recall"],"Continue mental models."))

new_lessons.append(mk("ct-l07-06",
    "Mental model of variables: variable = named container holding a value. Assignment copies value into container.",
    "Variables are like labeled boxes — label outside, value inside.",
    "Variable model",
    "x = 5: box labeled 'x' contains 5. x = x + 1: box 'x' now contains 6.",
    'x = 5\nx = x + 1  # x now contains 6\nprint(x)  # prints 6',
    "Thinking x = x + 1 is impossible", "Right side evaluates first, then assigns.",
    "Trace: x = 3; y = x; x = 7; print(y).",
    '# x = 3\n# y = x\n# x = 7\n# print(y)',
    "x = 3; y = x; x = 7; y stays 3",
    "3",
    {"question": "Variable =?", "options": ["named container holding value", "box without label", "random value", "nothing"], "correct": 0,
     "explanation": "Variable = name + value container."},
    ["Variable = named container", "Assignment copies value", "Right side evaluates first"],"Continue logical thinking."))

new_lessons.append(mk("ct-l08-07",
    "Logical thinking: truth tables show all possible outcomes of logical expressions. AND, OR, NOT, XOR.",
    "Truth tables are like multiplication tables — show result for every input combination.",
    "Truth table AND",
    "T∧T=T, T∧F=F, F∧T=F, F∧F=F",
    'print(True and True)   # True\nprint(True and False)  # False\nprint(False and True)  # False\nprint(False and False) # False',
    "Confusing AND with OR", "Write truth table to verify.",
    "Evaluate: True and False or True.",
    '# and has higher precedence than or\n# True and False = False\n# False or True = True',
    "and binds tighter than or",
    "True",
    {"question": "True and False =?", "options": ["False", "True", "None", "0"], "correct": 0,
     "explanation": "AND requires both true."},
    ["Truth tables show all outcomes", "and requires both true", "or requires at least one true"],"Continue algorithmic thinking."))

new_lessons.append(mk("ct-l08-08",
    "Algorithmic thinking: design step-by-step solution. Decompose, then specify each step precisely.",
    "Algorithmic thinking is like writing assembly instructions — clear steps, predictable result.",
    "Algorithm design",
    "Input → step 1 → step 2 → ... → step n → output.",
    'def find_max(items):\n    best = items[0]\n    for x in items[1:]:\n        if x > best: best = x\n    return best\n',
    "Skipping initialization", "Initialize best to first element.",
    "Write algorithm to count even numbers in list.",
    '# count = 0\n# for each number: if even, count += 1\n# return count',
    "count=0, loop, check % 2 == 0, increment",
    "(algorithm steps)",
    {"question": "Algorithmic thinking =?", "options": ["step-by-step problem solving", "random guessing", "copying code", "nothing"], "correct": 0,
     "explanation": "Algorithmic thinking = systematic step-by-step problem solving."},
    ["Step-by-step solution", "Precise steps", "Reusable procedure"],"Continue debugging practice."))

new_lessons.append(mk("ct-l09-04",
    "Code tracing: execute code mentally, tracking variable values line by line.",
    "Tracing is like following a map — track position at each step.",
    "Trace table",
    "Line | x | y | output\n1    | 5 |   |\n2    | 5 | 3 |\n3    | 8 | 3 |",
    'x = 5\ny = 3\nx = x + y\nprint(x)  # prints 8',
    "Skipping lines", "Trace every line in order.",
    "Trace: a = 4; b = a + 1; a = b * 2; print(a).",
    '# a = 4\n# b = a + 1\n# a = b * 2\n# print(a)',
    "a=4, b=5, a=10, print 10",
    "10",
    {"question": "Tracing =?", "options": ["tracking variables line by line", "skipping code", "guessing output", "nothing"], "correct": 0,
     "explanation": "Tracing = following execution, recording variable values."},
    ["Track every line", "Record variable values", "Find divergence point"],"Continue divide and conquer."))

new_lessons.append(mk("ct-l09-05",
    "Divide and conquer: split problem into sub-problems, solve independently, combine results.",
    "Sorting a deck: split into halves, sort each half, merge sorted halves.",
    "Divide and conquer",
    "Merge sort: split array, sort halves, merge sorted halves.",
    'def merge_sort(arr):\n    if len(arr) <= 1: return arr\n    mid = len(arr) // 2\n    left = merge_sort(arr[:mid])\n    right = merge_sort(arr[mid:])\n    return merge(left, right)\n',
    "Missing base case", "Base case: array of 0 or 1 element is sorted.",
    "Trace merge_sort([3, 1, 2]).",
    '# split: [3], [1, 2]\n# sort: [3], [1, 2]\n# merge: [1, 2, 3]',
    "Split until single elements, then merge sorted",
    "[1, 2, 3]",
    {"question": "Divide and conquer =?", "options": ["split, solve, combine", "guess and check", "random selection", "nothing"], "correct": 0,
     "explanation": "Split problem, solve sub-problems, combine results."},
    ["Split into sub-problems", "Solve independently", "Combine results"],"Continue heuristics."))

new_lessons.append(mk("ct-l10-05",
    "Heuristics: rules of thumb for good-enough solutions quickly, not always optimal.",
    "Heuristics are like rules of thumb — usually right, fast to apply.",
    "Heuristic example",
    "Nearest neighbor for TSP: always visit nearest unvisited city.",
    '# nearest neighbor: always go to closest unvisited city\n# fast but not always optimal',
    "Expecting optimal", "Accept approximate solutions for hard problems.",
    "Name a heuristic for picking a checkout line.",
    '# shortest line, fewest items, fewest coupons',
    "shortest line, fewest items",
    "(heuristic described)",
    {"question": "Heuristics guarantee?", "options": ["good-enough quickly", "always optimal", "always wrong", "nothing"], "correct": 0,
     "explanation": "Heuristics trade optimality for speed."},
    ["Good-enough quickly", "Not always optimal", "Useful for hard problems"],"Continue recursion vs iteration."))

new_lessons.append(mk("ct-l10-06",
    "Recursion vs iteration: recursion = function calls itself; iteration = loops. Recursion elegant but uses stack; iteration efficient but can be less clear.",
    "Recursion = opening nested boxes. Iteration = walking a path step by step.",
    "Recursion vs iteration",
    "Factorial: recursive = elegant but stack-heavy; iterative = loop, efficient.",
    'def fact_rec(n): return 1 if n <= 1 else n * fact_rec(n-1)\ndef fact_it(n):\n    result = 1\n    for i in range(2, n+1): result *= i\n    return result\n',
    "Missing base case in recursion", "Always have terminating condition.",
    "Write sum(1..n) recursively and iteratively.",
    '# rec: n + sum(n-1) if n > 0 else 0\n# it: loop add 1..n',
    "recursive: n + sum(n-1) base n<=0\niterative: total=0, for i in 1..n: total+=i",
    "(both implementations)",
    {"question": "Recursion requires?", "options": ["base case", "infinite loop", "global variable", "nothing"], "correct": 0,
     "explanation": "Base case terminates recursion."},
    ["Recursion = self-reference", "Iteration = loops", "Base case required"],"Continue full practice."))

new_lessons.append(mk("ct-l11-09",
    "Full problem-solving cycle: decompose → abstract → pattern-match → algorithm → code → test → debug → evaluate → refine.",
    "Problem-solving cycle is like engineering design — iterate until solution works.",
    "Full cycle",
    "Decompose → Abstract → Pattern-match → Algorithm → Code → Test → Debug → Evaluate → Refine.",
    '# Full cycle example: find most common word\n# 1. Decompose: read, split, count, find max\n# 2. Abstract: word → count mapping\n# 3. Pattern match: counting loop\n# 4. Algorithm: iterate, track max\n# 5. Code: implement\n# 6. Test: with sample text\n# 7. Debug: fix edge cases\n# 8. Evaluate: check correctness\n# 9. Refine: improve performance',
    "Skipping steps", "Follow complete cycle.",
    "Apply full cycle to: find longest word in sentence.",
    '# decompose: split, find max length\n# abstract: word → length mapping\n# ...',
    "Split sentence, find max length word",
    "(cycle applied)",
    {"question": "Problem-solving cycle =?", "options": ["decompose → abstract → pattern-match → algorithm → code → test → debug → evaluate", "guess → hope", "copy code", "nothing"], "correct": 0,
     "explanation": "Systematic problem-solving cycle."},
    ["Follow complete cycle", "Each step matters", "Iterate until solution works"],"CT complete."))

new_lessons.append(mk("ct-l11-10",
    "Recap: CT is a general problem-solving thought process. Decompose problems, abstract essentials, recognize patterns, design algorithms, test, debug, evaluate.",
    "CT is like a Swiss Army knife — versatile and readable.",
    "CT recap",
    "Apply all four pillars to any problem systematically.",
    'print("CT mastered")',
    "Trying to learn everything at once", "Build projects to solidify knowledge.",
    "Print CT mastered.",
    '# TODO: print("CT mastered")',
    'print("CT mastered")',
    "CT mastered",
    {"question": "CT is?", "options": ["problem-solving thought process", "only coding", "only math", "nothing"], "correct": 0,
     "explanation": "CT is a general problem-solving thought process."},
    ["General problem-solving", "Readable", "Build projects"],"CT complete."))

# Insert new lessons before the closing ]))
# Find the last occurrence of "    ),\n]))" and insert before it
insert_marker = "    ),\n]))"
idx = content.rfind(insert_marker)
if idx == -1:
    print("ERROR: Could not find insert marker")
    sys.exit(1)

# Serialize new lessons
def render_lesson(l):
    p = []
    p.append('    _lesson(')
    p.append(f'        lesson_id={json.dumps(l["lesson_id"])},')
    p.append("        theory=(")
    p.append(f'            {json.dumps(l["theory"])},')
    p.append("        ),")
    p.append("        analogy=(")
    p.append(f'            {json.dumps(l["analogy"])},')
    p.append("        ),")
    p.append("        sections=[")
    for s in l["sections"]:
        p.append("            {")
        p.append(f'                "heading": {json.dumps(s["heading"])},')
        p.append('                "body": (')
        p.append(f'                    {json.dumps(s["body"])},')
        p.append("                ),")
        p.append("            },")
    p.append("        ],")
    if l.get("code_example"):
        p.append("        code_example=_code(")
        p.append(json.dumps(l["code_example"].rstrip("\n")))
        p.append("),")
    if l.get("common_mistakes"):
        p.append("        common_mistakes=[")
        for m in l["common_mistakes"]:
            p.append('            {"mistake": ')
            p.append(json.dumps(m["mistake"]) + ', "fix": ')
            p.append(json.dumps(m["fix"]) + '},')
        p.append("        ],")
    if l.get("exercise"):
        p.append("        exercise={")
        ex = l["exercise"]
        p.append(f'            "description": {json.dumps(ex["description"])},')
        p.append('            "starter_code": ')
        p.append(json.dumps(ex["starter_code"].rstrip("\n")))
        p.append(",")
        p.append(f'            "hints": {json.dumps(ex["hints"])},')
        p.append(f'            "expected_output": {json.dumps(ex["expected_output"])},')
        p.append("        },")
    if l.get("quiz"):
        p.append("        quiz={")
        q = l["quiz"]
        p.append(f'            "question": {json.dumps(q["question"])},')
        p.append("            \"options\": [")
        for o in q["options"]:
            p.append(f'                {json.dumps(o)},')
        p.append("            ],")
        p.append(f'            "correct": {q["correct"]},')
        p.append(f'            "explanation": {json.dumps(q["explanation"])},')
        p.append("        },")
    p.append("        key_takeaways=[")
    for t in l["key_takeaways"]:
        p.append(f'            {json.dumps(t)},')
    p.append("        ],")
    p.append(f'            next_steps={json.dumps(l["next_steps"])},')
    p.append("    ),")
    return "\n".join(p)

rendered_new = "\n".join(render_lesson(l) for l in new_lessons)
new_content = content[:idx] + rendered_new + "\n" + content[idx:]

with open('D:\\Project-Fremen\\backend/app/data/lesson_content_computational_thinking.py', 'w') as f:
    f.write(new_content)

print(f"Added {len(new_lessons)} CT lessons. Total should now be 50.")

# Verify
import ast
ast.parse(new_content)
print("Python syntax valid.")
ENDOFFILE