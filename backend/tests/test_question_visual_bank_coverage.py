"""Full-bank coverage regression for the shared question visual experience."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from app.services.question_visual_binding import bind_question_visualization


BANK_ROOT = Path(__file__).parents[1] / "app" / "data" / "candidates" / "question_corrections_v1"


def _candidate(bank: dict, row: dict, bank_name: str) -> dict:
    payload = row.get("payload") if isinstance(row.get("payload"), dict) else {}
    return {
        "domain": row.get("domain") or bank.get("domain") or bank_name,
        "pattern": payload.get("pattern") or row.get("pattern"),
        "canonical_skill_id": row.get("canonical_skill_id") or payload.get("skill_id"),
        "concept_id": row.get("concept_id"),
        "mapping": row.get("mapping") if isinstance(row.get("mapping"), dict) else {},
        "payload": payload,
    }


def test_all_materialized_questions_have_a_shared_visual_experience():
    total = 0
    unavailable: list[tuple[str, str, str]] = []
    domains = Counter()
    experience_ids = Counter()

    for path in sorted(BANK_ROOT.glob("*.json")):
        if path.name in {"manifest.json", "manifest.integrity.json"}:
            continue
        bank = json.loads(path.read_text(encoding="utf-8"))
        for row in bank["questions"]:
            total += 1
            result = bind_question_visualization(_candidate(bank, row, path.stem))
            if result.get("available") is not True:
                unavailable.append((path.name, str(row.get("candidate_id")), str(result.get("reason"))))
                continue
            domains[str(row.get("domain") or bank.get("domain") or path.stem)] += 1
            experience_ids[str(result.get("experience_id") or result.get("canonical_topic"))] += 1
            if result.get("visualization_kind") == "conceptual_model":
                assert result["provenance"]["execution_verified"] is False
                assert result["provenance"]["answer_key_included"] is False
                assert result["provenance"]["private_tests_included"] is False

    assert total == 10_000
    assert unavailable == []
    assert len(domains) >= 11
    assert len(experience_ids) >= 20
