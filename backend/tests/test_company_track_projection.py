"""Company track projection uses the current async trust-gated question store."""

import pytest

from app.routes import tracks


@pytest.mark.asyncio
async def test_company_track_overview_projects_verified_questions(monkeypatch):
    structure = {"stages": [{"sections": ["aptitude"]}]}
    questions = [
        {
            "id": "apt-1",
            "type": "aptitude",
            "topic": "percentages",
            "question": "What is 10% of 100?",
            "options": ["10", "20"],
            "companies": ["TCS"],
        },
        {
            "id": "code-1",
            "type": "coding",
            "topic": "arrays",
            "question": "Return the first item.",
            "companies": ["TCS"],
            "testcases": [{"input": "[1]", "expected": "1"}],
        },
    ]

    monkeypatch.setattr(tracks, "_EXAM_STRUCTURE_FOR", {"fixture_company": structure})

    async def bank(_company):
        return {"items": questions, "count": len(questions)}

    async def find(query):
        if query.get("type") == "aptitude":
            return [questions[0]]
        if query.get("type") == "coding":
            return [questions[1]]
        return questions

    async def status(_user_id, ids):
        return {item: {"status": "not_started", "best_score": None} for item in ids}

    monkeypatch.setattr(tracks.question_store, "company_verified_bank", bank)
    monkeypatch.setattr(tracks.question_store, "find", find)
    monkeypatch.setattr(tracks, "_status_map", status)

    result = await tracks.company_track_overview(
        "fixture_company", user={"id": "student"}, foundation_cap=1, coding_cap=1
    )

    assert result["company"] == "fixture_company"
    assert result["verified_only"] is True
    assert result["foundation"]["sections"][0]["practice_count"] == 1
    assert result["foundation"]["sections"][0]["practice"][0]["id"] == "apt-1"
    assert result["advanced_coding"]["total"] == 1
