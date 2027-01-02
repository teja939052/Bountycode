"""Release and operator family checks share one canonical choice contract."""
from copy import deepcopy
from unittest import TestCase
from unittest.mock import patch

from app.services.question_release import (digest, exact_choice_family,
    family_publication_blocker, normalize_question, resolve_release)
from app.services.lesson_choice_exposure import choice_fingerprints, lesson_choice_exposure_blocker
from scripts.release_preflight import scan_bank


def item(**fields):
    return {"id": "release-choice-fixture", "type": "mcq", "topic": "arithmetic",
            "difficulty": "easy", "question": "What is 2 + 2?", "options": ["3", "4"],
            "correct_index": 1, **fields}


def release(raw):
    return resolve_release(raw, {"question_id": raw["id"], "trust_status": "TRUSTED",
        "serving_status": "PUBLISHED", "is_active": True, "content_hash": digest(raw),
        "content_version": "fixture-v1", "canonical_skill_id": "coding.variables",
        "estimated_minutes": 2})


class ChoiceBoundaryTests(TestCase):
    def test_placeholders_cannot_resolve_even_with_matching_published_metadata(self):
        for options in (["Option 1", "Choice 2"],
                        [{"text": "  Option 1", "is_correct": False},
                         {"text": "choice 2", "is_correct": True}]):
            raw = item(options=options)
            original = deepcopy(raw)
            with self.subTest(options=options):
                with self.assertRaisesRegex(ValueError, "placeholder choices"):
                    normalize_question(raw)
                self.assertIsNone(release(raw))
                report = scan_bank("fixture", [raw])["items"][0]
                self.assertTrue(report["placeholder_choice_blocker"])
                self.assertFalse(report["publication_authorized"])
                self.assertEqual(raw, original)

    def test_real_choices_still_resolve_without_altering_content_identity(self):
        raw = item()
        self.assertEqual(release(raw)["correct_index"], 1)
        self.assertEqual(raw, item())

    def test_source_representations_and_transport_line_endings_share_family(self):
        authored = {"text": "Consider:\r\n  x = 1", "options": [{"text": "A"}, {"text": "B"}]}
        raw = item(question="Consider:\n  x = 1", options=["B", "A"])
        fingerprint = exact_choice_family(raw)
        self.assertEqual(exact_choice_family(authored), fingerprint)
        self.assertEqual(set(choice_fingerprints(authored)), {fingerprint})
        self.assertEqual(scan_bank("fixture", [raw])["items"][0]["choice_fingerprint"], fingerprint)
        from scripts.content_allocation import _choice_family
        self.assertEqual(_choice_family({"content": authored}), fingerprint)
        with patch("app.services.lesson_choice_exposure.lesson_choice_fingerprints", return_value={fingerprint}):
            self.assertIsNotNone(lesson_choice_exposure_blocker({**raw, "assessment_only": True}))
        mapping = {"review_status": "HUMAN_REVIEWED", "family": "synthetic", "version": "fixture-v1",
                   "components": ["coding.variables.assignment"]}
        independent = {**raw, "assessment_only": True, "skill_id": "coding.variables", "cognitive_mapping": mapping}
        self.assertIn("Exact choice family overlaps", family_publication_blocker(independent, [{**authored, "id": "other"}]))

    def test_case_and_indentation_remain_distinct(self):
        raw = item(question="Consider:\n  x = 1")
        base = exact_choice_family(raw)
        self.assertNotEqual(base, exact_choice_family({**raw, "question": "Consider:\n x = 1"}))
        self.assertNotEqual(base, exact_choice_family({**raw, "question": "Consider:\n  X = 1"}))
        self.assertNotEqual(base, exact_choice_family({**raw, "options": ["3", "Four"]}))

    def test_reserved_exact_aliases_cannot_claim_different_or_missing_families(self):
        mapping = {"review_status": "HUMAN_REVIEWED", "family": "first", "version": "fixture-v1",
                   "components": ["coding.variables.assignment"]}
        reserved = item(assessment_only=True, skill_id="coding.variables", cognitive_mapping=mapping)
        other = {**reserved, "id": "other", "options": list(reversed(reserved["options"]))}
        self.assertIsNone(family_publication_blocker(reserved, [other]))
        other["cognitive_mapping"] = {**mapping, "family": "alias"}
        self.assertIn("one reviewed family", family_publication_blocker(reserved, [other]))
        other.pop("cognitive_mapping")
        self.assertIn("one reviewed family", family_publication_blocker(reserved, [other]))

    def test_exact_exposure_survives_new_release_identity_and_later_activity(self):
        from app.services.cognitive_evidence import (record_exposure, observed_exposure_keys,
            observed_families, family_available)
        mapping = {"review_status": "HUMAN_REVIEWED", "family": "first", "version": "fixture-v1",
                   "components": ["coding.variables.assignment"]}
        exposed = item(skill_id="coding.variables", cognitive_mapping=mapping)
        alias = {**exposed, "id": "new-id", "options": list(reversed(exposed["options"])),
                 "cognitive_mapping": {**mapping, "family": "different-label"}}
        state = record_exposure({}, exposed)
        state = record_exposure(state, item(question="Different question?"))
        self.assertEqual(observed_families([state]), {"first"})
        self.assertFalse(family_available(alias, observed_exposure_keys([state])))
        self.assertTrue(family_available({**alias, "question": "Unseen variant?"}, observed_exposure_keys([state])))
        self.assertNotIn(exposed["question"], str(state))
        self.assertNotIn("correct_index", str(state))
