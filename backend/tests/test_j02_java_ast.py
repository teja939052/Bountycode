"""Real JDK parse-only tests, no learner bytecode is generated or executed."""
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
from app.services.java_ast_adapter import analyze_java_syntax
from app.services.static_judge import StaticJudge


class JavaAstTest(unittest.TestCase):
    def test_disabled_capability_is_explicit(self):
        with patch.dict(os.environ, {"BOUNTYCODE_JAVA_AST_ENABLED": "0"}):
            r = analyze_java_syntax("class Main {}")
        self.assertFalse(r["ast_valid"])
        self.assertIn("not enabled", r["errors"][0])

    @unittest.skipUnless(shutil.which("java"), "JDK unavailable")
    def test_real_loop_bound_and_array_ast(self):
        code = """class Main {
  public static void main(String[] args) {
    int[] a = new int[3];
    for (int i=0; i<=a.length; i++) {
      System.out.println(a[i]);
    }
    throw new RuntimeException("must never run");
  }
}"""
        with patch.dict(os.environ, {"BOUNTYCODE_JAVA_AST_ENABLED": "1"}):
            r = analyze_java_syntax(code)
        self.assertTrue(r["ast_valid"], r["errors"])
        self.assertIn("FOR_LOOP", {n["kind"] for n in r["ast_nodes"]})
        self.assertTrue(any(n["kind"] == "LESS_THAN_EQUAL" and n["lineno"] == 4 for n in r["ast_nodes"]))
        self.assertTrue(any(n["kind"] == "ARRAY_ACCESS" and n["lineno"] == 5 for n in r["ast_nodes"]))

    @unittest.skipUnless(shutil.which("java"), "JDK unavailable")
    def test_existing_static_judge_uses_real_java_parser(self):
        with patch.dict(os.environ, {"BOUNTYCODE_JAVA_AST_ENABLED": "1"}):
            r = StaticJudge().analyze("class Main { void f() { for(int i=0;i<3;i++) {} } }", "java")
        self.assertTrue(r["ast_valid"], r["errors"])
        self.assertEqual(r["loops"], [{"type": "for", "lineno": 1}])
        self.assertIsNone(r["complexity_hint"])

    @unittest.skipUnless(shutil.which("java"), "JDK unavailable")
    def test_trusted_java_fixture_real_runtime_failure_and_static_location(self):
        # Fixed repository-authored fixture only. This test is not an
        # arbitrary learner-code execution entry point or production sandbox.
        code = "class Main {\n  public static void main(String[] args) {\n    int[] values = {1, 2};\n    for (int i=0; i<=values.length; i++) {\n      System.out.println(values[i]);\n    }\n  }\n}"
        with patch.dict(os.environ, {"BOUNTYCODE_JAVA_AST_ENABLED": "1"}):
            static = StaticJudge().analyze(code, "java")
        self.assertTrue(static["ast_valid"])
        self.assertTrue(any(n["kind"] == "LESS_THAN_EQUAL" and n["lineno"] == 4 for n in static["ast_nodes"]))
        with tempfile.TemporaryDirectory() as cwd:
            path = Path(cwd) / "Main.java"
            path.write_text(code, encoding="utf-8")
            observed = subprocess.run([shutil.which("java"), "-Xmx96m", str(path)], cwd=cwd,
                                      capture_output=True, text=True, timeout=10)
        self.assertNotEqual(observed.returncode, 0)
        self.assertEqual(observed.stdout.splitlines(), ["1", "2"])
        self.assertIn("ArrayIndexOutOfBoundsException", observed.stderr)
        self.assertIn("Main.java:5", observed.stderr)
        self.assertTrue(any(n["kind"] == "ARRAY_ACCESS" and n["lineno"] == 5 for n in static["ast_nodes"]))

    @unittest.skipUnless(shutil.which("java"), "JDK unavailable")
    def test_actual_syntax_error(self):
        with patch.dict(os.environ, {"BOUNTYCODE_JAVA_AST_ENABLED": "1"}):
            r = analyze_java_syntax("class Main { void bad( }")
        self.assertFalse(r["ast_valid"])
        self.assertIn("Java syntax error at line", r["errors"][0])
        self.assertEqual(r["ast_nodes"], [])
        self.assertTrue(r["syntax_errors"])
        self.assertEqual(r["syntax_errors"][0]["lineno"], 1)


if __name__ == "__main__":
    unittest.main()
