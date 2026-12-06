from unittest.mock import AsyncMock

import pytest
from app.routes import questions


@pytest.mark.asyncio
async def test_topics_only_aggregate_released_store(monkeypatch):
    store = AsyncMock(return_value=[
        {"topic": "Arrays", "difficulty": "easy", "correct_index": 1},
        {"topic": "Arrays", "difficulty": "hard"},
        {"topic": "Trees", "difficulty": "medium"},
        {"topic": "Trees", "difficulty": "unknown"},
    ])
    monkeypatch.setattr(questions.question_store, "load_all_trusted", store)
    response = await questions.get_question_topics(user={"id": "student"})
    store.assert_awaited_once()
    assert response == {"topics": [
        {"topic": "Arrays", "total": 2, "easy": 1, "medium": 0, "hard": 1},
        {"topic": "Trees", "total": 2, "easy": 0, "medium": 1, "hard": 0},
    ]}


def test_static_topics_route_precedes_question_detail():
    paths = [r.path for r in questions.router.routes]
    assert paths.index("/api/v1/questions/topics") < paths.index("/api/v1/questions/{question_id}")


def test_empty_catalog_never_invents_counts():
    assert questions.summarize_topics([]) == []
