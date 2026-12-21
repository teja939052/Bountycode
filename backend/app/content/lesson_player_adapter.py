"""Normalize existing authored lessons for the existing formative lesson player.

Do not promote trust, invent questions, or turn a teaching result into mastery.
Raw answer keys remain server-only. Call public_lesson_content on the result.
"""
from copy import deepcopy
from typing import Any
from app.content.lesson_access import lesson_skill_id


DSA_LANGUAGES = ("c", "cpp", "python", "java")
LANGUAGE_STANDARDS = {"c": "c17", "cpp": "c++17", "python": "python3", "java": "java17"}

def project_language_lenses(lenses: Any) -> dict[str, Any]:
    """Validate and whitelist authored language teaching, not grading data."""
    if not isinstance(lenses, dict) or set(lenses) != set(DSA_LANGUAGES):
        raise ValueError("A multilingual lesson requires C, C++, Python and Java")
    result = {}
    fields = ("overview", "library", "complexity", "pitfall")
    keys = ("label", "code", "illustrative_output", "reasoning")
    reference = None
    for language in DSA_LANGUAGES:
        lens = lenses[language]
        if not isinstance(lens, dict) or lens.get("compile_standard") != LANGUAGE_STANDARDS[language]:
            raise ValueError("Invalid language standard")
        if any(not isinstance(lens.get(k), str) or not lens[k].strip() for k in fields):
            raise ValueError("Missing language-specific instruction")
        cases = lens.get("teaching_cases")
        if not isinstance(cases, list) or not 2 <= len(cases) <= 4:
            raise ValueError("Language lenses require two to four teaching cases")
        if any(not isinstance(case, dict) or any(not isinstance(case.get(k), str) or not case[k].strip()
                                                for k in keys) for case in cases):
            raise ValueError("Invalid language teaching case")
        if len({case["label"] for case in cases}) != len(cases) or len({case["code"] for case in cases}) != len(cases):
            raise ValueError("Language teaching cases must have distinct labels and code")
        contract = [(case["label"], case["illustrative_output"]) for case in cases]
        if reference is not None and contract != reference:
            raise ValueError("Language cases must share the same observable contract")
        reference = contract
        result[language] = {**{k: lens[k] for k in fields}, "compile_standard": lens["compile_standard"],
                            "teaching_cases": [{k: case[k] for k in keys} for case in cases]}
    return result

def formative_hint_ladder(item: dict) -> list[str]:
    """Deterministically omit literal answer/reveal duplicates from formative hints.

    This is a narrow text guard, not semantic verification. Keep original
    authored guidance in order. Independent assessment hints stay private.
    """
    def normalized(value):
        return " ".join(str(value or "").casefold().split()).strip(" .!?")
    options = item.get("options", [])
    key = item.get("correct_index")
    answer = normalized(options[key]) if type(key) is int and 0 <= key < len(options) else ""
    explanation = normalized(item.get("explanation"))
    seen = set()
    result = []
    for hint in item.get("hints", []):
        if not isinstance(hint, str):
            continue
        text = normalized(hint)
        if not text or text in seen or text == answer or text == explanation:
            continue
        seen.add(text)
        result.append(hint)
    return result


def _choice(item: dict, number: int, prefix: str, *, guard_hints=False) -> dict:
    options = item.get("options")
    key = item.get("correct_index")
    if not isinstance(options, list) or len(options) < 2 or type(key) is not int or not 0 <= key < len(options):
        raise ValueError("Unsupported authored choice")
    prompt = item.get("question") or item.get("prompt")
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("Missing question prompt")
    return {
        "step_id": str(item.get("id") or f"{prefix}-{number}"),
        "step_number": number, "step_type": "practice", "title": prompt,
        "prompt": prompt, "options": ["None" if x is None else str(x) for x in options],
        "correct_index": key, "explanation": item.get("explanation") or "",
        "hints": formative_hint_ladder(item) if guard_hints else [x for x in item.get("hints", []) if isinstance(x, str)],
    }

def adapt_for_lesson_player(raw: dict[str, Any], slug: str) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise ValueError("Invalid lesson")
    if isinstance(raw.get("steps"), list) and raw["steps"]:
        out = deepcopy(raw)
        out.setdefault("slug", slug)
        return out
    concept = raw.get("concept_explanation")
    if not isinstance(concept, dict) or not isinstance(concept.get("text"), str) or not concept["text"].strip():
        raise ValueError("Lesson has no compatible teaching content")
    lesson_id = str(raw.get("lesson_id") or slug)
    teaching_mode = raw.get("teaching_mode")
    if teaching_mode is not None and teaching_mode not in {"concise_explanation", "worked_example", "interactive_lab"}:
        raise ValueError("Unsupported authored teaching mode")
    steps = [{"step_id": lesson_id + ":concept", "step_number": 1,
              "step_type": "explain", "title": concept.get("title") or raw.get("title") or slug,
              "content": concept["text"], "formula": concept.get("key_formula")}]
    example = raw.get("worked_example")
    practices = raw.get("interactive_practice", [])
    prediction_indices = set()
    # Exact same-prompt exercises are predictions, not post-explanation practice.
    # Only reorder Kinetic authored lessons with a worked answer and no existing step contract.
    # This is formative sequencing, never independent evidence.
    if raw.get("planning_id") and isinstance(example, dict):
        def prompt_key(value):
            return " ".join(str(value or "").casefold().split())
        key = prompt_key(example.get("problem"))
        explanation = example.get("explanation")
        if (key and isinstance(explanation, str) and explanation.strip()
                and explanation.strip() not in concept["text"]):
            for index, item in enumerate(practices):
                if prompt_key(item.get("question") or item.get("prompt")) == key:
                    prediction_indices.add(index)
                    steps.append(_choice(item, len(steps)+1, "prediction", guard_hints=True))
    if isinstance(example, dict):
        body = example.get("explanation")
        if not isinstance(body, str):
            body = "\n".join(x for x in example.get("steps", []) if isinstance(x, str))
        if body or example.get("code"):
            steps.append({"step_id": lesson_id + ":example", "step_number": len(steps)+1,
                          "step_type": "explain", "title": example.get("title") or "Worked example",
                          "content": body, "code": example.get("code"),
                          "example": example.get("problem")})
    # Teaching cases are public, authored examples, not graded answers.
    # Do not copy arbitrary nested authoring metadata or assessment keys.
    if isinstance(example, dict) and "teaching_cases" in example:
        cases = example["teaching_cases"]
        if not isinstance(cases, list) or not 2 <= len(cases) <= 4:
            raise ValueError("Teaching cases require two to four variants")
        public_cases = []
        for case in cases:
            keys = ("label", "code", "illustrative_output", "reasoning")
            if not isinstance(case, dict) or any(
                not isinstance(case.get(key), str) or not case[key].strip()
                for key in keys
            ):
                raise ValueError("Invalid authored teaching case")
            public_cases.append({key: case[key] for key in keys})
        if len({case["label"] for case in public_cases}) != len(public_cases):
            raise ValueError("Duplicate teaching case labels")
        if len(steps) < 2 or steps[-1]["step_id"] != lesson_id + ":example":
            raise ValueError("Teaching cases require a worked example")
        steps[-1]["teaching_cases"] = public_cases
    if isinstance(example, dict) and "language_lenses" in example:
        if len(steps) < 2 or steps[-1]["step_id"] != lesson_id + ":example":
            raise ValueError("Language lenses require a worked example")
        lenses = project_language_lenses(example["language_lenses"])
        if raw.get("language") not in lenses or steps[-1].get("teaching_cases") != lenses[raw["language"]]["teaching_cases"]:
            raise ValueError("Reference teaching cases must match their language lens")
        steps[-1]["language_lenses"] = lenses
    for index, item in enumerate(practices):
        if index not in prediction_indices:
            steps.append(_choice(item, len(steps)+1, "practice", guard_hints=bool(raw.get("planning_id"))))
    if raw.get("planning_id"):
        transfer = raw.get("transfer_task")
        if isinstance(transfer, dict) and isinstance(transfer.get("problem"), str):
            steps.append({"step_id": lesson_id + ":transfer", "step_number": len(steps)+1,
                          "step_type": "explain", "title": transfer.get("title") or "Transfer",
                          "content": "Apply the mechanism in a different situation. " + transfer["problem"] +
                                     "\n\nExplain your reasoning before checking understanding. This is ungraded practice."})
    assessment = raw.get("assessment")
    questions = assessment.get("questions", []) if isinstance(assessment, dict) else assessment
    if not isinstance(questions, list) or not questions:
        raise ValueError("Lesson has no supported formative check")
    checked = [_choice(q, i+1, "check") for i,q in enumerate(questions)]
    threshold = assessment.get("mastery_threshold", .7) if isinstance(assessment, dict) else .7
    return {
        "id": lesson_id, "slug": slug, "title": raw.get("title") or slug,
        "domain": raw.get("domain") or "Foundations", "difficulty": raw.get("difficulty") or "beginner",
        "language": raw.get("language"), "description": raw.get("description"),
        "duration_min": raw.get("est_minutes", 10), "xp_reward": 0,
        "version": raw.get("content_version", raw.get("version")), "skill_id": lesson_skill_id(raw),
        "teaching_mode": teaching_mode,
        "learning_objectives": deepcopy(raw.get("learning_objectives", [])),
        "prerequisites": deepcopy(raw.get("prerequisites", [])),
        "steps": steps, "practice_questions": [], "srs_cards": [],
        "assessment": {"questions": checked, "mastery_threshold": threshold, "duration_sec": 0},
        "mastery_threshold": threshold, "mode": "formative",
    }
