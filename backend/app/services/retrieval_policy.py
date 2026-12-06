"""Release-bound delayed retrieval and exact distractor diagnosis.

No AI inference of a misconception; unknown or ambiguous content stays unknown.
A delayed check needs a due card and reviewed family metadata. All policies are
advisory until the canonical evidence writer accepts the bound graded attempt.
"""
from datetime import timedelta
import re

_KEY = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,149}$")


def key(value):
    return value if isinstance(value, str) and _KEY.fullmatch(value) else None


def family(question):
    return key(question.get("family"))


def distractor_diagnosis(question, option_id, correct):
    if correct:
        return None
    mapping = question.get("misconception_by_option")
    if not isinstance(mapping, dict):
        return None
    # Only an explicit reviewed mapping for this exact option is a candidate.
    return key(mapping.get(str(option_id)))


def delayed_eligible(question, prior, due_at, now):
    """Require a novel reviewed family and at least one successful prior
    independent observation >=24 hours earlier. Missing family metadata
    cannot demonstrate novelty. Never equate a due card with retention."""
    candidate_family = family(question)
    if not candidate_family or due_at is None or due_at > now or not prior:
        return False
    earlier_pass = False
    for row in prior:
        meta = row.attempt_metadata or {}
        if (meta.get("server_graded") is not True or meta.get("trust_status") != "TRUSTED"
                or not key(meta.get("question_family")) or meta["question_family"] == candidate_family
                or row.question_id == question.get("id")):
            return False
        if row.passed is True and row.created_at <= now - timedelta(hours=24):
            earlier_pass = True
    return earlier_pass
