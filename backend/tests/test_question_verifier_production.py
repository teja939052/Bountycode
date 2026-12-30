"""Dependency-free regression tests for the evidence-only production job."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from app.services.question_independent_verifier import verify_payload
from app.services.question_materialized_bank import DEFAULT_BANK_DIR, load_materialized_candidates


class ProductionQuestionEvidenceTests(unittest.TestCase):
    def check(self, q, options, index=1, **extra):
        payload = {"id": "fixture", "type": "aptitude", "question": q,
                   "options": options, "correct_index": index, **extra}
        before = deepcopy(payload)
        evidence = verify_payload("fixture", payload)
        self.assertEqual(before, payload)
        self.assertNotIn("option_index", json.dumps(evidence))
        return evidence

    def test_exact_formula_families(self):
        examples = [
            ("A shopkeeper buys an item for 100 and wants a 20% profit. What should the selling price be?", ["100", "120", "140"]),
            ("A train travels at 60 km/h for 2 hours. How far does it travel?", ["60 km", "120 km", "180 km"]),
            ("What is the average of 10, 14, 18?", ["10", "14", "18"]),
            ("A does a job in 10 days, B in 10 days. Together, how many jobs in 10 days?", ["1", "2", "3"]),
            ("A price rises from 100 to 125. What is the percentage increase?", ["10%", "25%", "50%"]),
            ("Sample quantitative question 12: If 20% of a number is 50, what is 40% of the same number?", ["50", "100", "125"]),
            ("A shirt marked at Rs 1000 is sold with two successive discounts of 20% and 25%. The price paid is:", ["Rs 550", "Rs 600", "Rs 750"]),
            ("A car goes from P to Q at 30 km/h and returns along the same road at 60 km/h. The average speed for the whole trip is:", ["45 km/h", "40 km/h", "60 km/h"]),
            ("What is 12 + 7?", ["18", "19", "20"]),
            ("What is 20% of 150?", ["20", "30", "40"]),
            ("Find the simple interest on 2000 at 5% per annum for 3 years.", ["200", "300", "400"]),
            ("Divide 50 in the ratio 2:3. Find the larger share.", ["20", "30", "35"]),
            ("How many ways can you choose 2 from 5?", ["5", "10", "20"]),
            ("What is the smaller angle between the hands of a clock at 3:30?", ["60", "75", "90"]),
        ]
        for question, options in examples:
            with self.subTest(question=question):
                self.assertEqual(self.check(question, options)["status"], "passed")

    def test_ambiguous_or_wrong_never_pass(self):
        cases = [
            ("What is 20% of 150 remaining after tax?", ["20", "30", "40"], {}),
            ("What is 12 + 7? Give the answer squared.", ["18", "19", "20"], {}),
            ("A train travels at 60 km/h for 2 hours. How far does it travel?", ["60 km", "120 miles", "180 km"], {}),
            ("What is 20% of 150?", ["20", "30", "30"], {}),
            ("What is 20% of 150?", ["20", "31", "40"], {}),
            ("Which protocol is connectionless?", ["TCP", "UDP", "HTTP"], {"expected_answer": "UDP"}),
            ("Compound interest on 1000 at 10% per annum for 2 years?", ["200", "210", "220"], {}),
            ("What is the angle between the hour and minute hands at 3:30?", ["60", "75", "90"], {}),
            ("What is 12 + 7?", ["18", "19", "20"], {"correct_answer": "20"}),
            ("What is 12 + 7?", ["18", "19", "20"], {"expected_answer": "20"}),
            ("A finishes a job in 0 days, B in 10 days. Working together, in how many days do they finish one job?", ["0", "5", "10"], {}),
            ("What is 20% of 150?", [{"text":"20", "is_correct":True}, {"text":"30"}, {"text":"40"}], {}),
        ]
        for question, options, extra in cases:
            with self.subTest(question=question, options=options):
                self.assertEqual(self.check(question, options, **extra)["status"], "blocked")

    def test_full_bank_manifest_and_evidence_regression(self):
        bank, records = load_materialized_candidates()
        self.assertEqual(10000, len(records))
        self.assertEqual(len(records), bank["declared_count"])
        results = [verify_payload(r["candidate_id"], r["payload"]) for r in records]
        self.assertEqual(3752, sum(r["status"] == "passed" for r in results))
        self.assertTrue(all("option_index" not in json.dumps(r) for r in results))

    def test_tampered_manifest_fails_before_loading_domain_files(self):
        original = Path(__file__).resolve().parents[1] / DEFAULT_BANK_DIR
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / DEFAULT_BANK_DIR
            target.mkdir(parents=True)
            (target / "manifest.json").write_bytes((original / "manifest.json").read_bytes() + b" ")
            (target / "manifest.integrity.json").write_bytes((original / "manifest.integrity.json").read_bytes())
            with self.assertRaisesRegex(ValueError, "manifest integrity mismatch"):
                load_materialized_candidates(tmp)


if __name__ == "__main__":
    unittest.main()
