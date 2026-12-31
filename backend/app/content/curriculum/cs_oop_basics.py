"""Unpublished replacement for the legacy OOP foundation; formative only."""
from .nexus_lesson import lesson, explain, choice, order, check, teaching_case
LESSON_ID = "cs_oop_basics_01"
VERSION = "2.0.0"
SKILL_ID = "cs_fundamentals.oops"
COMPANY_RELEVANCE = []
EST_MINUTES = 17
XP_REWARD = 0
ALIAS = """class Counter:
    def __init__(self):
        self.value = 0
    def increment(self):
        self.value += 1
a = Counter()
b = a
b.increment()
print(a.value, b.value)
"""
SEPARATE = """class Counter:
    def __init__(self):
        self.value = 0
    def increment(self):
        self.value += 1
a = Counter()
b = Counter()
b.increment()
print(a.value, b.value)
"""
OOP_BASICS_LESSON = lesson("cs_oop_basics", LESSON_ID, SKILL_ID,
    "OOP fundamentals: identity, state and behavior", EST_MINUTES,
    ["Trace object identity and state; compare encapsulation, polymorphism and composition."],
    [explain("feel","Feel · two names, one object","Assigning a Python object to another name does not copy it. State changes may be visible through both names."),
     explain("discover","Discover · compare object identities","Inspect two short programs with different construction choices.",teaching_cases=[teaching_case("Alias",ALIAS,"1 1","Both names reference the same object."),teaching_case("Separate objects",SEPARATE,"0 1","Each constructor call creates a separate instance.")]),
     choice("predict","Predict · alias mutation","If b = a and b.increment() runs twice starting from zero, a.value is?",["0","2","1","An exception"],1,"a and b refer to the same instance."),
     order("build","Build · object interaction","Order the operations to initialize and mutate one object.",["Read updated value","Define class","Call increment","Construct instance"],[1,3,2,0]),
     choice("break","Break · interface invariant","A counter must never be negative. Which design best protects the invariant?",["Let any caller set any value","Rename the class","Validate changes through methods","Use inheritance for every class"],2,"Validating mutations through a supported interface protects state in normal use."),
     explain("contrast","Contrast · four concepts","Abstraction exposes essential behavior; encapsulation keeps invariants within a boundary; inheritance models a substitutable subtype; polymorphism lets callers use equivalent behavioral interfaces. Composition delegates to collaborators. Python underscore conventions do not create absolute privacy."),
     choice("transfer","Transfer · substitute behavior","Two objects implement a compatible draw() method. A function calls draw() without checking the concrete class. Which concept is at work?",["Aliasing only","Parsing","A constructor","Polymorphism"],3,"A shared behavioral interface is used with different implementations."),
     explain("return","Return · choose a design","Create a small example of independent instances and explain the difference from aliases. Name an invariant, its enforcing method and one test.")],
    [check("instance","What creates a separate instance?",["Calling Counter() again","b = a","Renaming a","Printing a"],0,"A new constructor call creates another object."),
     check("contract","What matters most for substitutability?",["Identical class names","Preserving the caller's behavioral contract","Same source file","Same memory address"],1,"Behavioral compatibility matters."),
     check("has","A Checkout holds a FeePolicy collaborator. What is this?",["Recursion","Aliasing only","Composition","Compilation"],2,"A collaborator is composed into the object."),
     check("privacy","Does a Python underscore alone make all access impossible?",["Always","Only in methods","Only in a subclass","No"],3,"It is a convention, not a security boundary.")],
    ["docs/BOUNTYCODE_FINAL_PRD.md","backend/app/content/curriculum/cs_oop_basics.py (pinned baseline)"],version=VERSION,module_id="computer_science:oop_basics",language="python")
