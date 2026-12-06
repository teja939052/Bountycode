"""Normalize existing authored lessons for the existing formative lesson player.

Do not promote trust, invent questions, or turn a teaching result into mastery.
Raw answer keys remain server-only. Call public_lesson_content on the result.
"""
from copy import deepcopy
from typing import Any

def _choice(item: dict, number: int, prefix: str) -> dict:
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
        "hints": [x for x in item.get("hints", []) if isinstance(x, str)],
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
    if isinstance(example, dict):
        body = example.get("explanation")
        if not isinstance(body, str):
            body = "\n".join(x for x in example.get("steps", []) if isinstance(x, str))
        if body or example.get("code"):
            steps.append({"step_id": lesson_id + ":example", "step_number": 2,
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
    for item in raw.get("interactive_practice", []):
        steps.append(_choice(item, len(steps)+1, "practice"))
    if raw.get("planning_id") and raw.get("trust_status") == "UNVERIFIED":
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
        "version": raw.get("version"), "skill_id": raw.get("skill_id") or raw.get("srs_concept_tag"),
        "teaching_mode": teaching_mode,
        "learning_objectives": deepcopy(raw.get("learning_objectives", [])),
        "prerequisites": deepcopy(raw.get("prerequisites", [])),
        "steps": steps, "practice_questions": [], "srs_cards": [],
        "assessment": {"questions": checked, "mastery_threshold": threshold, "duration_sec": 0},
        "mastery_threshold": threshold, "mode": "formative",
    }
