import gzip
import json
import tempfile
import unittest
from pathlib import Path

from app.services.question_release import digest
from scripts.audit_visual_intake import DSA_TRACE, DSA_WORKBOOK, audit_dsa_workbook, blob_hash


class DsaWorkbookVisualAudit(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)
        self.rows = [{"id": "a", "skill_id": "dsa.binary_search", "question_type": "coding",
                      "trust_state": "UNVERIFIED", "serving_state": "UNPUBLISHED", "correct_answer": "source"},
                     {"id": "b", "skill_id": "dsa.not_a_graph_skill", "question_type": "coding",
                      "trust_state": "UNVERIFIED", "serving_state": "UNPUBLISHED", "correct_answer": "other"}]
        doc = {"status": "DRAFT_UNVERIFIED_UNPUBLISHED", "question_count": len(self.rows), "questions": self.rows}
        source = self.root / DSA_WORKBOOK
        source.parent.mkdir(parents=True)
        raw = json.dumps(doc).encode()
        source.write_bytes(raw)
        self.trace = self.root / DSA_TRACE
        self.trace.parent.mkdir(parents=True)
        def identity(q):
            return {"id": q["id"], "source": DSA_WORKBOOK.as_posix(), "source_blob": blob_hash(raw), "source_sha256": digest(q)}
        frame = {"layout": "array", "cells": [{"label": "Input", "value": "1"}], "caption": "Authored example"}
        proposal = {"version": "practice-walkthrough-v1", "review_status": "UNVERIFIED", "title": "Draft",
                    "answer": "fixture output", "complexity": None, "frames": [frame, frame]}
        self.packet = {"publication_authorized": False,
                       "items": [{**identity(self.rows[0]), "execution_verified": False, "proposed_practice_walkthrough": proposal}],
                       "blocked": [{**identity(self.rows[1]), "reason": "no callable fixture"}]}
        self.write_packet()

    def write_packet(self):
        self.trace.write_bytes(gzip.compress(json.dumps(self.packet).encode()))

    def test_reconciles_exact_source_and_shape_without_granting_credit(self):
        report = audit_dsa_workbook(self.root)
        self.assertEqual(report["source_digest_matches"], 2)
        self.assertEqual(report["draft_trace_items"], 1)
        self.assertEqual(report["blocked_items"], 1)
        self.assertEqual(report["walkthrough_shape_only"], {"valid_shape": 1, "literal_source_answer_match": 0})
        self.assertEqual(report["skill_review_only"]["exact_graph_skill"], 1)
        self.assertEqual(report["execution_verified"], 0)
        self.assertFalse(report["publication_authorized"])
        self.assertNotIn("fixture output", json.dumps(report))

    def test_fails_closed_for_mismatch_duplicate_coverage_and_claims(self):
        for mutate, message in ((lambda p: p["items"][0].update(source_sha256="bad"), "identity mismatch"),
                                (lambda p: p["blocked"].clear(), "Missing DSA trace disposition"),
                                (lambda p: p["blocked"].append(p["blocked"][0]), "Duplicate"),
                                (lambda p: p["items"][0].update(execution_verified=True), "observed execution"),
                                (lambda p: p.update(publication_authorized=True), "authorization")):
            original = json.loads(json.dumps(self.packet))
            mutate(self.packet)
            self.write_packet()
            with self.assertRaisesRegex(ValueError, message):
                audit_dsa_workbook(self.root)
            self.packet = original

    def test_invalid_visual_shape_is_distinct_from_valid_source_identity(self):
        self.packet["items"][0]["proposed_practice_walkthrough"]["frames"] = []
        self.write_packet()
        result = audit_dsa_workbook(self.root)
        self.assertEqual(result["source_digest_matches"], 2)
        self.assertEqual(result["walkthrough_shape_only"]["invalid_shape"], 1)
