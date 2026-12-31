"""Small authoring helper for native LessonPlayer content in NEXUS candidates.

Not a renderer, bank, grading engine or release mechanism. Native lesson
service owns all grading; these authored exercises are formative only.
"""
from typing import Any
from hashlib import sha256


def explain(key: str, title: str, content: str, **fields: Any) -> dict:
    return {"key": key, "step_type": "explain", "title": title, "content": content, **fields}


def choice(key: str, title: str, prompt: str, options: list[str], answer: int,
           why: str, hints: tuple[str, ...] = (), **fields: Any) -> dict:
    return {"key": key, "step_type": "api_scenario" if "request_preview" in fields else "practice",
            "title": title, "prompt": prompt, "options": options,
            "correct_index": answer, "explanation": why, "hints": list(hints), **fields}


def order(key: str, title: str, prompt: str, options: list[str],
          answer: list[int], hints: tuple[str, ...] = ()) -> dict:
    return {"key": key, "step_type": "order_steps", "title": title, "prompt": prompt,
            "options": options, "correct_order": answer, "hints": list(hints)}


def check(key: str, prompt: str, options: list[str], answer: int, why: str) -> dict:
    return {"key": key, "prompt": prompt, "options": options, "correct_index": answer,
            "explanation": why}


def teaching_case(label: str, code: str, output: str, reasoning: str) -> dict:
    return {"label": label, "code": code, "illustrative_output": output, "reasoning": reasoning}


def lesson(slug: str, lesson_id: str, skill: str, title: str, minutes: int,
           objectives: list[str], steps: list[dict], checks: list[dict],
           sources: list[str], *, version: str = "1.0.0", module_id: str | None = None,
           language: str | None = None) -> dict:
    """Author a versioned, unpublished lesson using existing native fields.

    Inputs are explicitly authored, never generated from a canonical question
    bank. This helper creates no independent or mastery evidence."""
    def bind(items, *, numbered):
        result = []
        for i, item in enumerate(items, 1):
            row = dict(item)
            key = row.pop("key")
            row["step_id"] = f"{lesson_id}:{version}:{key}"
            # Avoid a repeated answer-position pattern across these formative
            # activities. The authored answer stays attached to its option.
            if "correct_index" in row:
                options = row["options"]
                seed = row["step_id"].encode()
                permutation = sorted(range(len(options)), key=lambda j: sha256(seed + str(j).encode()).digest())
                row["options"] = [options[j] for j in permutation]
                row["correct_index"] = permutation.index(row["correct_index"])
            if numbered:
                row["step_number"] = i
            result.append(row)
        return result

    result = {
        "id": lesson_id, "lesson_id": lesson_id, "slug": slug, "version": version,
        "module_id": module_id or f"computer_science:{slug}",
        "skill_id": skill, "srs_concept_tag": skill,
        "domain": "Computer Science Fundamentals", "title": title,
        "description": objectives[0], "difficulty": "beginner",
        "duration_min": minutes, "est_minutes": minutes, "xp_reward": 0,
        "mode": "formative", "teaching_mode": "interactive_lab",
        "trust_status": "UNVERIFIED", "publication_status": "UNPUBLISHED",
        "review_state": "candidate_unpublished", "company_relevance": [],
        "prerequisites": [], "learning_objectives": objectives,
        "steps": bind(steps, numbered=True),
        "assessment": {"mastery_threshold": .75, "duration_sec": 0,
                       "questions": bind(checks, numbered=False)},
        "practice_questions": [], "srs_cards": [],
        "source_provenance": {"source": "original formative teaching; pinned PRD and existing lesson sources",
                              "source_paths": sources,
                              "note": "Human/source review pending; no official question or company claim."},
    }
    if language:
        result["language"] = language
    return result
