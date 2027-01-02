"""Assessment grading rejects coerced and malformed multiple-choice keys."""

from unittest import TestCase

from app.services.lesson_assessment import grade_question


def question(**fields):
    value = {"type": "mcq", "prompt": "Pick the second option.",
             "options": ["first", "second"], "correct_index": 1}
    value.update(fields)
    return value


class LessonAssessmentTests(TestCase):
    def test_mcq_accepts_integer_index_and_integer_string(self):
        self.assertIs(grade_question(question(), 1)["correct"], True)
        self.assertIs(grade_question(question(), "1")["correct"], True)


    def test_mcq_rejects_boolean_and_fractional_answers_without_coercion(self):
        for answer in (True, False, 1.0, 1.5, "1.0", [1], None):
            with self.subTest(answer=answer):
                self.assertIs(grade_question(question(), answer)["correct"], False)


    def test_mcq_rejects_boolean_string_and_out_of_range_server_keys(self):
        for key in (True, "1", -1, 2, None):
            with self.subTest(key=key):
                result = grade_question(question(correct_index=key), "1")
                self.assertIs(result["correct"], False)
                self.assertIn("valid answer key", result["explanation"])


    def test_mcq_rejects_missing_or_malformed_options(self):
        for options in (None, [], ["only"], "first,second"):
            with self.subTest(options=options):
                result = grade_question(question(options=options), "1")
                self.assertIs(result["correct"], False)
                self.assertIn("valid answer key", result["explanation"])

    def test_order_grading_rejects_boolean_fractional_and_malformed_keys(self):
        question = {"type": "order_steps", "correct_order": [2, 0, 1]}
        self.assertIs(grade_question(question, [2, 0, 1])["correct"], True)
        self.assertIs(grade_question(question, ["2", "0", "1"])["correct"], True)
        for answer in ([2, True, 1], [2, 0.0, 1], "2,0,1", None):
            with self.subTest(answer=answer):
                self.assertIs(grade_question(question, answer)["correct"], False)
        for key in ([2, True, 1], [2, 1.0, 0], [1, 1], [], None):
            with self.subTest(key=key):
                self.assertIs(grade_question({"type": "order_steps", "correct_order": key}, [2, 0, 1])["correct"], False)
