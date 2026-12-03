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
from app.services.misconception_intelligence import MISCONCEPTIONS, diagnose_misconceptions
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
        is_ct = bool(context.skill_id and str(context.skill_id).startswith("computational_thinking"))
        is_lang = bool(context.skill_id and str(context.skill_id).split(".")[0] in ("c", "cpp", "python", "java"))

        # ── Computational Thinking specific paths ─────────────────────────
        if is_ct and context.error_message and context.activity_type in ("practice", "learn", "repair"):
            return await self._ct_debugging_guidance(context, restricted)

        if is_ct and context.output is not None and context.expected_output is not None:
            return await self._ct_output_interpretation(context, restricted)

        if is_ct and context.hints_used > 0 and context.activity_type in ("practice", "guided_practice", "repair"):
            return await self._ct_progressive_hint(context, restricted)

        if is_ct and student_message:
            return await self._ct_contextual_explanation(context, student_message, restricted)

        # ── Language-specific paths (C, C++, Python, Java) ────────────────
        if is_lang and context.error_message and context.activity_type in ("practice", "learn", "repair"):
            return await self._lang_debugging_guidance(context, restricted)

        if is_lang and context.output is not None and context.expected_output is not None:
            return await self._lang_output_interpretation(context, restricted)

        if is_lang and context.hints_used > 0 and context.activity_type in ("practice", "guided_practice", "repair"):
            return await self._lang_progressive_hint(context, restricted)

        if is_lang and student_message:
            return await self._lang_contextual_explanation(context, student_message, restricted)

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

    # ════════════════════════════════════════════════════════════════════════════
    # Computational Thinking — Captain Byte
    # ════════════════════════════════════════════════════════════════════════════

    async def _ct_debugging_guidance(
        self,
        context: ActivityContext,
        restricted: bool,
    ) -> CaptainByteResponse:
        """CT-specific debugging guidance using misconception library."""
        error = context.error_message or ""
        code = context.code or ""
        skill_id = context.skill_id or ""

        # Map CT error patterns to misconceptions
        codes: List[str] = []
        misconception_id: Optional[str] = None

        error_lower = error.lower()
        if "assignment" in error_lower or "=" in error_lower and "==" not in error_lower:
            codes.append("assignment_confusion")
            misconception_id = "ct.assignment_equality"
        if "index" in error_lower and ("out of range" in error_lower or "out of bounds" in error_lower):
            codes.append("index_out_of_bounds")
            misconception_id = "ct.off_by_one_loop"
        if "none" in error_lower or "null" in error_lower:
            codes.append("null_reference")
        if "syntax" in error_lower:
            codes.append("syntax_error")

        # Look up CT misconception for targeted explanation
        ct_misconception = None
        if misconception_id and misconception_id in MISCONCEPTIONS:
            ct_misconception = MISCONCEPTIONS[misconception_id]

        if restricted:
            message = (
                f"Captain Byte: I see a {context.language or 'CT'} execution issue. "
                "Because this is an independent assessment, I can't give you the fix. "
                "Read the error message carefully and trace your variables step by step."
            )
        elif ct_misconception:
            message = (
                f"Captain Byte: This looks like '{ct_misconception.name}'. "
                f"{ct_misconception.targeted_explanation} "
                f"Counterexample: {ct_misconception.counterexample}"
            )
        else:
            message = self._build_ct_debug_message(error, code, codes)

        return CaptainByteResponse(
            message=message,
            mood="encouraging",
            assistance_restricted=restricted,
            diagnosis_codes=codes,
            suggested_next_step="Trace through each line, tracking variable values. Test with a tiny input.",
            context_refs=self._extract_code_refs(code, error),
            parameter_version=self._version,
        )

    async def _ct_output_interpretation(
        self,
        context: ActivityContext,
        restricted: bool,
    ) -> CaptainByteResponse:
        """CT-specific output vs expected interpretation."""
        actual = context.output or ""
        expected = context.expected_output or ""

        if actual.strip() == expected.strip():
            message = "Captain Byte: Your output matches the expected result. Try a trickier input to test edge cases."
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

    async def _ct_progressive_hint(
        self,
        context: ActivityContext,
        restricted: bool,
    ) -> CaptainByteResponse:
        """CT-specific progressive hints mapped to skill/objective."""
        if restricted:
            return CaptainByteResponse(
                message="Captain Byte: This is an independent assessment. I can't give hints here — work through it yourself.",
                mood="serious",
                assistance_restricted=True,
                parameter_version=self._version,
            )

        skill_id = context.skill_id or ""
        level = min(context.hints_used, 4)

        # CT skill-specific hints
        ct_hints = self._get_ct_hints(skill_id, level)

        message = ct_hints.get(level, ct_hints.get(4, "Captain Byte: Try tracing through with a small example."))

        return CaptainByteResponse(
            message=message,
            mood="encouraging",
            hint_level=level,
            hints_remaining=max(0, 4 - level),
            assistance_restricted=False,
            suggested_next_step="Apply the hint, then try again independently.",
            context_refs=["code", skill_id] if skill_id else ["code"],
            parameter_version=self._version,
        )

    async def _ct_contextual_explanation(
        self,
        context: ActivityContext,
        student_message: str,
        restricted: bool,
    ) -> CaptainByteResponse:
        """CT-specific contextual explanation using actual CT context."""
        skill_id = context.skill_id or ""

        # Provide deterministic CT explanations for common questions
        ct_answer = self._ct_deterministic_explanation(student_message, skill_id)
        if ct_answer:
            return CaptainByteResponse(
                message=ct_answer,
                mood="encouraging",
                assistance_restricted=restricted,
                suggested_next_step="Apply this to your current problem and trace through an example.",
                context_refs=[skill_id] if skill_id else [],
                parameter_version=self._version,
            )

        # Fall back to LLM with CT context
        context_summary = self._build_context_summary(context)
        system_prompt = (
            "You are Captain Byte, a warm, wry, encouraging computational thinking teacher. "
            "You never reveal answers to independent assessments. "
            "You explain using the student's actual pseudocode, variables, and output. "
            "Be concise. Focus on CT concepts: decomposition, variables, loops, conditionals, functions, tracing. "
            "If this is an independent assessment, only offer encouragement and general strategy — never specific fixes."
        )

        user_prompt = (
            f"Student context: {context_summary}\n"
            f"Activity type: {context.activity_type}\n"
            f"CT Skill: {skill_id}\n"
            f"Student asks: {student_message}\n"
            f"Restricted (independent assessment): {restricted}\n"
            "Respond helpfully but never reveal private answers or test cases."
        )

        cache_key = f"captain_byte:ct:{hashlib.sha256(user_prompt.encode()).hexdigest()[:16]}"
        cached = await cache.get(cache_key)
        if cached:
            try:
                import json as _json
                data = _json.loads(cached)
                return CaptainByteResponse(**data)
            except Exception:
                pass

        try:
            from app.services.ai_core import chat_completion
            result = await chat_completion(
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                model=None,
                temperature=0.3,
            )
            content = result.get("content", "") if isinstance(result, dict) else str(result)
        except Exception as exc:
            logger.warning("Captain Byte CT LLM call failed: %s", exc)
            content = "Captain Byte: I'm having trouble thinking right now. Try re-reading the problem statement and tracing your code step by step."

        response = CaptainByteResponse(
            message=content,
            mood="encouraging",
            assistance_restricted=restricted,
            parameter_version=self._version,
        )

        try:
            import json as _json
            await cache.set(cache_key, _json.dumps({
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

    def _get_ct_hints(self, skill_id: str, level: int) -> Dict[int, str]:
        """Return CT skill-specific progressive hints."""
        base_hints = {
            0: "Captain Byte: Take a step back. What is the problem asking you to compute?",
            1: "Captain Byte: Look at your variables — which one holds the result you need?",
            2: "Captain Byte: Trace through with a tiny input. Write down each value as it changes.",
            3: "Captain Byte: Consider what changes each iteration. What's your loop condition?",
            4: "Captain Byte: Set up your accumulator before the loop, update inside, return after.",
        }

        # Skill-specific overrides
        skill_hints: Dict[str, Dict[int, str]] = {
            "computational_thinking.variables_state": {
                0: "Captain Byte: What value does each variable hold right now?",
                1: "Captain Byte: Does this variable change, or keep its first value?",
                2: "Captain Byte: Trace line by line — write each variable's value after every assignment.",
                3: "Captain Byte: Remember: assignment copies a value. It does not create a lasting link.",
                4: "Captain Byte: Draw a memory diagram: boxes for variables, values inside them.",
            },
            "computational_thinking.loop_boundaries": {
                0: "Captain Byte: How many times should this loop run?",
                1: "Captain Byte: Does your loop start at 0 or 1? Does it stop at n or n-1?",
                2: "Captain Byte: range(n) gives 0 to n-1 — n values total. The stop is exclusive.",
                3: "Captain Byte: Check your loop condition. Should it be < or <=?",
                4: "Captain Byte: Write out the iteration values: 0, 1, 2, ... until the condition fails.",
            },
            "computational_thinking.counters_accumulators": {
                0: "Captain Byte: Are you counting items, or adding up their values?",
                1: "Captain Byte: Where do you initialize your total? Before or inside the loop?",
                2: "Captain Byte: A counter adds 1 each time. An accumulator adds the item's value.",
                3: "Captain Byte: Initialize your accumulator before the loop. Update inside — never reset.",
                4: "Captain Byte: Trace with [2, 3, 4]. What should total be after each step?",
            },
            "computational_thinking.boolean_logic": {
                0: "Captain Byte: What is the truth value of each part?",
                1: "Captain Byte: AND requires both to be true. OR requires at least one true.",
                2: "Captain Byte: NOT flips the entire result. NOT(True AND False) = NOT(False) = True.",
                3: "Captain Byte: Evaluate inside parentheses first, then apply operators.",
                4: "Captain Byte: Write the truth table: all combinations of True/False for each input.",
            },
            "computational_thinking.short_circuit": {
                0: "Captain Byte: Does the result depend on both sides of the operator?",
                1: "Captain Byte: AND stops at the first False. OR stops at the first True.",
                2: "Captain Byte: If False AND anything = False, the right side never runs.",
                3: "Captain Byte: Short-circuit means evaluation stops early when the result is known.",
                4: "Captain Byte: Trace: does the right side have side effects? They may be skipped.",
            },
            "computational_thinking.functions_decomposition": {
                0: "Captain Byte: What is the function's job? One sentence.",
                1: "Captain Byte: What inputs does it need? What does it return?",
                2: "Captain Byte: Break the problem into steps. Each step can be a line of pseudocode.",
                3: "Captain Byte: Can any step be reused? That's a candidate for its own function.",
                4: "Captain Byte: Write the function signature: name, parameters, return type.",
            },
            "computational_thinking.parameters_return": {
                0: "Captain Byte: Parameter = variable in the definition. Argument = value at the call.",
                1: "Captain Byte: The argument's value is copied into the parameter.",
                2: "Captain Byte: Does your function use return, or just print?",
                3: "Captain Byte: return sends a value back. print only shows it on screen.",
                4: "Captain Byte: Capture the result: result = my_function(arg).",
            },
            "computational_thinking.scope_state": {
                0: "Captain Byte: Where is each variable defined? Inside or outside the function?",
                1: "Captain Byte: Local variables belong only to the function that defines them.",
                2: "Captain Byte: Can function B see function A's local variables?",
                3: "Captain Byte: Each function has its own scope — its own box of variables.",
                4: "Captain Byte: Draw boxes around each function. Variables stay inside their box.",
            },
            "computational_thinking.debugging": {
                0: "Captain Byte: What is the first line where behavior diverges from expected?",
                1: "Captain Byte: Add print statements to inspect variable values at each step.",
                2: "Captain Byte: Compare actual output vs expected output — where do they differ?",
                3: "Captain Byte: Is the bug in the condition, the loop, or the variable update?",
                4: "Captain Byte: Fix one line at a time, then re-test with the same input.",
            },
            "computational_thinking.understanding_problems": {
                0: "Captain Byte: Read the problem statement out loud. What is it asking you to find?",
                1: "Captain Byte: Restate the problem in your own words — what is the goal?",
                2: "Captain Byte: What do you already know? What do you need to figure out?",
                3: "Captain Byte: Can you draw a picture or write down what the input and output should be?",
                4: "Captain Byte: Break the problem into its smallest pieces before solving any of them.",
            },
            "computational_thinking.inputs_outputs": {
                0: "Captain Byte: What do you give to the function as input?",
                1: "Captain Byte: What should the function give back as output?",
                2: "Captain Byte: Name each input and output clearly.",
                3: "Captain Byte: Does every input have a purpose? Does every output get used?",
                4: "Captain Byte: Write the IPO statement: Input = ___, Process = ___, Output = ___.",
            },
            "computational_thinking.problem_decomposition": {
                0: "Captain Byte: Can you name the smallest sub-task you could solve first?",
                1: "Captain Byte: List the steps from start to finish.",
                2: "Captain Byte: Which steps are independent? Which depend on earlier ones?",
                3: "Captain Byte: Could any sub-task be its own function?",
                4: "Captain Byte: Solve one sub-task completely before moving to the next.",
            },
            "computational_thinking.pattern_recognition": {
                0: "Captain Byte: Have you solved a problem like this before?",
                1: "Captain Byte: What is the same about this problem and that one?",
                2: "Captain Byte: What is different? What stays the same?",
                3: "Captain Byte: Can you reuse the same approach with different data?",
                4: "Captain Byte: Describe the pattern in one sentence.",
            },
            "computational_thinking.abstraction": {
                0: "Captain Byte: Which details matter for solving this problem?",
                1: "Captain Byte: Which details can you ignore?",
                2: "Captain Byte: Describe the problem without naming specific values.",
                3: "Captain Byte: What is the essential structure of the problem?",
                4: "Captain Byte: Replace specific details with general placeholders.",
            },
            "computational_thinking.algorithmic_thinking": {
                0: "Captain Byte: What is the first step? What comes after that?",
                1: "Captain Byte: Write each step as a separate instruction.",
                2: "Captain Byte: Are the steps in the right order?",
                3: "Captain Byte: Could someone follow your steps without asking questions?",
                4: "Captain Byte: Number your steps 1, 2, 3... and check each one.",
            },
            "computational_thinking.sequential_execution": {
                0: "Captain Byte: Which line runs first? Second? Last?",
                1: "Captain Byte: Does line 3 depend on line 1 having run first?",
                2: "Captain Byte: Write down each variable's value after every line.",
                3: "Captain Byte: Does changing a variable later affect what happened earlier?",
                4: "Captain Byte: Trace from top to bottom — never skip a line.",
            },
            "computational_thinking.arithmetic_expressions": {
                0: "Captain Byte: Which operation happens first — +, -, *, or /?",
                1: "Captain Byte: Multiplication and division happen before addition and subtraction.",
                2: "Captain Byte: Use parentheses to force the order you want.",
                3: "Captain Byte: Compute the expression inside parentheses first.",
                4: "Captain Byte: Work from innermost parentheses outward.",
            },
            "computational_thinking.comparisons_conditions": {
                0: "Captain Byte: Is the condition true or false for this input?",
                1: "Captain Byte: What happens when the condition is true? What happens when false?",
                2: "Captain Byte: Which branch runs — the if or the else?",
                3: "Captain Byte: Only one branch runs, never both.",
                4: "Captain Byte: Trace both branches separately to compare outcomes.",
            },
            "computational_thinking.logical_operators": {
                0: "Captain Byte: What is the truth value of each condition?",
                1: "Captain Byte: AND needs both true. OR needs at least one true.",
                2: "Captain Byte: NOT flips true to false and false to true.",
                3: "Captain Byte: Evaluate inside parentheses first.",
                4: "Captain Byte: Write out all True/False combinations.",
            },
            "computational_thinking.decision_making": {
                0: "Captain Byte: What condition determines which path to take?",
                1: "Captain Byte: What happens on the true path? On the false path?",
                2: "Captain Byte: Can both paths run at the same time?",
                3: "Captain Byte: Choose the path based on the condition, not your preference.",
                4: "Captain Byte: Test with an input that makes the condition true, then one that makes it false.",
            },
            "computational_thinking.iteration": {
                0: "Captain Byte: What repeats? How many times should it repeat?",
                1: "Captain Byte: What changes each time through the loop?",
                2: "Captain Byte: What stays the same each iteration?",
                3: "Captain Byte: When should the loop stop?",
                4: "Captain Byte: Trace two iterations completely before answering.",
            },
            "computational_thinking.dry_running": {
                0: "Captain Byte: Get a pencil and paper. Write down each variable.",
                1: "Captain Byte: Execute each line and record the state after every line.",
                2: "Captain Byte: Do not skip lines. Do not guess — compute.",
                3: "Captain Byte: Check your trace against the expected output.",
                4: "Captain Byte: If your trace differs from output, find the first line where they diverge.",
            },
            "computational_thinking.test_case_construction": {
                0: "Captain Byte: What is a normal input for this function?",
                1: "Captain Byte: What is the simplest possible input?",
                2: "Captain Byte: What is the largest or edge-case input?",
                3: "Captain Byte: What should the output be for each test case?",
                4: "Captain Byte: Run your function on each test case and compare.",
            },
            "computational_thinking.boundary_conditions": {
                0: "Captain Byte: What is the first element? What is the last?",
                1: "Captain Byte: What happens with an empty list?",
                2: "Captain Byte: What happens with a single element?",
                3: "Captain Byte: Does your loop include or exclude the boundary value?",
                4: "Captain Byte: Test index 0 and index len-1 explicitly.",
            },
            "computational_thinking.algorithm_correctness": {
                0: "Captain Byte: Does your algorithm work for every input, or just one?",
                1: "Captain Byte: What could go wrong with different data?",
                2: "Captain Byte: One passing test does not prove correctness.",
                3: "Captain Byte: Test typical, edge, and boundary cases.",
                4: "Captain Byte: If any test fails, the algorithm is not correct yet.",
            },
            "computational_thinking.invariants": {
                0: "Captain Byte: What stays true before every iteration of the loop?",
                1: "Captain Byte: Name a property that never changes during the loop.",
                2: "Captain Byte: Check the invariant at the start and end of each iteration.",
                3: "Captain Byte: If the invariant breaks, the algorithm has a bug.",
                4: "Captain Byte: Use the invariant to prove your loop is correct.",
            },
            "computational_thinking.time_space_complexity": {
                0: "Captain Byte: How many times does the loop run as n grows?",
                1: "Captain Byte: Does the work grow linearly, quadratically, or stay constant?",
                2: "Captain Byte: Count operations for n = 1, n = 2, n = 10.",
                3: "Captain Byte: Nested loops multiply: outer count times inner count.",
                4: "Captain Byte: Express the growth as O(1), O(n), or O(n^2).",
            },
            "computational_thinking.comparing_alternatives": {
                0: "Captain Byte: What is different about the two solutions?",
                1: "Captain Byte: Which solution uses fewer steps for large input?",
                2: "Captain Byte: Count operations for each solution.",
                3: "Captain Byte: Does either solution fail on edge cases?",
                4: "Captain Byte: Choose the solution that is correct and efficient.",
            },
            "computational_thinking.applying_to_unfamiliar": {
                0: "Captain Byte: Restate the unfamiliar problem in your own words.",
                1: "Captain Byte: What CT skill does this remind you of?",
                2: "Captain Byte: Break the problem into pieces you already know how to solve.",
                3: "Captain Byte: Solve one piece, then combine the pieces.",
                4: "Captain Byte: Explain your solution without looking at hints.",
            },

            # ═════════════════════════════════════════════════════════════════════
            # C LANGUAGE HINTS
            # ═════════════════════════════════════════════════════════════════════
            "c.pointers": {
                0: "Captain Byte: What does p hold — an address or a value?",
                1: "Captain Byte: &x gives the address of x. *p follows that address to get the value.",
                2: "Captain Byte: p and *p are different. p is the address; *p is what lives there.",
                3: "Captain Byte: Draw two boxes: one for x (value), one for p (address of x).",
                4: "Captain Byte: Trace *p = 99: follow p's address, write 99 into that box.",
            },
            "c.array_bounds": {
                0: "Captain Byte: What is the first valid index of a C array?",
                1: "Captain Byte: int arr[5] has indices 0, 1, 2, 3, 4 — not 5.",
                2: "Captain Byte: Does your loop stop at i < 5 or i <= 5?",
                3: "Captain Byte: arr[5] is past the end — undefined behavior.",
                4: "Captain Byte: Count: 0, 1, 2, 3, 4 — five values, last index is 4.",
            },
            "c.memory_allocation": {
                0: "Captain Byte: Does malloc initialize the memory it allocates?",
                1: "Captain Byte: malloc gives you uninitialized memory — garbage values.",
                2: "Captain Byte: calloc zero-initializes; malloc does not.",
                3: "Captain Byte: After free(p), p still holds the old address — dangling pointer.",
                4: "Captain Byte: Always check if malloc returned NULL before using the pointer.",
            },
            "c.scope_lifetime": {
                0: "Captain Byte: Where is the variable declared — inside or outside this block?",
                1: "Captain Byte: C variables have block scope — they live between { and }.",
                2: "Captain Byte: When the block ends, the variable no longer exists.",
                3: "Captain Byte: Returning &x from a function gives a dangling pointer.",
                4: "Captain Byte: Draw stack frames — local variables die when the function returns.",
            },
            "c.undefined_behavior": {
                0: "Captain Byte: Is signed int overflow well-defined in C?",
                1: "Captain Byte: No — signed integer overflow is undefined behavior.",
                2: "Captain Byte: Reading uninitialized memory is also undefined behavior.",
                3: "Captain Byte: Undefined behavior means anything can happen — crash, wrong result, or 'works'.",
                4: "Captain Byte: Use unsigned for well-defined wraparound; avoid signed overflow.",
            },
            "c.pass_by_value": {
                0: "Captain Byte: Does C pass variables by value or by reference?",
                1: "Captain Byte: C passes a copy of the value. The function cannot change the caller's variable.",
                2: "Captain Byte: To modify the caller's variable, pass a pointer (&x) and dereference (*p).",
                3: "Captain Byte: void inc(int x) { x++; } — x is a copy, incrementing it does nothing to the caller.",
                4: "Captain Byte: void inc(int *p) { (*p)++; } — now you can change the caller's variable.",
            },
            "c.variables": {
                0: "Captain Byte: What comes first — the type or the variable name?",
                1: "Captain Byte: In C, the type comes first: int x; then the name.",
                2: "Captain Byte: int x = 10; declares x and gives it an initial value of 10.",
                3: "Captain Byte: Local variables are not initialized — they hold garbage until you assign.",
                4: "Captain Byte: Always initialize variables before reading them to avoid undefined behavior.",
            },
            "c.operators": {
                0: "Captain Byte: Is 7 / 2 equal to 3.5 or 3 in C?",
                1: "Captain Byte: When both operands are int, C does integer division — it truncates.",
                2: "Captain Byte: 7 / 2 = 3 in C (the remainder is discarded), not 3.5.",
                3: "Captain Byte: Use float or cast one operand to get decimal division.",
                4: "Captain Byte: (float)7 / 2 gives 3.5 because one operand becomes float.",
            },
            "c.conditionals": {
                0: "Captain Byte: What keyword starts an if statement in C?",
                1: "Captain Byte: if (condition) runs the block only when condition is true.",
                2: "Captain Byte: else runs when the if condition is false.",
                3: "Captain Byte: Only one branch executes — if or else, never both.",
                4: "Captain Byte: switch cases fall through unless you use break.",
            },
            "c.loops": {
                0: "Captain Byte: What are the three parts of a for loop?",
                1: "Captain Byte: for (init; condition; update) — init runs once, condition is checked each time, update runs after each iteration.",
                2: "Captain Byte: for (int i = 0; i < 5; i++) runs 5 times: i = 0, 1, 2, 3, 4.",
                3: "Captain Byte: Don't forget to update the loop variable — otherwise you get an infinite loop.",
                4: "Captain Byte: while loops check the condition before each iteration. Make sure it can become false.",
            },
            "c.functions": {
                0: "Captain Byte: Does C pass arguments by value or by reference?",
                1: "Captain Byte: C passes by value — the function gets a copy of the argument.",
                2: "Captain Byte: Changes to the parameter don't affect the caller's variable.",
                3: "Captain Byte: A return value must be captured (result = f(x)) — calling alone discards it.",
                4: "Captain Byte: To modify the caller's variable, pass a pointer and dereference it.",
            },
            "c.arrays_c": {
                0: "Captain Byte: What is the first valid index of a C array?",
                1: "Captain Byte: int arr[5] has indices 0, 1, 2, 3, 4 — not 5.",
                2: "Captain Byte: Does your loop stop at i < 5 or i <= 5?",
                3: "Captain Byte: arr[5] is past the end — undefined behavior.",
                4: "Captain Byte: Count: 0, 1, 2, 3, 4 — five values, last index is 4.",
            },
            "c.strings_c": {
                0: "Captain Byte: What ends a C string?",
                1: "Captain Byte: C strings end with a null terminator \\0.",
                2: "Captain Byte: strlen counts characters before \\0; sizeof includes the whole array.",
                3: "Captain Byte: char str[6] = \"hello\" — strlen is 5, sizeof is 6.",
                4: "Captain Byte: Always leave room for the \\0 terminator in char arrays.",
            },
            "c.memory_addresses": {
                0: "Captain Byte: What does &x give you?",
                1: "Captain Byte: &x is the address-of operator — it gives where x lives in memory.",
                2: "Captain Byte: p = &x makes p hold x's address. *p follows that address to get x's value.",
                3: "Captain Byte: p is the address; *p is the value at that address. p ≠ *p.",
                4: "Captain Byte: Dereferencing a NULL pointer crashes — always check before using *p.",
            },
            "c.dynamic_memory": {
                0: "Captain Byte: Does malloc initialize the memory it allocates?",
                1: "Captain Byte: malloc gives you uninitialized memory — garbage values.",
                2: "Captain Byte: calloc zero-initializes; malloc does not.",
                3: "Captain Byte: After free(p), p still holds the old address — dangling pointer.",
                4: "Captain Byte: Always check if malloc returned NULL before using the pointer.",
            },
            "c.structs": {
                0: "Captain Byte: How do you access a struct member?",
                1: "Captain Byte: Use dot (.) for struct variables: p.x. Use arrow (->) for struct pointers: p->x.",
                2: "Captain Byte: struct Point p = {3, 4}; p.x is 3, p.y is 4.",
                3: "Captain Byte: Struct assignment copies by value — p2 = p1 makes an independent copy.",
                4: "Captain Byte: Changing p2.x doesn't change p1.x because structs are copied, not linked.",
            },
            "c.file_io_c": {
                0: "Captain Byte: What function opens a file in C?",
                1: "Captain Byte: fopen(filename, mode) opens a file and returns a FILE* pointer.",
                2: "Captain Byte: Mode \"w\" writes and truncates; mode \"a\" appends; mode \"r\" reads.",
                3: "Captain Byte: Always check if fopen returned NULL before using the file pointer.",
                4: "Captain Byte: Call fclose() when done to flush buffers and release the file handle.",
            },
            "c.preprocessor": {
                0: "Captain Byte: When does #define substitution happen?",
                1: "Captain Byte: #define MAX 100 replaces MAX with 100 before the compiler runs.",
                2: "Captain Byte: The preprocessor runs first — it's text substitution, not variable declaration.",
                3: "Captain Byte: #define MAX 100; MAX = 200; becomes 100 = 200 — a compile error.",
                4: "Captain Byte: Use const int max = 100 for a real variable, #define for compile-time constants.",
            },
            "c.bitwise_operations_c": {
                0: "Captain Byte: What is the difference between & and &&?",
                1: "Captain Byte: & is bitwise AND (works on individual bits). && is logical AND (works on true/false).",
                2: "Captain Byte: & never short-circuits. && short-circuits — if the left side is false, the right side is skipped.",
                3: "Captain Byte: 5 & 3 = 1 (101 & 011 = 001). 5 && 3 = true (both non-zero).",
                4: "Captain Byte: Use && for conditions, & for bit manipulation.",
            },
            "c.type_casting_c": {
                0: "Captain Byte: What is (int)(7.9) in C?",
                1: "Captain Byte: Casting float to int truncates toward zero — 7.9 becomes 7, not 8.",
                2: "Captain Byte: (int)(-2.9) = -2, not -3. Truncation discards the fractional part.",
                3: "Captain Byte: To force float division, cast one operand: (float)a / b.",
                4: "Captain Byte: Use round() from math.h if you need rounding, not casting.",
            },

            # ══════════════════════════════════════════════════════════════════════
            # C++ LANGUAGE HINTS
            # ══════════════════════════════════════════════════════════════════════
            "cpp.references": {
                0: "Captain Byte: What is a C++ reference — an alias or a copy?",
                1: "Captain Byte: int &r = x makes r another name for x, not a copy.",
                2: "Captain Byte: References cannot be null and cannot be reseated to another variable.",
                3: "Captain Byte: Unlike pointers, references don't need dereferencing with *.",
                4: "Captain Byte: r = 10 changes x directly because r is x.",
            },
            "cpp.object_slicing": {
                0: "Captain Byte: What happens when you assign a Derived object to a Base variable by value?",
                1: "Captain Byte: Only the Base portion is copied — Derived-specific data is sliced off.",
                2: "Captain Byte: Base b = derived_obj; loses Derived members.",
                3: "Captain Byte: Use Base* or Base& to avoid slicing and preserve polymorphism.",
                4: "Captain Byte: Draw the Derived object — show which parts fit into a Base box.",
            },
            "cpp.virtual_dispatch": {
                0: "Captain Byte: Is the function marked virtual?",
                1: "Captain Byte: Virtual functions use the vtable — resolved at runtime based on actual object type.",
                2: "Captain Byte: Non-virtual functions use static binding — based on pointer type, not object type.",
                3: "Captain Byte: Base* b = new Derived(); b->virt() calls Derived::virt() if virtual.",
                4: "Captain Byte: Without virtual, b->virt() calls Base::virt() even if b points to Derived.",
            },
            "cpp.constructors_destructors": {
                0: "Captain Byte: What is construction order — base first or derived first?",
                1: "Captain Byte: Construction: base first, then derived. Destruction: exact reverse.",
                2: "Captain Byte: Derived d; constructs Base(), then Derived(). Destroys ~Derived(), then ~Base().",
                3: "Captain Byte: Constructors cannot be virtual. Destructors should be virtual for polymorphism.",
                4: "Captain Byte: Draw the timeline: Base() → Derived() → ~Derived() → ~Base().",
            },
            "cpp.ownership_raii": {
                0: "Captain Byte: Who owns the memory — the pointer or the object?",
                1: "Captain Byte: RAII ties resource lifetime to object lifetime. smart_ptr cleans up automatically.",
                2: "Captain Byte: new without delete is a memory leak. unique_ptr handles it for you.",
                3: "Captain Byte: delete frees memory but doesn't set the pointer to nullptr.",
                4: "Captain Byte: Prefer unique_ptr for sole ownership, shared_ptr for shared ownership.",
            },
            "cpp.iterator_invalidation": {
                0: "Captain Byte: Does push_back invalidate vector iterators?",
                1: "Captain Byte: Yes — push_back may reallocate, making old iterators dangling.",
                2: "Captain Byte: After erase(), the erased iterator is invalid. Use the return value of erase().",
                3: "Captain Byte: list iterators are more stable than vector iterators for insert/erase.",
                4: "Captain Byte: Always obtain fresh iterators after modifying a container.",
            },
            "cpp.templates": {
                0: "Captain Byte: Are templates runtime or compile-time?",
                1: "Captain Byte: Templates are compile-time code generation — no runtime type information.",
                2: "Captain Byte: add<int> and add<double> generate separate function code at compile time.",
                3: "Captain Byte: Template errors appear at compile time, not runtime.",
                4: "Captain Byte: Think of templates as a code generator, not runtime polymorphism.",
            },
            "cpp.stl_behavior": {
                0: "Captain Byte: What is the complexity of vector::insert at the front?",
                1: "Captain Byte: O(n) — all elements must shift. Use list or deque for O(1) front insertion.",
                2: "Captain Byte: map is ordered (red-black tree). unordered_map is hash-based.",
                3: "Captain Byte: Choose container by your access pattern: index → vector, key → map.",
                4: "Captain Byte: Check cppreference for complexity guarantees of each operation.",
            },

            # ═════════════════════════════════════════════════════════════════════
            # PYTHON LANGUAGE HINTS
            # ═════════════════════════════════════════════════════════════════════
            "python.mutable_immutable": {
                0: "Captain Byte: Does b = a create a new list or another name for the same list?",
                1: "Captain Byte: Python variables are names bound to objects, not boxes holding values.",
                2: "Captain Byte: a and b refer to the same list object. Mutating through b affects a too.",
                3: "Captain Byte: Use b = a.copy() or b = list(a) for an independent copy.",
                4: "Captain Byte: Draw one list object with two names pointing to it.",
            },
            "python.identity_vs_equality": {
                0: "Captain Byte: Does == check values or object identity?",
                1: "Captain Byte: == checks value equality. is checks object identity (same memory address).",
                2: "Captain Byte: [1, 2] == [1, 2] is True. [1, 2] is [1, 2] is False (different objects).",
                3: "Captain Byte: Use == for values, is for identity (e.g., x is None).",
                4: "Captain Byte: Draw two separate list objects — same contents, different addresses.",
            },
            "python.mutable_default_args": {
                0: "Captain Byte: When is a default argument evaluated — at definition or call time?",
                1: "Captain Byte: Default arguments are evaluated once at function definition time.",
                2: "Captain Byte: Mutable defaults (lists, dicts) are shared across all calls.",
                3: "Captain Byte: Use None as default: def f(x, lst=None): if lst is None: lst = []",
                4: "Captain Byte: Draw the function definition — the default list is created once, then reused.",
            },
            "python.scope_closure": {
                0: "Captain Byte: Can an inner function modify an outer variable without nonlocal?",
                1: "Captain Byte: No — assignment inside inner creates a new local variable, not modifying outer.",
                2: "Captain Byte: Use nonlocal x to modify the enclosing scope variable.",
                3: "Captain Byte: x = 2 inside inner() creates inner's own x, shadowing outer's x.",
                4: "Captain Byte: Draw scope chain — outer x and inner x are different variables.",
            },
            "python.shallow_vs_deep_copy": {
                0: "Captain Byte: Does .copy() copy nested objects too?",
                1: "Captain Byte: No — shallow copy copies the container but shares nested mutable objects.",
                2: "Captain Byte: b = a.copy() creates new outer list, same inner list references.",
                3: "Captain Byte: Use copy.deepcopy() for full independence of nested structures.",
                4: "Captain Byte: Draw nested lists — shallow copy shares inner lists, deep copy doesn't.",
            },
            "python.iterator_exhaustion": {
                0: "Captain Byte: Can you iterate over a generator twice?",
                1: "Captain Byte: No — generators are single-pass iterators. Once exhausted, they're done.",
                2: "Captain Byte: list(g) consumes all values. Second list(g) yields nothing.",
                3: "Captain Byte: Create a new generator if you need to iterate again.",
                4: "Captain Byte: Show the generator state: created → consuming → exhausted (StopIteration).",
            },
            "python.generators": {
                0: "Captain Byte: Does a generator function run when you call it?",
                1: "Captain Byte: No — calling gen() returns a generator object. Body runs on first next().",
                2: "Captain Byte: yield suspends execution and returns a value. Resumes from that point next time.",
                3: "Captain Byte: Generators are lazy — values produced one at a time, not all at once.",
                4: "Captain Byte: Trace: gen() → next() (prints, yields) → next() (resumes, prints, yields).",
            },
            "python.exception_handling": {
                0: "Captain Byte: Does except: catch all exceptions?",
                1: "Captain Byte: Yes — bare except: catches everything including KeyboardInterrupt.",
                2: "Captain Byte: Use except Exception: for most errors, letting SystemExit/KeyboardInterrupt propagate.",
                3: "Captain Byte: Check the exception hierarchy: BaseException → Exception → specific errors.",
                4: "Captain Byte: Catch specific exceptions, not everything.",
            },

            # ═════════════════════════════════════════════════════════════════════
            # JAVA LANGUAGE HINTS
            # ══════════════════════════════════════════════════════════════════════
            "java.primitive_vs_reference": {
                0: "Captain Byte: Is Java pass-by-value or pass-by-reference?",
                1: "Captain Byte: Java is pass-by-value. For objects, the value is the reference (address).",
                2: "Captain Byte: The method gets a copy of the reference — reassigning it doesn't affect caller.",
                3: "Captain Byte: Modifying the object through the reference works; reassigning the parameter doesn't.",
                4: "Captain Byte: Draw: caller variable → object. Method gets copy of the arrow.",
            },
            "java.string_equality": {
                0: "Captain Byte: Does == compare string content in Java?",
                1: "Captain Byte: No — == compares object references (memory addresses) for objects.",
                2: "Captain Byte: Use .equals() to compare string content.",
                3: "Captain Byte: String literals may be interned, but new String() always creates new objects.",
                4: "Captain Byte: Draw two String objects with same content at different addresses.",
            },
            "java.pass_by_value": {
                0: "Captain Byte: Can a Java method change which object the caller's variable refers to?",
                1: "Captain Byte: No — the method gets a copy of the reference. Reassigning the parameter is local.",
                2: "Captain Byte: Modifying the object through the reference works (sb.append()).",
                3: "Captain Byte: Reassigning the parameter (sb = new ...) only affects the local copy.",
                4: "Captain Byte: Draw caller reference → object, method parameter → copy of same arrow.",
            },
            "java.overloading_vs_overriding": {
                0: "Captain Byte: Does overloading require inheritance?",
                1: "Captain Byte: No — overloading is same class, same name, different parameters.",
                2: "Captain Byte: Overriding requires inheritance — subclass redefines parent method.",
                3: "Captain Byte: Overloading is compile-time. Overriding is runtime polymorphism.",
                4: "Captain Byte: Show side-by-side: same class (overloading) vs parent+child (overriding).",
            },
            "java.static_vs_instance": {
                0: "Captain Byte: Can a static method access instance variables directly?",
                1: "Captain Byte: No — static methods belong to the class, not any instance. No 'this'.",
                2: "Captain Byte: Static members are shared across all instances.",
                3: "Captain Byte: Instance variables need an object — static context has no object.",
                4: "Captain Byte: Draw: class has one static member, each object has its own instance members.",
            },
            "java.interfaces_inheritance": {
                0: "Captain Byte: Can a Java class extend two classes?",
                1: "Captain Byte: No — single inheritance of classes, multiple inheritance of type via interfaces.",
                2: "Captain Byte: class C extends A implements B1, B2 is valid. class C extends A, B is not.",
                3: "Captain Byte: Interfaces define contracts (method signatures), not implementation (pre-Java 8).",
                4: "Captain Byte: Draw: one arrow up (extends), multiple arrows to interfaces (implements).",
            },
            "java.collections_generics": {
                0: "Captain Byte: Are Java generics checked at runtime or compile time?",
                1: "Captain Byte: Compile time only. Generics use type erasure — removed at runtime.",
                2: "Captain Byte: ArrayList<String> and ArrayList<Integer> have the same runtime class.",
                3: "Captain Byte: Generics provide compile-time type safety, not runtime checks.",
                4: "Captain Byte: Show: compiler inserts casts at runtime for generic type safety.",
            },
            "java.exception_handling": {
                0: "Captain Byte: Must all exceptions be caught or declared?",
                1: "Captain Byte: No — only checked exceptions (IOException, etc.) must be caught or declared.",
                2: "Captain Byte: Unchecked exceptions (RuntimeException) don't require declaration.",
                3: "Captain Byte: Checked = Exception subclass but not RuntimeException. Unchecked = RuntimeException subclass.",
                4: "Captain Byte: Draw hierarchy: Throwable → Exception → (RuntimeException, IOException).",
            },
        }

        return skill_hints.get(skill_id, base_hints)

    def _ct_deterministic_explanation(self, message: str, skill_id: str) -> Optional[str]:
        """Provide deterministic CT explanations for common student questions."""
        msg = message.lower()

        if "assignment" in msg or "=" in msg and "==" in msg:
            if skill_id == "computational_thinking.variables_state":
                return ("Captain Byte: = is assignment (copy a value). == is comparison (check equality). "
                        "x = 5 copies 5 into x. x == 5 asks 'is x equal to 5?' — it does not change x.")

        if "off by one" in msg or "range" in msg:
            if skill_id == "computational_thinking.loop_boundaries":
                return ("Captain Byte: range(n) produces n values: 0, 1, ..., n-1. "
                        "The stop value n is exclusive — never produced. "
                        "range(1, n+1) produces n values: 1, 2, ..., n.")

        if "accumulator" in msg or "total" in msg or "reset" in msg:
            if skill_id == "computational_thinking.counters_accumulators":
                return ("Captain Byte: Initialize your accumulator BEFORE the loop. "
                        "Inside the loop, only update it — never reset it to 0. "
                        "Resetting inside loses everything from previous iterations.")

        if "short circuit" in msg or "short-circuit" in msg:
            if skill_id == "computational_thinking.short_circuit":
                return ("Captain Byte: AND stops at the first False. OR stops at the first True. "
                        "Remaining operands are not evaluated — including any side effects.")

        if "local" in msg or "scope" in msg:
            if skill_id == "computational_thinking.scope_state":
                return ("Captain Byte: Variables defined inside a function are local to that function. "
                        "Other functions cannot see them. Each function has its own scope.")

        if "return" in msg or "print" in msg:
            if skill_id == "computational_thinking.parameters_return":
                return ("Captain Byte: print() shows text on screen but returns nothing. "
                        "return sends a value back to the caller. "
                        "Capture it: result = my_function().")

        if "decompose" in msg or "break down" in msg or "sub-problem" in msg:
            if skill_id == "computational_thinking.problem_decomposition":
                return ("Captain Byte: Decomposition means splitting a big problem into smaller, "
                        "independent sub-problems. Solve each sub-problem, then combine the answers.")

        if "pattern" in msg and "recogn" in msg:
            if skill_id == "computational_thinking.pattern_recognition":
                return ("Captain Byte: Pattern recognition means noticing that a new problem "
                        "resembles one you have already solved, so you can reuse the approach.")

        if "abstract" in msg or "abstraction" in msg:
            if skill_id == "computational_thinking.abstraction":
                return ("Captain Byte: Abstraction means hiding unnecessary details and focusing "
                        "on what is essential. Ignore the parts that do not affect the answer.")

        if "loop" in msg and ("repeat" in msg or "iteration" in msg):
            if skill_id == "computational_thinking.iteration":
                return ("Captain Byte: Iteration means repeating a block of code. "
                        "Each repetition is an iteration. The loop condition decides when to stop.")

        if "trace" in msg or "dry run" in msg:
            if skill_id == "computational_thinking.dry_running":
                return ("Captain Byte: Dry running means executing code on paper, line by line, "
                        "writing down every variable's value after each step. Never guess — compute.")

        if "function" in msg and ("parameter" in msg or "argument" in msg):
            if skill_id == "computational_thinking.parameters_return":
                return ("Captain Byte: A parameter is the variable in the function definition. "
                        "An argument is the value passed when you call the function. "
                        "The argument's value is copied into the parameter.")

        if "return" in msg and "value" in msg:
            if skill_id == "computational_thinking.parameters_return":
                return ("Captain Byte: return sends a value back to the caller. "
                        "print only displays text. Capture the return value: result = my_function().")

        if "loop" in msg and "boundary" in msg:
            if skill_id == "computational_thinking.loop_boundaries":
                return ("Captain Byte: Loop boundaries are the start and stop conditions. "
                        "range(n) starts at 0 and stops before n. Check < vs <= carefully.")

        if "counter" in msg or "accumulator" in msg:
            if skill_id == "computational_thinking.counters_accumulators":
                return ("Captain Byte: A counter adds 1 each iteration. "
                        "An accumulator adds the item's value each iteration. "
                        "Initialize accumulators before the loop, never reset inside.")

        if "scope" in msg or "local variable" in msg:
            if skill_id == "computational_thinking.scope_state":
                return ("Captain Byte: Local variables exist only inside their function. "
                        "Other functions cannot see them. Each function has its own scope.")

        if "debug" in msg or "bug" in msg:
            if skill_id == "computational_thinking.debugging":
                return ("Captain Byte: Debugging means finding the root cause of an error. "
                        "Trace line by line, compare actual vs expected output, and fix one line at a time.")

        if "test case" in msg or "test" in msg:
            if skill_id == "computational_thinking.test_case_construction":
                return ("Captain Byte: Test cases should cover typical inputs, edge cases "
                        "(empty, single element), and boundary values (first, last, min, max).")

        if "invariant" in msg:
            if skill_id == "computational_thinking.invariants":
                return ("Captain Byte: An invariant is a condition that stays true before and after "
                        "every loop iteration. Use it to prove your algorithm is correct.")

        if "complexity" in msg or "big o" in msg or "o(" in msg:
            if skill_id == "computational_thinking.time_space_complexity":
                return ("Captain Byte: Time complexity measures how work grows with input size. "
                        "A loop running n times with constant work is O(n). "
                        "Nested loops multiply: n × n = O(n^2).")

        # ════════════════════════════════════════════════════════════════════════
        # C LANGUAGE EXPLANATIONS
        # ═════════════════════════════════════════════════════════════════════════

        if "pointer" in msg or "address" in msg:
            if skill_id == "c.pointers":
                return ("Captain Byte: A pointer holds a memory address, not the value itself. "
                        "&x gives x's address. *p follows that address to get the value stored there. "
                        "p ≠ *p — p is the address, *p is the value at that address.")

        if "null terminator" in msg or "\\0" in msg or "null" in msg and "string" in msg:
            if skill_id == "c.string_termination":
                return ("Captain Byte: C strings end with a null terminator \\0. "
                        "strlen counts characters before \\0. sizeof includes the entire array including \\0.")

        if "malloc" in msg or "free" in msg or "allocate" in msg:
            if skill_id == "c.memory_allocation":
                return ("Captain Byte: malloc allocates uninitialized memory (garbage values). "
                        "free deallocates memory but doesn't change the pointer. "
                        "Accessing freed memory is undefined behavior (use-after-free).")

        if "dangling" in msg or "local variable" in msg and "return" in msg:
            if skill_id == "c.scope_lifetime":
                return ("Captain Byte: Local variables exist only in their function's stack frame. "
                        "Returning &x gives a dangling pointer — x's memory is destroyed when the function returns.")

        if "undefined behavior" in msg or "overflow" in msg:
            if skill_id == "c.undefined_behavior":
                return ("Captain Byte: Signed integer overflow is undefined behavior in C. "
                        "Reading uninitialized memory or accessing freed memory is also undefined. "
                        "The result is unpredictable — it may crash or give wrong answers.")

        if "pass by value" in msg or "pass-by-value" in msg:
            if skill_id == "c.pass_by_value":
                return ("Captain Byte: C passes arguments by value — the function gets a copy. "
                        "Changes to the parameter don't affect the caller's variable. "
                        "Use pointers (*p, &x) to modify the caller's variable.")

        # ════════════════════════════════════════════════════════════════════════
        # C++ LANGUAGE EXPLANATIONS
        # ═════════════════════════════════════════════════════════════════════════

        if "reference" in msg and "alias" in msg:
            if skill_id == "cpp.references":
                return ("Captain Byte: A C++ reference is an alias — another name for an existing variable. "
                        "int &r = x makes r refer to x. Changes through r affect x directly. "
                        "References cannot be null and cannot be reseated.")

        if "slicing" in msg:
            if skill_id == "cpp.object_slicing":
                return ("Captain Byte: Object slicing copies only the Base portion when assigning "
                        "a Derived object to a Base by value. Derived-specific data is lost. "
                        "Use Base* or Base& to avoid slicing.")

        if "virtual" in msg and "dispatch" in msg:
            if skill_id == "cpp.virtual_dispatch":
                return ("Captain Byte: Only virtual functions use dynamic dispatch (vtable). "
                        "Non-virtual functions use static binding based on the pointer type. "
                        "Base* b = new Derived(); b->virt() calls Derived::virt() if virtual.")

        if "constructor" in msg or "destructor" in msg:
            if skill_id == "cpp.constructors_destructors":
                return ("Captain Byte: Construction: base first, then derived. "
                        "Destruction: exact reverse — derived first, then base. "
                        "Constructors cannot be virtual; destructors should be virtual for polymorphism.")

        if "raii" in msg or "smart pointer" in msg or "unique_ptr" in msg:
            if skill_id == "cpp.ownership_raii":
                return ("Captain Byte: RAII ties resource lifetime to object lifetime. "
                        "delete frees memory but doesn't null the pointer. "
                        "unique_ptr owns exclusively; shared_ptr shares ownership via reference counting.")

        if "iterator" in msg and "invalidat" in msg:
            if skill_id == "cpp.iterator_invalidation":
                return ("Captain Byte: Container modifications like push_back may reallocate, "
                        "invalidating all existing iterators. Always obtain fresh iterators after modifying containers.")

        if "template" in msg:
            if skill_id == "cpp.templates":
                return ("Captain Byte: Templates are compile-time code generation. "
                        "The compiler generates concrete code for each unique type used. "
                        "No runtime type information is involved.")

        if "stl" in msg or "vector" in msg or "map" in msg:
            if skill_id == "cpp.stl_behavior":
                return ("Captain Byte: vector::insert at front is O(n) — elements shift. "
                        "map is ordered (red-black tree). unordered_map is hash-based. "
                        "Choose container by your access pattern.")

        # ════════════════════════════════════════════════════════════════════════
        # PYTHON LANGUAGE EXPLANATIONS
        # ═════════════════════════════════════════════════════════════════════════

        if "alias" in msg or "same object" in msg:
            if skill_id == "python.mutable_immutable":
                return ("Captain Byte: Python variables are names bound to objects, not boxes holding values. "
                        "b = a makes b another name for the same object. No copy is made. "
                        "Mutating through one name affects all names bound to that object.")

        if "==" in msg and "is" in msg:
            if skill_id == "python.identity_vs_equality":
                return ("Captain Byte: == checks value equality (contents are the same). "
                        "is checks identity (same object in memory). "
                        "Two different lists with same contents are == but not is.")

        if "default argument" in msg or "mutable default" in msg:
            if skill_id == "python.mutable_default_args":
                return ("Captain Byte: Default arguments are evaluated once at function definition time, "
                        "not per call. Mutable defaults (lists, dicts) are shared across all calls. "
                        "Use None as default: def f(x, lst=None): if lst is None: lst = []")

        if "nonlocal" in msg or "enclosing scope" in msg:
            if skill_id == "python.scope_closure":
                return ("Captain Byte: Assignment inside a nested function creates a local variable "
                        "unless declared nonlocal. To modify an enclosing scope variable, use nonlocal x.")

        if "shallow" in msg or "deep copy" in msg:
            if skill_id == "python.shallow_vs_deep_copy":
                return ("Captain Byte: Shallow copy copies the container but shares nested mutable objects. "
                        "Use copy.deepcopy() for full independence of nested structures.")

        if "exhaust" in msg or "single.pass" in msg:
            if skill_id == "python.iterator_exhaustion":
                return ("Captain Byte: Python iterators are single-pass. Once exhausted, they produce no more values. "
                        "Create a new iterator if you need to iterate again.")

        if "generator" in msg and ("lazy" in msg or "yield" in msg):
            if skill_id == "python.generators":
                return ("Captain Byte: Generator functions are lazy — the body doesn't run until iteration starts. "
                        "Each yield suspends execution and returns a value, resuming from that point on next call.")

        if "bare except" in msg or "except:" in msg:
            if skill_id == "python.exception_handling":
                return ("Captain Byte: bare except: catches all exceptions including KeyboardInterrupt. "
                        "Use except Exception: for most errors, letting SystemExit/KeyboardInterrupt propagate.")

        # ════════════════════════════════════════════════════════════════════════
        # JAVA LANGUAGE EXPLANATIONS
        # ═════════════════════════════════════════════════════════════════════════

        if "pass by value" in msg and "java" in msg:
            if skill_id == "java.pass_by_value":
                return ("Captain Byte: Java is pass-by-value. For objects, the value is the reference (address). "
                        "The method gets a copy of the reference — reassigning the parameter doesn't affect the caller. "
                        "Modifying the object through the reference works.")

        if "==" in msg and ".equals" in msg:
            if skill_id == "java.string_equality":
                return ("Captain Byte: == compares object references (memory addresses) for objects. "
                        "Use .equals() to compare string content. "
                        "String literals may be interned, but new String() always creates new objects.")

        if "static" in msg and "instance" in msg:
            if skill_id == "java.static_vs_instance":
                return ("Captain Byte: Static members belong to the class itself, shared across all instances. "
                        "Instance members belong to each object. Static methods cannot access instance variables directly.")

        if "interface" in msg and "extends" in msg:
            if skill_id == "java.interfaces_inheritance":
                return ("Captain Byte: Java classes can extend only one class but implement multiple interfaces. "
                        "class C extends A implements B1, B2 is valid. class C extends A, B is not.")

        if "generic" in msg or "type erasure" in msg:
            if skill_id == "java.collections_generics":
                return ("Captain Byte: Java generics use type erasure — generic type information is removed at runtime. "
                        "All collections are effectively raw at runtime. Generics provide compile-time checks only.")

        if "checked exception" in msg or "throws" in msg:
            if skill_id == "java.exception_handling":
                return ("Captain Byte: Checked exceptions (IOException) must be caught or declared. "
                        "Unchecked exceptions (RuntimeException subclasses) don't require declaration.")

        return None

    # ════════════════════════════════════════════════════════════════════════════
    # Language-specific — Captain Byte (C, C++, Python, Java)
    # ════════════════════════════════════════════════════════════════════════════

    async def _lang_debugging_guidance(
        self,
        context: ActivityContext,
        restricted: bool,
    ) -> CaptainByteResponse:
        """Language-specific debugging guidance using misconception library."""
        error = context.error_message or ""
        code = context.code or ""
        skill_id = context.skill_id or ""

        # Map language error patterns to misconceptions
        codes: List[str] = []
        misconception_id: Optional[str] = None

        error_lower = error.lower()
        if "null pointer" in error_lower or "segmentation fault" in error_lower:
            codes.append("null_pointer_dereference")
            misconception_id = "c.pointer_vs_value"
        if "index out of bounds" in error_lower or "array index" in error_lower:
            codes.append("index_out_of_bounds")
            misconception_id = "c.array_bounds"
        if "syntax error" in error_lower:
            codes.append("syntax_error")

        # Look up language misconception for targeted explanation
        lang_misconception = None
        if misconception_id and misconception_id in LANGUAGE_MISCONCEPTIONS:
            lang_misconception = LANGUAGE_MISCONCEPTIONS[misconception_id]

        if restricted:
            message = (
                f"Captain Byte: I see a {context.language or 'programming'} execution issue. "
                "Because this is an independent assessment, I can't give you the fix. "
                "Read the error message carefully and trace your variables step by step."
            )
        elif lang_misconception:
            message = (
                f"Captain Byte: This looks like '{lang_misconception.name}'. "
                f"{lang_misconception.targeted_explanation} "
                f"Counterexample: {lang_misconception.counterexample}"
            )
        else:
            message = self._build_lang_debug_message(error, code, codes)

        return CaptainByteResponse(
            message=message,
            mood="encouraging",
            assistance_restricted=restricted,
            diagnosis_codes=codes,
            suggested_next_step="Trace through each line, tracking variable values. Test with a tiny input.",
            context_refs=self._extract_code_refs(code, error),
            parameter_version=self._version,
        )

    async def _lang_output_interpretation(
        self,
        context: ActivityContext,
        restricted: bool,
    ) -> CaptainByteResponse:
        """Language-specific output vs expected interpretation."""
        actual = context.output or ""
        expected = context.expected_output or ""

        if actual.strip() == expected.strip():
            message = "Captain Byte: Your output matches the expected result. Try a trickier input to test edge cases."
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

        return CaptainByteResponse(
            message=message,
            mood=mood,
            assistance_restricted=restricted,
            suggested_next_step="Compare variable states at each step with expected values.",
            context_refs=["output", "expected_output"],
            parameter_version=self._version,
        )

    async def _lang_progressive_hint(
        self,
        context: ActivityContext,
        restricted: bool,
    ) -> CaptainByteResponse:
        """Language-specific progressive hints mapped to skill/objective."""
        if restricted:
            return CaptainByteResponse(
                message="Captain Byte: This is an independent assessment. I can't give hints here — work through it yourself.",
                mood="serious",
                assistance_restricted=True,
                parameter_version=self._version,
            )

        skill_id = context.skill_id or ""
        level = min(context.hints_used, 4)

        # Language skill-specific hints
        lang_hints = self._get_lang_hints(skill_id, level)

        message = lang_hints.get(level, lang_hints.get(4, "Captain Byte: Try tracing through with a small example."))

        return CaptainByteResponse(
            message=message,
            mood="encouraging",
            hint_level=level,
            hints_remaining=max(0, 4 - level),
            assistance_restricted=False,
            suggested_next_step="Apply the hint, then try again independently.",
            context_refs=["code", skill_id] if skill_id else ["code"],
            parameter_version=self._version,
        )

    async def _lang_contextual_explanation(
        self,
        context: ActivityContext,
        student_message: str,
        restricted: bool,
    ) -> CaptainByteResponse:
        """Language-specific contextual explanation using actual language context."""
        skill_id = context.skill_id or ""

        # Provide deterministic language explanations for common questions
        lang_answer = self._lang_deterministic_explanation(student_message, skill_id)
        if lang_answer:
            return CaptainByteResponse(
                message=lang_answer,
                mood="encouraging",
                assistance_restricted=restricted,
                suggested_next_step="Apply this to your current problem and trace through an example.",
                context_refs=[skill_id] if skill_id else [],
                parameter_version=self._version,
            )

        # Fall back to LLM with language context
        context_summary = self._build_context_summary(context)
        system_prompt = (
            "You are Captain Byte, a warm, wry, encouraging programming teacher. "
            "You never reveal answers to independent assessments. "
            "You explain using the student's actual code, variables, and output. "
            "Be concise. Focus on the language-specific concept being learned. "
            "If this is an independent assessment, only offer encouragement and general strategy — never specific fixes."
        )

        user_prompt = (
            f"Student context: {context_summary}\n"
            f"Activity type: {context.activity_type}\n"
            f"Language skill: {skill_id}\n"
            f"Student asks: {student_message}\n"
            f"Restricted (independent assessment): {restricted}\n"
            "Respond helpfully but never reveal private answers or test cases."
        )

        cache_key = f"captain_byte:lang:{hashlib.sha256(user_prompt.encode()).hexdigest()[:16]}"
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
                model=None,
                temperature=0.3,
            )
            content = result.get("content", "") if isinstance(result, dict) else str(result)
        except Exception as exc:
            logger.warning("Captain Byte language LLM call failed: %s", exc)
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

    def _get_lang_hints(self, skill_id: str, level: int) -> Dict[int, str]:
        """Return language skill-specific progressive hints.

        Language hints are defined in the same skill_hints dict as CT hints
        within _get_ct_hints, keyed by language skill IDs (c.*, cpp.*, python.*, java.*).
        """
        # _get_ct_hints returns hints for a specific skill_id; we need all hints.
        # Rebuild the hints dict by extracting from _get_ct_hints source.
        # For now, use a direct lookup with base fallback.
        base_hints = {
            0: "Captain Byte: Take a step back. What is the problem asking you to compute?",
            1: "Captain Byte: Look at your variables — which one holds the result you need?",
            2: "Captain Byte: Trace through with a tiny input. Write down each value as it changes.",
            3: "Captain Byte: Consider what changes each iteration. What's your loop condition?",
            4: "Captain Byte: Set up your accumulator before the loop, update inside, return after.",
        }
        # The language hints are defined inline in _get_ct_hints. For language skills,
        # we need to access them. Since _get_ct_hints only returns hints for one skill_id,
        # we define language hints inline here for direct lookup.
        lang_hints_map = self._get_lang_hints_map()
        hints = lang_hints_map.get(skill_id, base_hints)
        return hints.get(level, hints[4])

    def _get_lang_hints_map(self) -> Dict[str, Dict[int, str]]:
        """Return the complete language hints dictionary."""
        return {
            "c.pointers": {
                0: "Captain Byte: What does p hold — an address or a value?",
                1: "Captain Byte: &x gives the address of x. *p follows that address to get the value.",
                2: "Captain Byte: p and *p are different. p is the address; *p is what lives there.",
                3: "Captain Byte: Draw two boxes: one for x (value), one for p (address of x).",
                4: "Captain Byte: Trace *p = 99: follow p's address, write 99 into that box.",
            },
            "c.array_bounds": {
                0: "Captain Byte: What is the first valid index of a C array?",
                1: "Captain Byte: int arr[5] has indices 0, 1, 2, 3, 4 — not 5.",
                2: "Captain Byte: Does your loop stop at i < 5 or i <= 5?",
                3: "Captain Byte: arr[5] is past the end — undefined behavior.",
                4: "Captain Byte: Count: 0, 1, 2, 3, 4 — five values, last index is 4.",
            },
            "c.memory_allocation": {
                0: "Captain Byte: Does malloc initialize the memory it allocates?",
                1: "Captain Byte: malloc gives you uninitialized memory — garbage values.",
                2: "Captain Byte: calloc zero-initializes; malloc does not.",
                3: "Captain Byte: After free(p), p still holds the old address — dangling pointer.",
                4: "Captain Byte: Always check if malloc returned NULL before using the pointer.",
            },
            "c.scope_lifetime": {
                0: "Captain Byte: Where is the variable declared — inside or outside this block?",
                1: "Captain Byte: C variables have block scope — they live between { and }.",
                2: "Captain Byte: When the block ends, the variable no longer exists.",
                3: "Captain Byte: Returning &x from a function gives a dangling pointer.",
                4: "Captain Byte: Draw stack frames — local variables die when the function returns.",
            },
            "c.undefined_behavior": {
                0: "Captain Byte: Is signed int overflow well-defined in C?",
                1: "Captain Byte: No — signed integer overflow is undefined behavior.",
                2: "Captain Byte: Reading uninitialized memory is also undefined behavior.",
                3: "Captain Byte: Undefined behavior means anything can happen — crash, wrong result, or 'works'.",
                4: "Captain Byte: Use unsigned for well-defined wraparound; avoid signed overflow.",
            },
            "c.pass_by_value": {
                0: "Captain Byte: Does C pass variables by value or by reference?",
                1: "Captain Byte: C passes a copy of the value. The function cannot change the caller's variable.",
                2: "Captain Byte: To modify the caller's variable, pass a pointer (&x) and dereference (*p).",
                3: "Captain Byte: void inc(int x) { x++; } — x is a copy, incrementing it does nothing to the caller.",
                4: "Captain Byte: void inc(int *p) { (*p)++; } — now you can change the caller's variable.",
            },
            "c.variables": {
                0: "Captain Byte: What comes first — the type or the variable name?",
                1: "Captain Byte: In C, the type comes first: int x; then the name.",
                2: "Captain Byte: int x = 10; declares x and gives it an initial value of 10.",
                3: "Captain Byte: Local variables are not initialized — they hold garbage until you assign.",
                4: "Captain Byte: Always initialize variables before reading them to avoid undefined behavior.",
            },
            "c.operators": {
                0: "Captain Byte: Is 7 / 2 equal to 3.5 or 3 in C?",
                1: "Captain Byte: When both operands are int, C does integer division — it truncates.",
                2: "Captain Byte: 7 / 2 = 3 in C (the remainder is discarded), not 3.5.",
                3: "Captain Byte: Use float or cast one operand to get decimal division.",
                4: "Captain Byte: (float)7 / 2 gives 3.5 because one operand becomes float.",
            },
            "c.conditionals": {
                0: "Captain Byte: What keyword starts an if statement in C?",
                1: "Captain Byte: if (condition) runs the block only when condition is true.",
                2: "Captain Byte: else runs when the if condition is false.",
                3: "Captain Byte: Only one branch executes — if or else, never both.",
                4: "Captain Byte: switch cases fall through unless you use break.",
            },
            "c.loops": {
                0: "Captain Byte: What are the three parts of a for loop?",
                1: "Captain Byte: for (init; condition; update) — init runs once, condition is checked each time, update runs after each iteration.",
                2: "Captain Byte: for (int i = 0; i < 5; i++) runs 5 times: i = 0, 1, 2, 3, 4.",
                3: "Captain Byte: Don't forget to update the loop variable — otherwise you get an infinite loop.",
                4: "Captain Byte: while loops check the condition before each iteration. Make sure it can become false.",
            },
            "c.functions": {
                0: "Captain Byte: Does C pass arguments by value or by reference?",
                1: "Captain Byte: C passes by value — the function gets a copy of the argument.",
                2: "Captain Byte: Changes to the parameter don't affect the caller's variable.",
                3: "Captain Byte: A return value must be captured (result = f(x)) — calling alone discards it.",
                4: "Captain Byte: To modify the caller's variable, pass a pointer and dereference it.",
            },
            "c.arrays_c": {
                0: "Captain Byte: What is the first valid index of a C array?",
                1: "Captain Byte: int arr[5] has indices 0, 1, 2, 3, 4 — not 5.",
                2: "Captain Byte: Does your loop stop at i < 5 or i <= 5?",
                3: "Captain Byte: arr[5] is past the end — undefined behavior.",
                4: "Captain Byte: Count: 0, 1, 2, 3, 4 — five values, last index is 4.",
            },
            "c.strings_c": {
                0: "Captain Byte: What ends a C string?",
                1: "Captain Byte: C strings end with a null terminator \\0.",
                2: "Captain Byte: strlen counts characters before \\0; sizeof includes the whole array.",
                3: "Captain Byte: char str[6] = \"hello\" — strlen is 5, sizeof is 6.",
                4: "Captain Byte: Always leave room for the \\0 terminator in char arrays.",
            },
            "c.memory_addresses": {
                0: "Captain Byte: What does &x give you?",
                1: "Captain Byte: &x is the address-of operator — it gives where x lives in memory.",
                2: "Captain Byte: p = &x makes p hold x's address. *p follows that address to get x's value.",
                3: "Captain Byte: p is the address; *p is the value at that address. p ≠ *p.",
                4: "Captain Byte: Dereferencing a NULL pointer crashes — always check before using *p.",
            },
            "c.dynamic_memory": {
                0: "Captain Byte: Does malloc initialize the memory it allocates?",
                1: "Captain Byte: malloc gives you uninitialized memory — garbage values.",
                2: "Captain Byte: calloc zero-initializes; malloc does not.",
                3: "Captain Byte: After free(p), p still holds the old address — dangling pointer.",
                4: "Captain Byte: Always check if malloc returned NULL before using the pointer.",
            },
            "c.structs": {
                0: "Captain Byte: How do you access a struct member?",
                1: "Captain Byte: Use dot (.) for struct variables: p.x. Use arrow (->) for struct pointers: p->x.",
                2: "Captain Byte: struct Point p = {3, 4}; p.x is 3, p.y is 4.",
                3: "Captain Byte: Struct assignment copies by value — p2 = p1 makes an independent copy.",
                4: "Captain Byte: Changing p2.x doesn't change p1.x because structs are copied, not linked.",
            },
            "c.file_io_c": {
                0: "Captain Byte: What function opens a file in C?",
                1: "Captain Byte: fopen(filename, mode) opens a file and returns a FILE* pointer.",
                2: "Captain Byte: Mode \"w\" writes and truncates; mode \"a\" appends; mode \"r\" reads.",
                3: "Captain Byte: Always check if fopen returned NULL before using the file pointer.",
                4: "Captain Byte: Call fclose() when done to flush buffers and release the file handle.",
            },
            "c.preprocessor": {
                0: "Captain Byte: When does #define substitution happen?",
                1: "Captain Byte: #define MAX 100 replaces MAX with 100 before the compiler runs.",
                2: "Captain Byte: The preprocessor runs first — it's text substitution, not variable declaration.",
                3: "Captain Byte: #define MAX 100; MAX = 200; becomes 100 = 200 — a compile error.",
                4: "Captain Byte: Use const int max = 100 for a real variable, #define for compile-time constants.",
            },
            "c.bitwise_operations_c": {
                0: "Captain Byte: What is the difference between & and &&?",
                1: "Captain Byte: & is bitwise AND (works on individual bits). && is logical AND (works on true/false).",
                2: "Captain Byte: & never short-circuits. && short-circuits — if the left side is false, the right side is skipped.",
                3: "Captain Byte: 5 & 3 = 1 (101 & 011 = 001). 5 && 3 = true (both non-zero).",
                4: "Captain Byte: Use && for conditions, & for bit manipulation.",
            },
            "c.type_casting_c": {
                0: "Captain Byte: What is (int)(7.9) in C?",
                1: "Captain Byte: Casting float to int truncates toward zero — 7.9 becomes 7, not 8.",
                2: "Captain Byte: (int)(-2.9) = -2, not -3. Truncation discards the fractional part.",
                3: "Captain Byte: To force float division, cast one operand: (float)a / b.",
                4: "Captain Byte: Use round() from math.h if you need rounding, not casting.",
            },
            "c.string_termination": {
                0: "Captain Byte: What ends a C string?",
                1: "Captain Byte: C strings end with a null terminator \\0.",
                2: "Captain Byte: strlen counts characters before \\0; sizeof includes the whole array.",
                3: "Captain Byte: char str[6] = \"hello\" — strlen is 5, sizeof is 6.",
                4: "Captain Byte: Always leave room for the \\0 terminator in char arrays.",
            },
            "cpp.references": {
                0: "Captain Byte: What is a C++ reference — an alias or a copy?",
                1: "Captain Byte: int &r = x makes r another name for x, not a copy.",
                2: "Captain Byte: References cannot be null and cannot be reseated to another variable.",
                3: "Captain Byte: Unlike pointers, references don't need dereferencing with *.",
                4: "Captain Byte: r = 10 changes x directly because r is x.",
            },
            "cpp.object_slicing": {
                0: "Captain Byte: What happens when you assign a Derived object to a Base variable by value?",
                1: "Captain Byte: Only the Base portion is copied — Derived-specific data is sliced off.",
                2: "Captain Byte: Base b = derived_obj; loses Derived members.",
                3: "Captain Byte: Use Base* or Base& to avoid slicing and preserve polymorphism.",
                4: "Captain Byte: Draw the Derived object — show which parts fit into a Base box.",
            },
            "cpp.virtual_dispatch": {
                0: "Captain Byte: Is the function marked virtual?",
                1: "Captain Byte: Virtual functions use the vtable — resolved at runtime based on actual object type.",
                2: "Captain Byte: Non-virtual functions use static binding — based on pointer type, not object type.",
                3: "Captain Byte: Base* b = new Derived(); b->virt() calls Derived::virt() if virtual.",
                4: "Captain Byte: Without virtual, b->virt() calls Base::virt() even if b points to Derived.",
            },
            "cpp.constructors_destructors": {
                0: "Captain Byte: What is construction order — base first or derived first?",
                1: "Captain Byte: Construction: base first, then derived. Destruction: exact reverse.",
                2: "Captain Byte: Derived d; constructs Base(), then Derived(). Destroys ~Derived(), then ~Base().",
                3: "Captain Byte: Constructors cannot be virtual. Destructors should be virtual for polymorphism.",
                4: "Captain Byte: Draw the timeline: Base() → Derived() → ~Derived() → ~Base().",
            },
            "cpp.ownership_raii": {
                0: "Captain Byte: Who owns the memory — the pointer or the object?",
                1: "Captain Byte: RAII ties resource lifetime to object lifetime. smart_ptr cleans up automatically.",
                2: "Captain Byte: new without delete is a memory leak. unique_ptr handles it for you.",
                3: "Captain Byte: delete frees memory but doesn't set the pointer to nullptr.",
                4: "Captain Byte: Prefer unique_ptr for sole ownership, shared_ptr for shared ownership.",
            },
            "cpp.iterator_invalidation": {
                0: "Captain Byte: Does push_back invalidate vector iterators?",
                1: "Captain Byte: Yes — push_back may reallocate, making old iterators dangling.",
                2: "Captain Byte: After erase(), the erased iterator is invalid. Use the return value of erase().",
                3: "Captain Byte: list iterators are more stable than vector iterators for insert/erase.",
                4: "Captain Byte: Always obtain fresh iterators after modifying a container.",
            },
            "cpp.templates": {
                0: "Captain Byte: Are templates runtime or compile-time?",
                1: "Captain Byte: Templates are compile-time code generation — no runtime type information.",
                2: "Captain Byte: add<int> and add<double> generate separate function code at compile time.",
                3: "Captain Byte: Template errors appear at compile time, not runtime.",
                4: "Captain Byte: Think of templates as a code generator, not runtime polymorphism.",
            },
            "cpp.stl_behavior": {
                0: "Captain Byte: What is the complexity of vector::insert at the front?",
                1: "Captain Byte: O(n) — all elements must shift. Use list or deque for O(1) front insertion.",
                2: "Captain Byte: map is ordered (red-black tree). unordered_map is hash-based.",
                3: "Captain Byte: Choose container by your access pattern: index → vector, key → map.",
                4: "Captain Byte: Check cppreference for complexity guarantees of each operation.",
            },
            "python.mutable_immutable": {
                0: "Captain Byte: Does b = a create a new list or another name for the same list?",
                1: "Captain Byte: Python variables are names bound to objects, not boxes holding values.",
                2: "Captain Byte: a and b refer to the same list object. Mutating through b affects a too.",
                3: "Captain Byte: Use b = a.copy() or b = list(a) for an independent copy.",
                4: "Captain Byte: Draw one list object with two names pointing to it.",
            },
            "python.identity_vs_equality": {
                0: "Captain Byte: Does == check values or object identity?",
                1: "Captain Byte: == checks value equality. is checks object identity (same memory address).",
                2: "Captain Byte: [1, 2] == [1, 2] is True. [1, 2] is [1, 2] is False (different objects).",
                3: "Captain Byte: Use == for values, is for identity (e.g., x is None).",
                4: "Captain Byte: Draw two separate list objects — same contents, different addresses.",
            },
            "python.mutable_default_args": {
                0: "Captain Byte: When is a default argument evaluated — at definition or call time?",
                1: "Captain Byte: Default arguments are evaluated once at function definition time.",
                2: "Captain Byte: Mutable defaults (lists, dicts) are shared across all calls.",
                3: "Captain Byte: Use None as default: def f(x, lst=None): if lst is None: lst = []",
                4: "Captain Byte: Draw the function definition — the default list is created once, then reused.",
            },
            "python.scope_closure": {
                0: "Captain Byte: Can an inner function modify an outer variable without nonlocal?",
                1: "Captain Byte: No — assignment inside inner creates a new local variable, not modifying outer.",
                2: "Captain Byte: Use nonlocal x to modify the enclosing scope variable.",
                3: "Captain Byte: x = 2 inside inner() creates inner's own x, shadowing outer's x.",
                4: "Captain Byte: Draw scope chain — outer x and inner x are different variables.",
            },
            "python.shallow_vs_deep_copy": {
                0: "Captain Byte: Does .copy() copy nested objects too?",
                1: "Captain Byte: No — shallow copy copies the container but shares nested mutable objects.",
                2: "Captain Byte: b = a.copy() creates new outer list but the inner lists are still shared references.",
                3: "Captain Byte: Use copy.deepcopy() for full independence of nested structures.",
                4: "Captain Byte: Draw nested object model: outer list with references to two inner lists.",
            },
            "python.iterator_exhaustion": {
                0: "Captain Byte: Can you iterate over a generator twice?",
                1: "Captain Byte: No — generators are single-pass iterators. Once exhausted, they're done.",
                2: "Captain Byte: list(g) consumes all values. Second list(g) yields nothing.",
                3: "Captain Byte: Create a new generator if you need to iterate again.",
                4: "Captain Byte: Show the generator state: created → consuming → exhausted (StopIteration).",
            },
            "python.generators": {
                0: "Captain Byte: Does a generator function run when you call it?",
                1: "Captain Byte: No — calling gen() returns a generator object. Body runs on first next().",
                2: "Captain Byte: yield suspends execution and returns a value. Resumes from that point next time.",
                3: "Captain Byte: Generators are lazy — values produced one at a time, not all at once.",
                4: "Captain Byte: Trace: gen() → next() (prints, yields) → next() (resumes, prints, yields).",
            },
            "python.exception_handling": {
                0: "Captain Byte: Does except: catch all exceptions?",
                1: "Captain Byte: Yes — bare except: catches everything including KeyboardInterrupt.",
                2: "Captain Byte: Use except Exception: for most errors, letting SystemExit/KeyboardInterrupt propagate.",
                3: "Captain Byte: Check the exception hierarchy: BaseException → Exception → specific errors.",
                4: "Captain Byte: Catch specific exceptions, not everything.",
            },
            "java.primitive_vs_reference": {
                0: "Captain Byte: Is Java pass-by-value or pass-by-reference?",
                1: "Captain Byte: Java is pass-by-value. For objects, the value is the reference (address).",
                2: "Captain Byte: The method gets a copy of the reference — reassigning it doesn't affect caller.",
                3: "Captain Byte: Modifying the object through the reference works; reassigning the parameter doesn't.",
                4: "Captain Byte: Draw: caller variable → object. Method gets copy of the arrow.",
            },
            "java.string_equality": {
                0: "Captain Byte: Does == compare string content in Java?",
                1: "Captain Byte: No — == compares object references (memory addresses) for objects.",
                2: "Captain Byte: Use .equals() to compare string content.",
                3: "Captain Byte: String literals may be interned, but new String() always creates new objects.",
                4: "Captain Byte: Draw two String objects with same content at different addresses.",
            },
            "java.pass_by_value": {
                0: "Captain Byte: Can a Java method change which object the caller's variable refers to?",
                1: "Captain Byte: No — the method gets a copy of the reference. Reassigning the parameter is local.",
                2: "Captain Byte: Modifying the object through the reference works (sb.append()).",
                3: "Captain Byte: Reassigning the parameter (sb = new ...) only affects the local copy.",
                4: "Captain Byte: Draw caller reference → object, method parameter → copy of same arrow.",
            },
            "java.overloading_vs_overriding": {
                0: "Captain Byte: Does overloading require inheritance?",
                1: "Captain Byte: No — overloading is same class, same name, different parameters.",
                2: "Captain Byte: Overriding requires inheritance — subclass redefines parent method.",
                3: "Captain Byte: Overloading is compile-time. Overriding is runtime polymorphism.",
                4: "Captain Byte: Show side-by-side: same class (overloading) vs parent+child (overriding).",
            },
            "java.static_vs_instance": {
                0: "Captain Byte: Can a static method access instance variables directly?",
                1: "Captain Byte: No — static methods belong to the class, not any instance. No 'this'.",
                2: "Captain Byte: Static members are shared across all instances.",
                3: "Captain Byte: Instance variables need an object — static context has no object.",
                4: "Captain Byte: Draw: class has one static member, each object has its own instance members.",
            },
            "java.interfaces_inheritance": {
                0: "Captain Byte: Can a Java class extend two classes?",
                1: "Captain Byte: No — single inheritance of classes, multiple inheritance of type via interfaces.",
                2: "Captain Byte: class C extends A implements B1, B2 is valid. class C extends A, B is not.",
                3: "Captain Byte: Interfaces define contracts (method signatures), not implementation (pre-Java 8).",
                4: "Captain Byte: Draw: one arrow up (extends), multiple arrows to interfaces (implements).",
            },
            "java.collections_generics": {
                0: "Captain Byte: Are Java generics checked at runtime or compile time?",
                1: "Captain Byte: Compile time only. Generics use type erasure — removed at runtime.",
                2: "Captain Byte: ArrayList<String> and ArrayList<Integer> have the same runtime class.",
                3: "Captain Byte: Generics provide compile-time type safety, not runtime checks.",
                4: "Captain Byte: Show: compiler inserts casts at runtime for generic type safety.",
            },
            "java.exception_handling": {
                0: "Captain Byte: Must all exceptions be caught or declared?",
                1: "Captain Byte: No — only checked exceptions (IOException, etc.) must be caught or declared.",
                2: "Captain Byte: Unchecked exceptions (RuntimeException) don't require declaration.",
                3: "Captain Byte: Checked = Exception subclass but not RuntimeException. Unchecked = RuntimeException subclass.",
                4: "Captain Byte: Draw hierarchy: Throwable → Exception → (RuntimeException, IOException).",
            },
        }

    def _build_lang_debug_message(
        self,
        error: str,
        code: str,
        codes: List[str],
    ) -> str:
        """Build a deterministic language debugging message."""
        if not error:
            return "Captain Byte: Your code ran but the result wasn't what you expected. Trace through it with a small input."

        parts = ["Captain Byte: I see an issue in your code."]
        if "null_pointer_dereference" in codes:
            parts.append("You're dereferencing a null or uninitialized pointer. Check for null before accessing.")
        elif "index_out_of_bounds" in codes:
            parts.append("You're accessing an index beyond the collection's bounds. Check loop conditions.")
        elif "syntax_error" in codes:
            parts.append("Check for missing semicolons, parentheses, or braces.")
        else:
            parts.append("Read the error message — it points to the line where things went wrong.")

        parts.append("Try adding print statements to inspect variable values at each step.")
        return " ".join(parts)

    def _lang_deterministic_explanation(self, message: str, skill_id: str) -> Optional[str]:
        """Provide deterministic language explanations for common student questions."""
        msg = message.lower()

        # ════════════════════════════════════════════════════════════════════════
        # C LANGUAGE EXPLANATIONS
        # ═════════════════════════════════════════════════════════════════════════

        if "pointer" in msg or "address" in msg:
            if skill_id == "c.pointers":
                return ("Captain Byte: A pointer holds a memory address, not the value itself. "
                        "&x gives x's address. *p follows that address to get the value stored there. "
                        "p ≠ *p — p is the address, *p is the value at that address.")

        if "null terminator" in msg or "\\0" in msg or ("null" in msg and "string" in msg):
            if skill_id == "c.string_termination":
                return ("Captain Byte: C strings end with a null terminator \\0. "
                        "strlen counts characters before \\0. sizeof includes the entire array including \\0.")

        if "malloc" in msg or "free" in msg or "allocate" in msg:
            if skill_id == "c.memory_allocation":
                return ("Captain Byte: malloc allocates uninitialized memory (garbage values). "
                        "free deallocates memory but doesn't change the pointer. "
                        "Accessing freed memory is undefined behavior (use-after-free).")

        if "dangling" in msg or ("local variable" in msg and "return" in msg):
            if skill_id == "c.scope_lifetime":
                return ("Captain Byte: Local variables exist only in their function's stack frame. "
                        "Returning &x gives a dangling pointer — x's memory is destroyed when the function returns.")

        if "undefined behavior" in msg or "overflow" in msg:
            if skill_id == "c.undefined_behavior":
                return ("Captain Byte: Signed integer overflow is undefined behavior in C. "
                        "Reading uninitialized memory or accessing freed memory is also undefined. "
                        "The result is unpredictable — it may crash or give wrong answers.")

        if "pass by value" in msg or "pass-by-value" in msg:
            if skill_id == "c.pass_by_value":
                return ("Captain Byte: C passes arguments by value — the function gets a copy. "
                        "Changes to the parameter don't affect the caller's variable. "
                        "Use pointers (*p, &x) to modify the caller's variable.")

        # ════════════════════════════════════════════════════════════════════════
        # C++ LANGUAGE EXPLANATIONS
        # ═════════════════════════════════════════════════════════════════════════

        if "reference" in msg and "alias" in msg:
            if skill_id == "cpp.references":
                return ("Captain Byte: A C++ reference is an alias — another name for an existing variable. "
                        "int &r = x makes r refer to x. Changes through r affect x directly. "
                        "References cannot be null and cannot be reseated.")

        if "slicing" in msg:
            if skill_id == "cpp.object_slicing":
                return ("Captain Byte: Object slicing copies only the Base portion when assigning "
                        "a Derived object to a Base by value. Derived-specific data is lost. "
                        "Use Base* or Base& to avoid slicing.")

        if "virtual" in msg and "dispatch" in msg:
            if skill_id == "cpp.virtual_dispatch":
                return ("Captain Byte: Only virtual functions use dynamic dispatch (vtable). "
                        "Non-virtual functions use static binding based on the pointer type. "
                        "Base* b = new Derived(); b->virt() calls Derived::virt() if virtual.")

        if "constructor" in msg or "destructor" in msg:
            if skill_id == "cpp.constructors_destructors":
                return ("Captain Byte: Construction: base first, then derived. "
                        "Destruction: exact reverse — derived first, then base. "
                        "Constructors cannot be virtual; destructors should be virtual for polymorphism.")

        if "raii" in msg or "smart pointer" in msg or "unique_ptr" in msg:
            if skill_id == "cpp.ownership_raii":
                return ("Captain Byte: RAII ties resource lifetime to object lifetime. "
                        "delete frees memory but doesn't null the pointer. "
                        "unique_ptr owns exclusively; shared_ptr shares ownership via reference counting.")

        if "iterator" in msg and "invalidat" in msg:
            if skill_id == "cpp.iterator_invalidation":
                return ("Captain Byte: Container modifications like push_back may reallocate, "
                        "invalidating all existing iterators. Always obtain fresh iterators after modifying containers.")

        if "template" in msg:
            if skill_id == "cpp.templates":
                return ("Captain Byte: Templates are compile-time code generation. "
                        "The compiler generates concrete code for each unique type used. "
                        "No runtime type information is involved.")

        if "stl" in msg or "vector" in msg or "map" in msg:
            if skill_id == "cpp.stl_behavior":
                return ("Captain Byte: vector::insert at front is O(n) — elements shift. "
                        "map is ordered (red-black tree). unordered_map is hash-based. "
                        "Choose container by your access pattern.")

        # ════════════════════════════════════════════════════════════════════════
        # PYTHON LANGUAGE EXPLANATIONS
        # ═════════════════════════════════════════════════════════════════════════

        if "alias" in msg or "same object" in msg:
            if skill_id == "python.mutable_immutable":
                return ("Captain Byte: Python variables are names bound to objects, not boxes holding values. "
                        "b = a makes b another name for the same object. No copy is made. "
                        "Mutating through one name affects all names bound to that object.")

        if "==" in msg and "is" in msg:
            if skill_id == "python.identity_vs_equality":
                return ("Captain Byte: == checks value equality (contents are the same). "
                        "is checks identity (same object in memory). "
                        "Two different lists with same contents are == but not is.")

        if "default argument" in msg or "mutable default" in msg:
            if skill_id == "python.mutable_default_args":
                return ("Captain Byte: Default arguments are evaluated once at function definition time, "
                        "not per call. Mutable defaults (lists, dicts) are shared across all calls. "
                        "Use None as default: def f(x, lst=None): if lst is None: lst = []")

        if "nonlocal" in msg or "enclosing scope" in msg:
            if skill_id == "python.scope_closure":
                return ("Captain Byte: Assignment inside a nested function creates a local variable "
                        "unless declared nonlocal. To modify an enclosing scope variable, use nonlocal x.")

        if "shallow" in msg or "deep copy" in msg:
            if skill_id == "python.shallow_vs_deep_copy":
                return ("Captain Byte: Shallow copy copies the container but shares nested mutable objects. "
                        "Use copy.deepcopy() for full independence of nested structures.")

        if "exhaust" in msg or "single.pass" in msg:
            if skill_id == "python.iterator_exhaustion":
                return ("Captain Byte: Python iterators are single-pass. Once exhausted, they produce no more values. "
                        "Create a new iterator if you need to iterate again.")

        if "generator" in msg and ("lazy" in msg or "yield" in msg):
            if skill_id == "python.generators":
                return ("Captain Byte: Generator functions are lazy — the body doesn't run until iteration starts. "
                        "Each yield suspends execution and returns a value, resuming from that point on next call.")

        if "bare except" in msg or "except:" in msg:
            if skill_id == "python.exception_handling":
                return ("Captain Byte: bare except: catches all exceptions including KeyboardInterrupt. "
                        "Use except Exception: for most errors, letting SystemExit/KeyboardInterrupt propagate.")

        # ════════════════════════════════════════════════════════════════════════
        # JAVA LANGUAGE EXPLANATIONS
        # ═════════════════════════════════════════════════════════════════════════

        if "pass by value" in msg and "java" in msg:
            if skill_id == "java.pass_by_value":
                return ("Captain Byte: Java is pass-by-value. For objects, the value is the reference (address). "
                        "The method gets a copy of the reference — reassigning the parameter doesn't affect the caller. "
                        "Modifying the object through the reference works.")

        if "==" in msg and ".equals" in msg:
            if skill_id == "java.string_equality":
                return ("Captain Byte: == compares object references (memory addresses) for objects. "
                        "Use .equals() to compare string content. "
                        "String literals may be interned, but new String() always creates new objects.")

        if "static" in msg and "instance" in msg:
            if skill_id == "java.static_vs_instance":
                return ("Captain Byte: Static members belong to the class itself, shared across all instances. "
                        "Instance members belong to each object. Static methods cannot access instance variables directly.")

        if "interface" in msg and "extends" in msg:
            if skill_id == "java.interfaces_inheritance":
                return ("Captain Byte: Java classes can extend only one class but implement multiple interfaces. "
                        "class C extends A implements B1, B2 is valid. class C extends A, B is not.")

        if "generic" in msg or "type erasure" in msg:
            if skill_id == "java.collections_generics":
                return ("Captain Byte: Java generics use type erasure — generic type information is removed at runtime. "
                        "All collections are effectively raw at runtime. Generics provide compile-time checks only.")

        if "checked exception" in msg or "throws" in msg:
            if skill_id == "java.exception_handling":
                return ("Captain Byte: Checked exceptions (IOException) must be caught or declared. "
                        "Unchecked exceptions (RuntimeException subclasses) don't require declaration.")

        return None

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
