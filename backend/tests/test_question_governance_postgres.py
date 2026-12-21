"""Real PostgreSQL release operator smoke test using only disposable fixtures."""
from copy import deepcopy

import pytest
from sqlalchemy import select

from app.models.content import QuestionMetadata, TrustRecord
from app.models.learning import Skill
from app.services import question_store as store
from scripts import question_release as operator
from tests.pg_release_fixture import release_pg
from tests.test_question_governance import SKILL, arguments, mcq


@pytest.mark.asyncio
async def test_fixture_release_lifecycle_persists_audit_and_revocation(release_pg, monkeypatch):
    factory, _ = release_pg
    raw = mcq()
    async with factory.begin() as db:
        db.add(Skill(name=SKILL, topic="aptitude", difficulty="easy"))
    monkeypatch.setattr(operator, "get_session_factory", lambda: factory)
    monkeypatch.setattr(operator, "get_source_question", lambda *_: deepcopy(raw))
    monkeypatch.setattr(store, "get_source_question", lambda *_: deepcopy(raw))
    async def snapshot():
        async with factory() as db:
            metadata = (await db.execute(select(QuestionMetadata))).scalar_one()
            history = (await db.execute(select(TrustRecord))).scalars().all()
            student = await store.get_student_question(raw["id"], session=db)
            return metadata, history, student

    await operator.run(arguments(raw, "register"))
    with pytest.raises(ValueError, match="Only independently"):
        await operator.run(arguments(raw, "publish"))
    metadata, history, student = await snapshot()
    assert metadata.trust_status == "UNVERIFIED" and len(history) == 1 and student is None

    for action in ("automated_checked", "human_reviewed", "trust", "publish"):
        await operator.run(arguments(raw, action))
    metadata, history, student = await snapshot()
    assert metadata.trust_status == "TRUSTED" and metadata.serving_status == "PUBLISHED"
    assert len(history) == 5 and student["id"] == raw["id"]
    assert "correct_index" not in student and "explanation" not in student

    await operator.run(arguments(raw, "revoke"))
    with pytest.raises(ValueError, match="Terminal"):
        await operator.run(arguments(raw, "register"))
    metadata, history, student = await snapshot()
    assert metadata.serving_status == "REVOKED" and metadata.is_active is False
    assert len(history) == 6 and student is None
    assert {event.review_notes.split(" | ")[0] for event in history} == {
        "register", "automated_checked", "human_reviewed", "trust", "publish", "revoke"}
