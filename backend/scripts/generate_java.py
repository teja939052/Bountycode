"""Generate Java batch2 lessons (71 lessons to reach 100)."""
import os, json

BACKEND_DATA = "D:\\Project-Fremen\\backend\\app\\data"

HEADER = '''"""Hand-crafted lesson content for Java batch2.

Lesson ID format: java-l{level:02d}-{lesson:02d}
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


HAND_CRAFTED_JAVA_BATCH2_LESSONS: dict[str, dict[str, Any]] = {}

HAND_CRAFTED_JAVA_BATCH2_LESSONS.update(dict([
'''

FOOTER = '''    ]))
'''


def esc_triple(s):
    return s.replace('"""', r'\""\""\"')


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
        p.append(esc_triple(l["code_example"].rstrip("\n")))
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
        p.append(esc_triple(ex["starter_code"].rstrip("\n")))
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

JAVA = []

JAVA.append(mk("java-l04-06",
    "Java is statically typed: every variable has a declared type. "
    "Classes are blueprints; main(String[] args) is the entry point.",
    "Java is like a strict factory — everything must be declared before use.",
    "Java basics",
    "public class Main {\n    public static void main(String[] args) {\n        System.out.println(\"Hello\");\n    }\n}",
    'public class Main {\n    public static void main(String[] args) {\n        System.out.println("Hello");\n    }\n}',
    "Forgetting public class matches filename", "File name must match public class name.",
    "public class Main with main printing Hello.",
    'public class Main {\n    // TODO public static void main(String[] args) {\n    // TODO     System.out.println("Hello");\n    // TODO }\n}',
    'public static void main(String[] args) {\n    System.out.println("Hello");\n}',
    "Hello",
    {"question": "Java entry point?", "options": ["main", "start", "run", "init"], "correct": 0,
     "explanation": "public static void main(String[] args) is the entry point."},
    ["statically typed", "public class matches filename", "main entry point"],
    "Learn variables next."))

JAVA.append(mk("java-l04-07",
    "Primitive types: int, double, char, boolean. Wrapper classes: Integer, Double. "
    "int a = 5; Integer b = Integer.valueOf(5); (autoboxing).",
    "Primitives are like raw materials; wrappers are like packaged goods.",
    "Primitive types",
    "int x = 5;\nInteger y = Integer.valueOf(x);  // autoboxing",
    'int x = 5;\nInteger y = Integer.valueOf(x);\nSystem.out.println(y);',
    "Confusing int with Integer", "int is primitive, Integer is an object (autoboxed).",
    "int x=5, Integer y=Integer.valueOf(x), print y.",
    'int x = 5;\n// TODO Integer y = Integer.valueOf(x);\n// TODO System.out.println(y);',
    'Integer y = Integer.valueOf(x);\nSystem.out.println(y);',
    "5",
    {"question": "Autoboxing is?", "options": ["primitive to wrapper", "wrapper to primitive", "both", "none"], "correct": 0,
     "explanation": "Autoboxing converts primitive to wrapper automatically."},
    ["int, double, char, boolean", "Integer, Double wrappers", "autoboxing"],
    "Learn operators next."))

JAVA.append(mk("java-l04-08",
    "Operators: +, -, *, /, %, ++, --, ==, !=, <, >, &&, ||, !. "
    "int division truncates: 7 / 2 = 3.",
    "Operators are like math and logic symbols.",
    "Operators",
    "int a = 7, b = 2;\nSystem.out.println(a / b);  // 3\nSystem.out.println(a % b);  // 1",
    'int a = 7, b = 2;\nSystem.out.println(a / b);\nSystem.out.println(a % b);',
    "Integer division truncates", "Use double for decimal division.",
    "a=7,b=2, print a/b, a%b.",
    'int a = 7, b = 2;\n// TODO System.out.println(a / b);\n// TODO System.out.println(a % b);',
    'System.out.println(a / b);\nSystem.out.println(a % b);',
    "3\n1",
    {"question": "7 / 2 in Java is?", "options": ["3", "3.5", "1", "4"], "correct": 0,
     "explanation": "Integer division truncates to 3."},
    ["+ - * / % ++ --", "int division truncates", "&& || ! logical"],
    "Learn conditions next."))

JAVA.append(mk("java-l05-06",
    "if / else if / else with blocks in braces {}. "
    "switch(expr) { case X: ... break; } for discrete values.",
    "Conditions are like decision points.",
    "if/else/switch",
    "int x = 5;\nif (x > 0) System.out.println(\"pos\");\nelse System.out.println(\"non-pos\");",
    'int x = 5;\nif (x > 0) System.out.println("pos");\nelse System.out.println("non-pos");',
    "Forgetting break in switch", "Add break to avoid fall-through.",
    "x=5, if/else print pos/non-pos.",
    'int x = 5;\n// TODO if (x > 0) System.out.println("pos");\n// TODO else System.out.println("non-pos");',
    'System.out.println("pos");\nSystem.out.println("non-pos");',
    "pos",
    {"question": "Blocks in Java use?", "options": ["{} braces", "indentation", "end keyword", "parentheses"], "correct": 0,
     "explanation": "Java uses curly braces for blocks."},
    ["if/else if/else", "switch with break", "{} blocks"],
    "Learn loops next."))

JAVA.append(mk("java-l05-07",
    "for (init; condition; update) { } loop. while (cond) { }. do-while { } while (cond).",
    "Loops repeat code blocks.",
    "Loops",
    "for (int i = 0; i < 3; i++) System.out.println(i);",
    'for (int i = 0; i < 3; i++) System.out.println(i);',
    "Off-by-one in loop bound", "Use i < n for 0..n-1.",
    "for i=0;i<3;i++ print i.",
    'for (int i = 0; i < 3; i++) {\n    // TODO System.out.println(i);\n}',
    'System.out.println(i);',
    "0\n1\n2",
    {"question": "for init;condition;update runs?", "options": ["init once, condition each, update after", "all each time", "init each time", "never"], "correct": 0,
     "explanation": "Init once, condition each iteration, update after each body."},
    ["for/while/do-while", "off-by-one care", "i < n for 0..n-1"],
    "Learn arrays next."))

JAVA.append(mk("java-l05-08",
    "Arrays: int[] arr = new int[5]; or int[] arr = {1, 2, 3};. Fixed size. arr.length.",
    "An array is like a fixed row of boxes.",
    "Arrays",
    "int[] arr = {1, 2, 3};\nSystem.out.println(arr.length);  // 3",
    'int[] arr = {1, 2, 3};\nSystem.out.println(arr.length);',
    "Accessing negative or >= length index", "Check 0 <= i < arr.length.",
    "arr={1,2,3}, print arr.length.",
    'int[] arr = {1, 2, 3};\n// TODO System.out.println(arr.length);',
    'System.out.println(arr.length);',
    "3",
    {"question": "Array size is?", "options": ["fixed", "dynamic", "growable", "unlimited"], "correct": 0,
     "explanation": "Java arrays have fixed size after creation."},
    ["int[] arr = new int[n]", "arr.length", "fixed size"],
    "Learn ArrayList next."))

JAVA.append(mk("java-l06-06",
    "ArrayList<E> from java.util is a resizable list. add(), get(), size(), remove().",
    "ArrayList is like a resizable array.",
    "ArrayList",
    "ArrayList<String> list = new ArrayList<>();\nlist.add(\"A\");\nSystem.out.println(list.size());",
    'import java.util.ArrayList;\nArrayList<String> list = new ArrayList<>();\nlist.add("A");\nSystem.out.println(list.size());',
    "Forgetting import", "Import java.util.ArrayList.",
    "ArrayList add A, print size.",
    'import java.util.ArrayList;\nArrayList<String> list = new ArrayList<>();\n// TODO list.add("A");\n// TODO System.out.println(list.size());',
    'list.add("A");\nSystem.out.println(list.size());',
    "1",
    {"question": "ArrayList is?", "options": ["resizable", "fixed", "sorted", "unique"], "correct": 0,
     "explanation": "ArrayList grows as elements are added."},
    ["ArrayList<E> resizable", "add/get/size/remove", "import java.util.ArrayList"],
    "Learn HashMap next."))

JAVA.append(mk("java-l06-07",
    "HashMap<K,V> from java.util stores key-value pairs. put(), get(), containsKey().",
    "HashMap is like a dictionary — look up values by key.",
    "HashMap",
    "HashMap<String, Integer> m = new HashMap<>();\nm.put(\"a\", 1);\nSystem.out.println(m.get(\"a\"));",
    'import java.util.HashMap;\nHashMap<String, Integer> m = new HashMap<>();\nm.put("a", 1);\nSystem.out.println(m.get("a"));',
    "get returns null for missing key", "Use containsKey() to check first.",
    "HashMap put a=1, print get(a).",
    'import java.util.HashMap;\nHashMap<String, Integer> m = new HashMap<>();\n// TODO m.put("a", 1);\n// TODO System.out.println(m.get("a"));',
    'm.put("a", 1);\nSystem.out.println(m.get("a"));',
    "1",
    {"question": "HashMap get missing returns?", "options": ["null", "0", "-1", "error"], "correct": 0,
     "explanation": "HashMap.get returns null if key absent."},
    ["HashMap<K,V> key-value", "put/get/containsKey", "null for missing"],
    "Learn String next."))

JAVA.append(mk("java-l06-08",
    "String is immutable. Use StringBuilder for mutable string building. "
    "String methods: length(), substring(), equals().",
    "String is like sealed text; StringBuilder is like an editable draft.",
    "Strings",
    "String s = \"hello\";\nSystem.out.println(s.length());  // 5",
    'String s = "hello";\nSystem.out.println(s.length());',
    "Comparing strings with ==", "Use equals() for content comparison.",
    "s=\"hello\", print s.length().",
    'String s = "hello";\n// TODO System.out.println(s.length());',
    'System.out.println(s.length());',
    "5",
    {"question": "Compare strings with?", "options": ["equals()", "==", "compareTo()", "is()"], "correct": 0,
     "explanation": "Use equals() for string content comparison."},
    ["String immutable", "StringBuilder mutable", "equals() for comparison"],
    "Learn OOP next."))

JAVA.append(mk("java-l07-06",
    "class defines fields and methods. Constructor same name as class. "
    "this refers to current instance.",
    "A class is like a blueprint; this is \"this object\".",
    "Class and constructor",
    "class Box {\n    int w;\n    Box(int w) { this.w = w; }\n}",
    'class Box {\n    int w;\n    Box(int w) { this.w = w; }\n}\nBox b = new Box(5);\nSystem.out.println(b.w);',
    "Forgetting this.", "Use this.field to disambiguate from parameters.",
    "class Box int w, Box(int w) this.w=w, new Box(5) print w.",
    'class Box {\n    int w;\n    // TODO Box(int w) { this.w = w; }\n}\nBox b = new Box(5);\nSystem.out.println(b.w);',
    'Box(int w) { this.w = w; }',
    "5",
    {"question": "this refers to?", "options": ["current instance", "class", "parent", "nothing"], "correct": 0,
     "explanation": "this is the current instance."},
    ["class blueprint", "constructor same name", "this = instance"],
    "Learn inheritance next."))

JAVA.append(mk("java-l07-07",
    "Inheritance: class Child extends Parent. Child inherits public/protected members. "
    "super calls parent constructor/method.",
    "Inheritance is like a child building on a parent.",
    "Inheritance",
    "class Parent { void show() { System.out.println(\"P\"); } }\nclass Child extends Parent {}",
    'class Parent { void show() { System.out.println("P"); } }\nclass Child extends Parent {}\nChild c = new Child();\nc.show();',
    "Forgetting super() in constructor", "Call super() to invoke parent constructor.",
    "class Parent show, class Child extends Parent, c.show().",
    'class Parent { void show() { System.out.println("P"); } }\nclass Child extends Parent {\n    // TODO }\n}\nChild c = new Child();\nc.show();',
    '',
    "P",
    {"question": "extends keyword?", "options": ["inherits", "implements", "creates", "deletes"], "correct": 0,
     "explanation": "extends creates inheritance."},
    ["class Child extends Parent", "super() parent constructor", "inherits public/protected"],
    "Learn polymorphism next."))

JAVA.append(mk("java-l07-08",
    "Polymorphism: Parent ref = new Child();. Override methods with @Override. "
    "Dynamic dispatch calls child's overridden method.",
    "Polymorphism is like a remote working with different devices.",
    "Polymorphism",
    "class P { void m() { System.out.println(\"P\"); } }\nclass C extends P { @Override void m() { System.out.println(\"C\"); } }\nP p = new C();\np.m();",
    'class P { void m() { System.out.println("P"); } }\nclass C extends P { @Override void m() { System.out.println("C"); } }\nP p = new C();\np.m();',
    "Missing @Override", "Use @Override to ensure correct override.",
    "class P m, class C extends P @Override m, P p=new C(), p.m().",
    'class P { void m() { System.out.println("P"); } }\nclass C extends P {\n    // TODO @Override void m() { System.out.println("C"); }\n}\nP p = new C();\np.m();',
    '@Override\nvoid m() { System.out.println("C"); }',
    "C",
    {"question": "Dynamic dispatch calls?", "options": ["overridden method", "parent method", "static method", "nothing"], "correct": 0,
     "explanation": "Calls the overridden child method at runtime."},
    ["Parent ref = new Child()", "@Override override", "dynamic dispatch"],
    "Learn interfaces next."))

JAVA.append(mk("java-l08-06",
    "interface defines a contract. class Impl implements Interface. "
    "Java 8+: default methods in interfaces.",
    "An interface is like a contract that classes must fulfill.",
    "Interface",
    "interface Drawable { void draw(); }\nclass Circle implements Drawable { public void draw() { System.out.println(\"circle\"); } }",
    'interface Drawable { void draw(); }\nclass Circle implements Drawable { public void draw() { System.out.println("circle"); } }\nDrawable d = new Circle();\nd.draw();',
    "Missing public in implementing method", "Implementing methods must be public.",
    "interface Drawable draw, class Circle implements, d.draw().",
    'interface Drawable { void draw(); }\nclass Circle implements Drawable {\n    // TODO public void draw() { System.out.println("circle"); }\n}\nDrawable d = new Circle();\nd.draw();',
    'public void draw() { System.out.println("circle"); }',
    "circle",
    {"question": "A class uses? to implement interface", "options": ["implements", "extends", "uses", "inherits"], "correct": 0,
     "explanation": "implements keyword for interfaces."},
    ["interface contract", "implements keyword", "default methods Java 8+"],
    "Learn exceptions next."))

JAVA.append(mk("java-l08-07",
    "Exceptions: try/catch/finally. throw new Exception(\"msg\"). "
    "Checked exceptions must be caught or declared throws.",
    "Exceptions are like error signals.",
    "Exceptions",
    "try {\n    int x = 1 / 0;\n} catch (ArithmeticException e) {\n    System.out.println(\"err\");\n}",
    'try {\n    int x = 1 / 0;\n} catch (ArithmeticException e) {\n    System.out.println("err");\n}',
    "Catching Exception too broadly", "Catch specific exception types.",
    "try x=1/0 catch ArithmeticException print err.",
    'try {\n    int x = 1 / 0;\n    // TODO }\n// TODO catch (ArithmeticException e) {\n// TODO     System.out.println("err");\n}',
    'System.out.println("err");',
    "err",
    {"question": "Checked exceptions must?", "options": ["be caught or declared", "be ignored", "always crash", "never happen"], "correct": 0,
     "explanation": "Checked exceptions require catch or throws declaration."},
    ["try/catch/finally", "throw new Exception", "catch specific types"],
    "Learn collections next."))

JAVA.append(mk("java-l08-08",
    "Collections Framework: List, Set, Map interfaces. ArrayList, HashSet, HashMap implementations.",
    "Collections are like containers for groups of objects.",
    "Collections",
    "List<String> list = new ArrayList<>();\nlist.add(\"A\");\nSet<String> set = new HashSet<>();",
    'import java.util.*;\nList<String> list = new ArrayList<>();\nlist.add("A");\nSet<String> set = new HashSet<>();',
    "Using raw types", "Use generics: ArrayList<String> not ArrayList.",
    "List add A, Set HashSet.",
    'import java.util.*;\n// TODO List<String> list = new ArrayList<>();\n// TODO list.add("A");\n// TODO Set<String> set = new HashSet<>();',
    'list.add("A");\nSet<String> set = new HashSet<>();',
    "(collections created)",
    {"question": "Collections Framework includes?", "options": ["List, Set, Map", "only arrays", "only strings", "nothing"], "correct": 0,
     "explanation": "List, Set, Map are core collection interfaces."},
    ["List/Set/Map interfaces", "ArrayList/HashSet/HashMap impls", "use generics"],
    "Learn generics next."))

JAVA.append(mk("java-l08-09",
    "Generics: Box<T> with type parameter. Box<String> b = new Box<>();. "
    "Type safety at compile time.",
    "Generics are like templates — one class, many types.",
    "Generics",
    "Box<String> b = new Box<>();\nb.set(\"hello\");\nString s = b.get();",
    'class Box<T> {\n    private T value;\n    public void set(T v) { value = v; }\n    public T get() { return value; }\n}\nBox<String> b = new Box<>();\nb.set("hello");\nSystem.out.println(b.get());',
    "Using raw type Box", "Always specify type parameter: Box<String>.",
    "Box<String> b, set hello, print get().",
    'class Box<T> {\n    private T value;\n    public void set(T v) { value = v; }\n    public T get() { return value; }\n}\n// TODO Box<String> b = new Box<>();\n// TODO b.set("hello");\n// TODO System.out.println(b.get());',
    'b.set("hello");\nSystem.out.println(b.get());',
    "hello",
    {"question": "Box<String> means?", "options": ["T is String", "T is box", "T is number", "nothing"], "correct": 0,
     "explanation": "Type parameter T is bound to String."},
    ["Box<T> type parameter", "compile-time type safety", "diamond operator <>"],
    "Learn streams next."))

JAVA.append(mk("java-l09-06",
    "Streams: list.stream().filter().collect(). "
    "Stream API processes collections functionally.",
    "Streams are like assembly lines — filter, map, collect.",
    "Streams",
    "List<Integer> nums = Arrays.asList(1, 2, 3, 4);\nint sum = nums.stream().filter(n -> n % 2 == 0).mapToInt(Integer::intValue).sum();",
    'import java.util.*;\nList<Integer> nums = Arrays.asList(1, 2, 3, 4);\nint sum = nums.stream().filter(n -> n % 2 == 0).mapToInt(Integer::intValue).sum();\nSystem.out.println(sum);',
    "Streams are lazy", "Terminal operation (collect, sum) triggers execution.",
    "nums stream filter even sum.",
    'import java.util.*;\nList<Integer> nums = Arrays.asList(1, 2, 3, 4);\n// TODO int sum = nums.stream().filter(n -> n % 2 == 0).mapToInt(Integer::intValue).sum();\n// TODO System.out.println(sum);',
    'int sum = nums.stream().filter(n -> n % 2 == 0).mapToInt(Integer::intValue).sum();\nSystem.out.println(sum);',
    "6",
    {"question": "Streams are?", "options": ["lazy until terminal", "eager always", "mutable", "sorted"], "correct": 0,
     "explanation": "Intermediate ops are lazy; terminal op executes."},
    ["stream().filter().collect()", "lazy intermediate", "terminal triggers"],
    "Learn lambdas next."))

JAVA.append(mk("java-l09-07",
    "Lambda: (params) -> body. Used with functional interfaces (one abstract method).",
    "Lambdas are like anonymous functions.",
    "Lambdas",
    "Runnable r = () -> System.out.println(\"hi\");\nr.run();",
    'Runnable r = () -> System.out.println("hi");\nr.run();',
    "Lambda with multiple statements", "Use braces {} for multi-statement body.",
    "Runnable r = () -> println hi, r.run().",
    'Runnable r = () -> System.out.println("hi");\n// TODO r.run();',
    'r.run();',
    "hi",
    {"question": "Lambda syntax?", "options": ["(params) -> body", "function name()", "class name {}", "nothing"], "correct": 0,
     "explanation": "(params) -> body is lambda syntax."},
    ["(params) -> body", "functional interfaces", "anonymous functions"],
    "Learn I/O next."))

JAVA.append(mk("java-l09-08",
    "java.nio.file.Files: Files.readAllLines(path), Files.write(path, bytes). "
    "Paths.get(\"file.txt\") creates Path.",
    "Files is like a modern file utility.",
    "Files I/O",
    "import java.nio.file.*;\nList<String> lines = Files.readAllLines(Paths.get(\"file.txt\"));",
    'import java.nio.file.*;\njava.nio.file.Path p = java.nio.file.Paths.get("file.txt");\nList<String> lines = Files.readAllLines(p);',
    "Not handling IOException", "Catch or declare IOException.",
    "Files.readAllLines(Paths.get(file.txt)).",
    'import java.nio.file.*;\n// TODO java.nio.file.Path p = java.nio.file.Paths.get("file.txt");\n// TODO List<String> lines = Files.readAllLines(p);',
    'List<String> lines = Files.readAllLines(p);',
    "(reads lines)",
    {"question": "Files.readAllLines returns?", "options": ["List<String>", "String", "byte[]", "nothing"], "correct": 0,
     "explanation": "readAllLines returns List<String>."},
    ["java.nio.file.Files", "Paths.get", "IOException handling"],
    "Learn threads next."))

JAVA.append(mk("java-l10-06",
    "Threads: extends Thread or implements Runnable. t.start() begins execution. "
    "t.join() waits for completion.",
    "Threads are like concurrent workers.",
    "Threads",
    "class MyThread extends Thread {\n    public void run() { System.out.println(\"running\"); }\n}\nMyThread t = new MyThread();\nt.start();",
    'class MyThread extends Thread {\n    public void run() { System.out.println("running"); }\n}\nMyThread t = new MyThread();\nt.start();',
    "Calling run() directly", "Use start() to create new thread; run() executes in current thread.",
    "MyThread extends Thread run, t.start().",
    'class MyThread extends Thread {\n    // TODO public void run() { System.out.println("running"); }\n}\nMyThread t = new MyThread();\n// TODO t.start();',
    't.start();',
    "running",
    {"question": "To start thread use?", "options": ["start()", "run()", "begin()", "launch()"], "correct": 0,
     "explanation": "start() begins a new thread."},
    ["extends Thread/implements Runnable", "start() not run()", "join() waits"],
    "Learn synchronization next."))

JAVA.append(mk("java-l10-07",
    "synchronized keyword prevents concurrent access. "
    "synchronized method or synchronized block.",
    "synchronized is like a mutex lock.",
    "Synchronization",
    "public synchronized void increment() { count++; }",
    'public synchronized void increment() { count++; }',
    "Forgetting synchronized on shared data", "Use synchronized for thread-safe access.",
    "public synchronized void increment() count++.",
    'public // TODO synchronized void increment() { count++; }',
    'synchronized void increment() { count++; }',
    "(synchronized method)",
    {"question": "synchronized prevents?", "options": ["concurrent access", "compilation", "instantiation", "nothing"], "correct": 0,
     "explanation": "synchronized prevents concurrent thread access."},
    ["synchronized method/block", "thread-safe access", "prevents race conditions"],
    "Learn collections concurrent next."))

JAVA.append(mk("java-l10-08",
    "java.util.concurrent: ConcurrentHashMap, ExecutorService, Future. "
    "ExecutorService es = Executors.newFixedThreadPool(4);",
    "Concurrent utilities are like advanced thread management.",
    "Concurrent utilities",
    "ExecutorService es = Executors.newFixedThreadPool(4);\nes.submit(() -> System.out.println(\"task\"));",
    'import java.util.concurrent.*;\nExecutorService es = Executors.newFixedThreadPool(4);\nes.submit(() -> System.out.println("task"));',
    "Forgetting shutdown", "Call es.shutdown() to release threads.",
    "ExecutorService newFixedThreadPool(4), submit task.",
    'import java.util.concurrent.*;\n// TODO ExecutorService es = Executors.newFixedThreadPool(4);\n// TODO es.submit(() -> System.out.println("task"));',
    'es.submit(() -> System.out.println("task"));',
    "(task submitted)",
    {"question": "ExecutorService needs?", "options": ["shutdown()", "start()", "init()", "nothing"], "correct": 0,
     "explanation": "shutdown() releases thread pool resources."},
    ["ConcurrentHashMap/ExecutorService/Future", "shutdown() required", "java.util.concurrent"],
    "Learn annotations next."))

JAVA.append(mk("java-l11-06",
    "Annotations: @Override, @Deprecated, @SuppressWarnings. Custom: @interface MyAnno {}.",
    "Annotations are like metadata labels.",
    "Annotations",
    "@Override\npublic String toString() { return \"obj\"; }",
    '@Override\npublic String toString() { return "obj"; }',
    "Creating invalid custom annotation", "Use @interface with proper elements.",
    "@Override toString return obj.",
    '@Override\n// TODO public String toString() { return "obj"; }',
    'public String toString() { return "obj"; }',
    "obj",
    {"question": "Annotations provide?", "options": ["metadata", "code", "data", "nothing"], "correct": 0,
     "explanation": "Annotations provide metadata to tools/compiler."},
    ["@Override/@Deprecated", "@interface custom", "metadata"],
    "Learn reflection next."))

JAVA.append(mk("java-l11-07",
    "Reflection: Class.forName(\"name\"), getDeclaredMethods(), getDeclaredFields(). "
    "Inspect classes at runtime.",
    "Reflection is like looking inside a class at runtime.",
    "Reflection",
    "Class<?> c = Class.forName(\"java.lang.String\");\nSystem.out.println(c.getName());",
    'Class<?> c = Class.forName("java.lang.String");\nSystem.out.println(c.getName());',
    "ClassNotFoundException", "Catch ClassNotFoundException for forName.",
    "Class.forName(String.class), print getName().",
    '// TODO Class<?> c = Class.forName("java.lang.String");\n// TODO System.out.println(c.getName());',
    'System.out.println(c.getName());',
    "java.lang.String",
    {"question": "Reflection uses?", "options": ["Class.forName", "newInstance", "cast", "instanceof"], "correct": 0,
     "explanation": "Class.forName loads a class by name."},
    ["Class.forName/getDeclaredMethods", "runtime inspection", "ClassNotFoundException"],
    "Learn enum next."))

JAVA.append(mk("java-l11-08",
    "enum: enum Day { MON, TUE, WED }. Enum has name(), ordinal(), values().",
    "Enum is like a set of named constants.",
    "Enum",
    "enum Day { MON, TUE }\nSystem.out.println(Day.MON);",
    'enum Day { MON, TUE }\nSystem.out.println(Day.MON);',
    "Comparing enum with ==", "Use equals() or == (enums allow ==).",
    "enum Day MON TUE, print Day.MON.",
    'enum Day { MON, TUE }\n// TODO System.out.println(Day.MON);',
    'System.out.println(Day.MON);',
    "MON",
    {"question": "Enum has?", "options": ["name(), ordinal(), values()", "only name()", "nothing", "only values()"], "correct": 0,
     "explanation": "Enums have name(), ordinal(), values() methods."},
    ["enum Day { MON, TUE }", "name()/ordinal()/values()", "== works for enums"],
    "Learn Optional next."))

JAVA.append(mk("java-l12-06",
    "Optional<T> from java.util avoids null. Optional.of(val), empty(), isPresent(), orElse().",
    "Optional is like a box that may or may not contain a value.",
    "Optional",
    "Optional<String> o = Optional.of(\"hi\");\nSystem.out.println(o.orElse(\"default\"));",
    'import java.util.Optional;\nOptional<String> o = Optional.of("hi");\nSystem.out.println(o.orElse("default"));',
    "Calling get() on empty Optional", "Use orElse() or isPresent() first.",
    "Optional.of(hi), print orElse(default).",
    'import java.util.Optional;\nOptional<String> o = Optional.of("hi");\n// TODO System.out.println(o.orElse("default"));',
    'System.out.println(o.orElse("default"));',
    "hi",
    {"question": "Optional avoids?", "options": ["null", "zero", "empty string", "nothing"], "correct": 0,
     "explanation": "Optional avoids NullPointerException from null."},
    ["Optional.of/empty/isPresent/orElse", "avoids null", "java.util.Optional"],
    "Learn dates next."))

JAVA.append(mk("java-l12-07",
    "java.time: LocalDate, LocalTime, LocalDateTime. DateTimeFormatter for parsing/formatting.",
    "java.time is like a modern calendar and clock.",
    "java.time",
    "LocalDate now = LocalDate.now();\nSystem.out.println(now);",
    'import java.time.LocalDate;\nLocalDate now = LocalDate.now();\nSystem.out.println(now);',
    "Using old java.util.Date", "Prefer java.time for new code.",
    "LocalDate now, print now.",
    'import java.time.LocalDate;\n// TODO LocalDate now = LocalDate.now();\n// TODO System.out.println(now);',
    'System.out.println(now);',
    "(current date)",
    {"question": "java.time includes?", "options": ["LocalDate, LocalTime", "java.util.Date only", "Calendar only", "nothing"], "correct": 0,
     "explanation": "java.time has LocalDate, LocalTime, LocalDateTime."},
    ["LocalDate/LocalTime/LocalDateTime", "DateTimeFormatter", "modern date-time API"],
    "Learn properties next."))

JAVA.append(mk("java-l12-08",
    "Properties: Properties props = new Properties(); props.setProperty(k, v); props.store().",
    "Properties is like key-value config storage.",
    "Properties",
    "Properties p = new Properties();\np.setProperty(\"key\", \"value\");\nSystem.out.println(p.getProperty(\"key\"));",
    'Properties p = new Properties();\np.setProperty("key", "value");\nSystem.out.println(p.getProperty("key"));',
    "Properties are strings only", "Keys and values are Strings.",
    "Properties setProperty key value, print getProperty.",
    'Properties p = new Properties();\n// TODO p.setProperty("key", "value");\n// TODO System.out.println(p.getProperty("key"));',
    'System.out.println(p.getProperty("key"));',
    "value",
    {"question": "Properties stores?", "options": ["String key-value", "any objects", "only ints", "nothing"], "correct": 0,
     "explanation": "Properties stores String key-value pairs."},
    ["Properties setProperty/getProperty", "String key-value", "config storage"],
    "Java core complete."))

JAVA.append(mk("java-l12-09",
    "abstract class cannot be instantiated. abstract methods have no body. "
    "Subclasses must implement abstract methods.",
    "abstract class is like an incomplete blueprint — subclasses finish it.",
    "abstract class",
    "abstract class Shape { abstract double area(); }\nclass Circle extends Shape { public double area() { return 3.14; } }",
    'abstract class Shape { abstract double area(); }\nclass Circle extends Shape { public double area() { return 3.14; } }\nShape s = new Circle();\nSystem.out.println(s.area());',
    "Instantiating abstract class", "Use concrete subclass.",
    "abstract Shape area, class Circle extends Shape area, new Circle print area.",
    'abstract class Shape { abstract double area(); }\nclass Circle extends Shape {\n    // TODO public double area() { return 3.14; }\n}\nShape s = new Circle();\nSystem.out.println(s.area());',
    'public double area() { return 3.14; }\nSystem.out.println(s.area());',
    "3.14",
    {"question": "abstract class can?", "options": ["not be instantiated", "be instantiated", "only main", "nothing"], "correct": 0,
     "explanation": "abstract classes cannot be instantiated directly."},
    ["abstract class no instance", "abstract methods no body", "subclasses implement"],
    "Learn final next."))

JAVA.append(mk("java-l12-10",
    "final: final variable = constant, final method = cannot override, final class = cannot extend.",
    "final is like a lock — prevents change.",
    "final",
    "final int X = 10;\nfinal void method() {}\nfinal class C {}",
    'final int X = 10;\nSystem.out.println(X);',
    "Changing final variable", "final variables are constants.",
    "final int X=10, print X.",
    'final int X = 10;\n// TODO System.out.println(X);',
    'System.out.println(X);',
    "10",
    {"question": "final variable is?", "options": ["constant", "mutable", "static only", "nothing"], "correct": 0,
     "explanation": "final variables cannot be reassigned."},
    ["final = constant/cannot override/cannot extend", "prevents change", "immutable reference"],
    "Learn static next."))

JAVA.append(mk("java-l12-11",
    "static: belongs to class, not instance. static method, static variable, static block. "
    "Access via ClassName.member.",
    "static is like a shared resource for all instances.",
    "static",
    "class Counter { static int count = 0; }\nSystem.out.println(Counter.count);",
    'class Counter { static int count = 0; }\nSystem.out.println(Counter.count);',
    "Accessing static via instance (works but discouraged)", "Use ClassName.member for static.",
    "class Counter static count=0, print Counter.count.",
    'class Counter { static int count = 0; }\n// TODO System.out.println(Counter.count);',
    'System.out.println(Counter.count);',
    "0",
    {"question": "static belongs to?", "options": ["class", "instance", "method", "nothing"], "correct": 0,
     "explanation": "static members belong to the class."},
    ["static = class-level", "ClassName.member access", "shared across instances"],
    "Learn inner classes next."))

JAVA.append(mk("java-l12-12",
    "Inner class: defined inside another class. Can access outer class members. "
    "static nested class does not need outer instance.",
    "Inner class is like a helper class inside another.",
    "Inner class",
    "class Outer { class Inner { void show() { System.out.println(\"inner\"); } } }",
    'class Outer {\n    class Inner { void show() { System.out.println("inner"); } }\n}\nOuter.Inner oi = new Outer().new Inner();\noi.show();',
    "Instantiating inner without outer", "Inner needs outer instance: new Outer().new Inner().",
    "class Outer class Inner show, new Outer().new Inner() show.",
    'class Outer {\n    class Inner { void show() { System.out.println("inner"); } }\n}\n// TODO Outer.Inner oi = new Outer().new Inner();\n// TODO oi.show();',
    'Outer.Inner oi = new Outer().new Inner();\noi.show();',
    "inner",
    {"question": "Inner class needs?", "options": ["outer instance", "static only", "nothing", "interface"], "correct": 0,
     "explanation": "Non-static inner class needs an outer instance."},
    ["inner class inside outer", "new Outer().new Inner()", "static nested needs no outer"],
    "Learn more collections next."))

JAVA.append(mk("java-l13-06",
    "LinkedList from java.util: doubly-linked list. addFirst, addLast, removeFirst, removeLast.",
    "LinkedList is like a chain — add/remove at ends quickly.",
    "LinkedList",
    "LinkedList<String> list = new LinkedList<>();\nlist.addFirst(\"A\");\nlist.addLast(\"B\");\nSystem.out.println(list.removeFirst());",
    'import java.util.LinkedList;\nLinkedList<String> list = new LinkedList<>();\nlist.addFirst("A");\nlist.addLast("B");\nSystem.out.println(list.removeFirst());',
    "removeFirst on empty list", "Check isEmpty() before removeFirst.",
    "LinkedList addFirst A addLast B removeFirst print.",
    'import java.util.LinkedList;\nLinkedList<String> list = new LinkedList<>();\n// TODO list.addFirst("A"); list.addLast("B");\n// TODO System.out.println(list.removeFirst());',
    'list.addFirst("A");\nlist.addLast("B");\nSystem.out.println(list.removeFirst());',
    "A",
    {"question": "LinkedList removeFirst removes?", "options": ["first element", "last element", "middle", "all"], "correct": 0,
     "explanation": "removeFirst() removes the first element."},
    ["doubly-linked list", "addFirst/addLast/removeFirst/removeLast", "isEmpty() check"],
    "Learn TreeSet next."))

JAVA.append(mk("java-l13-07",
    "TreeSet from java.util: sorted set of unique elements. Sorted by natural order or Comparator.",
    "TreeSet is like a sorted set — unique and ordered.",
    "TreeSet",
    "TreeSet<Integer> set = new TreeSet<>();\nset.add(3);\nset.add(1);\nset.add(2);\nSystem.out.println(set);  // [1, 2, 3]",
    'import java.util.TreeSet;\nTreeSet<Integer> set = new TreeSet<>();\nset.add(3);\nset.add(1);\nset.add(2);\nSystem.out.println(set);',
    "Adding non-Comparable elements", "Elements must be Comparable or provide Comparator.",
    "TreeSet add 3,1,2, print set.",
    'import java.util.TreeSet;\nTreeSet<Integer> set = new TreeSet<>();\n// TODO set.add(3); set.add(1); set.add(2);\n// TODO System.out.println(set);',
    'set.add(3);\nset.add(1);\nset.add(2);\nSystem.out.println(set);',
    "[1, 2, 3]",
    {"question": "TreeSet is?", "options": ["sorted unique set", "unsorted list", "map", "nothing"], "correct": 0,
     "explanation": "TreeSet stores unique elements in sorted order."},
    ["sorted unique set", "natural order or Comparator", "import java.util.TreeSet"],
    "Learn PriorityQueue next."))

JAVA.append(mk("java-l13-08",
    "PriorityQueue from java.util: queue ordered by priority (natural order or Comparator). "
    "poll() removes head (highest priority).",
    "PriorityQueue is like a triage — highest priority first.",
    "PriorityQueue",
    "PriorityQueue<Integer> pq = new PriorityQueue<>();\npq.offer(5);\npq.offer(1);\npq.offer(3);\nSystem.out.println(pq.poll());  // 1",
    'import java.util.PriorityQueue;\nPriorityQueue<Integer> pq = new PriorityQueue<>();\npq.offer(5);\npq.offer(1);\npq.offer(3);\nSystem.out.println(pq.poll());',
    "poll on empty queue", "Check isEmpty() before poll().",
    "PriorityQueue offer 5,1,3, poll = 1.",
    'import java.util.PriorityQueue;\nPriorityQueue<Integer> pq = new PriorityQueue<>();\n// TODO pq.offer(5); pq.offer(1); pq.offer(3);\n// TODO System.out.println(pq.poll());',
    'pq.offer(5);\npq.offer(1);\npq.offer(3);\nSystem.out.println(pq.poll());',
    "1",
    {"question": "PriorityQueue poll removes?", "options": ["highest priority (head)", "last element", "random", "nothing"], "correct": 0,
     "explanation": "poll() removes the head (smallest by natural order)."},
    ["min-heap priority queue", "offer/poll/isEmpty", "natural order or Comparator"],
    "Learn Streams more next."))

JAVA.append(mk("java-l14-06",
    "Streams: map, flatMap, reduce. "
    "list.stream().map(String::length).collect(Collectors.toList()).",
    "Streams transform collections functionally.",
    "Streams map/filter/reduce",
    "List<String> words = Arrays.asList(\"hi\", \"hello\");\nList<Integer> lens = words.stream().map(String::length).collect(Collectors.toList());",
    'import java.util.*;\nimport java.util.stream.Collectors;\nList<String> words = Arrays.asList("hi", "hello");\nList<Integer> lens = words.stream().map(String::length).collect(Collectors.toList());\nSystem.out.println(lens);',
    "Forgetting Collectors import", "Import java.util.stream.Collectors.",
    "words stream map length collect toList print.",
    'import java.util.*;\nimport java.util.stream.Collectors;\nList<String> words = Arrays.asList("hi", "hello");\n// TODO List<Integer> lens = words.stream().map(String::length).collect(Collectors.toList());\n// TODO System.out.println(lens);',
    'List<Integer> lens = words.stream().map(String::length).collect(Collectors.toList());\nSystem.out.println(lens);',
    "[2, 5]",
    {"question": "map does?", "options": ["transforms each element", "filters", "sorts", "nothing"], "correct": 0,
     "explanation": "map() transforms each element to another value."},
    ["map/flatMap/reduce", "Collectors.toList()", "functional style"],
    "Learn Optional more next."))

JAVA.append(mk("java-l14-07",
    "Optional: map, flatMap, orElseThrow. "
    "Optional<String> o = Optional.of(\"text\");\nint len = o.map(String::length).orElse(0);",
    "Optional is like a safe container for possibly-absent values.",
    "Optional map/flatMap",
    "Optional<String> o = Optional.of(\"text\");\nSystem.out.println(o.map(String::length).orElse(0));",
    'import java.util.Optional;\nOptional<String> o = Optional.of("text");\nSystem.out.println(o.map(String::length).orElse(0));',
    "orElseThrow when no default", "Use orElseThrow() to throw if absent.",
    "Optional.of(text), map length, orElse 0, print.",
    'import java.util.Optional;\nOptional<String> o = Optional.of("text");\n// TODO System.out.println(o.map(String::length).orElse(0));',
    'System.out.println(o.map(String::length).orElse(0));',
    "4",
    {"question": "orElse does?", "options": ["returns default if absent", "throws always", "returns null", "nothing"], "correct": 0,
     "explanation": "orElse(default) returns default if Optional is empty."},
    ["Optional map/flatMap/orElse", "safe null handling", "java.util.Optional"],
    "Learn serialization next."))

JAVA.append(mk("java-l14-08",
    "Serialization: implements Serializable. ObjectOutputStream.writeObject(obj), "
    "ObjectInputStream.readObject().",
    "Serialization is like saving an object's state to bytes.",
    "Serialization",
    "class Person implements Serializable { String name; }\nObjectOutputStream out = new ObjectOutputStream(Files.newOutputStream(path));\nout.writeObject(person);",
    'import java.io.*;\nclass Person implements Serializable { String name = \"Ada\"; }\nObjectOutputStream out = new ObjectOutputStream(new FileOutputStream(\"person.dat\"));\nout.writeObject(new Person());\nout.close();',
    "Not implementing Serializable", "Class must implement Serializable to be serialized.",
    "Person implements Serializable, writeObject, close.",
    'import java.io.*;\nclass Person implements Serializable { String name = "Ada"; }\n// TODO ObjectOutputStream out = new ObjectOutputStream(new FileOutputStream("person.dat"));\n// TODO out.writeObject(new Person());\n// TODO out.close();',
    'ObjectOutputStream out = new ObjectOutputStream(new FileOutputStream("person.dat"));\nout.writeObject(new Person());\nout.close();',
    "(writes person)",
    {"question": "Serializable is?", "options": ["marker interface", "class", "method", "nothing"], "correct": 0,
     "explanation": "Serializable is a marker interface (no methods)."},
    ["implements Serializable", "ObjectOutputStream/ObjectInputStream", "save object state"],
    "Learn BufferedReader next."))

JAVA.append(mk("java-l14-09",
    "BufferedReader from java.io: readLine() reads text line by line efficiently. "
    "BufferedWriter for writing.",
    "BufferedReader is like a buffered text reader.",
    "BufferedReader",
    "BufferedReader br = new BufferedReader(new FileReader(\"file.txt\"));\nString line = br.readLine();",
    'import java.io.*;\nBufferedReader br = new BufferedReader(new FileReader("file.txt"));\nString line = br.readLine();\nbr.close();',
    "Not closing reader", "Use try-with-resources or close().",
    "BufferedReader readLine print.",
    'import java.io.*;\n// TODO BufferedReader br = new BufferedReader(new FileReader("file.txt"));\n// TODO String line = br.readLine();\n// TODO br.close();',
    'String line = br.readLine();\nbr.close();',
    "(reads line)",
    {"question": "BufferedReader reads?", "options": ["line by line", "byte by byte", "whole file", "nothing"], "correct": 0,
     "explanation": "readLine() reads one line of text."},
    ["BufferedReader/BufferedWriter", "readLine()/write()", "close or try-with-resources"],
    "Learn try-with-resources next."))

JAVA.append(mk("java-l14-10",
    "try-with-resources: try (Resource r = ...) { } auto-closes r. "
    "Resource must implement AutoCloseable.",
    "try-with-resources is like auto-cleanup for resources.",
    "try-with-resources",
    "try (BufferedReader br = new BufferedReader(new FileReader(\"f.txt\"))) {\n    String line = br.readLine();\n}",
    'try (BufferedReader br = new BufferedReader(new FileReader("f.txt"))) {\n    String line = br.readLine();\n}',
    "Resource not AutoCloseable", "Only AutoCloseable resources work in try-with-resources.",
    "try(BufferedReader br=...) readLine.",
    'try (BufferedReader br = new BufferedReader(new FileReader("f.txt"))) {\n    // TODO String line = br.readLine();\n}',
    'String line = br.readLine();',
    "(auto-closes)",
    {"question": "try-with-resources requires?", "options": ["AutoCloseable resource", "any object", "static only", "nothing"], "correct": 0,
     "explanation": "Resource must implement AutoCloseable."},
    ["try (Resource r = ...)", "auto-closes", "AutoCloseable"],
    "Learn date/time next."))

JAVA.append(mk("java-l15-06",
    "java.time: LocalDate, LocalTime, LocalDateTime, Instant, Duration, Period. "
    "DateTimeFormatter for formatting.",
    "java.time is the modern date-time API.",
    "java.time",
    "LocalDateTime now = LocalDateTime.now();\nSystem.out.println(now);",
    'import java.time.LocalDateTime;\nLocalDateTime now = LocalDateTime.now();\nSystem.out.println(now);',
    "Using java.util.Date", "Prefer java.time (ISO-8601 based).",
    "LocalDateTime now, print now.",
    'import java.time.LocalDateTime;\n// TODO LocalDateTime now = LocalDateTime.now();\n// TODO System.out.println(now);',
    'System.out.println(now);',
    "(current datetime)",
    {"question": "java.time is?", "options": ["modern date-time API", "old Date only", "Calendar only", "nothing"], "correct": 0,
     "explanation": "java.time (JSR-310) is the modern date-time API."},
    ["LocalDate/LocalTime/LocalDateTime", "DateTimeFormatter", "ISO-8601 based"],
    "Learn method references next."))

JAVA.append(mk("java-l15-07",
    "Method reference: ClassName::methodName or instance::method. "
    "Shorter than lambda when calling existing method.",
    "Method reference is like referring to an existing method by name.",
    "Method reference",
    "list.forEach(System.out::println);",
    'import java.util.*;\nList<String> list = Arrays.asList("a", "b");\nlist.forEach(System.out::println);',
    "Wrong method signature", "Method reference must match functional interface signature.",
    "list.forEach(System.out::println).",
    'import java.util.*;\nList<String> list = Arrays.asList("a", "b");\n// TODO list.forEach(System.out::println);',
    'list.forEach(System.out::println);',
    "a\nb",
    {"question": "Method reference is?", "options": ["ClassName::method", "new method", "variable", "nothing"], "correct": 0,
     "explanation": "ClassName::methodName refers to an existing method."},
    ["ClassName::method or instance::method", "shorter than lambda", "match signature"],
    "Learn CompletableFuture next."))

JAVA.append(mk("java-l15-08",
    "CompletableFuture: async computation. CompletableFuture.supplyAsync(() -> value).thenApply(...).",
    "CompletableFuture is like a promise of future result.",
    "CompletableFuture",
    "CompletableFuture<Integer> f = CompletableFuture.supplyAsync(() -> 42);\nSystem.out.println(f.join());",
    'import java.util.concurrent.CompletableFuture;\nCompletableFuture<Integer> f = CompletableFuture.supplyAsync(() -> 42);\nSystem.out.println(f.join());',
    "Not joining/getting result", "Use join() or get() to retrieve result.",
    "CompletableFuture.supplyAsync(42), join print.",
    'import java.util.concurrent.CompletableFuture;\n// TODO CompletableFuture<Integer> f = CompletableFuture.supplyAsync(() -> 42);\n// TODO System.out.println(f.join());',
    'System.out.println(f.join());',
    "42",
    {"question": "CompletableFuture.join does?", "options": ["waits and returns result", "starts thread", "cancels", "nothing"], "correct": 0,
     "explanation": "join() waits for completion and returns the result."},
    ["supplyAsync/thenApply", "join()/get() result", "async computation"],
    "Learn modules next."))

JAVA.append(mk("java-l15-09",
    "Java modules (JPMS): module-info.java with requires, exports. "
    "java --module-path mods --module com.example.Main.",
    "Modules are like packages with explicit dependencies.",
    "Java modules",
    "module com.example {\n    requires java.base;\n    exports com.example.mypkg;\n}",
    'module com.example {\n    requires java.base;\n    exports com.example.mypkg;\n}',
    "Missing requires", "Declare all module dependencies with requires.",
    "module-info.java requires java.base exports pkg.",
    'module com.example {\n    // TODO requires java.base;\n    // TODO exports com.example.mypkg;\n}',
    'requires java.base;\nexports com.example.mypkg;',
    "(module defined)",
    {"question": "module-info.java uses?", "options": ["requires/exports", "import/package", "class/interface", "nothing"], "correct": 0,
     "explanation": "module-info.java declares requires and exports."},
    ["requires/exports", "JPMS module system", "explicit dependencies"],
    "Learn var next."))

JAVA.append(mk("java-l15-10",
    "var (Java 10+): local variable type inference. var list = new ArrayList<>();. "
    "Type inferred from initializer.",
    "var is like type inference — compiler figures out the type.",
    "var",
    "var list = new ArrayList<String>();\nlist.add(\"A\");",
    'import java.util.*;\nvar list = new ArrayList<String>();\nlist.add("A");\nSystem.out.println(list.size());',
    "Using var without initializer", "var requires an initializer to infer type.",
    "var list = new ArrayList<>(), add A, print size.",
    'import java.util.*;\n// TODO var list = new ArrayList<String>();\n// TODO list.add("A");\n// TODO System.out.println(list.size());',
    'list.add("A");\nSystem.out.println(list.size());',
    "1",
    {"question": "var requires?", "options": ["initializer", "type name", "semicolon only", "nothing"], "correct": 0,
     "explanation": "var infers type from the initializer (must have one)."},
    ["local variable type inference", "initializer required", "Java 10+"],
    "Learn records next."))

JAVA.append(mk("java-l15-11",
    "records (Java 14+): record Point(int x, int y) {}. Immutable data carrier. "
    "Auto-generates constructor, getters, equals, hashCode, toString.",
    "records are like immutable data tuples with names.",
    "records",
    "record Point(int x, int y) {}\nPoint p = new Point(1, 2);\nSystem.out.println(p.x());",
    'record Point(int x, int y) {}\nPoint p = new Point(1, 2);\nSystem.out.println(p.x());',
    "Making record mutable", "Records are immutable — no setters.",
    "record Point(int x, int y), p=new Point(1,2), print p.x().",
    'record Point(int x, int y) {}\n// TODO Point p = new Point(1, 2);\n// TODO System.out.println(p.x());',
    'Point p = new Point(1, 2);\nSystem.out.println(p.x());',
    "1",
    {"question": "records are?", "options": ["immutable data carriers", "mutable classes", "interfaces", "nothing"], "correct": 0,
     "explanation": "records are immutable and auto-generate boilerplate."},
    ["record Point(int x, int y)", "auto constructor/getters/equals", "Java 14+"],
    "Learn sealed classes next."))

JAVA.append(mk("java-l15-12",
    "sealed classes/interfaces (Java 17+): restrict which classes can extend/implement. "
    "sealed class Shape permits Circle, Square.",
    "sealed is like a controlled inheritance — only allowed subclasses.",
    "sealed classes",
    "sealed interface Shape permits Circle, Square {}\nrecord Circle(double r) implements Shape {}\nrecord Square(double s) implements Shape {}",
    'sealed interface Shape permits Circle, Square {}\nrecord Circle(double r) implements Shape {}\nrecord Square(double s) implements Shape {}',
    "Extending sealed without permission", "Only permitted subclasses can extend.",
    "sealed interface Shape permits Circle Square, records implement.",
    'sealed interface Shape permits Circle, Square {}\n// TODO record Circle(double r) implements Shape {}\n// TODO record Square(double s) implements Shape {};',
    'record Circle(double r) implements Shape {}\nrecord Square(double s) implements Shape {};',
    "(sealed hierarchy)",
    {"question": "sealed restricts?", "options": ["which classes can extend", "method visibility", "field types", "nothing"], "correct": 0,
     "explanation": "sealed restricts which classes/interfaces may extend it."},
    ["sealed class/interface", "permits clause", "Java 17+"],
    "Learn text blocks next."))

JAVA.append(mk("java-l15-13",
    "Text blocks (Java 15+): \"\"\" ... \"\"\" multi-line strings. "
    "No escape quotes inside.",
    "Text blocks are like multi-line string literals.",
    "Text blocks",
    "String html = \"\"\"\n    <html>\n        <body>Hello</body>\n    </html>\n\"\"\";",
    'String html = \"\"\"\n    <html>\n        <body>Hello</body>\n    </html>\n\"\"\";\nSystem.out.println(html);',
    "Forgetting closing \"\"\"", "Close text block with \"\"\".",
    "String html = \"\"\"...\"\"\"; print html.",
    '// TODO String html = \"\"\"\n    <html>\n        <body>Hello</body>\n    </html>\n\"\"\";\n// TODO System.out.println(html);',
    'System.out.println(html);',
    "(multi-line html)",
    {"question": "Text blocks use?", "options": ["\"\"\" delimiters", "single quotes", "concat only", "nothing"], "correct": 0,
     "explanation": "Text blocks use \"\"\" ... \"\"\" delimiters."},
    ["\"\"\" multi-line strings", "Java 15+", "no quote escaping"],
    "Java advanced complete."))

JAVA.append(mk("java-l16-01",
    "NIO Channels: FileChannel, ByteBuffer. read/write bytes directly. "
    "channel.read(buffer), channel.write(buffer).",
    "Channels are like pipes for bulk data transfer.",
    "NIO Channels",
    "FileChannel channel = FileChannel.open(path);\nByteBuffer buf = ByteBuffer.allocate(1024);\nchannel.read(buf);",
    'import java.nio.file.*;\nimport java.nio.ByteBuffer;\nimport java.nio.channels.FileChannel;\nFileChannel channel = FileChannel.open(java.nio.file.Paths.get("f.dat"));\nByteBuffer buf = ByteBuffer.allocate(1024);\nchannel.read(buf);',
    "Buffer overflow/underflow", "Check buffer limits before read/write.",
    "FileChannel open, ByteBuffer allocate, channel.read(buf).",
    'import java.nio.file.*;\nimport java.nio.ByteBuffer;\nimport java.nio.channels.FileChannel;\n// TODO FileChannel channel = FileChannel.open(path);\n// TODO ByteBuffer buf = ByteBuffer.allocate(1024);\n// TODO channel.read(buf);',
    'channel.read(buf);',
    "(reads into buffer)",
    {"question": "NIO Channel transfers?", "options": ["bulk bytes", "single chars", "objects only", "nothing"], "correct": 0,
     "explanation": "Channels transfer bulk byte data efficiently."},
    ["FileChannel/ByteBuffer", "channel.read/write", "bulk data transfer"],
    "Learn PathMatcher next."))

JAVA.append(mk("java-l16-02",
    "PathMatcher: matches file paths against glob patterns. "
    "FileSystem.getPathMatcher(\"glob:**.java\").",
    "PathMatcher is like a glob filter for file paths.",
    "PathMatcher",
    "PathMatcher matcher = FileSystems.getDefault().getPathMatcher(\"glob:**.java\");\nmatcher.matches(path);",
    'import java.nio.file.*;\nPathMatcher matcher = FileSystems.getDefault().getPathMatcher("glob:**.java");\nmatcher.matches(java.nio.file.Paths.get("Test.java"));',
    "Wrong glob syntax", "Use correct glob pattern syntax.",
    "PathMatcher glob **.java, matches path.",
    'import java.nio.file.*;\n// TODO PathMatcher matcher = FileSystems.getDefault().getPathMatcher("glob:**.java");\n// TODO matcher.matches(path);',
    'matcher.matches(path);',
    "(matches)",
    {"question": "PathMatcher uses?", "options": ["glob patterns", "regex only", "exact match", "nothing"], "correct": 0,
     "explanation": "PathMatcher supports glob and regex patterns."},
    ["glob/regex patterns", "FileSystems.getDefault().getPathMatcher", "matches(path)"],
    "Learn WatchService next."))

JAVA.append(mk("java-l16-03",
    "WatchService: watches directories for file changes (create, modify, delete). "
    "WatchKey key = watcher.take();",
    "WatchService is like a file system alarm.",
    "WatchService",
    "WatchService watcher = FileSystems.getDefault().newWatchService();\npath.register(watcher, StandardWatchEventKinds.ENTRY_CREATE);",
    'import java.nio.file.*;\nimport java.nio.file.StandardWatchEventKinds.*;\nWatchService watcher = FileSystems.getDefault().newWatchService();\npath.register(watcher, ENTRY_CREATE);',
    "Not processing events", "Poll watcher.take() and process events.",
    "WatchService newWatchService, path.register ENTRY_CREATE.",
    'import java.nio.file.*;\nimport java.nio.file.StandardWatchEventKinds.*;\n// TODO WatchService watcher = FileSystems.getDefault().newWatchService();\n// TODO path.register(watcher, ENTRY_CREATE);',
    'path.register(watcher, ENTRY_CREATE);',
    "(watcher registered)",
    {"question": "WatchService watches?", "options": ["directory changes", "network", "memory", "nothing"], "correct": 0,
     "explanation": "WatchService watches directories for file changes."},
    ["WatchService/newWatchService", "path.register(event kinds)", "watchKey.take()"],
    "Learn JDBC next."))

JAVA.append(mk("java-l16-04",
    "JDBC: java.sql.Connection, Statement, ResultSet. "
    "Connection conn = DriverManager.getConnection(url);",
    "JDBC is like a bridge to relational databases.",
    "JDBC",
    "Connection conn = DriverManager.getConnection(\"jdbc:hsqldb:mem:test\");\nStatement st = conn.createStatement();\nResultSet rs = st.executeQuery(\"SELECT 1\");",
    'import java.sql.*;\nConnection conn = DriverManager.getConnection("jdbc:hsqldb:mem:test");\nStatement st = conn.createStatement();\nResultSet rs = st.executeQuery("SELECT 1");',
    "Not closing resources", "Close Connection/Statement/ResultSet or try-with-resources.",
    "DriverManager.getConnection, createStatement, executeQuery.",
    'import java.sql.*;\n// TODO Connection conn = DriverManager.getConnection("jdbc:hsqldb:mem:test");\n// TODO Statement st = conn.createStatement();\n// TODO ResultSet rs = st.executeQuery("SELECT 1");',
    'Statement st = conn.createStatement();\nResultSet rs = st.executeQuery("SELECT 1");',
    "(executes query)",
    {"question": "JDBC executeQuery returns?", "options": ["ResultSet", "int", "boolean", "nothing"], "correct": 0,
     "explanation": "executeQuery() returns a ResultSet for SELECT queries."},
    ["DriverManager.getConnection", "Statement/ResultSet", "close resources"],
    "Learn PreparedStatement next."))

JAVA.append(mk("java-l16-05",
    "PreparedStatement: precompiled SQL with ? placeholders. "
    "ps.setString(1, value); ps.executeQuery(). Prevents SQL injection.",
    "PreparedStatement is like a parameterized query template.",
    "PreparedStatement",
    "PreparedStatement ps = conn.prepareStatement(\"SELECT * FROM users WHERE name = ?\");\nps.setString(1, name);\nResultSet rs = ps.executeQuery();",
    'import java.sql.*;\nPreparedStatement ps = conn.prepareStatement("SELECT * FROM users WHERE name = ?");\nps.setString(1, name);\nResultSet rs = ps.executeQuery();',
    "String concatenation in SQL", "Use ? placeholders to prevent injection.",
    "prepareStatement(?), setString(1,name), executeQuery.",
    'import java.sql.*;\n// TODO PreparedStatement ps = conn.prepareStatement("SELECT * FROM users WHERE name = ?");\n// TODO ps.setString(1, name);\n// TODO ResultSet rs = ps.executeQuery();',
    'ps.setString(1, name);\nResultSet rs = ps.executeQuery();',
    "(prepared query)",
    {"question": "? in PreparedStatement is?", "options": ["parameter placeholder", "wildcard", "comment", "nothing"], "correct": 0,
     "explanation": "? is a parameter placeholder set via setXxx methods."},
    ["parameterized queries", "prevents SQL injection", "setXxx(index, value)"],
    "Learn CallableStatement next."))

JAVA.append(mk("java-l16-06",
    "CallableStatement: calls stored procedures. "
    "cs = conn.prepareCall(\"{call proc(?, ?)}\"); cs.registerOutParameter(2, Types.INTEGER);",
    "CallableStatement is like calling a stored procedure.",
    "CallableStatement",
    "CallableStatement cs = conn.prepareCall(\"{call myproc(?, ?)}\");\ncs.setInt(1, 5);\ncs.registerOutParameter(2, Types.INTEGER);\ncs.execute();",
    'import java.sql.*;\nCallableStatement cs = conn.prepareCall("{call myproc(?, ?)}");\ncs.setInt(1, 5);\ncs.registerOutParameter(2, Types.INTEGER);\ncs.execute();',
    "Forgetting registerOutParameter", "Register OUT parameters before execute().",
    "prepareCall({call proc(?,?)}), setInt(1,5), registerOutParameter(2,Types.INTEGER), execute.",
    'import java.sql.*;\n// TODO CallableStatement cs = conn.prepareCall("{call myproc(?, ?)}");\n// TODO cs.setInt(1, 5);\n// TODO cs.registerOutParameter(2, Types.INTEGER);\n// TODO cs.execute();',
    'cs.setInt(1, 5);\ncs.registerOutParameter(2, Types.INTEGER);\ncs.execute();',
    "(calls procedure)",
    {"question": "CallableStatement calls?", "options": ["stored procedures", "select queries", "ddl only", "nothing"], "correct": 0,
     "explanation": "CallableStatement calls stored procedures."},
    ["prepareCall({call proc})", "registerOutParameter", "execute()"],
    "Learn annotations custom next."))

JAVA.append(mk("java-l16-07",
    "Custom annotation: @interface MyAnno { String value() default \"\"; }. "
    "RetentionPolicy.RUNTIME for runtime access.",
    "Custom annotations are like metadata tags you define.",
    "Custom annotation",
    "@interface MyAnno { String value() default \"\"; }\n@MyAnno(value = \"test\")\nclass MyClass {}",
    '@interface MyAnno { String value() default ""; }\n@MyAnno(value = "test")\nclass MyClass {}',
    "Wrong retention", "Use @Retention(RetentionPolicy.RUNTIME) for runtime access.",
    "@interface MyAnno, @MyAnno(value=test), class MyClass.",
    '@interface MyAnno { String value() default ""; }\n// TODO @MyAnno(value = "test")\n// TODO class MyClass {}',
    '@MyAnno(value = "test")\nclass MyClass {}',
    "(annotation defined)",
    {"question": "Custom annotation uses?", "options": ["@interface", "class", "enum", "nothing"], "correct": 0,
     "explanation": "Custom annotations use @interface keyword."},
    ["@interface annotation", "@Retention(RUNTIME) for runtime", "annotation elements"],
    "Learn method references next."))

JAVA.append(mk("java-l16-08",
    "Method reference: instance::method or ClassName::staticMethod. "
    "list.forEach(System.out::println);",
    "Method reference is like calling an existing method by reference.",
    "Method reference",
    "list.forEach(System.out::println);",
    'import java.util.*;\nList<String> list = Arrays.asList("a", "b");\nlist.forEach(System.out::println);',
    "Wrong signature", "Method ref must match functional interface.",
    "list.forEach(System.out::println).",
    'import java.util.*;\nList<String> list = Arrays.asList("a", "b");\n// TODO list.forEach(System.out::println);',
    'list.forEach(System.out::println);',
    "a\nb",
    {"question": "Method reference is?", "options": ["ClassName::method", "new keyword", "loop", "nothing"], "correct": 0,
     "explanation": "ClassName::methodName refers to existing method."},
    ["ClassName::method/instance::method", "shorter than lambda", "match signature"],
    "Learn type inference next."))

JAVA.append(mk("java-l16-09",
    "Local variable type inference (var): var list = new ArrayList<>(); (Java 10+).",
    "var is like type inference for locals.",
    "var",
    "var list = new ArrayList<String>();\nlist.add(\"A\");",
    'import java.util.*;\nvar list = new ArrayList<String>();\nlist.add("A");\nSystem.out.println(list.size());',
    "var without initializer", "var needs initializer to infer type.",
    "var list = new ArrayList<>(), add A, print size.",
    'import java.util.*;\n// TODO var list = new ArrayList<String>();\n// TODO list.add("A");\n// TODO System.out.println(list.size());',
    'list.add("A");\nSystem.out.println(list.size());',
    "1",
    {"question": "var requires?", "options": ["initializer", "explicit type", "final only", "nothing"], "correct": 0,
     "explanation": "var infers type from initializer."},
    ["local variable type inference", "initializer required", "Java 10+"],
    "Learn records next."))

JAVA.append(mk("java-l16-10",
    "records (Java 14+): record Point(int x, int y) {}. Immutable data carrier. "
    "Auto-generates constructor, accessors, equals, hashCode, toString.",
    "records are like immutable named tuples.",
    "records",
    "record Point(int x, int y) {}\nPoint p = new Point(1, 2);\nSystem.out.println(p.x());",
    'record Point(int x, int y) {}\nPoint p = new Point(1, 2);\nSystem.out.println(p.x());',
    "Making record mutable", "Records are immutable — no setters.",
    "record Point(int x, int y), p=new Point(1,2), print p.x().",
    'record Point(int x, int y) {}\n// TODO Point p = new Point(1, 2);\n// TODO System.out.println(p.x());',
    'Point p = new Point(1, 2);\nSystem.out.println(p.x());',
    "1",
    {"question": "records are?", "options": ["immutable data carriers", "mutable classes", "interfaces", "nothing"], "correct": 0,
     "explanation": "records are immutable data carriers."},
    ["record Point(int x, int y)", "auto-generated members", "Java 14+"],
    "Learn sealed classes next."))

JAVA.append(mk("java-l16-11",
    "sealed classes/interfaces (Java 17+): sealed class Shape permits Circle, Square. "
    "Only permitted subclasses may extend.",
    "sealed is like controlled inheritance.",
    "sealed classes",
    "sealed interface Shape permits Circle, Square {}\nrecord Circle(double r) implements Shape {}\nrecord Square(double s) implements Shape {}",
    'sealed interface Shape permits Circle, Square {}\nrecord Circle(double r) implements Shape {}\nrecord Square(double s) implements Shape {};',
    "Extending without permission", "Only permitted subclasses may extend sealed.",
    "sealed interface Shape permits Circle Square, records implement.",
    'sealed interface Shape permits Circle, Square {}\n// TODO record Circle(double r) implements Shape {}\n// TODO record Square(double s) implements Shape {};',
    'record Circle(double r) implements Shape {}\nrecord Square(double s) implements Shape {};',
    "(sealed hierarchy)",
    {"question": "sealed restricts?", "options": ["which classes can extend", "method visibility", "field types", "nothing"], "correct": 0,
     "explanation": "sealed restricts which classes/interfaces may extend it."},
    ["sealed class/interface", "permits clause", "Java 17+"],
    "Learn pattern matching next."))

JAVA.append(mk("java-l16-12",
    "Pattern matching for instanceof (Java 16+): if (obj instanceof String s) { ... } "
    "casts and binds in one step.",
    "Pattern matching is like type-check-and-cast combined.",
    "Pattern matching",
    "if (obj instanceof String s) {\n    System.out.println(s.length());\n}",
    'Object obj = "hello";\nif (obj instanceof String s) {\n    System.out.println(s.length());\n}',
    "Using instanceof without variable", "Pattern variable binds the cast value.",
    "Object obj=\"hello\", if obj instanceof String s, print s.length().",
    'Object obj = "hello";\n// TODO if (obj instanceof String s) {\n// TODO     System.out.println(s.length());\n// TODO }',
    'System.out.println(s.length());',
    "5",
    {"question": "Pattern matching instanceof does?", "options": ["type-check and cast", "loop forever", "throw error", "nothing"], "correct": 0,
     "explanation": "instanceof with pattern variable both checks and casts."},
    ["obj instanceof Type var", "combines check+cast", "Java 16+"],
    "Learn switch expressions next."))

JAVA.append(mk("java-l16-13",
    "Switch expressions (Java 14+): int day = switch (d) { case MON -> 1, case TUE -> 2, ...; }; "
    "Arrow syntax, no fall-through.",
    "Switch expressions are like concise switch with arrow rules.",
    "Switch expressions",
    "int day = switch (d) {\n    case MON -> 1;\n    case TUE -> 2;\n    default -> 0;\n};",
    'int d = 1;\nint day = switch (d) {\n    case 1 -> 1;\n    case 2 -> 2;\n    default -> 0;\n};\nSystem.out.println(day);',
    "Using colon case with fall-through", "Switch expressions use arrow ->, no break needed.",
    "switch(d) case 1->1 case 2->2 default->0, print.",
    'int d = 1;\n// TODO int day = switch (d) {\n// TODO     case 1 -> 1;\n// TODO     case 2 -> 2;\n// TODO     default -> 0;\n};\n// TODO System.out.println(day);',
    'int day = switch (d) {\n    case 1 -> 1;\n    case 2 -> 2;\n    default -> 0;\n};\nSystem.out.println(day);',
    "1",
    {"question": "Switch expressions use?", "options": ["arrow -> with yield/value", "colon with break", "if-else only", "nothing"], "correct": 0,
     "explanation": "Switch expressions use arrow syntax and yield a value."},
    ["switch expressions arrow syntax", "no fall-through", "Java 14+"],
    "Learn records complete."))

JAVA.append(mk("java-l16-14",
    "Records complete: auto-constructor, accessors (x(), y()), equals, hashCode, toString. "
    "Ideal for plain data carriers.",
    "records are the modern choice for data-only classes.",
    "records complete",
    "record Point(int x, int y) {}\nPoint p = new Point(1, 2);\nSystem.out.println(p);  // Point[x=1, y=2]",
    'record Point(int x, int y) {}\nPoint p = new Point(1, 2);\nSystem.out.println(p);',
    "Adding mutable state", "Records should stay immutable.",
    "record Point(int x, int y), p=new Point(1,2), print p.",
    'record Point(int x, int y) {}\n// TODO Point p = new Point(1, 2);\n// TODO System.out.println(p);',
    'System.out.println(p);',
    "Point[x=1, y=2]",
    {"question": "Records are ideal for?", "options": ["data carriers", "mutable state", "complex logic", "nothing"], "correct": 0,
     "explanation": "Records are ideal for immutable data carriers."},
    ["immutable data carriers", "auto-generated members", "Java 14+"],
    "Java advanced complete."))

JAVA.append(mk("java-l16-15",
    "Java recap: OOP, generics, streams, lambdas, exceptions, I/O, JDBC, modules, records, sealed, var.",
    "Java is like a sturdy toolbox — robust, object-oriented, widely used.",
    "Java recap",
    "System.out.println(\"Java mastered\");",
    'System.out.println("Java mastered");',
    "Trying to learn everything at once", "Build projects to solidify knowledge.",
    "print Java mastered.",
    '# TODO System.out.println("Java mastered");',
    'System.out.println("Java mastered");',
    "Java mastered",
    {"question": "Java is?", "options": ["object-oriented, robust", "only scripting", "only web", "untyped"], "correct": 0,
     "explanation": "Java is a robust, object-oriented, statically-typed language."},
    ["object-oriented", "robust", "build projects"],
    "Java complete."))

JAVA.append(mk("java-l17-01",
    "java.time.Duration and Period: Duration measures time-based (seconds), Period date-based (years, months, days).",
    "Duration is like a stopwatch; Period is like a calendar.",
    "Duration and Period",
    "Duration d = Duration.between(start, end);\nPeriod p = Period.between(startDate, endDate);",
    'import java.time.*;\nDuration d = Duration.between(LocalTime.now(), LocalTime.now().plusHours(1));\nSystem.out.println(d.toHours());',
    "Mixing Duration and Period", "Duration for time, Period for dates.",
    "Duration.between, Period.between.",
    'import java.time.*;\n// TODO Duration d = Duration.between(start, end);\n// TODO Period p = Period.between(startDate, endDate);',
    'System.out.println(d.toHours());',
    "(duration computed)",
    {"question": "Duration measures?", "options": ["time-based seconds", "date-based days", "both", "nothing"], "correct": 0,
     "explanation": "Duration measures time-based amounts (seconds/nanos)."},
    ["Duration for time", "Period for dates", "java.time"],
    "Learn synchronized collections next."))

JAVA.append(mk("java-l17-02",
    "Collections.synchronizedList, synchronizedMap, synchronizedSet wrap collections for thread safety.",
    "Synchronized wrappers are like thread-safe wrappers around collections.",
    "Synchronized collections",
    "List<String> sync = Collections.synchronizedList(new ArrayList<>());",
    'import java.util.*;\nList<String> sync = Collections.synchronizedList(new ArrayList<>());\nsync.add("A");',
    "Iterating without sync", "Synchronize on the wrapper when iterating.",
    "Collections.synchronizedList(new ArrayList<>()), add A.",
    'import java.util.*;\n// TODO List<String> sync = Collections.synchronizedList(new ArrayList<>());\n// TODO sync.add("A");',
    'sync.add("A");',
    "(synchronized list)",
    {"question": "SynchronizedList is?", "options": ["thread-safe wrapper", "regular list", "sorted list", "nothing"], "correct": 0,
     "explanation": "synchronizedList wraps a list to make it thread-safe."},
    ["Collections.synchronizedX", "thread-safe wrappers", "iterate under sync"],
    "Learn ExecutorService more next."))

JAVA.append(mk("java-l17-03",
    "ExecutorService: newFixedThreadPool(n), newCachedThreadPool(), newSingleThreadExecutor(). submit(Callable/Runnable).",
    "ExecutorService is like a thread pool manager.",
    "ExecutorService",
    "ExecutorService es = Executors.newFixedThreadPool(4);\nFuture<?> f = es.submit(() -> System.out.println(\"task\"));",
    'import java.util.concurrent.*;\nExecutorService es = Executors.newFixedThreadPool(4);\nFuture<?> f = es.submit(() -> System.out.println("task"));',
    "Not shutting down", "Call es.shutdown() to release threads.",
    "ExecutorService newFixedThreadPool(4), submit task.",
    'import java.util.concurrent.*;\n// TODO ExecutorService es = Executors.newFixedThreadPool(4);\n// TODO Future<?> f = es.submit(() -> System.out.println("task"));',
    'Future<?> f = es.submit(() -> System.out.println("task"));',
    "(task submitted)",
    {"question": "ExecutorService requires?", "options": ["shutdown()", "start()", "init()", "nothing"], "correct": 0,
     "explanation": "shutdown() releases thread pool resources."},
    ["Executors.newFixedThreadPool/cached/single", "submit(task)", "shutdown()"],
    "Learn atomic next."))

JAVA.append(mk("java-l17-04",
    "java.util.concurrent.atomic: AtomicInteger, AtomicReference. lock-free thread-safe operations.",
    "Atomic classes are like lock-free thread-safe variables.",
    "Atomic classes",
    "AtomicInteger ai = new AtomicInteger(0);\nai.incrementAndGet();\nSystem.out.println(ai.get());",
    'import java.util.concurrent.atomic.*;\nAtomicInteger ai = new AtomicInteger(0);\nai.incrementAndGet();\nSystem.out.println(ai.get());',
    "Assuming atomic compounds are safe", "Only single operations are atomic; compounds need care.",
    "AtomicInteger ai=0, incrementAndGet, print get.",
    'import java.util.concurrent.atomic.*;\n// TODO AtomicInteger ai = new AtomicInteger(0);\n// TODO ai.incrementAndGet();\n// TODO System.out.println(ai.get());',
    'ai.incrementAndGet();\nSystem.out.println(ai.get());',
    "1",
    {"question": "AtomicInteger provides?", "options": ["lock-free thread-safe int", "synchronized int", "volatile int", "nothing"], "correct": 0,
     "explanation": "AtomicInteger provides lock-free thread-safe operations."},
    ["lock-free thread-safe", "incrementAndGet/get", "java.util.concurrent.atomic"],
    "Learn CompletableFuture more next."))

JAVA.append(mk("java-l17-05",
    "CompletableFuture.thenApply, thenAccept, thenCombine for chaining async computations.",
    "thenApply/thenAccept chain async stages.",
    "CompletableFuture chaining",
    "CompletableFuture.supplyAsync(() -> 42).thenApply(x -> x * 2).thenAccept(System.out::println);",
    'import java.util.concurrent.CompletableFuture;\nCompletableFuture.supplyAsync(() -> 42).thenApply(x -> x * 2).thenAccept(System.out::println);',
    "Blocking unnecessarily", "Chain with thenApply/thenAccept instead of join() when possible.",
    "supplyAsync(42).thenApply(x->x*2).thenAccept(println).",
    'import java.util.concurrent.CompletableFuture;\n// TODO CompletableFuture.supplyAsync(() -> 42).thenApply(x -> x * 2).thenAccept(System.out::println);',
    'CompletableFuture.supplyAsync(() -> 42).thenApply(x -> x * 2).thenAccept(System.out::println);',
    "8",
    {"question": "thenApply does?", "options": ["transforms result", "starts new thread", "cancels", "nothing"], "correct": 0,
     "explanation": "thenApply transforms the result of a CompletableFuture."},
    ["thenApply/thenAccept/thenCombine", "chain async stages", "non-blocking"],
    "Learn modules recap next."))

JAVA.append(mk("java-l17-06",
    "Java modules recap: module-info.java requires/exports. --module-path, --module for running.",
    "Modules encapsulate code with explicit dependencies.",
    "Modules recap",
    "module com.app { requires java.base; exports com.app.api; }",
    'module com.app {\n    requires java.base;\n    exports com.app.api;\n}',
    "Missing requires for dependency", "Declare all deps with requires.",
    "module com.app requires java.base exports com.app.api.",
    'module com.app {\n    // TODO requires java.base;\n    // TODO exports com.app.api;\n}',
    'requires java.base;\nexports com.app.api;',
    "(module defined)",
    {"question": "module-info.java declares?", "options": ["requires/exports", "imports/packages", "classes", "nothing"], "correct": 0,
     "explanation": "module-info.java declares module dependencies and exports."},
    ["requires/exports", "JPMS", "explicit module deps"],
    "Learn var recap next."))

JAVA.append(mk("java-l17-07",
    "var recap: local variable type inference (Java 10+). Not for fields, only local variables.",
    "var reduces verbosity while keeping static typing.",
    "var recap",
    "var list = new ArrayList<String>();\nvar map = new HashMap<String, Integer>();",
    'import java.util.*;\nvar list = new ArrayList<String>();\nvar map = new HashMap<String, Integer>();',
    "var for fields/params", "var is local variables only.",
    "var list, var map.",
    'import java.util.*;\n// TODO var list = new ArrayList<String>();\n// TODO var map = new HashMap<String, Integer>();',
    'var list = new ArrayList<String>();\nvar map = new HashMap<String, Integer>();',
    "(vars declared)",
    {"question": "var is for?", "options": ["local variables", "fields", "parameters", "return types"], "correct": 0,
     "explanation": "var is for local variable type inference only."},
    ["local variables only", "initializer required", "Java 10+"],
    "Learn records recap next."))

JAVA.append(mk("java-l17-08",
    "records recap: immutable data carriers, auto-generated constructor/accessors/equals/hashCode/toString.",
    "records are the modern choice for data-only classes.",
    "records recap",
    "record User(String name, int age) {}\nUser u = new User(\"Ada\", 30);\nSystem.out.println(u.name());",
    'record User(String name, int age) {}\nUser u = new User("Ada", 30);\nSystem.out.println(u.name());',
    "Adding setters to record", "Records stay immutable.",
    "record User(String name, int age), u=new User(\"Ada\",30), print u.name().",
    'record User(String name, int age) {}\n// TODO User u = new User("Ada", 30);\n// TODO System.out.println(u.name());',
    'User u = new User("Ada", 30);\nSystem.out.println(u.name());',
    "Ada",
    {"question": "records auto-generate?", "options": ["constructor/accessors/equals/hashCode/toString", "setters", "main method", "nothing"], "correct": 0,
     "explanation": "records auto-generate constructor, accessors, equals, hashCode, toString."},
    ["immutable data carriers", "auto-generated members", "Java 14+"],
    "Learn sealed recap next."))

JAVA.append(mk("java-l17-09",
    "sealed classes recap: sealed interface Shape permits Circle, Square {}. Controls inheritance hierarchy.",
    "sealed classes restrict who can extend them.",
    "sealed recap",
    "sealed interface Shape permits Circle, Square {}\nrecord Circle(double r) implements Shape {}\nrecord Square(double s) implements Shape {}",
    'sealed interface Shape permits Circle, Square {}\nrecord Circle(double r) implements Shape {}\nrecord Square(double s) implements Shape {};',
    "Extending without permission", "Only permitted subclasses extend sealed.",
    "sealed interface Shape permits Circle Square, records implement.",
    'sealed interface Shape permits Circle, Square {}\n// TODO record Circle(double r) implements Shape {}\n// TODO record Square(double s) implements Shape {};',
    'record Circle(double r) implements Shape {}\nrecord Square(double s) implements Shape {};',
    "(sealed hierarchy)",
    {"question": "sealed permits?", "options": ["specified subclasses only", "any class", "no class", "nothing"], "correct": 0,
     "explanation": "sealed permits only listed subclasses to extend it."},
    ["sealed class/interface", "permits clause", "Java 17+"],
    "Java advanced complete."))

JAVA.append(mk("java-l17-10",
    "Java recap final: robust OOP, generics, streams, lambdas, records, sealed, var, modules, concurrency.",
    "Java is production-ready and widely used.",
    "Java recap final",
    "System.out.println(\"Java mastered\");",
    'System.out.println("Java mastered");',
    "Trying to learn everything at once", "Build projects to solidify knowledge.",
    "print Java mastered.",
    '# TODO System.out.println("Java mastered");',
    'System.out.println("Java mastered");',
    "Java mastered",
    {"question": "Java is?", "options": ["object-oriented, robust", "only scripting", "only web", "untyped"], "correct": 0,
     "explanation": "Java is a robust, object-oriented, statically-typed language."},
    ["object-oriented", "robust", "build projects"],
    "Java complete."))

print(f"Defined {len(JAVA)} Java lessons")

def write_lessons(filename, var, lessons):
    rendered = "\n".join(render_lesson(l) for l in lessons)
    content = (HEADER.replace("{var}", var) + rendered + FOOTER)
    path = os.path.join(BACKEND_DATA, filename)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    import ast
    ast.parse(content)
    return len(lessons)

n = write_lessons("lesson_content_java_batch2.py", "JAVA_", JAVA)
print(f"Wrote {n} Java lessons to lesson_content_java_batch2.py")
