"""Lesson service — PostgreSQL-backed, no MongoDB.

Provides a class-based LessonService that wraps lesson content from the
curriculum registry and delegates database operations to lesson_service.py.
"""

from datetime import datetime, timezone
from typing import Dict, List, Optional, Any

from app.content.curriculum.registry import get_lesson_dict
from app.services.lesson_service import (
    get_user_progress as _get_user_progress,
    record_lesson_progress as _record_lesson_progress,
    complete_step as _complete_step,
    submit_exercise as _submit_exercise,
    skill_for_lesson,
    weakness_tier_for,
)


class LessonService:
    """Lesson service for a single lesson.

    Wraps lesson content from the curriculum registry and provides
    methods for lesson delivery, code execution, assessment, and
    progress tracking.
    """

    def __init__(self, lesson: Dict[str, Any]):
        self.lesson = lesson
        self.lesson_id = lesson.get("lesson_id", "")
        self.slug = lesson.get("slug", self.lesson_id)

    def get_lesson(self) -> Dict[str, Any]:
        """Return full lesson content (with answer keys stripped for public
        consumption — routes call sanitize_lesson separately if needed)."""
        return dict(self.lesson)

    def get_step(self, step_key: str) -> Optional[Dict[str, Any]]:
        """Return a specific step by step_id."""
        for step in self.lesson.get("steps", []):
            if step.get("step_id") == step_key:
                return step
        return None

    async def run_code(
        self,
        code: str,
        language: str,
        stdin: str = "",
    ) -> Dict[str, Any]:
        """Execute code via the compiler service."""
        # Code execution delegates to the canonical code_executor service.
        # Import lazily to avoid circular imports.
        from app.services.code_executor import CodeExecutionEngine
        try:
            engine = CodeExecutionEngine()
            result = await engine.execute_code(code=code, language=language, stdin=stdin)
            data = result if isinstance(result, dict) else {}
            # The canonical compiler returns process output as ``stdout``.
            # Keep the lesson response's legacy ``output`` field, but do not
            # drop real bytes when the embedded lesson path calls that engine.
            output = data.get("stdout")
            if output is None:
                output = data.get("output", "")
            return {
                "success": data.get("success", False),
                "output": output,
                "error": data.get("error"),
                "execution_time_ms": data.get("execution_time_ms"),
            }
        except Exception as e:
            return {"success": False, "output": "", "error": str(e)}

    async def submit_build_step(
        self,
        user_code: str,
        function_name: str,
        test_cases: List[Dict[str, Any]],
        language: str,
    ) -> Dict[str, Any]:
        """Submit build step code for evaluation (alias for build)."""
        return await self.build(code=user_code, function_name=function_name, language=language, test_cases=test_cases)

    async def check_prediction(self, answer: str, step_id: Optional[str] = None) -> Dict[str, Any]:
        """Check a prediction answer (alias for predict)."""
        return await self.predict(answer=answer, step_id=step_id)

    async def check_assessment(self, answers: Dict[str, Any]) -> Dict[str, Any]:
        """Grade an assessment (alias for assess)."""
        return await self.assess(answers=answers)

    async def complete_lesson(
        self,
        user_id: str,
        score: float,
        time_spent_seconds: int = 0,
        role: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Record lesson completion (alias for complete)."""
        return await self.complete(score=score, time_spent_seconds=time_spent_seconds, user_id=user_id)

    async def build(
        self,
        code: str,
        function_name: str,
        language: str,
        step_index: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Submit build step code for evaluation."""
        return await self.run_code(code=code, language=language)

    async def transfer(
        self,
        code: str,
        language: str,
    ) -> Dict[str, Any]:
        """Submit transfer challenge code for evaluation."""
        return await self.run_code(code=code, language=language)

    async def predict(
        self,
        answer: str,
        step_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Check a prediction answer against the server-held key."""
        step = self.get_step(step_id) if step_id else None
        if not step:
            return {"correct": False, "feedback": "Step not found"}
        from app.services.lesson_service import _grade_step_answer
        correct, explanation = _grade_step_answer(step, answer)
        return {"correct": correct, "feedback": explanation}

    async def assess(
        self,
        answers: Dict[str, Any],
        time_spent_seconds: int = 0,
    ) -> Dict[str, Any]:
        """Grade an assessment."""
        questions = self.lesson.get("assessment", {}).get("questions", [])
        correct_count = 0
        results = []
        for q in questions:
            qid = q.get("id", "")
            user_answer = answers.get(qid)
            correct_index = q.get("correct_index")
            correct = user_answer is not None and int(user_answer) == correct_index
            if correct:
                correct_count += 1
            results.append({
                "question_id": qid,
                "correct": correct,
                "feedback": q.get("explanation", ""),
            })
        total = len(questions)
        score = round((correct_count / total) * 100) if total > 0 else 0
        return {
            "score": score,
            "correct_count": correct_count,
            "total_count": total,
            "results": results,
        }

    async def complete(
        self,
        score: float,
        time_spent_seconds: int = 0,
        user_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Record lesson completion."""
        if user_id:
            await _record_lesson_progress(user_id, self.lesson_id, score)
        return {
            "lesson_id": self.lesson_id,
            "score": score,
            "completed": True,
            "time_spent_seconds": time_spent_seconds,
        }

    async def get_progress(
        self,
        user_id: str,
    ) -> Dict[str, Any]:
        """Get user progress for this lesson."""
        return await _get_user_progress(user_id, self.lesson_id)

    def skill(self) -> Optional[str]:
        """Return the skill domain for this lesson."""
        return skill_for_lesson(self.lesson_id)

    def weakness_tier(self, score: float) -> str:
        """Return weakness tier for a score."""
        return weakness_tier_for(score)
