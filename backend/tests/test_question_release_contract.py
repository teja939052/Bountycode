"""Release contract tests. Pure validation plus async store contract tests."""
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import AsyncMock
import pytest

from app.services.question_release import digest, normalize_question, public_question, resolve_release


def raw_question():
    return {"id": "test-mcq-1", "type": "aptitude", "topic": "percentages",
            "difficulty": "easy", "question": "What is 20% of 50?",
            "options": [{"text": "10", "is_correct": True, "repair_hint": "private"},
                        {"text": "20", "is_correct": False}],
            "correct_index": 0, "correct_answer": "10", "explanation": "private explanation",
            "solution": {"code": "private solution"}, "hints": ["private hint"],
            "hidden_test_cases": [{"expected": 10}], "companies": ["TCS"]}


def metadata(q):
    return {"question_id": q["id"], "trust_status": "TRUSTED", "serving_status": "PUBLISHED",
            "is_active": True, "content_hash": digest(q), "content_version": "v1",
            "canonical_skill_id": "aptitude.percentage_fundamentals", "estimated_minutes": 5}


def test_release_and_recursive_option_projection():
    raw = raw_question()
    q = resolve_release(raw, metadata(raw))
    assert q is not None and q["correct_index"] == 0
    dto = public_question(q)
    assert dto["options"] == ["10", "20"]
    assert dto["companies"] == ["tcs"]
    assert dto["version"] == "v1"
    assert dto["hint_count"] == 1
    for key in ("correct_index", "correct_answer", "explanation", "solution", "hints", "hidden_test_cases"):
        assert key not in dto
    assert "private" not in str(dto)
    assert raw["options"][0]["is_correct"] is True


@pytest.mark.parametrize("status", ["verified", "HUMAN_REVIEWED", "AUTOMATED_CHECKED", "UNVERIFIED", "trusted"])
def test_legacy_or_nonfinal_trust_never_serves(status):
    q = raw_question()
    assert resolve_release(q, {**metadata(q), "trust_status": status}) is None


@pytest.mark.parametrize("status", ["UNPUBLISHED", "REVOKED", "QUARANTINED", "DEPRECATED"])
def test_publication_must_be_current(status):
    q = raw_question()
    assert resolve_release(q, {**metadata(q), "serving_status": status}) is None


def test_hash_covers_grading_and_hints():
    q = raw_question()
    m = metadata(q)
    for key, value in [("correct_index", 1), ("hints", ["changed"]), ("question", "changed")]:
        assert resolve_release({**q, key: value}, m) is None


def test_wrong_id_and_inactive_release_rejected():
    q = raw_question()
    assert resolve_release(q, {**metadata(q), "question_id": "different"}) is None
    assert resolve_release(q, {**metadata(q), "is_active": False}) is None


@pytest.mark.parametrize("patch", [
    {"correct_index": 1}, {"correct_index": True}, {"correct_answer": "unknown"},
    {"options": ["10", "10"]}, {"options": []},
])
def test_ambiguous_or_missing_answer_key_rejected(patch):
    with pytest.raises(ValueError):
        normalize_question({**raw_question(), **patch})


def test_explicit_source_quarantine_overrides_metadata():
    q = {**raw_question(), "serving_status": "QUARANTINED"}
    assert resolve_release(q, metadata(q)) is None


def test_no_implicit_coding_grader():
    q = {"id": "code-1", "type": "coding", "topic": "arrays", "difficulty": "easy",
         "question": "Return the maximum.", "testcases": [{"expected": 1}]}
    with pytest.raises(ValueError):
        normalize_question(q)


@pytest.mark.asyncio
async def test_live_metadata_read_and_revocation(monkeypatch):
    from app.services import question_store as store
    q = raw_question()
    row = SimpleNamespace(**metadata(q), content_bank="test", quality_score=90)
    monkeypatch.setattr(store, "get_source_question", lambda *args: deepcopy(q))
    monkeypatch.setattr(store, "is_canonical", lambda _: True)
    response = SimpleNamespace(scalar_one_or_none=lambda: row)
    session = SimpleNamespace(execute=AsyncMock(return_value=response))
    assert (await store.get_student_question(q["id"], session=session))["id"] == q["id"]
    assert await store.get_student_question(q["id"], session=session, version="wrong") is None
    row.serving_status = "REVOKED"
    assert await store.get_student_question(q["id"], session=session) is None
    assert session.execute.await_count == 3


@pytest.mark.asyncio
async def test_lesson_exposed_reserved_question_cannot_be_retrieved_or_listed(monkeypatch):
    from app.services import question_store as store
    from app.services import lesson_choice_exposure as exposure
    from app.services.question_release import exact_choice_family

    raw = {**raw_question(), "assessment_only": True}
    row = SimpleNamespace(**metadata(raw), content_bank="test", quality_score=90)
    monkeypatch.setattr(store, "get_source_question", lambda *args: deepcopy(raw))
    response = SimpleNamespace(scalar_one_or_none=lambda: row,
                               scalars=lambda: SimpleNamespace(all=lambda: [row]))
    session = SimpleNamespace(execute=AsyncMock(return_value=response))
    family = exact_choice_family(normalize_question(raw))
    monkeypatch.setattr(exposure, "lesson_choice_fingerprints", lambda: frozenset({family}))
    assert await store.get_grading_question(raw["id"], session=session, allow_reserved=True) is None
    assert await store.reserved_assessment_items(session) == []
    monkeypatch.setattr(exposure, "lesson_choice_fingerprints", lambda: frozenset())
    assert await store.get_grading_question(raw["id"], session=session, allow_reserved=True) is not None
    assert len(await store.reserved_assessment_items(session)) == 1
    assert await store.reserved_assessment_items(session, seen_families={("exact-choice", family)}) == []


def test_intake_and_traversal_are_not_release_banks():
    from app.services import question_store as store
    assert store.get_source_question("app/data/intake/aptitude_generated_v2.json", "x") is None
    assert store.get_source_question("../../etc/passwd", "x") is None


def test_coding_release_requires_distinct_executable_cases_and_visibility():
    source = {
        "id": "fixture-code-contract", "type": "coding", "topic": "arrays",
        "difficulty": "easy", "language": "python", "question": "Return the input doubled.",
        "visible_test_cases": [{"input": "1", "expected": "2"}],
        "hidden_test_cases": [{"input": "2", "expected": "4"}, {"input": "0", "expected": "0"}],
    }
    released = normalize_question(source)
    assert released["format"] == "code"
    assert "hidden_test_cases" not in public_question(released)
    for patch in (
        {"hidden_test_cases": source["hidden_test_cases"][:1]},
        {"hidden_test_cases": [source["visible_test_cases"][0], source["hidden_test_cases"][0]]},
        {"hidden_test_cases": [{"input": "2", "expected": 4}, source["hidden_test_cases"][1]]},
        {"visible_test_cases": [{"input": "1", "expected": "2", "is_hidden": True}]},
        {"language": "unknown"},
    ):
        with pytest.raises(ValueError):
            normalize_question({**source, **patch})


def test_resolved_source_hash_is_authoritative_and_private(monkeypatch):
    from app.services import question_store
    raw = raw_question()
    # A malicious or stale authored private metadata field cannot override
    # the trusted metadata binding; the real exact raw source remains hashed.
    raw["_release_source"] = {"bank": "fake", "sha256": "fake"}
    row = SimpleNamespace(**metadata(raw), content_bank="fixture-bank", quality_score=1)
    monkeypatch.setattr(question_store, "get_source_question", lambda *_: raw)
    q = question_store._resolve(row)
    assert q["_release_source"] == {"bank": "fixture-bank", "sha256": digest(raw)}
    assert "_release_source" not in public_question(q)
    raw["correct_index"] = 1
    assert question_store._resolve(row) is None


def test_source_family_publication_policy_requires_review_and_role_separation():
    from app.services.question_release import family_publication_blocker
    candidate = {"id": "fixture", "skill_id": "coding.variables", "assessment_only": True}
    assert "requires reviewed family" in family_publication_blocker(candidate)
    mapping = {"review_status": "HUMAN_REVIEWED", "family": "synthetic-fixture-family",
               "version": "fixture-v1", "components": ["coding.variables.assignment"]}
    candidate["cognitive_mapping"] = mapping
    assert family_publication_blocker(candidate) is None
    assert family_publication_blocker(candidate, [
        {**candidate, "id": "variant", "assessment_only": True}]) is None
    public = {**candidate, "id": "formative", "assessment_only": False}
    assert "overlaps" in family_publication_blocker(candidate, [public])
    assert "overlaps" in family_publication_blocker(public, [candidate])
    assert "cannot be verified" in family_publication_blocker(candidate, [None])
    assert "invalid" in family_publication_blocker(
        {**public, "cognitive_mapping": {**mapping, "review_status": "DRAFT"}})
    assert family_publication_blocker({"id": "ordinary", "skill_id": "coding.variables"}) is None


def test_unmapped_formative_choice_cannot_reuse_reserved_content():
    from app.services.question_release import family_publication_blocker
    reserved = {"id": "reserved", "skill_id": "coding.variables", "assessment_only": True,
                "question": "What is x?", "options": ["A", "B"],
                "cognitive_mapping": {"review_status": "HUMAN_REVIEWED", "family": "reserved-family",
                    "version": "v1", "components": ["coding.variables.assignment"]}}
    practice = {"id": "practice", "question": " What is x? ", "options": [" B ", "A"]}
    assert "Exact choice family overlaps" in family_publication_blocker(practice, [reserved])
    assert "Exact choice family overlaps" in family_publication_blocker(reserved, [practice])
    assert family_publication_blocker({**practice, "question": "What is y?"}, [reserved]) is None
