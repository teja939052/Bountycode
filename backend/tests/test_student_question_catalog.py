from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException

from app.routes import questions
from app.services.question_store import sort_questions


def _question(question_id="released-001"):
    return {
        "id": question_id,
        "version": "release-1",
        "type": "coding",
        "format": "code",
        "question": "Return the first element.",
        "title": "First element",
        "topic": "arrays",
        "difficulty": "easy",
        "skill_id": "dsa.arrays",
        "language": "python",
        "companies": ["tcs"],
        "hint_count": 3,
        "trust_status": "TRUSTED",
        "serving_status": "PUBLISHED",
        "examples": [{"input": "[4, 2]", "output": "4"}],
    }


def _visual(*, available=True):
    return {
        "status": "available" if available else "unavailable",
        "available": available,
        "pattern": "dsa.arrays",
        "canonical_topic": "dsa.arrays",
        "engine": "algorithm_tracer",
        "trace_kind": "deterministic_algorithm",
        "step_count": 3,
        "request": {"input_data": {"array": [4, 2]}},
        "provenance": {
            "engine": "algorithm_tracer",
            "source": "app.services.algorithm_tracer.generate_trace",
            "trace_kind": "deterministic_algorithm",
            "execution_verified": True,
            "runtime_state_inferred": False,
            "hidden_expected_output": "must never cross the route boundary",
        },
    }


def test_question_catalog_sort_is_deterministic_and_content_only():
    items = [
        {"id": "q-hard", "title": "Zeta", "difficulty": "hard", "estimated_minutes": 30},
        {"id": "q-easy", "title": "Alpha", "difficulty": "easy", "estimated_minutes": 10},
        {"id": "q-medium", "title": "Beta", "difficulty": "medium", "estimated_minutes": 20},
    ]

    assert [row["id"] for row in sort_questions(items, "difficulty_asc")] == ["q-easy", "q-medium", "q-hard"]
    assert [row["id"] for row in sort_questions(items, "time_desc")] == ["q-hard", "q-medium", "q-easy"]
    assert [row["id"] for row in sort_questions(items, "title")] == ["q-easy", "q-medium", "q-hard"]


@pytest.mark.asyncio
async def test_browse_is_filtered_by_release_store_and_language(monkeypatch):
    store = AsyncMock(return_value=[_question()])
    monkeypatch.setattr(questions.question_store, "find", store)
    monkeypatch.setattr(questions, "bind_question_visualization", lambda candidate: _visual())

    response = await questions.browse_questions(
        user={"id": "student"},
        company="TCS",
        topic="arrays",
        difficulty="easy",
        language="python",
        page=1,
        limit=20,
    )

    store.assert_awaited_once_with(
        {"topic": "arrays", "difficulty": "easy", "company": "TCS", "language": "python"}
    )
    assert response["total"] == 1
    assert response["questions"][0]["id"] == "released-001"
    assert response["questions"][0]["visualization"] == {
        "available": True,
        "status": "available",
        "pattern": "dsa.arrays",
        "experience_id": None,
        "kind": "deterministic_algorithm",
        "step_count": 3,
        "provenance": {
            "engine": "algorithm_tracer",
            "source": "app.services.algorithm_tracer.generate_trace",
            "trace_kind": "deterministic_algorithm",
            "execution_verified": True,
            "runtime_state_inferred": False,
        },
    }
    assert response["catalog"]["authority"] == "question_store.postgresql_release"
    assert response["catalog"]["trust_status"] == "TRUSTED"
    assert response["catalog"]["serving_status"] == "PUBLISHED"
    assert "hidden_expected_output" not in response["questions"][0]["visualization"]["provenance"]


@pytest.mark.asyncio
async def test_browse_passes_server_search_and_stable_sort_to_question_store(monkeypatch):
    store = AsyncMock(return_value=[_question()])
    monkeypatch.setattr(questions.question_store, "find", store)
    monkeypatch.setattr(questions, "bind_question_visualization", lambda candidate: _visual())

    response = await questions.browse_questions(
        user={"id": "student"},
        search="two sum",
        sort="difficulty_desc",
        page=1,
        limit=20,
    )

    store.assert_awaited_once_with(
        {"search": "two sum", "sort": "difficulty_desc"}
    )
    assert response["questions"][0]["id"] == "released-001"


@pytest.mark.asyncio
async def test_empty_postgres_release_catalog_is_explicit_and_fail_closed(monkeypatch):
    store = AsyncMock(return_value=[])
    monkeypatch.setattr(questions.question_store, "find", store)

    response = await questions.browse_questions(user={"id": "student"})

    assert response["questions"] == []
    assert response["total"] == 0
    assert response["pages"] == 0
    assert response["catalog"] == {
        "authority": "question_store.postgresql_release",
        "trust_status": "TRUSTED",
        "serving_status": "PUBLISHED",
        "status": "empty",
        "total": 0,
        "message": "No trusted published questions are available.",
    }


@pytest.mark.asyncio
async def test_random_returns_one_safe_released_question_and_honors_filters(monkeypatch):
    item = _question()
    store = AsyncMock(return_value=[item])
    monkeypatch.setattr(questions.question_store, "find", store)
    monkeypatch.setattr(questions.random, "choice", lambda values: values[0])
    monkeypatch.setattr(questions, "bind_question_visualization", lambda candidate: _visual())
    session = object()

    response = await questions.random_question(
        user={"id": "student"},
        topic="arrays",
        difficulty="easy",
        company="tcs",
        language="python",
        type="coding",
        exclude_solved=False,
        session=session,
    )

    store.assert_awaited_once_with(
        {"topic": "arrays", "difficulty": "easy", "company": "tcs", "language": "python", "type": "coding"},
        session=session,
    )
    assert response["question"]["id"] == "released-001"
    assert response["question"]["release"]["trust_status"] == "TRUSTED"
    assert "correct_index" not in response["question"]


@pytest.mark.asyncio
async def test_random_empty_catalog_never_falls_back_to_unreleased_content(monkeypatch):
    store = AsyncMock(return_value=[])
    monkeypatch.setattr(questions.question_store, "find", store)

    response = await questions.random_question(user={"id": "student"}, session=object())

    assert response["question"] is None
    assert response["catalog"]["status"] == "empty"
    assert response["catalog"]["trust_status"] == "TRUSTED"
    assert response["empty_reason"]


@pytest.mark.asyncio
async def test_detail_and_workspace_share_safe_visual_and_learning_capabilities(monkeypatch):
    item = _question()
    monkeypatch.setattr(questions.question_store, "get_student_question", AsyncMock(return_value=item))
    monkeypatch.setattr(questions, "bind_question_visualization", lambda candidate: _visual())

    detail = await questions.get_question_detail("released-001", user={"id": "student"})
    workspace = await questions.get_question_workspace("released-001", user={"id": "student"})

    assert detail["release"] == {
        "authority": "question_store.postgresql_release",
        "trust_status": "TRUSTED",
        "serving_status": "PUBLISHED",
    }
    assert detail["visualization"]["available"] is True
    assert workspace["question"]["id"] == detail["id"]
    assert workspace["workspace"]["capabilities"]["compiler"] == {
        "available": True,
        "languages": ["python"],
        "run": True,
        "submit": True,
    }
    assert workspace["workspace"]["capabilities"]["diagnosis"] is True
    assert workspace["workspace"]["capabilities"]["repair"] is True
    assert workspace["workspace"]["capabilities"]["independent_retest"] is True
    assert workspace["visualization"]["provenance"]["execution_verified"] is True
    assert "hidden_expected_output" not in workspace["visualization"]["provenance"]


@pytest.mark.asyncio
async def test_detail_rejects_question_absent_from_postgres_release(monkeypatch):
    monkeypatch.setattr(questions.question_store, "get_student_question", AsyncMock(return_value=None))

    with pytest.raises(HTTPException) as exc:
        await questions.get_question_detail("unreleased-001", user={"id": "student"})

    assert exc.value.status_code == 404
    assert exc.value.detail == "Question not available"
