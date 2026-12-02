"""Captain Byte — contextual personal teacher backend.

Captain Byte is a useful educational companion, not a generic chatbot. It:

- Uses the student's current activity context (code, variables, diagrams,
  simulation state) supplied by Session 1's learning runtime.
- Provides concise explanations, code-line interpretation, debugging guidance,
  algorithm selection, mathematical shortcuts, SQL explanations, concept
  comparisons, common mistake explanations, progressive hints, project guidance,
  interview preparation, reflection after assessments.
- Respects activity type: teaching → helpful explanations; guided practice →
  progressive hints; independent assessment → assistance restrictions.
- Never exposes private answer keys or hidden test cases.
- Never grades independent work through untrusted LLM output.
- Cannot directly award mastery, modify readiness, grant rewards or override
  the canonical orchestrator.

Deterministic grounded content is used for common educational explanations.
External LLM calls are selective and cached.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import hashlib
import json
import logging

from app.services.ai_core import chat_completion, parse_json
from app.services.cache import cache
from app.services.skill_assessment import _get_user
from app.database import get_session, AsyncSession
from app.repositories.identity import UserRepository

logger = logging.getLogger(__name__)

CAPTAIN_BYTE_CACHE_TTL = 3600  # 1 hour

# ─── Activity types where assistance is restricted ─────────────────────────
RESTRICTED_ACTIVITY_TYPES = {"assessment", "challenge", "mock_oa", "interview_answer", "retest"}

# ─── Progressive hint levels ───────────────────────────────────────────────
HINT_LEVELS = [
    "nudge",        # small nudge — direction only
    "observation",  # relevant observation about the code/problem
    "narrowed",     # narrowed approach — which technique to consider
    "partial",      # partial construction — skeleton or key step
    "worked",       # worked explanation — only when explicitly permitted
]


@dataclass
class ActivityContext:
    """Public activity context supplied by Session 1's learning runtime.

    Never contains hidden answers, private test cases, or evaluator internals.
    """
    activity_type: str  # learn | practice | assessment | challenge | repair | retest
    skill_id: Optional[str] = None
    topic: Optional[str] = None
    sub_topic: Optional[str] = None
    language: Optional[str] = None
    code: Optional[str] = None
    output: Optional[str] = None
    expected_output: Optional[str] = None
    error_message: Optional[str] = None
    test_results: Optional[List[dict]] = None  # public (pass/fail) results only
    hints_used: int = 0
    attempt_number: int = 1
    time_spent_seconds: int = 0
    variables: Optional[Dict[str, Any]] = None  # inspected variable state
    call_stack: Optional[List[dict]] = None  # execution trace frames
    diagram_refs: Optional[List[str]] = None  # references to visual diagrams
    equation_refs: Optional[List[str]] = None  # references to math equations
    simulation_state: Optional[Dict[str, Any]] = None  # interactive simulation state
    lesson_id: Optional[str] = None
    question_id: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class CaptainByteResponse:
    """Response from Captain Byte."""
    message: str
    mood: str = "encouraging"
    hint_level: Optional[int] = None  # 0-4 index into HINT_LEVELS
    hints_remaining: Optional[int] = None
    assistance_restricted: bool = False
    diagnosis_codes: List[str] = field(default_factory=list)
    suggested_next_step: Optional[str] = None
    context_refs: List[str] = field(default_factory=list)  # line numbers, variables, etc.
    parameter_version: str = "captain-byte-v1"


class CaptainByte:
    """Captain Byte — contextual personal teacher.

    All methods are deterministic where possible. LLM calls are used
    selectively for situations that genuinely require natural language
    generation, with caching and graceful fallback.
    """

    def __init__(self):
        self._version = "captain-byte-v1"

    # ── Public entry point ──────────────────────────────────────────────

    async def respond(
        self,
        user_id: str,
        context: ActivityContext,
        student_message: Optional[str] = None,
    ) -> CaptainByteResponse:
        """Generate a contextual response from Captain Byte.

        Args:
            user_id: The student's user ID.
            context: Public activity context from Session 1's runtime.
            student_message: Optional free-text message from the student.

        Returns:
            CaptainByteResponse with message, mood, hint level, and context refs.
        """
        # Determine if assistance is restricted (independent assessment)
        restricted = context.activity_type in RESTRICTED_ACTIVITY_TYPES

        # Build deterministic response based on context signals
        if context.error_message and context.activity_type in ("practice", "learn", "repair"):
            return await self._debugging_guidance(context, restricted)

        if context.output is not None and context.expected_output is not None:
            return await self._output_interpretation(context, restricted)

        if context.hints_used > 0 and context.activity_type in ("practice", "guided_practice"):
            return await self._progressive_hint(context, restricted)

        if student_message:
            return await self._contextual_explanation(context, student_message, restricted)

        # Default: brief contextual check-in
        return await self._check_in(context, restricted)

    # ── Debugging guidance ──────────────────────────────────────────────

    async def _debugging_guidance(
        self,
        context: ActivityContext,
        restricted: bool,
    ) -> CaptainByteResponse:
        """Guide debugging using actual error output, never fabricating results."""
        error = context.error_message or ""
        code = context.code or ""
        language = context.language or "code"

        # Deterministic diagnosis from observable signals
        codes: List[str] = []
        if "syntax" in error.lower():
            codes.append("syntax_error")
        elif "timeout" in error.lower() or "time limit" in error.lower():
            codes.append("time_limit_exceeded")
        elif "index" in error.lower() and ("out of range" in error.lower() or "out of bounds" in error.lower()):
            codes.append("index_out_of_bounds")
        elif "null" in error.lower() or "none" in error.lower() or "nil" in error.lower():
            codes.append("null_reference")
        elif "key" in error.lower():
            codes.append("key_error")

        if restricted:
            message = (
                f"Captain Byte: I can see a {language} execution issue. "
                "Because this is an independent assessment, I can't give you the fix. "
                "Try reading the error message carefully — it tells you where to look."
            )
        else:
            message = self._build_debug_message(error, code, language, codes)

        return CaptainByteResponse(
            message=message,
            mood="encouraging",
            assistance_restricted=restricted,
            diagnosis_codes=codes,
            suggested_next_step="Read the error line, trace variable values, test with small input.",
            context_refs=self._extract_code_refs(code, error),
            parameter_version=self._version,
        )

    # ── Output interpretation ───────────────────────────────────────────

    async def _output_interpretation(
        self,
        context: ActivityContext,
        restricted: bool,
    ) -> CaptainByteResponse:
        """Interpret actual output vs expected output."""
        actual = context.output or ""
        expected = context.expected_output or ""

        if actual.strip() == expected.strip():
            message = "Captain Byte: Your output matches the expected result. Good work — try a trickier input to test edge cases."
            mood = "proud"
        else:
            message = (
                f"Captain Byte: Your output was '{actual[:80]}...' "
                f"but expected '{expected[:80]}...'. "
                "Trace through your code with a small example to find where they diverge."
            )
            mood = "encouraging"

        if restricted:
            message += " (Independent assessment — I can't suggest specific fixes.)"
            assistance_restricted = True
        else:
            assistance_restricted = False

        return CaptainByteResponse(
            message=message,
            mood=mood,
            assistance_restricted=assistance_restricted,
            suggested_next_step="Compare variable states at each step with expected values.",
            context_refs=["output", "expected_output"],
            parameter_version=self._version,
        )

    # ── Progressive hints ───────────────────────────────────────────────

    async def _progressive_hint(
        self,
        context: ActivityContext,
        restricted: bool,
    ) -> CaptainByteResponse:
        """Provide progressive hints without revealing the answer."""
        if restricted:
            return CaptainByteResponse(
                message="Captain Byte: This is an independent assessment. I can't give hints here — work through it yourself.",
                mood="serious",
                assistance_restricted=True,
                parameter_version=self._version,
            )

        level = min(context.hints_used, 4)
        hint_texts = {
            0: "Captain Byte: Take a small step back. What is the problem asking you to compute?",
            1: "Captain Byte: Look at the variables you've declared — which one holds the result you need?",
            2: "Captain Byte: Try tracing through with a tiny input (e.g. a 3-element array). Write down each value.",
            3: "Captain Byte: Consider using a loop or recursion here. What's the base case?",
            4: "Captain Byte: Here's the skeleton: set up your accumulator, iterate, update on each step, then return.",
        }
        message = hint_texts.get(level, hint_texts[4])

        return CaptainByteResponse(
            message=message,
            mood="encouraging",
            hint_level=level,
            hints_remaining=max(0, 4 - level),
            assistance_restricted=False,
            suggested_next_step="Apply the hint, then try again independently.",
            context_refs=["code"],
            parameter_version=self._version,
        )

    # ── Contextual explanation ──────────────────────────────────────────

    async def _contextual_explanation(
        self,
        context: ActivityContext,
        student_message: str,
        restricted: bool,
    ) -> CaptainByteResponse:
        """Answer student questions using actual activity context."""
        # Use LLM selectively with actual context, never private data
        context_summary = self._build_context_summary(context)

        system_prompt = (
            "You are Captain Byte, a warm, wry, encouraging programming teacher. "
            "You never reveal answers to independent assessments. "
            "You explain using the student's actual code, variables, and output. "
            "Be concise. Use the student's current activity context. "
            "If this is an independent assessment, only offer encouragement and "
            "general strategy — never specific fixes."
        )

        user_prompt = (
            f"Student context: {context_summary}\n"
            f"Activity type: {context.activity_type}\n"
            f"Student asks: {student_message}\n"
            f"Restricted (independent assessment): {restricted}\n"
            "Respond helpfully but never reveal private answers or test cases."
        )

        cache_key = f"captain_byte:{hashlib.sha256(user_prompt.encode()).hexdigest()[:16]}"
        cached = await cache.get(cache_key)
        if cached:
            try:
                data = json.loads(cached)
                return CaptainByteResponse(**data)
            except Exception:
                pass

        try:
            result = await chat_completion(
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                model=None,  # use default
                temperature=0.3,
            )
            content = result.get("content", "") if isinstance(result, dict) else str(result)
        except Exception as exc:
            logger.warning("Captain Byte LLM call failed: %s", exc)
            content = "Captain Byte: I'm having trouble thinking right now. Try re-reading the problem statement and tracing your code step by step."

        response = CaptainByteResponse(
            message=content,
            mood="encouraging",
            assistance_restricted=restricted,
            parameter_version=self._version,
        )

        try:
            await cache.set(cache_key, json.dumps({
                "message": response.message,
                "mood": response.mood,
                "hint_level": response.hint_level,
                "hints_remaining": response.hints_remaining,
                "assistance_restricted": response.assistance_restricted,
                "diagnosis_codes": response.diagnosis_codes,
                "suggested_next_step": response.suggested_next_step,
                "context_refs": response.context_refs,
                "parameter_version": response.parameter_version,
            }), ttl=CAPTAIN_BYTE_CACHE_TTL)
        except Exception:
            pass

        return response

    # ── Check-in ────────────────────────────────────────────────────────

    async def _check_in(
        self,
        context: ActivityContext,
        restricted: bool,
    ) -> CaptainByteResponse:
        """Brief contextual check-in when no specific question is asked."""
        skill = context.skill_id or "this topic"
        if context.attempt_number > 1:
            message = (
                f"Captain Byte: You're on attempt {context.attempt_number} for {skill}. "
                "Take your time — trace through a small example before coding."
            )
        else:
            message = f"Captain Byte: Ready to work on {skill}? Start by writing down what you know, then build from there."

        if restricted:
            message += " This is an independent assessment — work it out yourself."

        return CaptainByteResponse(
            message=message,
            mood="welcome",
            assistance_restricted=restricted,
            suggested_next_step="Read the problem statement carefully, then write your first line of code.",
            context_refs=[context.skill_id] if context.skill_id else [],
            parameter_version=self._version,
        )

    # ── Helpers ─────────────────────────────────────────────────────────

    def _build_debug_message(
        self,
        error: str,
        code: str,
        language: str,
        codes: List[str],
    ) -> str:
        """Build a deterministic debugging message without LLM."""
        if not error:
            return "Captain Byte: Your code ran but the result wasn't what you expected. Trace through it with a small input."

        parts = [f"Captain Byte: I see a {language} issue."]
        if "syntax_error" in codes:
            parts.append("Check for missing colons, parentheses, or indentation.")
        elif "index_out_of_bounds" in codes:
            parts.append("Your code is accessing an index beyond the collection's bounds. Check loop conditions.")
        elif "null_reference" in codes:
            parts.append("You're using a value that hasn't been initialized. Check for null/None before accessing.")
        elif "time_limit_exceeded" in codes:
            parts.append("Your solution is too slow. Consider a more efficient approach.")
        else:
            parts.append("Read the error message — it points to the line where things went wrong.")

        parts.append("Try adding print statements to inspect variable values at each step.")
        return " ".join(parts)

    def _build_context_summary(self, context: ActivityContext) -> str:
        """Build a concise context summary for LLM prompts — no private data."""
        parts: List[str] = []
        if context.skill_id:
            parts.append(f"skill: {context.skill_id}")
        if context.topic:
            parts.append(f"topic: {context.topic}")
        if context.language:
            parts.append(f"language: {context.language}")
        if context.code:
            parts.append(f"code ({len(context.code)} chars): {context.code[:200]}...")
        if context.output:
            parts.append(f"output: {context.output[:200]}")
        if context.error_message:
            parts.append(f"error: {context.error_message[:200]}")
        if context.variables:
            parts.append(f"variables: {json.dumps(context.variables)[:200]}")
        if context.hints_used > 0:
            parts.append(f"hints_used: {context.hints_used}")
        return "; ".join(parts) or "no specific context"

    def _extract_code_refs(self, code: str, error: str) -> List[str]:
        """Extract line numbers and variable references from error messages."""
        refs: List[str] = []
        import re
        # Look for line number references in error messages
        for match in re.finditer(r"line (\d+)", error or ""):
            refs.append(f"line {match.group(1)}")
        # Look for variable names mentioned in errors
        for match in re.finditer(r"(\w+)(?: is not defined| has no attribute)", error or ""):
            refs.append(f"variable: {match.group(1)}")
        return refs[:5]


# Singleton instance
captain_byte = CaptainByte()


# ── Convenience functions for route handlers ────────────────────────────

async def get_captain_byte_response(
    user_id: str,
    context: dict,
    student_message: Optional[str] = None,
) -> dict:
    """Convenience wrapper for route handlers."""
    ctx = ActivityContext(
        activity_type=context.get("activity_type", "learn"),
        skill_id=context.get("skill_id"),
        topic=context.get("topic"),
        sub_topic=context.get("sub_topic"),
        language=context.get("language"),
        code=context.get("code"),
        output=context.get("output"),
        expected_output=context.get("expected_output"),
        error_message=context.get("error_message"),
        test_results=context.get("test_results"),
        hints_used=int(context.get("hints_used", 0)),
        attempt_number=int(context.get("attempt_number", 1)),
        time_spent_seconds=int(context.get("time_spent_seconds", 0)),
        variables=context.get("variables"),
        call_stack=context.get("call_stack"),
        diagram_refs=context.get("diagram_refs"),
        equation_refs=context.get("equation_refs"),
        simulation_state=context.get("simulation_state"),
        lesson_id=context.get("lesson_id"),
        question_id=context.get("question_id"),
        metadata=context.get("metadata", {}),
    )
    response = await captain_byte.respond(user_id, ctx, student_message)
    return {
        "message": response.message,
        "mood": response.mood,
        "hint_level": response.hint_level,
        "hints_remaining": response.hints_remaining,
        "assistance_restricted": response.assistance_restricted,
        "diagnosis_codes": response.diagnosis_codes,
        "suggested_next_step": response.suggested_next_step,
        "context_refs": response.context_refs,
        "parameter_version": response.parameter_version,
    }
