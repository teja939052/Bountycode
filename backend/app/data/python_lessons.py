"""Additional Python lessons for topics from the Interview Q&A Revision Bank
that are not already covered by existing Python lesson content.

Existing lessons cover: print, variables, numbers, strings, basic if/for/while,
comments, interpreter, indentation, ASCII art, greeting card, lists basics.

New lessons here cover: data structures (sets/dicts/tuples), functions
(decorators/lambdas/args), OOP (classes/inheritance/polymorphism), exceptions
and file handling, iterators and generators, context managers, modules and
packages.

Lesson ID format: python-prep-{topic}
"""

from typing import Any, Dict


def _lesson(
    lesson_id: str,
    title: str,
    description: str,
    difficulty: str,
    xp_reward: int,
    prerequisites: list[str] | None = None,
    steps: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    lesson: dict[str, Any] = {
        "id": lesson_id,
        "title": title,
        "track": "python",
        "description": description,
        "difficulty": difficulty,
        "xpReward": xp_reward,
        "steps": steps or [],
    }
    if prerequisites:
        lesson["prerequisites"] = prerequisites
    return lesson


def _explain(
    step_id: str,
    title: str,
    content: str,
    code: str | None = None,
    output: str | None = None,
    explanation: str | None = None,
) -> dict[str, Any]:
    step: dict[str, Any] = {
        "id": step_id,
        "type": "explain",
        "title": title,
        "content": content,
    }
    if code:
        step["code"] = code
    if output:
        step["output"] = output
    if explanation:
        step["explanation"] = explanation
    return step


def _exercise(
    step_id: str,
    title: str,
    instruction: str,
    starter_code: str = "",
    solution: str = "",
    tests: list[dict[str, Any]] | None = None,
    explanation: str | None = None,
    hints: list[str] | None = None,
) -> dict[str, Any]:
    step: dict[str, Any] = {
        "id": step_id,
        "type": "exercise",
        "title": title,
        "instruction": instruction,
        "starterCode": starter_code,
        "solution": solution,
    }
    if tests:
        step["tests"] = tests
    if explanation:
        step["explanation"] = explanation
    if hints:
        step["hints"] = hints
    return step


def _quiz(
    step_id: str,
    title: str,
    question: str,
    options: list[str],
    correct_index: int,
    explanation: str,
) -> dict[str, Any]:
    return {
        "id": step_id,
        "type": "quiz",
        "title": title,
        "question": question,
        "options": options,
        "correctIndex": correct_index,
        "explanation": explanation,
    }


PYTHON_PREP_LESSONS: list[dict[str, Any]] = []

# ── Lesson: Data Structures — Sets, Dicts, Tuples ──────────────────────

PYTHON_PREP_LESSONS.append(
    _lesson(
        lesson_id="python-prep-ds",
        title="Data Structures: Sets, Dicts, Tuples",
        description="Learn when to use sets, dictionaries, and tuples, plus slicing and common operations.",
        difficulty="medium",
        xp_reward=90,
        prerequisites=["python-variables", "python-lists"],
        steps=[
            _explain(
                step_id="ds-1",
                title="List vs Tuple",
                content=(
                    "A list is mutable (you can change it); a tuple is immutable (fixed after creation). "
                    "Tuples are hashable if their contents are immutable, so they can be dict keys."
                ),
                code="items = [1, 2, 3]\nitems[0] = 10          # fine\npoint = (1, 2)\n# point[0] = 10        # TypeError",
                output="[10, 2, 3]",
                explanation="Lists use square brackets and can be modified. Tuples use parentheses and cannot.",
            ),
            _explain(
                step_id="ds-2",
                title="Sets",
                content=(
                    "A set is an unordered collection of unique, hashable items. "
                    "Use sets for fast membership tests and removing duplicates."
                ),
                code="nums = [1, 2, 2, 3, 3]\nprint(set(nums))          # {1, 2, 3}\nprint(2 in set(nums))    # True, O(1) average",
                output="{1, 2, 3}\nTrue",
                explanation="set() removes duplicates. Membership check (in) is O(1) on average.",
            ),
            _explain(
                step_id="ds-3",
                title="Dictionaries",
                content=(
                    "A dict is a hash table mapping keys to values. Lookup, insert and delete are O(1) on average. "
                    "Keys must be hashable (str, int, tuples of immutables). Use .get() to avoid KeyError."
                ),
                code='user = {"name": "Sam"}\nprint(user.get("age", 0))   # 0\nprint(user["age"])          # KeyError',
                output="0",
                explanation=".get(key, default) returns the default when the key is missing instead of raising.",
            ),
            _exercise(
                step_id="ds-4",
                title="Remove duplicates keeping order",
                instruction="Given items = [3, 1, 3, 2, 1], produce a list with duplicates removed while keeping first-seen order.",
                starter_code="items = [3, 1, 3, 2, 1]\n# Your code here",
                solution="items = [3, 1, 3, 2, 1]\nunique = list(dict.fromkeys(items))\nprint(unique)",
                tests=[{"input": None, "expected": "[3, 1, 2]", "check": "dedup_keeps_order"}],
                explanation="dict.fromkeys(items) keeps insertion order and unique keys; list() converts back.",
            ),
            _quiz(
                step_id="ds-5",
                title="Set operations",
                question="Which set operator gives elements in either set but not both?",
                options=["| (union)", "& (intersection)", "- (difference)", "^ (symmetric difference)"],
                correct_index=3,
                explanation="^ is symmetric difference: elements in exactly one of the two sets.",
            ),
        ],
    ),
)

# ── Lesson: Functions — Decorators, Lambdas, Args ──────────────────────

PYTHON_PREP_LESSONS.append(
    _lesson(
        lesson_id="python-prep-funcs",
        title="Functions: Decorators, Lambdas, *args/**kwargs",
        description="Write flexible functions with variable arguments, lambdas, and decorators.",
        difficulty="medium",
        xp_reward=90,
        prerequisites=["python-functions"],
        steps=[
            _explain(
                step_id="f-1",
                title="*args and **kwargs",
                content=(
                    "*args collects extra positional arguments into a tuple. "
                    "**kwargs collects extra keyword arguments into a dict. "
                    "Together they let a function accept any number of arguments."
                ),
                code="def log(level, *args, **kwargs):\n    print(level, args, kwargs)\nlog(\"INFO\", \"started\", user=\"sam\", retries=3)",
                output="INFO ('started',) {'user': 'sam', 'retries': 3}",
                explanation="args is a tuple of positional extras; kwargs is a dict of keyword extras.",
            ),
            _explain(
                step_id="f-2",
                title="Lambda",
                content=(
                    "A lambda is an anonymous function limited to a single expression. "
                    "Handy for short callbacks and key arguments to sorted()/min()/max()."
                ),
                code='words = ["pear", "fig", "apple"]\nprint(sorted(words, key=lambda w: len(w)))',
                output="['fig', 'pear', 'apple']",
                explanation="lambda w: len(w) creates a throwaway function used as the sort key.",
            ),
            _explain(
                step_id="f-3",
                title="Decorator",
                content=(
                    "A decorator is a function that wraps another function to add behavior "
                    "without changing its code. @decorator is shorthand for func = decorator(func)."
                ),
                code="def shout(func):\n    def wrapper(*args, **kwargs):\n        return func(*args, **kwargs).upper()\n    return wrapper\n@shout\ndef greet(name):\n    return f\"hello {name}\"\nprint(greet(\"sam\"))",
                output="HELLO SAM",
                explanation="shout wraps greet so its return value is uppercased.",
            ),
            _exercise(
                step_id="f-4",
                title="Make a logging decorator",
                instruction="Write a decorator that prints the function name before calling it, then returns the result.",
                starter_code="def log_call(func):\n    # Your code here\n    return func",
                solution='def log_call(func):\n    def wrapper(*args, **kwargs):\n        print(f"Calling {func.__name__}")\n        return func(*args, **kwargs)\n    return wrapper',
                tests=[{"input": None, "expected": None, "check": "decorator_prints_name"}],
                explanation="wrapper prints func.__name__ then calls and returns func(*args, **kwargs).",
            ),
            _quiz(
                step_id="f-5",
                title="Decorator purpose",
                question="What does @functools.wraps do in a decorator?",
                options=[
                    "Makes the decorator run faster",
                    "Keeps the original function's name and docstring",
                    "Converts the function to a lambda",
                    "Makes the decorator optional",
                ],
                correct_index=1,
                explanation="Without functools.wraps, the wrapper hides the original metadata, hurting debugging.",
            ),
        ],
    ),
)

# ── Lesson: OOP — Classes, Inheritance, Polymorphism ───────────────────

PYTHON_PREP_LESSONS.append(
    _lesson(
        lesson_id="python-prep-oop",
        title="OOP: Classes, Inheritance, Polymorphism",
        description="Build classes, use inheritance and polymorphism, understand self and dunder methods.",
        difficulty="medium",
        xp_reward=90,
        prerequisites=["python-functions", "python-ds"],
        steps=[
            _explain(
                step_id="oop-1",
                title="self and __init__",
                content=(
                    "self is the instance on which a method is called; Python passes it automatically. "
                    "__init__ initializes the instance after __new__ creates it."
                ),
                code="class Dog:\n    def __init__(self, name):\n        self.name = name\n    def bark(self):\n        return f\"{self.name} says woof\"\nd = Dog(\"Rex\")\nprint(d.bark())",
                output="Rex says woof",
                explanation="self.name stores the name on the instance; bark() uses self.name to build the message.",
            ),
            _explain(
                step_id="oop-2",
                title="Inheritance and overriding",
                content=(
                    "A subclass redefines a parent method (overriding). Use super() to also call the parent version. "
                    "MRO (Method Resolution Order) determines which class Python searches first."
                ),
                code="class Base:\n    def hello(self):\n        return \"base\"\nclass Child(Base):\n    def hello(self):\n        return super().hello() + \" + child\"\nprint(Child().hello())",
                output="base + child",
                explanation="super().hello() calls Base.hello, then Child appends \" + child\".",
            ),
            _explain(
                step_id="oop-3",
                title="Polymorphism and duck typing",
                content=(
                    "Polymorphism means different objects respond to the same method call. "
                    "Python uses duck typing: if it behaves like a duck, it's treated as one."
                ),
                code="class Cat:\n    def speak(self): return \"meow\"\nclass Dog:\n    def speak(self): return \"woof\"\nfor animal in (Cat(), Dog()):\n    print(animal.speak())",
                output="meow\nwoof",
                explanation="Both Cat and Dog have speak(); the loop treats them the same regardless of class.",
            ),
            _explain(
                step_id="oop-4",
                title="Dunder methods and @property",
                content=(
                    "Dunder (magic) methods like __len__, __eq__, __str__ let objects work with built-in syntax. "
                    "@property turns a method into an attribute with controlled access."
                ),
                code="class Bag:\n    def __init__(self, items): self.items = items\n    def __len__(self): return len(self.items)\nb = Bag([1, 2, 3])\nprint(len(b))",
                output="3",
                explanation="__len__ lets len(b) work on a Bag object.",
            ),
            _exercise(
                step_id="oop-5",
                title="Create an Animal class",
                instruction="Create an Animal class with __init__(self, species) and a speak(self) method that returns a string. Make a Dog subclass that overrides speak to return \"woof\".",
                starter_code="# Your code here",
                solution="class Animal:\n    def __init__(self, species):\n        self.species = species\n    def speak(self):\n        return \"...\"\nclass Dog(Animal):\n    def speak(self):\n        return \"woof\"\nd = Dog(\"canine\")\nprint(d.speak())",
                tests=[{"input": None, "expected": "woof", "check": "dog_speak_returns_woof"}],
                explanation="Dog inherits from Animal and overrides speak().",
            ),
            _quiz(
                step_id="oop-6",
                title="self purpose",
                question="What does Python pass as the first argument of an instance method?",
                options=["the class", "the instance (self)", "nothing", "the caller"],
                correct_index=1,
                explanation="self is the instance on which the method was called.",
            ),
        ],
    ),
)

# ── Lesson: Exceptions and File Handling ───────────────────────────────

PYTHON_PREP_LESSONS.append(
    _lesson(
        lesson_id="python-prep-errors",
        title="Exceptions and File Handling",
        description="Catch errors with try/except, use with open for files, and understand exception chaining.",
        difficulty="medium",
        xp_reward=80,
        prerequisites=["python-functions"],
        steps=[
            _explain(
                step_id="err-1",
                title="try/except/else/finally",
                content=(
                    "except handles errors, else runs only if no error occurred, finally always runs. "
                    "Avoid bare except: it also catches KeyboardInterrupt and SystemExit."
                ),
                code="try:\n    value = int(\"42\")\nexcept ValueError:\n    print(\"bad input\")\nelse:\n    print(\"parsed OK\")\nfinally:\n    print(\"cleanup\")",
                output="parsed OK\ncleanup",
                explanation="else runs because int(\"42\") succeeds; finally always runs.",
            ),
            _explain(
                step_id="err-2",
                title="with open for files",
                content=(
                    "with open(...) closes the file automatically, even if an error occurs. "
                    "Modes: r read, w write (overwrites), a append, b binary."
                ),
                code='with open("data.txt") as f:\n    text = f.read()\n# file is closed here',
                explanation="The context manager guarantees cleanup via __exit__.",
            ),
            _explain(
                step_id="err-3",
                title="Custom exceptions and chaining",
                content=(
                    "Create a custom exception by inheriting from Exception. "
                    "Use raise ... from e to chain exceptions and preserve the root cause."
                ),
                code="class ValidationError(Exception):\n    pass\ntry:\n    int(\"abc\")\nexcept ValueError as e:\n    raise RuntimeError(\"config invalid\") from e",
                explanation="ValidationError is a domain-specific error type; 'from e' keeps the original traceback.",
            ),
            _exercise(
                step_id="err-4",
                title="Safe integer parser",
                instruction="Write a function parse_int(s) that tries int(s) and returns None if it fails (catch ValueError).",
                starter_code="def parse_int(s):\n    # Your code here\n    pass",
                solution="def parse_int(s):\n    try:\n        return int(s)\n    except ValueError:\n        return None",
                tests=[{"input": None, "expected": None, "check": "parse_int_returns_none_on_bad_input"}],
                explanation="Catch ValueError from int() and return None instead of crashing.",
            ),
            _quiz(
                step_id="err-5",
                title="finally purpose",
                question="When does the finally block run?",
                options=["Only if an exception occurs", "Only if no exception occurs", "Always, no matter what", "Never"],
                correct_index=2,
                explanation="finally always runs, whether or not an exception was raised.",
            ),
        ],
    ),
)

# ── Lesson: Iterators and Generators ───────────────────────────────────

PYTHON_PREP_LESSONS.append(
    _lesson(
        lesson_id="python-prep-iter",
        title="Iterators and Generators",
        description="Build lazy sequences with yield, understand iterables vs iterators, use itertools.",
        difficulty="medium",
        xp_reward=80,
        prerequisites=["python-functions", "python-for-loops"],
        steps=[
            _explain(
                step_id="it-1",
                title="Iterable vs Iterator",
                content=(
                    "An iterable has __iter__; an iterator also has __next__ and remembers position. "
                    "A for loop calls iter() for you and keeps calling next() until StopIteration."
                ),
                code="nums = [1, 2, 3]\nit = iter(nums)\nprint(next(it))\nprint(next(it))",
                output="1\n2",
                explanation="list is iterable; iter() makes an iterator; next() pulls values one at a time.",
            ),
            _explain(
                step_id="it-2",
                title="Generator with yield",
                content=(
                    "A generator function uses yield to produce values lazily, one at a time. "
                    "It pauses at each yield and resumes later, using very little memory."
                ),
                code="def countdown(n):\n    while n > 0:\n        yield n\n        n -= 1\nprint(list(countdown(3)))",
                output="[3, 2, 1]",
                explanation="yield pauses the function; calling it again resumes from after the yield.",
            ),
            _explain(
                step_id="it-3",
                title="Generator exhaustion",
                content=(
                    "A generator is exhausted after one pass. Create a new generator to iterate again."
                ),
                code="g = (x for x in range(3))\nprint(list(g))\nprint(list(g))",
                output="[0, 1, 2]\n[]",
                explanation="The second list(g) is empty because the generator was already consumed.",
            ),
            _exercise(
                step_id="it-4",
                title="Even number generator",
                instruction="Write a generator evens(n) that yields even numbers from 0 up to (but not including) n.",
                starter_code="def evens(n):\n    # Your code here\n    pass",
                solution="def evens(n):\n    i = 0\n    while i < n:\n        yield i\n        i += 2",
                tests=[{"input": None, "expected": None, "check": "evens_yields_even_numbers"}],
                explanation="yield i produces each even number; the loop increments by 2.",
            ),
            _quiz(
                step_id="it-5",
                title="yield vs return",
                question="What is the difference between yield and return?",
                options=[
                    "return pauses; yield ends the function",
                    "yield pauses and keeps state; return ends the function",
                    "They are identical",
                    "return is for generators only",
                ],
                correct_index=1,
                explanation="yield suspends execution and can resume; return terminates the function.",
            ),
        ],
    ),
)

# ── Lesson: Context Managers ───────────────────────────────────────────

PYTHON_PREP_LESSONS.append(
    _lesson(
        lesson_id="python-prep-context",
        title="Context Managers",
        description="Use the with statement for automatic setup and cleanup, including custom context managers.",
        difficulty="medium",
        xp_reward=70,
        prerequisites=["python-functions", "python-errors"],
        steps=[
            _explain(
                step_id="ctx-1",
                title="with statement",
                content=(
                    "A context manager handles setup and cleanup around a block of code. "
                    "with open(...) is the most common example; the file closes automatically."
                ),
                code="with open(\"notes.txt\", \"w\") as f:\n    f.write(\"hello\")\n# file is closed automatically",
                explanation="__enter__ runs before the block; __exit__ runs after, even on errors.",
            ),
            _explain(
                step_id="ctx-2",
                title="contextlib.contextmanager",
                content=(
                    "Use @contextmanager with a single yield to create a context manager easily. "
                    "Code before yield is setup; code after yield is cleanup."
                ),
                code="from contextlib import contextmanager\n@contextmanager\ndef timer():\n    import time\n    start = time.time()\n    try:\n        yield\n    finally:\n        print(f\"took {time.time() - start:.2f}s\")",
                explanation="Setup before yield, cleanup in finally after yield.",
            ),
            _exercise(
                step_id="ctx-3",
                title="Simple timer context manager",
                instruction="Create a context manager using @contextmanager that prints \"started\" on enter and \"finished\" on exit.",
                starter_code="from contextlib import contextmanager\n@contextmanager\ndef my_timer():\n    # Your code here\n    pass",
                solution="from contextlib import contextmanager\n@contextmanager\ndef my_timer():\n    print(\"started\")\n    try:\n        yield\n    finally:\n        print(\"finished\")",
                tests=[{"input": None, "expected": None, "check": "context_manager_prints_start_and_finish"}],
                explanation="print before yield is setup; print after yield (in finally) is cleanup.",
            ),
            _quiz(
                step_id="ctx-4",
                title="Cleanup guarantee",
                question="Why is cleanup guaranteed in a context manager?",
                options=["Because Python is magic", "Because __exit__ runs even if an error occurs", "Because the with block always succeeds", "Because generators never fail"],
                correct_index=1,
                explanation="__exit__ is called whether the block completes normally or raises an exception.",
            ),
        ],
    ),
)

# ── Lesson: Modules and Packages ───────────────────────────────────────

PYTHON_PREP_LESSONS.append(
    _lesson(
        lesson_id="python-prep-modules",
        title="Modules, Packages and Environments",
        description="Use __main__, virtual environments, pip, requirements.txt, and avoid circular imports.",
        difficulty="easy",
        xp_reward=60,
        prerequisites=["python-functions"],
        steps=[
            _explain(
                step_id="mod-1",
                title="__main__ check",
                content=(
                    "if __name__ == \"__main__\": runs code only when the file is executed directly. "
                    "Importing the file from another module will not trigger it."
                ),
                code="def main():\n    print(\"running\")\nif __name__ == \"__main__\":\n    main()",
                explanation="When imported, __name__ is the module name, so main() is not called.",
            ),
            _explain(
                step_id="mod-2",
                title="Virtual environments",
                content=(
                    "A virtual environment is an isolated Python environment per project. "
                    "It avoids dependency conflicts between projects."
                ),
                code="python -m venv .venv\nsource .venv/bin/activate     # Windows: .venv\\Scripts\\activate\npip install requests",
                explanation="Each project gets its own site-packages directory.",
            ),
            _explain(
                step_id="mod-3",
                title="requirements.txt",
                content=(
                    "requirements.txt lists project dependencies, ideally with pinned versions. "
                    "It lets anyone reproduce your environment."
                ),
                code="pip freeze > requirements.txt\npip install -r requirements.txt",
                explanation="pip freeze records exact versions; pip install -r reinstalls them.",
            ),
            _explain(
                step_id="mod-4",
                title="Circular imports",
                content=(
                    "Two modules importing each other causes ImportError or partially loaded modules. "
                    "Fix by restructuring, moving the import inside a function, or extracting shared code."
                ),
                explanation="Break the cycle by importing inside a function or using a third shared module.",
            ),
            _exercise(
                step_id="mod-5",
                title="Guard the main block",
                instruction="Add an if __name__ == \"__main__\": guard so main() only runs when the file is executed directly.",
                starter_code="def main():\n    print(\"running\")",
                solution="def main():\n    print(\"running\")\nif __name__ == \"__main__\":\n    main()",
                tests=[{"input": None, "expected": None, "check": "main_guarded_by_name_check"}],
                explanation="The guard prevents main() from running on import.",
            ),
            _quiz(
                step_id="mod-6",
                title="pip vs conda",
                question="What does pip install vs conda install do?",
                options=[
                    "Both do the same thing",
                    "pip installs Python packages from PyPI; conda manages packages and environments for many languages",
                    "conda is only for Python",
                    "pip manages system packages",
                ],
                correct_index=1,
                explanation="pip is Python-specific (PyPI); conda is language-agnostic and manages environments too.",
            ),
        ],
    ),
)

__all__ = ["PYTHON_PREP_LESSONS"]