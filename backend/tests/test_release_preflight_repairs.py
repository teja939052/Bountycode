"""Read-only operator repair and exact family collision regression checks."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import json

from app.services.question_release import digest, normalize_question
from scripts import release_preflight as preflight


def question(**fields):
    row = dict(id="q1", type="aptitude", question="What is 2 + 2?",
               topic="arithmetic", difficulty="easy", options=["3", "4"],
               correct_index=1, correct_answer="4")
    row.update(fields)
    return row


class RepairTests(TestCase):
    def test_keyed_choices_are_losslessly_represented(self):
        row = question(options={"B": "4", "A": "3"}, correct_answer="B")
        before = deepcopy(row)
        proposal = preflight.propose_schema_repair(row)
        self.assertEqual(proposal["options"], ["3", "4"])
        self.assertEqual(normalize_question(proposal)["correct_index"], 1)
        self.assertEqual(row, before)
        result = preflight.scan_bank("source", [row])["items"][0]
        self.assertIn("error", result)
        self.assertNotIn("hash", result)
        self.assertEqual(result["schema_repair"]["source_hash"], digest(row))
        self.assertEqual(result["schema_repair"]["proposed_hash"], digest(proposal))
        self.assertFalse(result["publication_authorized"])

    def test_explicit_letter_index_is_recovered_but_conflict_is_not(self):
        row = question(options={"A": "3", "B": "4"}, correct_answer="B", correct_index="B")
        self.assertEqual(preflight.propose_schema_repair(row)["correct_index"], 1)
        self.assertIsNone(preflight.propose_schema_repair(dict(row, correct_index="A")))
        self.assertIsNone(preflight.propose_schema_repair(dict(row, correct_index="1")))

    def test_keyed_conflicts_are_never_repaired(self):
        for row in (
            question(options={"A": "3", "B": "4"}, correct_answer="A"),
            question(options={"A": "B", "B": "4"}, correct_answer="B"),
            question(options={"A": "3", "B": "4"}, correct_answer="B", correct_index=True),
            question(options={"A": "3", "C": "4"}, correct_answer="C"),
        ):
            with self.subTest(row=row):
                self.assertIsNone(preflight.propose_schema_repair(row))

    def test_numeric_options_preserve_key_instead_of_guessing(self):
        row = question(options=[3.5, 4.5], correct_answer=4.5)
        proposal = preflight.propose_schema_repair(row)
        self.assertEqual(proposal["options"], ["3.5", "4.5"])
        self.assertEqual(proposal["correct_answer"], "4.5")
        self.assertIsNone(preflight.propose_schema_repair(question(options=[4, 4.0], correct_answer=4)))
        self.assertIsNone(preflight.propose_schema_repair(question(options=[3, 4], correct_answer=3)))
        self.assertIsNone(preflight.propose_schema_repair(question(options=[False, 4], correct_answer=4)))

    def test_explicit_cs_mcq_not_inferred_skill_or_grading(self):
        row = question(type="cs_fundamentals")
        proposal = preflight.propose_schema_repair(row)
        self.assertEqual(proposal["type"], "mcq")
        self.assertNotIn("skill_id", proposal)
        self.assertIsNone(preflight.propose_schema_repair(question(type="cs", options=[])))
        self.assertIsNone(preflight.propose_schema_repair(question(type="coding", options=[3, 4], correct_answer=4)))

    def test_exact_choice_family_detects_option_reordering(self):
        first = question(id="formative")
        second = question(id="independent", assessment_only=True, options=["4", "3"], correct_index=0)
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name, row in (("a.json", first), ("b.json", second)):
                (root / name).write_text(json.dumps([row]))
            owners = [{"bank": "a.json", "trust": "TRUSTED"}, {"bank": "b.json", "trust": "UNVERIFIED"}]
            with patch.object(preflight, "BACKEND_ROOT", root), patch.object(preflight, "BANK_OWNERSHIP", owners):
                r = preflight.build_report(include_unverified=True)
        self.assertEqual(len(r["duplicate_choice_families"]), 1)
        self.assertEqual(r["published_by_this_script"], 0)
        for bank in r["banks"]:
            row = bank["items"][0]
            self.assertFalse(row["publication_authorized"])
            self.assertIn("exact choice family repeated; review separation and source ownership", row["blockers"])
            self.assertNotIn("correct_answer", row)
            self.assertNotIn("options", row)

    def test_position_concentration_flag_is_aggregate_only(self):
        records = [question(id=f"q{i}", options={"A": "4", "B": "3"},
                            correct_answer="A", correct_index="A") for i in range(20)]
        report = preflight.scan_bank("source", records)
        self.assertEqual(report["proposed_choice_position_review"]["positions"], {0: 20})
        self.assertTrue(report["proposed_choice_position_review"]["concentration_review_required"])
        self.assertTrue(all("correct_index" not in item for item in report["items"]))

    def test_duplicate_source_id_is_not_repaired(self):
        row = question(options={"A": "3", "B": "4"}, correct_answer="B")
        entries = preflight.scan_bank("fixture", [row, row])["items"]
        self.assertTrue(all("schema_repair" not in r for r in entries))
