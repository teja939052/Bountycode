"""Source-level sample matrix for Issue #52.

These checks validate real repository samples without treating file labels as
publication approval or running untrusted content as a privileged process.
"""
import json
from pathlib import Path

from app.services.question_release import normalize_question

ROOT = Path(__file__).resolve().parents[1]


def _items(relative):
    payload = json.loads((ROOT / relative).read_text(encoding="utf-8"))
    if isinstance(payload, list):
        return payload
    return payload.get("questions", payload.get("items", []))


def _valid(items, predicate):
    for item in items:
        if predicate(item):
            try:
                return item, normalize_question(item)
            except (TypeError, ValueError):
                continue
    raise AssertionError("No valid source-level sample matched the requested matrix cell")


def test_real_question_samples_cover_golden20_dsa_sql_aptitude_and_reasoning():
    golden = _items("app/data/releases/golden20_review_candidates.json")
    assert len(golden) == 38
    assert {
        "java", "c", "cpp", "python", "dsa", "sql", "aptitude", "reasoning"
    } <= {item.get("topic") for item in golden}
    assert all(item.get("review_state") == "unverified" for item in golden)
    assert all("trust_status" not in item for item in golden)

    verified = _items("app/data/verified_placement_questions.json")
    coding, coding_normalized = _valid(verified, lambda q: q.get("type") == "coding")
    _valid(verified, lambda q: q.get("type") == "coding" and q.get("topic") in {"arrays", "strings", "hashing"})
    _valid(verified, lambda q: q.get("type") == "aptitude")
    _valid(verified, lambda q: q.get("type") in {"logical", "reasoning"})
    sql, sql_normalized = _valid(_items("app/data/sql_practice_bank.json"), lambda q: q.get("type") == "sql")

    assert coding_normalized["format"] == "code"
    assert coding_normalized["hidden_testcases"]
    # The canonical SQL bank currently contains SQL-themed MCQs.  The loader
    # correctly exposes these as deterministic single-choice practice, while
    # retaining the SQL schema for the authoring audit.
    assert sql_normalized["format"] == "single"
    assert sql.get("sql_schema")


def test_golden20_candidates_are_not_promoted_by_source_inventory():
    for item in _items("app/data/releases/golden20_review_candidates.json"):
        assert item.get("review_state") == "unverified"
        assert item.get("assessment_only") is True
        assert item.get("source_provenance", {}).get("source", "").startswith("Original AI-assisted intake candidate")
