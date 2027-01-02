"""Daily challenge selection must pass the live PostgreSQL release boundary."""
from copy import deepcopy
import asyncio

import pytest
from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.models.assessments import SolvedProblem
from app.models.content import QuestionMetadata
from app.models.gamification import XPEventLedger
from app.models.identity import User
from app.routes import daily_problem
from app.services import question_store
from app.services.question_release import digest
from app.repositories.assessments import SolvedProblemRepository
from tests.pg_release_fixture import isolated_pg_engine, release_pg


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


@pytest.mark.asyncio
async def test_daily_submit_user_lock_serializes_concurrent_duplicate_checks(isolated_pg_engine):
    factory = async_sessionmaker(isolated_pg_engine, expire_on_commit=False)
    async with factory.begin() as session:
        user = User(email="daily-lock@example.invalid", name="Daily lock", password_hash="fixture")
        session.add(user)
        await session.flush()
        user_id = user.id

    first, second = factory(), factory()
    await first.begin()
    await second.begin()
    try:
        await SolvedProblemRepository(first).lock_user_submission(user_id)
        waiting = asyncio.create_task(SolvedProblemRepository(second).lock_user_submission(user_id))
        await asyncio.sleep(0.05)
        assert not waiting.done(), "second daily submit check must wait for the first transaction"
        await first.commit()
        await asyncio.wait_for(waiting, timeout=2)
    finally:
        if first.in_transaction():
            await first.rollback()
        if second.in_transaction():
            await second.rollback()
        await first.close()
        await second.close()


@pytest.mark.asyncio
async def test_concurrent_daily_submissions_create_one_solve_and_one_reward(isolated_pg_engine, monkeypatch):
    factory = async_sessionmaker(isolated_pg_engine, expire_on_commit=False)
    async with factory.begin() as session:
        user = User(email="daily-race@example.invalid", name="Daily race", password_hash="fixture")
        session.add(user)
        await session.flush()
        user_id = user.id

    problem = {
        "id": "daily-race-question", "type": "coding", "topic": "Arrays", "difficulty": "medium",
        "visible_test_cases": [{"input": "1", "expected": "2"}],
        "hidden_test_cases": [{"input": "2", "expected": "3"}, {"input": "3", "expected": "4"}],
    }

    async def get_grading_question(question_id, *, session):
        return problem if question_id == problem["id"] else None

    async def pick(config, day_key, session):
        return problem

    class Executor:
        async def execute_code(self, code, language, stdin, timeout):
            return {"success": True, "stdout": str(int(stdin) + 1)}

    monkeypatch.setattr(daily_problem, "get_grading_question", get_grading_question)
    monkeypatch.setattr(daily_problem, "_pick_problem", pick)
    monkeypatch.setattr(daily_problem, "CodeExecutionEngine", Executor)

    async def submit_once():
        async with factory() as session:
            try:
                result = await daily_problem.submit_daily_problem(
                    problem_id=problem["id"], code="print(int(input()) + 1)", language="python",
                    user={"id": str(user_id), "role": "sde"}, session=session,
                )
                await session.commit()
                return result
            except HTTPException as error:
                await session.rollback()
                return error

    results = await asyncio.gather(submit_once(), submit_once())
    successes = [item for item in results if isinstance(item, dict)]
    conflicts = [item for item in results if isinstance(item, HTTPException)]
    assert len(successes) == len(conflicts) == 1
    assert conflicts[0].status_code == 400
    async with factory() as session:
        solved = await session.scalar(select(func.count()).select_from(SolvedProblem).where(
            SolvedProblem.user_id == user_id, SolvedProblem.problem_id == problem["id"]))
        ledger = await session.scalar(select(func.count()).select_from(XPEventLedger).where(
            XPEventLedger.user_id == user_id,
            XPEventLedger.idempotency_key == f"daily-problem:{daily_problem._today_key()}:{problem['id']}"))
    assert solved == ledger == 1


@pytest.mark.asyncio
async def test_daily_leaderboard_repository_selects_completed_window_and_orders_fastest_first(release_pg):
    from datetime import datetime, timezone

    factory, user_id = release_pg
    start = datetime(2027, 1, 2, tzinfo=timezone.utc)
    end = datetime(2027, 1, 3, tzinfo=timezone.utc)
    async with factory.begin() as session:
        session.add_all([
            SolvedProblem(user_id=user_id, problem_id="slow", problem_type="coding",
                          status="solved", score=100, time_taken_seconds=90,
                          created_at=datetime(2027, 1, 2, 12, tzinfo=timezone.utc)),
            SolvedProblem(user_id=user_id, problem_id="fast", problem_type="coding",
                          status="solved", score=80, time_taken_seconds=40,
                          created_at=datetime(2027, 1, 2, 13, tzinfo=timezone.utc)),
            SolvedProblem(user_id=user_id, problem_id="attempt", problem_type="coding",
                          status="attempted", score=50, time_taken_seconds=10,
                          created_at=datetime(2027, 1, 2, 14, tzinfo=timezone.utc)),
            SolvedProblem(user_id=user_id, problem_id="yesterday", problem_type="coding",
                          status="solved", score=100, time_taken_seconds=5,
                          created_at=datetime(2027, 1, 1, 23, 59, tzinfo=timezone.utc)),
        ])
        await session.flush()
        rows = await SolvedProblemRepository(session).list_for_daily_leaderboard(start, end, limit=10)

    assert [row.problem_id for row in rows] == ["fast", "slow"]


@pytest.mark.asyncio
async def test_legacy_daily_submit_wrapper_persists_only_canonically_graded_completion(
    release_pg, monkeypatch
):
    from app.models.learning import DailyChallengeUser
    from app.routes import daily_challenge

    factory, user_id = release_pg
    problem = {
        "id": "legacy-daily-pg", "type": "coding", "topic": "Arrays", "difficulty": "medium",
        "visible_test_cases": [{"input": "1", "expected": "2"}],
        "hidden_test_cases": [{"input": "2", "expected": "3"}],
    }

    async def grading_question(question_id, *, session):
        return problem if question_id == problem["id"] else None

    async def pick(config, day_key, session):
        return problem

    class Executor:
        async def execute_code(self, code, language, stdin, timeout):
            return {"success": True, "stdout": str(int(stdin) + 1)}

    monkeypatch.setattr(daily_problem, "get_grading_question", grading_question)
    monkeypatch.setattr(daily_problem, "_pick_problem", pick)
    monkeypatch.setattr(daily_problem, "CodeExecutionEngine", Executor)

    async with factory.begin() as session:
        result = await daily_challenge.submit_daily_challenge(
            payload=daily_challenge.DailyChallengeSubmission(
                problem_id=problem["id"], code="print(int(input()) + 1)", language="python"
            ),
            user={"id": str(user_id), "role": "sde"},
            session=session,
        )
        assert result["all_passed"] is True
        assert result["status"] == "completed"
        assert result["score"] == 100

    async with factory() as session:
        solve = await session.scalar(select(SolvedProblem).where(
            SolvedProblem.user_id == user_id,
            SolvedProblem.problem_id == problem["id"],
            SolvedProblem.status == "solved",
        ))
        completion = await session.scalar(select(DailyChallengeUser).where(
            DailyChallengeUser.user_id == user_id,
            DailyChallengeUser.status == "completed",
        ))
        ledger = await session.scalar(select(func.count()).select_from(XPEventLedger).where(
            XPEventLedger.user_id == user_id,
            XPEventLedger.idempotency_key == f"daily-problem:{daily_problem._today_key()}:{problem['id']}",
        ))
    assert solve is not None
    assert completion is not None and completion.score == 100
    assert ledger == 1
