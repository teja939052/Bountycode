"""Regression checks for recovered private authored-model operators, not a judge."""
from collections import Counter
import gzip
import json
import unittest

from app.services.practice_walkthrough import validate_walkthrough
from scripts import build_dsa_teaching_traces as dsa
from scripts import build_pseudocode_teaching_traces as pseudo
from scripts.audit_visual_intake import ROOT, DIRECTORY, records
from scripts.explicit_pseudocode_models import explicit_model

BLOCKED = (pseudo.Unsupported, ValueError, TypeError, ArithmeticError,
           IndexError, KeyError, RecursionError, pseudo.BreakLoop, pseudo.ContinueLoop)


class RecoveredTraceBuilders(unittest.TestCase):
    def test_both_archives_regenerate_exactly_and_stay_private(self):
        for module, name, modeled, blocked, frames in (
            (dsa, "dsa_workbook_trace_v1.json.gz", 493, 7, 25586),
            (pseudo, "pseudocode_trace_v1.json.gz", 60, 0, 1763),
        ):
            with self.subTest(name=name):
                with gzip.open(ROOT / DIRECTORY / name, "rt", encoding="utf-8") as f:
                    archived = json.load(f)
                actual = module.build()
                # Assert equality without emitting a private corpus on failure.
                self.assertTrue(actual == archived, "source-bound archive failed regeneration")
                self.assertIs(actual["publication_authorized"], False)
                self.assertEqual((len(actual["items"]), len(actual["blocked"])), (modeled, blocked))
                self.assertEqual(sum(len(q["proposed_practice_walkthrough"]["frames"]) for q in actual["items"]), frames)
                for row in actual["items"]:
                    w = row["proposed_practice_walkthrough"]
                    self.assertIs(row["execution_verified"], False)
                    self.assertIsNone(validate_walkthrough(w, w["answer"]))
                    self.assertIsNotNone(validate_walkthrough(w, w["answer"], expected_status="UNVERIFIED"))

    def test_additional_dsa_fixtures(self):
        counts = Counter()
        for q in records(json.loads((ROOT / dsa.SOURCE).read_text(encoding="utf-8-sig"))):
            for i in range(len(q.get("workbook_function_tests", []))):
                try:
                    dsa.draft(q, i)
                    counts["matched"] += 1
                except BLOCKED as exc:
                    self.assertNotIn("disagreement", str(exc))
                    counts["blocked"] += 1
        self.assertEqual(counts, {"matched": 1595, "blocked": 44})

    def test_explicit_pseudocode_corpus(self):
        source = ROOT / "app/data/intake/questions _json_files/BountyCode_Pseudocode_300.json"
        counts = Counter()
        for q in records(json.loads(source.read_text(encoding="utf-8-sig"))):
            try:
                model = explicit_model(q)
            except BLOCKED as exc:
                self.assertNotIn("disagrees", str(exc))
                counts["blocked"] += 1
                continue
            if model is None:
                counts["not_applicable"] += 1
                continue
            counts["matched"] += 1
            self.assertIsNone(validate_walkthrough(model, model["answer"]))
            self.assertIsNotNone(validate_walkthrough(model, model["answer"], expected_status="UNVERIFIED"))
        self.assertEqual(counts, {"matched": 161, "blocked": 39, "not_applicable": 100})

    def test_unsupported_and_wrong_models_fail_closed(self):
        for source in ("import os\nprint(1)", "print(open('a'))", "while True:\n    x = 1",
                       "print('x' * 999999999)", "print(2)"):
            with self.subTest(source=source), self.assertRaises(pseudo.Unsupported):
                pseudo.draft({"question": "What is the output of the following code?\n\n" + source,
                              "correct_answer": "1"})
        for source in ("def f(a):\n    import os\n    return 1",
                       "def f(a):\n    return open('x')",
                       "def f(a):\n    while True: pass",
                       "def f(a):\n    return [0]*999999999",
                       "def f(a):\n    return 2"):
            with self.subTest(source=source), self.assertRaises(pseudo.Unsupported):
                dsa.draft({"topic": "Test", "reference_implementations": {
                    "python": {"kind": "callable_function", "source": source}},
                    "workbook_function_tests": [{"arguments": [1], "expected": 1, "result_encoding": "ret"}]})
        with self.assertRaises(pseudo.Unsupported):
            explicit_model({"runtime": "Python-like pseudocode; Python 3 semantics",
                            "question_code": "print(2)", "correct_answer": "1"})


if __name__ == "__main__":
    unittest.main()
