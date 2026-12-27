"""Behavioral evidence for the read-only per-record question recovery ledger."""

from __future__ import annotations

import json
from pathlib import Path

from app.scripts.question_recovery_ledger import main
from app.services.question_recovery_ledger import (
    LEDGER_VERSION,
    PUBLICATION_DECISION,
    build_recovery_ledger,
)


def _record(question_id: str, *, question: str = "private prompt", **overrides):
    value = {
        "id": question_id,
        "type": "aptitude",
        "question": question,
        "topic": "percentages",
        "difficulty": "easy",
        "companies": ["TCS"],
        "source_url": "https://example.test/private-provenance",
        "section": "numerical",
        "options": ["10", "20", "30", "40"],
        "correct_answer": "10",
        "explanation": "private explanation",
        "solution": "private solution",
        "hints": ["private hint"],
        "examples": [{"input": 50, "expected": 10}],
        "constraints": ["private constraint"],
        "skill_id": "aptitude.percentages",
        "concept": "percentage_of_a_number",
        "pattern": "percentage_change",
        "learning_objective": "private objective",
    }
    value.update(overrides)
    return value


def _write_fixture(root: Path, records) -> Path:
    path = root / "app" / "data" / "recovered_questions.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(records), encoding="utf-8")
    return path


def test_ledger_projects_one_record_without_payload_or_provenance(tmp_path):
    path = _write_fixture(
        tmp_path,
        [
            _record("same-id"),
            _record("same-id"),
            _record("invalid", question="private invalid prompt", options=None),
        ],
    )
    before = path.read_bytes()

    ledger = build_recovery_ledger(backend_root=tmp_path, batch_size=500)

    assert ledger["ledger_version"] == LEDGER_VERSION
    assert ledger["deterministic"] is True
    assert ledger["read_only"] is True
    assert ledger["database_accessed"] is False
    assert ledger["summary"]["ledger_records"] == 3
    assert ledger["summary"]["publication_decision_counts"] == {PUBLICATION_DECISION: 3}
    rows = ledger["records"]
    assert [row["source_row"] for row in rows] == [0, 1, 2]
    assert all(row["publication_decision"] == PUBLICATION_DECISION for row in rows)
    assert all(row["source_path"] == "app/data/recovered_questions.json" for row in rows)
    assert all(len(row["source_sha256"]) == 64 for row in rows)
    assert rows[0]["stable_id"] == "same-id"
    assert rows[0]["normalization"] == {"result": "NORMALIZED", "error": None}
    assert rows[2]["normalization"]["result"] == "ERROR"
    assert rows[2]["normalization"]["error"] == "ValueError: unsupported deterministic answer format"

    assert rows[0]["duplicate_status"]["stable_id"]["in_duplicate_group"] is True
    assert rows[0]["duplicate_status"]["stable_id"]["is_keeper"] is True
    assert rows[1]["duplicate_status"]["stable_id"]["is_keeper"] is False
    assert rows[0]["duplicate_status"]["content_fingerprint"]["in_duplicate_group"] is True
    assert rows[0]["duplicate_status"]["canonical_candidate"] is True
    assert rows[1]["duplicate_status"]["canonical_candidate"] is False

    assert rows[0]["explicit_company_tags"] == {
        "values": ["TCS"],
        "source_fields": ["companies"],
        "relation": "unverified",
    }
    assert rows[0]["explicit_taxonomy"]["skills"]["values"] == ["aptitude.percentages"]
    assert rows[0]["explicit_taxonomy"]["concepts"]["values"] == ["percentage_of_a_number"]
    assert rows[0]["explicit_taxonomy"]["patterns"]["values"] == ["percentage_change"]
    assert rows[0]["educational_contract_flags"]["explanation_present"] is True
    assert rows[0]["educational_contract_flags"]["hidden_grading_contract_present"] is False
    assert rows[2]["educational_contract_flags"]["options_present"] is False

    serialized = json.dumps(ledger, sort_keys=True)
    for forbidden in (
        "private prompt",
        "private invalid prompt",
        "private explanation",
        "private solution",
        "private hint",
        "private constraint",
        "private-provenance",
        "correct_answer",
        "hidden_test_cases",
        "source_url",
    ):
        assert forbidden not in serialized
    assert path.read_bytes() == before


def test_ledger_limit_offset_and_global_batch_selector(tmp_path):
    records = [_record(f"q-{index}", question=f"private prompt {index}") for index in range(501)]
    path = _write_fixture(tmp_path, records)

    ledger = build_recovery_ledger(
        backend_root=tmp_path,
        batch_size=500,
        batch_selector="1",
        offset=0,
        limit=1,
    )

    assert ledger["scope"]["selected_batch_indexes"] == [1]
    assert ledger["summary"]["total_records"] == 501
    assert ledger["summary"]["selected_records_before_window"] == 1
    assert ledger["summary"]["ledger_records"] == 1
    assert ledger["records"][0]["source_row"] == 500
    assert ledger["records"][0]["source_sha256"]
    assert path.exists()


def test_cli_emits_machine_readable_quarantine_ledger(tmp_path, capsys):
    _write_fixture(tmp_path, [_record("cli-1")])

    assert main(
        [
            "--backend-root",
            str(tmp_path),
            "--batch-selector",
            "all",
            "--offset",
            "0",
            "--limit",
            "1",
        ]
    ) == 0
    ledger = json.loads(capsys.readouterr().out)

    assert ledger["ledger_version"] == LEDGER_VERSION
    assert len(ledger["records"]) == 1
    assert ledger["records"][0]["publication_decision"] == PUBLICATION_DECISION
