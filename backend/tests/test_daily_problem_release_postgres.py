"""Daily challenge selection must pass the live PostgreSQL release boundary."""
from copy import deepcopy

import pytest

from app.models.content import QuestionMetadata
from app.routes import daily_problem
from app.services import question_store
from app.services.question_release import digest
from tests.pg_release_fixture import release_pg


def _coding_question(question_id: str, topic: str = "Arrays") -> dict:
    return {
        "id": question_id,
        "type": "coding",
        "topic": topic,
        "difficulty": "medium",
        "question": "Read one integer and print its value plus one.",
        "language": "python",
        "visible_test_cases": [{"input": "1", "expected": "2"}],
        "hidden_test_cases": [
            {"input": "0", "expected": "1"},
            {"input": "-1", "expected": "0"},
        ],
    }


@pytest.mark.asyncio
async def test_daily_picker_uses_live_released_and_source_bound_postgres_rows(release_pg, monkeypatch):
    factory, _ = release_pg
    source = {
        "daily-pg-live": _coding_question("daily-pg-live"),
        "daily-pg-revoked": _coding_question("daily-pg-revoked"),
        "daily-pg-stale-hash": _coding_question("daily-pg-stale-hash"),
    }
    monkeypatch.setattr(question_store, "get_source_question",
                        lambda bank, question_id: deepcopy(source.get(question_id)))

    async with factory.begin() as session:
        session.add_all([
            QuestionMetadata(
                question_id="daily-pg-live", topic="Arrays", difficulty="medium",
                trust_status="TRUSTED", serving_status="PUBLISHED", is_active=True,
                content_bank="fixture", content_version="fixture-v1",
                content_hash=digest(source["daily-pg-live"]),
                canonical_skill_id="coding.arrays", estimated_minutes=2,
            ),
            QuestionMetadata(
                question_id="daily-pg-revoked", topic="Arrays", difficulty="medium",
                trust_status="TRUSTED", serving_status="REVOKED", is_active=True,
                content_bank="fixture", content_version="fixture-v1",
                content_hash=digest(source["daily-pg-revoked"]),
                canonical_skill_id="coding.arrays", estimated_minutes=2,
            ),
            QuestionMetadata(
                question_id="daily-pg-stale-hash", topic="Arrays", difficulty="medium",
                trust_status="TRUSTED", serving_status="PUBLISHED", is_active=True,
                content_bank="fixture", content_version="fixture-v1",
                content_hash="0" * 64,
                canonical_skill_id="coding.arrays", estimated_minutes=2,
            ),
        ])
        await session.flush()

        candidates = await question_store.find({"type": "coding", "difficulty": "medium"}, session=session)
        private = await question_store.get_grading_question("daily-pg-live", session=session)
        selected = await daily_problem._pick_problem(
            {"topic": "Arrays", "difficulty": "medium"}, "2027-01-02", session,
        )

        assert [item["id"] for item in candidates] == ["daily-pg-live"]
        assert selected is not None and selected["id"] == "daily-pg-live"
        assert private is not None
        assert len(private["hidden_test_cases"]) == 2
        assert "hidden_test_cases" not in candidates[0]
        assert "_release_source" in private


@pytest.mark.asyncio
async def test_daily_picker_returns_unavailable_when_database_has_no_released_contract(release_pg, monkeypatch):
    factory, _ = release_pg
    raw = _coding_question("daily-pg-not-published")
    monkeypatch.setattr(question_store, "get_source_question", lambda bank, question_id: deepcopy(raw))

    async with factory.begin() as session:
        session.add(QuestionMetadata(
            question_id=raw["id"], topic="Arrays", difficulty="medium",
            trust_status="TRUSTED", serving_status="UNPUBLISHED", is_active=True,
            content_bank="fixture", content_version="fixture-v1", content_hash=digest(raw),
            canonical_skill_id="coding.arrays", estimated_minutes=2,
        ))
        await session.flush()
        selected = await daily_problem._pick_problem(
            {"topic": "Arrays", "difficulty": "medium"}, "2027-01-02", session,
        )
        assert selected is None
