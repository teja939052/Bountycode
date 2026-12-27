"""Behavioral coverage for the lesson-to-compiler output boundary."""

import pytest

from app.services.lesson import LessonService


@pytest.mark.parametrize(
    ("language", "stdout"),
    [
        ("c", "c-real-output\n"),
        ("cpp", "cpp-real-output\n"),
        ("python", "python-real-output\n"),
        ("java", "java-real-output\n"),
    ],
)
@pytest.mark.asyncio
async def test_embedded_lesson_run_preserves_canonical_stdout(
    monkeypatch, language, stdout
):
    calls = []

    class FakeCodeExecutionEngine:
        def __init__(self):
            pass

        async def execute_code(self, *, code, language, stdin):
            calls.append((code, language, stdin))
            return {
                "success": True,
                "stdout": stdout,
                "stderr": "",
                "execution_time": 0.01,
            }

    monkeypatch.setattr(
        "app.services.code_executor.CodeExecutionEngine", FakeCodeExecutionEngine
    )

    result = await LessonService({"lesson_id": "compiler-output"}).run_code(
        code="real program source",
        language=language,
        stdin="real input",
    )

    assert calls == [("real program source", language, "real input")]
    assert result["success"] is True
    assert result["output"] == stdout
