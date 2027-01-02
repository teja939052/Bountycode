"""Synthetic contract fixtures; no student question or release creation."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from app.services.question_release import digest
from scripts.audit_aptitude_intake import PACKS, audit_directory, audit_packs

QA, LR, VA = PACKS


def sample(pack=QA, **overrides):
    kind, label, answer = PACKS[pack]
    raw = {"id": "fixture-" + kind, "topic": "arithmetic", "difficulty": "easy",
           "question": "What is 20% of 150?", "options": {"A": "25", "B": "30", "C": "40", "D": "50"},
           label: "B", answer: "30"}
    if pack == QA:
        raw["answer"] = "B"
    raw.update(overrides)
    return raw


def audit(*rows, pack=QA):
    return audit_packs({name: list(rows) if name == pack else [] for name in PACKS})


class IntakeAuditTests(TestCase):
    def test_source_digest_and_projection_not_exported(self):
        raw = sample()
        before = deepcopy(raw)
        report = audit(raw)
        record = report["packs"][QA]["exact_oracle_passes"][0]
        self.assertEqual(record["source_sha256"], digest(raw))
        self.assertEqual(set(record), {"id", "source_sha256", "projection_sha256", "oracle_kind"})
        self.assertFalse(report["publication_authorized"])
        self.assertFalse(report["independent_reservation_authorized"])
        self.assertEqual(raw, before)
        self.assertNotIn("What is 20%", json.dumps(report))

    def test_all_explicit_pack_contracts(self):
        for pack in PACKS:
            report = audit(sample(pack), pack=pack)
            self.assertEqual(report["packs"][pack]["counts"]["exact_oracle_passed"], 1)

    def test_conflicting_keys_are_blocked(self):
        for row in (sample(answer="A"), sample(correct_index=0), sample(answer_key="A"),
                    sample(correct_option_id="Z"), sample(correct_answer="25")):
            counts = audit(row)["packs"][QA]["counts"]
            self.assertEqual(counts["source_key_conflict_or_missing"], 1)
            self.assertNotIn("exact_oracle_passed", counts)

    def test_missing_difficulty_is_not_invented(self):
        row = sample()
        del row["difficulty"]
        counts = audit(row)["packs"][QA]["counts"]
        self.assertEqual(counts["source_key_fields_agree"], 1)
        self.assertEqual(counts["projection_schema_blocked"], 1)
        self.assertEqual(counts["missing_source_difficulty"], 1)

    def test_agreement_is_not_correctness(self):
        counts = audit(sample(correct_option_id="A", correct_answer="25", answer="A"))["packs"][QA]["counts"]
        self.assertEqual(counts["source_key_fields_agree"], 1)
        self.assertEqual(counts["oracle:declared_answer_disagrees_with_oracle"], 1)

    def test_no_oracle_is_not_a_pass(self):
        counts = audit(sample(question="An unsupported fixture wording."))["packs"][QA]["counts"]
        self.assertEqual(counts["oracle:no_exact_deterministic_oracle"], 1)
        self.assertNotIn("exact_oracle_passed", counts)

    def test_invalid_choice_and_format(self):
        for raw in (sample(options={"A": "1", "B": "2"}),
                    sample(options={"A": "Option 1", "B": "Option 2", "C": "Option 3", "D": "Option 4"}),
                    sample(options={"A": "30", "B": "30", "C": "40", "D": "50"})):
            self.assertEqual(audit(raw)["packs"][QA]["counts"]["invalid_choice_envelope"], 1)
        self.assertEqual(audit(sample(type="coding"))["packs"][QA]["counts"]["unsupported_source_format"], 1)

    def test_cross_pack_reordered_family_and_duplicate_id(self):
        first, second = sample(), sample(LR)
        second.update(options={"D": "25", "C": "30", "B": "40", "A": "50"}, answer_key="C")
        report = audit_packs({QA: [first], LR: [second], VA: []})
        self.assertEqual(report["duplicate_exact_family_groups"], 1)
        for pack in (QA, LR):
            self.assertEqual(report["packs"][pack]["counts"]["identity_or_family_blocked"], 1)
        second = sample(LR, id=first["id"], question="Different question")
        report = audit_packs({QA: [first], LR: [second], VA: []})
        self.assertEqual(report["duplicate_id_groups"], 1)
        self.assertEqual(report["packs"][QA]["counts"]["identity_or_family_blocked"], 1)

    def test_all_three_sources_required_and_file_hash_exact(self):
        with self.assertRaises(ValueError):
            audit_packs({QA: []})
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for pack in PACKS:
                payload = json.dumps({"questions": []}).encode()
                (root / pack).write_bytes(payload)
            report = audit_directory(root)
            self.assertEqual(report["packs"][QA]["file_sha256"], sha256(payload).hexdigest())
            (root / VA).unlink()
            with self.assertRaises(FileNotFoundError):
                audit_directory(root)
