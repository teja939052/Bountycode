import pytest

from app.routes.visualizations import generate_visualization
from app.services import question_store


@pytest.mark.asyncio
async def test_generate_visualization_never_invents_runtime_values(monkeypatch):
    monkeypatch.setattr(
        question_store,
        "get_question_for_serving",
        lambda question_id: {
            "question_title": "Trace a loop",
            "solution": {
                "language": "python",
                "code": "for i in range(2):\n    print(i)",
            },
        },
    )

    result = await generate_visualization("trace-loop", "ignored-input", user={"id": "student"})

    assert result["execution_verified"] is False
    assert result["trace_kind"] == "static"
    assert result["source"] == "static_ast"
    assert result["steps"]
    assert "output" not in result
    assert "complexity" not in result
    assert all("variables" not in step or step["variables"] == {} for step in result["steps"])


@pytest.mark.asyncio
async def test_generate_visualization_marks_unsupported_solution_unavailable(monkeypatch):
    monkeypatch.setattr(
        question_store,
        "get_question_for_serving",
        lambda question_id: {
            "question_title": "Unsupported trace",
            "solution": {"language": "rust", "code": "fn main() {}"},
        },
    )

    result = await generate_visualization("unsupported", "ignored-input", user={"id": "student"})

    assert result["execution_verified"] is False
    assert result["trace_kind"] == "unavailable"
    assert result["source"] == "unavailable"
    assert result["steps"] == []
    assert "output" not in result
