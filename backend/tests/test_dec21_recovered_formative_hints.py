"""Recovered literal hint guard and exact visual-slot correspondence."""
import unittest
from copy import deepcopy
from app.content.curriculum.kinetic_intake import load_kinetic_intake
from app.content.lesson_player_adapter import adapt_for_lesson_player
from app.content.lesson_public import public_lesson_content
from app.services.formative_hints import formative_hint_indices, formative_hint_ladder
from app.services.practice_visuals import practice_visuals


class RecoveredFormativeHints(unittest.TestCase):
    def test_literal_answer_explanation_declaration_and_duplicates_removed(self):
        q = {"options": ["Yes", "No"], "correct_index": 0,
             "explanation": "Compare the totals.",
             "hints": ["Use the base.", " YES! ", "compare the totals.",
                       "Use the base!", "Correct answer: A.", "Check the denominator."]}
        original = deepcopy(q)
        self.assertEqual(formative_hint_indices(q), [0, 5])
        self.assertEqual(formative_hint_ladder(q), ["Use the base.", "Check the denominator."])
        self.assertEqual(q, original)

    def test_filtered_hints_keep_their_original_visual_indices(self):
        q = {"format": "single", "assessment_only": False, "trust_status": "TRUSTED",
             "serving_status": "PUBLISHED", "options": ["2", "3"], "correct_index": 0,
             "hints": ["2", "Check parity.", "Check parity!", "Use division."]}
        frames = [{"layout": "relation", "caption": "Frame " + str(i),
                   "cells": [{"label": "Index", "value": str(i)}]} for i in range(4)]
        q["practice_visuals"] = {"version": "practice-visual-v2", "review_status": "HUMAN_REVIEWED",
                                 "neutral": [frames[0]], "hints": [[f] for f in frames],
                                 "solution": None, "solution_sequence": [frames[0]]}
        indices = formative_hint_indices(q)
        self.assertEqual(indices, [1, 3])
        projection = practice_visuals(q, hints_used=1, answered=False, hint_indices=indices)
        self.assertEqual(projection["hints"], [frames[1]])
        self.assertNotIn("solution_sequence", projection)
        self.assertEqual(practice_visuals(q, hints_used=2, answered=False, hint_indices=indices)["hints"],
                         [frames[1], frames[3]])

    def test_actual_kinetic_formative_questions_keep_useful_hints(self):
        count = 0
        for slug, source in load_kinetic_intake().items():
            practice = source.get("interactive_practice", [])
            public = public_lesson_content(adapt_for_lesson_player(source, slug))
            steps = [s for s in public["steps"] if s["step_type"] == "practice"]
            self.assertEqual(len(steps), len(practice))
            for q, step in zip(practice, steps):
                self.assertTrue(formative_hint_ladder(q), slug)
                self.assertEqual(step["hints"], formative_hint_ladder(q))
                self.assertNotIn("correct_index", step)
                self.assertNotIn("explanation", step)
                count += 1
        self.assertGreaterEqual(count, 2394)


if __name__ == "__main__":
    unittest.main()
