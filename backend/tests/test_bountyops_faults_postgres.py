"""Synthetic fault probes for the real assessment transaction.
No production service disruption. Each scenario uses a disposable local schema.
A hard kill may leave the printed schema behind.
"""
import os
from pathlib import Path
from urllib.parse import urlsplit
from uuid import UUID, uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy import func, select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.models import Base
from app.models.content import QuestionMetadata
from app.models.identity import User
from app.models.learning import (BKTObservation, LearnerSkillState, LearningAttempt,
                                 LearningEvidence, LearningSession, QuestionEncounter, Skill,
                                 ReviewCard, RepairMission)
from app.services import question_store, released_assessment as checks
from app.services.question_release import digest

SCENARIOS = ('after_correct_activity', 'after_wrong_activity', 'release_unavailable',
             'database_lock_timeout', 'lost_response')
CORE = (LearningAttempt, LearningEvidence, BKTObservation, LearnerSkillState)


class InjectedFailure(RuntimeError):
    pass


async def assert_unanswered(factory, sid):
    async with factory.begin() as db:
        for model in (*CORE, ReviewCard, RepairMission):
            assert (await db.execute(select(func.count()).select_from(model))).scalar_one() == 0, model.__name__
        for model in (LearningSession, QuestionEncounter):
            assert (await db.execute(select(func.count()).select_from(model))).scalar_one() == 1, model.__name__
        row = await db.get(LearningSession, sid)
        assert row is not None and row.completed is False
        assert not (row.step_results or {}).get('submission')
        assert row.completed_at is None


@pytest.mark.asyncio
@pytest.mark.parametrize('scenario', SCENARIOS)
async def test_assessment_fault_recovery(monkeypatch, scenario):
    url = os.environ.get('SUPABASE_DB_URL', '')
    parsed = urlsplit(url)
    root = Path(__file__).resolve().parents[2]
    if (parsed.scheme != 'postgresql+asyncpg' or parsed.hostname not in {'localhost', '127.0.0.1'}
            or parsed.port != 5432 or parsed.path != '/bountycode_test' or not parsed.username
            or parsed.query or parsed.fragment or any((p / '.env').exists() or (p / '.env').is_symlink() for p in (root, root / 'backend'))):
        pytest.fail('Requires explicit local bountycode_test URL and no root/backend .env')
    workers = 2
    schema = 'bountyops_fault_' + uuid4().hex
    print(f'Fault fixture schema: {schema}; scenario={scenario}; workers={workers}', flush=True)
    settings = {'lock_timeout': '10000', 'statement_timeout': '20000'}
    admin = create_async_engine(url, connect_args={'server_settings': settings})
    engine = None
    created = False
    try:
        async with admin.begin() as db:
            assert (await db.execute(text('SELECT current_database()'))).scalar_one() == 'bountycode_test'
            await db.execute(text('CREATE SCHEMA ' + schema))
        created = True
        engine = create_async_engine(url, pool_size=workers, max_overflow=0, pool_timeout=15,
                                     isolation_level='READ COMMITTED',
                                     connect_args={'server_settings': {**settings, 'search_path': schema}})
        async with engine.begin() as db:
            assert (await db.execute(text('SELECT current_schema()'))).scalar_one() == schema
            await db.run_sync(Base.metadata.create_all)
        factory = async_sessionmaker(engine, expire_on_commit=False)
        q = {'id': 'fault-fixture', 'type': 'mcq', 'topic': 'variables', 'difficulty': 'medium',
             'question': 'Which is an integer?', 'options': ['4', 'text'], 'correct_index': 0,
             'assessment_only': True, 'explanation': '4 is an integer.'}
        monkeypatch.setattr(question_store, 'get_source_question', lambda bank, qid: q if bank == 'fixture' and qid == q['id'] else None)
        async with factory.begin() as db:
            user = User(email='fault@example.invalid', name='Fault fixture', password_hash='fixture')
            skill = 'coding.variables'
            db.add_all([user, Skill(name=skill, topic='coding', difficulty='medium', is_active=True)])
            db.add(QuestionMetadata(question_id=q['id'], topic=q['topic'], difficulty=q['difficulty'],
                                    trust_status='TRUSTED', serving_status='PUBLISHED', is_active=True,
                                    content_bank='fixture', content_version='v1', content_hash=digest(q),
                                    canonical_skill_id=skill, estimated_minutes=2))
            await db.flush()
            uid = user.id
        async with factory.begin() as db:
            first = await checks.start(db, uid, skill)
        sid = UUID(first['session_id'])
        op = uuid4()
        option = '1' if scenario == 'after_wrong_activity' else '0'

        async def submit(db):
            return await checks.answer(db, uid, sid, op, option, 'v1')

        await assert_unanswered(factory, sid)
        if scenario.startswith('after_'):
            original = checks.PostgresLearningService.record_activity
            async def fail_after_write(self, *args, **kwargs):
                result = await original(self, *args, **kwargs)
                assert result.get('bkt_updated') is True
                # Establish that real database writes happened before the fault.
                for model in CORE:
                    assert (await self.session.execute(select(func.count()).select_from(model))).scalar_one() == 1
                if option == '1':
                    for model in (ReviewCard, RepairMission):
                        assert (await self.session.execute(select(func.count()).select_from(model))).scalar_one() == 1
                raise InjectedFailure('synthetic failure after activity writes')
            with monkeypatch.context() as fault:
                fault.setattr(checks.PostgresLearningService, 'record_activity', fail_after_write)
                with pytest.raises(InjectedFailure, match='synthetic failure after activity writes'):
                    async with factory.begin() as db:
                        await submit(db)
        elif scenario == 'release_unavailable':
            # A missing grading source must fail closed, not award evidence.
            with monkeypatch.context() as fault:
                fault.setattr(question_store, 'get_source_question', lambda bank, qid: None)
                with pytest.raises(HTTPException) as exc:
                    async with factory.begin() as db:
                        await submit(db)
                assert exc.value.status_code == 409
        elif scenario == 'database_lock_timeout':
            # Hold a real PostgreSQL row lock in a separate transaction.
            async with factory.begin() as holder:
                await holder.execute(select(User.id).where(User.id == uid).with_for_update())
                with pytest.raises(DBAPIError) as exc:
                    async with factory.begin() as db:
                        assert (await db.execute(text('SELECT pg_backend_pid()'))).scalar_one() != (await holder.execute(text('SELECT pg_backend_pid()'))).scalar_one()
                        await db.execute(text("SET LOCAL lock_timeout = '150ms'"))
                        await submit(db)
                orig = exc.value.orig
                assert (getattr(orig, 'sqlstate', None) or getattr(orig, 'pgcode', None)) == '55P03'
        elif scenario == 'lost_response':
            # Commit the operation, then simulate the caller losing its response.
            # This is not an actual network disconnect.
            async with factory.begin() as db:
                committed = await submit(db)
            assert committed['completed'] is True
        else:
            pytest.fail('Unknown fault scenario')

        if scenario != 'lost_response':
            await assert_unanswered(factory, sid)
        # Dependency restored / lock released: retry with the identical operation.
        async with factory.begin() as db:
            verdict = await submit(db)
        assert verdict['completed'] is True
        assert verdict['result']['correct'] is (option == '0')
        if scenario == 'lost_response':
            assert verdict == committed
        async with factory.begin() as db:
            assert await submit(db) == verdict
            for model in (*CORE, LearningSession, QuestionEncounter):
                assert (await db.execute(select(func.count()).select_from(model))).scalar_one() == 1, model.__name__
            attempt = (await db.execute(select(LearningAttempt))).scalar_one()
            state = (await db.execute(select(LearnerSkillState))).scalar_one()
            assert attempt.user_id == uid and attempt.assessment_session_id == sid
            assert str(attempt.id) == verdict['result']['attempt_id']
            assert attempt.passed is (option == '0')
            assert state.user_id == uid and state.total_attempts == 1
            assert (await db.get(LearningSession, sid)).completed is True
            if option == '1':
                for model in (ReviewCard, RepairMission):
                    assert (await db.execute(select(func.count()).select_from(model))).scalar_one() == 1
    finally:
        if engine is not None:
            await engine.dispose()
        try:
            if created:
                async with admin.begin() as db:
                    await db.execute(text('DROP SCHEMA ' + schema + ' CASCADE'))
        finally:
            await admin.dispose()
