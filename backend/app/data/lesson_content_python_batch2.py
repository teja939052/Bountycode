"""Hand-crafted lesson content for Python batch2.

Lesson ID format: python-l{level:02d}-{lesson:02d}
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


HAND_CRAFTED_PYTHON_BATCH2_LESSONS: dict[str, dict[str, Any]] = {}

HAND_CRAFTED_PYTHON_BATCH2_LESSONS.update(dict([
        _lesson(
            lesson_id="python-l04-06",
            theory=(
                "Python variables are names bound to objects, not boxes holding values. Dynamic typing \u2014 the same name can refer to different types over time.",
            ),
            analogy=(
                "A Python variable is like a sticky note you stick on different objects.",
            ),
            sections=[
            {
                "heading": "Variables and dynamic typing",
                "body": (
                    "x = 10\nx = \"hello\"  # same name, now a string",
                ),
            },
        ],
        code_example=_code(
            """
x = 10
print(x)
x = "hello"
print(x)
""",
        ),
        common_mistakes=[
            {"mistake": 
"Assuming variables have fixed types", "fix": 
"Python variables can refer to any object type."},
        ],
        exercise={
            "description": "x=10, print, x=\"hello\", print.",
            "starter_code": (
                """
x = 10
# TODO print(x)
# TODO x = "hello"
# TODO print(x)
""",
            ),
            "hints": "print(x)\nx = \"hello\"\nprint(x)",
            "expected_output": "10\nhello",
        },
        quiz={
            "question": "Python typing is?",
            "options": [
                "dynamic",
                "static",
                "fixed",
                "strict",
            ],
            "correct": 0,
            "explanation": "Python is dynamically typed.",
        },
        key_takeaways=[
            "names bound to objects",
            "dynamic typing",
            "same name, different types",
        ],
            next_steps="Learn data types next.",
        ),
        _lesson(
            lesson_id="python-l04-07",
            theory=(
                "Core types: int, float, str, bool. type(x) shows the type. str(), int(), float() convert.",
            ),
            analogy=(
                "Types are like categories of data \u2014 numbers, text, true/false.",
            ),
            sections=[
            {
                "heading": "Core data types",
                "body": (
                    "type(42)  # int\ntype(\"hi\")  # str\nint(\"3\")  # 3",
                ),
            },
        ],
        code_example=_code(
            """
print(type(42))
print(type("hello"))
print(int("3"))
""",
        ),
        common_mistakes=[
            {"mistake": 
"Converting invalid strings", "fix": 
"int(\"abc\") raises ValueError."},
        ],
        exercise={
            "description": "print type(42), type(\"hello\"), int(\"3\").",
            "starter_code": (
                """
print(type(42))
# TODO print(type("hello"))
# TODO print(int("3"))
""",
            ),
            "hints": "print(type(\"hello\"))\nprint(int(\"3\"))",
            "expected_output": "<class 'int'>\n<class 'str'>\n3",
        },
        quiz={
            "question": "type(42) is?",
            "options": [
                "int",
                "str",
                "float",
                "bool",
            ],
            "correct": 0,
            "explanation": "type(42) is <class 'int'>.",
        },
        key_takeaways=[
            "int, float, str, bool",
            "type(x) shows type",
            "str()/int()/float() convert",
        ],
            next_steps="Learn operators next.",
        ),
        _lesson(
            lesson_id="python-l04-08",
            theory=(
                "Arithmetic operators: +, -, *, /, // (floor), % (modulo), ** (power). / always returns float, // returns int.",
            ),
            analogy=(
                "Operators are like math symbols \u2014 each does a specific calculation.",
            ),
            sections=[
            {
                "heading": "Arithmetic operators",
                "body": (
                    "7 / 2   # 3.5\n7 // 2  # 3\n7 % 2   # 1\n2 ** 3  # 8",
                ),
            },
        ],
        code_example=_code(
            """
print(7 / 2)
print(7 // 2)
print(7 % 2)
print(2 ** 3)
""",
        ),
        common_mistakes=[
            {"mistake": 
"Confusing / with //", "fix": 
"/ is true division (float), // is floor division (int)."},
        ],
        exercise={
            "description": "print 7/2, 7//2, 7%2, 2**3.",
            "starter_code": (
                """
print(7 / 2)
# TODO print(7 // 2)
# TODO print(7 % 2)
# TODO print(2 ** 3)
""",
            ),
            "hints": "print(7 // 2)\nprint(7 % 2)\nprint(2 ** 3)",
            "expected_output": "3.5\n3\n1\n8",
        },
        quiz={
            "question": "7 // 2 is?",
            "options": [
                "3",
                "3.5",
                "1",
                "4",
            ],
            "correct": 0,
            "explanation": "7 // 2 is floor division = 3.",
        },
        key_takeaways=[
            "+ - * / // % **",
            "/ float, // int",
            "** power",
        ],
            next_steps="Learn conditions next.",
        ),
        _lesson(
            lesson_id="python-l05-06",
            theory=(
                "if / elif / else branches. Indentation (4 spaces) defines blocks \u2014 no braces.",
            ),
            analogy=(
                "Conditions are like forks in the road \u2014 pick one path based on a test.",
            ),
            sections=[
            {
                "heading": "if/elif/else",
                "body": (
                    "if x > 0: print(\"positive\")\nelif x < 0: print(\"negative\")\nelse: print(\"zero\")",
                ),
            },
        ],
        code_example=_code(
            """
x = 5
if x > 0:
    print("positive")
elif x < 0:
    print("negative")
else:
    print("zero")
""",
        ),
        common_mistakes=[
            {"mistake": 
"Mixing tabs and spaces", "fix": 
"Use 4 spaces consistently for indentation."},
        ],
        exercise={
            "description": "x=5, if/elif/else print sign.",
            "starter_code": (
                """
x = 5
if x > 0:
    # TODO
elif x < 0:
    # TODO
else:
    # TODO
""",
            ),
            "hints": "print(\"positive\")\nprint(\"negative\")\nprint(\"zero\")",
            "expected_output": "positive",
        },
        quiz={
            "question": "Blocks use?",
            "options": [
                "indentation",
                "braces",
                "end",
                "parentheses",
            ],
            "correct": 0,
            "explanation": "Python uses indentation for blocks.",
        },
        key_takeaways=[
            "if/elif/else",
            "indentation defines blocks",
            "no braces",
        ],
            next_steps="Learn loops next.",
        ),
        _lesson(
            lesson_id="python-l05-07",
            theory=(
                "while loop repeats while a condition is true. for loop iterates over a sequence.",
            ),
            analogy=(
                "Loops are like a record that keeps playing until stopped.",
            ),
            sections=[
            {
                "heading": "while and for loops",
                "body": (
                    "i = 0\nwhile i < 3:\n    print(i)\n    i += 1\nfor x in [1, 2, 3]:\n    print(x)",
                ),
            },
        ],
        code_example=_code(
            """
i = 0
while i < 3:
    print(i)
    i += 1
for x in [1, 2, 3]:
    print(x)
""",
        ),
        common_mistakes=[
            {"mistake": 
"Infinite while loop", "fix": 
"Ensure the condition eventually becomes False."},
        ],
        exercise={
            "description": "while i<3 print i, for x in [1,2,3] print x.",
            "starter_code": (
                """
i = 0
while i < 3:
    # TODO
    # TODO i += 1
for x in [1, 2, 3]:
    # TODO
""",
            ),
            "hints": "print(i)\ni += 1\nprint(x)",
            "expected_output": "0\n1\n2\n1\n2\n3",
        },
        quiz={
            "question": "for x in [...] iterates?",
            "options": [
                "each item",
                "indexes",
                "length",
                "nothing",
            ],
            "correct": 0,
            "explanation": "for loops over each item in the sequence.",
        },
        key_takeaways=[
            "while repeats while true",
            "for iterates sequences",
            "indentation",
        ],
            next_steps="Learn functions next.",
        ),
        _lesson(
            lesson_id="python-l05-08",
            theory=(
                "def name(params): defines a function. return sends a value back. Default args: def f(a, b=0).",
            ),
            analogy=(
                "A function is like a recipe \u2014 defined once, used many times.",
            ),
            sections=[
            {
                "heading": "Functions",
                "body": (
                    "def greet(name):\n    return \"Hello, \" + name\nprint(greet(\"Ada\"))",
                ),
            },
        ],
        code_example=_code(
            """
def greet(name):
    return "Hello, " + name
print(greet("Ada"))
""",
        ),
        common_mistakes=[
            {"mistake": 
"Forgetting return", "fix": 
"Functions return None by default."},
        ],
        exercise={
            "description": "def greet(name), return greeting, print greet(\"Ada\").",
            "starter_code": (
                """
def greet(name):
    # TODO
print(greet("Ada"))
""",
            ),
            "hints": "return \"Hello, \" + name",
            "expected_output": "Hello, Ada",
        },
        quiz={
            "question": "Functions return by default?",
            "options": [
                "None",
                "0",
                "",
                "1",
            ],
            "correct": 0,
            "explanation": "Functions return None if no return statement.",
        },
        key_takeaways=[
            "def defines function",
            "return sends value",
            "None default",
        ],
            next_steps="Learn lists next.",
        ),
        _lesson(
            lesson_id="python-l06-06",
            theory=(
                "Lists are ordered, mutable sequences: [1, 2, 3]. Methods: append, insert, remove, pop, sort.",
            ),
            analogy=(
                "A list is like a flexible array \u2014 add, remove, reorder items.",
            ),
            sections=[
            {
                "heading": "Lists",
                "body": (
                    "nums = [1, 2, 3]\nnums.append(4)\nnums.sort()\nprint(nums)",
                ),
            },
        ],
        code_example=_code(
            """
nums = [1, 2, 3]
nums.append(4)
nums.sort()
print(nums)
""",
        ),
        common_mistakes=[
            {"mistake": 
"Modifying while iterating", "fix": 
"Iterate over a copy or use list comprehension."},
        ],
        exercise={
            "description": "nums=[1,2,3], append 4, sort, print.",
            "starter_code": (
                """
nums = [1, 2, 3]
# TODO nums.append(4)
# TODO nums.sort()
# TODO print(nums)
""",
            ),
            "hints": "nums.append(4)\nnums.sort()\nprint(nums)",
            "expected_output": "[1, 2, 3, 4]",
        },
        quiz={
            "question": "Lists are?",
            "options": [
                "mutable",
                "immutable",
                "fixed",
                "unordered",
            ],
            "correct": 0,
            "explanation": "Lists can be changed after creation.",
        },
        key_takeaways=[
            "ordered mutable sequence",
            "append/insert/remove/pop/sort",
            "[] syntax",
        ],
            next_steps="Learn dicts next.",
        ),
        _lesson(
            lesson_id="python-l06-07",
            theory=(
                "Dictionaries store key-value pairs: {\"a\": 1}. Access d[\"a\"], add d[\"b\"]=2. Keys must be immutable (str, int, tuple).",
            ),
            analogy=(
                "A dict is like a real dictionary \u2014 look up definitions by word.",
            ),
            sections=[
            {
                "heading": "Dictionaries",
                "body": (
                    "d = {\"a\": 1, \"b\": 2}\nd[\"c\"] = 3\nprint(d[\"a\"])",
                ),
            },
        ],
        code_example=_code(
            """
d = {"a": 1, "b": 2}
d["c"] = 3
print(d["a"])
""",
        ),
        common_mistakes=[
            {"mistake": 
"Accessing missing key", "fix": 
"Use d.get(\"key\") to avoid KeyError."},
        ],
        exercise={
            "description": "d={\"a\":1,\"b\":2}, d[\"c\"]=3, print d[\"a\"].",
            "starter_code": (
                """
d = {"a": 1, "b": 2}
# TODO d["c"] = 3
# TODO print(d["a"])
""",
            ),
            "hints": "d[\"c\"] = 3\nprint(d[\"a\"])",
            "expected_output": "1",
        },
        quiz={
            "question": "dict keys must be?",
            "options": [
                "immutable",
                "mutable",
                "strings only",
                "ints only",
            ],
            "correct": 0,
            "explanation": "Dict keys must be hashable (immutable).",
        },
        key_takeaways=[
            "key-value pairs",
            "d[key] access",
            "keys immutable",
        ],
            next_steps="Learn strings next.",
        ),
        _lesson(
            lesson_id="python-l06-08",
            theory=(
                "Strings are immutable sequences. Methods: .upper(), .lower(), .strip(), .split(), .join().",
            ),
            analogy=(
                "Strings are like text that can't be changed \u2014 create new ones instead.",
            ),
            sections=[
            {
                "heading": "String methods",
                "body": (
                    "s = \" hello \"\nprint(s.strip().upper())  # HELLO",
                ),
            },
        ],
        code_example=_code(
            """
s = " hello "
print(s.strip().upper())
""",
        ),
        common_mistakes=[
            {"mistake": 
"Trying to change a character", "fix": 
"Strings are immutable \u2014 create a new string."},
        ],
        exercise={
            "description": "s=\" hello \", print s.strip().upper().",
            "starter_code": (
                """
s = " hello "
# TODO print(s.strip().upper())
""",
            ),
            "hints": "print(s.strip().upper())",
            "expected_output": "HELLO",
        },
        quiz={
            "question": "Strings are?",
            "options": [
                "immutable",
                "mutable",
                "fixed",
                "ordered only",
            ],
            "correct": 0,
            "explanation": "Strings cannot be modified in place.",
        },
        key_takeaways=[
            ".upper/.lower/.strip/.split/.join",
            "immutable",
            "create new strings",
        ],
            next_steps="Learn tuples next.",
        ),
        _lesson(
            lesson_id="python-l06-09",
            theory=(
                "Tuples are immutable sequences: (1, 2, 3) or 1, 2, 3. Faster than lists, usable as dict keys.",
            ),
            analogy=(
                "A tuple is like a sealed package \u2014 contents can't change.",
            ),
            sections=[
            {
                "heading": "Tuples",
                "body": (
                    "t = (1, 2, 3)\nprint(t[0])\nd = {t: \"value\"}",
                ),
            },
        ],
        code_example=_code(
            """
t = (1, 2, 3)
print(t[0])
d = {t: "value"}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Trying to modify a tuple", "fix": 
"Tuples are immutable \u2014 use a list if you need changes."},
        ],
        exercise={
            "description": "t=(1,2,3), print t[0], use t as dict key.",
            "starter_code": (
                """
t = (1, 2, 3)
# TODO print(t[0])
# TODO d = {t: "value"}
""",
            ),
            "hints": "print(t[0])\nd = {t: \"value\"}",
            "expected_output": "1",
        },
        quiz={
            "question": "Tuples are?",
            "options": [
                "immutable",
                "mutable",
                "growable",
                "unordered",
            ],
            "correct": 0,
            "explanation": "Tuples cannot be changed after creation.",
        },
        key_takeaways=[
            "immutable sequence",
            "usable as dict keys",
            "() syntax",
        ],
            next_steps="Learn sets next.",
        ),
        _lesson(
            lesson_id="python-l06-10",
            theory=(
                "Sets store unique elements: {1, 2, 3}. Methods: add, remove, union, intersection.",
            ),
            analogy=(
                "A set is like a collection with no duplicates.",
            ),
            sections=[
            {
                "heading": "Sets",
                "body": (
                    "s = {1, 2, 3}\ns.add(3)\nprint(s)  # {1, 2, 3}",
                ),
            },
        ],
        code_example=_code(
            """
s = {1, 2, 3}
s.add(3)
print(s)
""",
        ),
        common_mistakes=[
            {"mistake": 
"Assuming add allows duplicates", "fix": 
"Sets keep only unique elements."},
        ],
        exercise={
            "description": "s={1,2,3}, add 3, print s.",
            "starter_code": (
                """
s = {1, 2, 3}
# TODO s.add(3)
# TODO print(s)
""",
            ),
            "hints": "s.add(3)\nprint(s)",
            "expected_output": "{1, 2, 3}",
        },
        quiz={
            "question": "Sets allow duplicates?",
            "options": [
                "no",
                "yes",
                "only ints",
                "always",
            ],
            "correct": 0,
            "explanation": "Sets store unique elements only.",
        },
        key_takeaways=[
            "unique elements",
            "add/remove/union/intersection",
            "{} syntax",
        ],
            next_steps="Learn file I/O next.",
        ),
        _lesson(
            lesson_id="python-l07-06",
            theory=(
                "with open(...) as f: opens a file and auto-closes it. f.read(), f.write(), f.readline().",
            ),
            analogy=(
                "with is like a context that cleans up after itself.",
            ),
            sections=[
            {
                "heading": "File I/O with with",
                "body": (
                    "with open(\"data.txt\", \"w\") as f:\n    f.write(\"hello\")",
                ),
            },
        ],
        code_example=_code(
            """
with open("data.txt", "w") as f:
    f.write("hello")
""",
        ),
        common_mistakes=[
            {"mistake": 
"Forgetting to close files", "fix": 
"with closes automatically even on error."},
        ],
        exercise={
            "description": "with open write \"hello\" to data.txt.",
            "starter_code": (
                """
with open("data.txt", "w") as f:
    # TODO f.write("hello")
""",
            ),
            "hints": "f.write(\"hello\")",
            "expected_output": "(writes hello)",
        },
        quiz={
            "question": "with statement does?",
            "options": [
                "auto-closes",
                "opens twice",
                "deletes",
                "nothing",
            ],
            "correct": 0,
            "explanation": "with ensures the file is closed.",
        },
        key_takeaways=[
            "with open auto-closes",
            "read/write methods",
            "safe on error",
        ],
            next_steps="Learn exceptions next.",
        ),
        _lesson(
            lesson_id="python-l07-07",
            theory=(
                "try / except / else / finally handle errors. try runs, except catches, else runs if no error, finally always runs.",
            ),
            analogy=(
                "Exceptions are like safety nets \u2014 catch problems before they crash.",
            ),
            sections=[
            {
                "heading": "try/except/else/finally",
                "body": (
                    "try:\n    x = 1 / 0\nexcept ZeroDivisionError:\n    print(\"error\")",
                ),
            },
        ],
        code_example=_code(
            """
try:
    x = 1 / 0
except ZeroDivisionError:
    print("error")
""",
        ),
        common_mistakes=[
            {"mistake": 
"Catching too broad (except:)", "fix": 
"Catch specific exceptions."},
        ],
        exercise={
            "description": "try x=1/0, except ZeroDivisionError print error.",
            "starter_code": (
                """
try:
    x = 1 / 0
# TODO except ZeroDivisionError:
# TODO     print("error")
""",
            ),
            "hints": "except ZeroDivisionError:\n    print(\"error\")",
            "expected_output": "error",
        },
        quiz={
            "question": "finally always?",
            "options": [
                "runs",
                "skips",
                "errors",
                "never",
            ],
            "correct": 0,
            "explanation": "finally block always executes.",
        },
        key_takeaways=[
            "try/except/else/finally",
            "catch specific exceptions",
            "finally always runs",
        ],
            next_steps="Learn OOP next.",
        ),
        _lesson(
            lesson_id="python-l07-08",
            theory=(
                "class Name: defines a class. __init__ is the constructor. self refers to the instance.",
            ),
            analogy=(
                "A class is like a blueprint; self is \"this particular object\".",
            ),
            sections=[
            {
                "heading": "Classes and __init__",
                "body": (
                    "class Dog:\n    def __init__(self, name):\n        self.name = name\n    def bark(self):\n        return \"Woof\"\nd = Dog(\"Ada\")",
                ),
            },
        ],
        code_example=_code(
            """
class Dog:
    def __init__(self, name):
        self.name = name
    def bark(self):
        return "Woof"
d = Dog("Ada")
""",
        ),
        common_mistakes=[
            {"mistake": 
"Forgetting self parameter", "fix": 
"self must be first param in instance methods."},
        ],
        exercise={
            "description": "class Dog __init__(self,name) self.name=name, bark, d=Dog(\"Ada\").",
            "starter_code": (
                """
class Dog:
    def __init__(self, name):
        # TODO self.name = name
    def bark(self):
        # TODO return "Woof"
d = Dog("Ada")
""",
            ),
            "hints": "self.name = name\nreturn \"Woof\"",
            "expected_output": "(creates Dog Ada)",
        },
        quiz={
            "question": "self refers to?",
            "options": [
                "the instance",
                "the class",
                "the module",
                "nothing",
            ],
            "correct": 0,
            "explanation": "self is the instance being worked on.",
        },
        key_takeaways=[
            "class blueprint",
            "__init__ constructor",
            "self = instance",
        ],
            next_steps="Learn inheritance next.",
        ),
        _lesson(
            lesson_id="python-l07-09",
            theory=(
                "Inheritance: class Child(Parent). Child inherits Parent's methods and can override them. super() calls Parent's method.",
            ),
            analogy=(
                "Inheritance is like a child building on a parent's foundation.",
            ),
            sections=[
            {
                "heading": "Inheritance",
                "body": (
                    "class Animal: def speak(self): return \"sound\"\nclass Dog(Animal): def speak(self): return \"bark\"",
                ),
            },
        ],
        code_example=_code(
            """
class Animal:
    def speak(self):
        return "sound"
class Dog(Animal):
    def speak(self):
        return "bark"
""",
        ),
        common_mistakes=[
            {"mistake": 
"Forgetting super()", "fix": 
"Use super() to extend parent behavior."},
        ],
        exercise={
            "description": "class Animal speak, class Dog(Animal) override speak.",
            "starter_code": (
                """
class Animal:
    def speak(self):
        return "sound"
class Dog(Animal):
    # TODO def speak(self):
# TODO     return "bark"
""",
            ),
            "hints": "def speak(self):\n    return \"bark\"",
            "expected_output": "(creates Dog, speak=bark)",
        },
        quiz={
            "question": "super() calls?",
            "options": [
                "parent method",
                "child method",
                "static method",
                "nothing",
            ],
            "correct": 0,
            "explanation": "super() calls the parent class method.",
        },
        key_takeaways=[
            "class Child(Parent)",
            "override methods",
            "super() for parent",
        ],
            next_steps="Learn modules next.",
        ),
        _lesson(
            lesson_id="python-l08-06",
            theory=(
                "import module brings in a module. import math; math.sqrt(16). from module import name imports one.",
            ),
            analogy=(
                "Modules are like toolboxes you bring into your program.",
            ),
            sections=[
            {
                "heading": "Modules",
                "body": (
                    "import math\nprint(math.sqrt(16))  # 4.0",
                ),
            },
        ],
        code_example=_code(
            """
import math
print(math.sqrt(16))
""",
        ),
        common_mistakes=[
            {"mistake": 
"Circular imports", "fix": 
"Restructure to avoid modules importing each other."},
        ],
        exercise={
            "description": "import math, print math.sqrt(16).",
            "starter_code": (
                """
import math
# TODO print(math.sqrt(16))
""",
            ),
            "hints": "print(math.sqrt(16))",
            "expected_output": "4.0",
        },
        quiz={
            "question": "import math then use?",
            "options": [
                "math.sqrt",
                "sqrt",
                "math.sqrt()",
                "sqrt()",
            ],
            "correct": 2,
            "explanation": "After import math, use math.sqrt().",
        },
        key_takeaways=[
            "import module",
            "module.name access",
            "avoid circular imports",
        ],
            next_steps="Learn comprehensions next.",
        ),
        _lesson(
            lesson_id="python-l08-07",
            theory=(
                "List comprehensions: [x*2 for x in nums]. Compact way to build lists.",
            ),
            analogy=(
                "Comprehensions are like assembly lines \u2014 transform items into a new list.",
            ),
            sections=[
            {
                "heading": "List comprehensions",
                "body": (
                    "nums = [1, 2, 3]\ndoubled = [x * 2 for x in nums]",
                ),
            },
        ],
        code_example=_code(
            """
nums = [1, 2, 3]
doubled = [x * 2 for x in nums]
print(doubled)
""",
        ),
        common_mistakes=[
            {"mistake": 
"Complex logic in comprehension", "fix": 
"Keep comprehensions readable; use loops for complex logic."},
        ],
        exercise={
            "description": "nums=[1,2,3], doubled=[x*2 for x in nums], print.",
            "starter_code": (
                """
nums = [1, 2, 3]
# TODO doubled = [x * 2 for x in nums]
# TODO print(doubled)
""",
            ),
            "hints": "doubled = [x * 2 for x in nums]\nprint(doubled)",
            "expected_output": "[2, 4, 6]",
        },
        quiz={
            "question": "Comprehension builds?",
            "options": [
                "a new list",
                "a tuple",
                "a set",
                "nothing",
            ],
            "correct": 0,
            "explanation": "List comprehensions build lists.",
        },
        key_takeaways=[
            "[expr for item in iterable]",
            "compact list building",
            "readable",
        ],
            next_steps="Learn slicing next.",
        ),
        _lesson(
            lesson_id="python-l08-08",
            theory=(
                "Slicing: seq[start:stop:step]. seq[::-1] reverses. Negative indexes count from end.",
            ),
            analogy=(
                "Slicing is like cutting a portion of a sequence.",
            ),
            sections=[
            {
                "heading": "Slicing",
                "body": (
                    "s = \"hello\"\nprint(s[1:4])  # ell\nprint(s[::-1])  # olleh",
                ),
            },
        ],
        code_example=_code(
            """
s = "hello"
print(s[1:4])
print(s[::-1])
""",
        ),
        common_mistakes=[
            {"mistake": 
"Off-by-one in stop", "fix": 
"stop index is exclusive."},
        ],
        exercise={
            "description": "s=\"hello\", print s[1:4], s[::-1].",
            "starter_code": (
                """
s = "hello"
# TODO print(s[1:4])
# TODO print(s[::-1])
""",
            ),
            "hints": "print(s[1:4])\nprint(s[::-1])",
            "expected_output": "ell\nolleh",
        },
        quiz={
            "question": "s[::-1] does?",
            "options": [
                "reverses",
                "sorts",
                "copies",
                "deletes",
            ],
            "correct": 0,
            "explanation": "Step -1 reverses the sequence.",
        },
        key_takeaways=[
            "seq[start:stop:step]",
            "stop exclusive",
            "[::-1] reverses",
        ],
            next_steps="Learn args next.",
        ),
        _lesson(
            lesson_id="python-l09-06",
            theory=(
                "def f(*args, **kwargs): collects extra positional args into a tuple, keyword args into a dict.",
            ),
            analogy=(
                "*args/**kwargs are like catch-all bags for extra arguments.",
            ),
            sections=[
            {
                "heading": "*args and **kwargs",
                "body": (
                    "def f(*args):\n    return sum(args)\nprint(f(1, 2, 3))  # 6",
                ),
            },
        ],
        code_example=_code(
            """
def f(*args):
    return sum(args)
print(f(1, 2, 3))
""",
        ),
        common_mistakes=[
            {"mistake": 
"Confusing *args with **kwargs", "fix": 
"*args = positional tuple, **kwargs = keyword dict."},
        ],
        exercise={
            "description": "def f(*args) return sum(args), print f(1,2,3).",
            "starter_code": (
                """
def f(*args):
    # TODO return sum(args)
print(f(1, 2, 3))
""",
            ),
            "hints": "return sum(args)",
            "expected_output": "6",
        },
        quiz={
            "question": "*args collects?",
            "options": [
                "positional args",
                "keyword args",
                "both",
                "none",
            ],
            "correct": 0,
            "explanation": "*args collects positional arguments into a tuple.",
        },
        key_takeaways=[
            "*args positional tuple",
            "**kwargs keyword dict",
            "flexible signatures",
        ],
            next_steps="Learn generators next.",
        ),
        _lesson(
            lesson_id="python-l09-07",
            theory=(
                "Generators use yield to produce values lazily. def gen(): yield 1; yield 2.",
            ),
            analogy=(
                "Generators are like a faucet \u2014 produce one value at a time, on demand.",
            ),
            sections=[
            {
                "heading": "Generators",
                "body": (
                    "def gen():\n    yield 1\n    yield 2\nprint(list(gen()))  # [1, 2]",
                ),
            },
        ],
        code_example=_code(
            """
def gen():
    yield 1
    yield 2
print(list(gen()))
""",
        ),
        common_mistakes=[
            {"mistake": 
"Forgetting yield", "fix": 
"Use yield (not return) to make a generator."},
        ],
        exercise={
            "description": "def gen yield 1 yield 2, print list(gen()).",
            "starter_code": (
                """
def gen():
    # TODO yield 1
    # TODO yield 2
print(list(gen()))
""",
            ),
            "hints": "yield 1\nyield 2",
            "expected_output": "[1, 2]",
        },
        quiz={
            "question": "yield makes?",
            "options": [
                "a generator",
                "a list",
                "a tuple",
                "nothing",
            ],
            "correct": 0,
            "explanation": "yield turns a function into a generator.",
        },
        key_takeaways=[
            "yield produces values lazily",
            "list(gen()) materializes",
            "memory efficient",
        ],
            next_steps="Learn decorators next.",
        ),
        _lesson(
            lesson_id="python-l09-08",
            theory=(
                "Decorators wrap functions: @decorator above def. @functools.wraps preserves metadata.",
            ),
            analogy=(
                "Decorators are like gift wrap \u2014 they wrap a function with extra behavior.",
            ),
            sections=[
            {
                "heading": "Decorators",
                "body": (
                    "@property\ndef name(self):\n    return self._name",
                ),
            },
        ],
        code_example=_code(
            """
from functools import wraps
def dec(f):
    @wraps(f)
    def wrapper(*a, **k):
        print("before")
        return f(*a, **k)
    return wrapper
""",
        ),
        common_mistakes=[
            {"mistake": 
"Forgetting @wraps", "fix": 
"Use @wraps to preserve __name__ and docstring."},
        ],
        exercise={
            "description": "def dec with @wraps wrapper, return wrapper.",
            "starter_code": (
                """
from functools import wraps
def dec(f):
    # TODO @wraps(f)
    # TODO def wrapper(*a, **k):
    # TODO     print("before"); return f(*a, **k)
    # TODO return wrapper
""",
            ),
            "hints": "@wraps(f)\ndef wrapper(*a, **k):\n    print(\"before\")\n    return f(*a, **k)\nreturn wrapper",
            "expected_output": "(decorator defined)",
        },
        quiz={
            "question": "@wraps preserves?",
            "options": [
                "function metadata",
                "arguments",
                "return value",
                "nothing",
            ],
            "correct": 0,
            "explanation": "@wraps copies __name__, __doc__, etc.",
        },
        key_takeaways=[
            "@decorator syntax",
            "@wraps preserves metadata",
            "wraps function",
        ],
            next_steps="Learn context managers next.",
        ),
        _lesson(
            lesson_id="python-l10-06",
            theory=(
                "Context managers: with expression as var:. __enter__/__exit__ manage resources.",
            ),
            analogy=(
                "Context managers are like setup/teardown that happen automatically.",
            ),
            sections=[
            {
                "heading": "Context managers",
                "body": (
                    "with open(\"f.txt\") as f:\n    data = f.read()",
                ),
            },
        ],
        code_example=_code(
            """
with open("f.txt") as f:
    data = f.read()
""",
        ),
        common_mistakes=[
            {"mistake": 
"Not using context manager", "fix": 
"Always use with for files/locks."},
        ],
        exercise={
            "description": "with open read data.",
            "starter_code": (
                """
with open("f.txt") as f:
    # TODO data = f.read()
""",
            ),
            "hints": "data = f.read()",
            "expected_output": "(reads file)",
        },
        quiz={
            "question": "Context manager does?",
            "options": [
                "setup/teardown",
                "loops",
                "calculates",
                "stores",
            ],
            "correct": 0,
            "explanation": "Manages resource setup and teardown.",
        },
        key_takeaways=[
            "with expression as var",
            "__enter__/__exit__",
            "automatic cleanup",
        ],
            next_steps="Learn JSON next.",
        ),
        _lesson(
            lesson_id="python-l10-07",
            theory=(
                "json module: json.dumps(obj) to string, json.loads(s) from string, json.dump/load with files.",
            ),
            analogy=(
                "JSON is like a universal data format everyone understands.",
            ),
            sections=[
            {
                "heading": "JSON serialization",
                "body": (
                    "import json\ns = json.dumps({\"a\": 1})\nobj = json.loads(s)",
                ),
            },
        ],
        code_example=_code(
            """
import json
s = json.dumps({"a": 1})
print(json.loads(s))
""",
        ),
        common_mistakes=[
            {"mistake": 
"Serializing non-JSON types", "fix": 
"JSON supports str, int, float, bool, None, list, dict."},
        ],
        exercise={
            "description": "import json, s=json.dumps({\"a\":1}), print json.loads(s).",
            "starter_code": (
                """
import json
# TODO s = json.dumps({"a": 1})
# TODO print(json.loads(s))
""",
            ),
            "hints": "s = json.dumps({\"a\": 1})\nprint(json.loads(s))",
            "expected_output": "{'a': 1}",
        },
        quiz={
            "question": "json.dumps does?",
            "options": [
                "object to string",
                "string to object",
                "saves file",
                "deletes",
            ],
            "correct": 0,
            "explanation": "dumps serializes object to JSON string.",
        },
        key_takeaways=[
            "json.dumps/loads",
            "json.dump/load for files",
            "common types only",
        ],
            next_steps="Learn dates next.",
        ),
        _lesson(
            lesson_id="python-l10-08",
            theory=(
                "datetime module: datetime.now(), date.today(), timedelta for date math.",
            ),
            analogy=(
                "datetime is like a clock and calendar for your program.",
            ),
            sections=[
            {
                "heading": "datetime",
                "body": (
                    "from datetime import datetime\nprint(datetime.now())",
                ),
            },
        ],
        code_example=_code(
            """
from datetime import datetime
print(datetime.now())
""",
        ),
        common_mistakes=[
            {"mistake": 
"Confusing date and datetime", "fix": 
"date = day only, datetime = date + time."},
        ],
        exercise={
            "description": "from datetime import datetime, print datetime.now().",
            "starter_code": (
                """
from datetime import datetime
# TODO print(datetime.now())
""",
            ),
            "hints": "print(datetime.now())",
            "expected_output": "(current datetime)",
        },
        quiz={
            "question": "datetime.now() gives?",
            "options": [
                "date and time",
                "date only",
                "time only",
                "timestamp",
            ],
            "correct": 0,
            "explanation": "datetime.now() returns current local date and time.",
        },
        key_takeaways=[
            "datetime.now()",
            "date vs datetime",
            "timedelta for math",
        ],
            next_steps="Learn testing next.",
        ),
        _lesson(
            lesson_id="python-l11-06",
            theory=(
                "unittest module: class Test(unittest.TestCase), self.assertEqual(a, b). python -m unittest discovers tests.",
            ),
            analogy=(
                "Tests are like quality checks \u2014 verify your code works.",
            ),
            sections=[
            {
                "heading": "unittest",
                "body": (
                    "import unittest\nclass T(unittest.TestCase):\n    def test_add(self):\n        self.assertEqual(1 + 1, 2)",
                ),
            },
        ],
        code_example=_code(
            """
import unittest
class T(unittest.TestCase):
    def test_add(self):
        self.assertEqual(1 + 1, 2)
""",
        ),
        common_mistakes=[
            {"mistake": 
"Forgetting TestCase", "fix": 
"Inherit from unittest.TestCase."},
        ],
        exercise={
            "description": "class T(TestCase) test_add assertEqual(1+1, 2).",
            "starter_code": (
                """
import unittest
class T(unittest.TestCase):
    # TODO def test_add(self):
    # TODO     self.assertEqual(1 + 1, 2)
""",
            ),
            "hints": "def test_add(self):\n    self.assertEqual(1 + 1, 2)",
            "expected_output": "(test defined)",
        },
        quiz={
            "question": "assertEqual checks?",
            "options": [
                "equality",
                "identity",
                "type",
                "truth",
            ],
            "correct": 0,
            "explanation": "assertEqual checks two values are equal.",
        },
        key_takeaways=[
            "unittest.TestCase",
            "assertEqual",
            "python -m unittest",
        ],
            next_steps="Learn pip next.",
        ),
        _lesson(
            lesson_id="python-l11-07",
            theory=(
                "pip installs packages: pip install requests. import requests uses it. virtualenv isolates project dependencies.",
            ),
            analogy=(
                "pip is like an app store for Python libraries.",
            ),
            sections=[
            {
                "heading": "pip and packages",
                "body": (
                    "pip install requests\nimport requests",
                ),
            },
        ],
        code_example=_code(
            """
# pip install requests
import requests
r = requests.get("https://example.com")
""",
        ),
        common_mistakes=[
            {"mistake": 
"Installing globally", "fix": 
"Use virtual environments per project."},
        ],
        exercise={
            "description": "pip install requests, import requests.",
            "starter_code": (
                """
# pip install requests
import requests
# TODO r = requests.get(...)
""",
            ),
            "hints": "r = requests.get(\"https://example.com\")",
            "expected_output": "(installs requests)",
        },
        quiz={
            "question": "pip does?",
            "options": [
                "installs packages",
                "runs code",
                "formats code",
                "deletes files",
            ],
            "correct": 0,
            "explanation": "pip installs Python packages from PyPI.",
        },
        key_takeaways=[
            "pip install <package>",
            "import to use",
            "virtualenv isolates",
        ],
            next_steps="Learn comprehensions advanced next.",
        ),
        _lesson(
            lesson_id="python-l11-08",
            theory=(
                "Dict/set comprehensions: {k: v for k, v in items}, {x for x in items}.",
            ),
            analogy=(
                "Comprehensions build dicts and sets in one line.",
            ),
            sections=[
            {
                "heading": "Dict/set comprehensions",
                "body": (
                    "squares = {x: x*x for x in range(5)}\nprint(squares)  # {0:0, 1:1, 4:4, 9:9, 16:16}",
                ),
            },
        ],
        code_example=_code(
            """
squares = {x: x * x for x in range(5)}
print(squares)
""",
        ),
        common_mistakes=[
            {"mistake": 
"Duplicate keys in dict comprehension", "fix": 
"Later keys overwrite earlier ones."},
        ],
        exercise={
            "description": "squares={x:x*x for x in range(5)}, print.",
            "starter_code": (
                """
squares = {x: x * x for x in range(5)}
# TODO print(squares)
""",
            ),
            "hints": "print(squares)",
            "expected_output": "{0: 0, 1: 1, 4: 4, 9: 9, 16: 16}",
        },
        quiz={
            "question": "Dict comprehension {k:v for...} builds?",
            "options": [
                "a dict",
                "a list",
                "a set",
                "a tuple",
            ],
            "correct": 0,
            "explanation": "Builds a dictionary.",
        },
        key_takeaways=[
            "{k: v for k, v in items}",
            "{x for x in items}",
            "comprehensions",
        ],
            next_steps="Python fundamentals complete.",
        ),
        _lesson(
            lesson_id="python-l12-06",
            theory=(
                "enumerate(iterable) yields (index, value). zip(*iterables) pairs elements.",
            ),
            analogy=(
                "enumerate is like numbering items; zip is like pairing columns.",
            ),
            sections=[
            {
                "heading": "enumerate and zip",
                "body": (
                    "for i, x in enumerate([\"a\", \"b\"]):\n    print(i, x)",
                ),
            },
        ],
        code_example=_code(
            """
for i, x in enumerate(["a", "b"]):
    print(i, x)
""",
        ),
        common_mistakes=[
            {"mistake": 
"Starting index at 1 by default", "fix": 
"enumerate starts at 0 unless start= given."},
        ],
        exercise={
            "description": "for i,x in enumerate([\"a\",\"b\"]) print i,x.",
            "starter_code": (
                """
for i, x in enumerate(["a", "b"]):
    # TODO print(i, x)
""",
            ),
            "hints": "print(i, x)",
            "expected_output": "0 a\n1 b",
        },
        quiz={
            "question": "enumerate default start?",
            "options": [
                "0",
                "1",
                "2",
                "10",
            ],
            "correct": 0,
            "explanation": "enumerate starts at index 0.",
        },
        key_takeaways=[
            "enumerate(index, value)",
            "zip pairs iterables",
            "start parameter",
        ],
            next_steps="Learn any/all next.",
        ),
        _lesson(
            lesson_id="python-l12-07",
            theory=(
                "any(iterable) returns True if any item is truthy. all(iterable) if all are truthy.",
            ),
            analogy=(
                "any/all are like quick yes/no checks on a collection.",
            ),
            sections=[
            {
                "heading": "any and all",
                "body": (
                    "any([False, True, False])  # True\nall([True, True])  # True",
                ),
            },
        ],
        code_example=_code(
            """
print(any([False, True, False]))
print(all([True, True]))
""",
        ),
        common_mistakes=[
            {"mistake": 
"Confusing any with all", "fix": 
"any = at least one, all = every one."},
        ],
        exercise={
            "description": "print any([False,True,False]), all([True,True]).",
            "starter_code": (
                """
print(any([False, True, False]))
# TODO print(all([True, True]))
""",
            ),
            "hints": "print(all([True, True]))",
            "expected_output": "True\nTrue",
        },
        quiz={
            "question": "any returns True if?",
            "options": [
                "at least one truthy",
                "all truthy",
                "none truthy",
                "first truthy",
            ],
            "correct": 0,
            "explanation": "any() is True if any element is truthy.",
        },
        key_takeaways=[
            "any = at least one",
            "all = every one",
            "short-circuit",
        ],
            next_steps="Learn sorting next.",
        ),
        _lesson(
            lesson_id="python-l12-08",
            theory=(
                "sorted(iterable) returns a new sorted list. list.sort() sorts in place. key= for custom sort key.",
            ),
            analogy=(
                "Sorting is like arranging items in order.",
            ),
            sections=[
            {
                "heading": "Sorting",
                "body": (
                    "nums = [3, 1, 2]\nprint(sorted(nums))  # [1, 2, 3]\nnums.sort()",
                ),
            },
        ],
        code_example=_code(
            """
nums = [3, 1, 2]
print(sorted(nums))
nums.sort()
""",
        ),
        common_mistakes=[
            {"mistake": 
"sort() returns None", "fix": 
"list.sort() sorts in place and returns None."},
        ],
        exercise={
            "description": "nums=[3,1,2], print sorted(nums), nums.sort().",
            "starter_code": (
                """
nums = [3, 1, 2]
# TODO print(sorted(nums))
# TODO nums.sort()
""",
            ),
            "hints": "print(sorted(nums))\nnums.sort()",
            "expected_output": "[1, 2, 3]",
        },
        quiz={
            "question": "sorted() returns?",
            "options": [
                "new list",
                "None",
                "original list",
                "tuple",
            ],
            "correct": 0,
            "explanation": "sorted() returns a new sorted list.",
        },
        key_takeaways=[
            "sorted() new list",
            "sort() in place",
            "key= custom key",
        ],
            next_steps="Python fundamentals complete.",
        ),
        _lesson(
            lesson_id="python-l13-06",
            theory=(
                "Lambda: lambda x: x*2 creates anonymous function. Use with map, filter, sorted(key=).",
            ),
            analogy=(
                "Lambdas are like throwaway functions \u2014 defined and used in one line.",
            ),
            sections=[
            {
                "heading": "Lambda",
                "body": (
                    "double = lambda x: x * 2\nprint(double(5))  # 10",
                ),
            },
        ],
        code_example=_code(
            """
double = lambda x: x * 2
print(double(5))
""",
        ),
        common_mistakes=[
            {"mistake": 
"Complex logic in lambda", "fix": 
"Keep lambdas simple; use def for complex logic."},
        ],
        exercise={
            "description": "double=lambda x:x*2, print double(5).",
            "starter_code": (
                """
double = lambda x: x * 2
# TODO print(double(5))
""",
            ),
            "hints": "print(double(5))",
            "expected_output": "10",
        },
        quiz={
            "question": "lambda creates?",
            "options": [
                "anonymous function",
                "class",
                "module",
                "nothing",
            ],
            "correct": 0,
            "explanation": "lambda creates an anonymous function.",
        },
        key_takeaways=[
            "lambda x: expr",
            "simple throwaway functions",
            "use def for complex",
        ],
            next_steps="Python complete.",
        ),
        _lesson(
            lesson_id="python-l13-07",
            theory=(
                "map(func, iterable) applies func to each item. filter(func, iterable) keeps truthy items.",
            ),
            analogy=(
                "map transforms; filter selects.",
            ),
            sections=[
            {
                "heading": "map and filter",
                "body": (
                    "list(map(lambda x: x*2, [1,2,3]))  # [2, 4, 6]",
                ),
            },
        ],
        code_example=_code(
            """
print(list(map(lambda x: x * 2, [1, 2, 3])))
""",
        ),
        common_mistakes=[
            {"mistake": 
"map returns iterator", "fix": 
"Wrap in list() to materialize."},
        ],
        exercise={
            "description": "list(map(lambda x:x*2, [1,2,3])).",
            "starter_code": (
                """
print(list(map(lambda x: x * 2, [1, 2, 3])))
""",
            ),
            "hints": "# TODO",
            "expected_output": "[2, 4, 6]",
        },
        quiz={
            "question": "map returns?",
            "options": [
                "iterator",
                "list",
                "tuple",
                "set",
            ],
            "correct": 0,
            "explanation": "map returns a map iterator (lazy).",
        },
        key_takeaways=[
            "map transforms",
            "filter selects",
            "list() materializes",
        ],
            next_steps="Python complete.",
        ),
        _lesson(
            lesson_id="python-l13-08",
            theory=(
                "f-strings: f\"{name} is {age}\". Embed expressions directly in strings.",
            ),
            analogy=(
                "f-strings are like fill-in-the-blank templates.",
            ),
            sections=[
            {
                "heading": "f-strings",
                "body": (
                    "name = \"Ada\"\nage = 30\nprint(f\"{name} is {age}\")",
                ),
            },
        ],
        code_example=_code(
            """
name = "Ada"
age = 30
print(f"{name} is {age}")
""",
        ),
        common_mistakes=[
            {"mistake": 
"Forgetting f prefix", "fix": 
"Prefix string with f for interpolation."},
        ],
        exercise={
            "description": "name=\"Ada\", age=30, print f\"{name} is {age}\".",
            "starter_code": (
                """
name = "Ada"
age = 30
# TODO print(f"{name} is {age}")
""",
            ),
            "hints": "print(f\"{name} is {age}\")",
            "expected_output": "Ada is 30",
        },
        quiz={
            "question": "f-string prefix?",
            "options": [
                "f",
                "F",
                "both",
                "none",
            ],
            "correct": 2,
            "explanation": "f or F prefix enables f-strings.",
        },
        key_takeaways=[
            "f\"{expr}\" interpolation",
            "f or F prefix",
            "readable formatting",
        ],
            next_steps="Python complete.",
        ),
        _lesson(
            lesson_id="python-l14-06",
            theory=(
                "@classmethod takes the class (cls) as first argument; usable as alternate constructors. @staticmethod takes no class/instance.",
            ),
            analogy=(
                "classmethod/staticmethod are like specialized tools for class-level operations.",
            ),
            sections=[
            {
                "heading": "classmethod/staticmethod",
                "body": (
                    "class D:\n    @classmethod\ndef from_str(cls, s): return cls(int(s))",
                ),
            },
        ],
        code_example=_code(
            """
class D:
    def __init__(self, v): self.v = v
    @classmethod
    def from_str(cls, s): return cls(int(s))
print(D.from_str("5").v)
""",
        ),
        common_mistakes=[
            {"mistake": 
"Calling classmethod on instance works but is confusing", "fix": 
"Use ClassName.method for classmethods."},
        ],
        exercise={
            "description": "class D with __init__, classmethod from_str, print D.from_str(\"5\").v.",
            "starter_code": (
                """
class D:
    def __init__(self, v): self.v = v
    # TODO @classmethod
    # TODO def from_str(cls, s): return cls(int(s))
print(D.from_str("5").v)
""",
            ),
            "hints": "@classmethod\ndef from_str(cls, s): return cls(int(s))",
            "expected_output": "5",
        },
        quiz={
            "question": "@classmethod first arg?",
            "options": [
                "cls",
                "self",
                "both",
                "none",
            ],
            "correct": 0,
            "explanation": "@classmethod receives the class (cls).",
        },
        key_takeaways=[
            "classmethod = cls",
            "staticmethod = no cls/self",
            "alternate constructors",
        ],
            next_steps="Learn property next.",
        ),
        _lesson(
            lesson_id="python-l14-07",
            theory=(
                "@property makes a method accessible like an attribute: obj.name instead of obj.name().",
            ),
            analogy=(
                "property is like a computed attribute \u2014 looks like data, runs code.",
            ),
            sections=[
            {
                "heading": "property",
                "body": (
                    "class C:\n    @property\ndef name(self): return self._name",
                ),
            },
        ],
        code_example=_code(
            """
class C:
    def __init__(self, n): self._name = n
    @property
    def name(self): return self._name
c = C("Ada"); print(c.name)
""",
        ),
        common_mistakes=[
            {"mistake": 
"Setting property without setter raises", "fix": 
"Add @name.setter to allow assignment."},
        ],
        exercise={
            "description": "class C with @property name, c=C(\"Ada\"), print c.name.",
            "starter_code": (
                """
class C:
    def __init__(self, n): self._name = n
    # TODO @property
    # TODO def name(self): return self._name
c = C("Ada"); print(c.name)
""",
            ),
            "hints": "@property\ndef name(self): return self._name",
            "expected_output": "Ada",
        },
        quiz={
            "question": "property makes method like?",
            "options": [
                "attribute",
                "method",
                "class",
                "module",
            ],
            "correct": 0,
            "explanation": "@property exposes a method as an attribute.",
        },
        key_takeaways=[
            "@property = computed attribute",
            "obj.name not obj.name()",
            "add .setter for writing",
        ],
            next_steps="Learn regex next.",
        ),
        _lesson(
            lesson_id="python-l14-08",
            theory=(
                "re module: re.search(pattern, text) finds first match; re.findall returns all matches.",
            ),
            analogy=(
                "Regex is like a search pattern for text \u2014 find patterns, not exact strings.",
            ),
            sections=[
            {
                "heading": "Regular expressions",
                "body": (
                    "import re\nre.search(r\"\\d+\", \"abc123\").group()  # 123",
                ),
            },
        ],
        code_example=_code(
            """
import re
print(re.search(r"\d+", "abc123").group())
""",
        ),
        common_mistakes=[
            {"mistake": 
"Forgetting raw string r\"\"", "fix": 
"Use r\"...\" so backslashes aren't escaped."},
        ],
        exercise={
            "description": "import re, re.search(r\"\\d+\", \"abc123\").group().",
            "starter_code": (
                """
import re
# TODO print(re.search(r"\d+", "abc123").group())
""",
            ),
            "hints": "print(re.search(r\"\\d+\", \"abc123\").group())",
            "expected_output": "123",
        },
        quiz={
            "question": "re.search returns?",
            "options": [
                "match object or None",
                "list",
                "bool",
                "string",
            ],
            "correct": 0,
            "explanation": "re.search returns a match object or None.",
        },
        key_takeaways=[
            "re.search/re.findall",
            "use raw strings r\"\"",
            "group() gets matched text",
        ],
            next_steps="Learn pathlib next.",
        ),
        _lesson(
            lesson_id="python-l14-09",
            theory=(
                "pathlib.Path: Path(\"file.txt\").exists(), .read_text(), .write_text(), / for joining paths.",
            ),
            analogy=(
                "pathlib is like a modern file system API \u2014 object-oriented paths.",
            ),
            sections=[
            {
                "heading": "pathlib",
                "body": (
                    "from pathlib import Path\np = Path(\"file.txt\")\nprint(p.exists())",
                ),
            },
        ],
        code_example=_code(
            """
from pathlib import Path
p = Path("file.txt")
print(p.exists())
""",
        ),
        common_mistakes=[
            {"mistake": 
"Mixing os.path and pathlib", "fix": 
"Stick to pathlib for new code."},
        ],
        exercise={
            "description": "from pathlib import Path, p=Path(\"file.txt\"), print p.exists().",
            "starter_code": (
                """
from pathlib import Path
p = Path("file.txt")
# TODO print(p.exists())
""",
            ),
            "hints": "print(p.exists())",
            "expected_output": "False",
        },
        quiz={
            "question": "pathlib path join?",
            "options": [
                "p / \"sub\"",
                "p + \"sub\"",
                "p.join()",
                "p.append()",
            ],
            "correct": 0,
            "explanation": "Path supports / operator to join paths.",
        },
        key_takeaways=[
            "Path object",
            "exists/read_text/write_text",
            "/ joins paths",
        ],
            next_steps="Learn collections next.",
        ),
        _lesson(
            lesson_id="python-l14-10",
            theory=(
                "collections.Counter counts elements: Counter([1,2,2,3]) -> {2: 2, 1: 1, 3: 1}. most_common(n) returns top n.",
            ),
            analogy=(
                "Counter is like a tally counter \u2014 counts how many of each item.",
            ),
            sections=[
            {
                "heading": "collections.Counter",
                "body": (
                    "from collections import Counter\nCounter([1, 2, 2, 3]).most_common(1)  # [(2, 2)]",
                ),
            },
        ],
        code_example=_code(
            """
from collections import Counter
print(Counter([1, 2, 2, 3]).most_common(1))
""",
        ),
        common_mistakes=[
            {"mistake": 
"Counter on unhashable items", "fix": 
"Items must be hashable (like dict keys)."},
        ],
        exercise={
            "description": "Counter([1,2,2,3]).most_common(1).",
            "starter_code": (
                """
from collections import Counter
# TODO print(Counter([1, 2, 2, 3]).most_common(1))
""",
            ),
            "hints": "print(Counter([1, 2, 2, 3]).most_common(1))",
            "expected_output": "[(2, 2)]",
        },
        quiz={
            "question": "Counter counts?",
            "options": [
                "element frequencies",
                "list length",
                "unique items",
                "nothing",
            ],
            "correct": 0,
            "explanation": "Counter counts how many times each element appears.",
        },
        key_takeaways=[
            "element frequencies",
            "most_common(n)",
            "hashable items",
        ],
            next_steps="Learn deque next.",
        ),
        _lesson(
            lesson_id="python-l14-11",
            theory=(
                "collections.deque is a double-ended list: append/appendleft, pop/popleft, O(1) both ends.",
            ),
            analogy=(
                "deque is like a line where you can enter/leave both ends efficiently.",
            ),
            sections=[
            {
                "heading": "collections.deque",
                "body": (
                    "from collections import deque\nd = deque([1, 2])\nd.appendleft(0)\nprint(d.popleft())  # 0",
                ),
            },
        ],
        code_example=_code(
            """
from collections import deque
d = deque([1, 2])
d.appendleft(0)
print(d.popleft())
""",
        ),
        common_mistakes=[
            {"mistake": 
"Index access is slow", "fix": 
"deque is O(n) for random access; use list for indexing."},
        ],
        exercise={
            "description": "deque([1,2]), appendleft(0), print popleft().",
            "starter_code": (
                """
from collections import deque
d = deque([1, 2])
# TODO d.appendleft(0)
# TODO print(d.popleft())
""",
            ),
            "hints": "d.appendleft(0)\nprint(d.popleft())",
            "expected_output": "0",
        },
        quiz={
            "question": "deque popleft removes?",
            "options": [
                "left end",
                "right end",
                "middle",
                "all",
            ],
            "correct": 0,
            "explanation": "popleft() removes from the left end.",
        },
        key_takeaways=[
            "double-ended queue",
            "O(1) both ends",
            "O(n) random access",
        ],
            next_steps="Learn itertools next.",
        ),
        _lesson(
            lesson_id="python-l14-12",
            theory=(
                "itertools: product, permutations, combinations for combinatorics; chain, cycle for iteration.",
            ),
            analogy=(
                "itertools is like a toolbox for iterating and combining data.",
            ),
            sections=[
            {
                "heading": "itertools",
                "body": (
                    "from itertools import product\nlist(product([1,2], [\"a\",\"b\"]))  # [(1,'a'),(1,'b'),(2,'a'),(2,'b')]",
                ),
            },
        ],
        code_example=_code(
            """
from itertools import product
print(list(product([1, 2], ["a", "b"])))
""",
        ),
        common_mistakes=[
            {"mistake": 
"itertools returns iterators", "fix": 
"Wrap in list() to materialize."},
        ],
        exercise={
            "description": "product([1,2],[\"a\",\"b\"]), print list.",
            "starter_code": (
                """
from itertools import product
# TODO print(list(product([1, 2], ["a", "b"])))
""",
            ),
            "hints": "print(list(product([1, 2], [\"a\", \"b\"])))",
            "expected_output": "[(1, 'a'), (1, 'b'), (2, 'a'), (2, 'b')]",
        },
        quiz={
            "question": "itertools returns?",
            "options": [
                "iterators",
                "lists",
                "tuples",
                "sets",
            ],
            "correct": 0,
            "explanation": "itertools functions return lazy iterators.",
        },
        key_takeaways=[
            "combinatorics functions",
            "wrap in list()",
            "lazy iterators",
        ],
            next_steps="Learn more exceptions next.",
        ),
        _lesson(
            lesson_id="python-l15-06",
            theory=(
                "Custom exceptions: class MyError(Exception): pass. raise MyError(\"msg\").",
            ),
            analogy=(
                "Custom exceptions are like creating your own error categories.",
            ),
            sections=[
            {
                "heading": "Custom exceptions",
                "body": (
                    "class MyError(Exception): pass\nraise MyError(\"something wrong\")",
                ),
            },
        ],
        code_example=_code(
            """
class MyError(Exception): pass
try:
    raise MyError("msg")
except MyError as e:
    print(e)
""",
        ),
        common_mistakes=[
            {"mistake": 
"Raising non-Exception", "fix": 
"Always subclass Exception."},
        ],
        exercise={
            "description": "class MyError(Exception), raise, catch MyError as e print e.",
            "starter_code": (
                """
class MyError(Exception): pass
# TODO try:
# TODO     raise MyError("msg")
# TODO except MyError as e:
# TODO     print(e)
""",
            ),
            "hints": "raise MyError(\"msg\")\nprint(e)",
            "expected_output": "msg",
        },
        quiz={
            "question": "Custom exception subclasses?",
            "options": [
                "Exception",
                "BaseException",
                "object",
                "nothing",
            ],
            "correct": 0,
            "explanation": "Custom exceptions subclass Exception.",
        },
        key_takeaways=[
            "class MyError(Exception)",
            "raise MyError(msg)",
            "catch specific",
        ],
            next_steps="Learn contextlib next.",
        ),
        _lesson(
            lesson_id="python-l15-07",
            theory=(
                "contextlib.contextmanager turns a generator into a context manager with yield.",
            ),
            analogy=(
                "contextmanager is like a decorator for creating with-blocks.",
            ),
            sections=[
            {
                "heading": "contextlib.contextmanager",
                "body": (
                    "from contextlib import contextmanager\n@contextmanager\ndef tag(name):\n    print(\"<\", name, \">\", sep=\"\")\n    yield\n    print(\"</\", name, \">\", sep=\"\")",
                ),
            },
        ],
        code_example=_code(
            """
from contextlib import contextmanager
@contextmanager
def tag(name):
    print("<", name, ">", sep="")
    yield
    print("</", name, ">", sep="")
""",
        ),
        common_mistakes=[
            {"mistake": 
"Forgetting yield", "fix": 
"contextmanager generator must yield exactly once."},
        ],
        exercise={
            "description": "contextmanager tag, yield, print open/close tags.",
            "starter_code": (
                """
from contextlib import contextmanager
@contextmanager
def tag(name):
    # TODO print("<", name, ">", sep="")
    # TODO yield
    # TODO print("</", name, ">", sep="")
""",
            ),
            "hints": "print(\"<\", name, \">\", sep=\"\")\nyield\nprint(\"</\", name, \">\", sep=\"\")",
            "expected_output": "<tag>\n</tag>",
        },
        quiz={
            "question": "contextmanager must?",
            "options": [
                "yield once",
                "return value",
                "print only",
                "nothing",
            ],
            "correct": 0,
            "explanation": "The generator yields once to mark the with-block.",
        },
        key_takeaways=[
            "@contextmanager decorator",
            "yield once",
            "creates context manager",
        ],
            next_steps="Learn typing next.",
        ),
        _lesson(
            lesson_id="python-l15-08",
            theory=(
                "typing module: type hints List[int], Dict[str, int], Optional[str]. Not enforced at runtime; used by static checkers.",
            ),
            analogy=(
                "Type hints are like documentation that tools can check.",
            ),
            sections=[
            {
                "heading": "Type hints",
                "body": (
                    "from typing import List\ndef total(nums: List[int]) -> int:\n    return sum(nums)",
                ),
            },
        ],
        code_example=_code(
            """
from typing import List
def total(nums: List[int]) -> int:
    return sum(nums)
print(total([1, 2, 3]))
""",
        ),
        common_mistakes=[
            {"mistake": 
"Assuming hints are enforced", "fix": 
"Python doesn't enforce type hints at runtime."},
        ],
        exercise={
            "description": "from typing import List, def total(nums:List[int])->int, print total([1,2,3]).",
            "starter_code": (
                """
from typing import List
# TODO def total(nums: List[int]) -> int:
# TODO     return sum(nums)
print(total([1, 2, 3]))
""",
            ),
            "hints": "return sum(nums)",
            "expected_output": "6",
        },
        quiz={
            "question": "Type hints enforced?",
            "options": [
                "no",
                "yes",
                "sometimes",
                "always",
            ],
            "correct": 0,
            "explanation": "Type hints are not enforced at runtime.",
        },
        key_takeaways=[
            "List[int], Dict[str, int]",
            "static checkers only",
            "documentation + tools",
        ],
            next_steps="Learn dataclasses next.",
        ),
        _lesson(
            lesson_id="python-l15-09",
            theory=(
                "dataclasses: @dataclass decorator auto-generates __init__, __repr__, __eq__. from dataclasses import dataclass.",
            ),
            analogy=(
                "dataclasses are like classes with boilerplate removed.",
            ),
            sections=[
            {
                "heading": "dataclasses",
                "body": (
                    "from dataclasses import dataclass\n@dataclass\nclass Point: x: int; y: int",
                ),
            },
        ],
        code_example=_code(
            """
from dataclasses import dataclass
@dataclass
class Point:
    x: int
    y: int
p = Point(1, 2)
print(p)
""",
        ),
        common_mistakes=[
            {"mistake": 
"Forgetting type annotations", "fix": 
"dataclass fields need type annotations."},
        ],
        exercise={
            "description": "@dataclass class Point x:int y:int, p=Point(1,2), print p.",
            "starter_code": (
                """
from dataclasses import dataclass
# TODO @dataclass
# TODO class Point:
# TODO     x: int
# TODO     y: int
p = Point(1, 2)
print(p)
""",
            ),
            "hints": "@dataclass\nclass Point:\n    x: int\n    y: int",
            "expected_output": "Point(x=1, y=2)",
        },
        quiz={
            "question": "dataclass auto-generates?",
            "options": [
                "__init__, __repr__, __eq__",
                "only __init__",
                "nothing",
                "all methods",
            ],
            "correct": 0,
            "explanation": "@dataclass generates __init__, __repr__, __eq__ and more.",
        },
        key_takeaways=[
            "@dataclass decorator",
            "type annotations required",
            "reduces boilerplate",
        ],
            next_steps="Learn enum next.",
        ),
        _lesson(
            lesson_id="python-l15-10",
            theory=(
                "enum.Enum: class Color(Enum): RED = 1, GREEN = 2. Access Color.RED, .name, .value.",
            ),
            analogy=(
                "Enum is like a set of named constants with meaning.",
            ),
            sections=[
            {
                "heading": "enum",
                "body": (
                    "from enum import Enum\nclass Color(Enum):\n    RED = 1\nprint(Color.RED.name, Color.RED.value)",
                ),
            },
        ],
        code_example=_code(
            """
from enum import Enum
class Color(Enum):
    RED = 1
    GREEN = 2
print(Color.RED.name, Color.RED.value)
""",
        ),
        common_mistakes=[
            {"mistake": 
"Comparing enum with int", "fix": 
"Compare enum members to each other, not raw ints."},
        ],
        exercise={
            "description": "from enum import Enum, class Color RED=1, print name/value.",
            "starter_code": (
                """
from enum import Enum
class Color(Enum):
    # TODO RED = 1
# TODO print(Color.RED.name, Color.RED.value)
""",
            ),
            "hints": "RED = 1\nprint(Color.RED.name, Color.RED.value)",
            "expected_output": "RED 1",
        },
        quiz={
            "question": "Enum members compared to?",
            "options": [
                "each other",
                "ints only",
                "strings only",
                "nothing",
            ],
            "correct": 0,
            "explanation": "Compare enum members to enum members.",
        },
        key_takeaways=[
            "named constants",
            ".name and .value",
            "compare members",
        ],
            next_steps="Learn argparse next.",
        ),
        _lesson(
            lesson_id="python-l15-11",
            theory=(
                "argparse: ArgumentParser, add_argument, parse_args() for CLI scripts.",
            ),
            analogy=(
                "argparse is like a CLI builder \u2014 define arguments, get parsed values.",
            ),
            sections=[
            {
                "heading": "argparse",
                "body": (
                    "import argparse\np = argparse.ArgumentParser()\np.add_argument(\"name\")\nargs = p.parse_args()",
                ),
            },
        ],
        code_example=_code(
            """
import argparse
p = argparse.ArgumentParser()
p.add_argument("name")
args = p.parse_args()
""",
        ),
        common_mistakes=[
            {"mistake": 
"Forgetting parse_args()", "fix": 
"Always call parse_args() to get values."},
        ],
        exercise={
            "description": "argparse ArgumentParser add_argument name parse_args.",
            "starter_code": (
                """
import argparse
p = argparse.ArgumentParser()
# TODO p.add_argument("name")
# TODO args = p.parse_args()
""",
            ),
            "hints": "p.add_argument(\"name\")\nargs = p.parse_args()",
            "expected_output": "(parses CLI args)",
        },
        quiz={
            "question": "argparse parse_args does?",
            "options": [
                "parses CLI args",
                "runs script",
                "installs pkg",
                "formats",
            ],
            "correct": 0,
            "explanation": "parse_args() parses command-line arguments.",
        },
        key_takeaways=[
            "ArgumentParser/add_argument",
            "parse_args()",
            "CLI scripts",
        ],
            next_steps="Learn logging next.",
        ),
        _lesson(
            lesson_id="python-l15-12",
            theory=(
                "logging module: logging.info(), logging.warning(), logging.error() with levels. Better than print for production.",
            ),
            analogy=(
                "logging is like a leveled diary \u2014 info, warn, error with timestamps.",
            ),
            sections=[
            {
                "heading": "logging",
                "body": (
                    "import logging\nlogging.warning(\"something\")",
                ),
            },
        ],
        code_example=_code(
            """
import logging
logging.warning("something")
""",
        ),
        common_mistakes=[
            {"mistake": 
"Using print for logs", "fix": 
"Use logging for controllable, timestamped output."},
        ],
        exercise={
            "description": "import logging, logging.warning(\"something\").",
            "starter_code": (
                """
import logging
# TODO logging.warning("something")
""",
            ),
            "hints": "logging.warning(\"something\")",
            "expected_output": "WARNING:root:something",
        },
        quiz={
            "question": "logging better than print?",
            "options": [
                "levels + timestamps",
                "faster",
                "simpler",
                "always",
            ],
            "correct": 0,
            "explanation": "logging offers levels and structured output.",
        },
        key_takeaways=[
            "info/warning/error",
            "levels and timestamps",
            "production-ready",
        ],
            next_steps="Learn venv next.",
        ),
        _lesson(
            lesson_id="python-l15-13",
            theory=(
                "venv: python -m venv myenv creates isolated environment. source myenv/bin/activate activates.",
            ),
            analogy=(
                "venv is like a separate room for each project's dependencies.",
            ),
            sections=[
            {
                "heading": "venv",
                "body": (
                    "python -m venv myenv\nsource myenv/bin/activate",
                ),
            },
        ],
        code_example=_code(
            """
# python -m venv myenv
# source myenv/bin/activate
""",
        ),
        common_mistakes=[
            {"mistake": 
"Installing globally", "fix": 
"Use venv per project to avoid conflicts."},
        ],
        exercise={
            "description": "python -m venv myenv, source activate.",
            "starter_code": (
                """
# python -m venv myenv
# source myenv/bin/activate
""",
            ),
            "hints": "# TODO",
            "expected_output": "(creates env)",
        },
        quiz={
            "question": "venv purpose?",
            "options": [
                "isolated dependencies",
                "faster code",
                "more RAM",
                "GUI",
            ],
            "correct": 0,
            "explanation": "venv isolates project dependencies.",
        },
        key_takeaways=[
            "python -m venv myenv",
            "activate to use",
            "per project",
        ],
            next_steps="Learn yield from next.",
        ),
        _lesson(
            lesson_id="python-l16-06",
            theory=(
                "Generators with yield from: yield from subgen() delegates to another generator.",
            ),
            analogy=(
                "yield from is like passing the baton to another generator.",
            ),
            sections=[
            {
                "heading": "yield from",
                "body": (
                    "def sub(): yield 1; yield 2\ndef main(): yield from sub()\nprint(list(main()))  # [1, 2]",
                ),
            },
        ],
        code_example=_code(
            """
def sub():
    yield 1
    yield 2
def main():
    yield from sub()
print(list(main()))
""",
        ),
        common_mistakes=[
            {"mistake": 
"Using return instead of yield from", "fix": 
"yield from delegates iteration."},
        ],
        exercise={
            "description": "def sub yield 1 yield 2, def main yield from sub, print list(main()).",
            "starter_code": (
                """
def sub():
    yield 1
    yield 2
def main():
    # TODO yield from sub()
print(list(main()))
""",
            ),
            "hints": "yield from sub()\nprint(list(main()))",
            "expected_output": "[1, 2]",
        },
        quiz={
            "question": "yield from does?",
            "options": [
                "delegates to subgenerator",
                "returns value",
                "raises error",
                "nothing",
            ],
            "correct": 0,
            "explanation": "yield from delegates to a subgenerator.",
        },
        key_takeaways=[
            "yield from subgen()",
            "delegates iteration",
            "clean composition",
        ],
            next_steps="Learn asyncio next.",
        ),
        _lesson(
            lesson_id="python-l16-07",
            theory=(
                "asyncio: async def coroutine, await to pause, asyncio.run() to start.",
            ),
            analogy=(
                "asyncio is like cooperative multitasking \u2014 tasks yield control at await points.",
            ),
            sections=[
            {
                "heading": "asyncio",
                "body": (
                    "import asyncio\nasync def main():\n    await asyncio.sleep(1)\nasyncio.run(main())",
                ),
            },
        ],
        code_example=_code(
            """
import asyncio
async def main():
    await asyncio.sleep(1)
asyncio.run(main())
""",
        ),
        common_mistakes=[
            {"mistake": 
"Calling async function without await", "fix": 
"Use await for coroutines, asyncio.run() to start."},
        ],
        exercise={
            "description": "import asyncio, async def main await sleep, asyncio.run(main()).",
            "starter_code": (
                """
import asyncio
# TODO async def main():
# TODO     await asyncio.sleep(1)
# TODO asyncio.run(main())
""",
            ),
            "hints": "async def main():\n    await asyncio.sleep(1)\nasyncio.run(main())",
            "expected_output": "(runs async main)",
        },
        quiz={
            "question": "asyncio.run does?",
            "options": [
                "starts event loop",
                "defines function",
                "installs pkg",
                "nothing",
            ],
            "correct": 0,
            "explanation": "asyncio.run() starts the asyncio event loop and runs the coroutine.",
        },
        key_takeaways=[
            "async def/await",
            "asyncio.run()",
            "cooperative multitasking",
        ],
            next_steps="Learn stdlib complete next.",
        ),
        _lesson(
            lesson_id="python-l16-08",
            theory=(
                "The Python standard library is vast \u2014 os, sys, io, collections, itertools, functools, json, re, pathlib, datetime, logging, argparse. Know the core.",
            ),
            analogy=(
                "Knowing the standard library is like knowing your kitchen \u2014 right tool, right job.",
            ),
            sections=[
            {
                "heading": "Standard library summary",
                "body": (
                    "os, sys, collections, itertools, json, re, pathlib, datetime, logging.",
                ),
            },
        ],
        code_example=_code(
            """
import os, sys, json, re
from pathlib import Path
print("stdlib known")
""",
        ),
        common_mistakes=[
            {"mistake": 
"Trying to memorize everything", "fix": 
"Learn core modules, look up the rest."},
        ],
        exercise={
            "description": "import os sys json re, from pathlib import Path, print stdlib known.",
            "starter_code": (
                """
import os, sys, json, re
# TODO from pathlib import Path
# TODO print("stdlib known")
""",
            ),
            "hints": "from pathlib import Path\nprint(\"stdlib known\")",
            "expected_output": "stdlib known",
        },
        quiz={
            "question": "Standard library core?",
            "options": [
                "os, sys, json, re, pathlib",
                "only math",
                "only strings",
                "only loops",
            ],
            "correct": 0,
            "explanation": "Core stdlib: os, sys, json, re, pathlib, datetime, collections, itertools.",
        },
        key_takeaways=[
            "know core modules",
            "look up details",
            "stdlib is extensive",
        ],
            next_steps="Python complete.",
        ),
        _lesson(
            lesson_id="python-l16-09",
            theory=(
                "functools.reduce(func, iterable, init) reduces a list to a single value.",
            ),
            analogy=(
                "reduce is like folding a list down to one result.",
            ),
            sections=[
            {
                "heading": "functools.reduce",
                "body": (
                    "from functools import reduce\nreduce(lambda x, y: x + y, [1, 2, 3, 4])  # 10",
                ),
            },
        ],
        code_example=_code(
            """
from functools import reduce
print(reduce(lambda x, y: x + y, [1, 2, 3, 4]))
""",
        ),
        common_mistakes=[
            {"mistake": 
"Forgetting initial value", "fix": 
"Provide init for empty lists."},
        ],
        exercise={
            "description": "reduce sum [1,2,3,4], print 10.",
            "starter_code": (
                """
from functools import reduce
# TODO print(reduce(lambda x, y: x + y, [1, 2, 3, 4]))
""",
            ),
            "hints": "print(reduce(lambda x, y: x + y, [1, 2, 3, 4]))",
            "expected_output": "10",
        },
        quiz={
            "question": "reduce does?",
            "options": [
                "reduces to single value",
                "sorts",
                "filters",
                "maps",
            ],
            "correct": 0,
            "explanation": "reduce combines all elements into one value.",
        },
        key_takeaways=[
            "reduce combines elements",
            "from functools import reduce",
            "initial value",
        ],
            next_steps="Learn partial next.",
        ),
        _lesson(
            lesson_id="python-l16-10",
            theory=(
                "functools.partial(func, *args) freezes some arguments of a function.",
            ),
            analogy=(
                "partial is like pre-filling some blanks in a form.",
            ),
            sections=[
            {
                "heading": "functools.partial",
                "body": (
                    "from functools import partial\nbase = partial(int, base=2)\nprint(base(\"101\"))  # 5",
                ),
            },
        ],
        code_example=_code(
            """
from functools import partial
base = partial(int, base=2)
print(base("101"))
""",
        ),
        common_mistakes=[
            {"mistake": 
"Partial with wrong args", "fix": 
"partial freezes leading positional args."},
        ],
        exercise={
            "description": "partial(int, base=2), base(\"101\") = 5.",
            "starter_code": (
                """
from functools import partial
# TODO base = partial(int, base=2)
# TODO print(base("101"))
""",
            ),
            "hints": "base = partial(int, base=2)\nprint(base(\"101\"))",
            "expected_output": "5",
        },
        quiz={
            "question": "partial does?",
            "options": [
                "freezes some args",
                "runs function",
                "deletes args",
                "nothing",
            ],
            "correct": 0,
            "explanation": "partial freezes some arguments for later use.",
        },
        key_takeaways=[
            "freezes some arguments",
            "from functools import partial",
            "reusable",
        ],
            next_steps="Learn collections namedtuple next.",
        ),
        _lesson(
            lesson_id="python-l16-11",
            theory=(
                "collections.namedtuple: Point = namedtuple(\"Point\", [\"x\", \"y\"]); p = Point(1, 2).",
            ),
            analogy=(
                "namedtuple is like a tuple with named fields.",
            ),
            sections=[
            {
                "heading": "collections.namedtuple",
                "body": (
                    "from collections import namedtuple\nPoint = namedtuple(\"Point\", [\"x\", \"y\"])\np = Point(1, 2)\nprint(p.x)",
                ),
            },
        ],
        code_example=_code(
            """
from collections import namedtuple
Point = namedtuple("Point", ["x", "y"])
p = Point(1, 2)
print(p.x)
""",
        ),
        common_mistakes=[
            {"mistake": 
"Accessing by index only", "fix": 
"namedtuple allows .name access."},
        ],
        exercise={
            "description": "namedtuple Point x y, p=Point(1,2), print p.x.",
            "starter_code": (
                """
from collections import namedtuple
# TODO Point = namedtuple("Point", ["x", "y"])
# TODO p = Point(1, 2)
# TODO print(p.x)
""",
            ),
            "hints": "p.x",
            "expected_output": "1",
        },
        quiz={
            "question": "namedtuple allows?",
            "options": [
                "named field access",
                "index only",
                "mutation",
                "nothing",
            ],
            "correct": 0,
            "explanation": "namedtuple supports both index and field-name access.",
        },
        key_takeaways=[
            "named fields",
            "immutable like tuple",
            "from collections import namedtuple",
        ],
            next_steps="Learn OrderedDict next.",
        ),
        _lesson(
            lesson_id="python-l16-12",
            theory=(
                "collections.OrderedDict remembers insertion order. In Python 3.7+, regular dicts also do.",
            ),
            analogy=(
                "OrderedDict is like a dict that remembers insertion sequence.",
            ),
            sections=[
            {
                "heading": "collections.OrderedDict",
                "body": (
                    "from collections import OrderedDict\nd = OrderedDict([(\"a\", 1), (\"b\", 2)])",
                ),
            },
        ],
        code_example=_code(
            """
from collections import OrderedDict
d = OrderedDict([("a", 1), ("b", 2)])
print(list(d.keys()))
""",
        ),
        common_mistakes=[
            {"mistake": 
"Assuming all dicts ordered", "fix": 
"Only Python 3.7+ dicts guarantee order."},
        ],
        exercise={
            "description": "OrderedDict([(\"a\",1),(\"b\",2)]), print keys.",
            "starter_code": (
                """
from collections import OrderedDict
# TODO d = OrderedDict([("a", 1), ("b", 2)])
# TODO print(list(d.keys()))
""",
            ),
            "hints": "print(list(d.keys()))",
            "expected_output": "['a', 'b']",
        },
        quiz={
            "question": "OrderedDict remembers?",
            "options": [
                "insertion order",
                "sorted order",
                "random",
                "none",
            ],
            "correct": 0,
            "explanation": "OrderedDict preserves insertion order.",
        },
        key_takeaways=[
            "insertion order",
            "Python 3.7+ dicts also ordered",
            "from collections import OrderedDict",
        ],
            next_steps="Learn defaultdict next.",
        ),
        _lesson(
            lesson_id="python-l16-13",
            theory=(
                "collections.defaultdict(list) auto-creates missing keys with default factory.",
            ),
            analogy=(
                "defaultdict is like a dict that creates missing entries automatically.",
            ),
            sections=[
            {
                "heading": "collections.defaultdict",
                "body": (
                    "from collections import defaultdict\nd = defaultdict(list)\nd[\"a\"].append(1)",
                ),
            },
        ],
        code_example=_code(
            """
from collections import defaultdict
d = defaultdict(list)
d["a"].append(1)
print(dict(d))
""",
        ),
        common_mistakes=[
            {"mistake": 
"Forgetting default factory", "fix": 
"defaultdict needs a factory like list, int, set."},
        ],
        exercise={
            "description": "defaultdict(list), d[\"a\"].append(1), print dict(d).",
            "starter_code": (
                """
from collections import defaultdict
d = defaultdict(list)
# TODO d["a"].append(1)
# TODO print(dict(d))
""",
            ),
            "hints": "d[\"a\"].append(1)\nprint(dict(d))",
            "expected_output": "{'a': [1]}",
        },
        quiz={
            "question": "defaultdict needs?",
            "options": [
                "default factory",
                "no args",
                "only ints",
                "only strings",
            ],
            "correct": 0,
            "explanation": "defaultdict requires a default factory (list, int, set, etc.).",
        },
        key_takeaways=[
            "auto-creates missing keys",
            "default factory required",
            "from collections import defaultdict",
        ],
            next_steps="Learn heapq next.",
        ),
        _lesson(
            lesson_id="python-l16-14",
            theory=(
                "heapq: heappush/heappop for min-heap operations. Smallest element always at index 0.",
            ),
            analogy=(
                "heapq is like a priority queue \u2014 smallest item always on top.",
            ),
            sections=[
            {
                "heading": "heapq",
                "body": (
                    "import heapq\nh = []\nheapq.heappush(h, 5)\nheapq.heappush(h, 1)\nprint(heapq.heappop(h))  # 1",
                ),
            },
        ],
        code_example=_code(
            """
import heapq
h = []
heapq.heappush(h, 5)
heapq.heappush(h, 1)
print(heapq.heappop(h))
""",
        ),
        common_mistakes=[
            {"mistake": 
"Using list.sort instead", "fix": 
"heapq maintains heap invariant efficiently."},
        ],
        exercise={
            "description": "heappush 5, heappush 1, heappop = 1.",
            "starter_code": (
                """
import heapq
h = []
# TODO heapq.heappush(h, 5)
# TODO heapq.heappush(h, 1)
# TODO print(heapq.heappop(h))
""",
            ),
            "hints": "heapq.heappush(h, 5)\nheapq.heappush(h, 1)\nprint(heapq.heappop(h))",
            "expected_output": "1",
        },
        quiz={
            "question": "heapq is?",
            "options": [
                "min-heap",
                "max-heap",
                "sorted list",
                "stack",
            ],
            "correct": 0,
            "explanation": "heapq is a min-heap; smallest pops first.",
        },
        key_takeaways=[
            "min-heap",
            "heappush/heappop",
            "O(log n) operations",
        ],
            next_steps="Learn bisect next.",
        ),
        _lesson(
            lesson_id="python-l16-15",
            theory=(
                "bisect: bisect_left/insort for maintaining sorted lists. O(log n) search + O(n) insert.",
            ),
            analogy=(
                "bisect is like finding where to insert in a sorted list.",
            ),
            sections=[
            {
                "heading": "bisect",
                "body": (
                    "import bisect\nlst = [1, 3, 5]\nbisect.insort(lst, 4)\nprint(lst)  # [1, 3, 4, 5]",
                ),
            },
        ],
        code_example=_code(
            """
import bisect
lst = [1, 3, 5]
bisect.insort(lst, 4)
print(lst)
""",
        ),
        common_mistakes=[
            {"mistake": 
"Assuming bisect sorts", "fix": 
"bisect works on already-sorted lists."},
        ],
        exercise={
            "description": "lst=[1,3,5], insort 4, print [1,3,4,5].",
            "starter_code": (
                """
import bisect
lst = [1, 3, 5]
# TODO bisect.insort(lst, 4)
# TODO print(lst)
""",
            ),
            "hints": "bisect.insort(lst, 4)\nprint(lst)",
            "expected_output": "[1, 3, 4, 5]",
        },
        quiz={
            "question": "bisect works on?",
            "options": [
                "sorted lists",
                "any list",
                "unsorted",
                "tuples",
            ],
            "correct": 0,
            "explanation": "bisect requires the list to be sorted.",
        },
        key_takeaways=[
            "bisect/insort on sorted lists",
            "O(log n) search",
            "O(n) insert",
        ],
            next_steps="Learn string methods next.",
        ),
        _lesson(
            lesson_id="python-l16-16",
            theory=(
                "str methods: .split(), .join(), .replace(), .strip(), .startswith(), .endswith().",
            ),
            analogy=(
                "String methods are like text-processing tools.",
            ),
            sections=[
            {
                "heading": "String methods",
                "body": (
                    "s = \"  hello world  \"\nprint(s.strip().split())  # ['hello', 'world']",
                ),
            },
        ],
        code_example=_code(
            """
s = "  hello world  "
print(s.strip().split())
""",
        ),
        common_mistakes=[
            {"mistake": 
"split returns list", "fix": 
"split() returns a list of substrings."},
        ],
        exercise={
            "description": "s=\"  hello world  \", print s.strip().split().",
            "starter_code": (
                """
s = "  hello world  "
# TODO print(s.strip().split())
""",
            ),
            "hints": "print(s.strip().split())",
            "expected_output": "['hello', 'world']",
        },
        quiz={
            "question": "split() returns?",
            "options": [
                "list",
                "string",
                "tuple",
                "set",
            ],
            "correct": 0,
            "explanation": "split() returns a list of substrings.",
        },
        key_takeaways=[
            "split/join/replace/strip",
            "split returns list",
            "text processing",
        ],
            next_steps="Learn formatting next.",
        ),
        _lesson(
            lesson_id="python-l16-17",
            theory=(
                "str.format(\"{}\") and f-strings for formatting. f\"{name} is {age}.\".",
            ),
            analogy=(
                "String formatting is like filling a template with values.",
            ),
            sections=[
            {
                "heading": "String formatting",
                "body": (
                    "name = \"Ada\"\nprint(\"{} is {}.\".format(name, 30))",
                ),
            },
        ],
        code_example=_code(
            """
name = "Ada"
print("{} is {}.".format(name, 30))
""",
        ),
        common_mistakes=[
            {"mistake": 
"Mixing positional and named", "fix": 
"Keep placeholders consistent."},
        ],
        exercise={
            "description": "name=\"Ada\", print \"{} is {}.\".format(name, 30).",
            "starter_code": (
                """
name = "Ada"
# TODO print("{} is {}.".format(name, 30))
""",
            ),
            "hints": "print(\"{} is {}.\".format(name, 30))",
            "expected_output": "Ada is 30.",
        },
        quiz={
            "question": ".format uses?",
            "options": [
                "{} placeholders",
                "% formatting",
                "concat only",
                "nothing",
            ],
            "correct": 0,
            "explanation": "str.format uses {} placeholders.",
        },
        key_takeaways=[
            "{} placeholders",
            "f-strings alternative",
            "consistent placeholders",
        ],
            next_steps="Learn JSON next.",
        ),
        _lesson(
            lesson_id="python-l16-18",
            theory=(
                "json module: json.dump(obj, f) writes to file, json.load(f) reads from file.",
            ),
            analogy=(
                "JSON is like a universal data interchange format.",
            ),
            sections=[
            {
                "heading": "JSON file I/O",
                "body": (
                    "import json\njson.dump({\"a\": 1}, open(\"d.json\", \"w\"))",
                ),
            },
        ],
        code_example=_code(
            """
import json
with open("d.json", "w") as f:
    json.dump({"a": 1}, f)
""",
        ),
        common_mistakes=[
            {"mistake": 
"Not closing file", "fix": 
"Use with open for JSON files."},
        ],
        exercise={
            "description": "json.dump({\"a\":1}, f) with open.",
            "starter_code": (
                """
import json
# TODO with open("d.json", "w") as f:
# TODO     json.dump({"a": 1}, f)
""",
            ),
            "hints": "with open(\"d.json\", \"w\") as f:\n    json.dump({\"a\": 1}, f)",
            "expected_output": "(writes JSON)",
        },
        quiz={
            "question": "json.dump writes to?",
            "options": [
                "file",
                "string",
                "screen",
                "nothing",
            ],
            "correct": 0,
            "explanation": "json.dump writes to a file object; json.dumps to string.",
        },
        key_takeaways=[
            "json.dump to file",
            "with open",
            "file object",
        ],
            next_steps="Learn csv next.",
        ),
        _lesson(
            lesson_id="python-l16-19",
            theory=(
                "csv module: csv.reader, csv.writer for reading/writing CSV files.",
            ),
            analogy=(
                "CSV is like a spreadsheet in plain text \u2014 comma-separated values.",
            ),
            sections=[
            {
                "heading": "CSV module",
                "body": (
                    "import csv\nwith open(\"d.csv\", \"w\", newline=\"\") as f:\n    w = csv.writer(f)\n    w.writerow([\"a\", \"b\"])",
                ),
            },
        ],
        code_example=_code(
            """
import csv
with open("d.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["a", "b"])
""",
        ),
        common_mistakes=[
            {"mistake": 
"Extra blank lines on Windows", "fix": 
"Use newline=\"\" when writing CSV."},
        ],
        exercise={
            "description": "csv.writer, writerow([\"a\",\"b\"]).",
            "starter_code": (
                """
import csv
# TODO with open("d.csv", "w", newline="") as f:
# TODO     w = csv.writer(f)
# TODO     w.writerow(["a", "b"])
""",
            ),
            "hints": "with open(\"d.csv\", \"w\", newline=\"\") as f:\n    w = csv.writer(f)\n    w.writerow([\"a\", \"b\"])",
            "expected_output": "(writes CSV row)",
        },
        quiz={
            "question": "csv newline=\"\"?",
            "options": [
                "prevents blank lines",
                "adds blank lines",
                "required always",
                "never",
            ],
            "correct": 0,
            "explanation": "newline=\"\" prevents extra blank lines on Windows.",
        },
        key_takeaways=[
            "csv.reader/csv.writer",
            "newline=\"\" for writing",
            "import csv",
        ],
            next_steps="Learn sqlite3 next.",
        ),
        _lesson(
            lesson_id="python-l16-20",
            theory=(
                "sqlite3: built-in SQL database. sqlite3.connect(), cursor.execute(), fetchall().",
            ),
            analogy=(
                "sqlite3 is like a lightweight database in a file.",
            ),
            sections=[
            {
                "heading": "sqlite3",
                "body": (
                    "import sqlite3\nconn = sqlite3.connect(\":memory:\")\nconn.execute(\"CREATE TABLE t(x)\")",
                ),
            },
        ],
        code_example=_code(
            """
import sqlite3
conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE t(x)")
""",
        ),
        common_mistakes=[
            {"mistake": 
"Not committing changes", "fix": 
"conn.commit() after writes."},
        ],
        exercise={
            "description": "sqlite3 connect, execute CREATE TABLE.",
            "starter_code": (
                """
import sqlite3
# TODO conn = sqlite3.connect(":memory:")
# TODO conn.execute("CREATE TABLE t(x)")
""",
            ),
            "hints": "conn = sqlite3.connect(\":memory:\")\nconn.execute(\"CREATE TABLE t(x)\")",
            "expected_output": "(creates table)",
        },
        quiz={
            "question": "sqlite3 is?",
            "options": [
                "built-in SQL DB",
                "external DB",
                "file format",
                "nothing",
            ],
            "correct": 0,
            "explanation": "sqlite3 is Python's built-in SQL database library.",
        },
        key_takeaways=[
            "built-in SQL database",
            "connect/execute/fetchall",
            "commit after writes",
        ],
            next_steps="Learn testing complete.",
        ),
        _lesson(
            lesson_id="python-l16-21",
            theory=(
                "pytest: simpler alternative to unittest. assert directly, auto-discovery test_*.py.",
            ),
            analogy=(
                "pytest is like unittest with less boilerplate.",
            ),
            sections=[
            {
                "heading": "pytest",
                "body": (
                    "def test_add():\n    assert 1 + 1 == 2",
                ),
            },
        ],
        code_example=_code(
            """
def test_add():
    assert 1 + 1 == 2
""",
        ),
        common_mistakes=[
            {"mistake": 
"Using assert in production", "fix": 
"Use assert only in tests."},
        ],
        exercise={
            "description": "def test_add(): assert 1 + 1 == 2.",
            "starter_code": (
                """
def test_add():
    # TODO assert 1 + 1 == 2
""",
            ),
            "hints": "assert 1 + 1 == 2",
            "expected_output": "(test defined)",
        },
        quiz={
            "question": "pytest discovers?",
            "options": [
                "test_*.py files",
                "all .py files",
                "nothing",
                "tests/",
            ],
            "correct": 0,
            "explanation": "pytest auto-discovers test_*.py files.",
        },
        key_takeaways=[
            "assert directly",
            "test_*.py discovery",
            "less boilerplate",
        ],
            next_steps="Python complete.",
        ),
        _lesson(
            lesson_id="python-l17-01",
            theory=(
                "__slots__ declares allowed attributes, saving memory and preventing arbitrary attributes.",
            ),
            analogy=(
                "__slots__ is like a fixed guest list \u2014 only listed attributes allowed.",
            ),
            sections=[
            {
                "heading": "__slots__",
                "body": (
                    "class Point:\n    __slots__ = [\"x\", \"y\"]",
                ),
            },
        ],
        code_example=_code(
            """
class Point:
    __slots__ = ["x", "y"]
p = Point()
p.x = 1
""",
        ),
        common_mistakes=[
            {"mistake": 
"Adding attributes not in __slots__", "fix": 
"Only __slots__ attributes permitted."},
        ],
        exercise={
            "description": "class Point __slots__ [x y], p=Point(), p.x=1.",
            "starter_code": (
                """
class Point:
    # TODO __slots__ = ["x", "y"]
p = Point()
p.x = 1
""",
            ),
            "hints": "__slots__ = [\"x\", \"y\"]",
            "expected_output": "(allows x, y)",
        },
        quiz={
            "question": "__slots__ does?",
            "options": [
                "restricts attributes",
                "adds methods",
                "deletes class",
                "nothing",
            ],
            "correct": 0,
            "explanation": "__slots__ restricts which attributes instances can have.",
        },
        key_takeaways=[
            "restricts attributes",
            "saves memory",
            "prevents arbitrary attrs",
        ],
            next_steps="Learn MRO next.",
        ),
        _lesson(
            lesson_id="python-l17-02",
            theory=(
                "Method Resolution Order (MRO): the order Python searches for methods in inheritance. cls.__mro__.",
            ),
            analogy=(
                "MRO is like a search path for finding methods in the class hierarchy.",
            ),
            sections=[
            {
                "heading": "MRO",
                "body": (
                    "class A: pass\nclass B(A): pass\nprint(B.__mro__)",
                ),
            },
        ],
        code_example=_code(
            """
class A: pass
class B(A): pass
print(B.__mro__)
""",
        ),
        common_mistakes=[
            {"mistake": 
"Assuming left-to-right only", "fix": 
"MRO uses C3 linearization, not simple left-to-right."},
        ],
        exercise={
            "description": "class A pass, class B(A) pass, print B.__mro__.",
            "starter_code": (
                """
class A: pass
class B(A): pass
# TODO print(B.__mro__)
""",
            ),
            "hints": "print(B.__mro__)",
            "expected_output": "(<class 'B'>, <class 'A'>, <class 'object'>)",
        },
        quiz={
            "question": "MRO uses?",
            "options": [
                "C3 linearization",
                "left-to-right only",
                "random",
                "depth-first",
            ],
            "correct": 0,
            "explanation": "Python uses C3 linearization for MRO.",
        },
        key_takeaways=[
            "cls.__mro__",
            "C3 linearization",
            "inheritance search order",
        ],
            next_steps="Learn super next.",
        ),
        _lesson(
            lesson_id="python-l17-03",
            theory=(
                "super() calls the next class in MRO, useful in cooperative multiple inheritance.",
            ),
            analogy=(
                "super() is like passing the baton to the next class in line.",
            ),
            sections=[
            {
                "heading": "super()",
                "body": (
                    "class B(A):\n    def method(self):\n        super().method()\n        print(\"B\")",
                ),
            },
        ],
        code_example=_code(
            """
class A:
    def method(self): print("A")
class B(A):
    def method(self):
        super().method()
        print("B")
""",
        ),
        common_mistakes=[
            {"mistake": 
"Forgetting super() in cooperative inheritance", "fix": 
"Call super() to continue the MRO chain."},
        ],
        exercise={
            "description": "class B(A) method super().method() print B.",
            "starter_code": (
                """
class A:
    def method(self): print("A")
class B(A):
    # TODO def method(self):
# TODO     super().method()
# TODO     print("B")
""",
            ),
            "hints": "super().method()\nprint(\"B\")",
            "expected_output": "A\nB",
        },
        quiz={
            "question": "super() calls?",
            "options": [
                "next in MRO",
                "parent only",
                "itself",
                "nothing",
            ],
            "correct": 0,
            "explanation": "super() calls the next class in MRO.",
        },
        key_takeaways=[
            "next class in MRO",
            "cooperative inheritance",
            "continue chain",
        ],
            next_steps="Learn descriptors next.",
        ),
        _lesson(
            lesson_id="python-l17-04",
            theory=(
                "Descriptors: __get__, __set__, __delete__ control attribute access. @property uses descriptors.",
            ),
            analogy=(
                "Descriptors are like attributes with custom access logic.",
            ),
            sections=[
            {
                "heading": "Descriptors",
                "body": (
                    "class Desc:\n    def __get__(self, obj, cls): return obj._val",
                ),
            },
        ],
        code_example=_code(
            """
class Desc:
    def __get__(self, obj, cls): return obj._val
""",
        ),
        common_mistakes=[
            {"mistake": 
"Implementing only __get__", "fix": 
"Descriptors can implement __get__, __set__, __delete__."},
        ],
        exercise={
            "description": "class Desc __get__ returns obj._val.",
            "starter_code": (
                """
class Desc:
    # TODO def __get__(self, obj, cls):
# TODO     return obj._val
""",
            ),
            "hints": "def __get__(self, obj, cls): return obj._val",
            "expected_output": "(descriptor defined)",
        },
        quiz={
            "question": "Descriptors control?",
            "options": [
                "attribute access",
                "method calls",
                "class creation",
                "nothing",
            ],
            "correct": 0,
            "explanation": "Descriptors control attribute access (__get__/__set__/__delete__).",
        },
        key_takeaways=[
            "__get__/__set__/__delete__",
            "@property uses descriptors",
            "attribute access control",
        ],
            next_steps="Learn metaclasses next.",
        ),
        _lesson(
            lesson_id="python-l17-05",
            theory=(
                "Metaclasses: class MyMeta(type): ... controls class creation. class MyClass(metaclass=MyMeta).",
            ),
            analogy=(
                "Metaclasses are like classes for classes \u2014 they create classes.",
            ),
            sections=[
            {
                "heading": "Metaclasses",
                "body": (
                    "class MyMeta(type):\n    pass\nclass MyClass(metaclass=MyMeta):\n    pass",
                ),
            },
        ],
        code_example=_code(
            """
class MyMeta(type): pass
class MyClass(metaclass=MyMeta): pass
""",
        ),
        common_mistakes=[
            {"mistake": 
"Overusing metaclasses", "fix": 
"Prefer simpler solutions; metaclasses are advanced."},
        ],
        exercise={
            "description": "class MyMeta(type), class MyClass(metaclass=MyMeta).",
            "starter_code": (
                """
class MyMeta(type): pass
# TODO class MyClass(metaclass=MyMeta): pass
""",
            ),
            "hints": "class MyClass(metaclass=MyMeta): pass",
            "expected_output": "(metaclass class created)",
        },
        quiz={
            "question": "Metaclass is subclass of?",
            "options": [
                "type",
                "object",
                "class",
                "nothing",
            ],
            "correct": 0,
            "explanation": "Metaclasses inherit from type.",
        },
        key_takeaways=[
            "classes for classes",
            "inherits from type",
            "advanced use",
        ],
            next_steps="Learn contextlib complete.",
        ),
        _lesson(
            lesson_id="python-l17-06",
            theory=(
                "The Python data model: __len__, __getitem__, __setitem__, __iter__ make objects behave like built-ins.",
            ),
            analogy=(
                "Data model methods are like interfaces \u2014 implement them to act like lists, dicts, etc.",
            ),
            sections=[
            {
                "heading": "Data model",
                "body": (
                    "class MyList:\n    def __len__(self): return 0\n    def __getitem__(self, i): return self.data[i]",
                ),
            },
        ],
        code_example=_code(
            """
class MyList:
    def __init__(self): self.data = [1, 2, 3]
    def __len__(self): return len(self.data)
    def __getitem__(self, i): return self.data[i]
""",
        ),
        common_mistakes=[
            {"mistake": 
"Implementing only some methods", "fix": 
"Implement the full protocol for expected behavior."},
        ],
        exercise={
            "description": "class MyList __init__ __len__ __getitem__.",
            "starter_code": (
                """
class MyList:
    def __init__(self): self.data = [1, 2, 3]
    # TODO def __len__(self): return len(self.data)
    # TODO def __getitem__(self, i): return self.data[i]
""",
            ),
            "hints": "return len(self.data)\nreturn self.data[i]",
            "expected_output": "(data model class)",
        },
        quiz={
            "question": "Data model methods?",
            "options": [
                "__len__, __getitem__",
                "only __init__",
                "only __str__",
                "nothing",
            ],
            "correct": 0,
            "explanation": "Implement __len__, __getitem__, etc. to mimic built-ins.",
        },
        key_takeaways=[
            "__len__, __getitem__, __iter__",
            "mimic built-ins",
            "full protocol",
        ],
            next_steps="Learn modules complete.",
        ),
        _lesson(
            lesson_id="python-l17-07",
            theory=(
                "if __name__ == \"__main__\": guard lets a file be both importable and runnable as a script.",
            ),
            analogy=(
                "__main__ guard is like a door \u2014 code runs only when executed directly.",
            ),
            sections=[
            {
                "heading": "__main__ guard",
                "body": (
                    "def main():\n    print(\"hello\")\nif __name__ == \"__main__\":\n    main()",
                ),
            },
        ],
        code_example=_code(
            """
def main():
    print("hello")
if __name__ == "__main__":
    main()
""",
        ),
        common_mistakes=[
            {"mistake": 
"Calling main on import", "fix": 
"Guard main with __name__ check."},
        ],
        exercise={
            "description": "def main print hello, if __name__ guard main.",
            "starter_code": (
                """
def main():
    # TODO print("hello")
# TODO if __name__ == "__main__":
# TODO     main()
""",
            ),
            "hints": "print(\"hello\")\nif __name__ == \"__main__\":\n    main()",
            "expected_output": "(guard defined)",
        },
        quiz={
            "question": "__name__ == \"__main__\"?",
            "options": [
                "run directly",
                "imported",
                "always",
                "never",
            ],
            "correct": 0,
            "explanation": "True only when the file is executed directly.",
        },
        key_takeaways=[
            "run directly vs imported",
            "guard main",
            "reusable modules",
        ],
            next_steps="Learn Python complete.",
        ),
        _lesson(
            lesson_id="python-l17-08",
            theory=(
                "Python recap: dynamic typing, rich stdlib, comprehensions, OOP, decorators, generators, context managers.",
            ),
            analogy=(
                "Python is like a Swiss Army knife \u2014 versatile and readable.",
            ),
            sections=[
            {
                "heading": "Python recap",
                "body": (
                    "print(\"Python mastered\")",
                ),
            },
        ],
        code_example=_code(
            """
print("Python mastered")
""",
        ),
        common_mistakes=[
            {"mistake": 
"Trying to learn everything at once", "fix": 
"Build projects to solidify knowledge."},
        ],
        exercise={
            "description": "print Python mastered.",
            "starter_code": (
                """
# TODO print("Python mastered")
""",
            ),
            "hints": "print(\"Python mastered\")",
            "expected_output": "Python mastered",
        },
        quiz={
            "question": "Python is?",
            "options": [
                "versatile and readable",
                "only for web",
                "only for data",
                "compiled",
            ],
            "correct": 0,
            "explanation": "Python is a general-purpose, readable, versatile language.",
        },
        key_takeaways=[
            "general-purpose",
            "readable",
            "build projects",
        ],
            next_steps="Python complete.",
        ),    ]))
