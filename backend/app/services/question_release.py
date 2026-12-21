"""Pure release validation and public projection. No database or network I/O."""
from __future__ import annotations

import hashlib
import json
import re
from copy import deepcopy
from app.services.formative_hints import formative_hint_ladder

_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,199}$")
_TYPES = {"mcq", "aptitude", "logical", "reasoning", "verbal", "pseudocode", "coding", "sql", "interview", "behavioral", "hr", "short_answer"}
_LANGUAGES = {"c", "cpp", "python", "java", "sql"}


def digest(question: dict) -> str:
    """Hash the exact source item, including answer keys and hints."""
    return hashlib.sha256(json.dumps(question, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=False, allow_nan=False).encode("utf-8")).hexdigest()


def normalize_tag(value: str) -> str:
    return re.sub(r"[\s-]+", "_", value.strip().lower())


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _options(raw):
    if not isinstance(raw, list) or not 2 <= len(raw) <= 10:
        raise ValueError("options must be a list of 2–10 choices")
    result = []
    for item in raw:
        value = item if isinstance(item, str) else item.get("text") if isinstance(item, dict) else None
        if not _text(value):
            raise ValueError("invalid option text")
        result.append(value.strip())
    if len({x.casefold() for x in result}) != len(result):
        raise ValueError("duplicate option text")
    return result


def normalize_question(raw: dict) -> dict:
    """Normalize only unambiguous schemas. Never infer a missing grading key."""
    if not isinstance(raw, dict) or not isinstance(raw.get("id"), str) or not _ID.fullmatch(raw["id"]):
        raise ValueError("missing or invalid question id")
    prompt = raw.get("question") or raw.get("prompt") or raw.get("text")
    if not _text(prompt):
        raise ValueError("missing prompt")
    kind = raw.get("type") or raw.get("question_type")
    if kind not in _TYPES:
        raise ValueError("unsupported question type")
    tags = raw.get("companies") or raw.get("company") or raw.get("company_tags") or []
    if isinstance(tags, str):
        tags = [tags]
    if not isinstance(tags, list) or any(not _text(x) for x in tags):
        raise ValueError("invalid company tags")
    q = deepcopy(raw)
    q.update(question=prompt.strip(), type=kind, companies=sorted({normalize_tag(t) for t in tags}))
    if raw.get("options"):
        opts = _options(raw["options"])
        keys = []
        if raw.get("correct_index") is not None:
            index = raw["correct_index"]
            if type(index) is not int or not 0 <= index < len(opts):
                raise ValueError("invalid correct_index")
            keys.append(index)
        marked = [i for i, x in enumerate(raw["options"]) if isinstance(x, dict) and x.get("is_correct") is True]
        if marked:
            if len(marked) != 1:
                raise ValueError("multiple marked answers")
            keys.extend(marked)
        answer = raw.get("correct_answer")
        if _text(answer):
            matches = [i for i, x in enumerate(opts) if x == answer.strip()]
            if len(matches) != 1:
                raise ValueError("answer text does not identify one option")
            keys.extend(matches)
        if not keys or len(set(keys)) != 1:
            raise ValueError("missing or conflicting answer key")
        q.update(options=opts, correct_index=keys[0], format="single")
    elif kind == "coding":
        q["format"] = "code"
        if not (raw.get("hidden_test_cases") or raw.get("hidden_testcases")):
            raise ValueError("missing hidden coding cases")
    elif kind == "sql":
        q["format"] = "sql"
        if not raw.get("sql_schema") or not (raw.get("hidden_test_cases") or raw.get("hidden_testcases")):
            raise ValueError("missing SQL schema or hidden cases")
    elif kind in {"interview", "behavioral", "hr"}:
        q["format"] = "interview"
        if not raw.get("rubric"):
            raise ValueError("missing interview rubric")
    else:
        raise ValueError("unsupported deterministic answer format")
    if not _text(raw.get("topic")) or not _text(raw.get("difficulty")):
        raise ValueError("missing topic or difficulty")
    return q


def public_question(q: dict) -> dict:
    """Explicit allowlist, including nested option projection. Never return raw content."""
    result = {key: q[key] for key in (
        "id", "version", "type", "format", "question", "topic", "difficulty",
        "skill_id", "estimated_minutes", "trust_status", "serving_status"
    ) if key in q}
    result["title"] = q["title"] if _text(q.get("title")) else q["question"][:120]
    result["companies"] = list(q.get("companies", []))
    result["company"] = list(result["companies"])
    result["options"] = list(q.get("options", [])) if q.get("format") == "single" else []
    result["hint_count"] = len(formative_hint_ladder(q)) if q.get("format") == "single" else (len(q["hints"]) if isinstance(q.get("hints"), list) else 0)
    for key in ("sub_topic", "role", "language", "pattern"):
        if _text(q.get(key)):
            result[key] = q[key]
    return result


def terminal_source(raw: dict) -> bool:
    """Terminal labels stay sticky across both legacy trust and serving fields."""
    return any(str(raw.get(field, "")).strip().upper() in {"QUARANTINED", "REVOKED", "DEPRECATED"}
               for field in ("trust_status", "serving_status"))


def resolve_release(raw: dict, metadata: dict) -> dict | None:
    """A release is authorized by current PostgreSQL metadata, not source labels."""
    if metadata.get("trust_status") != "TRUSTED" or metadata.get("serving_status") != "PUBLISHED" or metadata.get("is_active") is not True:
        return None
    if raw.get("id") != metadata.get("question_id"):
        return None
    if terminal_source(raw) or str(raw.get("trust_status", "")).strip().upper() in {"UNVERIFIED", "DRAFT"}:
        return None
    try:
        if digest(raw) != metadata.get("content_hash"):
            return None
        q = normalize_question(raw)
    except (TypeError, ValueError):
        return None
    version = metadata.get("content_version")
    skill = metadata.get("canonical_skill_id")
    minutes = metadata.get("estimated_minutes")
    if not _text(version) or not _text(skill) or type(minutes) is not int or not 1 <= minutes <= 120:
        return None
    binding = raw.get("candidate_binding")
    if binding is not None and (not isinstance(binding, dict) or binding != {
            "version": version, "skill_id": skill, "estimated_minutes": minutes}):
        return None
    q.update(version=version, skill_id=skill, estimated_minutes=minutes,
             trust_status="TRUSTED", serving_status="PUBLISHED")
    return q
