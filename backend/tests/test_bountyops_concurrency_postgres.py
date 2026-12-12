"""Concurrent independent assessments against real local PostgreSQL.

Every contender owns a distinct connection and transaction. Only synthetic
questions and users in a fresh, uniquely named schema are used. A hard process
kill can leave that schema behind; its name is printed before creation.
"""
import asyncio
import os
from pathlib import Path
from urllib.parse import urlsplit
from uuid import UUID, uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.models import Base
from app.models.content import QuestionMetadata
from app.models.identity import User
from app.models.learning import (BKTObservation, LearnerSkillState, LearningAttempt,
                                 LearningEvidence, LearningSession, QuestionEncounter, Skill)
from app.services import question_store, released_assessment as checks
from app.services.question_release import digest


async def race(factory, calls):
    """Barrier after checkout, before invoking the actual service operation."""
    barrier = asyncio.Barrier(len(calls))
    pids = set()

    async def worker(call):
        try:
            async with factory.begin() as db:
                pids.add((await db.execute(text('SELECT pg_backend_pid()'))).scalar_one())
                await barrier.wait()
                value = await call(db)
            # Report success only after transaction commit.
            return 200, value
        except HTTPException as exc:
            return exc.status_code, None

    async def run():
        async with asyncio.TaskGroup() as group:
            tasks = [group.create_task(worker(call)) for call in calls]
        return [task.result() for task in tasks]

    results = await asyncio.wait_for(run(), timeout=45)
    assert len(pids) == len(calls), 'Contenders did not use separate PostgreSQL connections'
    return results


@pytest.mark.asyncio
@pytest.mark.parametrize('scenario', ['same_operation', 'competing_operations'])
async def test_concurrent_assessment(monkeypatch, scenario):
    url = os.environ.get('SUPABASE_DB_URL', '')
    parsed = urlsplit(url)
    root = Path(__file__).resolve().parents[2]
    if (parsed.scheme != 'postgresql+asyncpg' or parsed.hostname not in {'localhost', '127.0.0.1'}
            or parsed.port != 5432 or parsed.path != '/bountycode_test' or not parsed.username
            or parsed.query or parsed.fragment or any((p / '.env').exists() for p in (root, root / 'backend'))):
        pytest.fail('Requires explicit local bountycode_test URL and no root/backend .env')
    workers = int(os.environ.get('BOUNTYOPS_RACE_WORKERS', '4'))
    assert 2 <= workers <= 8
    schema = 'bountyops_race_' + uuid4().hex
    print(f'Concurrency fixture schema: {schema}; scenario={scenario}; workers={workers}', flush=True)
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
        q = {'id': 'race-fixture', 'type': 'mcq', 'topic': 'variables', 'difficulty': 'medium',
             'question': 'Which is an integer?', 'options': ['4', 'text'], 'correct_index': 0,
             'assessment_only': True, 'explanation': '4 is an integer.'}
        monkeypatch.setattr(question_store, 'get_source_question', lambda bank, qid: q if bank == 'fixture' and qid == q['id'] else None)
        async with factory.begin() as db:
            user = User(email='race@example.invalid', name='Race fixture', password_hash='fixture')
            other = User(email='other@example.invalid', name='Other fixture', password_hash='fixture')
            skill = 'coding.variables'
            db.add_all([user, other, Skill(name=skill, topic='coding', difficulty='medium', is_active=True)])
            db.add(QuestionMetadata(question_id=q['id'], topic=q['topic'], difficulty=q['difficulty'],
                                    trust_status='TRUSTED', serving_status='PUBLISHED', is_active=True,
                                    content_bank='fixture', content_version='v1', content_hash=digest(q),
                                    canonical_skill_id=skill, estimated_minutes=2))
            await db.flush()
            uid, other_id = user.id, other.id
        # A burst of starts must create one session and one encounter.
        starts = await race(factory, [lambda db: checks.start(db, uid, skill)] * workers)
        assert all(code == 200 for code, _ in starts), starts
        first = starts[0][1]
        assert all(view == first for _, view in starts), starts
        sid = UUID(first['session_id'])
        async with factory.begin() as db:
            for model in (LearningSession, QuestionEncounter):
                assert (await db.execute(select(func.count()).select_from(model))).scalar_one() == 1
            assert (await db.execute(select(func.count()).select_from(LearningAttempt))).scalar_one() == 0
        # Reject cross-account and stale-version submissions without writes.
        for caller, version, expected in [(other_id, 'v1', 404), (uid, 'stale', 409)]:
            with pytest.raises(HTTPException) as exc:
                async with factory.begin() as db:
                    await checks.answer(db, caller, sid, uuid4(), '0', version)
            assert exc.value.status_code == expected
        async with factory.begin() as db:
            assert (await db.execute(select(func.count()).select_from(LearningAttempt))).scalar_one() == 0
        op = uuid4()
        operations = [(op, '0')] * workers if scenario == 'same_operation' else [(uuid4(), str(i % 2)) for i in range(workers)]
        def submit(operation, option):
            return lambda db: checks.answer(db, uid, sid, operation, option, 'v1')
        answers = await race(factory, [submit(operation, option) for operation, option in operations])
        accepted = [i for i, (code, _) in enumerate(answers) if code == 200]
        if scenario == 'same_operation':
            assert len(accepted) == workers, answers
            assert all(result == answers[0][1] for _, result in answers), answers
        else:
            assert len(accepted) == 1, answers
            assert all(code in (200, 409) for code, _ in answers), answers
        winner = accepted[0]
        verdict = answers[winner][1]
        operation, option = operations[winner]
        assert verdict['completed'] is True
        assert verdict['result']['correct'] is (option == '0')
        async with factory.begin() as db:
            assert await checks.answer(db, uid, sid, operation, option, 'v1') == verdict
            for model in (LearningSession, QuestionEncounter, LearningAttempt, LearningEvidence, BKTObservation, LearnerSkillState):
                assert (await db.execute(select(func.count()).select_from(model))).scalar_one() == 1, model.__name__
            state = (await db.execute(select(LearnerSkillState))).scalar_one()
            assert state.user_id == uid and state.total_attempts == 1
            attempt = (await db.execute(select(LearningAttempt))).scalar_one()
            assert attempt.user_id == uid and attempt.assessment_session_id == sid
            assert str(attempt.id) == verdict['result']['attempt_id']
            assert attempt.passed is (option == '0')
    finally:
        if engine is not None:
            await engine.dispose()
        try:
            if created:
                async with admin.begin() as db:
                    await db.execute(text('DROP SCHEMA ' + schema + ' CASCADE'))
        finally:
            await admin.dispose()
