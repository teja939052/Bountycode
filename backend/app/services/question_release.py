"""Pure release validation and public projection. No database or network I/O."""
from __future__ import annotations

import hashlib
import json
import re
from copy import deepcopy

_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,199}$")
_TYPES = {"mcq", "aptitude", "logical", "reasoning", "verbal", "pseudocode", "coding", "sql", "interview", "behavioral", "hr", "short_answer"}
_LANGUAGES = {"c", "cpp", "python", "java", "sql"}
_PLACEHOLDER = re.compile(r"\s*(?:option|choice)\s*\d+\s*", re.I)


def digest(question: dict) -> str:
    """Hash the exact source item, including answer keys and hints."""
    return hashlib.sha256(json.dumps(question, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=False, allow_nan=False).encode("utf-8")).hexdigest()


def release_identity(q):
    """Private exact identity from a resolved release, never from a client."""
    if not isinstance(q, dict):
        return None
    source = q.get("_release_source")
    if (not isinstance(source, dict) or not isinstance(source.get("bank"), str)
            or not source["bank"] or not isinstance(source.get("sha256"), str)
            or re.fullmatch(r"[0-9a-f]{64}", source["sha256"]) is None
            or not all(isinstance(q.get(k), str) and q[k] for k in ("id", "version", "skill_id"))):
        return None
    return {"question_id": q["id"], "version": q["version"], "skill_id": q["skill_id"],
            "source_bank": source["bank"], "source_sha256": source["sha256"]}


def normalize_tag(value: str) -> str:
    return re.sub(r"[\s-]+", "_", value.strip().lower())


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def placeholder_choices(options) -> bool:
    """Recognize all-placeholder choices in source and normalized representations."""
    values = list(options.values()) if isinstance(options, dict) else options
    if not isinstance(values, list) or len(values) < 2:
        return False
    texts = [v.get("text") if isinstance(v, dict) else v for v in values]
    return all(isinstance(v, str) and _PLACEHOLDER.fullmatch(v) for v in texts)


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
        if placeholder_choices(opts):
            raise ValueError("placeholder choices cannot be used as a grading contract")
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
        # A released item must have a complete, executable contract before
        # it enters any catalog. A source trust label does not prove grading.
        visible = raw.get("visible_test_cases")
        hidden = raw.get("hidden_test_cases", raw.get("hidden_testcases"))
        if (not isinstance(visible, list) or not visible or not isinstance(hidden, list)
                or len(hidden) < 2 or len(visible) + len(hidden) > 50):
            raise ValueError("missing reviewed visible and hidden grading cases")
        cases = visible + hidden
        if any(not isinstance(c, dict) for c in cases):
            raise ValueError("invalid grading case")
        if any("is_hidden" in c and c["is_hidden"] is not (i >= len(visible))
               for i, c in enumerate(cases)):
            raise ValueError("conflicting case visibility")
        if raw.get("language") not in {"c", "cpp", "python", "java"}:
            raise ValueError("missing or unsupported grading language")
        if raw.get("function_name") or "function_contract" in raw:
            from app.services.function_grading import prepare_function_cases
            _, _, prepared = prepare_function_cases(raw["language"], raw.get("function_name"),
                                                   raw.get("function_contract"), cases)
            inputs = [case["input"] for case in prepared]
        else:
            if any(not isinstance(c.get("input"), str)
                   or not isinstance(c.get("expected", c.get("expected_output")), str) for c in cases):
                raise ValueError("invalid stdin/stdout grading contract")
            inputs = [c["input"] for c in cases]
        # Repeated visible inputs do not count as independent hidden checks.
        if len(set(inputs)) != len(inputs):
            raise ValueError("duplicate grading input")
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
    result["hint_count"] = len(q["hints"]) if isinstance(q.get("hints"), list) else 0
    for key in ("sub_topic", "role", "language", "pattern"):
        if _text(q.get(key)):
            result[key] = q[key]
    if q.get("format") == "code" and q.get("function_contract"):
        result["function_name"] = q["function_name"]
        result["function_contract"] = deepcopy(q["function_contract"])
    return result


def resolve_release(raw: dict, metadata: dict) -> dict | None:
    """A release is authorized by current PostgreSQL metadata, not source labels."""
    if metadata.get("trust_status") != "TRUSTED" or metadata.get("serving_status") != "PUBLISHED" or metadata.get("is_active") is not True:
        return None
    if raw.get("id") != metadata.get("question_id"):
        return None
    if str(raw.get("trust_status", "")).upper() in {"UNVERIFIED", "DRAFT", "QUARANTINED", "REVOKED"}:
        return None
    if str(raw.get("serving_status", "")).upper() in {"QUARANTINED", "REVOKED", "DEPRECATED"}:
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


def matches_skill_domain(skill_id, domain):
    """A catalog subject is the exact canonical skill namespace, not a loose tag."""
    return isinstance(skill_id, str) and isinstance(domain, str) and skill_id.partition(".")[0] == domain and "." in skill_id


def exact_choice_family(question):
    """Stable exact-choice identity, independent of option order or source ID."""
    prompt = question.get("question") or question.get("prompt") or question.get("text")
    options = question.get("options")
    if not _text(prompt) or not isinstance(options, list) or len(options) < 2:
        return None
    texts = [option.get("text") if isinstance(option, dict) else option for option in options]
    if any(not _text(option) for option in texts):
        return None
    # Normalize transport line endings, never internal whitespace/case: code
    # indentation and case-sensitive literals can be pedagogically significant.
    def canonical_text(value):
        return value.replace("\r\n", "\n").replace("\r", "\n").strip()
    return digest({"prompt": canonical_text(prompt), "options": sorted(canonical_text(option) for option in texts)})


def family_publication_blocker(candidate, published=()):
    """Check reviewed family identity and reserved/formative separation.

    This is a release prerequisite, never a human-review substitute. Existing
    accepted grades remain immutable; the operator gates *new* publications.
    """
    from app.services.cognitive_evidence import mapping_snapshot
    mapping = mapping_snapshot(candidate)
    if mapping is None:
        if candidate.get("assessment_only") is True:
            return "Reserved independent publication requires reviewed family mapping"
        if "cognitive_mapping" in candidate:
            return "Claimed family mapping is invalid"
    reserved = candidate.get("assessment_only") is True
    exact = exact_choice_family(candidate)
    for other in published:
        if other is None:
            return "Active published source cannot be verified for family separation"
        if other.get("id") == candidate.get("id"):
            continue
        existing = mapping_snapshot(other)
        if exact and exact == exact_choice_family(other):
            if (other.get("assessment_only") is True) != reserved:
                return "Exact choice family overlaps reserved and formative release"
            if reserved and (not existing or not mapping or existing["family"] != mapping["family"]):
                return "Exact reserved choice aliases must share one reviewed family"
        if mapping and existing and existing["family"] == mapping["family"]:
            if (other.get("assessment_only") is True) != reserved:
                return "Reviewed family overlaps reserved and formative release"
    return None
