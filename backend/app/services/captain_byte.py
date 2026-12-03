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

        # ── Computational Thinking specific paths ─────────────────────────
        if is_ct and context.error_message and context.activity_type in ("practice", "learn", "repair"):
            return await self._ct_debugging_guidance(context, restricted)

        if is_ct and context.output is not None and context.expected_output is not None:
            return await self._ct_output_interpretation(context, restricted)

        if is_ct and context.hints_used > 0 and context.activity_type in ("practice", "guided_practice", "repair"):
            return await self._ct_progressive_hint(context, restricted)

        if is_ct and student_message:
            return await self._ct_contextual_explanation(context, student_message, restricted)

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

        return None

    def _build_ct_debug_message(
        self,
        error: str,
        code: str,
        codes: List[str],
    ) -> str:
        """Build a deterministic CT debugging message."""
        if not error:
            return "Captain Byte: Your code ran but the result wasn't what you expected. Trace through it with a small input."

        parts = ["Captain Byte: I see an issue in your CT solution."]
        if "assignment_confusion" in codes:
            parts.append("Check whether you're using = (assignment) when you meant == (comparison).")
        elif "index_out_of_bounds" in codes:
            parts.append("You're accessing an index beyond the collection's bounds. Check your loop conditions.")
        elif "syntax_error" in codes:
            parts.append("Check for missing colons, parentheses, or indentation.")
        else:
            parts.append("Read the error message — it points to the line where things went wrong.")

        parts.append("Trace through with a tiny input, writing down each variable's value.")
        return " ".join(parts)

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
