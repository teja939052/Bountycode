from copy import deepcopy
import pytest
from app.services.question_identity import choice_identity, discovery_identity, unique_discovery
from app.services.cognitive_evidence import (record_exposure, observed_families,
    observed_choice_identities, exact_choice_available)


def item(**kwargs):
    return {"id": "a", "format": "single", "question": "What is x++?", "options": ["1", "2"],
            "correct_index": 0, "skill_id": "c.operators", "language": "c",
            "companies": ["tcs"], "difficulty": "easy", **kwargs}


def test_exact_identity_respects_code_and_answer_order():
    first = item()
    reordered = item(id="alias", options=["2", "1"], correct_index=1)
    assert choice_identity(first) == choice_identity(reordered)
    for prompt in ("What is x--?", "What is X++?", "What is x + +?"):
        assert choice_identity(first) != choice_identity(item(question=prompt))
    assert choice_identity(item(correct_index=True)) is None


def test_discovery_deduplicates_equivalent_results_without_merging_lenses():
    first = item()
    alias = item(id="alias", options=["2", "1"], correct_index=1)
    other = item(id="other", companies=["infosys"])
    other_skill = item(id="other-skill", skill_id="cpp.operators")
    original = deepcopy(first)
    assert [q["id"] for q in unique_discovery((q, discovery_identity(q)) for q in
        [first, alias, other, other_skill])] == ["a", "other", "other-skill"]
    assert first == original


def test_conflicting_keys_are_not_arbitrarily_chosen_for_discovery():
    items = [item(), item(id="conflict", correct_index=1), item(id="other", companies=["infosys"])]
    assert [q["id"] for q in unique_discovery((q, discovery_identity(q)) for q in items)] == ["other"]


def test_exposure_blocks_alias_even_if_different_family_and_reordered_choices():
    first = item()
    state = record_exposure({}, first)
    seen = observed_choice_identities([state])
    assert len(seen) == 1
    assert observed_families([state]) == set()
    assert not exact_choice_available(item(id="alias", options=["2", "1"], correct_index=1), seen)
    assert not exact_choice_available(item(id="conflict", correct_index=1), seen)
    assert exact_choice_available(item(question="What is x--?"), seen)
    assert observed_choice_identities([record_exposure(state, {"skill_id": "c.operators"})]) == seen


def test_shared_hint_projection_preserves_visual_source_indices():
    from app.services.formative_hints import formative_hint_ladder, formative_hint_indices
    from app.services.question_release import public_question
    question = item(hints=["Think.", "think", "1", "Reason.", "Answer explanation."],
                    explanation="Answer explanation.")
    assert formative_hint_ladder(question) == ["Think.", "Reason."]
    assert formative_hint_indices(question) == [0, 3]
    assert public_question(question)["hint_count"] == 2


@pytest.mark.asyncio
async def test_discovery_resolves_release_before_deduplication(monkeypatch):
    from types import SimpleNamespace
    from unittest.mock import AsyncMock
    from app.services import question_store
    candidates = [item(), item(id="alias", options=["2", "1"], correct_index=1),
                  item(id="other", companies=["infosys"])]
    monkeypatch.setattr(question_store, "_resolve", lambda row: row)
    session = SimpleNamespace(execute=AsyncMock(return_value=SimpleNamespace(
        scalars=lambda: SimpleNamespace(all=lambda: candidates))))
    result = await question_store.find(session=session)
    assert [q["id"] for q in result] == ["a", "other"]
    assert all("correct_index" not in q for q in result)


@pytest.mark.asyncio
async def test_assessment_reservation_rejects_already_seen_choice(monkeypatch):
    from types import SimpleNamespace
    from unittest.mock import AsyncMock
    from uuid import uuid4
    from fastapi import HTTPException
    from app.services import released_assessment as checks
    original = item(skill_id="coding.variables")
    alias = item(id="alias", skill_id="coding.variables", options=["2", "1"], correct_index=1,
                 version="v1", assessment_only=True)
    seen = observed_choice_identities([record_exposure({}, original)])
    monkeypatch.setattr(checks, "_lock_user", AsyncMock())
    monkeypatch.setattr(checks, "_sessions", AsyncMock(return_value=[]))
    monkeypatch.setattr(checks, "_seen", AsyncMock(return_value=set()))
    monkeypatch.setattr(checks, "_seen_families", AsyncMock(return_value=(set(), seen)))
    monkeypatch.setattr(checks, "reserved_assessment_items", AsyncMock(return_value=[alias]))
    lookup = AsyncMock()
    monkeypatch.setattr(checks, "get_grading_question", lookup)
    session = SimpleNamespace(execute=AsyncMock(return_value=SimpleNamespace(
        scalar_one_or_none=lambda: uuid4())))
    with pytest.raises(HTTPException) as error:
        await checks.start(session, uuid4(), "coding.variables")
    assert error.value.status_code == 409
    lookup.assert_not_awaited()


def test_reserved_choices_count_once_preserve_priority_and_fail_closed_on_conflict():
    from app.services.question_identity import unique_assessment_choices
    primary = item(id="priority")
    alias = item(id="alias", options=["2", "1"], correct_index=1)
    separate = item(id="unrelated", question="What is x--?")
    assert [q["id"] for q in unique_assessment_choices([primary, alias, separate])] == ["priority", "unrelated"]
    conflict = item(id="conflict", correct_index=1)
    assert [q["id"] for q in unique_assessment_choices([primary, alias, conflict, separate])] == ["unrelated"]


@pytest.mark.asyncio
async def test_catalog_counts_unique_reserved_choices_and_excludes_ambiguous_keys(monkeypatch):
    from types import SimpleNamespace
    from unittest.mock import AsyncMock
    from uuid import uuid4
    from app.services import released_assessment as checks
    skill = "coding.variables"
    candidates = [item(skill_id=skill, version="v1", assessment_only=True)]
    candidates += [{**candidates[0], "id": "alias", "options": ["2", "1"], "correct_index": 1}]
    monkeypatch.setattr(checks, "_sessions", AsyncMock(return_value=[]))
    monkeypatch.setattr(checks, "_seen", AsyncMock(return_value=set()))
    monkeypatch.setattr(checks, "_seen_families", AsyncMock(return_value=(set(), set())))
    supply = AsyncMock(return_value=candidates)
    monkeypatch.setattr(checks, "reserved_assessment_items", supply)
    session = SimpleNamespace(execute=AsyncMock(return_value=SimpleNamespace(
        scalars=lambda: SimpleNamespace(all=lambda:[skill]))))
    assert await checks.catalog(session, uuid4()) == [{"skill_id": skill, "available": 1, "next_kind": "ordinary"}]
    supply.return_value = [*candidates, {**candidates[0], "id": "conflict", "correct_index": 1}]
    assert await checks.catalog(session, uuid4()) == []

def test_hint_guard_drops_explicit_choice_declarations_but_keeps_learning_guidance():
    from app.services.formative_hints import formative_hint_indices, formative_hint_ladder
    q={"options":[{"text":"Binary search"},{"text":"Linear search"}],"correct_index":0,
       "hints":["Inspect sortedness.","Binary search","Correct answer: Binary search.",
                "The answer is option A because the range halves.","Correct option: B.",
                "Compare the answer choices.","Consider how the answer is computed.",
                "The answer is not obvious; inspect the invariant."]}
    assert formative_hint_indices(q)==[0,5,6,7]
    assert formative_hint_ladder(q)==[q["hints"][i] for i in [0,5,6,7]]
