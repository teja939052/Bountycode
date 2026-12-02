"""Hand-crafted lesson content for Java batch2.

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
        _lesson(
            lesson_id="java-l04-06",
            theory=(
                "Java is statically typed: every variable has a declared type. Classes are blueprints; main(String[] args) is the entry point.",
            ),
            analogy=(
                "Java is like a strict factory \u2014 everything must be declared before use.",
            ),
            sections=[
            {
                "heading": "Java basics",
                "body": (
                    "public class Main {\n    public static void main(String[] args) {\n        System.out.println(\"Hello\");\n    }\n}",
                ),
            },
        ],
        code_example=_code(
            """
public class Main {
    public static void main(String[] args) {
        System.out.println("Hello");
    }
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Forgetting public class matches filename", "fix": 
"File name must match public class name."},
        ],
        exercise={
            "description": "public class Main with main printing Hello.",
            "starter_code": (
                """
public class Main {
    // TODO public static void main(String[] args) {
    // TODO     System.out.println("Hello");
    // TODO }
}
""",
            ),
            "hints": "public static void main(String[] args) {\n    System.out.println(\"Hello\");\n}",
            "expected_output": "Hello",
        },
        quiz={
            "question": "Java entry point?",
            "options": [
                "main",
                "start",
                "run",
                "init",
            ],
            "correct": 0,
            "explanation": "public static void main(String[] args) is the entry point.",
        },
        key_takeaways=[
            "statically typed",
            "public class matches filename",
            "main entry point",
        ],
            next_steps="Learn variables next.",
        ),
        _lesson(
            lesson_id="java-l04-07",
            theory=(
                "Primitive types: int, double, char, boolean. Wrapper classes: Integer, Double. int a = 5; Integer b = Integer.valueOf(5); (autoboxing).",
            ),
            analogy=(
                "Primitives are like raw materials; wrappers are like packaged goods.",
            ),
            sections=[
            {
                "heading": "Primitive types",
                "body": (
                    "int x = 5;\nInteger y = Integer.valueOf(x);  // autoboxing",
                ),
            },
        ],
        code_example=_code(
            """
int x = 5;
Integer y = Integer.valueOf(x);
System.out.println(y);
""",
        ),
        common_mistakes=[
            {"mistake": 
"Confusing int with Integer", "fix": 
"int is primitive, Integer is an object (autoboxed)."},
        ],
        exercise={
            "description": "int x=5, Integer y=Integer.valueOf(x), print y.",
            "starter_code": (
                """
int x = 5;
// TODO Integer y = Integer.valueOf(x);
// TODO System.out.println(y);
""",
            ),
            "hints": "Integer y = Integer.valueOf(x);\nSystem.out.println(y);",
            "expected_output": "5",
        },
        quiz={
            "question": "Autoboxing is?",
            "options": [
                "primitive to wrapper",
                "wrapper to primitive",
                "both",
                "none",
            ],
            "correct": 0,
            "explanation": "Autoboxing converts primitive to wrapper automatically.",
        },
        key_takeaways=[
            "int, double, char, boolean",
            "Integer, Double wrappers",
            "autoboxing",
        ],
            next_steps="Learn operators next.",
        ),
        _lesson(
            lesson_id="java-l04-08",
            theory=(
                "Operators: +, -, *, /, %, ++, --, ==, !=, <, >, &&, ||, !. int division truncates: 7 / 2 = 3.",
            ),
            analogy=(
                "Operators are like math and logic symbols.",
            ),
            sections=[
            {
                "heading": "Operators",
                "body": (
                    "int a = 7, b = 2;\nSystem.out.println(a / b);  // 3\nSystem.out.println(a % b);  // 1",
                ),
            },
        ],
        code_example=_code(
            """
int a = 7, b = 2;
System.out.println(a / b);
System.out.println(a % b);
""",
        ),
        common_mistakes=[
            {"mistake": 
"Integer division truncates", "fix": 
"Use double for decimal division."},
        ],
        exercise={
            "description": "a=7,b=2, print a/b, a%b.",
            "starter_code": (
                """
int a = 7, b = 2;
// TODO System.out.println(a / b);
// TODO System.out.println(a % b);
""",
            ),
            "hints": "System.out.println(a / b);\nSystem.out.println(a % b);",
            "expected_output": "3\n1",
        },
        quiz={
            "question": "7 / 2 in Java is?",
            "options": [
                "3",
                "3.5",
                "1",
                "4",
            ],
            "correct": 0,
            "explanation": "Integer division truncates to 3.",
        },
        key_takeaways=[
            "+ - * / % ++ --",
            "int division truncates",
            "&& || ! logical",
        ],
            next_steps="Learn conditions next.",
        ),
        _lesson(
            lesson_id="java-l05-06",
            theory=(
                "if / else if / else with blocks in braces {}. switch(expr) { case X: ... break; } for discrete values.",
            ),
            analogy=(
                "Conditions are like decision points.",
            ),
            sections=[
            {
                "heading": "if/else/switch",
                "body": (
                    "int x = 5;\nif (x > 0) System.out.println(\"pos\");\nelse System.out.println(\"non-pos\");",
                ),
            },
        ],
        code_example=_code(
            """
int x = 5;
if (x > 0) System.out.println("pos");
else System.out.println("non-pos");
""",
        ),
        common_mistakes=[
            {"mistake": 
"Forgetting break in switch", "fix": 
"Add break to avoid fall-through."},
        ],
        exercise={
            "description": "x=5, if/else print pos/non-pos.",
            "starter_code": (
                """
int x = 5;
// TODO if (x > 0) System.out.println("pos");
// TODO else System.out.println("non-pos");
""",
            ),
            "hints": "System.out.println(\"pos\");\nSystem.out.println(\"non-pos\");",
            "expected_output": "pos",
        },
        quiz={
            "question": "Blocks in Java use?",
            "options": [
                "{} braces",
                "indentation",
                "end keyword",
                "parentheses",
            ],
            "correct": 0,
            "explanation": "Java uses curly braces for blocks.",
        },
        key_takeaways=[
            "if/else if/else",
            "switch with break",
            "{} blocks",
        ],
            next_steps="Learn loops next.",
        ),
        _lesson(
            lesson_id="java-l05-07",
            theory=(
                "for (init; condition; update) { } loop. while (cond) { }. do-while { } while (cond).",
            ),
            analogy=(
                "Loops repeat code blocks.",
            ),
            sections=[
            {
                "heading": "Loops",
                "body": (
                    "for (int i = 0; i < 3; i++) System.out.println(i);",
                ),
            },
        ],
        code_example=_code(
            """
for (int i = 0; i < 3; i++) System.out.println(i);
""",
        ),
        common_mistakes=[
            {"mistake": 
"Off-by-one in loop bound", "fix": 
"Use i < n for 0..n-1."},
        ],
        exercise={
            "description": "for i=0;i<3;i++ print i.",
            "starter_code": (
                """
for (int i = 0; i < 3; i++) {
    // TODO System.out.println(i);
}
""",
            ),
            "hints": "System.out.println(i);",
            "expected_output": "0\n1\n2",
        },
        quiz={
            "question": "for init;condition;update runs?",
            "options": [
                "init once, condition each, update after",
                "all each time",
                "init each time",
                "never",
            ],
            "correct": 0,
            "explanation": "Init once, condition each iteration, update after each body.",
        },
        key_takeaways=[
            "for/while/do-while",
            "off-by-one care",
            "i < n for 0..n-1",
        ],
            next_steps="Learn arrays next.",
        ),
        _lesson(
            lesson_id="java-l05-08",
            theory=(
                "Arrays: int[] arr = new int[5]; or int[] arr = {1, 2, 3};. Fixed size. arr.length.",
            ),
            analogy=(
                "An array is like a fixed row of boxes.",
            ),
            sections=[
            {
                "heading": "Arrays",
                "body": (
                    "int[] arr = {1, 2, 3};\nSystem.out.println(arr.length);  // 3",
                ),
            },
        ],
        code_example=_code(
            """
int[] arr = {1, 2, 3};
System.out.println(arr.length);
""",
        ),
        common_mistakes=[
            {"mistake": 
"Accessing negative or >= length index", "fix": 
"Check 0 <= i < arr.length."},
        ],
        exercise={
            "description": "arr={1,2,3}, print arr.length.",
            "starter_code": (
                """
int[] arr = {1, 2, 3};
// TODO System.out.println(arr.length);
""",
            ),
            "hints": "System.out.println(arr.length);",
            "expected_output": "3",
        },
        quiz={
            "question": "Array size is?",
            "options": [
                "fixed",
                "dynamic",
                "growable",
                "unlimited",
            ],
            "correct": 0,
            "explanation": "Java arrays have fixed size after creation.",
        },
        key_takeaways=[
            "int[] arr = new int[n]",
            "arr.length",
            "fixed size",
        ],
            next_steps="Learn ArrayList next.",
        ),
        _lesson(
            lesson_id="java-l06-06",
            theory=(
                "ArrayList<E> from java.util is a resizable list. add(), get(), size(), remove().",
            ),
            analogy=(
                "ArrayList is like a resizable array.",
            ),
            sections=[
            {
                "heading": "ArrayList",
                "body": (
                    "ArrayList<String> list = new ArrayList<>();\nlist.add(\"A\");\nSystem.out.println(list.size());",
                ),
            },
        ],
        code_example=_code(
            """
import java.util.ArrayList;
ArrayList<String> list = new ArrayList<>();
list.add("A");
System.out.println(list.size());
""",
        ),
        common_mistakes=[
            {"mistake": 
"Forgetting import", "fix": 
"Import java.util.ArrayList."},
        ],
        exercise={
            "description": "ArrayList add A, print size.",
            "starter_code": (
                """
import java.util.ArrayList;
ArrayList<String> list = new ArrayList<>();
// TODO list.add("A");
// TODO System.out.println(list.size());
""",
            ),
            "hints": "list.add(\"A\");\nSystem.out.println(list.size());",
            "expected_output": "1",
        },
        quiz={
            "question": "ArrayList is?",
            "options": [
                "resizable",
                "fixed",
                "sorted",
                "unique",
            ],
            "correct": 0,
            "explanation": "ArrayList grows as elements are added.",
        },
        key_takeaways=[
            "ArrayList<E> resizable",
            "add/get/size/remove",
            "import java.util.ArrayList",
        ],
            next_steps="Learn HashMap next.",
        ),
        _lesson(
            lesson_id="java-l06-07",
            theory=(
                "HashMap<K,V> from java.util stores key-value pairs. put(), get(), containsKey().",
            ),
            analogy=(
                "HashMap is like a dictionary \u2014 look up values by key.",
            ),
            sections=[
            {
                "heading": "HashMap",
                "body": (
                    "HashMap<String, Integer> m = new HashMap<>();\nm.put(\"a\", 1);\nSystem.out.println(m.get(\"a\"));",
                ),
            },
        ],
        code_example=_code(
            """
import java.util.HashMap;
HashMap<String, Integer> m = new HashMap<>();
m.put("a", 1);
System.out.println(m.get("a"));
""",
        ),
        common_mistakes=[
            {"mistake": 
"get returns null for missing key", "fix": 
"Use containsKey() to check first."},
        ],
        exercise={
            "description": "HashMap put a=1, print get(a).",
            "starter_code": (
                """
import java.util.HashMap;
HashMap<String, Integer> m = new HashMap<>();
// TODO m.put("a", 1);
// TODO System.out.println(m.get("a"));
""",
            ),
            "hints": "m.put(\"a\", 1);\nSystem.out.println(m.get(\"a\"));",
            "expected_output": "1",
        },
        quiz={
            "question": "HashMap get missing returns?",
            "options": [
                "null",
                "0",
                "-1",
                "error",
            ],
            "correct": 0,
            "explanation": "HashMap.get returns null if key absent.",
        },
        key_takeaways=[
            "HashMap<K,V> key-value",
            "put/get/containsKey",
            "null for missing",
        ],
            next_steps="Learn String next.",
        ),
        _lesson(
            lesson_id="java-l06-08",
            theory=(
                "String is immutable. Use StringBuilder for mutable string building. String methods: length(), substring(), equals().",
            ),
            analogy=(
                "String is like sealed text; StringBuilder is like an editable draft.",
            ),
            sections=[
            {
                "heading": "Strings",
                "body": (
                    "String s = \"hello\";\nSystem.out.println(s.length());  // 5",
                ),
            },
        ],
        code_example=_code(
            """
String s = "hello";
System.out.println(s.length());
""",
        ),
        common_mistakes=[
            {"mistake": 
"Comparing strings with ==", "fix": 
"Use equals() for content comparison."},
        ],
        exercise={
            "description": "s=\"hello\", print s.length().",
            "starter_code": (
                """
String s = "hello";
// TODO System.out.println(s.length());
""",
            ),
            "hints": "System.out.println(s.length());",
            "expected_output": "5",
        },
        quiz={
            "question": "Compare strings with?",
            "options": [
                "equals()",
                "==",
                "compareTo()",
                "is()",
            ],
            "correct": 0,
            "explanation": "Use equals() for string content comparison.",
        },
        key_takeaways=[
            "String immutable",
            "StringBuilder mutable",
            "equals() for comparison",
        ],
            next_steps="Learn OOP next.",
        ),
        _lesson(
            lesson_id="java-l07-06",
            theory=(
                "class defines fields and methods. Constructor same name as class. this refers to current instance.",
            ),
            analogy=(
                "A class is like a blueprint; this is \"this object\".",
            ),
            sections=[
            {
                "heading": "Class and constructor",
                "body": (
                    "class Box {\n    int w;\n    Box(int w) { this.w = w; }\n}",
                ),
            },
        ],
        code_example=_code(
            """
class Box {
    int w;
    Box(int w) { this.w = w; }
}
Box b = new Box(5);
System.out.println(b.w);
""",
        ),
        common_mistakes=[
            {"mistake": 
"Forgetting this.", "fix": 
"Use this.field to disambiguate from parameters."},
        ],
        exercise={
            "description": "class Box int w, Box(int w) this.w=w, new Box(5) print w.",
            "starter_code": (
                """
class Box {
    int w;
    // TODO Box(int w) { this.w = w; }
}
Box b = new Box(5);
System.out.println(b.w);
""",
            ),
            "hints": "Box(int w) { this.w = w; }",
            "expected_output": "5",
        },
        quiz={
            "question": "this refers to?",
            "options": [
                "current instance",
                "class",
                "parent",
                "nothing",
            ],
            "correct": 0,
            "explanation": "this is the current instance.",
        },
        key_takeaways=[
            "class blueprint",
            "constructor same name",
            "this = instance",
        ],
            next_steps="Learn inheritance next.",
        ),
        _lesson(
            lesson_id="java-l07-07",
            theory=(
                "Inheritance: class Child extends Parent. Child inherits public/protected members. super calls parent constructor/method.",
            ),
            analogy=(
                "Inheritance is like a child building on a parent.",
            ),
            sections=[
            {
                "heading": "Inheritance",
                "body": (
                    "class Parent { void show() { System.out.println(\"P\"); } }\nclass Child extends Parent {}",
                ),
            },
        ],
        code_example=_code(
            """
class Parent { void show() { System.out.println("P"); } }
class Child extends Parent {}
Child c = new Child();
c.show();
""",
        ),
        common_mistakes=[
            {"mistake": 
"Forgetting super() in constructor", "fix": 
"Call super() to invoke parent constructor."},
        ],
        exercise={
            "description": "class Parent show, class Child extends Parent, c.show().",
            "starter_code": (
                """
class Parent { void show() { System.out.println("P"); } }
class Child extends Parent {
    // TODO }
}
Child c = new Child();
c.show();
""",
            ),
            "hints": "",
            "expected_output": "P",
        },
        quiz={
            "question": "extends keyword?",
            "options": [
                "inherits",
                "implements",
                "creates",
                "deletes",
            ],
            "correct": 0,
            "explanation": "extends creates inheritance.",
        },
        key_takeaways=[
            "class Child extends Parent",
            "super() parent constructor",
            "inherits public/protected",
        ],
            next_steps="Learn polymorphism next.",
        ),
        _lesson(
            lesson_id="java-l07-08",
            theory=(
                "Polymorphism: Parent ref = new Child();. Override methods with @Override. Dynamic dispatch calls child's overridden method.",
            ),
            analogy=(
                "Polymorphism is like a remote working with different devices.",
            ),
            sections=[
            {
                "heading": "Polymorphism",
                "body": (
                    "class P { void m() { System.out.println(\"P\"); } }\nclass C extends P { @Override void m() { System.out.println(\"C\"); } }\nP p = new C();\np.m();",
                ),
            },
        ],
        code_example=_code(
            """
class P { void m() { System.out.println("P"); } }
class C extends P { @Override void m() { System.out.println("C"); } }
P p = new C();
p.m();
""",
        ),
        common_mistakes=[
            {"mistake": 
"Missing @Override", "fix": 
"Use @Override to ensure correct override."},
        ],
        exercise={
            "description": "class P m, class C extends P @Override m, P p=new C(), p.m().",
            "starter_code": (
                """
class P { void m() { System.out.println("P"); } }
class C extends P {
    // TODO @Override void m() { System.out.println("C"); }
}
P p = new C();
p.m();
""",
            ),
            "hints": "@Override\nvoid m() { System.out.println(\"C\"); }",
            "expected_output": "C",
        },
        quiz={
            "question": "Dynamic dispatch calls?",
            "options": [
                "overridden method",
                "parent method",
                "static method",
                "nothing",
            ],
            "correct": 0,
            "explanation": "Calls the overridden child method at runtime.",
        },
        key_takeaways=[
            "Parent ref = new Child()",
            "@Override override",
            "dynamic dispatch",
        ],
            next_steps="Learn interfaces next.",
        ),
        _lesson(
            lesson_id="java-l08-06",
            theory=(
                "interface defines a contract. class Impl implements Interface. Java 8+: default methods in interfaces.",
            ),
            analogy=(
                "An interface is like a contract that classes must fulfill.",
            ),
            sections=[
            {
                "heading": "Interface",
                "body": (
                    "interface Drawable { void draw(); }\nclass Circle implements Drawable { public void draw() { System.out.println(\"circle\"); } }",
                ),
            },
        ],
        code_example=_code(
            """
interface Drawable { void draw(); }
class Circle implements Drawable { public void draw() { System.out.println("circle"); } }
Drawable d = new Circle();
d.draw();
""",
        ),
        common_mistakes=[
            {"mistake": 
"Missing public in implementing method", "fix": 
"Implementing methods must be public."},
        ],
        exercise={
            "description": "interface Drawable draw, class Circle implements, d.draw().",
            "starter_code": (
                """
interface Drawable { void draw(); }
class Circle implements Drawable {
    // TODO public void draw() { System.out.println("circle"); }
}
Drawable d = new Circle();
d.draw();
""",
            ),
            "hints": "public void draw() { System.out.println(\"circle\"); }",
            "expected_output": "circle",
        },
        quiz={
            "question": "A class uses? to implement interface",
            "options": [
                "implements",
                "extends",
                "uses",
                "inherits",
            ],
            "correct": 0,
            "explanation": "implements keyword for interfaces.",
        },
        key_takeaways=[
            "interface contract",
            "implements keyword",
            "default methods Java 8+",
        ],
            next_steps="Learn exceptions next.",
        ),
        _lesson(
            lesson_id="java-l08-07",
            theory=(
                "Exceptions: try/catch/finally. throw new Exception(\"msg\"). Checked exceptions must be caught or declared throws.",
            ),
            analogy=(
                "Exceptions are like error signals.",
            ),
            sections=[
            {
                "heading": "Exceptions",
                "body": (
                    "try {\n    int x = 1 / 0;\n} catch (ArithmeticException e) {\n    System.out.println(\"err\");\n}",
                ),
            },
        ],
        code_example=_code(
            """
try {
    int x = 1 / 0;
} catch (ArithmeticException e) {
    System.out.println("err");
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Catching Exception too broadly", "fix": 
"Catch specific exception types."},
        ],
        exercise={
            "description": "try x=1/0 catch ArithmeticException print err.",
            "starter_code": (
                """
try {
    int x = 1 / 0;
    // TODO }
// TODO catch (ArithmeticException e) {
// TODO     System.out.println("err");
}
""",
            ),
            "hints": "System.out.println(\"err\");",
            "expected_output": "err",
        },
        quiz={
            "question": "Checked exceptions must?",
            "options": [
                "be caught or declared",
                "be ignored",
                "always crash",
                "never happen",
            ],
            "correct": 0,
            "explanation": "Checked exceptions require catch or throws declaration.",
        },
        key_takeaways=[
            "try/catch/finally",
            "throw new Exception",
            "catch specific types",
        ],
            next_steps="Learn collections next.",
        ),
        _lesson(
            lesson_id="java-l08-08",
            theory=(
                "Collections Framework: List, Set, Map interfaces. ArrayList, HashSet, HashMap implementations.",
            ),
            analogy=(
                "Collections are like containers for groups of objects.",
            ),
            sections=[
            {
                "heading": "Collections",
                "body": (
                    "List<String> list = new ArrayList<>();\nlist.add(\"A\");\nSet<String> set = new HashSet<>();",
                ),
            },
        ],
        code_example=_code(
            """
import java.util.*;
List<String> list = new ArrayList<>();
list.add("A");
Set<String> set = new HashSet<>();
""",
        ),
        common_mistakes=[
            {"mistake": 
"Using raw types", "fix": 
"Use generics: ArrayList<String> not ArrayList."},
        ],
        exercise={
            "description": "List add A, Set HashSet.",
            "starter_code": (
                """
import java.util.*;
// TODO List<String> list = new ArrayList<>();
// TODO list.add("A");
// TODO Set<String> set = new HashSet<>();
""",
            ),
            "hints": "list.add(\"A\");\nSet<String> set = new HashSet<>();",
            "expected_output": "(collections created)",
        },
        quiz={
            "question": "Collections Framework includes?",
            "options": [
                "List, Set, Map",
                "only arrays",
                "only strings",
                "nothing",
            ],
            "correct": 0,
            "explanation": "List, Set, Map are core collection interfaces.",
        },
        key_takeaways=[
            "List/Set/Map interfaces",
            "ArrayList/HashSet/HashMap impls",
            "use generics",
        ],
            next_steps="Learn generics next.",
        ),
        _lesson(
            lesson_id="java-l08-09",
            theory=(
                "Generics: Box<T> with type parameter. Box<String> b = new Box<>();. Type safety at compile time.",
            ),
            analogy=(
                "Generics are like templates \u2014 one class, many types.",
            ),
            sections=[
            {
                "heading": "Generics",
                "body": (
                    "Box<String> b = new Box<>();\nb.set(\"hello\");\nString s = b.get();",
                ),
            },
        ],
        code_example=_code(
            """
class Box<T> {
    private T value;
    public void set(T v) { value = v; }
    public T get() { return value; }
}
Box<String> b = new Box<>();
b.set("hello");
System.out.println(b.get());
""",
        ),
        common_mistakes=[
            {"mistake": 
"Using raw type Box", "fix": 
"Always specify type parameter: Box<String>."},
        ],
        exercise={
            "description": "Box<String> b, set hello, print get().",
            "starter_code": (
                """
class Box<T> {
    private T value;
    public void set(T v) { value = v; }
    public T get() { return value; }
}
// TODO Box<String> b = new Box<>();
// TODO b.set("hello");
// TODO System.out.println(b.get());
""",
            ),
            "hints": "b.set(\"hello\");\nSystem.out.println(b.get());",
            "expected_output": "hello",
        },
        quiz={
            "question": "Box<String> means?",
            "options": [
                "T is String",
                "T is box",
                "T is number",
                "nothing",
            ],
            "correct": 0,
            "explanation": "Type parameter T is bound to String.",
        },
        key_takeaways=[
            "Box<T> type parameter",
            "compile-time type safety",
            "diamond operator <>",
        ],
            next_steps="Learn streams next.",
        ),
        _lesson(
            lesson_id="java-l09-06",
            theory=(
                "Streams: list.stream().filter().collect(). Stream API processes collections functionally.",
            ),
            analogy=(
                "Streams are like assembly lines \u2014 filter, map, collect.",
            ),
            sections=[
            {
                "heading": "Streams",
                "body": (
                    "List<Integer> nums = Arrays.asList(1, 2, 3, 4);\nint sum = nums.stream().filter(n -> n % 2 == 0).mapToInt(Integer::intValue).sum();",
                ),
            },
        ],
        code_example=_code(
            """
import java.util.*;
List<Integer> nums = Arrays.asList(1, 2, 3, 4);
int sum = nums.stream().filter(n -> n % 2 == 0).mapToInt(Integer::intValue).sum();
System.out.println(sum);
""",
        ),
        common_mistakes=[
            {"mistake": 
"Streams are lazy", "fix": 
"Terminal operation (collect, sum) triggers execution."},
        ],
        exercise={
            "description": "nums stream filter even sum.",
            "starter_code": (
                """
import java.util.*;
List<Integer> nums = Arrays.asList(1, 2, 3, 4);
// TODO int sum = nums.stream().filter(n -> n % 2 == 0).mapToInt(Integer::intValue).sum();
// TODO System.out.println(sum);
""",
            ),
            "hints": "int sum = nums.stream().filter(n -> n % 2 == 0).mapToInt(Integer::intValue).sum();\nSystem.out.println(sum);",
            "expected_output": "6",
        },
        quiz={
            "question": "Streams are?",
            "options": [
                "lazy until terminal",
                "eager always",
                "mutable",
                "sorted",
            ],
            "correct": 0,
            "explanation": "Intermediate ops are lazy; terminal op executes.",
        },
        key_takeaways=[
            "stream().filter().collect()",
            "lazy intermediate",
            "terminal triggers",
        ],
            next_steps="Learn lambdas next.",
        ),
        _lesson(
            lesson_id="java-l09-07",
            theory=(
                "Lambda: (params) -> body. Used with functional interfaces (one abstract method).",
            ),
            analogy=(
                "Lambdas are like anonymous functions.",
            ),
            sections=[
            {
                "heading": "Lambdas",
                "body": (
                    "Runnable r = () -> System.out.println(\"hi\");\nr.run();",
                ),
            },
        ],
        code_example=_code(
            """
Runnable r = () -> System.out.println("hi");
r.run();
""",
        ),
        common_mistakes=[
            {"mistake": 
"Lambda with multiple statements", "fix": 
"Use braces {} for multi-statement body."},
        ],
        exercise={
            "description": "Runnable r = () -> println hi, r.run().",
            "starter_code": (
                """
Runnable r = () -> System.out.println("hi");
// TODO r.run();
""",
            ),
            "hints": "r.run();",
            "expected_output": "hi",
        },
        quiz={
            "question": "Lambda syntax?",
            "options": [
                "(params) -> body",
                "function name()",
                "class name {}",
                "nothing",
            ],
            "correct": 0,
            "explanation": "(params) -> body is lambda syntax.",
        },
        key_takeaways=[
            "(params) -> body",
            "functional interfaces",
            "anonymous functions",
        ],
            next_steps="Learn I/O next.",
        ),
        _lesson(
            lesson_id="java-l09-08",
            theory=(
                "java.nio.file.Files: Files.readAllLines(path), Files.write(path, bytes). Paths.get(\"file.txt\") creates Path.",
            ),
            analogy=(
                "Files is like a modern file utility.",
            ),
            sections=[
            {
                "heading": "Files I/O",
                "body": (
                    "import java.nio.file.*;\nList<String> lines = Files.readAllLines(Paths.get(\"file.txt\"));",
                ),
            },
        ],
        code_example=_code(
            """
import java.nio.file.*;
java.nio.file.Path p = java.nio.file.Paths.get("file.txt");
List<String> lines = Files.readAllLines(p);
""",
        ),
        common_mistakes=[
            {"mistake": 
"Not handling IOException", "fix": 
"Catch or declare IOException."},
        ],
        exercise={
            "description": "Files.readAllLines(Paths.get(file.txt)).",
            "starter_code": (
                """
import java.nio.file.*;
// TODO java.nio.file.Path p = java.nio.file.Paths.get("file.txt");
// TODO List<String> lines = Files.readAllLines(p);
""",
            ),
            "hints": "List<String> lines = Files.readAllLines(p);",
            "expected_output": "(reads lines)",
        },
        quiz={
            "question": "Files.readAllLines returns?",
            "options": [
                "List<String>",
                "String",
                "byte[]",
                "nothing",
            ],
            "correct": 0,
            "explanation": "readAllLines returns List<String>.",
        },
        key_takeaways=[
            "java.nio.file.Files",
            "Paths.get",
            "IOException handling",
        ],
            next_steps="Learn threads next.",
        ),
        _lesson(
            lesson_id="java-l10-06",
            theory=(
                "Threads: extends Thread or implements Runnable. t.start() begins execution. t.join() waits for completion.",
            ),
            analogy=(
                "Threads are like concurrent workers.",
            ),
            sections=[
            {
                "heading": "Threads",
                "body": (
                    "class MyThread extends Thread {\n    public void run() { System.out.println(\"running\"); }\n}\nMyThread t = new MyThread();\nt.start();",
                ),
            },
        ],
        code_example=_code(
            """
class MyThread extends Thread {
    public void run() { System.out.println("running"); }
}
MyThread t = new MyThread();
t.start();
""",
        ),
        common_mistakes=[
            {"mistake": 
"Calling run() directly", "fix": 
"Use start() to create new thread; run() executes in current thread."},
        ],
        exercise={
            "description": "MyThread extends Thread run, t.start().",
            "starter_code": (
                """
class MyThread extends Thread {
    // TODO public void run() { System.out.println("running"); }
}
MyThread t = new MyThread();
// TODO t.start();
""",
            ),
            "hints": "t.start();",
            "expected_output": "running",
        },
        quiz={
            "question": "To start thread use?",
            "options": [
                "start()",
                "run()",
                "begin()",
                "launch()",
            ],
            "correct": 0,
            "explanation": "start() begins a new thread.",
        },
        key_takeaways=[
            "extends Thread/implements Runnable",
            "start() not run()",
            "join() waits",
        ],
            next_steps="Learn synchronization next.",
        ),
        _lesson(
            lesson_id="java-l10-07",
            theory=(
                "synchronized keyword prevents concurrent access. synchronized method or synchronized block.",
            ),
            analogy=(
                "synchronized is like a mutex lock.",
            ),
            sections=[
            {
                "heading": "Synchronization",
                "body": (
                    "public synchronized void increment() { count++; }",
                ),
            },
        ],
        code_example=_code(
            """
public synchronized void increment() { count++; }
""",
        ),
        common_mistakes=[
            {"mistake": 
"Forgetting synchronized on shared data", "fix": 
"Use synchronized for thread-safe access."},
        ],
        exercise={
            "description": "public synchronized void increment() count++.",
            "starter_code": (
                """
public // TODO synchronized void increment() { count++; }
""",
            ),
            "hints": "synchronized void increment() { count++; }",
            "expected_output": "(synchronized method)",
        },
        quiz={
            "question": "synchronized prevents?",
            "options": [
                "concurrent access",
                "compilation",
                "instantiation",
                "nothing",
            ],
            "correct": 0,
            "explanation": "synchronized prevents concurrent thread access.",
        },
        key_takeaways=[
            "synchronized method/block",
            "thread-safe access",
            "prevents race conditions",
        ],
            next_steps="Learn collections concurrent next.",
        ),
        _lesson(
            lesson_id="java-l10-08",
            theory=(
                "java.util.concurrent: ConcurrentHashMap, ExecutorService, Future. ExecutorService es = Executors.newFixedThreadPool(4);",
            ),
            analogy=(
                "Concurrent utilities are like advanced thread management.",
            ),
            sections=[
            {
                "heading": "Concurrent utilities",
                "body": (
                    "ExecutorService es = Executors.newFixedThreadPool(4);\nes.submit(() -> System.out.println(\"task\"));",
                ),
            },
        ],
        code_example=_code(
            """
import java.util.concurrent.*;
ExecutorService es = Executors.newFixedThreadPool(4);
es.submit(() -> System.out.println("task"));
""",
        ),
        common_mistakes=[
            {"mistake": 
"Forgetting shutdown", "fix": 
"Call es.shutdown() to release threads."},
        ],
        exercise={
            "description": "ExecutorService newFixedThreadPool(4), submit task.",
            "starter_code": (
                """
import java.util.concurrent.*;
// TODO ExecutorService es = Executors.newFixedThreadPool(4);
// TODO es.submit(() -> System.out.println("task"));
""",
            ),
            "hints": "es.submit(() -> System.out.println(\"task\"));",
            "expected_output": "(task submitted)",
        },
        quiz={
            "question": "ExecutorService needs?",
            "options": [
                "shutdown()",
                "start()",
                "init()",
                "nothing",
            ],
            "correct": 0,
            "explanation": "shutdown() releases thread pool resources.",
        },
        key_takeaways=[
            "ConcurrentHashMap/ExecutorService/Future",
            "shutdown() required",
            "java.util.concurrent",
        ],
            next_steps="Learn annotations next.",
        ),
        _lesson(
            lesson_id="java-l11-06",
            theory=(
                "Annotations: @Override, @Deprecated, @SuppressWarnings. Custom: @interface MyAnno {}.",
            ),
            analogy=(
                "Annotations are like metadata labels.",
            ),
            sections=[
            {
                "heading": "Annotations",
                "body": (
                    "@Override\npublic String toString() { return \"obj\"; }",
                ),
            },
        ],
        code_example=_code(
            """
@Override
public String toString() { return "obj"; }
""",
        ),
        common_mistakes=[
            {"mistake": 
"Creating invalid custom annotation", "fix": 
"Use @interface with proper elements."},
        ],
        exercise={
            "description": "@Override toString return obj.",
            "starter_code": (
                """
@Override
// TODO public String toString() { return "obj"; }
""",
            ),
            "hints": "public String toString() { return \"obj\"; }",
            "expected_output": "obj",
        },
        quiz={
            "question": "Annotations provide?",
            "options": [
                "metadata",
                "code",
                "data",
                "nothing",
            ],
            "correct": 0,
            "explanation": "Annotations provide metadata to tools/compiler.",
        },
        key_takeaways=[
            "@Override/@Deprecated",
            "@interface custom",
            "metadata",
        ],
            next_steps="Learn reflection next.",
        ),
        _lesson(
            lesson_id="java-l11-07",
            theory=(
                "Reflection: Class.forName(\"name\"), getDeclaredMethods(), getDeclaredFields(). Inspect classes at runtime.",
            ),
            analogy=(
                "Reflection is like looking inside a class at runtime.",
            ),
            sections=[
            {
                "heading": "Reflection",
                "body": (
                    "Class<?> c = Class.forName(\"java.lang.String\");\nSystem.out.println(c.getName());",
                ),
            },
        ],
        code_example=_code(
            """
Class<?> c = Class.forName("java.lang.String");
System.out.println(c.getName());
""",
        ),
        common_mistakes=[
            {"mistake": 
"ClassNotFoundException", "fix": 
"Catch ClassNotFoundException for forName."},
        ],
        exercise={
            "description": "Class.forName(String.class), print getName().",
            "starter_code": (
                """
// TODO Class<?> c = Class.forName("java.lang.String");
// TODO System.out.println(c.getName());
""",
            ),
            "hints": "System.out.println(c.getName());",
            "expected_output": "java.lang.String",
        },
        quiz={
            "question": "Reflection uses?",
            "options": [
                "Class.forName",
                "newInstance",
                "cast",
                "instanceof",
            ],
            "correct": 0,
            "explanation": "Class.forName loads a class by name.",
        },
        key_takeaways=[
            "Class.forName/getDeclaredMethods",
            "runtime inspection",
            "ClassNotFoundException",
        ],
            next_steps="Learn enum next.",
        ),
        _lesson(
            lesson_id="java-l11-08",
            theory=(
                "enum: enum Day { MON, TUE, WED }. Enum has name(), ordinal(), values().",
            ),
            analogy=(
                "Enum is like a set of named constants.",
            ),
            sections=[
            {
                "heading": "Enum",
                "body": (
                    "enum Day { MON, TUE }\nSystem.out.println(Day.MON);",
                ),
            },
        ],
        code_example=_code(
            """
enum Day { MON, TUE }
System.out.println(Day.MON);
""",
        ),
        common_mistakes=[
            {"mistake": 
"Comparing enum with ==", "fix": 
"Use equals() or == (enums allow ==)."},
        ],
        exercise={
            "description": "enum Day MON TUE, print Day.MON.",
            "starter_code": (
                """
enum Day { MON, TUE }
// TODO System.out.println(Day.MON);
""",
            ),
            "hints": "System.out.println(Day.MON);",
            "expected_output": "MON",
        },
        quiz={
            "question": "Enum has?",
            "options": [
                "name(), ordinal(), values()",
                "only name()",
                "nothing",
                "only values()",
            ],
            "correct": 0,
            "explanation": "Enums have name(), ordinal(), values() methods.",
        },
        key_takeaways=[
            "enum Day { MON, TUE }",
            "name()/ordinal()/values()",
            "== works for enums",
        ],
            next_steps="Learn Optional next.",
        ),
        _lesson(
            lesson_id="java-l12-06",
            theory=(
                "Optional<T> from java.util avoids null. Optional.of(val), empty(), isPresent(), orElse().",
            ),
            analogy=(
                "Optional is like a box that may or may not contain a value.",
            ),
            sections=[
            {
                "heading": "Optional",
                "body": (
                    "Optional<String> o = Optional.of(\"hi\");\nSystem.out.println(o.orElse(\"default\"));",
                ),
            },
        ],
        code_example=_code(
            """
import java.util.Optional;
Optional<String> o = Optional.of("hi");
System.out.println(o.orElse("default"));
""",
        ),
        common_mistakes=[
            {"mistake": 
"Calling get() on empty Optional", "fix": 
"Use orElse() or isPresent() first."},
        ],
        exercise={
            "description": "Optional.of(hi), print orElse(default).",
            "starter_code": (
                """
import java.util.Optional;
Optional<String> o = Optional.of("hi");
// TODO System.out.println(o.orElse("default"));
""",
            ),
            "hints": "System.out.println(o.orElse(\"default\"));",
            "expected_output": "hi",
        },
        quiz={
            "question": "Optional avoids?",
            "options": [
                "null",
                "zero",
                "empty string",
                "nothing",
            ],
            "correct": 0,
            "explanation": "Optional avoids NullPointerException from null.",
        },
        key_takeaways=[
            "Optional.of/empty/isPresent/orElse",
            "avoids null",
            "java.util.Optional",
        ],
            next_steps="Learn dates next.",
        ),
        _lesson(
            lesson_id="java-l12-07",
            theory=(
                "java.time: LocalDate, LocalTime, LocalDateTime. DateTimeFormatter for parsing/formatting.",
            ),
            analogy=(
                "java.time is like a modern calendar and clock.",
            ),
            sections=[
            {
                "heading": "java.time",
                "body": (
                    "LocalDate now = LocalDate.now();\nSystem.out.println(now);",
                ),
            },
        ],
        code_example=_code(
            """
import java.time.LocalDate;
LocalDate now = LocalDate.now();
System.out.println(now);
""",
        ),
        common_mistakes=[
            {"mistake": 
"Using old java.util.Date", "fix": 
"Prefer java.time for new code."},
        ],
        exercise={
            "description": "LocalDate now, print now.",
            "starter_code": (
                """
import java.time.LocalDate;
// TODO LocalDate now = LocalDate.now();
// TODO System.out.println(now);
""",
            ),
            "hints": "System.out.println(now);",
            "expected_output": "(current date)",
        },
        quiz={
            "question": "java.time includes?",
            "options": [
                "LocalDate, LocalTime",
                "java.util.Date only",
                "Calendar only",
                "nothing",
            ],
            "correct": 0,
            "explanation": "java.time has LocalDate, LocalTime, LocalDateTime.",
        },
        key_takeaways=[
            "LocalDate/LocalTime/LocalDateTime",
            "DateTimeFormatter",
            "modern date-time API",
        ],
            next_steps="Learn properties next.",
        ),
        _lesson(
            lesson_id="java-l12-08",
            theory=(
                "Properties: Properties props = new Properties(); props.setProperty(k, v); props.store().",
            ),
            analogy=(
                "Properties is like key-value config storage.",
            ),
            sections=[
            {
                "heading": "Properties",
                "body": (
                    "Properties p = new Properties();\np.setProperty(\"key\", \"value\");\nSystem.out.println(p.getProperty(\"key\"));",
                ),
            },
        ],
        code_example=_code(
            """
Properties p = new Properties();
p.setProperty("key", "value");
System.out.println(p.getProperty("key"));
""",
        ),
        common_mistakes=[
            {"mistake": 
"Properties are strings only", "fix": 
"Keys and values are Strings."},
        ],
        exercise={
            "description": "Properties setProperty key value, print getProperty.",
            "starter_code": (
                """
Properties p = new Properties();
// TODO p.setProperty("key", "value");
// TODO System.out.println(p.getProperty("key"));
""",
            ),
            "hints": "System.out.println(p.getProperty(\"key\"));",
            "expected_output": "value",
        },
        quiz={
            "question": "Properties stores?",
            "options": [
                "String key-value",
                "any objects",
                "only ints",
                "nothing",
            ],
            "correct": 0,
            "explanation": "Properties stores String key-value pairs.",
        },
        key_takeaways=[
            "Properties setProperty/getProperty",
            "String key-value",
            "config storage",
        ],
            next_steps="Java core complete.",
        ),
        _lesson(
            lesson_id="java-l12-09",
            theory=(
                "abstract class cannot be instantiated. abstract methods have no body. Subclasses must implement abstract methods.",
            ),
            analogy=(
                "abstract class is like an incomplete blueprint \u2014 subclasses finish it.",
            ),
            sections=[
            {
                "heading": "abstract class",
                "body": (
                    "abstract class Shape { abstract double area(); }\nclass Circle extends Shape { public double area() { return 3.14; } }",
                ),
            },
        ],
        code_example=_code(
            """
abstract class Shape { abstract double area(); }
class Circle extends Shape { public double area() { return 3.14; } }
Shape s = new Circle();
System.out.println(s.area());
""",
        ),
        common_mistakes=[
            {"mistake": 
"Instantiating abstract class", "fix": 
"Use concrete subclass."},
        ],
        exercise={
            "description": "abstract Shape area, class Circle extends Shape area, new Circle print area.",
            "starter_code": (
                """
abstract class Shape { abstract double area(); }
class Circle extends Shape {
    // TODO public double area() { return 3.14; }
}
Shape s = new Circle();
System.out.println(s.area());
""",
            ),
            "hints": "public double area() { return 3.14; }\nSystem.out.println(s.area());",
            "expected_output": "3.14",
        },
        quiz={
            "question": "abstract class can?",
            "options": [
                "not be instantiated",
                "be instantiated",
                "only main",
                "nothing",
            ],
            "correct": 0,
            "explanation": "abstract classes cannot be instantiated directly.",
        },
        key_takeaways=[
            "abstract class no instance",
            "abstract methods no body",
            "subclasses implement",
        ],
            next_steps="Learn final next.",
        ),
        _lesson(
            lesson_id="java-l12-10",
            theory=(
                "final: final variable = constant, final method = cannot override, final class = cannot extend.",
            ),
            analogy=(
                "final is like a lock \u2014 prevents change.",
            ),
            sections=[
            {
                "heading": "final",
                "body": (
                    "final int X = 10;\nfinal void method() {}\nfinal class C {}",
                ),
            },
        ],
        code_example=_code(
            """
final int X = 10;
System.out.println(X);
""",
        ),
        common_mistakes=[
            {"mistake": 
"Changing final variable", "fix": 
"final variables are constants."},
        ],
        exercise={
            "description": "final int X=10, print X.",
            "starter_code": (
                """
final int X = 10;
// TODO System.out.println(X);
""",
            ),
            "hints": "System.out.println(X);",
            "expected_output": "10",
        },
        quiz={
            "question": "final variable is?",
            "options": [
                "constant",
                "mutable",
                "static only",
                "nothing",
            ],
            "correct": 0,
            "explanation": "final variables cannot be reassigned.",
        },
        key_takeaways=[
            "final = constant/cannot override/cannot extend",
            "prevents change",
            "immutable reference",
        ],
            next_steps="Learn static next.",
        ),
        _lesson(
            lesson_id="java-l12-11",
            theory=(
                "static: belongs to class, not instance. static method, static variable, static block. Access via ClassName.member.",
            ),
            analogy=(
                "static is like a shared resource for all instances.",
            ),
            sections=[
            {
                "heading": "static",
                "body": (
                    "class Counter { static int count = 0; }\nSystem.out.println(Counter.count);",
                ),
            },
        ],
        code_example=_code(
            """
class Counter { static int count = 0; }
System.out.println(Counter.count);
""",
        ),
        common_mistakes=[
            {"mistake": 
"Accessing static via instance (works but discouraged)", "fix": 
"Use ClassName.member for static."},
        ],
        exercise={
            "description": "class Counter static count=0, print Counter.count.",
            "starter_code": (
                """
class Counter { static int count = 0; }
// TODO System.out.println(Counter.count);
""",
            ),
            "hints": "System.out.println(Counter.count);",
            "expected_output": "0",
        },
        quiz={
            "question": "static belongs to?",
            "options": [
                "class",
                "instance",
                "method",
                "nothing",
            ],
            "correct": 0,
            "explanation": "static members belong to the class.",
        },
        key_takeaways=[
            "static = class-level",
            "ClassName.member access",
            "shared across instances",
        ],
            next_steps="Learn inner classes next.",
        ),
        _lesson(
            lesson_id="java-l12-12",
            theory=(
                "Inner class: defined inside another class. Can access outer class members. static nested class does not need outer instance.",
            ),
            analogy=(
                "Inner class is like a helper class inside another.",
            ),
            sections=[
            {
                "heading": "Inner class",
                "body": (
                    "class Outer { class Inner { void show() { System.out.println(\"inner\"); } } }",
                ),
            },
        ],
        code_example=_code(
            """
class Outer {
    class Inner { void show() { System.out.println("inner"); } }
}
Outer.Inner oi = new Outer().new Inner();
oi.show();
""",
        ),
        common_mistakes=[
            {"mistake": 
"Instantiating inner without outer", "fix": 
"Inner needs outer instance: new Outer().new Inner()."},
        ],
        exercise={
            "description": "class Outer class Inner show, new Outer().new Inner() show.",
            "starter_code": (
                """
class Outer {
    class Inner { void show() { System.out.println("inner"); } }
}
// TODO Outer.Inner oi = new Outer().new Inner();
// TODO oi.show();
""",
            ),
            "hints": "Outer.Inner oi = new Outer().new Inner();\noi.show();",
            "expected_output": "inner",
        },
        quiz={
            "question": "Inner class needs?",
            "options": [
                "outer instance",
                "static only",
                "nothing",
                "interface",
            ],
            "correct": 0,
            "explanation": "Non-static inner class needs an outer instance.",
        },
        key_takeaways=[
            "inner class inside outer",
            "new Outer().new Inner()",
            "static nested needs no outer",
        ],
            next_steps="Learn more collections next.",
        ),
        _lesson(
            lesson_id="java-l13-06",
            theory=(
                "LinkedList from java.util: doubly-linked list. addFirst, addLast, removeFirst, removeLast.",
            ),
            analogy=(
                "LinkedList is like a chain \u2014 add/remove at ends quickly.",
            ),
            sections=[
            {
                "heading": "LinkedList",
                "body": (
                    "LinkedList<String> list = new LinkedList<>();\nlist.addFirst(\"A\");\nlist.addLast(\"B\");\nSystem.out.println(list.removeFirst());",
                ),
            },
        ],
        code_example=_code(
            """
import java.util.LinkedList;
LinkedList<String> list = new LinkedList<>();
list.addFirst("A");
list.addLast("B");
System.out.println(list.removeFirst());
""",
        ),
        common_mistakes=[
            {"mistake": 
"removeFirst on empty list", "fix": 
"Check isEmpty() before removeFirst."},
        ],
        exercise={
            "description": "LinkedList addFirst A addLast B removeFirst print.",
            "starter_code": (
                """
import java.util.LinkedList;
LinkedList<String> list = new LinkedList<>();
// TODO list.addFirst("A"); list.addLast("B");
// TODO System.out.println(list.removeFirst());
""",
            ),
            "hints": "list.addFirst(\"A\");\nlist.addLast(\"B\");\nSystem.out.println(list.removeFirst());",
            "expected_output": "A",
        },
        quiz={
            "question": "LinkedList removeFirst removes?",
            "options": [
                "first element",
                "last element",
                "middle",
                "all",
            ],
            "correct": 0,
            "explanation": "removeFirst() removes the first element.",
        },
        key_takeaways=[
            "doubly-linked list",
            "addFirst/addLast/removeFirst/removeLast",
            "isEmpty() check",
        ],
            next_steps="Learn TreeSet next.",
        ),
        _lesson(
            lesson_id="java-l13-07",
            theory=(
                "TreeSet from java.util: sorted set of unique elements. Sorted by natural order or Comparator.",
            ),
            analogy=(
                "TreeSet is like a sorted set \u2014 unique and ordered.",
            ),
            sections=[
            {
                "heading": "TreeSet",
                "body": (
                    "TreeSet<Integer> set = new TreeSet<>();\nset.add(3);\nset.add(1);\nset.add(2);\nSystem.out.println(set);  // [1, 2, 3]",
                ),
            },
        ],
        code_example=_code(
            """
import java.util.TreeSet;
TreeSet<Integer> set = new TreeSet<>();
set.add(3);
set.add(1);
set.add(2);
System.out.println(set);
""",
        ),
        common_mistakes=[
            {"mistake": 
"Adding non-Comparable elements", "fix": 
"Elements must be Comparable or provide Comparator."},
        ],
        exercise={
            "description": "TreeSet add 3,1,2, print set.",
            "starter_code": (
                """
import java.util.TreeSet;
TreeSet<Integer> set = new TreeSet<>();
// TODO set.add(3); set.add(1); set.add(2);
// TODO System.out.println(set);
""",
            ),
            "hints": "set.add(3);\nset.add(1);\nset.add(2);\nSystem.out.println(set);",
            "expected_output": "[1, 2, 3]",
        },
        quiz={
            "question": "TreeSet is?",
            "options": [
                "sorted unique set",
                "unsorted list",
                "map",
                "nothing",
            ],
            "correct": 0,
            "explanation": "TreeSet stores unique elements in sorted order.",
        },
        key_takeaways=[
            "sorted unique set",
            "natural order or Comparator",
            "import java.util.TreeSet",
        ],
            next_steps="Learn PriorityQueue next.",
        ),
        _lesson(
            lesson_id="java-l13-08",
            theory=(
                "PriorityQueue from java.util: queue ordered by priority (natural order or Comparator). poll() removes head (highest priority).",
            ),
            analogy=(
                "PriorityQueue is like a triage \u2014 highest priority first.",
            ),
            sections=[
            {
                "heading": "PriorityQueue",
                "body": (
                    "PriorityQueue<Integer> pq = new PriorityQueue<>();\npq.offer(5);\npq.offer(1);\npq.offer(3);\nSystem.out.println(pq.poll());  // 1",
                ),
            },
        ],
        code_example=_code(
            """
import java.util.PriorityQueue;
PriorityQueue<Integer> pq = new PriorityQueue<>();
pq.offer(5);
pq.offer(1);
pq.offer(3);
System.out.println(pq.poll());
""",
        ),
        common_mistakes=[
            {"mistake": 
"poll on empty queue", "fix": 
"Check isEmpty() before poll()."},
        ],
        exercise={
            "description": "PriorityQueue offer 5,1,3, poll = 1.",
            "starter_code": (
                """
import java.util.PriorityQueue;
PriorityQueue<Integer> pq = new PriorityQueue<>();
// TODO pq.offer(5); pq.offer(1); pq.offer(3);
// TODO System.out.println(pq.poll());
""",
            ),
            "hints": "pq.offer(5);\npq.offer(1);\npq.offer(3);\nSystem.out.println(pq.poll());",
            "expected_output": "1",
        },
        quiz={
            "question": "PriorityQueue poll removes?",
            "options": [
                "highest priority (head)",
                "last element",
                "random",
                "nothing",
            ],
            "correct": 0,
            "explanation": "poll() removes the head (smallest by natural order).",
        },
        key_takeaways=[
            "min-heap priority queue",
            "offer/poll/isEmpty",
            "natural order or Comparator",
        ],
            next_steps="Learn Streams more next.",
        ),
        _lesson(
            lesson_id="java-l14-06",
            theory=(
                "Streams: map, flatMap, reduce. list.stream().map(String::length).collect(Collectors.toList()).",
            ),
            analogy=(
                "Streams transform collections functionally.",
            ),
            sections=[
            {
                "heading": "Streams map/filter/reduce",
                "body": (
                    "List<String> words = Arrays.asList(\"hi\", \"hello\");\nList<Integer> lens = words.stream().map(String::length).collect(Collectors.toList());",
                ),
            },
        ],
        code_example=_code(
            """
import java.util.*;
import java.util.stream.Collectors;
List<String> words = Arrays.asList("hi", "hello");
List<Integer> lens = words.stream().map(String::length).collect(Collectors.toList());
System.out.println(lens);
""",
        ),
        common_mistakes=[
            {"mistake": 
"Forgetting Collectors import", "fix": 
"Import java.util.stream.Collectors."},
        ],
        exercise={
            "description": "words stream map length collect toList print.",
            "starter_code": (
                """
import java.util.*;
import java.util.stream.Collectors;
List<String> words = Arrays.asList("hi", "hello");
// TODO List<Integer> lens = words.stream().map(String::length).collect(Collectors.toList());
// TODO System.out.println(lens);
""",
            ),
            "hints": "List<Integer> lens = words.stream().map(String::length).collect(Collectors.toList());\nSystem.out.println(lens);",
            "expected_output": "[2, 5]",
        },
        quiz={
            "question": "map does?",
            "options": [
                "transforms each element",
                "filters",
                "sorts",
                "nothing",
            ],
            "correct": 0,
            "explanation": "map() transforms each element to another value.",
        },
        key_takeaways=[
            "map/flatMap/reduce",
            "Collectors.toList()",
            "functional style",
        ],
            next_steps="Learn Optional more next.",
        ),
        _lesson(
            lesson_id="java-l14-07",
            theory=(
                "Optional: map, flatMap, orElseThrow. Optional<String> o = Optional.of(\"text\");\nint len = o.map(String::length).orElse(0);",
            ),
            analogy=(
                "Optional is like a safe container for possibly-absent values.",
            ),
            sections=[
            {
                "heading": "Optional map/flatMap",
                "body": (
                    "Optional<String> o = Optional.of(\"text\");\nSystem.out.println(o.map(String::length).orElse(0));",
                ),
            },
        ],
        code_example=_code(
            """
import java.util.Optional;
Optional<String> o = Optional.of("text");
System.out.println(o.map(String::length).orElse(0));
""",
        ),
        common_mistakes=[
            {"mistake": 
"orElseThrow when no default", "fix": 
"Use orElseThrow() to throw if absent."},
        ],
        exercise={
            "description": "Optional.of(text), map length, orElse 0, print.",
            "starter_code": (
                """
import java.util.Optional;
Optional<String> o = Optional.of("text");
// TODO System.out.println(o.map(String::length).orElse(0));
""",
            ),
            "hints": "System.out.println(o.map(String::length).orElse(0));",
            "expected_output": "4",
        },
        quiz={
            "question": "orElse does?",
            "options": [
                "returns default if absent",
                "throws always",
                "returns null",
                "nothing",
            ],
            "correct": 0,
            "explanation": "orElse(default) returns default if Optional is empty.",
        },
        key_takeaways=[
            "Optional map/flatMap/orElse",
            "safe null handling",
            "java.util.Optional",
        ],
            next_steps="Learn serialization next.",
        ),
        _lesson(
            lesson_id="java-l14-08",
            theory=(
                "Serialization: implements Serializable. ObjectOutputStream.writeObject(obj), ObjectInputStream.readObject().",
            ),
            analogy=(
                "Serialization is like saving an object's state to bytes.",
            ),
            sections=[
            {
                "heading": "Serialization",
                "body": (
                    "class Person implements Serializable { String name; }\nObjectOutputStream out = new ObjectOutputStream(Files.newOutputStream(path));\nout.writeObject(person);",
                ),
            },
        ],
        code_example=_code(
            """
import java.io.*;
class Person implements Serializable { String name = "Ada"; }
ObjectOutputStream out = new ObjectOutputStream(new FileOutputStream("person.dat"));
out.writeObject(new Person());
out.close();
""",
        ),
        common_mistakes=[
            {"mistake": 
"Not implementing Serializable", "fix": 
"Class must implement Serializable to be serialized."},
        ],
        exercise={
            "description": "Person implements Serializable, writeObject, close.",
            "starter_code": (
                """
import java.io.*;
class Person implements Serializable { String name = "Ada"; }
// TODO ObjectOutputStream out = new ObjectOutputStream(new FileOutputStream("person.dat"));
// TODO out.writeObject(new Person());
// TODO out.close();
""",
            ),
            "hints": "ObjectOutputStream out = new ObjectOutputStream(new FileOutputStream(\"person.dat\"));\nout.writeObject(new Person());\nout.close();",
            "expected_output": "(writes person)",
        },
        quiz={
            "question": "Serializable is?",
            "options": [
                "marker interface",
                "class",
                "method",
                "nothing",
            ],
            "correct": 0,
            "explanation": "Serializable is a marker interface (no methods).",
        },
        key_takeaways=[
            "implements Serializable",
            "ObjectOutputStream/ObjectInputStream",
            "save object state",
        ],
            next_steps="Learn BufferedReader next.",
        ),
        _lesson(
            lesson_id="java-l14-09",
            theory=(
                "BufferedReader from java.io: readLine() reads text line by line efficiently. BufferedWriter for writing.",
            ),
            analogy=(
                "BufferedReader is like a buffered text reader.",
            ),
            sections=[
            {
                "heading": "BufferedReader",
                "body": (
                    "BufferedReader br = new BufferedReader(new FileReader(\"file.txt\"));\nString line = br.readLine();",
                ),
            },
        ],
        code_example=_code(
            """
import java.io.*;
BufferedReader br = new BufferedReader(new FileReader("file.txt"));
String line = br.readLine();
br.close();
""",
        ),
        common_mistakes=[
            {"mistake": 
"Not closing reader", "fix": 
"Use try-with-resources or close()."},
        ],
        exercise={
            "description": "BufferedReader readLine print.",
            "starter_code": (
                """
import java.io.*;
// TODO BufferedReader br = new BufferedReader(new FileReader("file.txt"));
// TODO String line = br.readLine();
// TODO br.close();
""",
            ),
            "hints": "String line = br.readLine();\nbr.close();",
            "expected_output": "(reads line)",
        },
        quiz={
            "question": "BufferedReader reads?",
            "options": [
                "line by line",
                "byte by byte",
                "whole file",
                "nothing",
            ],
            "correct": 0,
            "explanation": "readLine() reads one line of text.",
        },
        key_takeaways=[
            "BufferedReader/BufferedWriter",
            "readLine()/write()",
            "close or try-with-resources",
        ],
            next_steps="Learn try-with-resources next.",
        ),
        _lesson(
            lesson_id="java-l14-10",
            theory=(
                "try-with-resources: try (Resource r = ...) { } auto-closes r. Resource must implement AutoCloseable.",
            ),
            analogy=(
                "try-with-resources is like auto-cleanup for resources.",
            ),
            sections=[
            {
                "heading": "try-with-resources",
                "body": (
                    "try (BufferedReader br = new BufferedReader(new FileReader(\"f.txt\"))) {\n    String line = br.readLine();\n}",
                ),
            },
        ],
        code_example=_code(
            """
try (BufferedReader br = new BufferedReader(new FileReader("f.txt"))) {
    String line = br.readLine();
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Resource not AutoCloseable", "fix": 
"Only AutoCloseable resources work in try-with-resources."},
        ],
        exercise={
            "description": "try(BufferedReader br=...) readLine.",
            "starter_code": (
                """
try (BufferedReader br = new BufferedReader(new FileReader("f.txt"))) {
    // TODO String line = br.readLine();
}
""",
            ),
            "hints": "String line = br.readLine();",
            "expected_output": "(auto-closes)",
        },
        quiz={
            "question": "try-with-resources requires?",
            "options": [
                "AutoCloseable resource",
                "any object",
                "static only",
                "nothing",
            ],
            "correct": 0,
            "explanation": "Resource must implement AutoCloseable.",
        },
        key_takeaways=[
            "try (Resource r = ...)",
            "auto-closes",
            "AutoCloseable",
        ],
            next_steps="Learn date/time next.",
        ),
        _lesson(
            lesson_id="java-l15-06",
            theory=(
                "java.time: LocalDate, LocalTime, LocalDateTime, Instant, Duration, Period. DateTimeFormatter for formatting.",
            ),
            analogy=(
                "java.time is the modern date-time API.",
            ),
            sections=[
            {
                "heading": "java.time",
                "body": (
                    "LocalDateTime now = LocalDateTime.now();\nSystem.out.println(now);",
                ),
            },
        ],
        code_example=_code(
            """
import java.time.LocalDateTime;
LocalDateTime now = LocalDateTime.now();
System.out.println(now);
""",
        ),
        common_mistakes=[
            {"mistake": 
"Using java.util.Date", "fix": 
"Prefer java.time (ISO-8601 based)."},
        ],
        exercise={
            "description": "LocalDateTime now, print now.",
            "starter_code": (
                """
import java.time.LocalDateTime;
// TODO LocalDateTime now = LocalDateTime.now();
// TODO System.out.println(now);
""",
            ),
            "hints": "System.out.println(now);",
            "expected_output": "(current datetime)",
        },
        quiz={
            "question": "java.time is?",
            "options": [
                "modern date-time API",
                "old Date only",
                "Calendar only",
                "nothing",
            ],
            "correct": 0,
            "explanation": "java.time (JSR-310) is the modern date-time API.",
        },
        key_takeaways=[
            "LocalDate/LocalTime/LocalDateTime",
            "DateTimeFormatter",
            "ISO-8601 based",
        ],
            next_steps="Learn method references next.",
        ),
        _lesson(
            lesson_id="java-l15-07",
            theory=(
                "Method reference: ClassName::methodName or instance::method. Shorter than lambda when calling existing method.",
            ),
            analogy=(
                "Method reference is like referring to an existing method by name.",
            ),
            sections=[
            {
                "heading": "Method reference",
                "body": (
                    "list.forEach(System.out::println);",
                ),
            },
        ],
        code_example=_code(
            """
import java.util.*;
List<String> list = Arrays.asList("a", "b");
list.forEach(System.out::println);
""",
        ),
        common_mistakes=[
            {"mistake": 
"Wrong method signature", "fix": 
"Method reference must match functional interface signature."},
        ],
        exercise={
            "description": "list.forEach(System.out::println).",
            "starter_code": (
                """
import java.util.*;
List<String> list = Arrays.asList("a", "b");
// TODO list.forEach(System.out::println);
""",
            ),
            "hints": "list.forEach(System.out::println);",
            "expected_output": "a\nb",
        },
        quiz={
            "question": "Method reference is?",
            "options": [
                "ClassName::method",
                "new method",
                "variable",
                "nothing",
            ],
            "correct": 0,
            "explanation": "ClassName::methodName refers to an existing method.",
        },
        key_takeaways=[
            "ClassName::method or instance::method",
            "shorter than lambda",
            "match signature",
        ],
            next_steps="Learn CompletableFuture next.",
        ),
        _lesson(
            lesson_id="java-l15-08",
            theory=(
                "CompletableFuture: async computation. CompletableFuture.supplyAsync(() -> value).thenApply(...).",
            ),
            analogy=(
                "CompletableFuture is like a promise of future result.",
            ),
            sections=[
            {
                "heading": "CompletableFuture",
                "body": (
                    "CompletableFuture<Integer> f = CompletableFuture.supplyAsync(() -> 42);\nSystem.out.println(f.join());",
                ),
            },
        ],
        code_example=_code(
            """
import java.util.concurrent.CompletableFuture;
CompletableFuture<Integer> f = CompletableFuture.supplyAsync(() -> 42);
System.out.println(f.join());
""",
        ),
        common_mistakes=[
            {"mistake": 
"Not joining/getting result", "fix": 
"Use join() or get() to retrieve result."},
        ],
        exercise={
            "description": "CompletableFuture.supplyAsync(42), join print.",
            "starter_code": (
                """
import java.util.concurrent.CompletableFuture;
// TODO CompletableFuture<Integer> f = CompletableFuture.supplyAsync(() -> 42);
// TODO System.out.println(f.join());
""",
            ),
            "hints": "System.out.println(f.join());",
            "expected_output": "42",
        },
        quiz={
            "question": "CompletableFuture.join does?",
            "options": [
                "waits and returns result",
                "starts thread",
                "cancels",
                "nothing",
            ],
            "correct": 0,
            "explanation": "join() waits for completion and returns the result.",
        },
        key_takeaways=[
            "supplyAsync/thenApply",
            "join()/get() result",
            "async computation",
        ],
            next_steps="Learn modules next.",
        ),
        _lesson(
            lesson_id="java-l15-09",
            theory=(
                "Java modules (JPMS): module-info.java with requires, exports. java --module-path mods --module com.example.Main.",
            ),
            analogy=(
                "Modules are like packages with explicit dependencies.",
            ),
            sections=[
            {
                "heading": "Java modules",
                "body": (
                    "module com.example {\n    requires java.base;\n    exports com.example.mypkg;\n}",
                ),
            },
        ],
        code_example=_code(
            """
module com.example {
    requires java.base;
    exports com.example.mypkg;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Missing requires", "fix": 
"Declare all module dependencies with requires."},
        ],
        exercise={
            "description": "module-info.java requires java.base exports pkg.",
            "starter_code": (
                """
module com.example {
    // TODO requires java.base;
    // TODO exports com.example.mypkg;
}
""",
            ),
            "hints": "requires java.base;\nexports com.example.mypkg;",
            "expected_output": "(module defined)",
        },
        quiz={
            "question": "module-info.java uses?",
            "options": [
                "requires/exports",
                "import/package",
                "class/interface",
                "nothing",
            ],
            "correct": 0,
            "explanation": "module-info.java declares requires and exports.",
        },
        key_takeaways=[
            "requires/exports",
            "JPMS module system",
            "explicit dependencies",
        ],
            next_steps="Learn var next.",
        ),
        _lesson(
            lesson_id="java-l15-10",
            theory=(
                "var (Java 10+): local variable type inference. var list = new ArrayList<>();. Type inferred from initializer.",
            ),
            analogy=(
                "var is like type inference \u2014 compiler figures out the type.",
            ),
            sections=[
            {
                "heading": "var",
                "body": (
                    "var list = new ArrayList<String>();\nlist.add(\"A\");",
                ),
            },
        ],
        code_example=_code(
            """
import java.util.*;
var list = new ArrayList<String>();
list.add("A");
System.out.println(list.size());
""",
        ),
        common_mistakes=[
            {"mistake": 
"Using var without initializer", "fix": 
"var requires an initializer to infer type."},
        ],
        exercise={
            "description": "var list = new ArrayList<>(), add A, print size.",
            "starter_code": (
                """
import java.util.*;
// TODO var list = new ArrayList<String>();
// TODO list.add("A");
// TODO System.out.println(list.size());
""",
            ),
            "hints": "list.add(\"A\");\nSystem.out.println(list.size());",
            "expected_output": "1",
        },
        quiz={
            "question": "var requires?",
            "options": [
                "initializer",
                "type name",
                "semicolon only",
                "nothing",
            ],
            "correct": 0,
            "explanation": "var infers type from the initializer (must have one).",
        },
        key_takeaways=[
            "local variable type inference",
            "initializer required",
            "Java 10+",
        ],
            next_steps="Learn records next.",
        ),
        _lesson(
            lesson_id="java-l15-11",
            theory=(
                "records (Java 14+): record Point(int x, int y) {}. Immutable data carrier. Auto-generates constructor, getters, equals, hashCode, toString.",
            ),
            analogy=(
                "records are like immutable data tuples with names.",
            ),
            sections=[
            {
                "heading": "records",
                "body": (
                    "record Point(int x, int y) {}\nPoint p = new Point(1, 2);\nSystem.out.println(p.x());",
                ),
            },
        ],
        code_example=_code(
            """
record Point(int x, int y) {}
Point p = new Point(1, 2);
System.out.println(p.x());
""",
        ),
        common_mistakes=[
            {"mistake": 
"Making record mutable", "fix": 
"Records are immutable \u2014 no setters."},
        ],
        exercise={
            "description": "record Point(int x, int y), p=new Point(1,2), print p.x().",
            "starter_code": (
                """
record Point(int x, int y) {}
// TODO Point p = new Point(1, 2);
// TODO System.out.println(p.x());
""",
            ),
            "hints": "Point p = new Point(1, 2);\nSystem.out.println(p.x());",
            "expected_output": "1",
        },
        quiz={
            "question": "records are?",
            "options": [
                "immutable data carriers",
                "mutable classes",
                "interfaces",
                "nothing",
            ],
            "correct": 0,
            "explanation": "records are immutable and auto-generate boilerplate.",
        },
        key_takeaways=[
            "record Point(int x, int y)",
            "auto constructor/getters/equals",
            "Java 14+",
        ],
            next_steps="Learn sealed classes next.",
        ),
        _lesson(
            lesson_id="java-l15-12",
            theory=(
                "sealed classes/interfaces (Java 17+): restrict which classes can extend/implement. sealed class Shape permits Circle, Square.",
            ),
            analogy=(
                "sealed is like a controlled inheritance \u2014 only allowed subclasses.",
            ),
            sections=[
            {
                "heading": "sealed classes",
                "body": (
                    "sealed interface Shape permits Circle, Square {}\nrecord Circle(double r) implements Shape {}\nrecord Square(double s) implements Shape {}",
                ),
            },
        ],
        code_example=_code(
            """
sealed interface Shape permits Circle, Square {}
record Circle(double r) implements Shape {}
record Square(double s) implements Shape {}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Extending sealed without permission", "fix": 
"Only permitted subclasses can extend."},
        ],
        exercise={
            "description": "sealed interface Shape permits Circle Square, records implement.",
            "starter_code": (
                """
sealed interface Shape permits Circle, Square {}
// TODO record Circle(double r) implements Shape {}
// TODO record Square(double s) implements Shape {};
""",
            ),
            "hints": "record Circle(double r) implements Shape {}\nrecord Square(double s) implements Shape {};",
            "expected_output": "(sealed hierarchy)",
        },
        quiz={
            "question": "sealed restricts?",
            "options": [
                "which classes can extend",
                "method visibility",
                "field types",
                "nothing",
            ],
            "correct": 0,
            "explanation": "sealed restricts which classes/interfaces may extend it.",
        },
        key_takeaways=[
            "sealed class/interface",
            "permits clause",
            "Java 17+",
        ],
            next_steps="Learn text blocks next.",
        ),
        _lesson(
            lesson_id="java-l15-13",
            theory=(
                "Text blocks (Java 15+): \"\"\" ... \"\"\" multi-line strings. No escape quotes inside.",
            ),
            analogy=(
                "Text blocks are like multi-line string literals.",
            ),
            sections=[
            {
                "heading": "Text blocks",
                "body": (
                    "String html = \"\"\"\n    <html>\n        <body>Hello</body>\n    </html>\n\"\"\";",
                ),
            },
        ],
        code_example=_code(
            """
String html = \""\""\"
    <html>
        <body>Hello</body>
    </html>
\""\""\";
System.out.println(html);
""",
        ),
        common_mistakes=[
            {"mistake": 
"Forgetting closing \"\"\"", "fix": 
"Close text block with \"\"\"."},
        ],
        exercise={
            "description": "String html = \"\"\"...\"\"\"; print html.",
            "starter_code": (
                """
// TODO String html = \""\""\"
    <html>
        <body>Hello</body>
    </html>
\""\""\";
// TODO System.out.println(html);
""",
            ),
            "hints": "System.out.println(html);",
            "expected_output": "(multi-line html)",
        },
        quiz={
            "question": "Text blocks use?",
            "options": [
                "\"\"\" delimiters",
                "single quotes",
                "concat only",
                "nothing",
            ],
            "correct": 0,
            "explanation": "Text blocks use \"\"\" ... \"\"\" delimiters.",
        },
        key_takeaways=[
            "\"\"\" multi-line strings",
            "Java 15+",
            "no quote escaping",
        ],
            next_steps="Java advanced complete.",
        ),
        _lesson(
            lesson_id="java-l16-01",
            theory=(
                "NIO Channels: FileChannel, ByteBuffer. read/write bytes directly. channel.read(buffer), channel.write(buffer).",
            ),
            analogy=(
                "Channels are like pipes for bulk data transfer.",
            ),
            sections=[
            {
                "heading": "NIO Channels",
                "body": (
                    "FileChannel channel = FileChannel.open(path);\nByteBuffer buf = ByteBuffer.allocate(1024);\nchannel.read(buf);",
                ),
            },
        ],
        code_example=_code(
            """
import java.nio.file.*;
import java.nio.ByteBuffer;
import java.nio.channels.FileChannel;
FileChannel channel = FileChannel.open(java.nio.file.Paths.get("f.dat"));
ByteBuffer buf = ByteBuffer.allocate(1024);
channel.read(buf);
""",
        ),
        common_mistakes=[
            {"mistake": 
"Buffer overflow/underflow", "fix": 
"Check buffer limits before read/write."},
        ],
        exercise={
            "description": "FileChannel open, ByteBuffer allocate, channel.read(buf).",
            "starter_code": (
                """
import java.nio.file.*;
import java.nio.ByteBuffer;
import java.nio.channels.FileChannel;
// TODO FileChannel channel = FileChannel.open(path);
// TODO ByteBuffer buf = ByteBuffer.allocate(1024);
// TODO channel.read(buf);
""",
            ),
            "hints": "channel.read(buf);",
            "expected_output": "(reads into buffer)",
        },
        quiz={
            "question": "NIO Channel transfers?",
            "options": [
                "bulk bytes",
                "single chars",
                "objects only",
                "nothing",
            ],
            "correct": 0,
            "explanation": "Channels transfer bulk byte data efficiently.",
        },
        key_takeaways=[
            "FileChannel/ByteBuffer",
            "channel.read/write",
            "bulk data transfer",
        ],
            next_steps="Learn PathMatcher next.",
        ),
        _lesson(
            lesson_id="java-l16-02",
            theory=(
                "PathMatcher: matches file paths against glob patterns. FileSystem.getPathMatcher(\"glob:**.java\").",
            ),
            analogy=(
                "PathMatcher is like a glob filter for file paths.",
            ),
            sections=[
            {
                "heading": "PathMatcher",
                "body": (
                    "PathMatcher matcher = FileSystems.getDefault().getPathMatcher(\"glob:**.java\");\nmatcher.matches(path);",
                ),
            },
        ],
        code_example=_code(
            """
import java.nio.file.*;
PathMatcher matcher = FileSystems.getDefault().getPathMatcher("glob:**.java");
matcher.matches(java.nio.file.Paths.get("Test.java"));
""",
        ),
        common_mistakes=[
            {"mistake": 
"Wrong glob syntax", "fix": 
"Use correct glob pattern syntax."},
        ],
        exercise={
            "description": "PathMatcher glob **.java, matches path.",
            "starter_code": (
                """
import java.nio.file.*;
// TODO PathMatcher matcher = FileSystems.getDefault().getPathMatcher("glob:**.java");
// TODO matcher.matches(path);
""",
            ),
            "hints": "matcher.matches(path);",
            "expected_output": "(matches)",
        },
        quiz={
            "question": "PathMatcher uses?",
            "options": [
                "glob patterns",
                "regex only",
                "exact match",
                "nothing",
            ],
            "correct": 0,
            "explanation": "PathMatcher supports glob and regex patterns.",
        },
        key_takeaways=[
            "glob/regex patterns",
            "FileSystems.getDefault().getPathMatcher",
            "matches(path)",
        ],
            next_steps="Learn WatchService next.",
        ),
        _lesson(
            lesson_id="java-l16-03",
            theory=(
                "WatchService: watches directories for file changes (create, modify, delete). WatchKey key = watcher.take();",
            ),
            analogy=(
                "WatchService is like a file system alarm.",
            ),
            sections=[
            {
                "heading": "WatchService",
                "body": (
                    "WatchService watcher = FileSystems.getDefault().newWatchService();\npath.register(watcher, StandardWatchEventKinds.ENTRY_CREATE);",
                ),
            },
        ],
        code_example=_code(
            """
import java.nio.file.*;
import java.nio.file.StandardWatchEventKinds.*;
WatchService watcher = FileSystems.getDefault().newWatchService();
path.register(watcher, ENTRY_CREATE);
""",
        ),
        common_mistakes=[
            {"mistake": 
"Not processing events", "fix": 
"Poll watcher.take() and process events."},
        ],
        exercise={
            "description": "WatchService newWatchService, path.register ENTRY_CREATE.",
            "starter_code": (
                """
import java.nio.file.*;
import java.nio.file.StandardWatchEventKinds.*;
// TODO WatchService watcher = FileSystems.getDefault().newWatchService();
// TODO path.register(watcher, ENTRY_CREATE);
""",
            ),
            "hints": "path.register(watcher, ENTRY_CREATE);",
            "expected_output": "(watcher registered)",
        },
        quiz={
            "question": "WatchService watches?",
            "options": [
                "directory changes",
                "network",
                "memory",
                "nothing",
            ],
            "correct": 0,
            "explanation": "WatchService watches directories for file changes.",
        },
        key_takeaways=[
            "WatchService/newWatchService",
            "path.register(event kinds)",
            "watchKey.take()",
        ],
            next_steps="Learn JDBC next.",
        ),
        _lesson(
            lesson_id="java-l16-04",
            theory=(
                "JDBC: java.sql.Connection, Statement, ResultSet. Connection conn = DriverManager.getConnection(url);",
            ),
            analogy=(
                "JDBC is like a bridge to relational databases.",
            ),
            sections=[
            {
                "heading": "JDBC",
                "body": (
                    "Connection conn = DriverManager.getConnection(\"jdbc:hsqldb:mem:test\");\nStatement st = conn.createStatement();\nResultSet rs = st.executeQuery(\"SELECT 1\");",
                ),
            },
        ],
        code_example=_code(
            """
import java.sql.*;
Connection conn = DriverManager.getConnection("jdbc:hsqldb:mem:test");
Statement st = conn.createStatement();
ResultSet rs = st.executeQuery("SELECT 1");
""",
        ),
        common_mistakes=[
            {"mistake": 
"Not closing resources", "fix": 
"Close Connection/Statement/ResultSet or try-with-resources."},
        ],
        exercise={
            "description": "DriverManager.getConnection, createStatement, executeQuery.",
            "starter_code": (
                """
import java.sql.*;
// TODO Connection conn = DriverManager.getConnection("jdbc:hsqldb:mem:test");
// TODO Statement st = conn.createStatement();
// TODO ResultSet rs = st.executeQuery("SELECT 1");
""",
            ),
            "hints": "Statement st = conn.createStatement();\nResultSet rs = st.executeQuery(\"SELECT 1\");",
            "expected_output": "(executes query)",
        },
        quiz={
            "question": "JDBC executeQuery returns?",
            "options": [
                "ResultSet",
                "int",
                "boolean",
                "nothing",
            ],
            "correct": 0,
            "explanation": "executeQuery() returns a ResultSet for SELECT queries.",
        },
        key_takeaways=[
            "DriverManager.getConnection",
            "Statement/ResultSet",
            "close resources",
        ],
            next_steps="Learn PreparedStatement next.",
        ),
        _lesson(
            lesson_id="java-l16-05",
            theory=(
                "PreparedStatement: precompiled SQL with ? placeholders. ps.setString(1, value); ps.executeQuery(). Prevents SQL injection.",
            ),
            analogy=(
                "PreparedStatement is like a parameterized query template.",
            ),
            sections=[
            {
                "heading": "PreparedStatement",
                "body": (
                    "PreparedStatement ps = conn.prepareStatement(\"SELECT * FROM users WHERE name = ?\");\nps.setString(1, name);\nResultSet rs = ps.executeQuery();",
                ),
            },
        ],
        code_example=_code(
            """
import java.sql.*;
PreparedStatement ps = conn.prepareStatement("SELECT * FROM users WHERE name = ?");
ps.setString(1, name);
ResultSet rs = ps.executeQuery();
""",
        ),
        common_mistakes=[
            {"mistake": 
"String concatenation in SQL", "fix": 
"Use ? placeholders to prevent injection."},
        ],
        exercise={
            "description": "prepareStatement(?), setString(1,name), executeQuery.",
            "starter_code": (
                """
import java.sql.*;
// TODO PreparedStatement ps = conn.prepareStatement("SELECT * FROM users WHERE name = ?");
// TODO ps.setString(1, name);
// TODO ResultSet rs = ps.executeQuery();
""",
            ),
            "hints": "ps.setString(1, name);\nResultSet rs = ps.executeQuery();",
            "expected_output": "(prepared query)",
        },
        quiz={
            "question": "? in PreparedStatement is?",
            "options": [
                "parameter placeholder",
                "wildcard",
                "comment",
                "nothing",
            ],
            "correct": 0,
            "explanation": "? is a parameter placeholder set via setXxx methods.",
        },
        key_takeaways=[
            "parameterized queries",
            "prevents SQL injection",
            "setXxx(index, value)",
        ],
            next_steps="Learn CallableStatement next.",
        ),
        _lesson(
            lesson_id="java-l16-06",
            theory=(
                "CallableStatement: calls stored procedures. cs = conn.prepareCall(\"{call proc(?, ?)}\"); cs.registerOutParameter(2, Types.INTEGER);",
            ),
            analogy=(
                "CallableStatement is like calling a stored procedure.",
            ),
            sections=[
            {
                "heading": "CallableStatement",
                "body": (
                    "CallableStatement cs = conn.prepareCall(\"{call myproc(?, ?)}\");\ncs.setInt(1, 5);\ncs.registerOutParameter(2, Types.INTEGER);\ncs.execute();",
                ),
            },
        ],
        code_example=_code(
            """
import java.sql.*;
CallableStatement cs = conn.prepareCall("{call myproc(?, ?)}");
cs.setInt(1, 5);
cs.registerOutParameter(2, Types.INTEGER);
cs.execute();
""",
        ),
        common_mistakes=[
            {"mistake": 
"Forgetting registerOutParameter", "fix": 
"Register OUT parameters before execute()."},
        ],
        exercise={
            "description": "prepareCall({call proc(?,?)}), setInt(1,5), registerOutParameter(2,Types.INTEGER), execute.",
            "starter_code": (
                """
import java.sql.*;
// TODO CallableStatement cs = conn.prepareCall("{call myproc(?, ?)}");
// TODO cs.setInt(1, 5);
// TODO cs.registerOutParameter(2, Types.INTEGER);
// TODO cs.execute();
""",
            ),
            "hints": "cs.setInt(1, 5);\ncs.registerOutParameter(2, Types.INTEGER);\ncs.execute();",
            "expected_output": "(calls procedure)",
        },
        quiz={
            "question": "CallableStatement calls?",
            "options": [
                "stored procedures",
                "select queries",
                "ddl only",
                "nothing",
            ],
            "correct": 0,
            "explanation": "CallableStatement calls stored procedures.",
        },
        key_takeaways=[
            "prepareCall({call proc})",
            "registerOutParameter",
            "execute()",
        ],
            next_steps="Learn annotations custom next.",
        ),
        _lesson(
            lesson_id="java-l16-07",
            theory=(
                "Custom annotation: @interface MyAnno { String value() default \"\"; }. RetentionPolicy.RUNTIME for runtime access.",
            ),
            analogy=(
                "Custom annotations are like metadata tags you define.",
            ),
            sections=[
            {
                "heading": "Custom annotation",
                "body": (
                    "@interface MyAnno { String value() default \"\"; }\n@MyAnno(value = \"test\")\nclass MyClass {}",
                ),
            },
        ],
        code_example=_code(
            """
@interface MyAnno { String value() default ""; }
@MyAnno(value = "test")
class MyClass {}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Wrong retention", "fix": 
"Use @Retention(RetentionPolicy.RUNTIME) for runtime access."},
        ],
        exercise={
            "description": "@interface MyAnno, @MyAnno(value=test), class MyClass.",
            "starter_code": (
                """
@interface MyAnno { String value() default ""; }
// TODO @MyAnno(value = "test")
// TODO class MyClass {}
""",
            ),
            "hints": "@MyAnno(value = \"test\")\nclass MyClass {}",
            "expected_output": "(annotation defined)",
        },
        quiz={
            "question": "Custom annotation uses?",
            "options": [
                "@interface",
                "class",
                "enum",
                "nothing",
            ],
            "correct": 0,
            "explanation": "Custom annotations use @interface keyword.",
        },
        key_takeaways=[
            "@interface annotation",
            "@Retention(RUNTIME) for runtime",
            "annotation elements",
        ],
            next_steps="Learn method references next.",
        ),
        _lesson(
            lesson_id="java-l16-08",
            theory=(
                "Method reference: instance::method or ClassName::staticMethod. list.forEach(System.out::println);",
            ),
            analogy=(
                "Method reference is like calling an existing method by reference.",
            ),
            sections=[
            {
                "heading": "Method reference",
                "body": (
                    "list.forEach(System.out::println);",
                ),
            },
        ],
        code_example=_code(
            """
import java.util.*;
List<String> list = Arrays.asList("a", "b");
list.forEach(System.out::println);
""",
        ),
        common_mistakes=[
            {"mistake": 
"Wrong signature", "fix": 
"Method ref must match functional interface."},
        ],
        exercise={
            "description": "list.forEach(System.out::println).",
            "starter_code": (
                """
import java.util.*;
List<String> list = Arrays.asList("a", "b");
// TODO list.forEach(System.out::println);
""",
            ),
            "hints": "list.forEach(System.out::println);",
            "expected_output": "a\nb",
        },
        quiz={
            "question": "Method reference is?",
            "options": [
                "ClassName::method",
                "new keyword",
                "loop",
                "nothing",
            ],
            "correct": 0,
            "explanation": "ClassName::methodName refers to existing method.",
        },
        key_takeaways=[
            "ClassName::method/instance::method",
            "shorter than lambda",
            "match signature",
        ],
            next_steps="Learn type inference next.",
        ),
        _lesson(
            lesson_id="java-l16-09",
            theory=(
                "Local variable type inference (var): var list = new ArrayList<>(); (Java 10+).",
            ),
            analogy=(
                "var is like type inference for locals.",
            ),
            sections=[
            {
                "heading": "var",
                "body": (
                    "var list = new ArrayList<String>();\nlist.add(\"A\");",
                ),
            },
        ],
        code_example=_code(
            """
import java.util.*;
var list = new ArrayList<String>();
list.add("A");
System.out.println(list.size());
""",
        ),
        common_mistakes=[
            {"mistake": 
"var without initializer", "fix": 
"var needs initializer to infer type."},
        ],
        exercise={
            "description": "var list = new ArrayList<>(), add A, print size.",
            "starter_code": (
                """
import java.util.*;
// TODO var list = new ArrayList<String>();
// TODO list.add("A");
// TODO System.out.println(list.size());
""",
            ),
            "hints": "list.add(\"A\");\nSystem.out.println(list.size());",
            "expected_output": "1",
        },
        quiz={
            "question": "var requires?",
            "options": [
                "initializer",
                "explicit type",
                "final only",
                "nothing",
            ],
            "correct": 0,
            "explanation": "var infers type from initializer.",
        },
        key_takeaways=[
            "local variable type inference",
            "initializer required",
            "Java 10+",
        ],
            next_steps="Learn records next.",
        ),
        _lesson(
            lesson_id="java-l16-10",
            theory=(
                "records (Java 14+): record Point(int x, int y) {}. Immutable data carrier. Auto-generates constructor, accessors, equals, hashCode, toString.",
            ),
            analogy=(
                "records are like immutable named tuples.",
            ),
            sections=[
            {
                "heading": "records",
                "body": (
                    "record Point(int x, int y) {}\nPoint p = new Point(1, 2);\nSystem.out.println(p.x());",
                ),
            },
        ],
        code_example=_code(
            """
record Point(int x, int y) {}
Point p = new Point(1, 2);
System.out.println(p.x());
""",
        ),
        common_mistakes=[
            {"mistake": 
"Making record mutable", "fix": 
"Records are immutable \u2014 no setters."},
        ],
        exercise={
            "description": "record Point(int x, int y), p=new Point(1,2), print p.x().",
            "starter_code": (
                """
record Point(int x, int y) {}
// TODO Point p = new Point(1, 2);
// TODO System.out.println(p.x());
""",
            ),
            "hints": "Point p = new Point(1, 2);\nSystem.out.println(p.x());",
            "expected_output": "1",
        },
        quiz={
            "question": "records are?",
            "options": [
                "immutable data carriers",
                "mutable classes",
                "interfaces",
                "nothing",
            ],
            "correct": 0,
            "explanation": "records are immutable data carriers.",
        },
        key_takeaways=[
            "record Point(int x, int y)",
            "auto-generated members",
            "Java 14+",
        ],
            next_steps="Learn sealed classes next.",
        ),
        _lesson(
            lesson_id="java-l16-11",
            theory=(
                "sealed classes/interfaces (Java 17+): sealed class Shape permits Circle, Square. Only permitted subclasses may extend.",
            ),
            analogy=(
                "sealed is like controlled inheritance.",
            ),
            sections=[
            {
                "heading": "sealed classes",
                "body": (
                    "sealed interface Shape permits Circle, Square {}\nrecord Circle(double r) implements Shape {}\nrecord Square(double s) implements Shape {}",
                ),
            },
        ],
        code_example=_code(
            """
sealed interface Shape permits Circle, Square {}
record Circle(double r) implements Shape {}
record Square(double s) implements Shape {};
""",
        ),
        common_mistakes=[
            {"mistake": 
"Extending without permission", "fix": 
"Only permitted subclasses may extend sealed."},
        ],
        exercise={
            "description": "sealed interface Shape permits Circle Square, records implement.",
            "starter_code": (
                """
sealed interface Shape permits Circle, Square {}
// TODO record Circle(double r) implements Shape {}
// TODO record Square(double s) implements Shape {};
""",
            ),
            "hints": "record Circle(double r) implements Shape {}\nrecord Square(double s) implements Shape {};",
            "expected_output": "(sealed hierarchy)",
        },
        quiz={
            "question": "sealed restricts?",
            "options": [
                "which classes can extend",
                "method visibility",
                "field types",
                "nothing",
            ],
            "correct": 0,
            "explanation": "sealed restricts which classes/interfaces may extend it.",
        },
        key_takeaways=[
            "sealed class/interface",
            "permits clause",
            "Java 17+",
        ],
            next_steps="Learn pattern matching next.",
        ),
        _lesson(
            lesson_id="java-l16-12",
            theory=(
                "Pattern matching for instanceof (Java 16+): if (obj instanceof String s) { ... } casts and binds in one step.",
            ),
            analogy=(
                "Pattern matching is like type-check-and-cast combined.",
            ),
            sections=[
            {
                "heading": "Pattern matching",
                "body": (
                    "if (obj instanceof String s) {\n    System.out.println(s.length());\n}",
                ),
            },
        ],
        code_example=_code(
            """
Object obj = "hello";
if (obj instanceof String s) {
    System.out.println(s.length());
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Using instanceof without variable", "fix": 
"Pattern variable binds the cast value."},
        ],
        exercise={
            "description": "Object obj=\"hello\", if obj instanceof String s, print s.length().",
            "starter_code": (
                """
Object obj = "hello";
// TODO if (obj instanceof String s) {
// TODO     System.out.println(s.length());
// TODO }
""",
            ),
            "hints": "System.out.println(s.length());",
            "expected_output": "5",
        },
        quiz={
            "question": "Pattern matching instanceof does?",
            "options": [
                "type-check and cast",
                "loop forever",
                "throw error",
                "nothing",
            ],
            "correct": 0,
            "explanation": "instanceof with pattern variable both checks and casts.",
        },
        key_takeaways=[
            "obj instanceof Type var",
            "combines check+cast",
            "Java 16+",
        ],
            next_steps="Learn switch expressions next.",
        ),
        _lesson(
            lesson_id="java-l16-13",
            theory=(
                "Switch expressions (Java 14+): int day = switch (d) { case MON -> 1, case TUE -> 2, ...; }; Arrow syntax, no fall-through.",
            ),
            analogy=(
                "Switch expressions are like concise switch with arrow rules.",
            ),
            sections=[
            {
                "heading": "Switch expressions",
                "body": (
                    "int day = switch (d) {\n    case MON -> 1;\n    case TUE -> 2;\n    default -> 0;\n};",
                ),
            },
        ],
        code_example=_code(
            """
int d = 1;
int day = switch (d) {
    case 1 -> 1;
    case 2 -> 2;
    default -> 0;
};
System.out.println(day);
""",
        ),
        common_mistakes=[
            {"mistake": 
"Using colon case with fall-through", "fix": 
"Switch expressions use arrow ->, no break needed."},
        ],
        exercise={
            "description": "switch(d) case 1->1 case 2->2 default->0, print.",
            "starter_code": (
                """
int d = 1;
// TODO int day = switch (d) {
// TODO     case 1 -> 1;
// TODO     case 2 -> 2;
// TODO     default -> 0;
};
// TODO System.out.println(day);
""",
            ),
            "hints": "int day = switch (d) {\n    case 1 -> 1;\n    case 2 -> 2;\n    default -> 0;\n};\nSystem.out.println(day);",
            "expected_output": "1",
        },
        quiz={
            "question": "Switch expressions use?",
            "options": [
                "arrow -> with yield/value",
                "colon with break",
                "if-else only",
                "nothing",
            ],
            "correct": 0,
            "explanation": "Switch expressions use arrow syntax and yield a value.",
        },
        key_takeaways=[
            "switch expressions arrow syntax",
            "no fall-through",
            "Java 14+",
        ],
            next_steps="Learn records complete.",
        ),
        _lesson(
            lesson_id="java-l16-14",
            theory=(
                "Records complete: auto-constructor, accessors (x(), y()), equals, hashCode, toString. Ideal for plain data carriers.",
            ),
            analogy=(
                "records are the modern choice for data-only classes.",
            ),
            sections=[
            {
                "heading": "records complete",
                "body": (
                    "record Point(int x, int y) {}\nPoint p = new Point(1, 2);\nSystem.out.println(p);  // Point[x=1, y=2]",
                ),
            },
        ],
        code_example=_code(
            """
record Point(int x, int y) {}
Point p = new Point(1, 2);
System.out.println(p);
""",
        ),
        common_mistakes=[
            {"mistake": 
"Adding mutable state", "fix": 
"Records should stay immutable."},
        ],
        exercise={
            "description": "record Point(int x, int y), p=new Point(1,2), print p.",
            "starter_code": (
                """
record Point(int x, int y) {}
// TODO Point p = new Point(1, 2);
// TODO System.out.println(p);
""",
            ),
            "hints": "System.out.println(p);",
            "expected_output": "Point[x=1, y=2]",
        },
        quiz={
            "question": "Records are ideal for?",
            "options": [
                "data carriers",
                "mutable state",
                "complex logic",
                "nothing",
            ],
            "correct": 0,
            "explanation": "Records are ideal for immutable data carriers.",
        },
        key_takeaways=[
            "immutable data carriers",
            "auto-generated members",
            "Java 14+",
        ],
            next_steps="Java advanced complete.",
        ),
        _lesson(
            lesson_id="java-l16-15",
            theory=(
                "Java recap: OOP, generics, streams, lambdas, exceptions, I/O, JDBC, modules, records, sealed, var.",
            ),
            analogy=(
                "Java is like a sturdy toolbox \u2014 robust, object-oriented, widely used.",
            ),
            sections=[
            {
                "heading": "Java recap",
                "body": (
                    "System.out.println(\"Java mastered\");",
                ),
            },
        ],
        code_example=_code(
            """
System.out.println("Java mastered");
""",
        ),
        common_mistakes=[
            {"mistake": 
"Trying to learn everything at once", "fix": 
"Build projects to solidify knowledge."},
        ],
        exercise={
            "description": "print Java mastered.",
            "starter_code": (
                """
# TODO System.out.println("Java mastered");
""",
            ),
            "hints": "System.out.println(\"Java mastered\");",
            "expected_output": "Java mastered",
        },
        quiz={
            "question": "Java is?",
            "options": [
                "object-oriented, robust",
                "only scripting",
                "only web",
                "untyped",
            ],
            "correct": 0,
            "explanation": "Java is a robust, object-oriented, statically-typed language.",
        },
        key_takeaways=[
            "object-oriented",
            "robust",
            "build projects",
        ],
            next_steps="Java complete.",
        ),
        _lesson(
            lesson_id="java-l17-01",
            theory=(
                "java.time.Duration and Period: Duration measures time-based (seconds), Period date-based (years, months, days).",
            ),
            analogy=(
                "Duration is like a stopwatch; Period is like a calendar.",
            ),
            sections=[
            {
                "heading": "Duration and Period",
                "body": (
                    "Duration d = Duration.between(start, end);\nPeriod p = Period.between(startDate, endDate);",
                ),
            },
        ],
        code_example=_code(
            """
import java.time.*;
Duration d = Duration.between(LocalTime.now(), LocalTime.now().plusHours(1));
System.out.println(d.toHours());
""",
        ),
        common_mistakes=[
            {"mistake": 
"Mixing Duration and Period", "fix": 
"Duration for time, Period for dates."},
        ],
        exercise={
            "description": "Duration.between, Period.between.",
            "starter_code": (
                """
import java.time.*;
// TODO Duration d = Duration.between(start, end);
// TODO Period p = Period.between(startDate, endDate);
""",
            ),
            "hints": "System.out.println(d.toHours());",
            "expected_output": "(duration computed)",
        },
        quiz={
            "question": "Duration measures?",
            "options": [
                "time-based seconds",
                "date-based days",
                "both",
                "nothing",
            ],
            "correct": 0,
            "explanation": "Duration measures time-based amounts (seconds/nanos).",
        },
        key_takeaways=[
            "Duration for time",
            "Period for dates",
            "java.time",
        ],
            next_steps="Learn synchronized collections next.",
        ),
        _lesson(
            lesson_id="java-l17-02",
            theory=(
                "Collections.synchronizedList, synchronizedMap, synchronizedSet wrap collections for thread safety.",
            ),
            analogy=(
                "Synchronized wrappers are like thread-safe wrappers around collections.",
            ),
            sections=[
            {
                "heading": "Synchronized collections",
                "body": (
                    "List<String> sync = Collections.synchronizedList(new ArrayList<>());",
                ),
            },
        ],
        code_example=_code(
            """
import java.util.*;
List<String> sync = Collections.synchronizedList(new ArrayList<>());
sync.add("A");
""",
        ),
        common_mistakes=[
            {"mistake": 
"Iterating without sync", "fix": 
"Synchronize on the wrapper when iterating."},
        ],
        exercise={
            "description": "Collections.synchronizedList(new ArrayList<>()), add A.",
            "starter_code": (
                """
import java.util.*;
// TODO List<String> sync = Collections.synchronizedList(new ArrayList<>());
// TODO sync.add("A");
""",
            ),
            "hints": "sync.add(\"A\");",
            "expected_output": "(synchronized list)",
        },
        quiz={
            "question": "SynchronizedList is?",
            "options": [
                "thread-safe wrapper",
                "regular list",
                "sorted list",
                "nothing",
            ],
            "correct": 0,
            "explanation": "synchronizedList wraps a list to make it thread-safe.",
        },
        key_takeaways=[
            "Collections.synchronizedX",
            "thread-safe wrappers",
            "iterate under sync",
        ],
            next_steps="Learn ExecutorService more next.",
        ),
        _lesson(
            lesson_id="java-l17-03",
            theory=(
                "ExecutorService: newFixedThreadPool(n), newCachedThreadPool(), newSingleThreadExecutor(). submit(Callable/Runnable).",
            ),
            analogy=(
                "ExecutorService is like a thread pool manager.",
            ),
            sections=[
            {
                "heading": "ExecutorService",
                "body": (
                    "ExecutorService es = Executors.newFixedThreadPool(4);\nFuture<?> f = es.submit(() -> System.out.println(\"task\"));",
                ),
            },
        ],
        code_example=_code(
            """
import java.util.concurrent.*;
ExecutorService es = Executors.newFixedThreadPool(4);
Future<?> f = es.submit(() -> System.out.println("task"));
""",
        ),
        common_mistakes=[
            {"mistake": 
"Not shutting down", "fix": 
"Call es.shutdown() to release threads."},
        ],
        exercise={
            "description": "ExecutorService newFixedThreadPool(4), submit task.",
            "starter_code": (
                """
import java.util.concurrent.*;
// TODO ExecutorService es = Executors.newFixedThreadPool(4);
// TODO Future<?> f = es.submit(() -> System.out.println("task"));
""",
            ),
            "hints": "Future<?> f = es.submit(() -> System.out.println(\"task\"));",
            "expected_output": "(task submitted)",
        },
        quiz={
            "question": "ExecutorService requires?",
            "options": [
                "shutdown()",
                "start()",
                "init()",
                "nothing",
            ],
            "correct": 0,
            "explanation": "shutdown() releases thread pool resources.",
        },
        key_takeaways=[
            "Executors.newFixedThreadPool/cached/single",
            "submit(task)",
            "shutdown()",
        ],
            next_steps="Learn atomic next.",
        ),
        _lesson(
            lesson_id="java-l17-04",
            theory=(
                "java.util.concurrent.atomic: AtomicInteger, AtomicReference. lock-free thread-safe operations.",
            ),
            analogy=(
                "Atomic classes are like lock-free thread-safe variables.",
            ),
            sections=[
            {
                "heading": "Atomic classes",
                "body": (
                    "AtomicInteger ai = new AtomicInteger(0);\nai.incrementAndGet();\nSystem.out.println(ai.get());",
                ),
            },
        ],
        code_example=_code(
            """
import java.util.concurrent.atomic.*;
AtomicInteger ai = new AtomicInteger(0);
ai.incrementAndGet();
System.out.println(ai.get());
""",
        ),
        common_mistakes=[
            {"mistake": 
"Assuming atomic compounds are safe", "fix": 
"Only single operations are atomic; compounds need care."},
        ],
        exercise={
            "description": "AtomicInteger ai=0, incrementAndGet, print get.",
            "starter_code": (
                """
import java.util.concurrent.atomic.*;
// TODO AtomicInteger ai = new AtomicInteger(0);
// TODO ai.incrementAndGet();
// TODO System.out.println(ai.get());
""",
            ),
            "hints": "ai.incrementAndGet();\nSystem.out.println(ai.get());",
            "expected_output": "1",
        },
        quiz={
            "question": "AtomicInteger provides?",
            "options": [
                "lock-free thread-safe int",
                "synchronized int",
                "volatile int",
                "nothing",
            ],
            "correct": 0,
            "explanation": "AtomicInteger provides lock-free thread-safe operations.",
        },
        key_takeaways=[
            "lock-free thread-safe",
            "incrementAndGet/get",
            "java.util.concurrent.atomic",
        ],
            next_steps="Learn CompletableFuture more next.",
        ),
        _lesson(
            lesson_id="java-l17-05",
            theory=(
                "CompletableFuture.thenApply, thenAccept, thenCombine for chaining async computations.",
            ),
            analogy=(
                "thenApply/thenAccept chain async stages.",
            ),
            sections=[
            {
                "heading": "CompletableFuture chaining",
                "body": (
                    "CompletableFuture.supplyAsync(() -> 42).thenApply(x -> x * 2).thenAccept(System.out::println);",
                ),
            },
        ],
        code_example=_code(
            """
import java.util.concurrent.CompletableFuture;
CompletableFuture.supplyAsync(() -> 42).thenApply(x -> x * 2).thenAccept(System.out::println);
""",
        ),
        common_mistakes=[
            {"mistake": 
"Blocking unnecessarily", "fix": 
"Chain with thenApply/thenAccept instead of join() when possible."},
        ],
        exercise={
            "description": "supplyAsync(42).thenApply(x->x*2).thenAccept(println).",
            "starter_code": (
                """
import java.util.concurrent.CompletableFuture;
// TODO CompletableFuture.supplyAsync(() -> 42).thenApply(x -> x * 2).thenAccept(System.out::println);
""",
            ),
            "hints": "CompletableFuture.supplyAsync(() -> 42).thenApply(x -> x * 2).thenAccept(System.out::println);",
            "expected_output": "8",
        },
        quiz={
            "question": "thenApply does?",
            "options": [
                "transforms result",
                "starts new thread",
                "cancels",
                "nothing",
            ],
            "correct": 0,
            "explanation": "thenApply transforms the result of a CompletableFuture.",
        },
        key_takeaways=[
            "thenApply/thenAccept/thenCombine",
            "chain async stages",
            "non-blocking",
        ],
            next_steps="Learn modules recap next.",
        ),
        _lesson(
            lesson_id="java-l17-06",
            theory=(
                "Java modules recap: module-info.java requires/exports. --module-path, --module for running.",
            ),
            analogy=(
                "Modules encapsulate code with explicit dependencies.",
            ),
            sections=[
            {
                "heading": "Modules recap",
                "body": (
                    "module com.app { requires java.base; exports com.app.api; }",
                ),
            },
        ],
        code_example=_code(
            """
module com.app {
    requires java.base;
    exports com.app.api;
}
""",
        ),
        common_mistakes=[
            {"mistake": 
"Missing requires for dependency", "fix": 
"Declare all deps with requires."},
        ],
        exercise={
            "description": "module com.app requires java.base exports com.app.api.",
            "starter_code": (
                """
module com.app {
    // TODO requires java.base;
    // TODO exports com.app.api;
}
""",
            ),
            "hints": "requires java.base;\nexports com.app.api;",
            "expected_output": "(module defined)",
        },
        quiz={
            "question": "module-info.java declares?",
            "options": [
                "requires/exports",
                "imports/packages",
                "classes",
                "nothing",
            ],
            "correct": 0,
            "explanation": "module-info.java declares module dependencies and exports.",
        },
        key_takeaways=[
            "requires/exports",
            "JPMS",
            "explicit module deps",
        ],
            next_steps="Learn var recap next.",
        ),
        _lesson(
            lesson_id="java-l17-07",
            theory=(
                "var recap: local variable type inference (Java 10+). Not for fields, only local variables.",
            ),
            analogy=(
                "var reduces verbosity while keeping static typing.",
            ),
            sections=[
            {
                "heading": "var recap",
                "body": (
                    "var list = new ArrayList<String>();\nvar map = new HashMap<String, Integer>();",
                ),
            },
        ],
        code_example=_code(
            """
import java.util.*;
var list = new ArrayList<String>();
var map = new HashMap<String, Integer>();
""",
        ),
        common_mistakes=[
            {"mistake": 
"var for fields/params", "fix": 
"var is local variables only."},
        ],
        exercise={
            "description": "var list, var map.",
            "starter_code": (
                """
import java.util.*;
// TODO var list = new ArrayList<String>();
// TODO var map = new HashMap<String, Integer>();
""",
            ),
            "hints": "var list = new ArrayList<String>();\nvar map = new HashMap<String, Integer>();",
            "expected_output": "(vars declared)",
        },
        quiz={
            "question": "var is for?",
            "options": [
                "local variables",
                "fields",
                "parameters",
                "return types",
            ],
            "correct": 0,
            "explanation": "var is for local variable type inference only.",
        },
        key_takeaways=[
            "local variables only",
            "initializer required",
            "Java 10+",
        ],
            next_steps="Learn records recap next.",
        ),
        _lesson(
            lesson_id="java-l17-08",
            theory=(
                "records recap: immutable data carriers, auto-generated constructor/accessors/equals/hashCode/toString.",
            ),
            analogy=(
                "records are the modern choice for data-only classes.",
            ),
            sections=[
            {
                "heading": "records recap",
                "body": (
                    "record User(String name, int age) {}\nUser u = new User(\"Ada\", 30);\nSystem.out.println(u.name());",
                ),
            },
        ],
        code_example=_code(
            """
record User(String name, int age) {}
User u = new User("Ada", 30);
System.out.println(u.name());
""",
        ),
        common_mistakes=[
            {"mistake": 
"Adding setters to record", "fix": 
"Records stay immutable."},
        ],
        exercise={
            "description": "record User(String name, int age), u=new User(\"Ada\",30), print u.name().",
            "starter_code": (
                """
record User(String name, int age) {}
// TODO User u = new User("Ada", 30);
// TODO System.out.println(u.name());
""",
            ),
            "hints": "User u = new User(\"Ada\", 30);\nSystem.out.println(u.name());",
            "expected_output": "Ada",
        },
        quiz={
            "question": "records auto-generate?",
            "options": [
                "constructor/accessors/equals/hashCode/toString",
                "setters",
                "main method",
                "nothing",
            ],
            "correct": 0,
            "explanation": "records auto-generate constructor, accessors, equals, hashCode, toString.",
        },
        key_takeaways=[
            "immutable data carriers",
            "auto-generated members",
            "Java 14+",
        ],
            next_steps="Learn sealed recap next.",
        ),
        _lesson(
            lesson_id="java-l17-09",
            theory=(
                "sealed classes recap: sealed interface Shape permits Circle, Square {}. Controls inheritance hierarchy.",
            ),
            analogy=(
                "sealed classes restrict who can extend them.",
            ),
            sections=[
            {
                "heading": "sealed recap",
                "body": (
                    "sealed interface Shape permits Circle, Square {}\nrecord Circle(double r) implements Shape {}\nrecord Square(double s) implements Shape {}",
                ),
            },
        ],
        code_example=_code(
            """
sealed interface Shape permits Circle, Square {}
record Circle(double r) implements Shape {}
record Square(double s) implements Shape {};
""",
        ),
        common_mistakes=[
            {"mistake": 
"Extending without permission", "fix": 
"Only permitted subclasses extend sealed."},
        ],
        exercise={
            "description": "sealed interface Shape permits Circle Square, records implement.",
            "starter_code": (
                """
sealed interface Shape permits Circle, Square {}
// TODO record Circle(double r) implements Shape {}
// TODO record Square(double s) implements Shape {};
""",
            ),
            "hints": "record Circle(double r) implements Shape {}\nrecord Square(double s) implements Shape {};",
            "expected_output": "(sealed hierarchy)",
        },
        quiz={
            "question": "sealed permits?",
            "options": [
                "specified subclasses only",
                "any class",
                "no class",
                "nothing",
            ],
            "correct": 0,
            "explanation": "sealed permits only listed subclasses to extend it.",
        },
        key_takeaways=[
            "sealed class/interface",
            "permits clause",
            "Java 17+",
        ],
            next_steps="Java advanced complete.",
        ),
        _lesson(
            lesson_id="java-l17-10",
            theory=(
                "Java recap final: robust OOP, generics, streams, lambdas, records, sealed, var, modules, concurrency.",
            ),
            analogy=(
                "Java is production-ready and widely used.",
            ),
            sections=[
            {
                "heading": "Java recap final",
                "body": (
                    "System.out.println(\"Java mastered\");",
                ),
            },
        ],
        code_example=_code(
            """
System.out.println("Java mastered");
""",
        ),
        common_mistakes=[
            {"mistake": 
"Trying to learn everything at once", "fix": 
"Build projects to solidify knowledge."},
        ],
        exercise={
            "description": "print Java mastered.",
            "starter_code": (
                """
# TODO System.out.println("Java mastered");
""",
            ),
            "hints": "System.out.println(\"Java mastered\");",
            "expected_output": "Java mastered",
        },
        quiz={
            "question": "Java is?",
            "options": [
                "object-oriented, robust",
                "only scripting",
                "only web",
                "untyped",
            ],
            "correct": 0,
            "explanation": "Java is a robust, object-oriented, statically-typed language.",
        },
        key_takeaways=[
            "object-oriented",
            "robust",
            "build projects",
        ],
            next_steps="Java complete.",
        ),    ]))
