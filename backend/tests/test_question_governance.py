"""Governance regressions for the canonical PostgreSQL release contract.

The legacy in-memory lifecycle is intentionally disabled. Its prior tests
asserted that detached "verified"/"reviewed" dictionaries could serve, and
that a synchronous writer could promote or mutate them. These regressions
retain the original concerns (lifecycle, quarantine, executability, audit,
inventory, deduplication and DTO safety) at the actual release boundary.
All questions here are test fixtures, not student content.
"""
import json
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from app.models.content import QuestionMetadata, TrustRecord
from app.services import question_store as store
from app.services.question_release import digest, normalize_question, resolve_release
from scripts import question_release as operator
from scripts.register_review_candidates import build_plan

BANK = "app/data/releases/parametric_review_candidates.json"
SKILL = "aptitude.quantitative"


def mcq(**fields):
    return {"id": "fixture", "type": "aptitude", "topic": "quantitative",
            "difficulty": "easy", "question": "One plus one?",
            "options": ["1", "2"], "correct_index": 1,
            "explanation": "Private explanation", "hints": ["Private hint"],
            "candidate_binding": {"skill_id": SKILL, "version": "v1", "estimated_minutes": 3},
            **fields}


def row(raw, **fields):
    return SimpleNamespace(**{
        "question_id": raw["id"], "content_bank": BANK, "content_hash": digest(raw),
        "content_version": "v1", "canonical_skill_id": SKILL, "estimated_minutes": 3,
        "trust_status": "TRUSTED", "serving_status": "PUBLISHED", "is_active": True,
        "quality_score": 90, **fields})


@pytest.mark.parametrize("function,args", [
    (store.load_all, ()), (store.get_question_for_serving, ("fixture",)),
    (store.transition_trust, ("fixture", "verified", "legacy promotion")),
    (store.get_trust_transition_log, ()), (store.fix_stale_mcq_stamps, ()),
    (store.fix_sql_no_test_cases, ()), (store.fix_verified_not_executable, ()),
    (store.run_all_content_trust_fixes, ()),
])
def test_retired_synchronous_paths_fail_closed(function, args):
    with pytest.raises(RuntimeError):
        function(*args)


def test_compatibility_rank_is_ordered_but_never_release_authority():
    levels = [store.TRUST_QUARANTINED, store.TRUST_DRAFT, store.TRUST_NORMALIZED,
              store.TRUST_AUTOMATED_CHECKED, store.TRUST_HUMAN_REVIEWED, store.TRUST_VERIFIED]
    ranks = [store.trust_rank(level) for level in levels]
    assert ranks == sorted(set(ranks))
    for level in levels:
        assert not store._is_servable(mcq(trust_status=level))
    assert not store._is_servable(mcq(trust_status="TRUSTED", serving_status="PUBLISHED"))


@pytest.mark.parametrize("kind,fields,executable", [
    ("coding", {"hidden_test_cases": [{"input": "1", "expected": "1"}]}, True),
    ("coding", {"testcases": [{"input": "1", "expected": "1"}]}, False),
    ("coding", {}, False),
    ("sql", {"sql_schema": {"schema_ddl": "CREATE TABLE t (id INT)"},
             "hidden_test_cases": [{"expected": "1"}]}, True),
    ("sql", {"hidden_test_cases": [{"expected": "1"}]}, False),
    ("sql", {"sql_schema": {"schema_ddl": "CREATE TABLE t (id INT)"}}, False),
    ("aptitude", {"options": ["1", "2"], "correct_index": 1}, True),
    ("aptitude", {"options": ["1", "2"], "correct_index": 3}, False),
    ("aptitude", {"options": {"A": "1", "B": "2"}, "correct_answer": "B"}, False),
    ("interview", {"rubric": "Evaluate specificity"}, True),
    ("interview", {}, False),
])
def test_structural_executability_is_not_servability(kind, fields, executable):
    raw = {"id": "fixture", "type": kind, "topic": "test", "difficulty": "easy",
           "question": "Fixture question", "trust_status": "verified", **fields}
    assert store._is_executable(raw) is executable
    assert not store._is_servable(raw)


@pytest.mark.parametrize("label", ["quarantined", " REVOKED ", "DEPRECATED"])
@pytest.mark.parametrize("field", ["trust_status", "serving_status"])
def test_terminal_source_cannot_be_registered_or_resolved(label, field):
    raw = mcq(**{field: label})
    assert resolve_release(raw, vars(row(raw))) is None
    with pytest.raises(ValueError, match="Only unreleased"):
        build_plan(BANK, [raw])


@pytest.mark.parametrize("patch", [
    {"trust_status": "verified"}, {"trust_status": "reviewed"},
    {"trust_status": "HUMAN_REVIEWED"}, {"trust_status": "AUTOMATED_CHECKED"},
    {"trust_status": "UNVERIFIED"}, {"serving_status": "UNPUBLISHED"},
    {"serving_status": "QUARANTINED"}, {"serving_status": "REVOKED"},
    {"serving_status": "DEPRECATED"}, {"is_active": False},
    {"content_hash": "different"}, {"content_version": "v2"},
    {"canonical_skill_id": "not.a.real.skill"}, {"estimated_minutes": 60},
])
def test_release_fails_closed_on_nonfinal_or_changed_binding(monkeypatch, patch):
    raw = mcq()
    monkeypatch.setattr(store, "get_source_question", lambda *args: deepcopy(raw))
    assert store._resolve(row(raw, **patch)) is None


def test_source_inventory_excludes_all_duplicate_ids_and_detaches_payload(monkeypatch, tmp_path):
    monkeypatch.setattr(store, "BACKEND_ROOT", tmp_path)
    monkeypatch.setattr(store, "ALLOWED_BANKS", {BANK})
    source = tmp_path / BANK
    source.parent.mkdir(parents=True)
    source.write_text(json.dumps([mcq(), mcq(id="duplicate"), mcq(id="duplicate", question="Different")]))
    store._bank_index.cache_clear()
    try:
        assert store.get_source_question(BANK, "duplicate") is None
        exposed = store.get_source_question(BANK, "fixture")
        exposed["options"][0] = "mutated"
        assert store.get_source_question(BANK, "fixture")["options"] == ["1", "2"]
        assert store.get_source_question("../../etc/passwd", "fixture") is None
    finally:
        store._bank_index.cache_clear()


@pytest.mark.asyncio
async def test_async_catalog_filters_and_deduplicates_before_public_projection(monkeypatch):
    original = mcq(companies=["tcs"])
    alias = mcq(id="alias", companies=["tcs"], options=["2", "1"], correct_index=0)
    raw = {q["id"]: q for q in [original, alias, mcq(id="reserved", assessment_only=True),
           mcq(id="revoked"), mcq(id="unreviewed"), mcq(id="mutated")]}
    rows = [row(original), row(alias), row(raw["reserved"]),
            row(raw["revoked"], serving_status="REVOKED"),
            row(raw["unreviewed"], trust_status="HUMAN_REVIEWED"),
            row(raw["mutated"], content_hash="wrong")]
    monkeypatch.setattr(store, "get_source_question", lambda bank, qid: deepcopy(raw.get(qid)))
    response = SimpleNamespace(scalars=lambda: SimpleNamespace(all=lambda: rows))
    db = SimpleNamespace(execute=AsyncMock(return_value=response))
    context = AsyncMock()
    context.__aenter__.return_value = db
    monkeypatch.setattr(store, "get_session_factory", lambda: lambda: context)
    items = await store.find({"company": "TCS"})
    assert [item["id"] for item in items] == ["fixture"]
    assert await store.count_questions() == 1
    assert (await store.find_one_verified({"type": "aptitude"}))["id"] == "fixture"
    assert await store.find_one_verified({"type": "coding"}) is None
    assert all(key not in items[0] for key in ("correct_index", "explanation", "hints", "hidden_test_cases"))
    with pytest.raises(ValueError, match="operator-only"):
        await store.find_one({}, allow_unverified=True)


@pytest.mark.asyncio
async def test_coding_student_dto_hides_harness_and_rechecks_release(monkeypatch):
    raw = {"id": "fixture", "type": "coding", "topic": "test", "difficulty": "easy",
           "question": "Test prompt", "hidden_test_cases": [{"expected": "secret"}],
           "solution": "private solution"}
    release = row(raw)
    monkeypatch.setattr(store, "get_source_question", lambda *_: deepcopy(raw))
    db = SimpleNamespace(execute=AsyncMock(return_value=SimpleNamespace(scalar_one_or_none=lambda: release)))
    private = await store.get_grading_question(raw["id"], session=db, version="v1")
    assert private["hidden_test_cases"] == raw["hidden_test_cases"]
    public = await store.get_student_question(raw["id"], session=db, version="v1")
    assert "hidden_test_cases" not in public and "solution" not in public
    assert await store.get_student_question(raw["id"], session=db, version="v2") is None
    release.serving_status = "REVOKED"
    assert await store.get_student_question(raw["id"], session=db) is None
    assert db.execute.await_count == 4


def arguments(raw, action, **fields):
    return SimpleNamespace(**{
        "action": action, "bank": BANK, "question_id": raw["id"], "hash": digest(raw),
        "actor": "fixture operator", "reason": "Fixture evidence reference for unit tests",
        "version": "v1", "skill": SKILL, "minutes": 3, **fields})


@pytest.fixture
def operator_session(monkeypatch):
    """Exercise actual operator code with a deterministic session double."""
    raw = mcq()
    state = SimpleNamespace(row=None, audit=[])
    async def execute(statement):
        entity = statement.column_descriptions[0]["entity"]
        obj = state.row if entity is QuestionMetadata else SimpleNamespace(name=SKILL)
        return SimpleNamespace(scalar_one_or_none=lambda: obj)
    def add(obj):
        if isinstance(obj, QuestionMetadata):
            state.row = obj
        elif isinstance(obj, TrustRecord):
            state.audit.append(obj)
        else:
            raise AssertionError("Unexpected write")
    db = SimpleNamespace(execute=AsyncMock(side_effect=execute), add=Mock(side_effect=add),
                         flush=AsyncMock(), commit=AsyncMock())
    context = AsyncMock()
    context.__aenter__.return_value = db
    monkeypatch.setattr(operator, "get_session_factory", lambda: lambda: context)
    monkeypatch.setattr(operator, "get_source_question", lambda *_: deepcopy(raw))
    return raw, state, db


@pytest.mark.asyncio
async def test_operator_full_ordered_lifecycle_and_persisted_audit(operator_session):
    raw, state, db = operator_session
    expected = [("register", "UNVERIFIED"), ("automated_checked", "AUTOMATED_CHECKED"),
                ("human_reviewed", "HUMAN_REVIEWED"), ("trust", "TRUSTED"),
                ("publish", "TRUSTED")]
    for action, trust in expected:
        await operator.run(arguments(raw, action))
        assert state.row.trust_status == trust
        assert state.row.serving_status == ("PUBLISHED" if action == "publish" else "UNPUBLISHED")
        assert (resolve_release(raw, store._metadata(state.row)) is not None) == (action == "publish")
    via = [(item.from_status, item.to_status) for item in state.audit]
    assert via == [("UNVERIFIED", "UNVERIFIED"), ("UNVERIFIED", "AUTOMATED_CHECKED"),
                   ("AUTOMATED_CHECKED", "HUMAN_REVIEWED"), ("HUMAN_REVIEWED", "TRUSTED"),
                   ("TRUSTED", "TRUSTED")]
    assert all(item.reviewed_by == "fixture operator" and digest(raw) in item.review_notes
               for item in state.audit)
    await operator.run(arguments(raw, "revoke"))
    assert state.row.serving_status == "REVOKED" and state.row.is_active is False
    assert resolve_release(raw, store._metadata(state.row)) is None
    assert db.commit.await_count == len(state.audit) == 6
    for action in ("register", "trust", "publish"):
        with pytest.raises(ValueError, match="Terminal"):
            await operator.run(arguments(raw, action))
    assert db.commit.await_count == 6


@pytest.mark.asyncio
@pytest.mark.parametrize("action", ["human_reviewed", "trust", "publish"])
async def test_operator_rejects_skipped_transitions_without_writes(operator_session, action):
    raw, state, db = operator_session
    await operator.run(arguments(raw, "register"))
    with pytest.raises(ValueError):
        await operator.run(arguments(raw, action))
    assert state.row.trust_status == "UNVERIFIED" and state.row.serving_status == "UNPUBLISHED"
    assert db.commit.await_count == len(state.audit) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("patch,match", [
    ({"hash": "wrong"}, "hash"), ({"actor": ""}, "Named operator"),
    ({"reason": "short"}, "Named operator"), ({"actor": "x"*256}, "Named operator"),
    ({"minutes": 4}, "candidate binding"),
])
async def test_operator_requires_exact_hash_named_evidence_and_binding(operator_session, patch, match):
    raw, state, db = operator_session
    with pytest.raises(ValueError, match=match):
        await operator.run(arguments(raw, "register", **patch))
    assert state.row is None and not state.audit and db.commit.await_count == 0


@pytest.mark.asyncio
@pytest.mark.parametrize("patch", [
    {"trust_status": "quarantined"}, {"trust_status": "DEPRECATED"},
    {"serving_status": "REVOKED"}, {"is_active": False},
])
async def test_operator_cannot_reactivate_unbound_legacy_terminal_row(operator_session, patch):
    raw, state, db = operator_session
    state.row = row(raw, **{"content_hash": None, "serving_status": "UNPUBLISHED",
                          "trust_status": "unverified", **patch})
    original = vars(state.row).copy()
    with pytest.raises(ValueError):
        await operator.run(arguments(raw, "register"))
    assert vars(state.row) == original and state.audit == []
    db.commit.assert_not_awaited()
