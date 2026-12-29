"""Canonical question retrieval: Git content + live PostgreSQL release metadata.

Only the immutable source payload is cached. Trust, publication and revocation
are checked against PostgreSQL on every read. No legacy trust promotion.
"""
from __future__ import annotations

import json
import asyncio
import logging
from pathlib import Path
from functools import lru_cache
from copy import deepcopy
from typing import Optional

from sqlalchemy import func, or_, select
from app.database import get_session_factory
from app.models.content import QuestionMetadata
from app.services.question_governance import BANK_OWNERSHIP
from app.services.question_release import normalize_tag, public_question, resolve_release
from app.services.skill_taxonomy import is_canonical

logger = logging.getLogger(__name__)
BACKEND_ROOT = Path(__file__).resolve().parents[2]
# Compatibility hook for the audited, file-only repair utility. It is never a
# trust authority and is intentionally not consulted by the student release
# path unless a reviewed source hash is also present in PostgreSQL.
_BACKEND_ROOT = str(BACKEND_ROOT)
ALLOWED_BANKS = frozenset(row["bank"] for row in BANK_OWNERSHIP
                          if row["trust"] in {"TRUSTED", "HUMAN_REVIEWED"} or row.get("release_candidate") == "yes")

# Compatibility constants are labels only, never release authority.
TRUST_DRAFT = "draft"
TRUST_NORMALIZED = "normalized"
TRUST_AUTOMATED_CHECKED = "automated_checked"
TRUST_HUMAN_REVIEWED = "human_reviewed"
TRUST_VERIFIED = "verified"
TRUST_QUARANTINED = "quarantined"
TRUST_RANK = {TRUST_DRAFT: 0, TRUST_NORMALIZED: 1, TRUST_AUTOMATED_CHECKED: 2,
              TRUST_HUMAN_REVIEWED: 3, TRUST_VERIFIED: 4, TRUST_QUARANTINED: -1}

_DIFFICULTY_ORDER = {"easy": 0, "medium": 1, "hard": 2, "expert": 3}
_QUESTION_SORTS = frozenset({
    "recommended",
    "difficulty_asc",
    "difficulty_desc",
    "time_asc",
    "time_desc",
    "title",
})


def canonical_company_key(value: str) -> str:
    """Resolve a user/company label through the canonical company lens."""
    from app.services.company_lens import company_id
    return company_id(value or "")


def trust_rank(level):
    return TRUST_RANK.get(level, -999)


@lru_cache(maxsize=32)
def _bank_index(bank: str) -> dict:
    if bank not in ALLOWED_BANKS:
        raise ValueError("bank is not eligible for release review")
    path = (BACKEND_ROOT / bank).resolve()
    if not path.is_relative_to(BACKEND_ROOT.resolve()):
        raise ValueError("bank path escapes repository")
    with path.open(encoding="utf-8-sig") as handle:
        payload = json.load(handle)
    if isinstance(payload, dict):
        payload = payload.get("questions")
    if not isinstance(payload, list):
        raise ValueError("unsupported bank envelope")
    index, duplicates = {}, set()
    for item in payload:
        if not isinstance(item, dict) or not isinstance(item.get("id"), str):
            continue
        qid = item["id"]
        if qid in index:
            duplicates.add(qid)
        index[qid] = item
    for qid in duplicates:
        index.pop(qid, None)
    return index


def get_source_question(bank: str, question_id: str) -> Optional[dict]:
    """Internal/operator access only. Never expose this function as a student route."""
    try:
        raw = _bank_index(bank).get(question_id)
    except (OSError, ValueError, TypeError):
        logger.warning("Question bank unavailable or invalid: %s", bank)
        return None
    return deepcopy(raw) if raw is not None else None


def _metadata(row):
    return {key: getattr(row, key) for key in (
        "question_id", "trust_status", "serving_status", "is_active", "content_bank",
        "content_version", "content_hash", "canonical_skill_id", "estimated_minutes"
    )}


def _resolve(row):
    if not row.canonical_skill_id or not is_canonical(row.canonical_skill_id):
        return None
    raw = get_source_question(row.content_bank, row.question_id)
    if raw is None:
        return None
    q = resolve_release(raw, _metadata(row))
    if q is not None:
        q["quality_score"] = row.quality_score
    return q


def _release_query():
    return select(QuestionMetadata).where(
        QuestionMetadata.trust_status == "TRUSTED",
        QuestionMetadata.serving_status == "PUBLISHED",
        QuestionMetadata.is_active.is_(True),
    )


async def get_grading_question(question_id: str, *, session=None, version=None, lock=False, allow_reserved=False, allow_protocol=False, allow_cognitive_check=False):
    """Server-only private payload; optional lock serializes grading with revocation."""
    if session is None:
        if lock:
            raise ValueError("lock requires caller-owned transaction")
        async with get_session_factory()() as owned:
            return await get_grading_question(question_id, session=owned, version=version, allow_reserved=allow_reserved, allow_protocol=allow_protocol, allow_cognitive_check=allow_cognitive_check)
    stmt = _release_query().where(QuestionMetadata.question_id == question_id)
    if lock:
        stmt = stmt.with_for_update(read=True)
    row = (await session.execute(stmt)).scalar_one_or_none()
    q = _resolve(row) if row is not None else None
    if q is not None and "cognitive_check" in q:
        from app.services.cognitive_checks import check_mapping
        if not allow_cognitive_check or not allow_reserved or not check_mapping(q):
            return None
    return q if q is not None and (allow_protocol or "cognitive_protocol" not in q) and (allow_reserved or q.get("assessment_only") is not True) and (version is None or q["version"] == version) else None


async def get_student_question(question_id: str, *, session=None, version=None):
    q = await get_grading_question(question_id, session=session, version=version)
    return public_question(q) if q is not None and q.get("assessment_only") is not True else None


def _matches(q, query):
    for key, wanted in query.items():
        if key in {"search", "sort", "direction"}:
            continue
        if key == "company":
            key = "companies"
        if key == "question_type":
            key = "type"
        if key not in {"id", "topic", "sub_topic", "difficulty", "type", "format", "companies", "skill_id", "language", "trust_status", "serving_status", "source", "pattern"}:
            raise ValueError("unsupported question filter: " + key)
        actual = q.get(key)
        if isinstance(wanted, dict):
            if set(wanted) != {"$in"} or not isinstance(wanted["$in"], list):
                raise ValueError("unsupported question filter operator")
            values = wanted["$in"]
        else:
            values = [wanted]
        candidates = actual if isinstance(actual, list) else [actual]
        def norm(x):
            return normalize_tag(x) if isinstance(x, str) else x
        if not any(norm(a) == norm(b) for a in candidates for b in values):
            return False
    return True


def _searchable_text(q: dict) -> str:
    values = [
        q.get("id"), q.get("title"), q.get("question"), q.get("topic"),
        q.get("sub_topic"), q.get("pattern"), q.get("skill_id"),
    ]
    companies = q.get("companies")
    if isinstance(companies, list):
        values.extend(companies)
    return " ".join(str(value) for value in values if value).casefold()


def _sort_key(q: dict, sort: str) -> tuple:
    difficulty = _DIFFICULTY_ORDER.get(str(q.get("difficulty", "")).casefold(), 99)
    minutes = q.get("estimated_minutes") if type(q.get("estimated_minutes")) is int else 999
    title = str(q.get("title") or q.get("question") or q.get("id") or "").casefold()
    quality = q.get("quality_score") if isinstance(q.get("quality_score"), (int, float)) else 0
    if sort == "difficulty_asc":
        return (difficulty, title, str(q.get("id", "")))
    if sort == "difficulty_desc":
        return (-difficulty, title, str(q.get("id", "")))
    if sort == "time_asc":
        return (minutes, difficulty, title, str(q.get("id", "")))
    if sort == "time_desc":
        return (-minutes, difficulty, title, str(q.get("id", "")))
    if sort == "title":
        return (title, str(q.get("id", "")))
    # Recommended is deterministic and content-only. Personal mastery and
    # repair priority belong to the Learning Orchestrator, never this catalog
    # cache; callers use its next-question endpoint for adaptive selection.
    return (-quality, difficulty, minutes, title, str(q.get("id", "")))


def sort_questions(items: list[dict], sort: str = "recommended") -> list[dict]:
    """Sort released question DTOs without exposing or mutating private fields."""
    if sort not in _QUESTION_SORTS:
        raise ValueError(f"unsupported question sort: {sort}")
    return sorted(items, key=lambda item: _sort_key(item, sort))


def _filter_values(wanted):
    """Return the deliberately small filter language accepted by ``find``."""
    if isinstance(wanted, dict):
        if set(wanted) != {"$in"} or not isinstance(wanted["$in"], list):
            raise ValueError("unsupported question filter operator")
        return wanted["$in"]
    return [wanted]


def _apply_metadata_filters(stmt, query):
    """Push safe metadata predicates into PostgreSQL before reading source files.

    Source-only fields still go through ``_matches`` after release resolution.
    Keeping this as a narrowing step preserves the existing fail-closed source
    validation while avoiding a full published-bank scan for common filters.
    """
    direct_fields = {
        "id": QuestionMetadata.question_id,
        "skill_id": QuestionMetadata.canonical_skill_id,
        "trust_status": QuestionMetadata.trust_status,
        "serving_status": QuestionMetadata.serving_status,
    }
    normalized_fields = {
        "topic": QuestionMetadata.topic,
        "sub_topic": QuestionMetadata.sub_topic,
        "difficulty": QuestionMetadata.difficulty,
    }

    for key, column in direct_fields.items():
        if key not in query:
            continue
        values = _filter_values(query[key])
        if not values:
            return stmt.where(False)
        if len(values) == 1:
            stmt = stmt.where(column == values[0])
        else:
            stmt = stmt.where(column.in_(values))

    for key, column in normalized_fields.items():
        if key not in query:
            continue
        values = _filter_values(query[key])
        if not values:
            return stmt.where(False)
        # Content tags historically use both hyphens and underscores.  Apply
        # the same normalization as the in-memory matcher in SQL so the
        # database predicate is only a narrowing optimization, not a semantic
        # change.
        normalized_column = func.replace(
            func.replace(func.lower(column), "-", "_"), " ", "_"
        )
        normalized_values = [
            normalize_tag(value) if isinstance(value, str) else value
            for value in values
        ]
        predicates = [normalized_column == value for value in normalized_values]
        stmt = stmt.where(or_(*predicates))

    if "company" in query or "companies" in query:
        wanted = query.get("companies", query.get("company"))
        values = _filter_values(wanted)
        normalized_values = [
            normalize_tag(value) for value in values if isinstance(value, str)
        ]
        if not normalized_values:
            return stmt.where(False)
        # JSONB containment is indexable with the existing GIN index and
        # preserves the any-company semantics of ``_matches``.
        stmt = stmt.where(or_(*(
            QuestionMetadata.companies.contains([value])
            for value in normalized_values
        )))
    return stmt


async def find(query=None, *, session=None):
    """Return public DTOs only. No mutable global trust cache or private fields."""
    query = query or {}
    if session is None:
        async with get_session_factory()() as owned:
            return await find(query, session=owned)
    sort = query.get("sort", "recommended")
    if sort not in _QUESTION_SORTS:
        raise ValueError(f"unsupported question sort: {sort}")
    search = query.get("search")
    if search is not None and not isinstance(search, str):
        raise ValueError("search must be text")
    stmt = _apply_metadata_filters(_release_query().order_by(QuestionMetadata.question_id), query)
    rows = (await session.execute(stmt)).scalars().all()
    resolved = []
    for row in rows:
        q = _resolve(row)
        if q is None or "cognitive_protocol" in q or "cognitive_check" in q or q.get("assessment_only") is True:
            continue
        if search and search.casefold() not in _searchable_text(q):
            continue
        if _matches(q, query):
            resolved.append(q)
    resolved.sort(key=lambda item: _sort_key(item, sort))
    return [public_question(q) for q in resolved]


def _planner_projection(q):
    """Compact planner/company index; no prompt, options, hints or grading data."""
    dto = {key: q[key] for key in (
        "id", "version", "format", "difficulty", "skill_id", "estimated_minutes",
        "language"
    ) if key in q}
    title = q.get("title")
    dto["title"] = title if isinstance(title, str) and title.strip() else q["question"][:120]
    dto["companies"] = list(q.get("companies", []))
    return dto


_PLANNER_METADATA = (
    "question_id", "trust_status", "serving_status", "is_active", "content_bank",
    "content_version", "content_hash", "canonical_skill_id", "estimated_minutes",
)


class _UnavailablePlannerSource(Exception):
    """Do not memoize transient source read or validation failures."""


@lru_cache(maxsize=16384)
def _immutable_planner_projection(key):
    # Every key is derived from current release metadata, never from a client.
    # A changed hash, version, skill, duration or release status cannot reuse it.
    metadata = dict(zip(_PLANNER_METADATA, key))
    raw = get_source_question(metadata["content_bank"], metadata["question_id"])
    if raw is None:
        raise _UnavailablePlannerSource()
    q = resolve_release(raw, metadata)
    if q is None:
        raise _UnavailablePlannerSource()
    if (q.get("format") != "single" or "cognitive_protocol" in q
            or "cognitive_check" in q or q.get("assessment_only") is True):
        return None
    return _planner_projection(q)


def _resolve_planner_rows(metadata_rows):
    """Fresh release authority plus bounded, hash-keyed source projections."""
    result = []
    for metadata in metadata_rows:
        if not is_canonical(metadata.get("canonical_skill_id") or ""):
            continue
        if (metadata.get("trust_status") != "TRUSTED"
                or metadata.get("serving_status") != "PUBLISHED"
                or metadata.get("is_active") is not True):
            continue
        try:
            projection = _immutable_planner_projection(tuple(metadata[k] for k in _PLANNER_METADATA))
        except (_UnavailablePlannerSource, KeyError):
            continue
        if projection is not None:
            # Cached dictionaries must never be mutable through a consumer.
            result.append(deepcopy(projection))
    return result


async def planner_catalog(*, session=None):
    """Read live release eligibility; reuse only immutable validated metadata."""
    if session is None:
        async with get_session_factory()() as owned:
            return await planner_catalog(session=owned)
    stmt = _release_query().with_only_columns(
        *(getattr(QuestionMetadata, field) for field in _PLANNER_METADATA)
    ).order_by(QuestionMetadata.question_id)
    rows = (await session.execute(stmt)).all()
    metadata_rows = [_metadata(row) for row in rows]
    return await asyncio.to_thread(_resolve_planner_rows, metadata_rows)


async def reserved_assessment_items(session, skill_id=None):
    """Internal inventory of deliberately reserved and released MCQs."""
    stmt = _release_query().order_by(QuestionMetadata.question_id)
    if skill_id is not None:
        stmt = stmt.where(QuestionMetadata.canonical_skill_id == skill_id)
    rows = (await session.execute(stmt)).scalars().all()
    items = []
    for row in rows:
        q = _resolve(row)
        if q and "cognitive_protocol" not in q and q.get("assessment_only") is True and q.get("format") == "single":
            if "cognitive_check" in q:
                from app.services.cognitive_checks import check_mapping
                if not check_mapping(q):
                    continue
            items.append(q)
    return items


async def find_one(query, allow_unverified=False):
    if allow_unverified:
        raise ValueError("unverified content is operator-only")
    return next(iter(await find(query)), None)


async def find_one_verified(query):
    return await find_one(query)


async def load_question_bank():
    return await find()


async def load_all_trusted():
    return await find()


async def count_questions(query=None):
    return len(await find(query))


async def count_trusted_questions(query=None):
    return await count_questions(query)


async def company_verified_bank(company):
    items = await find({"company": company})
    return {"items": items, "count": len(items)}


# Old synchronous callers must be migrated, not given a stale trusted cache.
# Fail closed while preserving import compatibility.
def load_all():
    raise RuntimeError("Use await load_all_trusted(); synchronous question reads are disabled")


def get_question_for_serving(question_id):
    raise RuntimeError("Use await get_student_question() or server-only get_grading_question()")


def _is_servable(item):
    return False  # A detached dictionary cannot prove live release eligibility.


def _is_executable(item):
    from app.services.question_release import normalize_question
    try:
        normalize_question(item)
        return True
    except (TypeError, ValueError):
        return False


def _apply_mcq_option_overrides(questions):
    """Apply explicit verified-bank option repairs without changing trust.

    This utility exists for the deterministic repair/audit path. It only reads
    the versioned override packet, only edits records already marked
    ``verified``/``trusted`` (or downgrades an explicitly listed record to
    ``needs_review``), and never promotes an unverified question. The live
    release resolver still requires the PostgreSQL content hash to match.
    """
    if not isinstance(questions, list):
        return questions
    root = Path(_BACKEND_ROOT)
    path = root / "app" / "data" / "verified_mcq_option_overrides.json"
    try:
        packet = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, TypeError, ValueError):
        return questions
    if not isinstance(packet, dict) or packet.get("version") != 1:
        return questions
    if packet.get("source_bank") not in {None, "verified_placement_questions.json"}:
        return questions
    items = packet.get("items")
    if not isinstance(items, list):
        items = []
    overrides = {
        item.get("id"): item
        for item in items
        if isinstance(item, dict) and isinstance(item.get("id"), str)
    }
    demote_ids = packet.get("demote_ids")
    demote = {value for value in demote_ids if isinstance(value, str)} if isinstance(demote_ids, list) else set()
    eligible = {"verified", "trusted", "human_reviewed"}
    for question in questions:
        if not isinstance(question, dict):
            continue
        question_id = question.get("id")
        trust = str(question.get("trust_status", "")).strip().lower()
        if question_id in demote and trust in eligible:
            question["trust_status"] = "needs_review"
            continue
        override = overrides.get(question_id)
        if override is None or trust not in eligible:
            continue
        options = override.get("options")
        correct_index = override.get("correct_index")
        correct_answer = override.get("correct_answer")
        if (
            not isinstance(options, list)
            or not 2 <= len(options) <= 10
            or any(not isinstance(option, str) or not option.strip() for option in options)
            or type(correct_index) is not int
            or not 0 <= correct_index < len(options)
            or not isinstance(correct_answer, str)
            or not correct_answer.strip()
        ):
            continue
        question["options"] = list(options)
        question["correct_index"] = correct_index
        question["correct_answer"] = correct_answer
    return questions


_questions = []
_loaded = False
_trust_transition_log = []


def transition_trust(*args, **kwargs):
    raise RuntimeError("Use the audited PostgreSQL release operator; in-memory promotion is disabled")


def get_trust_transition_log():
    raise RuntimeError("Read persisted trust_records, not an in-memory log")


def run_all_content_trust_fixes():
    raise RuntimeError("Content changes require independent review and a new release hash")


def fix_stale_mcq_stamps():
    return run_all_content_trust_fixes()


def fix_sql_no_test_cases():
    return run_all_content_trust_fixes()


def fix_verified_not_executable():
    return run_all_content_trust_fixes()


async def cognitive_protocol_items(session, skill_id):
    """Private inventory. Dedicated repair runtime only; no answer keys in public APIs."""
    from app.services.cognitive_protocol import protocol_item
    stmt = _release_query().order_by(QuestionMetadata.question_id)
    if skill_id is not None:
        stmt = stmt.where(QuestionMetadata.canonical_skill_id == skill_id)
    rows = (await session.execute(stmt)).scalars().all()
    result=[]
    for row in rows:
        q=_resolve(row)
        if q and protocol_item(q):
            result.append(q)
    return result
