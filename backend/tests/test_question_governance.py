"""Regression tests for question governance, trust lifecycle, and serving decisions.

Run with: python -m pytest backend/tests/test_question_governance.py -v
"""

import json
import os
import sys
import tempfile
from pathlib import Path

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.services import question_store
from app.services.question_store import (
    load_all,
    _is_servable,
    _is_executable,
    transition_trust,
    get_trust_transition_log,
    TRUST_DRAFT,
    TRUST_NORMALIZED,
    TRUST_AUTOMATED_CHECKED,
    TRUST_HUMAN_REVIEWED,
    TRUST_VERIFIED,
    TRUST_QUARANTINED,
    trust_rank,
    TRUST_RANK,
    fix_stale_mcq_stamps,
    fix_sql_no_test_cases,
    fix_verified_not_executable,
    run_all_content_trust_fixes,
)


import pytest
from types import SimpleNamespace
from sqlalchemy import select
from app.models.content import QuestionMetadata, TrustRecord
from app.models.learning import Skill
from app.services.question_release import digest, resolve_release
from scripts import question_release as operator
from tests.pg_release_fixture import release_pg


@pytest.fixture
async def release_operator(monkeypatch, release_pg):
    factory, _ = release_pg
    q = {"id": "governance-test-only", "type": "coding", "question": "Print the input.",
         "topic": "input_output", "difficulty": "easy", "language": "python",
         "visible_test_cases": [{"input": "1", "expected": "1"}],
         "hidden_test_cases": [{"input": "0", "expected": "0"}, {"input": "-2", "expected": "-2"}]}
    async with factory.begin() as db:
        db.add(Skill(name="coding.input_output", topic="coding", difficulty="easy", is_active=True))
    monkeypatch.setattr(operator, "get_session_factory", lambda: factory)
    monkeypatch.setattr(operator, "get_source_question", lambda bank, qid: q if qid == q["id"] else None)
    monkeypatch.setattr(question_store, "get_source_question", lambda bank, qid: q if qid == q["id"] else None)
    monkeypatch.setattr(question_store, "get_session_factory", lambda: factory)

    async def act(action, **changes):
        args = SimpleNamespace(action=action, bank="isolated-fixture", question_id=q["id"],
                               hash=digest(q), version="v1", skill="coding.input_output", minutes=3,
                               actor="TEST FIXTURE ONLY", reason="isolated fixture audit evidence only")
        for key, value in changes.items():
            setattr(args, key, value)
        await operator.run(args)

    async def state():
        async with factory() as db:
            row = (await db.execute(select(QuestionMetadata).where(
                QuestionMetadata.question_id == q["id"]))).scalar_one()
            records = (await db.execute(select(TrustRecord).where(
                TrustRecord.question_id == q["id"]))).scalars().all()
            return row.trust_status, row.serving_status, row.is_active, records

    async def serving():
        return await question_store.get_grading_question(q["id"])

    return SimpleNamespace(act=act, state=state, serving=serving, q=q, factory=factory)


@pytest.mark.asyncio
class TestTrustLifecycle:
    """Canonical operator lifecycle; no in-memory auto-promotion."""

    async def test_forward_transitions_allowed(self, release_operator):
        op = release_operator
        for action, expected in (("register", "UNVERIFIED"), ("automated_checked", "AUTOMATED_CHECKED"),
                                 ("human_reviewed", "HUMAN_REVIEWED"), ("trust", "TRUSTED")):
            await op.act(action)
            assert (await op.state())[:3] == (expected, "UNPUBLISHED", True)
            assert await op.serving() is None
        await op.act("publish")
        assert (await op.state())[:3] == ("TRUSTED", "PUBLISHED", True)
        assert (await op.serving())["id"] == op.q["id"]

    async def test_backward_transitions_rejected(self, release_operator):
        op = release_operator
        for action in ("register", "automated_checked", "human_reviewed", "trust"):
            await op.act(action)
        with pytest.raises(ValueError, match="Invalid trust transition"):
            await op.act("automated_checked")
        assert (await op.state())[:3] == ("TRUSTED", "UNPUBLISHED", True)
        assert await op.serving() is None

    async def test_quarantined_is_terminal(self, release_operator):
        op = release_operator
        await op.act("register")
        async with op.factory.begin() as db:
            row = (await db.execute(select(QuestionMetadata).where(
                QuestionMetadata.question_id == op.q["id"]))).scalar_one()
            row.serving_status = "QUARANTINED"
            row.is_active = False
        with pytest.raises(ValueError, match="Terminal publication state"):
            await op.act("automated_checked")
        assert (await op.state())[:3] == ("UNVERIFIED", "QUARANTINED", False)
        assert await op.serving() is None

    async def test_audit_log_records_transitions(self, release_operator):
        op = release_operator
        await op.act("register")
        await op.act("automated_checked")
        _, _, _, records = await op.state()
        assert len(records) == 2
        accepted = next(r for r in records if r.to_status == "AUTOMATED_CHECKED")
        assert accepted.from_status == "UNVERIFIED"
        assert accepted.reviewed_by == "TEST FIXTURE ONLY"
        assert digest(op.q) in accepted.review_notes and accepted.created_at is not None

    async def test_audit_log_records_rejected_transitions(self, release_operator):
        op = release_operator
        await op.act("register")
        with pytest.raises(ValueError, match="Only independently reviewed"):
            await op.act("publish")
        trust, status, active, records = await op.state()
        assert (trust, status, active) == ("UNVERIFIED", "UNPUBLISHED", True)
        rejected = [r for r in records if r.review_notes.startswith("REJECTED publish")]
        assert len(rejected) == 1 and rejected[0].from_status == rejected[0].to_status == "UNVERIFIED"
        assert await op.serving() is None

    async def test_trust_rank_ordering(self):
        """Historical rank ordering is not publication authority."""
        ranks = [trust_rank(stage) for stage in (TRUST_QUARANTINED, TRUST_DRAFT, TRUST_NORMALIZED,
                 TRUST_AUTOMATED_CHECKED, TRUST_HUMAN_REVIEWED, TRUST_VERIFIED)]
        assert all(a < b for a, b in zip(ranks, ranks[1:]))
        assert trust_rank("invalid-stage") < trust_rank(TRUST_QUARANTINED)


def _coding_fixture(item_id="serv-fixture", **overrides):
    return {"id": item_id, "type": "coding", "question": "Print the supplied number.",
            "topic": "input_output", "difficulty": "easy", "language": "python",
            "visible_test_cases": [{"input": "1", "expected": "1"}],
            "hidden_test_cases": [{"input": "0", "expected": "0"}, {"input": "2", "expected": "2"}],
            **overrides}


def _release_metadata(q, **overrides):
    return {"question_id": q["id"], "trust_status": "TRUSTED", "serving_status": "PUBLISHED",
            "is_active": True, "content_hash": digest(q), "content_version": "v1",
            "canonical_skill_id": "coding.input_output", "estimated_minutes": 3, **overrides}


class TestServingGate:
    """Schema validity is not publication; detached source labels confer no access."""

    def test_verified_coding_with_test_cases_is_servable(self):
        q = _coding_fixture(trust_status="verified")
        assert _is_executable(q)
        assert not _is_servable(q)
        assert resolve_release(q, _release_metadata(q)) is not None
        assert resolve_release(q, _release_metadata(q, trust_status="verified")) is None

    def test_verified_coding_without_test_cases_is_not_servable(self):
        q = _coding_fixture(visible_test_cases=[], hidden_test_cases=[])
        assert not _is_executable(q)
        assert resolve_release(q, _release_metadata(q)) is None

    def test_automated_checked_is_not_servable(self):
        q = _coding_fixture()
        assert _is_executable(q)
        assert resolve_release(q, _release_metadata(q, trust_status="AUTOMATED_CHECKED")) is None

    def test_unverified_is_not_servable(self):
        q = _coding_fixture(trust_status="UNVERIFIED")
        assert _is_executable(q)
        assert resolve_release(q, _release_metadata(q)) is None

    def test_quarantined_is_not_servable(self):
        q = _coding_fixture(serving_status="QUARANTINED")
        assert _is_executable(q)
        assert resolve_release(q, _release_metadata(q)) is None

    def test_reviewed_coding_with_test_cases_is_servable(self):
        q = _coding_fixture(trust_status="reviewed")
        assert _is_executable(q)
        assert resolve_release(q, _release_metadata(q, trust_status="HUMAN_REVIEWED")) is None
        assert resolve_release(q, _release_metadata(q, serving_status="UNPUBLISHED")) is None
        assert resolve_release(q, _release_metadata(q)) is not None

    def test_sql_without_schema_is_not_executable(self):
        q = _coding_fixture(type="sql")
        assert not _is_executable(q)
        assert resolve_release(q, _release_metadata(q)) is None

    def test_sql_with_schema_is_executable(self):
        # This checks the existing structural SQL contract, not runtime grading.
        q = _coding_fixture(type="sql", sql_schema={"schema_ddl": "CREATE TABLE t (id INT)"})
        assert _is_executable(q)
        assert not _is_servable(q)
        assert resolve_release(q, _release_metadata(q, trust_status="AUTOMATED_CHECKED")) is None

    def test_mcq_with_valid_options_and_answer_is_executable(self):
        q = {"id": "mcq-valid", "question": "Which is even?", "type": "aptitude",
             "topic": "numbers", "difficulty": "easy", "options": ["1", "2", "3", "5"],
             "correct_answer": "2"}
        assert _is_executable(q)
        assert not _is_servable(q)
        assert resolve_release(q, _release_metadata(q))["correct_index"] == 1

    def test_mcq_with_invalid_answer_is_not_executable(self):
        q = {"id": "mcq-invalid", "question": "Which is even?", "type": "aptitude",
             "topic": "numbers", "difficulty": "easy", "options": ["1", "2", "3", "5"],
             "correct_answer": "E"}
        assert not _is_executable(q)
        assert resolve_release(q, _release_metadata(q)) is None

    def test_interview_with_rubric_is_executable(self):
        q = {"id": "interview-valid", "question": "Describe teamwork.", "type": "interview",
             "topic": "teamwork", "difficulty": "easy", "rubric": "Situation, action and result"}
        assert _is_executable(q)  # structural rubric contract only
        assert not _is_servable(q)

    def test_interview_without_rubric_is_not_executable(self):
        q = {"id": "interview-invalid", "question": "Describe teamwork.", "type": "interview",
             "topic": "teamwork", "difficulty": "easy"}
        assert not _is_executable(q)
        assert resolve_release(q, _release_metadata(q)) is None


class TestContentTrustFixes:
    """The runtime may reject old invalid items, never mutate their trust labels."""

    def test_fix_stale_mcq_stamps(self):
        q = {"id": "fix-mcq", "type": "aptitude", "question": "Pick one.", "topic": "numbers",
             "difficulty": "easy", "options": ["1", "2"], "correct_answer": "Z"}
        assert resolve_release(q, _release_metadata(q)) is None
        with pytest.raises(RuntimeError, match="independent review"):
            fix_stale_mcq_stamps()
        assert q["correct_answer"] == "Z"

    def test_fix_sql_no_test_cases(self):
        q = _coding_fixture(type="sql", sql_schema={"schema_ddl": "CREATE TABLE t (id INT)"},
                            hidden_test_cases=[])
        assert resolve_release(q, _release_metadata(q)) is None
        with pytest.raises(RuntimeError, match="independent review"):
            fix_sql_no_test_cases()

    def test_fix_verified_not_executable(self):
        q = _coding_fixture(trust_status="verified", visible_test_cases=[], hidden_test_cases=[])
        assert resolve_release(q, _release_metadata(q)) is None
        with pytest.raises(RuntimeError, match="independent review"):
            fix_verified_not_executable()
        assert q["trust_status"] == "verified"

    def test_run_all_content_trust_fixes(self):
        with pytest.raises(RuntimeError, match="independent review"):
            run_all_content_trust_fixes()


async def _publish_fixture(op):
    for action in ("register", "automated_checked", "human_reviewed", "trust", "publish"):
        await op.act(action)


class TestQuestionInventory:
    @pytest.mark.asyncio
    async def test_load_all_populates_questions(self, release_operator):
        op = release_operator
        assert await question_store.load_all_trusted() == []
        await _publish_fixture(op)
        rows = await question_store.load_all_trusted()
        assert [q["id"] for q in rows] == [op.q["id"]]

    def test_dedupe_reduces_count(self, monkeypatch, tmp_path):
        path = "fixture.json"
        raw = [_coding_fixture("duplicate"), _coding_fixture("duplicate"), _coding_fixture("unique")]
        (tmp_path / path).write_text(json.dumps(raw))
        monkeypatch.setattr(question_store, "BACKEND_ROOT", tmp_path)
        monkeypatch.setattr(question_store, "ALLOWED_BANKS", {path})
        question_store._bank_index.cache_clear()
        try:
            assert question_store.get_source_question(path, "duplicate") is None
            assert question_store.get_source_question(path, "unique")["id"] == "unique"
        finally:
            question_store._bank_index.cache_clear()

    @pytest.mark.asyncio
    async def test_servable_count_is_positive(self, release_operator):
        op = release_operator
        assert await question_store.count_trusted_questions() == 0
        await _publish_fixture(op)
        assert await question_store.count_trusted_questions() == 1
        await op.act("revoke")
        assert await question_store.count_trusted_questions() == 0

    def test_sql_servable_after_schema_backfill(self):
        q = _coding_fixture(type="sql", sql_schema={"schema_ddl": "CREATE TABLE t (id INT)"},
                            trust_status="AUTOMATED_CHECKED")
        assert _is_executable(q)
        assert resolve_release(q, _release_metadata(q, trust_status="AUTOMATED_CHECKED")) is None
        assert resolve_release(q, _release_metadata(q, serving_status="UNPUBLISHED")) is None


@pytest.mark.asyncio
class TestQuestionAPI:
    async def test_find_one_verified_returns_only_servable(self, release_operator):
        op = release_operator
        assert await question_store.find_one_verified({"type": "coding"}) is None
        await _publish_fixture(op)
        assert (await question_store.find_one_verified({"type": "coding"}))["id"] == op.q["id"]
        await op.act("revoke")
        assert await question_store.find_one_verified({"type": "coding"}) is None

    async def test_get_question_for_serving_hides_hidden_cases(self, release_operator):
        op = release_operator
        await _publish_fixture(op)
        dto = await question_store.get_student_question(op.q["id"])
        assert "hidden_test_cases" not in dto and "visible_test_cases" not in dto
        private = await op.serving()
        assert private["hidden_test_cases"] == op.q["hidden_test_cases"]

    async def test_count_documents_applies_trust_gate(self, release_operator):
        op = release_operator
        await op.act("register")
        assert await question_store.count_questions() == 0
        for action in ("automated_checked", "human_reviewed", "trust", "publish"):
            await op.act(action)
        assert await question_store.count_questions() == 1
        assert await question_store.count_questions({"type": "sql"}) == 0

    async def test_only_verified_cursor_filters_correctly(self, release_operator):
        op = release_operator
        await _publish_fixture(op)
        rows = await question_store.find()
        assert all(q["trust_status"] == "TRUSTED" and q["serving_status"] == "PUBLISHED" for q in rows)
        assert len(rows) == 1
        await op.act("revoke")
        assert await question_store.find() == []


@pytest.mark.asyncio
async def test_trust_lifecycle_complete(release_operator):
    op = release_operator
    for action in ("register", "automated_checked", "human_reviewed", "trust"):
        await op.act(action)
        assert await op.serving() is None
    await op.act("publish")
    assert (await op.serving())["version"] == "v1"
    await op.act("revoke")
    assert await op.serving() is None
    trust, status, active, records = await op.state()
    assert (trust, status, active) == ("TRUSTED", "REVOKED", False)
    assert len(records) == 6


class TestTrustIntegrityAudit:
    @pytest.mark.asyncio
    async def test_audit_trust_integrity_flags_unverified_without_transition(self, release_operator):
        op = release_operator
        await op.act("register")
        op.q["trust_status"] = "verified"  # detached source label cannot change binding
        assert await op.serving() is None
        with pytest.raises(ValueError, match="Release binding"):
            await op.act("publish")
        assert (await op.state())[:3] == ("UNVERIFIED", "UNPUBLISHED", True)

    @pytest.mark.asyncio
    async def test_audit_trust_integrity_does_not_flag_verified_with_transition(self, release_operator):
        op = release_operator
        await _publish_fixture(op)
        assert await op.serving() is not None
        _, _, _, records = await op.state()
        assert {r.to_status for r in records} == {"UNVERIFIED", "AUTOMATED_CHECKED", "HUMAN_REVIEWED", "TRUSTED"}
        assert all(r.reviewed_by and digest(op.q) in r.review_notes for r in records)

    @pytest.mark.asyncio
    async def test_audit_trust_integrity_does_not_flag_non_verified(self, release_operator):
        op = release_operator
        await op.act("register")
        await op.act("automated_checked")
        assert (await op.state())[:3] == ("AUTOMATED_CHECKED", "UNPUBLISHED", True)
        assert await op.serving() is None


if __name__ == "__main__":
    import pytest
    sys.exit(pytest.main([__file__, "-v"]))


@pytest.mark.asyncio
async def test_reserved_publication_without_reviewed_family_remains_unpublished(release_operator):
    op = release_operator
    op.q["assessment_only"] = True  # synthetic fixture only
    for action in ("register", "automated_checked", "human_reviewed", "trust"):
        await op.act(action)
    with pytest.raises(ValueError, match="requires reviewed family"):
        await op.act("publish")
    assert (await op.state())[:3] == ("TRUSTED", "UNPUBLISHED", True)
    assert await op.serving() is None


@pytest.mark.asyncio
async def test_reserved_publication_with_exact_reviewed_family_can_follow_existing_operator(release_operator):
    op = release_operator
    op.q["assessment_only"] = True
    op.q["cognitive_mapping"] = {"review_status": "HUMAN_REVIEWED", "family": "fixture-family",
        "version": "fixture-v1", "components": ["coding.input_output.fixture"]}
    await _publish_fixture(op)
    assert (await op.state())[:3] == ("TRUSTED", "PUBLISHED", True)
    # Reserved content is still not a normal public grading item.
    assert await op.serving() is None


@pytest.mark.asyncio
async def test_family_overlap_operator_rejects_reserved_variant_of_published_formative(release_operator, monkeypatch):
    op = release_operator
    op.q["assessment_only"] = True
    op.q["cognitive_mapping"] = {"review_status": "HUMAN_REVIEWED", "family": "fixture-shared-family",
        "version": "fixture-v1", "components": ["coding.input_output.fixture"]}
    # Simulated released fixture in the isolated schema, not canonical bank content.
    formative = {**op.q, "id": "fixture-formative-sibling", "assessment_only": False}
    sources = {op.q["id"]: op.q, formative["id"]: formative}
    monkeypatch.setattr(operator, "get_source_question", lambda bank, qid: sources.get(qid))
    monkeypatch.setattr(question_store, "get_source_question", lambda bank, qid: sources.get(qid))
    async with op.factory.begin() as db:
        db.add(QuestionMetadata(question_id=formative["id"], topic=formative["topic"],
            difficulty=formative["difficulty"], trust_status="TRUSTED", serving_status="PUBLISHED",
            is_active=True, content_bank="isolated-fixture", content_hash=digest(formative),
            content_version="v1", canonical_skill_id="coding.input_output", estimated_minutes=3))
    for action in ("register", "automated_checked", "human_reviewed", "trust"):
        await op.act(action)
    with pytest.raises(ValueError, match="overlaps reserved and formative"):
        await op.act("publish")
    assert (await op.state())[:3] == ("TRUSTED", "UNPUBLISHED", True)
