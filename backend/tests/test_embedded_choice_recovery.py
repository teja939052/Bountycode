"""Lesson source audit must reject repeated independent identity/family."""
from unittest import TestCase

from app.scripts.audit_learning_release import embedded_choice_evidence


class EmbeddedChoiceEvidenceTests(TestCase):
    def test_cross_role_option_reordering_is_detected_without_keys(self):
        formative = {"id": "q-f", "question": "Pick the invariant", "options": ["A", "B"], "correct_index": 1}
        assessment = dict(formative, id="q-a", options=["B", "A"], correct_index=0)
        evidence = embedded_choice_evidence([
            ("lesson-a", {"interactive_practice": [formative]}),
            ("lesson-b", {"assessment": [assessment]}),
        ])
        self.assertEqual(evidence["distinct_question_ids"], 2)
        self.assertEqual(evidence["affected_assessment_lesson_ids"], ["lesson-b"])
        families = evidence["cross_role_exact_choice_families"]
        self.assertEqual(len(families), 1)
        self.assertTrue(all("correct_index" not in r and "options" not in r for rows in families.values() for r in rows))
        self.assertFalse(evidence["publication_authorized"])

    def test_repeated_identity_and_missing_identity_remain_visible(self):
        q = {"id": "same", "question": "What changes?", "options": ["X", "Y"]}
        evidence = embedded_choice_evidence([
            ("a", {"assessment": [q, {"question": "Other", "options": ["Y", "Z"]}]}),
            ("b", {"assessment": [q]}),
        ])
        self.assertEqual(evidence["missing_question_ids"], 1)
        self.assertEqual(len(evidence["repeated_question_ids"]["same"]), 2)
        self.assertEqual(evidence["cross_role_exact_choice_families"], {})
