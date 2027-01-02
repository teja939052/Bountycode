"""Public content projection for the lesson runtime.

The authoring/runtime objects retain grading material. Never mutate them when
building the student response. This is a narrow structured-field boundary,
not a semantic review of authored prose or arbitrary simulation programs.
"""
from typing import Any

# Explicit grading fields must not cross the pre-attempt content boundary.
_PRIVATE_KEYS = frozenset({
    "answer", "answers", "correct", "correct_index", "correct_answer",
    "correct_order", "correct_option_id", "correct_option_ids",
    "expected_assignment", "expected_output", "expected_result", "expected_query",
    "schema_ddl", "seed_inserts", "formative_sql_labs", "expected_answer",
    "hidden_testcases", "hidden_test_cases", "private_data",
    "solution", "solutions", "private_solution", "private_solutions", "answer_key", "grading_key",
    "misconception_feedback", "fix_steps", "correctIndex", "tests",
    "correctAnswer", "correctOrder", "hiddenTests", "hiddenTestCases",
    "expected_failure", "reference_solution", "deterministic_answer_key", "correct_answers", "answer_keys", "private_tests", "grading", "is_correct", "isCorrect", "test_cases", "rubric", "correct_option", "expected_value",
})


def _redact(value: Any, sensitive: bool = False) -> Any:
    if isinstance(value, dict):
        step_type = value.get("step_type")
        legacy_type = value.get("type")
        sensitive = (sensitive or value.get("scored") is True or
                     (isinstance(step_type, str) and step_type in {
                         "predict", "predict_output", "assessment", "mastery", "retrieve",
                         "transfer", "debug", "build", "code_lab", "sql_lab", "practice",
                     }) or (isinstance(legacy_type, str) and legacy_type in {"quiz", "exercise"}))
        return {
            key: _redact(child, sensitive or key == "assessment")
            for key, child in value.items()
            if key not in _PRIVATE_KEYS and not (sensitive and key == "expected")
            # Legacy lessons use this field for a count. Never expose actual
            # test cases if a producer supplies a list or object instead.
            and (key != "hidden_tests" or (type(child) is int and child >= 0))
        }
    if isinstance(value, list):
        return [_redact(child, sensitive) for child in value]
    return value


def public_lesson_content(lesson: dict[str, Any]) -> dict[str, Any]:
    """Copy public teaching data without structured pre-attempt answer keys.

    Legacy authored steps may contain explanations and repair material written
    for post-attempt feedback. Withhold these on any step carrying an answer,
    choices, a grading task, or repair steps. Keep ordinary teaching prose.
    Public test examples and opaque assessment references remain compatible
    with the existing renderer. Their authorship still requires review.
    """
    public = _redact(lesson)
    for original, step in zip(lesson.get("steps", []), public.get("steps", [])):
        if not isinstance(original, dict) or not isinstance(step, dict):
            continue
        if (
            original.get("type") in {"quiz", "exercise"}
            or "answer" in original
            or original.get("options")
            or original.get("test_cases")
            or original.get("expected_assignment")
            or original.get("correct_index") is not None
            or original.get("fix_steps")
            or original.get("step_type") in {
                "predict", "predict_output", "assessment", "mastery",
                "retrieve", "transfer", "debug", "build", "code_lab", "sql_lab",
                "practice",
            }
        ):
            step.pop("explanation", None)
            step.pop("repair_steps", None)
            step.pop("example_visual", None)
        if "example_visual" in step:
            from app.content.lesson_example_visual import valid_example_visual
            slug = lesson.get("slug")
            if (not isinstance(slug, str) or not slug.startswith("kinetic.")
                    or original.get("step_id") != slug + ":example"
                    or original.get("step_type") != "explain"
                    or not valid_example_visual(original.get("example_visual"))):
                step.pop("example_visual", None)
    assessment = public.get("assessment")
    questions = assessment.get("questions", []) if isinstance(assessment, dict) else assessment
    if isinstance(questions, list):
        for question in questions:
            if isinstance(question, dict):
                for key in ("explanation", "hints", "hint", "repair_steps", "feedback", "code", "example", "content", "tip", "formula", "expected_output", "example_visual"):
                    question.pop(key, None)
    return public
