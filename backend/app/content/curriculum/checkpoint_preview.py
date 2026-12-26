"""Public-safe formative checkpoint presentation over source-bound groups.

Only the existing per-lesson formative endpoint grades and stores responses.
This projection never grants independent mastery or exposes answer keys.
"""
from app.content.curriculum.mission_rollout import checkpoint_for
from app.content.lesson_access import lesson_available
from app.content.lesson_player_adapter import adapt_for_lesson_player


def checkpoint_preview(lesson_id, get_lesson, *, preview=False):
    match = checkpoint_for(lesson_id)
    if match is None:
        return None
    group_id, ids = match
    modules = []
    is_preview = False
    for slug in ids:
        raw = get_lesson(slug)
        if not lesson_available(raw, slug, preview=preview):
            return None
        is_preview |= not lesson_available(raw, slug, preview=False)
        try:
            lesson = adapt_for_lesson_player(raw, slug)
        except (TypeError, ValueError, AttributeError):
            return None
        questions = lesson["assessment"]["questions"]
        if not isinstance(questions, list) or not 1 <= len(questions) <= 100:
            return None
        projected = []
        for q in questions:
            options = q.get("options")
            prompt = q.get("prompt") or q.get("question") or q.get("title")
            if (not isinstance(prompt, str) or not prompt.strip() or not isinstance(options, list)
                    or not 2 <= len(options) <= 10 or any(not isinstance(o, str) or not o.strip() for o in options)):
                return None
            projected.append({"prompt": prompt, "options": options})
        modules.append({"lesson_id": slug, "title": lesson["title"], "questions": projected})
    return {"group_id": group_id, "preview_only": is_preview, "modules": modules, "mode": "formative"}
