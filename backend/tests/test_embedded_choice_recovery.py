"""Lesson source audit distinguishes exposed practice/checks from independent evidence."""
from unittest import TestCase
from unittest.mock import patch

from app.scripts.audit_learning_release import embedded_choice_evidence, inspect_journey_projection, summarize_journey
from app.content.lesson_player_adapter import adapt_for_lesson_player
from app.content.lesson_public import public_lesson_content
from app.services.lesson_choice_exposure import (
    choice_fingerprints, lesson_choice_fingerprints, lesson_choice_exposure_blocker,
)


class EmbeddedChoiceEvidenceTests(TestCase):
    def test_authored_choice_fingerprints_cover_every_known_cross_role_overlap(self):
        from app.content.curriculum.registry import LESSON_REGISTRY
        evidence = embedded_choice_evidence(LESSON_REGISTRY.items())
        overlaps = evidence["cross_role_exact_choice_families"]
        self.assertEqual(len(overlaps), 145)
        self.assertFalse(any(owner["lesson_id"] == "dsa_linked_list_01"
                             for owners in overlaps.values() for owner in owners))
        self.assertTrue(set(overlaps).issubset(lesson_choice_fingerprints()))
        sample = next(iter(overlaps.values()))[0]
        raw = LESSON_REGISTRY[sample["lesson_id"]][sample["role"]]
        choices = raw["questions"] if isinstance(raw, dict) else raw
        choice = choices[sample["index"]]
        self.assertIsNotNone(lesson_choice_exposure_blocker({**choice, "assessment_only": True}))
        self.assertIsNone(lesson_choice_exposure_blocker(choice))

    def test_nested_and_reordered_choices_share_one_fingerprint(self):
        first = {"prompt": "Choose", "options": [{"text": "A"}, {"text": "B"}]}
        second = {"question": "Choose", "options": ["B", "A"]}
        self.assertEqual(set(choice_fingerprints(first)), set(choice_fingerprints({"nested": [second]})))
    def test_missing_inventory_fails_closed_only_for_independent_choices(self):
        choice = {"question": "Choose", "options": ["A", "B"]}
        with patch("app.services.lesson_choice_exposure.lesson_choice_fingerprints", side_effect=OSError):
            self.assertIsNotNone(lesson_choice_exposure_blocker({**choice, "assessment_only": True}))
            self.assertIsNone(lesson_choice_exposure_blocker(choice))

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

    def test_actual_lesson_adapter_exposes_check_as_formative_only(self):
        lesson = {"lesson_id": "kinetic.test", "skill_id": "coding.variables",
                  "concept_explanation": {"text": "A variable holds state."},
                  "interactive_practice": [{"id": "practice", "question": "Choose a variable",
                    "options": ["x", "5"], "correct_index": 0, "hints": ["Look for a name."]}],
                  "assessment": [{"id": "check", "question": "Choose a name",
                    "options": ["sum", "3"], "correct_index": 0, "explanation": "Private feedback",
                    "hints": ["Private hint"]}]}
        adapted = adapt_for_lesson_player(lesson, "kinetic.test")
        self.assertEqual(adapted["mode"], "formative")
        public = public_lesson_content(adapted)
        self.assertNotIn("correct_index", public["assessment"]["questions"][0])
        self.assertNotIn("hints", public["assessment"]["questions"][0])
        self.assertNotIn("Private feedback", str(public))
        journey = inspect_journey_projection(lesson, public)
        self.assertEqual(journey["embedded_check_role"], "FORMATIVE_ONLY")
        self.assertEqual(journey["formative_quiz_steps"], 1)
        self.assertTrue(journey["formative_quiz_hints_present"])
        self.assertEqual(journey["runtime_evidence"]["release"], "NOT_CERTIFIED")
        result = summarize_journey([{"journey_projection": journey}, {"journey_projection": None}])
        self.assertEqual(result["projected_lesson_rows"], 1)
        self.assertEqual(result["projection_rejected_or_missing"], 1)
        self.assertEqual(result["independent_assessment_certified_by_source_audit"], 0)

    def test_comparison_contract_and_prediction_are_structural_not_browser_certification(self):
        public = {"steps": [{"step_id": "example", "step_type": "explain", "content": "Example",
                            "teaching_cases": [{"label": "A"}, {"label": "B"}]},
                           {"step_id": "prediction", "step_type": "predict_output"}]}
        result = inspect_journey_projection({}, public)
        self.assertTrue(result["multiple_teaching_cases_present"])
        self.assertTrue(result["explicit_prediction_step_present"])
        self.assertEqual(result["runtime_evidence"]["browser_interaction_and_compare"],
                         "NOT_EXECUTED_BY_SOURCE_AUDIT")
        self.assertFalse(result["source_srs_cards_present"])
        self.assertEqual(result["embedded_check_role"], "ABSENT")
