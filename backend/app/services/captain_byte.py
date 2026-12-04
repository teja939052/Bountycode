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

        # ── Percentage / simulation context ──────────────────────────────
        if context.simulation_state and student_message:
            return await self._percentage_contextual_explanation(context, student_message, restricted)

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

    async def _percentage_contextual_explanation(
        self,
        context: ActivityContext,
        student_message: str,
        restricted: bool,
    ) -> CaptainByteResponse:
        """Contextual explanation for percentage transformation activities.

        Uses deterministic bounded tutoring for known question patterns
        (why, base, formula, hint, stuck) and falls back to the AI provider
        for genuinely open-ended questions. Never exposes private answer keys
        or performs model-generated grading.
        """
        from app.services.percentage_engine import scenario, trace, diagnose, hint, predictions
        from app.services.ai_core import chat_completion, parse_json

        sim = context.simulation_state or {}
        scenario_data = sim.get("scenario") or {"base": "1000", "rates": ["20", "-20"]}
        try:
            s = scenario(scenario_data.get("base", 1000), scenario_data.get("rates", ["20", "-20"])[0], scenario_data.get("rates", ["20", "-20"])[1])
        except Exception:
            s = scenario(1000, 20, 20)

        q = student_message.lower().strip()
        t = trace(s)

        # ── Deterministic bounded tutoring for known patterns ──
        if any(w in q for w in ("why", "base")):
            if restricted:
                message = "The first operation changes the original amount into a new amount. The second operation uses that new amount as its base."
            else:
                message = f"The first operation changes ₹{t[0]} into ₹{t[1]}. The second operation uses ₹{t[1]} — not ₹{t[0]} — as its base."
            return CaptainByteResponse(
                message=message,
                mood="encouraging",
                hint_level=1,
                assistance_restricted=restricted,
                diagnosis_codes=[],
                suggested_next_step="Trace the amount after each operation.",
                context_refs=[f"amount-{i}" for i in range(len(t))],
                parameter_version=self._version,
            )
        if any(w in q for w in ("formula", "shortcut", "multiplier")):
            message = "Multiply the current amount by (1 + signed rate / 100) for each change. Negative rates represent decreases."
            return CaptainByteResponse(
                message=message,
                mood="encouraging",
                hint_level=2,
                assistance_restricted=restricted,
                diagnosis_codes=[],
                suggested_next_step="Apply the multiplier to the current amount.",
                context_refs=["multiplier"],
                parameter_version=self._version,
            )
        if any(w in q for w in ("hint", "stuck", "help")):
            level = min(3, (context.hints_used or 0) + 1)
            message = hint(s, level, context.simulation_state.get("answer") if context.simulation_state else None)
            return CaptainByteResponse(
                message=message,
                mood="encouraging",
                hint_level=level,
                assistance_restricted=restricted,
                diagnosis_codes=[],
                suggested_next_step="Apply the hint and recompute.",
                context_refs=[f"amount-{i}" for i in range(len(t))],
                parameter_version=self._version,
            )

        # ── Open-ended question → AI provider with structured response ──
        if restricted:
            message = ("Captain Byte: I can see you're working on a percentage problem. "
                       "Because this is an independent assessment, I can't give you the answer. "
                       "Try tracing each operation step by step.")
            return CaptainByteResponse(
                message=message,
                mood="encouraging",
                assistance_restricted=restricted,
                suggested_next_step="Work through each change one at a time.",
                context_refs=[],
                parameter_version=self._version,
            )

        # Build a safe, public-only prompt for the AI provider
        public_trace = {
            "amounts": [str(v) for v in t],
            "rates": scenario_data.get("rates", []),
            "step": sim.get("step", 0),
        }
        system_prompt = (
            "You are Captain Byte, a contextual teaching assistant for a percentage "
            "transformation learning activity. You receive ONLY public trace data "
            "(amounts after each operation, rates, current step). You do NOT have "
            "access to private answer keys, hidden test cases, or the student's "
            "submitted answer unless explicitly provided. Respond with a JSON object "
            "with keys: explanation (string), referenced_node_ids (array of strings "
            "like 'amount-0'), visual_focus (optional string). Keep explanations "
            "concise and educational. Never reveal the correct answer unless the "
            "student has already submitted it and been told it is correct."
        )
        user_prompt = (
            f"Student asks: {student_message}\n"
            f"Public trace: {json.dumps(public_trace)}\n"
            f"Answer submitted: {sim.get('answer', 'none yet')}"
        )

        try:
            raw = await chat_completion(
                task="captain_byte_percentage",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.3,
                max_tokens=300,
                user_id=context.skill_id or "anonymous",
            )
            data = parse_json(raw) or {}
            explanation = data.get("explanation", "I'm not sure how to help with that yet.")
            node_ids = data.get("referenced_node_ids", [])
            visual_focus = data.get("visual_focus")
            # Validate node IDs against known nodes
            known_nodes = {n["id"] for n in sim.get("scene", {}).get("nodes", [])}
            safe_node_ids = [nid for nid in node_ids if nid in known_nodes]
            return CaptainByteResponse(
                message=explanation,
                mood="encouraging",
                hint_level=min(3, (context.hints_used or 0) + 1),
                assistance_restricted=restricted,
                diagnosis_codes=[],
                suggested_next_step="Apply the explanation and retry.",
                context_refs=safe_node_ids,
                parameter_version=self._version,
            )
        except Exception:
            # Transparent fallback when provider fails
            message = ("Captain Byte: I'm having trouble reaching my reasoning "
                       "backend right now. Try tracing each operation: "
                       f"₹{t[0]} → after first change → ₹{t[1]} → after second change → final.")
            return CaptainByteResponse(
                message=message,
                mood="encouraging",
                hint_level=1,
                assistance_restricted=restricted,
                diagnosis_codes=[],
                suggested_next_step="Trace each operation step by step.",
                context_refs=[f"amount-{i}" for i in range(len(t))],
                parameter_version=self._version,
            )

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

            # ═════════════════════════════════════════════════════════════════════
            # C++ REMAINING SKILLS
            # ═════════════════════════════════════════════════════════════════════
            "cpp.classes_objects": {
                0: "Captain Byte: What defines a class in C++?",
                1: "Captain Byte: The class keyword creates a user-defined type with data and functions.",
                2: "Captain Byte: class members are private by default — use public: to expose them.",
                3: "Captain Byte: struct defaults to public access; class defaults to private.",
                4: "Captain Byte: An object is an instance of a class — MyClass obj; creates one.",
            },
            "cpp.inheritance": {
                0: "Captain Byte: What does inheritance let a derived class do?",
                1: "Captain Byte: A derived class inherits public and protected members of its base.",
                2: "Captain Byte: class Derived : public Base means Derived is a kind of Base.",
                3: "Captain Byte: Private base members are not accessible from derived code.",
                4: "Captain Byte: Use override to mark a function that replaces a base virtual function.",
            },
            "cpp.encapsulation": {
                0: "Captain Byte: What is encapsulation in C++?",
                1: "Captain Byte: Encapsulation hides data inside a class and exposes it through methods.",
                2: "Captain Byte: Make data members private and provide public getters/setters.",
                3: "Captain Byte: This controls how external code can read or modify the data.",
                4: "Captain Byte: Encapsulation prevents invalid states by validating changes in setters.",
            },
            "cpp.operator_overloading": {
                0: "Captain Byte: Can you redefine what + means for your class?",
                1: "Captain Byte: Yes — operator overloading lets you define operators for class types.",
                2: "Captain Byte: operator+ is a function: MyClass operator+(const MyClass& other).",
                3: "Captain Byte: The left operand becomes this, the right becomes the parameter.",
                4: "Captain Byte: Only existing operators can be overloaded — you cannot invent new ones.",
            },
            "cpp.stl_algorithms": {
                0: "Captain Byte: What does std::sort do?",
                1: "Captain Byte: std::sort sorts a range using introsort (hybrid quicksort/heapsort/insertion).",
                2: "Captain Byte: std::find searches a range for a value and returns an iterator.",
                3: "Captain Byte: Algorithms work on iterators, not containers directly.",
                4: "Captain Byte: Include <algorithm> to use std::sort, std::find, std::copy, etc.",
            },
            "cpp.move_semantics": {
                0: "Captain Byte: What is move semantics in C++?",
                1: "Captain Byte: Moving transfers resources from a temporary object instead of copying.",
                2: "Captain Byte: std::move casts an object to an rvalue reference to enable moving.",
                3: "Captain Byte: After a move, the source object is in a valid but unspecified state.",
                4: "Captain Byte: Move constructors and move assignment operators implement move semantics.",
            },
            "cpp.namespaces": {
                0: "Captain Byte: What is a namespace in C++?",
                1: "Captain Byte: A namespace groups identifiers to prevent name collisions.",
                2: "Captain Byte: using namespace std; brings all std names into the current scope.",
                3: "Captain Byte: Prefer std:: prefix over using namespace in header files.",
                4: "Captain Byte: Nested namespaces: namespace A::B { } creates A inside B.",
            },
            "cpp.exception_handling_cpp": {
                0: "Captain Byte: How does C++ handle errors with exceptions?",
                1: "Captain Byte: throw raises an exception; catch handles it in a try block.",
                2: "Captain Byte: catch(...) catches any exception type as a last resort.",
                3: "Captain Byte: Uncaught exceptions call std::terminate and abort the program.",
                4: "Captain Byte: noexcept promises a function won't throw — violations call std::terminate.",
            },

            # ═════════════════════════════════════════════════════════════════════
            # PYTHON REMAINING SKILLS
            # ═════════════════════════════════════════════════════════════════════
            "python.variables": {
                0: "Captain Byte: What is a Python variable?",
                1: "Captain Byte: A Python variable is a name bound to an object, not a box holding a value.",
                2: "Captain Byte: x = 5 binds the name x to the integer object 5.",
                3: "Captain Byte: Reassigning x changes which object x refers to, not the object itself.",
                4: "Captain Byte: Multiple names can refer to the same object — that's aliasing.",
            },
            "python.object_references": {
                0: "Captain Byte: Do Python variables hold objects or references?",
                1: "Captain Byte: Variables are names that refer to objects — no copy is made on assignment.",
                2: "Captain Byte: a = [1]; b = a makes b another name for the same list object.",
                3: "Captain Byte: Mutating through one name affects all names bound to that object.",
                4: "Captain Byte: Use b = a.copy() for an independent copy of a list.",
            },
            "python.decorators": {
                0: "Captain Byte: What does @decorator do?",
                1: "Captain Byte: @decorator above a function means func = decorator(func).",
                2: "Captain Byte: A decorator takes a function and returns a new function.",
                3: "Captain Byte: Decorators run at definition time, not call time.",
                4: "Captain Byte: Common uses: @property, @staticmethod, @classmethod, logging, caching.",
            },
            "python.context_managers": {
                0: "Captain Byte: What does with open(...) do?",
                1: "Captain Byte: with ensures cleanup happens when the block exits, even on error.",
                2: "Captain Byte: Files opened with with are closed automatically at block exit.",
                3: "Captain Byte: Any object with __enter__ and __exit__ works with with.",
                4: "Captain Byte: Use with for files, locks, database connections — any resource needing cleanup.",
            },
            "python.list_comprehensions": {
                0: "Captain Byte: What is a list comprehension?",
                1: "Captain Byte: [x*2 for x in items] creates a new list by applying x*2 to each item.",
                2: "Captain Byte: Add conditions: [x for x in items if x > 0] filters items.",
                3: "Captain Byte: List comprehensions are often faster than equivalent for loops.",
                4: "Captain Byte: Can be nested: [(x, y) for x in a for y in b] creates all pairs.",
            },
            "python.dunder_methods": {
                0: "Captain Byte: What are dunder methods?",
                1: "Captain Byte: Methods with double underscores like __init__, __str__, __len__.",
                2: "Captain Byte: __init__ initializes a new object; __str__ defines string representation.",
                3: "Captain Byte: __len__ lets len(obj) work; __iter__ makes objects iterable.",
                4: "Captain Byte: Dunder methods enable Python's protocol-based design.",
            },
            "python.multiple_inheritance": {
                0: "Captain Byte: Can a Python class inherit from multiple parents?",
                1: "Captain Byte: Yes — class C(A, B) inherits from both A and B.",
                2: "Captain Byte: Method resolution order (MRO) determines which method is found first.",
                3: "Captain Byte: Use super() to call parent methods cooperatively.",
                4: "Captain Byte: Diamond inheritance is handled by C3 linearization in MRO.",
            },
            "python.garbage_collection": {
                0: "Captain Byte: How does Python free memory?",
                1: "Captain Byte: Python uses reference counting — objects are freed when no names refer to them.",
                2: "Captain Byte: The garbage collector also handles reference cycles.",
                3: "Captain Byte: del name removes a name; the object is freed when count reaches zero.",
                4: "Captain Byte: Use weakref for references that don't prevent garbage collection.",
            },
            "python.gil": {
                0: "Captain Byte: What is the GIL?",
                1: "Captain Byte: The Global Interpreter Lock lets only one thread run Python code at a time.",
                2: "Captain Byte: The GIL simplifies memory management but limits CPU-bound parallelism.",
                3: "Captain Byte: Use multiprocessing to bypass the GIL for CPU-bound tasks.",
                4: "Captain Byte: Threading is still useful for I/O-bound tasks (waiting on network/disk).",
            },
            "python.pip_modules": {
                0: "Captain Byte: How do you install external packages?",
                1: "Captain Byte: pip install package_name downloads and installs from PyPI.",
                2: "Captain Byte: import package_name imports the installed package.",
                3: "Captain Byte: Use pip list to see installed packages; pip show for details.",
                4: "Captain Byte: Use virtual environments to isolate project dependencies.",
            },
            "python.virtual_environments": {
                0: "Captain Byte: What is a virtual environment?",
                1: "Captain Byte: A venv is an isolated Python installation with its own packages.",
                2: "Captain Byte: python -m venv myenv creates one; source myenv/bin/activate activates it.",
                3: "Captain Byte: Prevents dependency conflicts between projects.",
                4: "Captain Byte: Always activate the venv before installing or running project code.",
            },
            "python.functions": {
                0: "Captain Byte: How do you define a function?",
                1: "Captain Byte: def name(params): body defines a function.",
                2: "Captain Byte: return value sends a result back to the caller.",
                3: "Captain Byte: Functions without return return None automatically.",
                4: "Captain Byte: Arguments are passed by object reference — mutable objects can be modified.",
            },
            "python.lists": {
                0: "Captain Byte: What is a Python list?",
                1: "Captain Byte: A list is an ordered, mutable collection: [1, 2, 3].",
                2: "Captain Byte: Use append() to add, pop() to remove, [i] to index.",
                3: "Captain Byte: Lists are heterogeneous — they can hold mixed types.",
                4: "Captain Byte: Lists are dynamic arrays — append is amortized O(1).",
            },
            "python.dicts": {
                0: "Captain Byte: What is a Python dict?",
                1: "Captain Byte: A dict maps keys to values: {\"a\": 1, \"b\": 2}.",
                2: "Captain Byte: Use d[key] to access, d[key] = val to set or update.",
                3: "Captain Byte: Keys must be hashable (immutable: str, int, tuple, not list).",
                4: "Captain Byte: Dict lookups are O(1) on average using hash tables.",
            },
            "python.sets": {
                0: "Captain Byte: What is a Python set?",
                1: "Captain Byte: A set is an unordered collection of unique elements: {1, 2, 3}.",
                2: "Captain Byte: Use .add() to add, .remove() to remove, in for membership test.",
                3: "Captain Byte: Set operations: & (intersection), | (union), - (difference).",
                4: "Captain Byte: Sets are ideal for membership testing and deduplication.",
            },
            "python.strings": {
                0: "Captain Byte: What is a Python string?",
                1: "Captain Byte: Strings are immutable sequences of Unicode characters.",
                2: "Captain Byte: Use .upper(), .lower(), .strip(), .split() for common operations.",
                3: "Captain Byte: Use f\"{var}\" f-strings for formatted output.",
                4: "Captain Byte: Strings are immutable — methods return new strings, they don't modify.",
            },
            "python.conditionals": {
                0: "Captain Byte: How do if/elif/else work?",
                1: "Captain Byte: if condition: runs when True; elif checks another; else runs as fallback.",
                2: "Captain Byte: Only one branch executes — the first True condition.",
                3: "Captain Byte: Python uses truthiness — empty containers, 0, None, False are falsy.",
                4: "Captain Byte: Use is for identity (None checks), == for value equality.",
            },
            "python.loops": {
                0: "Captain Byte: How do loops work?",
                1: "Captain Byte: for x in items: iterates over each element.",
                2: "Captain Byte: while condition: repeats while condition is True.",
                3: "Captain Byte: break exits the loop; continue skips to the next iteration.",
                4: "Captain Byte: for-else runs else if the loop completes without break.",
            },
            "python.scope": {
                0: "Captain Byte: What is scope in Python?",
                1: "Captain Byte: Variables defined inside a function are local to that function.",
                2: "Captain Byte: Nested functions can read outer variables but need nonlocal to modify them.",
                3: "Captain Byte: Global variables need global declaration to modify inside functions.",
                4: "Captain Byte: LEGB rule: Local → Enclosing → Global → Built-in.",
            },
            "python.expressions": {
                0: "Captain Byte: What is an expression?",
                1: "Captain Byte: An expression evaluates to a value: 2 + 3, x > 5, len(items).",
                2: "Captain Byte: Operator precedence: ** first, then * /, then + -, then comparisons.",
                3: "Captain Byte: Use parentheses to force evaluation order.",
                4: "Captain Byte: Comparison operators chain: 0 < x < 10 means 0 < x and x < 10.",
            },
            "python.comparisons": {
                0: "Captain Byte: How do comparisons work?",
                1: "Captain Byte: == checks value equality; is checks identity (same object).",
                2: "Captain Byte: <, >, <=, >= compare values; != means not equal.",
                3: "Captain Byte: Use is None / is not None for None checks, not ==.",
                4: "Captain Byte: String comparison is lexicographic (dictionary order).",
            },
            "python.boolean": {
                0: "Captain Byte: What are booleans?",
                1: "Captain Byte: True and False are the two bool values; bool(x) converts anything.",
                2: "Captain Byte: and returns first falsy or last value; or returns first truthy or last value.",
                3: "Captain Byte: not x returns True if x is falsy, False if truthy.",
                4: "Captain Byte: Empty containers, 0, 0.0, None, False, \"\" are all falsy.",
            },
            "python.branching": {
                0: "Captain Byte: What is branching?",
                1: "Captain Byte: Branching means choosing which code path to execute based on conditions.",
                2: "Captain Byte: if/elif/else is Python's primary branching construct.",
                3: "Captain Byte: Ternary expression: value_if_true if condition else value_if_false.",
                4: "Captain Byte: Dictionary dispatch: {key: func} for key-based branching.",
            },
            "python.while": {
                0: "Captain Byte: How do while loops work?",
                1: "Captain Byte: while condition: repeats the body while condition is True.",
                2: "Captain Byte: Make sure the condition eventually becomes False to avoid infinite loops.",
                3: "Captain Byte: Use while when you don't know the iteration count in advance.",
                4: "Captain Byte: Combine with input validation loops: while not valid: ask_again().",
            },
            "python.for_loops": {
                0: "Captain Byte: How do for loops work?",
                1: "Captain Byte: for item in iterable: iterates over each element.",
                2: "Captain Byte: range(n) produces 0 to n-1; range(start, stop) gives a range.",
                3: "Captain Byte: enumerate(items) gives (index, item) pairs.",
                4: "Captain Byte: zip(a, b) pairs elements from multiple iterables.",
            },
            "python.nested_loops": {
                0: "Captain Byte: What are nested loops?",
                1: "Captain Byte: A loop inside another loop — outer runs once per inner loop completion.",
                2: "Captain Byte: for i in range(3): for j in range(2): runs inner 2 times per outer iteration.",
                3: "Captain Byte: Total iterations = outer_count × inner_count.",
                4: "Captain Byte: Common for 2D grids, matrices, and pairwise comparisons.",
            },
            "python.loop_control": {
                0: "Captain Byte: What are break and continue?",
                1: "Captain Byte: break exits the loop immediately; continue skips to next iteration.",
                2: "Captain Byte: Use break when you've found what you're looking for.",
                3: "Captain Byte: Use continue to skip invalid items and process the rest.",
                4: "Captain Byte: for-else: else runs only if loop completes without break.",
            },
            "python.arrays": {
                0: "Captain Byte: Does Python have arrays?",
                1: "Captain Byte: Python lists are dynamic arrays. Use array module for typed arrays.",
                2: "Captain Byte: Use numpy arrays for numeric computations: import numpy as np.",
                3: "Captain Byte: array('i', [1, 2, 3]) creates a typed array of integers.",
                4: "Captain Byte: Lists are more flexible; use arrays for homogeneous numeric data.",
            },
            "python.return_values": {
                0: "Captain Byte: What does return do?",
                1: "Captain Byte: return value sends value back to caller and exits the function.",
                2: "Captain Byte: return without value returns None; no return also returns None.",
                3: "Captain Byte: return (a, b) returns a tuple — can be unpacked: x, y = func().",
                4: "Captain Byte: Capture return values: result = func() — calling alone discards them.",
            },
            "python.composition": {
                0: "Captain Byte: What is composition?",
                1: "Captain Byte: Composition builds complex objects by combining simpler objects as attributes.",
                2: "Captain Byte: class Car has Engine — a car has an engine, not is an engine.",
                3: "Captain Byte: Preferred over inheritance when modeling has-a relationships.",
                4: "Captain Byte: Composition enables code reuse without tight inheritance coupling.",
            },
            "python.dictionaries": {
                0: "Captain Byte: What is a Python dict?",
                1: "Captain Byte: A dict maps keys to values: {\"a\": 1, \"b\": 2}.",
                2: "Captain Byte: Use d[key] to access, d[key] = val to set or update.",
                3: "Captain Byte: Keys must be hashable (immutable: str, int, tuple, not list).",
                4: "Captain Byte: Dict lookups are O(1) on average using hash tables.",
            },
            "python.data_organization": {
                0: "Captain Byte: How do you organize data in Python?",
                1: "Captain Byte: Choose lists for ordered sequences, dicts for key-value lookup, sets for uniqueness.",
                2: "Captain Byte: Use tuples for immutable records, namedtuples for labeled fields.",
                3: "Captain Byte: Use classes when you need behavior with data; dicts for simple records.",
                4: "Captain Byte: Match data structure to access pattern: index → list, key → dict, membership → set.",
            },
            "python.collections": {
                0: "Captain Byte: What is collections module?",
                1: "Captain Byte: collections provides specialized containers: Counter, deque, namedtuple, defaultdict.",
                2: "Captain Byte: Counter counts element frequencies; deque is fast for append/pop at both ends.",
                3: "Captain Byte: namedtuple creates lightweight immutable record types.",
                4: "Captain Byte: defaultdict provides default values for missing keys.",
            },
            "python.oop_classes": {
                0: "Captain Byte: How do you define a class?",
                1: "Captain Byte: class Name: defines a class with methods and attributes.",
                2: "Captain Byte: __init__ is the constructor; self refers to the instance.",
                3: "Captain Byte: obj.method() calls method with obj as self automatically.",
                4: "Captain Byte: Classes define blueprints; instances are objects created from them.",
            },
            "python.inheritance": {
                0: "Captain Byte: What is inheritance?",
                1: "Captain Byte: class Child(Parent) inherits Parent's methods and attributes.",
                2: "Captain Byte: Override methods in Child to customize behavior.",
                3: "Captain Byte: super().__init__() calls parent's initializer.",
                4: "Captain Byte: isinstance(obj, Parent) checks if obj is a Parent instance.",
            },
            "python.oop": {
                0: "Captain Byte: What is OOP?",
                1: "Captain Byte: OOP organizes code into classes and objects that model real-world entities.",
                2: "Captain Byte: Encapsulation bundles data and methods; inheritance enables reuse.",
                3: "Captain Byte: Polymorphism lets different classes respond to the same method call.",
                4: "Captain Byte: Python supports all three OOP pillars naturally.",
            },
            "python.recursion": {
                0: "Captain Byte: What is recursion?",
                1: "Captain Byte: A function that calls itself to solve smaller subproblems.",
                2: "Captain Byte: Every recursive function needs a base case to stop recursion.",
                3: "Captain Byte: Python has a recursion limit (usually 1000) — use iteration for deep recursion.",
                4: "Captain Byte: Good for tree traversal, divide-and-conquer, and mathematical definitions.",
            },
            "python.debugging": {
                0: "Captain Byte: How do you debug Python?",
                1: "Captain Byte: Use print() for quick checks; use pdb for interactive debugging.",
                2: "Captain Byte: Tracebacks show the call stack and error line.",
                3: "Captain Byte: Use assert statements to validate assumptions during development.",
                4: "Captain Byte: IDE debuggers (VS Code, PyCharm) provide breakpoints and variable inspection.",
            },

            # Java remaining skills
            "java.jvm_architecture": {
                0: "Captain Byte: What is the JVM?",
                1: "Captain Byte: The Java Virtual Machine executes Java bytecode.",
                2: "Captain Byte: Write once, run anywhere — JVM abstracts the underlying OS.",
                3: "Captain Byte: JRE = JVM + libraries; JDK = JRE + development tools (javac, debugger).",
                4: "Captain Byte: JVM handles memory management (GC), security, and JIT compilation.",
            },
            "java.bytecode": {
                0: "Captain Byte: What is bytecode?",
                1: "Captain Byte: javac compiles .java to .class bytecode files.",
                2: "Captain Byte: Bytecode is platform-independent — runs on any JVM.",
                3: "Captain Byte: The JVM interprets or JIT-compiles bytecode to native machine code.",
                4: "Captain Byte: javap -c disassembles bytecode to inspect generated instructions.",
            },
            "java.jre_jdk": {
                0: "Captain Byte: What's the difference between JRE and JDK?",
                1: "Captain Byte: JRE = JVM + core libraries (for running Java programs).",
                2: "Captain Byte: JDK = JRE + development tools (javac compiler, debugger, etc.).",
                3: "Captain Byte: Developers need JDK; end users only need JRE.",
                4: "Captain Byte: Check java -version (JRE) and javac -version (JDK compiler).",
            },
            "java.classes_objects_java": {
                0: "Captain Byte: How do you define a class in Java?",
                1: "Captain Byte: class MyClass { fields; methods; } defines fields and behavior.",
                2: "Captain Byte: MyClass obj = new MyClass(); creates an object on the heap.",
                3: "Captain Byte: obj.method() calls a method on the object.",
                4: "Captain Byte: Constructors initialize new objects; they have no return type.",
            },
            "java.inheritance_java": {
                0: "Captain Byte: How does Java inheritance work?",
                1: "Captain Byte: class Child extends Parent inherits public and protected members.",
                2: "Captain Byte: Java supports single class inheritance — one parent only.",
                3: "Captain Byte: super.method() calls the parent's version of an overridden method.",
                4: "Captain Byte: instanceof checks if an object is an instance of a class or subclass.",
            },
            "java.abstract_classes": {
                0: "Captain Byte: What is an abstract class?",
                1: "Captain Byte: abstract class cannot be instantiated directly.",
                2: "Captain Byte: abstract methods have no body — subclasses must implement them.",
                3: "Captain Byte: Abstract classes define contracts shared by related subclasses.",
                4: "Captain Byte: Use interfaces for pure contracts; abstract classes for shared implementation.",
            },
            "java.streams_lambda": {
                0: "Captain Byte: What are streams and lambdas?",
                1: "Captain Byte: Lambdas are anonymous functions: (x, y) -> x + y.",
                2: "Captain Byte: Streams process collections: list.stream().filter().collect().",
                3: "Captain Byte: Streams are lazy — operations execute only on terminal operations like collect().",
                4: "Captain Byte: map transforms, filter selects, collect gathers results.",
            },
            "java.multithreading": {
                0: "Captain Byte: How does Java do multithreading?",
                1: "Captain Byte: Threads run concurrently; implement Runnable or extend Thread.",
                2: "Captain Byte: Synchronized methods/blocks prevent concurrent access issues.",
                3: "Captain Byte: ExecutorService manages thread pools for task submission.",
                4: "Captain Byte: volatile ensures visibility; atomic classes avoid locks for simple operations.",
            },
            "java.garbage_collection_java": {
                0: "Captain Byte: How does Java GC work?",
                1: "Captain Byte: The JVM automatically reclaims memory from unreachable objects.",
                2: "Captain Byte: Set references to null to help GC when done with large objects.",
                3: "Captain Byte: System.gc() suggests collection but doesn't guarantee it.",
                4: "Captain Byte: Different GC algorithms (G1, ZGC, Parallel) balance throughput vs pause times.",
            },
            "java.final_keyword": {
                0: "Captain Byte: What does final mean in Java?",
                1: "Captain Byte: final variables can't be reassigned; final methods can't be overridden.",
                2: "Captain Byte: final classes can't be subclassed; final fields are constants.",
                3: "Captain Byte: final parameters can't be reassigned inside methods.",
                4: "Captain Byte: Effectively final variables can be used in lambdas and anonymous classes.",
            },
            "java.arrays": {
                0: "Captain Byte: How do Java arrays work?",
                1: "Captain Byte: int[] arr = new int[5]; creates an array of 5 ints (default 0).",
                2: "Captain Byte: arr[i] accesses element at index i; arr.length gives size.",
                3: "Captain Byte: Arrays are fixed-size after creation; use ArrayList for dynamic sizing.",
                4: "Captain Byte: Arrays store primitives directly; objects store references.",
            },
            "java.packages": {
                0: "Captain Byte: What are packages?",
                1: "Captain Byte: package com.example; groups related classes into a namespace.",
                2: "Captain Byte: import com.example.ClassName; imports a class from another package.",
                3: "Captain Byte: Directory structure matches package structure.",
                4: "Captain Byte: default package (no package declaration) is for small projects only.",
            },
            # ═════════════════════════════════════════════════════════════════════
            # APTITUDE HINTS
            # ══════════════════════════════════════════════════════════════════════
            "aptitude.percentages": {
                0: "Captain Byte: What does 'percent' mean?",
                1: "Captain Byte: Percent means 'per hundred'. x% = x/100.",
                2: "Captain Byte: To find x% of a number: multiply the number by x/100.",
                3: "Captain Byte: Percentage change = (New - Old) / Original × 100.",
                4: "Captain Byte: Be careful — percentage increase and percentage decrease are not symmetric.",
            },
            "aptitude.profit_loss": {
                0: "Captain Byte: What is profit and loss?",
                1: "Captain Byte: Profit = Selling Price - Cost Price. Loss = Cost Price - Selling Price.",
                2: "Captain Byte: Profit % = (Profit / Cost Price) × 100. Loss % = (Loss / Cost Price) × 100.",
                3: "Captain Byte: Profit/Loss is always calculated on Cost Price, not Selling Price.",
                4: "Captain Byte: Discount is calculated on Marked Price, not Selling Price.",
            },
            "aptitude.averages": {
                0: "Captain Byte: What is an average?",
                1: "Captain Byte: Average = Sum of values / Number of values.",
                2: "Captain Byte: Weighted average = (w1×x1 + w2×x2 + ...) / (w1 + w2 + ...).",
                3: "Captain Byte: The average of combined groups is NOT the average of their averages.",
                4: "Captain Byte: Use total sum / total count for combined averages.",
            },
            "aptitude.ratio_proportion": {
                0: "Captain Byte: What is a ratio?",
                1: "Captain Byte: A ratio a:b compares two quantities of the same kind.",
                2: "Captain Byte: To simplify a ratio, divide both terms by their GCD.",
                3: "Captain Byte: Proportion: a:b = c:d means a/b = c/d, so a×d = b×c.",
                4: "Captain Byte: In direct proportion, as one increases, the other increases proportionally.",
            },
            "aptitude.simple_interest": {
                0: "Captain Byte: What is simple interest?",
                1: "Captain Byte: SI = (P × R × T) / 100, where P = Principal, R = Rate, T = Time.",
                2: "Captain Byte: Total Amount = Principal + Simple Interest.",
                3: "Captain Byte: Simple interest is calculated only on the principal amount.",
                4: "Captain Byte: Compound interest includes interest on interest — SI does not.",
            },
            "aptitude.speed_time_distance": {
                0: "Captain Byte: What is the relationship between speed, time, and distance?",
                1: "Captain Byte: Distance = Speed × Time.",
                2: "Captain Byte: Speed = Distance / Time.",
                3: "Captain Byte: Time = Distance / Speed.",
                4: "Captain Byte: Make sure units are consistent (km/h, m/s, etc.).",
            },
            # ══════════════════════════════════════════════════════════════════════
            # LOGICAL REASONING HINTS
            # ══════════════════════════════════════════════════════════════════════
            "reasoning.number_series": {
                0: "Captain Byte: Look for a pattern in how numbers change.",
                1: "Captain Byte: Check differences, ratios, squares, or cubes between consecutive terms.",
                2: "Captain Byte: Check if the series alternates between two patterns.",
                3: "Captain Byte: Test arithmetic, geometric, or mixed operations.",
                4: "Captain Byte: Write down the differences between terms to find the pattern.",
            },
            "reasoning.analogies": {
                0: "Captain Byte: What is the relationship between the first pair?",
                1: "Captain Byte: Apply that same relationship to the second pair.",
                2: "Captain Byte: Look for functional, categorical, or part-whole relationships.",
                3: "Captain Byte: Eliminate options that don't match the relationship type.",
                4: "Captain Byte: Read the analogy as a sentence: 'A is to B as C is to ?'",
            },
            "reasoning.coding_decoding": {
                0: "Captain Byte: Look for a pattern in how letters/numbers are transformed.",
                1: "Captain Byte: Check alphabetical position shifts (A=1, B=2, etc.).",
                2: "Captain Byte: Check for reversal, skipping, or alternating patterns.",
                3: "Captain Byte: Test your rule on all given examples.",
                4: "Captain Byte: Apply the same rule to the target word/number.",
            },
            "reasoning.blood_relations": {
                0: "Captain Byte: Draw a family tree to visualize relationships.",
                1: "Captain Byte: Work backwards from the person being described.",
                2: "Captain Byte: 'Father's only son' = the speaker himself.",
                3: "Captain Blue: Trace relationships step by step through each generation.",
                4: "Captain Byte: Mark gender symbols (♂/♀) to avoid confusion.",
            },
            "reasoning.direction_sense": {
                0: "Captain Byte: Draw the path on paper step by step.",
                1: "Captain Byte: Track North/South/East/West directions carefully.",
                2: "Captain Byte: Right turn = clockwise 90°, Left turn = counter-clockwise 90°.",
                3: "Captain Byte: Net displacement is the straight-line distance from start to end.",
                4: "Captain Byte: Use Pythagorean theorem for diagonal distances.",
            },
            "reasoning.syllogisms": {
                0: "Captain Byte: Draw Venn diagrams for each statement.",
                1: "Captain Byte: Check if the conclusion must be true in ALL cases.",
                2: "Captain Byte: Look for counter-examples that satisfy premises but not conclusion.",
                3: "Captain Byte: Pay attention to 'all', 'some', 'no', 'only' quantifiers.",
                4: "Captain Byte: Don't assume information not stated in the premises.",
            },
            "reasoning.blood_relations": {
                0: "Captain Byte: Draw a family tree to visualize relationships.",
                1: "Captain Byte: Work backwards from the person being described.",
                2: "Captain Byte: 'My father's only son' = the speaker himself.",
                3: "Captain Byte: Trace relationships step by step through each generation.",
                4: "Captain Byte: Mark gender symbols (♂/♀) to avoid confusion.",
            },
            "reasoning.direction_sense": {
                0: "Captain Byte: Draw the path on paper step by step.",
                1: "Captain Byte: Track North/South/East/West directions carefully.",
                2: "Captain Byte: Right turn = clockwise 90°, Left turn = counter-clockwise 90°.",
                3: "Captain Byte: Net displacement is the straight-line distance from start to end.",
                4: "Captain Byte: Use Pythagorean theorem for diagonal distances.",
            },
            "reasoning.syllogisms": {
                0: "Captain Byte: Draw Venn diagrams for each statement.",
                1: "Captain Byte: Check if the conclusion must be true in ALL cases.",
                2: "Captain Byte: Look for counter-examples that satisfy premises but not conclusion.",
                3: "Captain Byte: Pay attention to 'all', 'some', 'no', 'only' quantifiers.",
                4: "Captain Byte: Don't assume information not stated in the premises.",
            },
            "reasoning.logical_deductions": {
                0: "Captain Byte: Identify premises and conclusion.",
                1: "Captain Byte: Check if conclusion follows necessarily from premises.",
                2: "Captain Byte: Look for hidden assumptions in the argument.",
                3: "Captain Byte: Test with counter-examples.",
                4: "Captain Byte: Consider what must be true vs what could be true.",
            },
            "reasoning.data_sufficiency": {
                0: "Captain Byte: Don't solve the problem — just check if information is sufficient.",
                1: "Captain Byte: Evaluate each statement independently first.",
                2: "Captain Byte: Then check if both together are sufficient.",
                3: "Captain Byte: Don't bring outside knowledge — use only given information.",
                4: "Captain Byte: Answer choices are about sufficiency, not the actual answer.",
            },
            "reasoning.clocks_calendars": {
                0: "Captain Byte: Clock hands overlap 22 times in 12 hours.",
                1: "Captain Byte: Minute hand gains 55 minute-spaces over hour hand per hour.",
                2: "Captain Byte: Odd days method for calendar problems.",
                3: "Captain Byte: Leap year has 366 days, normal year 365.",
                4: "Captain Byte: Draw the clock face to visualize angles.",
            },
            "reasoning.logical_puzzles": {
                0: "Captain Byte: Read all constraints carefully before solving.",
                1: "Captain Byte: Draw a grid or table to track possibilities.",
                2: "Captain Byte: Eliminate impossible options step by step.",
                3: "Captain Byte: Look for negative constraints ('X is NOT next to Y').",
                4: "Captain Byte: Re-read all constraints if stuck — you may have missed one.",
            },
            "reasoning.input_output": {
                0: "Captain Byte: Identify the transformation rule from input to output.",
                1: "Captain Byte: Check if the same rule applies to all given examples.",
                2: "Captain Byte: Look for sorting, arithmetic, or reordering patterns.",
                3: "Captain Byte: Test your rule on all examples before applying.",
                4: "Captain Byte: Apply the same rule to the target input.",
            },
            "reasoning.nonverbal_reasoning": {
                0: "Captain Byte: Look for rotation, reflection, or completion patterns.",
                1: "Captain Byte: Track changes in number, position, size, or orientation.",
                2: "Captain Byte: Eliminate options that break the established pattern.",
                3: "Captain Byte: Check for rotational symmetry or mirror images.",
                4: "Captain Byte: Look at multiple figures together to find the common rule.",
            },
            # ══════════════════════════════════════════════════════════════════════
            # PSEUDOCODE HINTS
            # ═══════════════════════════════════════════════════════════════════════
            "pseudocode.variables_state": {
                0: "Captain Byte: Trace variables line by line.",
                1: "Captain Byte: Track each variable's value after each assignment.",
                2: "Captain Byte: Write down values after each statement executes.",
                3: "Captain Byte: Remember assignment replaces the previous value.",
                4: "Captain Byte: Draw a table with variable names as columns.",
            },
            "pseudocode.arithmetic_expressions": {
                0: "Captain Byte: Follow order of operations (PEMDAS).",
                1: "Captain Byte: Parentheses first, then exponents, multiplication/division, addition/subtraction.",
                2: "Captain Byte: Integer division truncates the remainder.",
                3: "Captain Byte: Evaluate expressions inside parentheses first.",
                4: "Captain Byte: Work from innermost parentheses outward.",
            },
            "pseudocode.comparisons_conditions": {
                0: "Captain Byte: Evaluate the condition first.",
                1: "Captain Byte: Only one branch executes in IF/ELSE.",
                2: "Captain Byte: Check if condition is True or False.",
                3: "Captain Byte: Trace both branches to compare outcomes.",
                4: "Captain Byte: Only ONE branch executes — never both.",
            },
            "pseudocode.boolean_logic": {
                0: "Captain Byte: What is the truth value of each part?",
                1: "Captain Byte: AND requires both to be true. OR requires at least one true.",
                2: "Captain Byte: NOT flips the entire result.",
                3: "Captain Byte: Evaluate inside parentheses first.",
                4: "Captain Byte: Write out truth tables for complex expressions.",
            },
            "pseudocode.conditional_execution": {
                0: "Captain Byte: What condition determines which path to take?",
                1: "Captain Byte: What happens on the true path? On the false path?",
                2: "Captain Byte: Only ONE branch runs, never both.",
                3: "Captain Byte: Choose the path based on the condition, not preference.",
                4: "Captain Byte: Test with inputs that make condition true, then false.",
            },
            "pseudocode.nested_conditions": {
                0: "Captain Byte: Outer condition is checked first.",
                1: "Captain Byte: Inner condition only checked if outer is true.",
                2: "Captain Byte: Trace outer condition first, then inner.",
                3: "Captain Byte: Draw nested boxes to visualize nesting levels.",
                4: "Captain Byte: Trace each combination of true/false for both conditions.",
            },
            "pseudocode.iteration": {
                0: "Captain Byte: What repeats? How many times should it repeat?",
                1: "Captain Byte: What changes each time through the loop?",
                2: "Captain Byte: What stays the same each iteration?",
                3: "Captain Byte: When should the loop stop?",
                4: "Captain Byte: Trace two iterations completely before answering.",
            },
            "pseudocode.nested_loops": {
                0: "Captain Byte: Inner loop completes fully for each outer iteration.",
                1: "Captain Byte: Multiply outer count × inner count.",
                2: "Captain Byte: Inner loop restarts from its start value each outer iteration.",
                3: "Captain Byte: Draw a table showing each iteration pair.",
                4: "Captain Byte: Total prints = outer iterations × inner iterations per outer.",
            },
            "pseudocode.arrays": {
                0: "Captain Byte: What is the first valid index?",
                1: "Captain Byte: Arrays are 0-indexed. Index n-1 is the last element.",
                2: "Captain Byte: Accessing arr[n] for n elements is out of bounds.",
                3: "Captain Byte: Index = position - 1 for 1-based counting.",
                4: "Captain Byte: Draw boxes numbered 0 to n-1 for an array of size n.",
            },
            "pseudocode.strings": {
                0: "Captain Byte: Strings are sequences of characters.",
                1: "Captain Byte: Strings are 0-indexed like arrays.",
                2: "Captain Byte: String concatenation joins strings together.",
                3: "Captain Byte: String length = number of characters.",
                4: "Captain Byte: Strings are immutable in most pseudocode languages.",
            },
            "pseudocode.functions": {
                0: "Captain Byte: What is the function's job? One sentence.",
                1: "Captain Byte: What inputs does it need? What does it return?",
                2: "Captain Byte: Break the problem into steps. Each step can be pseudocode.",
                3: "Captain Byte: Can any step be reused? That's a candidate for its own function.",
                4: "Captain Byte: Write the function signature: name, parameters, return type.",
            },
            "pseudocode.recursion": {
                0: "Captain Byte: What is the base case?",
                1: "Captain Byte: What does each recursive call do with a smaller input?",
                2: "Captain Byte: Trace recursion on a small input (n=3 or n=4).",
                3: "Captain Byte: Each recursive call gets its own copy of local variables.",
                4: "Captain Byte: Draw the call stack to visualize nested calls.",
            },
            "pseudocode.pseudocode.bitwise": {
                0: "Captain Byte: Work with individual bits (0s and 1s).",
                1: "Captain Byte: AND requires both bits 1. OR requires at least one 1.",
                2: "Captain Byte: XOR is true when bits differ. NOT flips each bit.",
                3: "Captain Byte: Left shift multiplies by 2. Right shift divides by 2.",
                4: "Captain Byte: Use bitwise operations for efficient bit-level manipulation.",
            },
            "pseudocode.output_prediction": {
                0: "Captain Byte: Follow each line exactly as written.",
                1: "Captain Byte: Track variable values after each statement.",
                2: "Captain Byte: Output is produced only by PRINT statements.",
                3: "Captain Byte: Check loop conditions and loop termination.",
                4: "Captain Byte: Compare your trace output with expected output.",
            },
            "pseudocode.dry_running": {
                0: "Captain Byte: Get a pencil and paper. Write down each variable.",
                1: "Captain Byte: Execute each line and record state after every line.",
                2: "Captain Byte: Do not skip lines. Do not guess — compute.",
                3: "Captain Byte: Check your trace against expected output.",
                4: "Captain Byte: If trace differs from output, find first divergent line.",
            },
            "pseudocode.bug_identification": {
                0: "Captain Byte: What is the first line where behavior diverges?",
                1: "Captain Byte: Add print statements to inspect variable values at each step.",
                2: "Captain Byte: Compare actual output vs expected output — where do they differ?",
                3: "Captain Byte: Is the bug in condition, loop, or variable update?",
                4: "Captain Byte: Fix one line at a time, then re-test with same input.",
            },
            "pseudocode.algorithm_correctness": {
                0: "Captain Byte: Does algorithm work for EVERY input, or just one?",
                1: "Captain Byte: What could go wrong with different data?",
                2: "Captain Byte: One passing test does not prove correctness.",
                3: "Captain Byte: Test typical, edge, and boundary cases.",
                4: "Captain Byte: If any test fails, algorithm is not correct yet.",
            },
            "pseudocode.complexity": {
                0: "Captain Byte: How many times does loop run as n grows?",
                1: "Captain Byte: Does work grow linearly, quadratically, or stay constant?",
                2: "Captain Byte: Count operations for n=1, n=2, n=10.",
                3: "Captain Byte: Nested loops multiply: outer count × inner count.",
                4: "Captain Byte: Express growth as O(1), O(n), or O(n²).",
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

        # DSA explanations
        if "off by one" in msg or "off-by-one" in msg:
            if skill_id == "dsa.arrays":
                return ("Captain Byte: Array indices start at 0. An array of size n has valid indices 0 to n-1. "
                        "Accessing arr[n] is out of bounds.")
        if "infinite recursion" in msg or "stack overflow" in msg:
            if skill_id == "dsa.recursion":
                return ("Captain Byte: Every recursive function needs a base case that stops recursion. "
                        "Without a base case, recursion continues indefinitely, causing stack overflow.")
        if "binary search" in msg:
            if skill_id == "dsa.binary_search":
                return ("Captain Byte: Binary search works on sorted arrays. Compare the middle element, "
                        "then eliminate half the remaining search space each step.")
        if "shortest path" in msg:
            if skill_id == "dsa.shortest_path":
                return ("Captain Byte: Dijkstra's algorithm finds shortest paths from a source node in "
                        "weighted graphs with non-negative edge weights.")
        if "topological sort" in msg:
            if skill_id == "dsa.topological_sort":
                return ("Captain Byte: Topological sort orders vertices of a DAG so that for every edge "
                        "(u,v), u comes before v. It only works on directed acyclic graphs.")
        if "dynamic programming" in msg or "dp" in msg:
            if skill_id == "dsa.dynamic_programming":
                return ("Captain Byte: Dynamic programming breaks problems into overlapping subproblems "
                        "and caches results to avoid recomputation. Use memoization (top-down) or "
                        "tabulation (bottom-up).")
        if "invariants" in msg:
            if skill_id == "dsa.invariants":
                return ("Captain Byte: An invariant is a condition that stays true before and after "
                        "each loop iteration. It helps prove algorithm correctness.")
        if "amortized" in msg or "amortized analysis" in msg:
            if skill_id == "dsa.complexity":
                return ("Captain Byte: Amortized analysis averages the cost of operations over a sequence, "
                        "showing that occasional expensive operations are balanced by many cheap ones.")
        if "greedy" in msg:
            if skill_id == "dsa.greedy":
                return ("Captain Byte: Greedy algorithms make locally optimal choices at each step. "
                        "They work when the problem has optimal substructure and greedy-choice property.")
        if "sliding window" in msg:
            if skill_id == "dsa.sliding_window":
                return ("Captain Byte: Sliding window maintains a window over an array and slides it "
                        "to process contiguous subarrays efficiently, often reducing O(n²) to O(n).")
        if "two pointer" in msg or "two pointers" in msg:
            if skill_id == "dsa.two_pointers":
                return ("Captain Byte: Two pointers use two indices moving through a data structure, "
                        "often from opposite ends or at different speeds, to solve problems efficiently.")
        if "prefix sum" in msg or "prefix sums" in msg:
            if skill_id == "dsa.prefix_sums":
                return ("Captain Byte: Prefix sums precompute cumulative sums so range sum queries "
                        "can be answered in O(1) after O(n) preprocessing.")
        if "disjoint set" in msg or "union find" in msg:
            if skill_id == "dsa.disjoint_set":
                return ("Captain Byte: Disjoint set union (DSU) tracks elements partitioned into "
                        "disjoint sets, supporting union and find operations efficiently.")
        if "trie" in msg:
            if skill_id == "dsa.trie":
                return ("Captain Byte: A trie (prefix tree) stores strings as paths from root to leaves, "
                        "enabling efficient prefix-based lookups and autocomplete.")
        if "heap" in msg or "priority queue" in msg:
            if skill_id == "dsa.binary_heap":
                return ("Captain Byte: A heap is a complete binary tree where each parent satisfies "
                        "the heap property (min-heap: parent <= children; max-heap: parent >= children).")
        if "graph traversal" in msg or "bfs" in msg.lower() or "dfs" in msg.lower():
            if skill_id == "dsa.graph_traversal":
                return ("Captain Byte: BFS uses a queue to explore level by level. DFS uses a stack "
                        "(or recursion) to explore depth-first. Both visit each node once in O(V+E) time.")

        # Aptitude explanations
        if "percent" in msg or "percentage" in msg:
            if skill_id == "aptitude.percentages":
                return ("Captain Byte: Percentage means 'per hundred'. To find x% of a number: "
                        "(x/100) × number. Percentage change = (New - Old) / Original × 100.")
        if "profit" in msg or "profit loss" in msg or "profit_loss" in msg:
            if skill_id == "aptitude.profit_loss":
                return ("Captain Byte: Profit = Selling Price - Cost Price. Profit % = (Profit / Cost Price) × 100. "
                        "Loss = Cost Price - Selling Price. Loss % = (Loss / Cost Price) × 100.")
        if "average" in msg or "averages" in msg:
            if skill_id == "aptitude.averages":
                return ("Captain Byte: Average = Sum of values / Number of values. "
                        "Weighted average = (w1×x1 + w2×x2 + ...) / (w1 + w2 + ...).")
        if "ratio" in msg or "proportion" in msg:
            if skill_id == "aptitude.ratio_proportion":
                return ("Captain Byte: A ratio a:b compares two quantities. To simplify, divide both by their GCD. "
                        "Proportion: a:b = c:d means a/b = c/d, so a×d = b×c.")
        if "simple interest" in msg:
            if skill_id == "aptitude.simple_interest":
                return ("Captain Byte: Simple Interest = (Principal × Rate × Time) / 100. "
                        "Total Amount = Principal + Simple Interest.")
        if "speed" in msg or "time" in msg or "distance" in msg:
            if skill_id == "aptitude.speed_time_distance":
                return ("Captain Byte: Distance = Speed × Time. Speed = Distance / Time. Time = Distance / Speed.")

        # Reasoning explanations
        if "analogy" in msg:
            if skill_id == "reasoning.analogies":
                return ("Captain Byte: Analogies test relationships between word pairs. "
                        "First identify the relationship between the first pair, then apply it to the second pair.")
        if "syllogism" in msg:
            if skill_id == "reasoning.syllogisms":
                return ("Captain Byte: Syllogisms test deductive reasoning. If all A are B and B is C, "
                        "then all A are C. Watch out for invalid syllogisms.")
        if "blood relation" in msg or "blood relations" in msg:
            if skill_id == "reasoning.blood_relations":
                return ("Captain Byte: Blood relations test family relationships. "
                        "Draw a family tree to visualize relationships between people.")
        if "direction" in msg or "direction sense" in msg:
            if skill_id == "reasoning.direction_sense":
                return ("Captain Byte: Direction sense questions test spatial reasoning. "
                        "Draw the path on paper and track directions (North, South, East, West).")

        # Pseudocode explanations
        if "pseudocode" in msg or "dry run" in msg:
            if skill_id == "pseudocode.dry_running":
                return ("Captain Byte: Dry running means executing pseudocode line by line on paper, "
                        "writing down each variable's value after each step.")
        if "flowchart" in msg:
            if skill_id == "pseudocode.flowcharts":
                return ("Captain Byte: Flowcharts use symbols: oval (start/end), rectangle (process), "
                        "diamond (decision), arrow (flow).")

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


# ── Package contextual coaching adapter ──
# Wires contextual_coaching.coach to the existing AI gateway (ai_complete).
# No direct provider calls; all context assembled by the authenticated server.
async def captain_byte_contextual(
    skill: str,
    objective: str,
    public_task: str,
    mode: str,
    student_message: str,
    facts: list[dict],
    tools: list[dict],
    hint_level: int = 0,
    authored_fallback: str | None = None,
    user_id: str | None = None,
) -> dict:
    """Captain Byte contextual guidance via the AI gateway.

    Adapter between app.services.contextual_coaching.coach and
    app.services.ai_gateway.ai_complete. Returns the coach result dict.
    """
    from app.services.contextual_coaching import (
        CoachingContext, Fact, TeachingTool, coach as package_coach,
    )
    from app.services.ai_gateway import ai_complete

    ctx = CoachingContext(
        skill=skill,
        objective=objective,
        public_task=public_task,
        mode=mode,
        facts=tuple(Fact(id=f["id"], text=f["text"]) for f in facts),
        tools=tuple(
            TeachingTool(id=t["id"], label=t["label"], activity_id=t.get("activity_id", ""), version=t.get("version", "v1"))
            for t in tools
        ),
        hint_level=hint_level,
        authored_fallback=authored_fallback,
    )

    async def _ai_complete(**kwargs):
        return await ai_complete(
            task="captain_byte_contextual_v1",
            messages=kwargs["messages"],
            temperature=kwargs.get("temperature", 0.2),
            max_tokens=kwargs.get("max_tokens", 550),
            user_id=user_id,
            response_schema=kwargs.get("response_schema"),
        )

    return await package_coach(
        ctx,
        student_message,
        ai_complete=_ai_complete,
        user_id=user_id,
    )
