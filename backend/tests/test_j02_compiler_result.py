"""Piston protocol fixtures; no network or real execution is required."""
import unittest

from app.services.compiler_result import normalize_piston_response


class CompilerResultTest(unittest.TestCase):
    def test_compile_failure_overrides_successful_run(self):
        result, healthy = normalize_piston_response(
            {"compile": {"code": 1, "stderr": "Main.java:4: error"}, "run": {"code": 0}}, "java")
        self.assertTrue(healthy)
        self.assertFalse(result["success"])
        self.assertEqual(result["compile_error"], "Main.java:4: error")

    def test_normal_program_failure_is_healthy_provider(self):
        result, healthy = normalize_piston_response({"run": {"code": 1, "stderr": "exception"}}, "python")
        self.assertTrue(healthy)
        self.assertFalse(result["success"])
        self.assertEqual(result["stderr"], "exception")

    def test_stdout_does_not_include_stderr(self):
        result, healthy = normalize_piston_response(
            {"compile": {"code": 0}, "run": {"code": 0, "stdout": "42\n", "stderr": "warning", "output": "42\nwarning"}}, "java")
        self.assertTrue(healthy and result["success"])
        self.assertEqual(result["stdout"], "42")
        self.assertEqual(result["stderr"], "warning")

    def test_legacy_output_fallback(self):
        result, healthy = normalize_piston_response({"run": {"code": 0, "output": "answer"}}, "c")
        self.assertTrue(healthy)
        self.assertEqual(result["stdout"], "answer")

    def test_no_run_is_not_a_student_failure(self):
        for payload in (None, [], {}, {"compile": {"code": 0}}, {"run": {"code": True}}, {"run": {"code": 0, "stdout": []}}):
            with self.subTest(payload=payload):
                result, healthy = normalize_piston_response(payload, "java")
                self.assertFalse(healthy)
                self.assertFalse(result["success"])
                self.assertIn("incomplete", result["error"])
                self.assertNotIn("exit_code", result)

    def test_signal_is_not_assumed_to_be_an_infinite_loop(self):
        result, healthy = normalize_piston_response({"run": {"code": None, "signal": "SIGKILL"}}, "cpp")
        self.assertTrue(healthy)
        self.assertFalse(result["success"])
        self.assertNotIn("loop", result["error"])

    def test_compile_signal_is_not_a_student_compile_error(self):
        result, healthy = normalize_piston_response(
            {"compile": {"code": None, "signal": "SIGKILL"}}, "java")
        self.assertTrue(healthy)
        self.assertEqual(result["outcome"], "termination_unknown")
        self.assertNotIn("compile_error", result)
        from app.services.compiler_result import case_projection
        self.assertIsNone(case_projection(0, {"expected": "42"}, result, str.strip))

    def test_empty_compile_error_still_detects_failure(self):
        result, healthy = normalize_piston_response({"compile": {"code": 1}}, "java")
        self.assertTrue(healthy)
        self.assertFalse(result["success"])
        self.assertEqual(result["compile_error"], "Compilation failed.")

    def test_bad_metrics_are_ignored(self):
        result, healthy = normalize_piston_response({"run": {"code": 0, "time": "unknown", "memory": 10**1000}}, "python")
        self.assertTrue(healthy)
        self.assertEqual(result["execution_time"], 0)
        self.assertEqual(result["memory_usage"], 0)


if __name__ == "__main__":
    unittest.main()
