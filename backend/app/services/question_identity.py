"""Conservative duplicate identity for single-choice content.

This is not grading, provenance, semantic similarity, or a reviewed family.
Never strip punctuation, case, code indentation, or mathematical operators.
"""
from __future__ import annotations

import hashlib
import json


def choice_identity(item: dict) -> tuple[str, str] | None:
    prompt = item.get("question") or item.get("prompt") or item.get("text")
    options = item.get("options")
    if not isinstance(prompt, str) or not prompt.strip() or not isinstance(options, list):
        return None
    texts = [v if isinstance(v, str) else v.get("text") if isinstance(v, dict) else None for v in options]
    if len(texts) < 2 or any(not isinstance(v, str) or not v.strip() for v in texts):
        return None
    texts = [v.strip() for v in texts]
    key = item.get("correct_index")
    if len(set(texts)) != len(texts) or type(key) is not int or not 0 <= key < len(texts):
        return None
    # Option order may change without changing the exercise. The answer text
    # is tracked separately so incompatible grading keys cannot be collapsed.
    payload = json.dumps([prompt.strip(), sorted(texts)], ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(payload.encode()).hexdigest(), texts[key]


def discovery_identity(question: dict) -> tuple | None:
    """Preserve reviewed skill, language and company-lens boundaries."""
    if question.get("format") != "single":
        return None
    identity = choice_identity(question)
    if identity is None:
        return None
    prompt_hash, answer = identity
    return (prompt_hash, answer, question.get("skill_id"), question.get("language"),
            tuple(sorted(question.get("companies") or [])), question.get("difficulty"),
            question.get("type"), question.get("topic"), question.get("sub_topic"),
            question.get("pattern"))


def unique_discovery(items):
    """Deduplicate equivalent catalog results; never mutate source or release IDs."""
    items = list(items)
    answers = {}
    for _, identity in items:
        if identity is not None:
            scope = (identity[0], *identity[2:])
            answers.setdefault(scope, set()).add(identity[1])
    seen = set()
    for item, identity in items:
        if identity is not None:
            scope = (identity[0], *identity[2:])
            # Conflicting keys cannot be resolved by arbitrary ID order.
            if len(answers[scope]) != 1 or identity in seen:
                continue
            seen.add(identity)
        yield item
