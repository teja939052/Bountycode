"""Generate Python batch2 lessons (71 lessons to reach 100)."""
import os, json

BACKEND_DATA = "D:\\Project-Fremen\\backend\\app\\data"

HEADER = '''"""Hand-crafted lesson content for Python batch2.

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
'''

FOOTER = '''    ]))
'''


def render_lesson(l):
    p = []
    p.append('        _lesson(')
    p.append(f'            lesson_id={json.dumps(l["lesson_id"])},')
    p.append("            theory=(")
    p.append(f'                {json.dumps(l["theory"])},')
    p.append("            ),")
    p.append("            analogy=(")
    p.append(f'                {json.dumps(l["analogy"])},')
    p.append("            ),")
    p.append("            sections=[")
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
        p.append('            """')
        p.append(l["code_example"].rstrip("\n"))
        p.append('""",')
        p.append("        ),")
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
        p.append('            "starter_code": (')
        p.append('                """')
        p.append(ex["starter_code"].rstrip("\n"))
        p.append('""",')
        p.append("            ),")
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
    p.append("        ),")
    return "\n".join(p)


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

PY = []

PY.append(mk("python-l04-06",
    "Python variables are names bound to objects, not boxes holding values. "
    "Dynamic typing — the same name can refer to different types over time.",
    "A Python variable is like a sticky note you stick on different objects.",
    "Variables and dynamic typing",
    "x = 10\nx = \"hello\"  # same name, now a string",
    'x = 10\nprint(x)\nx = "hello"\nprint(x)',
    "Assuming variables have fixed types", "Python variables can refer to any object type.",
    "x=10, print, x=\"hello\", print.",
    'x = 10\n# TODO print(x)\n# TODO x = "hello"\n# TODO print(x)',
    'print(x)\nx = "hello"\nprint(x)',
    "10\nhello",
    {"question": "Python typing is?", "options": ["dynamic", "static", "fixed", "strict"], "correct": 0,
     "explanation": "Python is dynamically typed."},
    ["names bound to objects", "dynamic typing", "same name, different types"],
    "Learn data types next."))

PY.append(mk("python-l04-07",
    "Core types: int, float, str, bool. type(x) shows the type. str(), int(), float() convert.",
    "Types are like categories of data — numbers, text, true/false.",
    "Core data types",
    "type(42)  # int\ntype(\"hi\")  # str\nint(\"3\")  # 3",
    'print(type(42))\nprint(type("hello"))\nprint(int("3"))',
    "Converting invalid strings", "int(\"abc\") raises ValueError.",
    "print type(42), type(\"hello\"), int(\"3\").",
    'print(type(42))\n# TODO print(type("hello"))\n# TODO print(int("3"))',
    'print(type("hello"))\nprint(int("3"))',
    "<class 'int'>\n<class 'str'>\n3",
    {"question": "type(42) is?", "options": ["int", "str", "float", "bool"], "correct": 0,
     "explanation": "type(42) is <class 'int'>."},
    ["int, float, str, bool", "type(x) shows type", "str()/int()/float() convert"],
    "Learn operators next."))

PY.append(mk("python-l04-08",
    "Arithmetic operators: +, -, *, /, // (floor), % (modulo), ** (power). "
    "/ always returns float, // returns int.",
    "Operators are like math symbols — each does a specific calculation.",
    "Arithmetic operators",
    "7 / 2   # 3.5\n7 // 2  # 3\n7 % 2   # 1\n2 ** 3  # 8",
    'print(7 / 2)\nprint(7 // 2)\nprint(7 % 2)\nprint(2 ** 3)',
    "Confusing / with //", "/ is true division (float), // is floor division (int).",
    "print 7/2, 7//2, 7%2, 2**3.",
    'print(7 / 2)\n# TODO print(7 // 2)\n# TODO print(7 % 2)\n# TODO print(2 ** 3)',
    'print(7 // 2)\nprint(7 % 2)\nprint(2 ** 3)',
    "3.5\n3\n1\n8",
    {"question": "7 // 2 is?", "options": ["3", "3.5", "1", "4"], "correct": 0,
     "explanation": "7 // 2 is floor division = 3."},
    ["+ - * / // % **", "/ float, // int", "** power"],
    "Learn conditions next."))

PY.append(mk("python-l05-06",
    "if / elif / else branches. Indentation (4 spaces) defines blocks — no braces.",
    "Conditions are like forks in the road — pick one path based on a test.",
    "if/elif/else",
    "if x > 0: print(\"positive\")\nelif x < 0: print(\"negative\")\nelse: print(\"zero\")",
    'x = 5\nif x > 0:\n    print("positive")\nelif x < 0:\n    print("negative")\nelse:\n    print("zero")',
    "Mixing tabs and spaces", "Use 4 spaces consistently for indentation.",
    "x=5, if/elif/else print sign.",
    'x = 5\nif x > 0:\n    # TODO\nelif x < 0:\n    # TODO\nelse:\n    # TODO',
    'print("positive")\nprint("negative")\nprint("zero")',
    "positive",
    {"question": "Blocks use?", "options": ["indentation", "braces", "end", "parentheses"], "correct": 0,
     "explanation": "Python uses indentation for blocks."},
    ["if/elif/else", "indentation defines blocks", "no braces"],
    "Learn loops next."))

PY.append(mk("python-l05-07",
    "while loop repeats while a condition is true. for loop iterates over a sequence.",
    "Loops are like a record that keeps playing until stopped.",
    "while and for loops",
    "i = 0\nwhile i < 3:\n    print(i)\n    i += 1\nfor x in [1, 2, 3]:\n    print(x)",
    'i = 0\nwhile i < 3:\n    print(i)\n    i += 1\nfor x in [1, 2, 3]:\n    print(x)',
    "Infinite while loop", "Ensure the condition eventually becomes False.",
    "while i<3 print i, for x in [1,2,3] print x.",
    'i = 0\nwhile i < 3:\n    # TODO\n    # TODO i += 1\nfor x in [1, 2, 3]:\n    # TODO',
    'print(i)\ni += 1\nprint(x)',
    "0\n1\n2\n1\n2\n3",
    {"question": "for x in [...] iterates?", "options": ["each item", "indexes", "length", "nothing"], "correct": 0,
     "explanation": "for loops over each item in the sequence."},
    ["while repeats while true", "for iterates sequences", "indentation"],
    "Learn functions next."))

PY.append(mk("python-l05-08",
    "def name(params): defines a function. return sends a value back. "
    "Default args: def f(a, b=0).",
    "A function is like a recipe — defined once, used many times.",
    "Functions",
    "def greet(name):\n    return \"Hello, \" + name\nprint(greet(\"Ada\"))",
    'def greet(name):\n    return "Hello, " + name\nprint(greet("Ada"))',
    "Forgetting return", "Functions return None by default.",
    "def greet(name), return greeting, print greet(\"Ada\").",
    'def greet(name):\n    # TODO\nprint(greet("Ada"))',
    'return "Hello, " + name',
    "Hello, Ada",
    {"question": "Functions return by default?", "options": ["None", "0", "", "1"], "correct": 0,
     "explanation": "Functions return None if no return statement."},
    ["def defines function", "return sends value", "None default"],
    "Learn lists next."))

PY.append(mk("python-l06-06",
    "Lists are ordered, mutable sequences: [1, 2, 3]. Methods: append, insert, remove, pop, sort.",
    "A list is like a flexible array — add, remove, reorder items.",
    "Lists",
    "nums = [1, 2, 3]\nnums.append(4)\nnums.sort()\nprint(nums)",
    'nums = [1, 2, 3]\nnums.append(4)\nnums.sort()\nprint(nums)',
    "Modifying while iterating", "Iterate over a copy or use list comprehension.",
    "nums=[1,2,3], append 4, sort, print.",
    'nums = [1, 2, 3]\n# TODO nums.append(4)\n# TODO nums.sort()\n# TODO print(nums)',
    'nums.append(4)\nnums.sort()\nprint(nums)',
    "[1, 2, 3, 4]",
    {"question": "Lists are?", "options": ["mutable", "immutable", "fixed", "unordered"], "correct": 0,
     "explanation": "Lists can be changed after creation."},
    ["ordered mutable sequence", "append/insert/remove/pop/sort", "[] syntax"],
    "Learn dicts next."))

PY.append(mk("python-l06-07",
    "Dictionaries store key-value pairs: {\"a\": 1}. Access d[\"a\"], add d[\"b\"]=2. "
    "Keys must be immutable (str, int, tuple).",
    "A dict is like a real dictionary — look up definitions by word.",
    "Dictionaries",
    "d = {\"a\": 1, \"b\": 2}\nd[\"c\"] = 3\nprint(d[\"a\"])",
    'd = {"a": 1, "b": 2}\nd["c"] = 3\nprint(d["a"])',
    "Accessing missing key", "Use d.get(\"key\") to avoid KeyError.",
    "d={\"a\":1,\"b\":2}, d[\"c\"]=3, print d[\"a\"].",
    'd = {"a": 1, "b": 2}\n# TODO d["c"] = 3\n# TODO print(d["a"])',
    'd["c"] = 3\nprint(d["a"])',
    "1",
    {"question": "dict keys must be?", "options": ["immutable", "mutable", "strings only", "ints only"], "correct": 0,
     "explanation": "Dict keys must be hashable (immutable)."},
    ["key-value pairs", "d[key] access", "keys immutable"],
    "Learn strings next."))

PY.append(mk("python-l06-08",
    "Strings are immutable sequences. Methods: .upper(), .lower(), .strip(), .split(), .join().",
    "Strings are like text that can't be changed — create new ones instead.",
    "String methods",
    "s = \" hello \"\nprint(s.strip().upper())  # HELLO",
    's = " hello "\nprint(s.strip().upper())',
    "Trying to change a character", "Strings are immutable — create a new string.",
    "s=\" hello \", print s.strip().upper().",
    's = " hello "\n# TODO print(s.strip().upper())',
    'print(s.strip().upper())',
    "HELLO",
    {"question": "Strings are?", "options": ["immutable", "mutable", "fixed", "ordered only"], "correct": 0,
     "explanation": "Strings cannot be modified in place."},
    [".upper/.lower/.strip/.split/.join", "immutable", "create new strings"],
    "Learn tuples next."))

PY.append(mk("python-l06-09",
    "Tuples are immutable sequences: (1, 2, 3) or 1, 2, 3. Faster than lists, usable as dict keys.",
    "A tuple is like a sealed package — contents can't change.",
    "Tuples",
    "t = (1, 2, 3)\nprint(t[0])\nd = {t: \"value\"}",
    't = (1, 2, 3)\nprint(t[0])\nd = {t: "value"}',
    "Trying to modify a tuple", "Tuples are immutable — use a list if you need changes.",
    "t=(1,2,3), print t[0], use t as dict key.",
    't = (1, 2, 3)\n# TODO print(t[0])\n# TODO d = {t: "value"}',
    'print(t[0])\nd = {t: "value"}',
    "1",
    {"question": "Tuples are?", "options": ["immutable", "mutable", "growable", "unordered"], "correct": 0,
     "explanation": "Tuples cannot be changed after creation."},
    ["immutable sequence", "usable as dict keys", "() syntax"],
    "Learn sets next."))

PY.append(mk("python-l06-10",
    "Sets store unique elements: {1, 2, 3}. Methods: add, remove, union, intersection.",
    "A set is like a collection with no duplicates.",
    "Sets",
    "s = {1, 2, 3}\ns.add(3)\nprint(s)  # {1, 2, 3}",
    's = {1, 2, 3}\ns.add(3)\nprint(s)',
    "Assuming add allows duplicates", "Sets keep only unique elements.",
    "s={1,2,3}, add 3, print s.",
    's = {1, 2, 3}\n# TODO s.add(3)\n# TODO print(s)',
    's.add(3)\nprint(s)',
    "{1, 2, 3}",
    {"question": "Sets allow duplicates?", "options": ["no", "yes", "only ints", "always"], "correct": 0,
     "explanation": "Sets store unique elements only."},
    ["unique elements", "add/remove/union/intersection", "{} syntax"],
    "Learn file I/O next."))

PY.append(mk("python-l07-06",
    "with open(...) as f: opens a file and auto-closes it. f.read(), f.write(), f.readline().",
    "with is like a context that cleans up after itself.",
    "File I/O with with",
    "with open(\"data.txt\", \"w\") as f:\n    f.write(\"hello\")",
    'with open("data.txt", "w") as f:\n    f.write("hello")',
    "Forgetting to close files", "with closes automatically even on error.",
    "with open write \"hello\" to data.txt.",
    'with open("data.txt", "w") as f:\n    # TODO f.write("hello")',
    'f.write("hello")',
    "(writes hello)",
    {"question": "with statement does?", "options": ["auto-closes", "opens twice", "deletes", "nothing"], "correct": 0,
     "explanation": "with ensures the file is closed."},
    ["with open auto-closes", "read/write methods", "safe on error"],
    "Learn exceptions next."))

PY.append(mk("python-l07-07",
    "try / except / else / finally handle errors. try runs, except catches, else runs if no error, "
    "finally always runs.",
    "Exceptions are like safety nets — catch problems before they crash.",
    "try/except/else/finally",
    "try:\n    x = 1 / 0\nexcept ZeroDivisionError:\n    print(\"error\")",
    'try:\n    x = 1 / 0\nexcept ZeroDivisionError:\n    print("error")',
    "Catching too broad (except:)", "Catch specific exceptions.",
    "try x=1/0, except ZeroDivisionError print error.",
    'try:\n    x = 1 / 0\n# TODO except ZeroDivisionError:\n# TODO     print("error")',
    'except ZeroDivisionError:\n    print("error")',
    "error",
    {"question": "finally always?", "options": ["runs", "skips", "errors", "never"], "correct": 0,
     "explanation": "finally block always executes."},
    ["try/except/else/finally", "catch specific exceptions", "finally always runs"],
    "Learn OOP next."))

PY.append(mk("python-l07-08",
    "class Name: defines a class. __init__ is the constructor. self refers to the instance.",
    "A class is like a blueprint; self is \"this particular object\".",
    "Classes and __init__",
    "class Dog:\n    def __init__(self, name):\n        self.name = name\n    def bark(self):\n        return \"Woof\"\nd = Dog(\"Ada\")",
    'class Dog:\n    def __init__(self, name):\n        self.name = name\n    def bark(self):\n        return "Woof"\nd = Dog("Ada")',
    "Forgetting self parameter", "self must be first param in instance methods.",
    "class Dog __init__(self,name) self.name=name, bark, d=Dog(\"Ada\").",
    'class Dog:\n    def __init__(self, name):\n        # TODO self.name = name\n    def bark(self):\n        # TODO return "Woof"\nd = Dog("Ada")',
    'self.name = name\nreturn "Woof"',
    "(creates Dog Ada)",
    {"question": "self refers to?", "options": ["the instance", "the class", "the module", "nothing"], "correct": 0,
     "explanation": "self is the instance being worked on."},
    ["class blueprint", "__init__ constructor", "self = instance"],
    "Learn inheritance next."))

PY.append(mk("python-l07-09",
    "Inheritance: class Child(Parent). Child inherits Parent's methods and can override them. "
    "super() calls Parent's method.",
    "Inheritance is like a child building on a parent's foundation.",
    "Inheritance",
    "class Animal: def speak(self): return \"sound\"\nclass Dog(Animal): def speak(self): return \"bark\"",
    'class Animal:\n    def speak(self):\n        return "sound"\nclass Dog(Animal):\n    def speak(self):\n        return "bark"',
    "Forgetting super()", "Use super() to extend parent behavior.",
    "class Animal speak, class Dog(Animal) override speak.",
    'class Animal:\n    def speak(self):\n        return "sound"\nclass Dog(Animal):\n    # TODO def speak(self):\n# TODO     return "bark"',
    'def speak(self):\n    return "bark"',
    "(creates Dog, speak=bark)",
    {"question": "super() calls?", "options": ["parent method", "child method", "static method", "nothing"], "correct": 0,
     "explanation": "super() calls the parent class method."},
    ["class Child(Parent)", "override methods", "super() for parent"],
    "Learn modules next."))

PY.append(mk("python-l08-06",
    "import module brings in a module. import math; math.sqrt(16). from module import name imports one.",
    "Modules are like toolboxes you bring into your program.",
    "Modules",
    "import math\nprint(math.sqrt(16))  # 4.0",
    'import math\nprint(math.sqrt(16))',
    "Circular imports", "Restructure to avoid modules importing each other.",
    "import math, print math.sqrt(16).",
    'import math\n# TODO print(math.sqrt(16))',
    'print(math.sqrt(16))',
    "4.0",
    {"question": "import math then use?", "options": ["math.sqrt", "sqrt", "math.sqrt()", "sqrt()"], "correct": 2,
     "explanation": "After import math, use math.sqrt()."},
    ["import module", "module.name access", "avoid circular imports"],
    "Learn comprehensions next."))

PY.append(mk("python-l08-07",
    "List comprehensions: [x*2 for x in nums]. Compact way to build lists.",
    "Comprehensions are like assembly lines — transform items into a new list.",
    "List comprehensions",
    "nums = [1, 2, 3]\ndoubled = [x * 2 for x in nums]",
    'nums = [1, 2, 3]\ndoubled = [x * 2 for x in nums]\nprint(doubled)',
    "Complex logic in comprehension", "Keep comprehensions readable; use loops for complex logic.",
    "nums=[1,2,3], doubled=[x*2 for x in nums], print.",
    'nums = [1, 2, 3]\n# TODO doubled = [x * 2 for x in nums]\n# TODO print(doubled)',
    'doubled = [x * 2 for x in nums]\nprint(doubled)',
    "[2, 4, 6]",
    {"question": "Comprehension builds?", "options": ["a new list", "a tuple", "a set", "nothing"], "correct": 0,
     "explanation": "List comprehensions build lists."},
    ["[expr for item in iterable]", "compact list building", "readable"],
    "Learn slicing next."))

PY.append(mk("python-l08-08",
    "Slicing: seq[start:stop:step]. seq[::-1] reverses. Negative indexes count from end.",
    "Slicing is like cutting a portion of a sequence.",
    "Slicing",
    "s = \"hello\"\nprint(s[1:4])  # ell\nprint(s[::-1])  # olleh",
    's = "hello"\nprint(s[1:4])\nprint(s[::-1])',
    "Off-by-one in stop", "stop index is exclusive.",
    "s=\"hello\", print s[1:4], s[::-1].",
    's = "hello"\n# TODO print(s[1:4])\n# TODO print(s[::-1])',
    'print(s[1:4])\nprint(s[::-1])',
    "ell\nolleh",
    {"question": "s[::-1] does?", "options": ["reverses", "sorts", "copies", "deletes"], "correct": 0,
     "explanation": "Step -1 reverses the sequence."},
    ["seq[start:stop:step]", "stop exclusive", "[::-1] reverses"],
    "Learn args next."))

PY.append(mk("python-l09-06",
    "def f(*args, **kwargs): collects extra positional args into a tuple, keyword args into a dict.",
    "*args/**kwargs are like catch-all bags for extra arguments.",
    "*args and **kwargs",
    "def f(*args):\n    return sum(args)\nprint(f(1, 2, 3))  # 6",
    'def f(*args):\n    return sum(args)\nprint(f(1, 2, 3))',
    "Confusing *args with **kwargs", "*args = positional tuple, **kwargs = keyword dict.",
    "def f(*args) return sum(args), print f(1,2,3).",
    'def f(*args):\n    # TODO return sum(args)\nprint(f(1, 2, 3))',
    'return sum(args)',
    "6",
    {"question": "*args collects?", "options": ["positional args", "keyword args", "both", "none"], "correct": 0,
     "explanation": "*args collects positional arguments into a tuple."},
    ["*args positional tuple", "**kwargs keyword dict", "flexible signatures"],
    "Learn generators next."))

PY.append(mk("python-l09-07",
    "Generators use yield to produce values lazily. def gen(): yield 1; yield 2.",
    "Generators are like a faucet — produce one value at a time, on demand.",
    "Generators",
    "def gen():\n    yield 1\n    yield 2\nprint(list(gen()))  # [1, 2]",
    'def gen():\n    yield 1\n    yield 2\nprint(list(gen()))',
    "Forgetting yield", "Use yield (not return) to make a generator.",
    "def gen yield 1 yield 2, print list(gen()).",
    'def gen():\n    # TODO yield 1\n    # TODO yield 2\nprint(list(gen()))',
    'yield 1\nyield 2',
    "[1, 2]",
    {"question": "yield makes?", "options": ["a generator", "a list", "a tuple", "nothing"], "correct": 0,
     "explanation": "yield turns a function into a generator."},
    ["yield produces values lazily", "list(gen()) materializes", "memory efficient"],
    "Learn decorators next."))

PY.append(mk("python-l09-08",
    "Decorators wrap functions: @decorator above def. @functools.wraps preserves metadata.",
    "Decorators are like gift wrap — they wrap a function with extra behavior.",
    "Decorators",
    "@property\ndef name(self):\n    return self._name",
    'from functools import wraps\ndef dec(f):\n    @wraps(f)\n    def wrapper(*a, **k):\n        print("before")\n        return f(*a, **k)\n    return wrapper',
    "Forgetting @wraps", "Use @wraps to preserve __name__ and docstring.",
    "def dec with @wraps wrapper, return wrapper.",
    'from functools import wraps\ndef dec(f):\n    # TODO @wraps(f)\n    # TODO def wrapper(*a, **k):\n    # TODO     print("before"); return f(*a, **k)\n    # TODO return wrapper',
    '@wraps(f)\ndef wrapper(*a, **k):\n    print("before")\n    return f(*a, **k)\nreturn wrapper',
    "(decorator defined)",
    {"question": "@wraps preserves?", "options": ["function metadata", "arguments", "return value", "nothing"], "correct": 0,
     "explanation": "@wraps copies __name__, __doc__, etc."},
    ["@decorator syntax", "@wraps preserves metadata", "wraps function"],
    "Learn context managers next."))

PY.append(mk("python-l10-06",
    "Context managers: with expression as var:. __enter__/__exit__ manage resources.",
    "Context managers are like setup/teardown that happen automatically.",
    "Context managers",
    "with open(\"f.txt\") as f:\n    data = f.read()",
    'with open("f.txt") as f:\n    data = f.read()',
    "Not using context manager", "Always use with for files/locks.",
    "with open read data.",
    'with open("f.txt") as f:\n    # TODO data = f.read()',
    'data = f.read()',
    "(reads file)",
    {"question": "Context manager does?", "options": ["setup/teardown", "loops", "calculates", "stores"], "correct": 0,
     "explanation": "Manages resource setup and teardown."},
    ["with expression as var", "__enter__/__exit__", "automatic cleanup"],
    "Learn JSON next."))

PY.append(mk("python-l10-07",
    "json module: json.dumps(obj) to string, json.loads(s) from string, "
    "json.dump/load with files.",
    "JSON is like a universal data format everyone understands.",
    "JSON serialization",
    "import json\ns = json.dumps({\"a\": 1})\nobj = json.loads(s)",
    'import json\ns = json.dumps({"a": 1})\nprint(json.loads(s))',
    "Serializing non-JSON types", "JSON supports str, int, float, bool, None, list, dict.",
    "import json, s=json.dumps({\"a\":1}), print json.loads(s).",
    'import json\n# TODO s = json.dumps({"a": 1})\n# TODO print(json.loads(s))',
    's = json.dumps({"a": 1})\nprint(json.loads(s))',
    "{'a': 1}",
    {"question": "json.dumps does?", "options": ["object to string", "string to object", "saves file", "deletes"], "correct": 0,
     "explanation": "dumps serializes object to JSON string."},
    ["json.dumps/loads", "json.dump/load for files", "common types only"],
    "Learn dates next."))

PY.append(mk("python-l10-08",
    "datetime module: datetime.now(), date.today(), timedelta for date math.",
    "datetime is like a clock and calendar for your program.",
    "datetime",
    "from datetime import datetime\nprint(datetime.now())",
    'from datetime import datetime\nprint(datetime.now())',
    "Confusing date and datetime", "date = day only, datetime = date + time.",
    "from datetime import datetime, print datetime.now().",
    'from datetime import datetime\n# TODO print(datetime.now())',
    'print(datetime.now())',
    "(current datetime)",
    {"question": "datetime.now() gives?", "options": ["date and time", "date only", "time only", "timestamp"], "correct": 0,
     "explanation": "datetime.now() returns current local date and time."},
    ["datetime.now()", "date vs datetime", "timedelta for math"],
    "Learn testing next."))

PY.append(mk("python-l11-06",
    "unittest module: class Test(unittest.TestCase), self.assertEqual(a, b). "
    "python -m unittest discovers tests.",
    "Tests are like quality checks — verify your code works.",
    "unittest",
    "import unittest\nclass T(unittest.TestCase):\n    def test_add(self):\n        self.assertEqual(1 + 1, 2)",
    'import unittest\nclass T(unittest.TestCase):\n    def test_add(self):\n        self.assertEqual(1 + 1, 2)',
    "Forgetting TestCase", "Inherit from unittest.TestCase.",
    "class T(TestCase) test_add assertEqual(1+1, 2).",
    'import unittest\nclass T(unittest.TestCase):\n    # TODO def test_add(self):\n    # TODO     self.assertEqual(1 + 1, 2)',
    'def test_add(self):\n    self.assertEqual(1 + 1, 2)',
    "(test defined)",
    {"question": "assertEqual checks?", "options": ["equality", "identity", "type", "truth"], "correct": 0,
     "explanation": "assertEqual checks two values are equal."},
    ["unittest.TestCase", "assertEqual", "python -m unittest"],
    "Learn pip next."))

PY.append(mk("python-l11-07",
    "pip installs packages: pip install requests. import requests uses it. "
    "virtualenv isolates project dependencies.",
    "pip is like an app store for Python libraries.",
    "pip and packages",
    "pip install requests\nimport requests",
    '# pip install requests\nimport requests\nr = requests.get("https://example.com")',
    "Installing globally", "Use virtual environments per project.",
    "pip install requests, import requests.",
    '# pip install requests\nimport requests\n# TODO r = requests.get(...)',
    'r = requests.get("https://example.com")',
    "(installs requests)",
    {"question": "pip does?", "options": ["installs packages", "runs code", "formats code", "deletes files"], "correct": 0,
     "explanation": "pip installs Python packages from PyPI."},
    ["pip install <package>", "import to use", "virtualenv isolates"],
    "Learn comprehensions advanced next."))

PY.append(mk("python-l11-08",
    "Dict/set comprehensions: {k: v for k, v in items}, {x for x in items}.",
    "Comprehensions build dicts and sets in one line.",
    "Dict/set comprehensions",
    "squares = {x: x*x for x in range(5)}\nprint(squares)  # {0:0, 1:1, 4:4, 9:9, 16:16}",
    'squares = {x: x * x for x in range(5)}\nprint(squares)',
    "Duplicate keys in dict comprehension", "Later keys overwrite earlier ones.",
    "squares={x:x*x for x in range(5)}, print.",
    'squares = {x: x * x for x in range(5)}\n# TODO print(squares)',
    'print(squares)',
    "{0: 0, 1: 1, 4: 4, 9: 9, 16: 16}",
    {"question": "Dict comprehension {k:v for...} builds?", "options": ["a dict", "a list", "a set", "a tuple"], "correct": 0,
     "explanation": "Builds a dictionary."},
    ["{k: v for k, v in items}", "{x for x in items}", "comprehensions"],
    "Python fundamentals complete."))

PY.append(mk("python-l12-06",
    "enumerate(iterable) yields (index, value). zip(*iterables) pairs elements.",
    "enumerate is like numbering items; zip is like pairing columns.",
    "enumerate and zip",
    "for i, x in enumerate([\"a\", \"b\"]):\n    print(i, x)",
    'for i, x in enumerate(["a", "b"]):\n    print(i, x)',
    "Starting index at 1 by default", "enumerate starts at 0 unless start= given.",
    "for i,x in enumerate([\"a\",\"b\"]) print i,x.",
    'for i, x in enumerate(["a", "b"]):\n    # TODO print(i, x)',
    'print(i, x)',
    "0 a\n1 b",
    {"question": "enumerate default start?", "options": ["0", "1", "2", "10"], "correct": 0,
     "explanation": "enumerate starts at index 0."},
    ["enumerate(index, value)", "zip pairs iterables", "start parameter"],
    "Learn any/all next."))

PY.append(mk("python-l12-07",
    "any(iterable) returns True if any item is truthy. all(iterable) if all are truthy.",
    "any/all are like quick yes/no checks on a collection.",
    "any and all",
    "any([False, True, False])  # True\nall([True, True])  # True",
    'print(any([False, True, False]))\nprint(all([True, True]))',
    "Confusing any with all", "any = at least one, all = every one.",
    "print any([False,True,False]), all([True,True]).",
    'print(any([False, True, False]))\n# TODO print(all([True, True]))',
    'print(all([True, True]))',
    "True\nTrue",
    {"question": "any returns True if?", "options": ["at least one truthy", "all truthy", "none truthy", "first truthy"], "correct": 0,
     "explanation": "any() is True if any element is truthy."},
    ["any = at least one", "all = every one", "short-circuit"],
    "Learn sorting next."))

PY.append(mk("python-l12-08",
    "sorted(iterable) returns a new sorted list. list.sort() sorts in place. "
    "key= for custom sort key.",
    "Sorting is like arranging items in order.",
    "Sorting",
    "nums = [3, 1, 2]\nprint(sorted(nums))  # [1, 2, 3]\nnums.sort()",
    'nums = [3, 1, 2]\nprint(sorted(nums))\nnums.sort()',
    "sort() returns None", "list.sort() sorts in place and returns None.",
    "nums=[3,1,2], print sorted(nums), nums.sort().",
    'nums = [3, 1, 2]\n# TODO print(sorted(nums))\n# TODO nums.sort()',
    'print(sorted(nums))\nnums.sort()',
    "[1, 2, 3]",
    {"question": "sorted() returns?", "options": ["new list", "None", "original list", "tuple"], "correct": 0,
     "explanation": "sorted() returns a new sorted list."},
    ["sorted() new list", "sort() in place", "key= custom key"],
    "Python fundamentals complete."))

PY.append(mk("python-l13-06",
    "Lambda: lambda x: x*2 creates anonymous function. "
    "Use with map, filter, sorted(key=).",
    "Lambdas are like throwaway functions — defined and used in one line.",
    "Lambda",
    "double = lambda x: x * 2\nprint(double(5))  # 10",
    'double = lambda x: x * 2\nprint(double(5))',
    "Complex logic in lambda", "Keep lambdas simple; use def for complex logic.",
    "double=lambda x:x*2, print double(5).",
    'double = lambda x: x * 2\n# TODO print(double(5))',
    'print(double(5))',
    "10",
    {"question": "lambda creates?", "options": ["anonymous function", "class", "module", "nothing"], "correct": 0,
     "explanation": "lambda creates an anonymous function."},
    ["lambda x: expr", "simple throwaway functions", "use def for complex"],
    "Python complete."))

PY.append(mk("python-l13-07",
    "map(func, iterable) applies func to each item. filter(func, iterable) keeps truthy items.",
    "map transforms; filter selects.",
    "map and filter",
    "list(map(lambda x: x*2, [1,2,3]))  # [2, 4, 6]",
    'print(list(map(lambda x: x * 2, [1, 2, 3])))',
    "map returns iterator", "Wrap in list() to materialize.",
    "list(map(lambda x:x*2, [1,2,3])).",
    'print(list(map(lambda x: x * 2, [1, 2, 3])))',
    '# TODO',
    "[2, 4, 6]",
    {"question": "map returns?", "options": ["iterator", "list", "tuple", "set"], "correct": 0,
     "explanation": "map returns a map iterator (lazy)."},
    ["map transforms", "filter selects", "list() materializes"],
    "Python complete."))

PY.append(mk("python-l13-08",
    "f-strings: f\"{name} is {age}\". Embed expressions directly in strings.",
    "f-strings are like fill-in-the-blank templates.",
    "f-strings",
    "name = \"Ada\"\nage = 30\nprint(f\"{name} is {age}\")",
    'name = "Ada"\nage = 30\nprint(f"{name} is {age}")',
    "Forgetting f prefix", "Prefix string with f for interpolation.",
    "name=\"Ada\", age=30, print f\"{name} is {age}\".",
    'name = "Ada"\nage = 30\n# TODO print(f"{name} is {age}")',
    'print(f"{name} is {age}")',
    "Ada is 30",
    {"question": "f-string prefix?", "options": ["f", "F", "both", "none"], "correct": 2,
     "explanation": "f or F prefix enables f-strings."},
    ["f\"{expr}\" interpolation", "f or F prefix", "readable formatting"],
    "Python complete."))

PY.append(mk("python-l14-06",
    "@classmethod takes the class (cls) as first argument; usable as alternate constructors. "
    "@staticmethod takes no class/instance.",
    "classmethod/staticmethod are like specialized tools for class-level operations.",
    "classmethod/staticmethod",
    "class D:\n    @classmethod\ndef from_str(cls, s): return cls(int(s))",
    'class D:\n    def __init__(self, v): self.v = v\n    @classmethod\n    def from_str(cls, s): return cls(int(s))\nprint(D.from_str("5").v)',
    "Calling classmethod on instance works but is confusing", "Use ClassName.method for classmethods.",
    "class D with __init__, classmethod from_str, print D.from_str(\"5\").v.",
    'class D:\n    def __init__(self, v): self.v = v\n    # TODO @classmethod\n    # TODO def from_str(cls, s): return cls(int(s))\nprint(D.from_str("5").v)',
    '@classmethod\ndef from_str(cls, s): return cls(int(s))',
    "5",
    {"question": "@classmethod first arg?", "options": ["cls", "self", "both", "none"], "correct": 0,
     "explanation": "@classmethod receives the class (cls)."},
    ["classmethod = cls", "staticmethod = no cls/self", "alternate constructors"],
    "Learn property next."))

PY.append(mk("python-l14-07",
    "@property makes a method accessible like an attribute: obj.name instead of obj.name().",
    "property is like a computed attribute — looks like data, runs code.",
    "property",
    "class C:\n    @property\ndef name(self): return self._name",
    'class C:\n    def __init__(self, n): self._name = n\n    @property\n    def name(self): return self._name\nc = C("Ada"); print(c.name)',
    "Setting property without setter raises", "Add @name.setter to allow assignment.",
    "class C with @property name, c=C(\"Ada\"), print c.name.",
    'class C:\n    def __init__(self, n): self._name = n\n    # TODO @property\n    # TODO def name(self): return self._name\nc = C("Ada"); print(c.name)',
    '@property\ndef name(self): return self._name',
    "Ada",
    {"question": "property makes method like?", "options": ["attribute", "method", "class", "module"], "correct": 0,
     "explanation": "@property exposes a method as an attribute."},
    ["@property = computed attribute", "obj.name not obj.name()", "add .setter for writing"],
    "Learn regex next."))

PY.append(mk("python-l14-08",
    "re module: re.search(pattern, text) finds first match; re.findall returns all matches.",
    "Regex is like a search pattern for text — find patterns, not exact strings.",
    "Regular expressions",
    "import re\nre.search(r\"\\d+\", \"abc123\").group()  # 123",
    'import re\nprint(re.search(r"\\d+", "abc123").group())',
    "Forgetting raw string r\"\"", "Use r\"...\" so backslashes aren't escaped.",
    "import re, re.search(r\"\\d+\", \"abc123\").group().",
    'import re\n# TODO print(re.search(r"\\d+", "abc123").group())',
    'print(re.search(r"\\d+", "abc123").group())',
    "123",
    {"question": "re.search returns?", "options": ["match object or None", "list", "bool", "string"], "correct": 0,
     "explanation": "re.search returns a match object or None."},
    ["re.search/re.findall", "use raw strings r\"\"", "group() gets matched text"],
    "Learn pathlib next."))

PY.append(mk("python-l14-09",
    "pathlib.Path: Path(\"file.txt\").exists(), .read_text(), .write_text(), / for joining paths.",
    "pathlib is like a modern file system API — object-oriented paths.",
    "pathlib",
    "from pathlib import Path\np = Path(\"file.txt\")\nprint(p.exists())",
    'from pathlib import Path\np = Path("file.txt")\nprint(p.exists())',
    "Mixing os.path and pathlib", "Stick to pathlib for new code.",
    "from pathlib import Path, p=Path(\"file.txt\"), print p.exists().",
    'from pathlib import Path\np = Path("file.txt")\n# TODO print(p.exists())',
    'print(p.exists())',
    "False",
    {"question": "pathlib path join?", "options": ["p / \"sub\"", "p + \"sub\"", "p.join()", "p.append()"], "correct": 0,
     "explanation": "Path supports / operator to join paths."},
    ["Path object", "exists/read_text/write_text", "/ joins paths"],
    "Learn collections next."))

PY.append(mk("python-l14-10",
    "collections.Counter counts elements: Counter([1,2,2,3]) -> {2: 2, 1: 1, 3: 1}. "
    "most_common(n) returns top n.",
    "Counter is like a tally counter — counts how many of each item.",
    "collections.Counter",
    "from collections import Counter\nCounter([1, 2, 2, 3]).most_common(1)  # [(2, 2)]",
    'from collections import Counter\nprint(Counter([1, 2, 2, 3]).most_common(1))',
    "Counter on unhashable items", "Items must be hashable (like dict keys).",
    "Counter([1,2,2,3]).most_common(1).",
    'from collections import Counter\n# TODO print(Counter([1, 2, 2, 3]).most_common(1))',
    'print(Counter([1, 2, 2, 3]).most_common(1))',
    "[(2, 2)]",
    {"question": "Counter counts?", "options": ["element frequencies", "list length", "unique items", "nothing"], "correct": 0,
     "explanation": "Counter counts how many times each element appears."},
    ["element frequencies", "most_common(n)", "hashable items"],
    "Learn deque next."))

PY.append(mk("python-l14-11",
    "collections.deque is a double-ended list: append/appendleft, pop/popleft, O(1) both ends.",
    "deque is like a line where you can enter/leave both ends efficiently.",
    "collections.deque",
    "from collections import deque\nd = deque([1, 2])\nd.appendleft(0)\nprint(d.popleft())  # 0",
    'from collections import deque\nd = deque([1, 2])\nd.appendleft(0)\nprint(d.popleft())',
    "Index access is slow", "deque is O(n) for random access; use list for indexing.",
    "deque([1,2]), appendleft(0), print popleft().",
    'from collections import deque\nd = deque([1, 2])\n# TODO d.appendleft(0)\n# TODO print(d.popleft())',
    'd.appendleft(0)\nprint(d.popleft())',
    "0",
    {"question": "deque popleft removes?", "options": ["left end", "right end", "middle", "all"], "correct": 0,
     "explanation": "popleft() removes from the left end."},
    ["double-ended queue", "O(1) both ends", "O(n) random access"],
    "Learn itertools next."))

PY.append(mk("python-l14-12",
    "itertools: product, permutations, combinations for combinatorics; chain, cycle for iteration.",
    "itertools is like a toolbox for iterating and combining data.",
    "itertools",
    "from itertools import product\nlist(product([1,2], [\"a\",\"b\"]))  # [(1,'a'),(1,'b'),(2,'a'),(2,'b')]",
    'from itertools import product\nprint(list(product([1, 2], ["a", "b"])))',
    "itertools returns iterators", "Wrap in list() to materialize.",
    "product([1,2],[\"a\",\"b\"]), print list.",
    'from itertools import product\n# TODO print(list(product([1, 2], ["a", "b"])))',
    'print(list(product([1, 2], ["a", "b"])))',
    "[(1, 'a'), (1, 'b'), (2, 'a'), (2, 'b')]",
    {"question": "itertools returns?", "options": ["iterators", "lists", "tuples", "sets"], "correct": 0,
     "explanation": "itertools functions return lazy iterators."},
    ["combinatorics functions", "wrap in list()", "lazy iterators"],
    "Learn more exceptions next."))

PY.append(mk("python-l15-06",
    "Custom exceptions: class MyError(Exception): pass. raise MyError(\"msg\").",
    "Custom exceptions are like creating your own error categories.",
    "Custom exceptions",
    "class MyError(Exception): pass\nraise MyError(\"something wrong\")",
    'class MyError(Exception): pass\ntry:\n    raise MyError("msg")\nexcept MyError as e:\n    print(e)',
    "Raising non-Exception", "Always subclass Exception.",
    "class MyError(Exception), raise, catch MyError as e print e.",
    'class MyError(Exception): pass\n# TODO try:\n# TODO     raise MyError("msg")\n# TODO except MyError as e:\n# TODO     print(e)',
    'raise MyError("msg")\nprint(e)',
    "msg",
    {"question": "Custom exception subclasses?", "options": ["Exception", "BaseException", "object", "nothing"], "correct": 0,
     "explanation": "Custom exceptions subclass Exception."},
    ["class MyError(Exception)", "raise MyError(msg)", "catch specific"],
    "Learn contextlib next."))

PY.append(mk("python-l15-07",
    "contextlib.contextmanager turns a generator into a context manager with yield.",
    "contextmanager is like a decorator for creating with-blocks.",
    "contextlib.contextmanager",
    "from contextlib import contextmanager\n@contextmanager\ndef tag(name):\n    print(\"<\", name, \">\", sep=\"\")\n    yield\n    print(\"</\", name, \">\", sep=\"\")",
    'from contextlib import contextmanager\n@contextmanager\ndef tag(name):\n    print("<", name, ">", sep="")\n    yield\n    print("</", name, ">", sep="")',
    "Forgetting yield", "contextmanager generator must yield exactly once.",
    "contextmanager tag, yield, print open/close tags.",
    'from contextlib import contextmanager\n@contextmanager\ndef tag(name):\n    # TODO print("<", name, ">", sep="")\n    # TODO yield\n    # TODO print("</", name, ">", sep="")',
    'print("<", name, ">", sep="")\nyield\nprint("</", name, ">", sep="")',
    "<tag>\n</tag>",
    {"question": "contextmanager must?", "options": ["yield once", "return value", "print only", "nothing"], "correct": 0,
     "explanation": "The generator yields once to mark the with-block."},
    ["@contextmanager decorator", "yield once", "creates context manager"],
    "Learn typing next."))

PY.append(mk("python-l15-08",
    "typing module: type hints List[int], Dict[str, int], Optional[str]. "
    "Not enforced at runtime; used by static checkers.",
    "Type hints are like documentation that tools can check.",
    "Type hints",
    "from typing import List\ndef total(nums: List[int]) -> int:\n    return sum(nums)",
    'from typing import List\ndef total(nums: List[int]) -> int:\n    return sum(nums)\nprint(total([1, 2, 3]))',
    "Assuming hints are enforced", "Python doesn't enforce type hints at runtime.",
    "from typing import List, def total(nums:List[int])->int, print total([1,2,3]).",
    'from typing import List\n# TODO def total(nums: List[int]) -> int:\n# TODO     return sum(nums)\nprint(total([1, 2, 3]))',
    'return sum(nums)',
    "6",
    {"question": "Type hints enforced?", "options": ["no", "yes", "sometimes", "always"], "correct": 0,
     "explanation": "Type hints are not enforced at runtime."},
    ["List[int], Dict[str, int]", "static checkers only", "documentation + tools"],
    "Learn dataclasses next."))

PY.append(mk("python-l15-09",
    "dataclasses: @dataclass decorator auto-generates __init__, __repr__, __eq__. "
    "from dataclasses import dataclass.",
    "dataclasses are like classes with boilerplate removed.",
    "dataclasses",
    "from dataclasses import dataclass\n@dataclass\nclass Point: x: int; y: int",
    'from dataclasses import dataclass\n@dataclass\nclass Point:\n    x: int\n    y: int\np = Point(1, 2)\nprint(p)',
    "Forgetting type annotations", "dataclass fields need type annotations.",
    "@dataclass class Point x:int y:int, p=Point(1,2), print p.",
    'from dataclasses import dataclass\n# TODO @dataclass\n# TODO class Point:\n# TODO     x: int\n# TODO     y: int\np = Point(1, 2)\nprint(p)',
    '@dataclass\nclass Point:\n    x: int\n    y: int',
    "Point(x=1, y=2)",
    {"question": "dataclass auto-generates?", "options": ["__init__, __repr__, __eq__", "only __init__", "nothing", "all methods"], "correct": 0,
     "explanation": "@dataclass generates __init__, __repr__, __eq__ and more."},
    ["@dataclass decorator", "type annotations required", "reduces boilerplate"],
    "Learn enum next."))

PY.append(mk("python-l15-10",
    "enum.Enum: class Color(Enum): RED = 1, GREEN = 2. Access Color.RED, .name, .value.",
    "Enum is like a set of named constants with meaning.",
    "enum",
    "from enum import Enum\nclass Color(Enum):\n    RED = 1\nprint(Color.RED.name, Color.RED.value)",
    'from enum import Enum\nclass Color(Enum):\n    RED = 1\n    GREEN = 2\nprint(Color.RED.name, Color.RED.value)',
    "Comparing enum with int", "Compare enum members to each other, not raw ints.",
    "from enum import Enum, class Color RED=1, print name/value.",
    'from enum import Enum\nclass Color(Enum):\n    # TODO RED = 1\n# TODO print(Color.RED.name, Color.RED.value)',
    'RED = 1\nprint(Color.RED.name, Color.RED.value)',
    "RED 1",
    {"question": "Enum members compared to?", "options": ["each other", "ints only", "strings only", "nothing"], "correct": 0,
     "explanation": "Compare enum members to enum members."},
    ["named constants", ".name and .value", "compare members"],
    "Learn argparse next."))

PY.append(mk("python-l15-11",
    "argparse: ArgumentParser, add_argument, parse_args() for CLI scripts.",
    "argparse is like a CLI builder — define arguments, get parsed values.",
    "argparse",
    "import argparse\np = argparse.ArgumentParser()\np.add_argument(\"name\")\nargs = p.parse_args()",
    'import argparse\np = argparse.ArgumentParser()\np.add_argument("name")\nargs = p.parse_args()',
    "Forgetting parse_args()", "Always call parse_args() to get values.",
    "argparse ArgumentParser add_argument name parse_args.",
    'import argparse\np = argparse.ArgumentParser()\n# TODO p.add_argument("name")\n# TODO args = p.parse_args()',
    'p.add_argument("name")\nargs = p.parse_args()',
    "(parses CLI args)",
    {"question": "argparse parse_args does?", "options": ["parses CLI args", "runs script", "installs pkg", "formats"], "correct": 0,
     "explanation": "parse_args() parses command-line arguments."},
    ["ArgumentParser/add_argument", "parse_args()", "CLI scripts"],
    "Learn logging next."))

PY.append(mk("python-l15-12",
    "logging module: logging.info(), logging.warning(), logging.error() with levels. "
    "Better than print for production.",
    "logging is like a leveled diary — info, warn, error with timestamps.",
    "logging",
    "import logging\nlogging.warning(\"something\")",
    'import logging\nlogging.warning("something")',
    "Using print for logs", "Use logging for controllable, timestamped output.",
    "import logging, logging.warning(\"something\").",
    'import logging\n# TODO logging.warning("something")',
    'logging.warning("something")',
    "WARNING:root:something",
    {"question": "logging better than print?", "options": ["levels + timestamps", "faster", "simpler", "always"], "correct": 0,
     "explanation": "logging offers levels and structured output."},
    ["info/warning/error", "levels and timestamps", "production-ready"],
    "Learn venv next."))

PY.append(mk("python-l15-13",
    "venv: python -m venv myenv creates isolated environment. source myenv/bin/activate activates.",
    "venv is like a separate room for each project's dependencies.",
    "venv",
    "python -m venv myenv\nsource myenv/bin/activate",
    '# python -m venv myenv\n# source myenv/bin/activate',
    "Installing globally", "Use venv per project to avoid conflicts.",
    "python -m venv myenv, source activate.",
    '# python -m venv myenv\n# source myenv/bin/activate',
    '# TODO',
    "(creates env)",
    {"question": "venv purpose?", "options": ["isolated dependencies", "faster code", "more RAM", "GUI"], "correct": 0,
     "explanation": "venv isolates project dependencies."},
    ["python -m venv myenv", "activate to use", "per project"],
    "Learn yield from next."))

PY.append(mk("python-l16-06",
    "Generators with yield from: yield from subgen() delegates to another generator.",
    "yield from is like passing the baton to another generator.",
    "yield from",
    "def sub(): yield 1; yield 2\ndef main(): yield from sub()\nprint(list(main()))  # [1, 2]",
    'def sub():\n    yield 1\n    yield 2\ndef main():\n    yield from sub()\nprint(list(main()))',
    "Using return instead of yield from", "yield from delegates iteration.",
    "def sub yield 1 yield 2, def main yield from sub, print list(main()).",
    'def sub():\n    yield 1\n    yield 2\ndef main():\n    # TODO yield from sub()\nprint(list(main()))',
    'yield from sub()\nprint(list(main()))',
    "[1, 2]",
    {"question": "yield from does?", "options": ["delegates to subgenerator", "returns value", "raises error", "nothing"], "correct": 0,
     "explanation": "yield from delegates to a subgenerator."},
    ["yield from subgen()", "delegates iteration", "clean composition"],
    "Learn asyncio next."))

PY.append(mk("python-l16-07",
    "asyncio: async def coroutine, await to pause, asyncio.run() to start.",
    "asyncio is like cooperative multitasking — tasks yield control at await points.",
    "asyncio",
    "import asyncio\nasync def main():\n    await asyncio.sleep(1)\nasyncio.run(main())",
    'import asyncio\nasync def main():\n    await asyncio.sleep(1)\nasyncio.run(main())',
    "Calling async function without await", "Use await for coroutines, asyncio.run() to start.",
    "import asyncio, async def main await sleep, asyncio.run(main()).",
    'import asyncio\n# TODO async def main():\n# TODO     await asyncio.sleep(1)\n# TODO asyncio.run(main())',
    'async def main():\n    await asyncio.sleep(1)\nasyncio.run(main())',
    "(runs async main)",
    {"question": "asyncio.run does?", "options": ["starts event loop", "defines function", "installs pkg", "nothing"], "correct": 0,
     "explanation": "asyncio.run() starts the asyncio event loop and runs the coroutine."},
    ["async def/await", "asyncio.run()", "cooperative multitasking"],
    "Learn stdlib complete next."))

PY.append(mk("python-l16-08",
    "The Python standard library is vast — os, sys, io, collections, itertools, functools, "
    "json, re, pathlib, datetime, logging, argparse. Know the core.",
    "Knowing the standard library is like knowing your kitchen — right tool, right job.",
    "Standard library summary",
    "os, sys, collections, itertools, json, re, pathlib, datetime, logging.",
    'import os, sys, json, re\nfrom pathlib import Path\nprint("stdlib known")',
    "Trying to memorize everything", "Learn core modules, look up the rest.",
    "import os sys json re, from pathlib import Path, print stdlib known.",
    'import os, sys, json, re\n# TODO from pathlib import Path\n# TODO print("stdlib known")',
    'from pathlib import Path\nprint("stdlib known")',
    "stdlib known",
    {"question": "Standard library core?", "options": ["os, sys, json, re, pathlib", "only math", "only strings", "only loops"], "correct": 0,
     "explanation": "Core stdlib: os, sys, json, re, pathlib, datetime, collections, itertools."},
    ["know core modules", "look up details", "stdlib is extensive"],
    "Python complete."))

PY.append(mk("python-l16-09",
    "functools.reduce(func, iterable, init) reduces a list to a single value.",
    "reduce is like folding a list down to one result.",
    "functools.reduce",
    "from functools import reduce\nreduce(lambda x, y: x + y, [1, 2, 3, 4])  # 10",
    'from functools import reduce\nprint(reduce(lambda x, y: x + y, [1, 2, 3, 4]))',
    "Forgetting initial value", "Provide init for empty lists.",
    "reduce sum [1,2,3,4], print 10.",
    'from functools import reduce\n# TODO print(reduce(lambda x, y: x + y, [1, 2, 3, 4]))',
    'print(reduce(lambda x, y: x + y, [1, 2, 3, 4]))',
    "10",
    {"question": "reduce does?", "options": ["reduces to single value", "sorts", "filters", "maps"], "correct": 0,
     "explanation": "reduce combines all elements into one value."},
    ["reduce combines elements", "from functools import reduce", "initial value"],
    "Learn partial next."))

PY.append(mk("python-l16-10",
    "functools.partial(func, *args) freezes some arguments of a function.",
    "partial is like pre-filling some blanks in a form.",
    "functools.partial",
    "from functools import partial\nbase = partial(int, base=2)\nprint(base(\"101\"))  # 5",
    'from functools import partial\nbase = partial(int, base=2)\nprint(base("101"))',
    "Partial with wrong args", "partial freezes leading positional args.",
    "partial(int, base=2), base(\"101\") = 5.",
    'from functools import partial\n# TODO base = partial(int, base=2)\n# TODO print(base("101"))',
    'base = partial(int, base=2)\nprint(base("101"))',
    "5",
    {"question": "partial does?", "options": ["freezes some args", "runs function", "deletes args", "nothing"], "correct": 0,
     "explanation": "partial freezes some arguments for later use."},
    ["freezes some arguments", "from functools import partial", "reusable"],
    "Learn collections namedtuple next."))

PY.append(mk("python-l16-11",
    "collections.namedtuple: Point = namedtuple(\"Point\", [\"x\", \"y\"]); p = Point(1, 2).",
    "namedtuple is like a tuple with named fields.",
    "collections.namedtuple",
    "from collections import namedtuple\nPoint = namedtuple(\"Point\", [\"x\", \"y\"])\np = Point(1, 2)\nprint(p.x)",
    'from collections import namedtuple\nPoint = namedtuple("Point", ["x", "y"])\np = Point(1, 2)\nprint(p.x)',
    "Accessing by index only", "namedtuple allows .name access.",
    "namedtuple Point x y, p=Point(1,2), print p.x.",
    'from collections import namedtuple\n# TODO Point = namedtuple("Point", ["x", "y"])\n# TODO p = Point(1, 2)\n# TODO print(p.x)',
    'p.x',
    "1",
    {"question": "namedtuple allows?", "options": ["named field access", "index only", "mutation", "nothing"], "correct": 0,
     "explanation": "namedtuple supports both index and field-name access."},
    ["named fields", "immutable like tuple", "from collections import namedtuple"],
    "Learn OrderedDict next."))

PY.append(mk("python-l16-12",
    "collections.OrderedDict remembers insertion order. In Python 3.7+, regular dicts also do.",
    "OrderedDict is like a dict that remembers insertion sequence.",
    "collections.OrderedDict",
    "from collections import OrderedDict\nd = OrderedDict([(\"a\", 1), (\"b\", 2)])",
    'from collections import OrderedDict\nd = OrderedDict([("a", 1), ("b", 2)])\nprint(list(d.keys()))',
    "Assuming all dicts ordered", "Only Python 3.7+ dicts guarantee order.",
    "OrderedDict([(\"a\",1),(\"b\",2)]), print keys.",
    'from collections import OrderedDict\n# TODO d = OrderedDict([("a", 1), ("b", 2)])\n# TODO print(list(d.keys()))',
    'print(list(d.keys()))',
    "['a', 'b']",
    {"question": "OrderedDict remembers?", "options": ["insertion order", "sorted order", "random", "none"], "correct": 0,
     "explanation": "OrderedDict preserves insertion order."},
    ["insertion order", "Python 3.7+ dicts also ordered", "from collections import OrderedDict"],
    "Learn defaultdict next."))

PY.append(mk("python-l16-13",
    "collections.defaultdict(list) auto-creates missing keys with default factory.",
    "defaultdict is like a dict that creates missing entries automatically.",
    "collections.defaultdict",
    "from collections import defaultdict\nd = defaultdict(list)\nd[\"a\"].append(1)",
    'from collections import defaultdict\nd = defaultdict(list)\nd["a"].append(1)\nprint(dict(d))',
    "Forgetting default factory", "defaultdict needs a factory like list, int, set.",
    "defaultdict(list), d[\"a\"].append(1), print dict(d).",
    'from collections import defaultdict\nd = defaultdict(list)\n# TODO d["a"].append(1)\n# TODO print(dict(d))',
    'd["a"].append(1)\nprint(dict(d))',
    "{'a': [1]}",
    {"question": "defaultdict needs?", "options": ["default factory", "no args", "only ints", "only strings"], "correct": 0,
     "explanation": "defaultdict requires a default factory (list, int, set, etc.)."},
    ["auto-creates missing keys", "default factory required", "from collections import defaultdict"],
    "Learn heapq next."))

PY.append(mk("python-l16-14",
    "heapq: heappush/heappop for min-heap operations. Smallest element always at index 0.",
    "heapq is like a priority queue — smallest item always on top.",
    "heapq",
    "import heapq\nh = []\nheapq.heappush(h, 5)\nheapq.heappush(h, 1)\nprint(heapq.heappop(h))  # 1",
    'import heapq\nh = []\nheapq.heappush(h, 5)\nheapq.heappush(h, 1)\nprint(heapq.heappop(h))',
    "Using list.sort instead", "heapq maintains heap invariant efficiently.",
    "heappush 5, heappush 1, heappop = 1.",
    'import heapq\nh = []\n# TODO heapq.heappush(h, 5)\n# TODO heapq.heappush(h, 1)\n# TODO print(heapq.heappop(h))',
    'heapq.heappush(h, 5)\nheapq.heappush(h, 1)\nprint(heapq.heappop(h))',
    "1",
    {"question": "heapq is?", "options": ["min-heap", "max-heap", "sorted list", "stack"], "correct": 0,
     "explanation": "heapq is a min-heap; smallest pops first."},
    ["min-heap", "heappush/heappop", "O(log n) operations"],
    "Learn bisect next."))

PY.append(mk("python-l16-15",
    "bisect: bisect_left/insort for maintaining sorted lists. O(log n) search + O(n) insert.",
    "bisect is like finding where to insert in a sorted list.",
    "bisect",
    "import bisect\nlst = [1, 3, 5]\nbisect.insort(lst, 4)\nprint(lst)  # [1, 3, 4, 5]",
    'import bisect\nlst = [1, 3, 5]\nbisect.insort(lst, 4)\nprint(lst)',
    "Assuming bisect sorts", "bisect works on already-sorted lists.",
    "lst=[1,3,5], insort 4, print [1,3,4,5].",
    'import bisect\nlst = [1, 3, 5]\n# TODO bisect.insort(lst, 4)\n# TODO print(lst)',
    'bisect.insort(lst, 4)\nprint(lst)',
    "[1, 3, 4, 5]",
    {"question": "bisect works on?", "options": ["sorted lists", "any list", "unsorted", "tuples"], "correct": 0,
     "explanation": "bisect requires the list to be sorted."},
    ["bisect/insort on sorted lists", "O(log n) search", "O(n) insert"],
    "Learn string methods next."))

PY.append(mk("python-l16-16",
    "str methods: .split(), .join(), .replace(), .strip(), .startswith(), .endswith().",
    "String methods are like text-processing tools.",
    "String methods",
    "s = \"  hello world  \"\nprint(s.strip().split())  # ['hello', 'world']",
    's = "  hello world  "\nprint(s.strip().split())',
    "split returns list", "split() returns a list of substrings.",
    "s=\"  hello world  \", print s.strip().split().",
    's = "  hello world  "\n# TODO print(s.strip().split())',
    'print(s.strip().split())',
    "['hello', 'world']",
    {"question": "split() returns?", "options": ["list", "string", "tuple", "set"], "correct": 0,
     "explanation": "split() returns a list of substrings."},
    ["split/join/replace/strip", "split returns list", "text processing"],
    "Learn formatting next."))

PY.append(mk("python-l16-17",
    "str.format(\"{}\") and f-strings for formatting. f\"{name} is {age}.\".",
    "String formatting is like filling a template with values.",
    "String formatting",
    "name = \"Ada\"\nprint(\"{} is {}.\".format(name, 30))",
    'name = "Ada"\nprint("{} is {}.".format(name, 30))',
    "Mixing positional and named", "Keep placeholders consistent.",
    "name=\"Ada\", print \"{} is {}.\".format(name, 30).",
    'name = "Ada"\n# TODO print("{} is {}.".format(name, 30))',
    'print("{} is {}.".format(name, 30))',
    "Ada is 30.",
    {"question": ".format uses?", "options": ["{} placeholders", "% formatting", "concat only", "nothing"], "correct": 0,
     "explanation": "str.format uses {} placeholders."},
    ["{} placeholders", "f-strings alternative", "consistent placeholders"],
    "Learn JSON next."))

PY.append(mk("python-l16-18",
    "json module: json.dump(obj, f) writes to file, json.load(f) reads from file.",
    "JSON is like a universal data interchange format.",
    "JSON file I/O",
    "import json\njson.dump({\"a\": 1}, open(\"d.json\", \"w\"))",
    'import json\nwith open("d.json", "w") as f:\n    json.dump({"a": 1}, f)',
    "Not closing file", "Use with open for JSON files.",
    "json.dump({\"a\":1}, f) with open.",
    'import json\n# TODO with open("d.json", "w") as f:\n# TODO     json.dump({"a": 1}, f)',
    'with open("d.json", "w") as f:\n    json.dump({"a": 1}, f)',
    "(writes JSON)",
    {"question": "json.dump writes to?", "options": ["file", "string", "screen", "nothing"], "correct": 0,
     "explanation": "json.dump writes to a file object; json.dumps to string."},
    ["json.dump to file", "with open", "file object"],
    "Learn csv next."))

PY.append(mk("python-l16-19",
    "csv module: csv.reader, csv.writer for reading/writing CSV files.",
    "CSV is like a spreadsheet in plain text — comma-separated values.",
    "CSV module",
    "import csv\nwith open(\"d.csv\", \"w\", newline=\"\") as f:\n    w = csv.writer(f)\n    w.writerow([\"a\", \"b\"])",
    'import csv\nwith open("d.csv", "w", newline="") as f:\n    w = csv.writer(f)\n    w.writerow(["a", "b"])',
    "Extra blank lines on Windows", "Use newline=\"\" when writing CSV.",
    "csv.writer, writerow([\"a\",\"b\"]).",
    'import csv\n# TODO with open("d.csv", "w", newline="") as f:\n# TODO     w = csv.writer(f)\n# TODO     w.writerow(["a", "b"])',
    'with open("d.csv", "w", newline="") as f:\n    w = csv.writer(f)\n    w.writerow(["a", "b"])',
    "(writes CSV row)",
    {"question": "csv newline=\"\"?", "options": ["prevents blank lines", "adds blank lines", "required always", "never"], "correct": 0,
     "explanation": "newline=\"\" prevents extra blank lines on Windows."},
    ["csv.reader/csv.writer", "newline=\"\" for writing", "import csv"],
    "Learn sqlite3 next."))

PY.append(mk("python-l16-20",
    "sqlite3: built-in SQL database. sqlite3.connect(), cursor.execute(), fetchall().",
    "sqlite3 is like a lightweight database in a file.",
    "sqlite3",
    "import sqlite3\nconn = sqlite3.connect(\":memory:\")\nconn.execute(\"CREATE TABLE t(x)\")",
    'import sqlite3\nconn = sqlite3.connect(":memory:")\nconn.execute("CREATE TABLE t(x)")',
    "Not committing changes", "conn.commit() after writes.",
    "sqlite3 connect, execute CREATE TABLE.",
    'import sqlite3\n# TODO conn = sqlite3.connect(":memory:")\n# TODO conn.execute("CREATE TABLE t(x)")',
    'conn = sqlite3.connect(":memory:")\nconn.execute("CREATE TABLE t(x)")',
    "(creates table)",
    {"question": "sqlite3 is?", "options": ["built-in SQL DB", "external DB", "file format", "nothing"], "correct": 0,
     "explanation": "sqlite3 is Python's built-in SQL database library."},
    ["built-in SQL database", "connect/execute/fetchall", "commit after writes"],
    "Learn testing complete."))

PY.append(mk("python-l16-21",
    "pytest: simpler alternative to unittest. assert directly, auto-discovery test_*.py.",
    "pytest is like unittest with less boilerplate.",
    "pytest",
    "def test_add():\n    assert 1 + 1 == 2",
    'def test_add():\n    assert 1 + 1 == 2',
    "Using assert in production", "Use assert only in tests.",
    "def test_add(): assert 1 + 1 == 2.",
    'def test_add():\n    # TODO assert 1 + 1 == 2',
    'assert 1 + 1 == 2',
    "(test defined)",
    {"question": "pytest discovers?", "options": ["test_*.py files", "all .py files", "nothing", "tests/"], "correct": 0,
     "explanation": "pytest auto-discovers test_*.py files."},
    ["assert directly", "test_*.py discovery", "less boilerplate"],
    "Python complete."))

PY.append(mk("python-l17-01",
    "__slots__ declares allowed attributes, saving memory and preventing arbitrary attributes.",
    "__slots__ is like a fixed guest list — only listed attributes allowed.",
    "__slots__",
    "class Point:\n    __slots__ = [\"x\", \"y\"]",
    'class Point:\n    __slots__ = ["x", "y"]\np = Point()\np.x = 1',
    "Adding attributes not in __slots__", "Only __slots__ attributes permitted.",
    "class Point __slots__ [x y], p=Point(), p.x=1.",
    'class Point:\n    # TODO __slots__ = ["x", "y"]\np = Point()\np.x = 1',
    '__slots__ = ["x", "y"]',
    "(allows x, y)",
    {"question": "__slots__ does?", "options": ["restricts attributes", "adds methods", "deletes class", "nothing"], "correct": 0,
     "explanation": "__slots__ restricts which attributes instances can have."},
    ["restricts attributes", "saves memory", "prevents arbitrary attrs"],
    "Learn MRO next."))

PY.append(mk("python-l17-02",
    "Method Resolution Order (MRO): the order Python searches for methods in inheritance. cls.__mro__.",
    "MRO is like a search path for finding methods in the class hierarchy.",
    "MRO",
    "class A: pass\nclass B(A): pass\nprint(B.__mro__)",
    'class A: pass\nclass B(A): pass\nprint(B.__mro__)',
    "Assuming left-to-right only", "MRO uses C3 linearization, not simple left-to-right.",
    "class A pass, class B(A) pass, print B.__mro__.",
    'class A: pass\nclass B(A): pass\n# TODO print(B.__mro__)',
    'print(B.__mro__)',
    "(<class 'B'>, <class 'A'>, <class 'object'>)",
    {"question": "MRO uses?", "options": ["C3 linearization", "left-to-right only", "random", "depth-first"], "correct": 0,
     "explanation": "Python uses C3 linearization for MRO."},
    ["cls.__mro__", "C3 linearization", "inheritance search order"],
    "Learn super next."))

PY.append(mk("python-l17-03",
    "super() calls the next class in MRO, useful in cooperative multiple inheritance.",
    "super() is like passing the baton to the next class in line.",
    "super()",
    "class B(A):\n    def method(self):\n        super().method()\n        print(\"B\")",
    'class A:\n    def method(self): print("A")\nclass B(A):\n    def method(self):\n        super().method()\n        print("B")',
    "Forgetting super() in cooperative inheritance", "Call super() to continue the MRO chain.",
    "class B(A) method super().method() print B.",
    'class A:\n    def method(self): print("A")\nclass B(A):\n    # TODO def method(self):\n# TODO     super().method()\n# TODO     print("B")',
    'super().method()\nprint("B")',
    "A\nB",
    {"question": "super() calls?", "options": ["next in MRO", "parent only", "itself", "nothing"], "correct": 0,
     "explanation": "super() calls the next class in MRO."},
    ["next class in MRO", "cooperative inheritance", "continue chain"],
    "Learn descriptors next."))

PY.append(mk("python-l17-04",
    "Descriptors: __get__, __set__, __delete__ control attribute access. @property uses descriptors.",
    "Descriptors are like attributes with custom access logic.",
    "Descriptors",
    "class Desc:\n    def __get__(self, obj, cls): return obj._val",
    'class Desc:\n    def __get__(self, obj, cls): return obj._val',
    "Implementing only __get__", "Descriptors can implement __get__, __set__, __delete__.",
    "class Desc __get__ returns obj._val.",
    'class Desc:\n    # TODO def __get__(self, obj, cls):\n# TODO     return obj._val',
    'def __get__(self, obj, cls): return obj._val',
    "(descriptor defined)",
    {"question": "Descriptors control?", "options": ["attribute access", "method calls", "class creation", "nothing"], "correct": 0,
     "explanation": "Descriptors control attribute access (__get__/__set__/__delete__)."},
    ["__get__/__set__/__delete__", "@property uses descriptors", "attribute access control"],
    "Learn metaclasses next."))

PY.append(mk("python-l17-05",
    "Metaclasses: class MyMeta(type): ... controls class creation. class MyClass(metaclass=MyMeta).",
    "Metaclasses are like classes for classes — they create classes.",
    "Metaclasses",
    "class MyMeta(type):\n    pass\nclass MyClass(metaclass=MyMeta):\n    pass",
    'class MyMeta(type): pass\nclass MyClass(metaclass=MyMeta): pass',
    "Overusing metaclasses", "Prefer simpler solutions; metaclasses are advanced.",
    "class MyMeta(type), class MyClass(metaclass=MyMeta).",
    'class MyMeta(type): pass\n# TODO class MyClass(metaclass=MyMeta): pass',
    'class MyClass(metaclass=MyMeta): pass',
    "(metaclass class created)",
    {"question": "Metaclass is subclass of?", "options": ["type", "object", "class", "nothing"], "correct": 0,
     "explanation": "Metaclasses inherit from type."},
    ["classes for classes", "inherits from type", "advanced use"],
    "Learn contextlib complete."))

PY.append(mk("python-l17-06",
    "The Python data model: __len__, __getitem__, __setitem__, __iter__ make objects behave like built-ins.",
    "Data model methods are like interfaces — implement them to act like lists, dicts, etc.",
    "Data model",
    "class MyList:\n    def __len__(self): return 0\n    def __getitem__(self, i): return self.data[i]",
    'class MyList:\n    def __init__(self): self.data = [1, 2, 3]\n    def __len__(self): return len(self.data)\n    def __getitem__(self, i): return self.data[i]',
    "Implementing only some methods", "Implement the full protocol for expected behavior.",
    "class MyList __init__ __len__ __getitem__.",
    'class MyList:\n    def __init__(self): self.data = [1, 2, 3]\n    # TODO def __len__(self): return len(self.data)\n    # TODO def __getitem__(self, i): return self.data[i]',
    'return len(self.data)\nreturn self.data[i]',
    "(data model class)",
    {"question": "Data model methods?", "options": ["__len__, __getitem__", "only __init__", "only __str__", "nothing"], "correct": 0,
     "explanation": "Implement __len__, __getitem__, etc. to mimic built-ins."},
    ["__len__, __getitem__, __iter__", "mimic built-ins", "full protocol"],
    "Learn modules complete."))

PY.append(mk("python-l17-07",
    "if __name__ == \"__main__\": guard lets a file be both importable and runnable as a script.",
    "__main__ guard is like a door — code runs only when executed directly.",
    "__main__ guard",
    "def main():\n    print(\"hello\")\nif __name__ == \"__main__\":\n    main()",
    'def main():\n    print("hello")\nif __name__ == "__main__":\n    main()',
    "Calling main on import", "Guard main with __name__ check.",
    "def main print hello, if __name__ guard main.",
    'def main():\n    # TODO print("hello")\n# TODO if __name__ == "__main__":\n# TODO     main()',
    'print("hello")\nif __name__ == "__main__":\n    main()',
    "(guard defined)",
    {"question": "__name__ == \"__main__\"?", "options": ["run directly", "imported", "always", "never"], "correct": 0,
     "explanation": "True only when the file is executed directly."},
    ["run directly vs imported", "guard main", "reusable modules"],
    "Learn Python complete."))

PY.append(mk("python-l17-08",
    "Python recap: dynamic typing, rich stdlib, comprehensions, OOP, decorators, generators, context managers.",
    "Python is like a Swiss Army knife — versatile and readable.",
    "Python recap",
    "print(\"Python mastered\")",
    'print("Python mastered")',
    "Trying to learn everything at once", "Build projects to solidify knowledge.",
    "print Python mastered.",
    '# TODO print("Python mastered")',
    'print("Python mastered")',
    "Python mastered",
    {"question": "Python is?", "options": ["versatile and readable", "only for web", "only for data", "compiled"], "correct": 0,
     "explanation": "Python is a general-purpose, readable, versatile language."},
    ["general-purpose", "readable", "build projects"],
    "Python complete."))

print(f"Defined {len(PY)} Python lessons")

def write_lessons(filename, var, lessons):
    rendered = "\n".join(render_lesson(l) for l in lessons)
    content = (HEADER.replace("{var}", var) + rendered + FOOTER)
    path = os.path.join(BACKEND_DATA, filename)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    import ast
    ast.parse(content)
    return len(lessons)

n = write_lessons("lesson_content_python_batch2.py", "PY_", PY)
print(f"Wrote {n} Python lessons to lesson_content_python_batch2.py")
