"""The existing compiler grader must never grade incomplete execution or leak hidden cases."""
import unittest
from app.services.compiler_result import case_projection, aggregate_cases


class BatchEvidenceTest(unittest.TestCase):
    def setUp(self):
        self.case = {"input": "PRIVATE-FIXTURE", "expected": "42", "is_hidden": True}

    def project(self, result, case=None, index=0):
        return case_projection(index, self.case if case is None else case, result, str.strip)

    def test_infrastructure_error_is_ungradable(self):
        r = self.project({"success": False, "error": "PRIVATE-FIXTURE: provider disconnected", "exit_code": 1})
        self.assertIsNone(r)
        batch = aggregate_cases([r], 1)
        self.assertFalse(batch["success"])
        self.assertNotIn("score", batch)
        self.assertNotIn("results", batch)

    def test_hidden_student_error_is_redacted(self):
        result = self.project({"success": False, "exit_code": 1, "stderr": "PRIVATE-FIXTURE",
                               "compile_error": "PRIVATE-FIXTURE", "execution_time": 42})
        self.assertFalse(result["passed"])
        self.assertNotIn("PRIVATE-FIXTURE", str(result))
        self.assertEqual(result["execution_time"], 0)
        self.assertEqual(result["expected"], "[HIDDEN]")

    def test_visible_wrong_answer_is_valid_failure(self):
        case = {"input": "2", "expected": "4"}
        r = self.project({"success": True, "exit_code": 0, "stdout": "5"}, case)
        self.assertFalse(r["passed"])
        self.assertEqual(r["actual"], "5")
        self.assertEqual(aggregate_cases([r], 1)["score"], 0)

    def test_partial_batch_never_gets_score(self):
        r = self.project({"success": True, "exit_code": 0, "stdout": "42"})
        self.assertTrue(r["passed"])
        self.assertFalse(aggregate_cases([r, None], 2)["success"])
        self.assertFalse(aggregate_cases([r], 2)["success"])

    def test_completed_batch_is_graded(self):
        a = self.project({"success": True, "exit_code": 0, "stdout": "42"})
        b = self.project({"success": False, "exit_code": 1}, index=1)
        r = aggregate_cases([a, b], 2)
        self.assertTrue(r["success"])
        self.assertEqual(r["score"], 50.0)
        self.assertEqual(r["passed_count"], 1)

    def test_malformed_success_never_counts(self):
        for item in (None, {"success": 1}, {"success": True, "exit_code": 1, "stdout": "42"},
                     {"success": True, "stdout": None}, {"success": False, "exit_code": 0}):
            self.assertIsNone(self.project(item))


if __name__ == "__main__":
    unittest.main()

class SharedOutcomeTest(unittest.TestCase):
    def test_all_unavailable_outcomes_are_ungradable_even_with_nonzero_exit(self):
        for outcome in ("timeout", "output_limit", "resource_limit", "execution_unavailable",
                        "termination_unknown", "cancelled", "infrastructure_failure", "other"):
            with self.subTest(outcome=outcome):
                self.assertIsNone(case_projection(0, {"expected": "x"},
                    {"success": False, "outcome": outcome, "exit_code": 1}, str.strip))

    def test_combined_piston_output_is_formative_not_authoritative(self):
        from app.services.compiler_result import normalize_piston_response
        value, healthy = normalize_piston_response({"run": {"code": 0, "output": "42"}}, "c")
        self.assertTrue(healthy and value["success"])
        self.assertIsNone(case_projection(0, {"expected": "42"}, value, str.strip))

    def test_contradictory_result_and_missing_exit_are_ungradable(self):
        for result in ({"success": True, "stdout": "42"},
                       {"success": True, "exit_code": 0, "stdout": "42", "compile_error": "bad"},
                       {"success": False, "exit_code": 0, "compile_error": "bad"},
                       {"success": False, "exit_code": 1, "outcome": []}):
            self.assertIsNone(case_projection(0, {"expected": "42"}, result, str.strip))
