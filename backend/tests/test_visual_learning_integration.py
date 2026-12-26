"""Regression checks over the actual private intake and public projection boundaries."""
from copy import deepcopy
from types import SimpleNamespace
import json
import unittest

from app.content.curriculum.kinetic_intake import load_kinetic_intake
from app.content.curriculum.mission_rollout import MANIFESTS, validate_rollout
from app.content.lesson_example_visual import example_visual, valid_example_visual
from app.content.lesson_player_adapter import adapt_for_lesson_player
from app.content.lesson_public import public_lesson_content
from app.services.practice_visuals import practice_visuals
from app.services.practice_walkthrough import practice_review, validate_walkthrough
from scripts.audit_visual_intake import audit


class VisualLearningIntegrationTest(unittest.TestCase):
    def test_actual_private_question_packets(self):
        report = audit()
        self.assertEqual(report["items"], 10000)
        self.assertEqual(report["source_files_checked"], 254)
        self.assertEqual(report["issues"], [])
        self.assertFalse(report["publication_authorized"])

    def test_source_bound_groups_and_worked_examples(self):
        records = load_kinetic_intake()
        groups = validate_rollout(records, {k: json.loads(p.read_text(encoding="utf-8"))
                                           for k, p in MANIFESTS.items()})
        self.assertEqual(len(groups), 400)
        self.assertEqual(len({slug for group in groups.values() for slug in group}), 2000)
        for slug, raw in records.items():
            model = example_visual(raw)
            if model is not None:
                self.assertTrue(valid_example_visual(model), slug)
                self.assertIs(model["execution_verified"], False)
            public = public_lesson_content(adapt_for_lesson_player(raw, slug))
            for step in public["steps"]:
                if "example_visual" in step:
                    self.assertEqual(step["step_type"], "explain")
                    self.assertEqual(step["step_id"], slug + ":example")
            for question in public["assessment"]["questions"]:
                self.assertNotIn("correct_index", question)
                self.assertNotIn("explanation", question)
                self.assertNotIn("example_visual", question)

    def test_answer_bearing_material_requires_accepted_persisted_attempt(self):
        frame = {"layout": "array", "caption": "Input", "cells": [{"label": "0", "value": "1"}]}
        solution = {**frame, "caption": "Private answer"}
        q = {"format": "single", "assessment_only": False, "trust_status": "TRUSTED",
             "serving_status": "PUBLISHED", "options": ["1", "2"], "correct_index": 1,
             "hints": ["Look at the input"],
             "practice_visuals": {"version": "practice-visual-v2", "review_status": "HUMAN_REVIEWED",
                 "neutral": [frame], "hints": [[frame]], "solution": None, "solution_sequence": [solution]},
             "practice_walkthrough": {"version": "practice-walkthrough-v1", "review_status": "HUMAN_REVIEWED",
                 "title": "Trace", "answer": "2", "frames": [frame, solution], "complexity": None}}
        before = practice_visuals(q, hints_used=1, answered=False)
        self.assertNotIn("solution_sequence", before)
        self.assertIsNone(practice_review(q, SimpleNamespace(completed=False)))
        row = SimpleNamespace(completed=True, content_version="v1", step_results={
            "verdict": {"status": "accepted", "correct": True},
            "submission": {"operation_id": "operation", "option_id": "1"}})
        q["version"] = "v1"
        self.assertIn("walkthrough", practice_review(q, row))
        self.assertIn("solution_sequence", practice_visuals(q, hints_used=1, answered=True))
        row.content_version = "old"
        self.assertIsNone(practice_review(q, row))
        q["practice_visuals"]["review_status"] = "UNVERIFIED"
        self.assertIsNone(practice_visuals(q, hints_used=1, answered=True))
        invalid = deepcopy(q["practice_walkthrough"])
        invalid["frames"][0]["correct_index"] = 1
        self.assertIsNone(validate_walkthrough(invalid, "2"))

    def test_checkpoint_preview_is_safe_and_release_gated(self):
        from app.content.curriculum.checkpoint_preview import checkpoint_preview
        from app.content.curriculum.mission_rollout import checkpoint_groups
        records = load_kinetic_intake()
        group = next(iter(checkpoint_groups().values()))
        self.assertIsNone(checkpoint_preview(group[-1], records.get, preview=False))
        preview = checkpoint_preview(group[-1], records.get, preview=True)
        self.assertTrue(preview["preview_only"])
        self.assertEqual(len(preview["modules"]), 5)
        self.assertEqual([m["lesson_id"] for m in preview["modules"]], list(group))
        for module in preview["modules"]:
            for question in module["questions"]:
                self.assertEqual(set(question), {"prompt", "options"})
        self.assertIsNone(checkpoint_preview(group[-1], lambda _: None, preview=True))

    def test_example_does_not_claim_execution(self):
        raw = {"slug": "kinetic.test", "lesson_id": "kinetic.test", "planning_id": "p",
               "worked_example": {"problem": "Array [1, 2]", "explanation": "1 + 2 = 3."}}
        model = example_visual(raw)
        self.assertTrue(valid_example_visual(model))
        self.assertFalse(valid_example_visual({**model, "execution_verified": True}))
        self.assertIsNone(example_visual({**raw, "planning_id": None}))


if __name__ == "__main__":
    unittest.main()
