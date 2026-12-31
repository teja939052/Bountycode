"""Static findings are not observed runtime behavior or verified mastery."""
import json
import unittest

from app.services.static_judge import StaticJudge


class StaticEvidenceTest(unittest.TestCase):
    def setUp(self):
        self.judge = StaticJudge()

    def test_syntax_error_is_a_structured_result(self):
        value = self.judge.analyze("for x in:", "python")
        self.assertFalse(value["ast_valid"])
        self.assertIn("Syntax error", value["errors"][0])
        self.assertEqual(value["loops"], [])

    def test_ast_observations_use_true_source_locations(self):
        value = self.judge.analyze("# for x in range(4):\ntext = 'while True'\nfor i in range(3):\n    pass\nfor j in range(3):\n    pass", "python")
        self.assertTrue(value["ast_valid"])
        self.assertEqual(value["loops"], [{"type": "for", "lineno": 3}, {"type": "for", "lineno": 5}])
        self.assertFalse(value["patterns"]["has_while_loop"])
        self.assertIsNone(value["complexity_hint"])

    def test_annotations_serialize_without_evaluation(self):
        value = self.judge.analyze("def f(x) -> list[int]:\n    return x\nraise RuntimeError('must never execute')", "python")
        self.assertTrue(value["ast_valid"])
        self.assertEqual(value["functions"][0]["returns"], "list[int]")
        json.dumps(value)

    def test_textual_languages_do_not_claim_ast_success(self):
        for language in ("java", "c", "cpp", "javascript"):
            with self.subTest(language=language):
                value = self.judge.analyze("for(i=0;i<3;i++) {}", language)
                self.assertFalse(value["ast_valid"])
                self.assertIn("textual only", value["errors"][0])
                self.assertIsNone(value["complexity_hint"])

    def test_reversal_uses_syntax_not_comment(self):
        pos = self.judge.analyze("x = items[::-1]", "python")
        neg = self.judge.analyze("# items[::-1]\nx = 'items[::-1]'", "python")
        self.assertTrue(pos["patterns"]["uses_reverse"])
        self.assertFalse(neg["patterns"]["uses_reverse"])

    def test_direct_self_call_is_distinct_from_ordinary_call(self):
        ordinary = self.judge.analyze("def f(x):\n    return g(x)", "python")
        recursive = self.judge.analyze("def f(x):\n    return f(x - 1)", "python")
        self.assertFalse(ordinary["patterns"]["has_recursion"])
        self.assertTrue(recursive["patterns"]["has_recursion"])

    def test_oversized_source_is_rejected(self):
        value = self.judge.analyze("x" * (self.judge.MAX_SOURCE_CHARS + 1), "python")
        self.assertFalse(value["ast_valid"])
        self.assertTrue(value["errors"])

    def test_node_budget_fails_closed(self):
        self.judge.MAX_AST_NODES = 3
        value = self.judge.analyze("x = 1\ny = 2", "python")
        self.assertFalse(value["ast_valid"])
        self.assertTrue(value["errors"])
        self.assertEqual(value["loops"], [])


if __name__ == "__main__":
    unittest.main()
