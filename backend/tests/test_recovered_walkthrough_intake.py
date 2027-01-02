"""The Dec 21 solutions remain private, source-bound teaching drafts."""
import json
from pathlib import Path
import tempfile
import unittest

from scripts.audit_visual_intake import DIRECTORY, audit_walkthroughs, blob_hash


class RecoveredWalkthroughTest(unittest.TestCase):
    def test_recovered_corpus(self):
        report = audit_walkthroughs()
        self.assertEqual(report["packets"], 228)
        self.assertEqual(report["items"], 4850)
        self.assertEqual(report["frames"], 31869)
        self.assertEqual(report["valid_draft_walkthroughs"], 4850)
        self.assertEqual(report["issues"], [])
        self.assertIs(report["publication_authorized"], False)

    def fixture(self, root):
        base = Path(root) / DIRECTORY.parent
        source = base / "parametric/batch_01.json"
        packet = base / "walkthroughs/batch_01.json"
        source.parent.mkdir(parents=True)
        packet.parent.mkdir(parents=True)
        row = {"id": "example-1", "family": "example", "correct_answer": "2",
               "trust_status": "UNVERIFIED", "serving_status": "UNPUBLISHED",
               "assessment_only": False, "companies": []}
        source.write_text(json.dumps({"batch": 1, "family": "example",
                                      "release_status": "UNVERIFIED_UNPUBLISHED",
                                      "questions": [row]}), encoding="utf-8")
        frame = {"layout": "array", "cells": [{"label": "x", "value": "1"}],
                 "caption": "Initial value"}
        walk = {"version": "practice-walkthrough-v1", "review_status": "UNVERIFIED",
                "title": "Increment", "answer": "2", "complexity": None,
                "frames": [frame, {**frame, "cells": [{"label": "x", "value": "2"}],
                                   "caption": "Incremented value"}]}
        doc = {"schema": 1, "source_blob": blob_hash(source.read_bytes()),
               "source_batch": 1, "family": "example",
               "release_status": "UNVERIFIED_UNPUBLISHED",
               "items": [{"id": row["id"], "proposed_practice_walkthrough": walk}]}
        self.write(packet, doc)
        return source, packet, doc

    @staticmethod
    def write(path, document):
        path.write_text(json.dumps(document), encoding="utf-8")

    def test_source_mutation_does_not_rebind(self):
        with tempfile.TemporaryDirectory() as root:
            source, _, _ = self.fixture(root)
            source.write_bytes(source.read_bytes() + b" ")
            with self.assertRaisesRegex(ValueError, "source binding mismatch"):
                audit_walkthroughs(root)

    def test_review_status_and_answer_cannot_be_changed(self):
        for field, value in (("review_status", "HUMAN_REVIEWED"), ("answer", "3")):
            with self.subTest(field=field), tempfile.TemporaryDirectory() as root:
                _, packet, doc = self.fixture(root)
                doc["items"][0]["proposed_practice_walkthrough"][field] = value
                self.write(packet, doc)
                with self.assertRaisesRegex(ValueError, "identity or status"):
                    audit_walkthroughs(root)

    def test_missing_source_fails_closed(self):
        with tempfile.TemporaryDirectory() as root:
            source, _, _ = self.fixture(root)
            source.unlink()
            with self.assertRaisesRegex(ValueError, "missing walkthrough source"):
                audit_walkthroughs(root)

    def test_unknown_frame_field_never_passes(self):
        with tempfile.TemporaryDirectory() as root:
            _, packet, doc = self.fixture(root)
            doc["items"][0]["proposed_practice_walkthrough"]["frames"][0]["correct_index"] = 0
            self.write(packet, doc)
            report = audit_walkthroughs(root)
            self.assertEqual(report.get("valid_draft_walkthroughs", 0), 0)
            self.assertEqual(report["issues"], [
                {"id": "example-1", "reason": "invalid_or_authorized_walkthrough"}])
            self.assertIs(report["publication_authorized"], False)


if __name__ == "__main__":
    unittest.main()
