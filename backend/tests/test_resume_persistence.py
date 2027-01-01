"""Authenticated resume routes: real PostgreSQL, no external AI calls."""
import asyncio
import os
from datetime import datetime, timezone
from unittest.mock import AsyncMock
from urllib.parse import urlsplit
from uuid import uuid4

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy import delete, select, text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.database import get_session
from app.middleware import auth
from app.models.career import ResumeMetadata
from app.models.gamification import XPEventLedger
from app.models.identity import User
from app.routes import resume
from app.services import usage
from tests.pg_release_fixture import isolated_pg_engine  # noqa: F401


async def exercise(engine, monkeypatch):
    factory = async_sessionmaker(engine, expire_on_commit=False)
    ids = [uuid4(), uuid4()]
    now = datetime.now(timezone.utc)
    async with factory.begin() as db:
        db.add_all([User(id=uid, email=f"{uid}@example.invalid", name="Fixture",
                         password_hash="fixture", plan="free", monthly_reset_date=now)
                    for uid in ids])
    try:
        monkeypatch.setattr(auth.settings, "AUTH_PROVIDER", "legacy")
        monkeypatch.setattr(auth.cache, "get", AsyncMock(return_value=None))
        monkeypatch.setattr(auth.cache, "set", AsyncMock())
        monkeypatch.setattr(usage.settings, "FREE_TIER_RESUME_LIMIT", 1)
        monkeypatch.setattr(resume, "generate_resume_content", AsyncMock(return_value="Synthetic resume"))
        optimizer = AsyncMock(return_value={"ats_score": 96, "optimized_resume": "Synthetic revision"})
        monkeypatch.setattr(resume, "optimize_ats", optimizer)
        app = FastAPI()
        app.include_router(resume.router)

        async def db_session():
            async with factory.begin() as db:
                yield db
        app.dependency_overrides[get_session] = db_session
        headers = [{"Authorization": f"Bearer {auth.create_access_token(str(uid))}"} for uid in ids]
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            assert (await client.get("/api/v1/resume/history")).status_code == 401
            payload = {"name": "Fixture"}
            # A failure after consumption must roll back the counter.
            resume.generate_resume_content.side_effect = RuntimeError("fixture failure")
            with pytest.raises(RuntimeError, match="fixture failure"):
                await client.post("/api/v1/resume/generate", headers=headers[0], json=payload)
            resume.generate_resume_content.side_effect = None
            # Two simultaneous requests, one remaining slot, exactly one creation.
            responses = await asyncio.gather(*[
                client.post("/api/v1/resume/generate", headers=headers[0], json=payload)
                for _ in range(2)
            ])
            assert sorted(r.status_code for r in responses) == [200, 403]
            rid = next(r.json()["resume_id"] for r in responses if r.status_code == 200)
            owned = await client.get("/api/v1/resume/history", headers=headers[0])
            assert [r["id"] for r in owned.json()["resumes"]] == [rid]
            assert (await client.get("/api/v1/resume/history", headers=headers[1])).json() == {"resumes": []}
            for kind in ("docx", "pdf"):
                assert (await client.get(f"/api/v1/resume/{rid}/export/{kind}", headers=headers[1])).status_code == 404
            body = {"resume_id": rid, "job_description": "Fixture"}
            assert (await client.post("/api/v1/resume/optimize", headers=headers[1], json=body)).status_code == 404
            optimizer.assert_not_awaited()
            for _ in range(2):
                result = await client.post("/api/v1/resume/optimize", headers=headers[0], json=body)
                assert result.status_code == 200, result.text
                assert result.json()["score_provenance"] == "advisory_ai"
        async with factory() as db:
            user = await db.get(User, ids[0])
            assert user.resumes_used == 1
            rows = (await db.execute(select(ResumeMetadata).where(ResumeMetadata.user_id == ids[0]))).scalars().all()
            assert len(rows) == 1 and rows[0].optimized_text == "Synthetic revision"
            assert rows[0].analysis == {} and rows[0].ats_score == 96
            events = (await db.execute(select(XPEventLedger).where(XPEventLedger.user_id == ids[0]))).scalars().all()
            assert {e.idempotency_key for e in events} == {f"resume:create:{rid}", f"resume:optimize:{rid}"}
            assert len(events) == 2 and all(e.score == 0 for e in events)
    finally:
        async with factory.begin() as db:
            await db.execute(delete(User).where(User.id.in_(ids)))


@pytest.mark.asyncio
async def test_resume_persistence_and_concurrent_quota(isolated_pg_engine, monkeypatch):
    await exercise(isolated_pg_engine, monkeypatch)


@pytest.mark.asyncio
async def test_resume_on_migrated_schema(monkeypatch):
    url = os.environ.get("BOUNTYCODE_MIGRATION_TEST_DATABASE_URL")
    if not url:
        pytest.skip("Requires explicitly configured migration-only disposable test database")
    parsed = urlsplit(url)
    assert parsed.scheme == "postgresql" and parsed.hostname in {"127.0.0.1", "localhost"}
    assert parsed.path == "/bountycode_migration_test" and parsed.username
    assert not parsed.query and not parsed.fragment
    engine = create_async_engine(url.replace("postgresql://", "postgresql+asyncpg://", 1),
        connect_args={"server_settings": {"statement_timeout": "20000", "lock_timeout": "10000"}})
    try:
        async with engine.connect() as conn:
            assert (await conn.execute(text("SELECT current_database()"))).scalar_one() == "bountycode_migration_test"
        await exercise(engine, monkeypatch)
    finally:
        await engine.dispose()
