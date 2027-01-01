"""Shared authored-lesson availability policy.

This is a metadata gate, not an independent content review or a hash-bound
database release resolver. Preview permission never authorizes mastery.
"""
from app.config import get_settings
from app.content.curriculum_quarantine import is_servable
from app.services.skill_taxonomy import graph_skill_id


def lesson_skill_id(raw):
    """Exact authored identity or explicit graph alias; never guess by suffix."""
    if not isinstance(raw, dict):
        return None
    return next((sid for value in (raw.get("skill_id"), raw.get("canonical_skill"), raw.get("srs_concept_tag"))
                 if (sid := graph_skill_id(value)) is not None), None)


def lesson_available(raw, slug: str, *, preview: bool = False) -> bool:
    if not isinstance(raw, dict) or not isinstance(slug, str) or not slug:
        return False
    ids = [slug] + [raw.get(k) for k in ("id", "lesson_id", "slug")]
    if any(x is not None and (not isinstance(x, str) or not is_servable(x)) for x in ids):
        return False
    # Lookup lazily to avoid importing the lesson registry during its own
    # initialization. Even an explicitly supplied raw legacy row must not
    # circumvent identity ambiguity through preview mode.
    from app.content.curriculum.registry import AMBIGUOUS_LESSON_SLUGS
    if any(x in AMBIGUOUS_LESSON_SLUGS for x in ids if isinstance(x, str)):
        return False
    trust = str(raw.get("trust_status", "")).upper()
    publication = str(raw.get("serving_status", raw.get("publication_status", ""))).upper()
    if trust in {"REVOKED", "QUARANTINED", "REJECTED"} or publication in {"REVOKED", "QUARANTINED", "REJECTED", "RETIRED", "ARCHIVED"}:
        return False
    if preview:
        return True
    version = raw.get("content_version", raw.get("version"))
    skill = lesson_skill_id(raw)
    return bool(trust == "TRUSTED" and publication == "PUBLISHED" and skill
                and ((type(version) is int and version > 0) or (isinstance(version, str) and version.strip())))


def preview_enabled() -> bool:
    settings = get_settings()
    return bool(settings.ENABLE_UNRELEASED_LESSON_PREVIEW
                and settings.APP_ENVIRONMENT.lower() in {"development", "test", "staging"})
