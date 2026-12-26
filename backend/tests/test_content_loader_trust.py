"""Trust-boundary regressions for the current file + PostgreSQL release path."""
from __future__ import annotations

import json

from app.services import content_loader
from app.services.question_release import digest, resolve_release


def _question(**overrides):
    raw = {
        "id": "trust-test-1",
        "question": "Which value is returned?",
        "type": "mcq",
        "topic": "percentages",
        "difficulty": "easy",
        "options": ["0", "1"],
        "correct_index": 1,
        "trust_status": "human_reviewed",
        "serving_status": "UNPUBLISHED",
    }
    raw.update(overrides)
    return raw


def _metadata(raw, **overrides):
    metadata = {
        "question_id": raw["id"],
        "trust_status": "TRUSTED",
        "serving_status": "PUBLISHED",
        "is_active": True,
        "content_version": "fixture-v1",
        "content_hash": digest(raw),
        "canonical_skill_id": "dsa.arrays",
        "estimated_minutes": 5,
    }
    metadata.update(overrides)
    return metadata


def load_one(monkeypatch, tmp_path, record):
    path = tmp_path / "candidate.json"
    path.write_text(json.dumps(record), encoding="utf-8")
    monkeypatch.setattr(content_loader, "_CONTENT_ROOT", str(tmp_path))
    loaded = content_loader.load_question(record["id"])
    assert loaded == record
    return loaded


def test_file_loader_does_not_promote_source_label(monkeypatch, tmp_path):
    raw = load_one(
        monkeypatch,
        tmp_path,
        _question(trust_status="human_reviewed", serving_status="UNPUBLISHED"),
    )

    assert resolve_release(raw, _metadata(raw, trust_status="HUMAN_REVIEWED", serving_status="UNPUBLISHED")) is None


def test_reviewed_source_label_is_not_release_authority(monkeypatch, tmp_path):
    raw = load_one(
        monkeypatch,
        tmp_path,
        _question(
            review_evidence={
                "reviewer": "human:content-reviewer",
                "reviewed_at": "2026-11-10T10:00:00Z",
                "decision": "approved",
            }
        ),
    )

    assert resolve_release(raw, _metadata(raw, trust_status="HUMAN_REVIEWED")) is None
    assert resolve_release(raw, _metadata(raw)) is not None


def test_release_requires_independent_content_binding(monkeypatch, tmp_path):
    raw = load_one(
        monkeypatch,
        tmp_path,
        _question(trust_status="verified", serving_status="PUBLISHED"),
    )

    assert resolve_release(raw, _metadata(raw, content_hash="0" * 64)) is None
    assert resolve_release(raw, _metadata(raw)) is not None


def test_verified_source_label_without_database_release_is_quarantined(monkeypatch, tmp_path):
    raw = load_one(
        monkeypatch,
        tmp_path,
        _question(trust_status="verified", serving_status="PUBLISHED"),
    )

    assert resolve_release(raw, _metadata(raw, serving_status="QUARANTINED")) is None


def test_missing_provenance_is_not_fabricated(monkeypatch, tmp_path):
    raw = _question()
    raw.pop("trust_status")
    raw.pop("serving_status")
    loaded = load_one(monkeypatch, tmp_path, raw)

    assert "source" not in loaded
    assert resolve_release(loaded, _metadata(loaded, content_hash=digest(loaded))) is not None
