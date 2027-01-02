"""Strict oracle and genuine placeholder repair tests (no official grading)."""
from copy import deepcopy
from fractions import Fraction
from itertools import combinations
from unittest import TestCase
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
import json

from app.services.question_independent_verifier import (
    exact_oracle, placeholder_choices, propose_placeholder_patch, verify_payload,
)
from scripts.release_preflight import scan_bank, propose_schema_repair, write_private_repair_patches


def source(prompt, **kw):
    row = {"id": "legacy-q", "type": "aptitude", "question": prompt,
           "topic": "arithmetic", "difficulty": "easy",
           "options": {"A": "Option 1", "B": "Option 2", "C": "Option 3", "D": "Option 4"},
           "correct_index": "A", "correct_answer": "A", "trust_status": "automated_checked"}
    row.update(kw)
    return row


class ExactOracleTests(TestCase):
    def test_exact_ratio_count_and_reciprocal_square_identity(self):
        ratio = exact_oracle("The ratio of boys to girls is 7:5 and there are 36 students. How many boys are there?")
        self.assertIsNotNone(ratio)
        self.assertEqual((ratio.kind, ratio.answer), ("ratio_count", Fraction(21)))
        algebra = exact_oracle("If x + 1/x = 5, what is x^2 + 1/x^2?")
        self.assertIsNotNone(algebra)
        self.assertEqual((algebra.kind, algebra.answer), ("reciprocal_square_sum", Fraction(23)))

    def test_ratio_count_rejects_fractional_people_and_unstated_grammar(self):
        self.assertIsNone(exact_oracle("The ratio of boys to girls is 7:5 and there are 35 students. How many boys are there?"))
        self.assertIsNone(exact_oracle("The ratio of engineers to designers is 7:5 and there are 36 students. How many engineers are there?"))

    def test_exact_successive_discount_train_speed_and_work_grammars(self):
        cases = [
            ("A shop offers a 20% discount followed by a 10% discount. What is the effective discount?",
             Fraction(28), "successive_discount"),
            ("A train 180 m long crosses a pole in 12 seconds. What is its speed?",
             Fraction(54), "train_pole_speed"),
            ("If 6 men can finish a work in 15 days, how many days will 10 men take?",
             Fraction(9), "inverse_work_rate"),
        ]
        for prompt, expected, kind in cases:
            with self.subTest(kind=kind):
                oracle = exact_oracle(prompt)
                self.assertIsNotNone(oracle)
                self.assertEqual((oracle.answer, oracle.kind), (expected, kind))

    def test_successive_discount_speed_and_work_grammars_reject_invalid_variants(self):
        invalid = [
            "A shop offers a 120% discount followed by a 10% discount. What is the effective discount?",
            "A train 180 m long crosses a pole in 0 seconds. What is its speed?",
            "If 6 men can finish a work in 15 days, how many days will 0 men take?",
            "A train 180 m long crosses a 30 m platform in 12 seconds. What is its speed?",
        ]
        for prompt in invalid:
            with self.subTest(prompt=prompt):
                self.assertIsNone(exact_oracle(prompt))

    def test_exact_savings_change_grammar_verifies_percentage_increase(self):
        prompt = ("A man spends 75% of his income. Income increases by 20% and expenditure by 10%. "
                  "What is the percentage increase in savings?")
        oracle = exact_oracle(prompt)
        self.assertIsNotNone(oracle)
        self.assertEqual(oracle.kind, "savings_change_percent")
        self.assertEqual(oracle.answer, Fraction(50))
        self.assertIn("relative increase = 50%.", oracle.explanation)
        payload = {"type": "mcq", "question": prompt,
                   "options": ["40%", "45%", "50%", "55%"], "correct_index": 2,
                   "correct_answer": "50%"}
        verified = verify_payload("fixture-savings", payload)
        self.assertEqual(verified["status"], "passed")
        self.assertEqual(verified["oracle_kind"], "savings_change_percent")
    def test_savings_change_grammar_rejects_unsupported_or_nonincrease_cases(self):
        unsupported = "A woman spends 75% of her income. Income increases by 20% and expenditure by 10%. What is the percentage increase in savings?"
        nonincrease = "A man spends 60% of his income. Income increases by 0% and expenditure by 100%. What is the percentage increase in savings?"
        zero_baseline = "A man spends 100% of his income. Income increases by 20% and expenditure by 10%. What is the percentage increase in savings?"
        self.assertIsNone(exact_oracle(unsupported))
        self.assertIsNone(exact_oracle(nonincrease))
        self.assertIsNone(exact_oracle(zero_baseline))

    def test_current_readable_banks_keep_oracle_proposals_quarantined(self):
        """Whole-bank property: proposal generation is evidence, never release authority."""
        from app.services.question_governance import BANK_OWNERSHIP

        backend_root = Path(__file__).resolve().parents[1]
        banks = {row["bank"] for row in BANK_OWNERSHIP}

        checked = 0
        unavailable = []
        for bank in sorted(banks):
            try:
                path = (backend_root / bank).resolve()
                if not path.is_relative_to(backend_root.resolve()):
                    raise ValueError("bank path escapes backend")
                records = json.loads(path.read_text(encoding="utf-8-sig"))
                if isinstance(records, dict):
                    records = records.get("questions")
                if not isinstance(records, list):
                    raise ValueError("unsupported bank envelope")
            except (OSError, ValueError, TypeError):
                unavailable.append(bank)
                continue  # The independent preflight owns missing-bank blockers.
            for raw in records:
                if not isinstance(raw, dict):
                    continue
                if not placeholder_choices(raw.get("options")):
                    continue
                patch = propose_placeholder_patch(raw)
                if patch is None:
                    continue
                evidence = verify_payload(str(raw.get("id")), {**raw, **patch})
                self.assertEqual(evidence["status"], "passed", raw.get("id"))
                self.assertFalse(evidence["publication_authorized"], raw.get("id"))
                self.assertEqual(patch["trust_status"], "UNVERIFIED", raw.get("id"))
                self.assertEqual(patch["publication_status"], "UNPUBLISHED", raw.get("id"))
                checked += 1
        self.assertGreater(checked, 0)
        # Missing sources remain a separate production preflight gate; this test
        # must not conceal them by asserting an expected row count.
        self.assertIsInstance(unavailable, list)

    def test_exact_numeric_grammars(self):
        cases = [
            ("What is 20% of 150?", Fraction(30)),
            ("What is 12 + 7?", Fraction(19)),
            ("Divide Rs.50 in ratio 2:3. First share?", Fraction(20)),
            ("A car covers 200 km in 4 hours. Speed?", Fraction(50)),
            ("Average of [1, 4, 8]?", Fraction(13, 3)),
            ("An article costs Rs.200 and is sold at 10% profit. Selling price?", Fraction(220)),
            ("A finishes the work in 6 days, B in 3 days. Together?", Fraction(2)),
            ("In how many ways can 5 distinct books be arranged on a shelf?", Fraction(120)),
        ]
        for prompt, expected in cases:
            with self.subTest(prompt=prompt):
                self.assertEqual(exact_oracle(prompt).answer, expected)

    def test_full_prompt_and_ambiguity_guards(self):
        for prompt in [
            "What is 20% of 150? Then subtract a fee.",
            "What is 12 + 7 * 2?",
            "Bag has 4 red, 5 blue and 6 green balls. P(both red) drawing 2?",
            "Find the next number: 1, 2, 3, 4, 5, ?",
            "If each letter shifts +2, 'zebra' becomes?",
            "Walk 5m east then 5m west. Final direction from start?",
            "A car covers 20 km in 0 hours. Speed?",
            "In how many ways can 5 students be seated around a round table?",
        ]:
            with self.subTest(prompt=prompt):
                self.assertIsNone(exact_oracle(prompt))

    def test_direction_and_nonwrapping_letter_shift(self):
        self.assertEqual(exact_oracle("Walk 5m east then 2m south. Final direction from start?").answer, "southeast")
        self.assertEqual(exact_oracle("If each letter shifts +2, 'cat' becomes?").answer, "ecv")

    def test_patch_is_deterministic_and_quarantined(self):
        q = source("What is 20% of 150?")
        before = deepcopy(q)
        patch = propose_placeholder_patch(q)
        self.assertIsNotNone(patch)
        self.assertEqual(q, before)
        self.assertEqual(patch, propose_placeholder_patch(q))
        self.assertEqual(patch["correct_answer"], "30")
        self.assertEqual(len(set(patch["options"])), 4)
        self.assertEqual(patch["options"][patch["correct_index"]], "30")
        self.assertEqual(patch["trust_status"], "UNVERIFIED")
        self.assertEqual(patch["publication_status"], "UNPUBLISHED")
        self.assertTrue(verify_payload(q["id"], {**q, **patch})["independent_correctness_verified"])

    def test_pairwise_match_oracle_matches_independent_enumeration(self):
        patterns = [
            "How many matches occur if {} teams each play every other team once?",
            "How many duels occur if {} fencers each duel every other once?",
            "How many games occur if {} players each meet every other player once?",
            "How many matches if each pair of {} teams plays exactly once?",
        ]
        from scripts.content_allocation import source_skill_review
        for n in range(2, 101):
            expected = sum(1 for _ in combinations(range(n), 2))
            for pattern in patterns:
                with self.subTest(n=n, pattern=pattern):
                    prompt = pattern.format(n)
                    oracle = exact_oracle(prompt)
                    self.assertEqual(oracle.kind, "unordered_pairs")
                    self.assertEqual(oracle.answer, expected)
                    q = source(prompt)
                    patch = propose_placeholder_patch(q)
                    self.assertIsNotNone(patch)
                    self.assertEqual(len(set(patch["options"])), 4)
                    self.assertEqual(verify_payload(q["id"], {**q, **patch})["status"], "passed")
                    self.assertFalse(verify_payload(q["id"], {**q, **patch})["publication_authorized"])
        row = source(patterns[0].format(6))
        report = scan_bank("fixture", [row])["items"][0]
        self.assertTrue(report["content_repair"]["candidate_exact_oracle_pass"])
        self.assertFalse(report["publication_authorized"])
        self.assertTrue(any(s["skill_id"] == "aptitude.permutations_combinations"
                            for s in source_skill_review(row, "unordered_pairs")["candidate_skills"]))

    def test_pairwise_grammar_does_not_infer_ambiguous_events_or_limits(self):
        for prompt in (
            "How many meetings occur if 6 members each meet every other member once?",
            "How many greetings occur if 6 guests each greet every other guest once?",
            "How many contests occur if 6 contestants each face every other once?",
            "How many handshakes occur if 6 people shake hands once each?",
            "How many matches occur if 6 teams each play every other team twice?",
            "How many matches occur if 6 teams each play every other team once? Count home and away separately.",
            "How many matches occur if 1 teams each play every other team once?",
            "How many matches occur if 101 teams each play every other team once?",
        ):
            with self.subTest(prompt=prompt):
                self.assertIsNone(exact_oracle(prompt))
                self.assertIsNone(propose_placeholder_patch(source(prompt)))

    def test_existing_real_choices_are_never_replaced(self):
        q = source("What is 20% of 150?", options=["10", "30", "40"], correct_index=1, correct_answer="30")
        self.assertFalse(placeholder_choices(q["options"]))
        self.assertIsNone(propose_placeholder_patch(q))

    def test_mismatch_and_equivalent_options_are_not_verified(self):
        q = source("A car covers 200 km in 4 hours. Speed?",
                   options=["50 km/h", "800 km/h", "100 km/h"], correct_index=1, correct_answer="800 km/h")
        self.assertEqual(verify_payload(q["id"], q)["blocked_reason"], "declared_answer_disagrees_with_oracle")
        q.update(options=["50 km/h", "50.0 km/h", "100 km/h"], correct_index=0, correct_answer="50 km/h")
        self.assertEqual(verify_payload(q["id"], q)["blocked_reason"], "unparseable_or_equivalent_choices")
        q.update(options=["50 km/h", "100 m/s", "200 km/h"])
        self.assertEqual(verify_payload(q["id"], q)["blocked_reason"], "unparseable_or_equivalent_choices")

    def test_authored_expected_answer_is_not_an_oracle(self):
        q = source("Which color is best?", options=["blue", "red"], correct_index=0, correct_answer="blue", expected_answer="blue")
        self.assertEqual(verify_payload(q["id"], q)["blocked_reason"], "no_exact_deterministic_oracle")

    def test_placeholder_is_not_a_schema_only_proposal(self):
        q = source("What is 20% of 150?", solution={"code": "legacy"})
        self.assertIsNone(propose_schema_repair(q))
        item = scan_bank("bank", [q])["items"][0]
        self.assertTrue(item["placeholder_choice_blocker"])
        self.assertNotIn("hash", item)
        self.assertNotIn("schema_repair", item)
        self.assertTrue(item["content_repair"]["candidate_exact_oracle_pass"])
        self.assertIn("solution", item["content_repair"]["reconcile_existing_fields"])
        self.assertFalse(item["publication_authorized"])
        self.assertNotIn("options", item)
        self.assertNotIn("correct_answer", item)

    def test_unsupported_placeholder_has_no_patch(self):
        row = scan_bank("bank", [source("Find the next number: 1, 2, 3, 4, 5, ?")])["items"][0]
        self.assertTrue(row["placeholder_choice_blocker"])
        self.assertNotIn("content_repair", row)
        self.assertFalse(row["publication_authorized"])

    def test_operator_patch_materialization_rechecks_source_and_never_writes_bank(self):
        raw = source("What is 20% of 150?")
        with TemporaryDirectory() as tmp:
            base = Path(tmp)
            root = base / "checkout" / "backend"
            root.mkdir(parents=True)
            bank = root / "bank.json"
            bank.write_text(json.dumps([raw]))
            original = bank.read_bytes()
            report = {"banks": [scan_bank("bank.json", [raw])]}
            with patch("scripts.release_preflight.BACKEND_ROOT", root):
                index = write_private_repair_patches(report, base / "private_review")
                self.assertEqual(index[0]["records"], 1)
                entry = json.loads((base / "private_review" / index[0]["file"]).read_text())
                self.assertEqual(entry["set_fields"]["correct_answer"], "30")
                self.assertFalse(entry["publication_authorized"])
                self.assertEqual(bank.read_bytes(), original)
                with self.assertRaises(ValueError):
                    write_private_repair_patches(report, root / "private")
                bank.write_text(json.dumps([dict(raw, question="Changed after scan")]))
                with self.assertRaises(ValueError):
                    write_private_repair_patches(report, base / "other_private")
