"""Public visual sequence regression; no real source approved by these fixtures."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts.export_public_content import approved_rows, project_question, validate_projection, pack
from scripts.verify_public_content_release import verify_items
from scripts.export_topic_index import build_index


class PublicVisualSequenceTest(unittest.TestCase):
    def setUp(self):
        self.first = {"layout": "relation", "caption": "Initial input",
                      "cells": [{"label": "x", "value": "1"}]}
        self.second = {**self.first, "caption": "Second input view",
                       "visual": {"kind": "coordinates", "x": 1, "y": 0, "extent": 2}}
        self.secret = {**self.first, "caption": "Private explanation"}
        self.resolved = {"id": "fixture", "version": "1", "format": "single",
                         "question": "Question", "skill_id": "coding.variables",
                         "options": ["one", "two"], "difficulty": "easy",
                         "assessment_only": False, "trust_status": "TRUSTED",
                         "serving_status": "PUBLISHED", "hints": ["Hint"],
                         "practice_visuals": {"version": "practice-visual-v2",
                             "review_status": "HUMAN_REVIEWED", "neutral": [self.first, self.second],
                             "hints": [[self.secret]], "solution": None,
                             "solution_sequence": [self.secret]}}
        self.raw = {"assessment_only": False}
        self.approval = {"kind": "question", "id": "fixture", "version": "1",
                         "distribution": "FREE_PUBLIC_FORMATIVE", "decision": "APPROVED",
                         "reviewer": "synthetic test reviewer", "reviewed_at": "test",
                         "review_evidence": "synthetic fixture only", "source_sha256": "a"*64,
                         "neutral_sequence_approved": True}

    def test_explicit_sequence_opt_in_is_distinct_from_legacy_approval(self):
        old = project_question(self.raw, self.resolved, {})
        self.assertNotIn("neutral_sequence", old)
        rows = approved_rows({"schema_version": 1, "approvals": [self.approval]})
        item = project_question(self.raw, self.resolved, rows[("question", "fixture")])
        self.assertEqual(item["neutral_sequence"], [self.first, self.second])
        self.assertNotIn("Private explanation", str(item))
        validate_projection(item)

    def test_invalid_approval_flag(self):
        for flag in ("true", 1, None):
            with self.assertRaises(ValueError):
                approved_rows({"schema_version": 1, "approvals": [{**self.approval,
                              "neutral_sequence_approved": flag}]})

    def test_unreviewed_or_reserved_source_fails_opt_in(self):
        raw = deepcopy(self.resolved)
        raw["practice_visuals"]["review_status"] = "UNVERIFIED"
        with self.assertRaises(ValueError):
            project_question(self.raw, raw, self.approval)
        with self.assertRaises(ValueError):
            project_question({"assessment_only": True}, self.resolved, self.approval)

    def test_sink_rejects_private_and_invalid_geometry(self):
        item = project_question(self.raw, self.resolved, self.approval)
        for bad in [{**item, "solution_sequence": [self.secret]},
                    {**item, "hints": ["private"]},
                    {**item, "neutral_sequence": [self.second]},
                    {**item, "neutral_sequence": [self.first]*17},
                    {**item, "neutral_sequence": [self.first, {**self.second,
                        "visual": {**self.second["visual"], "x": 3}}]},
                    {**item, "neutral_sequence": [self.first, {**self.second,
                        "cells": [{"label": "x", "value": "1", "correct_index": 0}]}]}]:
            with self.assertRaises(ValueError):
                validate_projection(bad)

    def test_scale_visual_pack_with_exact_verification(self):
        # Synthetic content exercises full scale without publishing any draft.
        from app.services.skill_taxonomy import all_canonical_ids
        skills = sorted(all_canonical_ids())
        item = project_question(self.raw, self.resolved, self.approval)
        coding = project_question(self.raw, {**self.resolved, "format": "code"}, self.approval)
        questions = [{**(item if i % 2 else coding), "id": f"fixture.q{i}", "skill_id": skills[i % len(skills)]}
                     for i in range(10000)]
        phases = ("feel", "discover", "predict", "build", "break", "transfer", "return")
        lesson = {"kind": "lesson", "id": "fixture.l", "version": "1", "title": "Example",
                  "skill_id": skills[0], "mode": "public_formative_read_only",
                  "objective": "Learn", "theme": "iris",
                  "scenes": [{"phase": p, "title": p, "narration": "Example"} for p in phases]}
        lesson["scenes"][2].update(prompt="Predict", options=["1", "2"])
        artifacts = questions + [{**lesson, "id": f"fixture.l{i}", "skill_id": skills[i % len(skills)]}
                                 for i in range(2000)]
        with TemporaryDirectory() as tmp:
            directory = Path(tmp) / "content"
            pack(artifacts, directory, topic_index=build_index())
            report = verify_items(artifacts, directory, min_questions=10000, min_lessons=2000, min_visual_percent=100)
            self.assertEqual(report["manifest_count"], 12000)
            self.assertFalse(report["release_authorized"])
            self.assertEqual(report["questions_with_neutral_visual"], 10000)
            self.assertEqual(report["sequence_questions"], 10000)
            self.assertEqual(report["coding_questions"], 5000)
            self.assertLessEqual(report["files"], 18000)


    def test_visual_coverage_gate_rejects_missing_visual_before_pack_read(self):
        from scripts.verify_public_content_release import InsufficientVisualCoverage
        item = project_question(self.raw, self.resolved, {})
        item.pop("neutral")
        with self.assertRaises(InsufficientVisualCoverage) as error:
            verify_items([item, self.lesson()], Path("/unused"), min_questions=1, min_lessons=1,
                         min_visual_percent=100)
        self.assertEqual(error.exception.report["missing_visual_questions"], 1)

    def lesson(self):
        phases = ("feel","discover","predict","build","break","transfer","return")
        scenes = [{"phase": p, "title": p, "narration": "Example"} for p in phases]
        scenes[2].update(prompt="Predict", options=["1","2"])
        return {"kind":"lesson","id":"fixture.l","version":"1","title":"Example","skill_id":"coding.variables","mode":"public_formative_read_only","objective":"Learn","theme":"iris","scenes":scenes}

    def test_code_sequence_and_boundary(self):
        item = project_question(self.raw, {**self.resolved, "format": "code"}, self.approval)
        self.assertEqual(item["format"], "code")
        self.assertNotIn("options", item)
        self.assertEqual(item["neutral_sequence"], [self.first, self.second])
        self.assertNotIn("Private explanation", str(item))
        validate_projection(item)
        for patch in ({"hidden_tests": []}, {"options": ["a","b"]}, {"solution": {}},
                      {"neutral_sequence": [self.first, {**self.second,"answer": 1}]}):
            with self.assertRaises(ValueError):
                validate_projection({**item, **patch})

    def test_solution_sequence_is_attempt_bound(self):
        from app.services.practice_visuals import practice_visuals
        before = practice_visuals(self.resolved, hints_used=0, answered=False)
        self.assertNotIn("solution_sequence", before)
        self.assertEqual(before["hint_sequences"], [])
        self.assertNotIn("Private explanation", str(before))
        unlocked = practice_visuals(self.resolved, hints_used=1, answered=False)
        self.assertEqual(unlocked["hint_sequences"], [[self.secret]])
        self.assertNotIn("solution_sequence", unlocked)
        answered = practice_visuals(self.resolved, hints_used=1, answered=True)
        self.assertEqual(answered["solution_sequence"], [self.secret])

    def test_exported_pack_served_over_local_http(self):
        """Exercise real exporter bytes against JS hash validation, not hand-made DTOs."""
        import shutil
        import subprocess
        if not shutil.which("node"):
            self.skipTest("Node is required for the CDN interoperability check")
        choice = project_question(self.raw, self.resolved, self.approval)
        code = project_question(self.raw, {**self.resolved, "format":"code","id":"fixture.code"}, self.approval)
        with TemporaryDirectory() as tmp:
            directory = Path(tmp) / "content"
            items = [choice, code, self.lesson()]
            pack(items, directory, topic_index=build_index())
            self.assertEqual(verify_items(items, directory, min_visual_percent=100, require_topics=True)["status"], "PASS")
            script = Path(__file__).resolve().parents[2] / "frontend/scripts/verify-combined-question-preview.mjs"
            result = subprocess.run(["node", str(script), str(directory)], capture_output=True, text=True, timeout=20)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("both preview contracts passed", result.stdout)
