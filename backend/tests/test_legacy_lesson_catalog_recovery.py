"""Read-side recovery tests; independent of the legacy Mongo progress fixtures."""
from copy import deepcopy
import asyncio

import pytest
from fastapi import HTTPException

from app.services import lesson_service as svc
from app.routes import lessons as routes


@pytest.fixture
def catalog(monkeypatch):
    data = {
        "python-1": {"id": "python-1", "track": "python", "title": "Loops",
            "description": "Iteration", "steps": [
                {"id": "t", "type": "explain", "title": "Read",
                 "explanation": "Public theory"},
                {"id": "q", "type": "quiz", "question": "What repeats?",
                 "options": ["A", "B"], "correctIndex": 0,
                 "explanation": "secret-feedback"},
                {"id": "e", "type": "exercise", "instruction": "Write a loop",
                 "solution": "secret-solution", "tests": [{"expected": 2}],
                 "explanation": "secret-exercise-feedback"},
            ]},
        "java-1": {"id": "java-1", "track": "java", "title": "Loops", "steps": []},
        "blocked": {"id": "blocked", "track": "python", "title": "Loops", "steps": []},
    }
    monkeypatch.setattr(svc, "_LESSONS", data)
    monkeypatch.setattr(svc, "is_servable", lambda key: key != "blocked")
    return data


def test_catalog_filter_and_projection(catalog):
    original = deepcopy(catalog)
    listed = svc.list_lessons("PYTHON")
    assert [item["id"] for item in listed] == ["python-1"]
    steps = listed[0]["steps"]
    assert steps[0]["explanation"] == "Public theory"
    assert "correctIndex" not in steps[1]
    assert "explanation" not in steps[1]
    assert "solution" not in steps[2] and "tests" not in steps[2]
    assert "explanation" not in steps[2]
    steps[1]["options"].append("changed")
    assert catalog == original


def test_search_only_public_fields(catalog):
    assert [l["id"] for l in svc.search_lessons("loops", "java")] == ["java-1"]
    assert [l["id"] for l in svc.search_lessons("write loop")] == ["python-1"]
    assert svc.search_lessons("secret-solution") == []
    assert svc.search_lessons("  ") == []
    assert svc.get_public_lesson("blocked") is None


def test_routes_return_real_data_and_404(catalog):
    assert asyncio.run(routes.list_all_lessons("python"))["lessons"][0]["id"] == "python-1"
    assert asyncio.run(routes.get_lesson_route("python-1"))["id"] == "python-1"
    with pytest.raises(HTTPException) as exc:
        asyncio.run(routes.get_lesson_route("blocked"))
    assert exc.value.status_code == 404


def test_unwired_legacy_progress_and_grading_fail_closed():
    req = routes.ExerciseSubmit(lesson_id="python-1", step_id="q", answer="0")
    for call in (
        routes.get_lesson_progress(user={"id": "u"}),
        routes.get_next_lesson(user={"id": "u"}),
        routes.complete_lesson_step(req, user={"id": "u"}),
        routes.submit_lesson_exercise(req, user={"id": "u"}),
    ):
        with pytest.raises(HTTPException) as exc:
            asyncio.run(call)
        assert exc.value.status_code == 503
