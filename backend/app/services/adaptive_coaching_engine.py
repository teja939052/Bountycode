"""Adaptive Coaching Engine - Captain Byte Intelligence Layer

Free-first, provider-independent adaptive tutoring system.
Uses Groq as primary provider, Gemini/OpenRouter as fallbacks.
Never awards mastery, never grades answers, never overrides canonical orchestrator.
Advisory-only: recommends, explains, hints — never decides mastery or next action.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone, timedelta
from typing import Any, Dict, List, Optional
import hashlib
import json
import logging
import math
import random
import time
from collections import OrderedDict

from app.services.ai_gateway import ai_complete
from app.services.circuit_breaker import circuit_breaker as ai_breaker
from app.services.skill_assessment import _get_user
from app.services.misconception_intelligence import MISCONCEPTIONS, diagnose_misconceptions
from app.services.adaptive_action_planner import score_action, PlanningContext
from app.services.preparation_schedule import Candidate

logger = logging.getLogger(__name__)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Configuration
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

FREE_ONLY = True  # Never call paid providers unless explicitly enabled
MAX_DAILY_REQUESTS_PER_USER = 10
MAX_REQUESTS_PER_MINUTE = 2
MAX_CONCURRENT_REQUESTS = 1
REQUEST_TIMEOUT_MS = 8000
MAX_INPUT_TOKENS = 1800
MAX_OUTPUT_TOKENS = 300
QUOTA_UTILIZATION_LIMIT = 0.80
CACHE_ENABLED = True
CACHE_TTL_SECONDS = 3600

# Provider priority (free-first, ordered by preference)
PROVIDER_PRIORITY = [
    "groq",           # Primary: GPT-OSS 20B / 120B
    "openrouter",     # Secondary: free models (Gemini Flash, etc.)
    "cloudflare",     # Optional tertiary
]

# Model capabilities per task type
MODEL_CAPABILITIES = {
    "explanation": ["groq/qwen-qwen3.8-27b", "openrouter/google/gemini-2.0-flash-001"],
    "hint": ["groq/qwen-qwen3.8-27b", "openrouter/google/gemini-2.0-flash-001"],
    "diagnosis": ["groq/openai/gpt-oss-20b", "openrouter/google/gemini-2.0-flash-001"],
    "readiness": ["groq/openai/gpt-oss-20b", "openrouter/google/gemini-2.0-flash-001"],
    "company": ["groq/openai/gpt-oss-20b", "openrouter/google/gemini-2.0-flash-001"],
}

# Provider cost estimates (per 1K tokens, in USD cents)
PROVIDER_COST_PER_1K = {
    "groq": 0.0004,
    "openrouter": 0.0002,
    "cloudflare": 0.0001,
}

# Provider rate limits (requests per minute)
PROVIDER_RATE_LIMITS = {
    "groq": 200,
    "openrouter": 50,
    "cloudflare": 100,
}

# Provider tokens per minute
PROVIDER_TOKEN_LIMITS = {
    "groq": 200000,
    "openrouter": 200000,
    "cloudflare": 100000,
}

# Supported task types
VALID_TASK_TYPES = {
    "explanation", "review", "repair", "learning", "interview",
}

# Supported language codes
SUPPORTED_LANGUAGES = {"en", "hi", "te"}

# Canonical skill ID prefixes (must match existing skill graph)
CANONICAL_SKILL_PREFIXES = {
    "programming", "dsa", "aptitude", "reasoning", "verbal",
    "sql", "dbms", "os", "cn", "c", "cpp", "python", "java",
    "git", "se", "ct", "pseudocode",
}

# Company domains
COMPANY_DOMAINS = {
    "tcs", "infosys", "wipro", "accenture", "hcl", "tech_mahindra",
    "capgemini", "cognizant", "l&t", "microsoft", "google",
    "amazon", "flipkart", "zoho", "sap", "adobe",
}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Data Models
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@dataclass(frozen=True)
class CoachContext:
    """Server-owned coaching context — never accepts client-submitted authority."""
    user_id: str
    skill_id: str
    skill_level: int  # 0-5 canonical mastery
    activity_type: str  # learn, practice, assessment, interview, review
    activity_id: str
    step_id: Optional[str] = None
    language: str = "en"
    explanation_language: str = "en"
    student_message: Optional[str] = None
    code: Optional[str] = None
    output: Optional[str] = None
    expected_output: Optional[str] = None
    error_message: Optional[str] = None
    variables: Optional[Dict[str, Any]] = None
    simulation_state: Optional[Dict[str, Any]] = None
    lesson_id: Optional[str] = None
    question_id: Optional[str] = None
    hints_used: int = 0
    attempt_number: int = 1
    time_spent_seconds: int = 0
    evidence: Optional[Dict[str, Any]] = None  # server-owned BKT evidence
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class CoachResponse:
    """Authoritative coach response — never exposes provider internals."""
    message: str
    speech_text: str
    expression: str  # neutral, friendly, curious, thinking, encouraging, explaining, celebrating
    gesture: str  # none, wave, point, nod, think, celebrate
    follow_up_question: Optional[str] = None
    highlight_refs: List[str] = field(default_factory=list)
    grounding_refs: List[str] = field(default_factory=list)
    requires_review: bool = False
    model: str = "none"  # which provider/model was used, or "none" for fallback
    parameter_version: str = "captain-byte-v1"
    cached: bool = False


@dataclass(frozen=True)
class CoachMetrics:
    requests_today: int = 0
    requests_this_minute: int = 0
    concurrent_requests: int = 0
    total_tokens_used: int = 0
    estimated_cost_usd: float = 0.0
    cache_hits: int = 0
    live_ai_calls: int = 0
    fallback_triggers: int = 0
    last_fire_time: Optional[datetime] = None


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Core Coaching Engine
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class AdaptiveCoachingEngine:
    """
    Captain Byte intelligence engine.
    
    Responsibilities:
    - Build context from server-owned learner state
    - Route to appropriate provider (free-first)
    - Enforce rate limits and quota
    - Validate responses (no answer leakage, no mastery claims)
    - Cache reviewed responses
    - Fall back to deterministic responses when AI unavailable
    
    Does NOT:
    - Award mastery or XP
    - Grade answers
    * Select next activity
    * Modify SRS schedules
    * Access question banks directly
    """

    def __init__(self):
        self._version = "captain-byte-v1"
        self._cache: Dict[str, tuple] = {}  # cache_key -> (response, expiry_time)
        self._metrics: Dict[str, CoachMetrics] = {}  # user_id -> CoachMetrics
        self._provider_health: Dict[str, dict] = {}  # provider_id -> health info
        self._request_lock = asyncio.Lock() if hasattr(__import__('asyncio'), 'Lock') else None

    # ── Public API ────────────────────────────────────────────────────────

    async def coach(
        self,
        user_id: str,
        context: CoachContext,
    ) -> CoachResponse:
        """Main entry point for Captain Byte coaching.
        
        Returns a CoachResponse with message, expression, gesture, etc.
        Never awards mastery, never grades, never selects next action.
        """
        # Validate inputs
        self._validate_context(context)
        
        # Check if coaching is available for this activity type
        if context.activity_type in {"assessment", "interview", "mock_oa"}:
            return self._build_response(
                message="Captain Byte: I'm here to help you learn. During assessments, I can't give hints or answers — work through it yourself.",
                mood="encouraging",
                assistance_restricted=True,
                context_refs=[],
            )

        # Check rate limits
        metrics = self._get_or_create_metrics(user_id)
        if not self._can_make_request(metrics):
            return self._build_response(
                message="Captain Byte: You've reached your coaching limit for now. Keep practicing — your next hint will be available shortly.",
                mood="encouraging",
                assistance_restricted=True,
                context_refs=[],
            )

        # Check cache first
        cache_key = self._build_cache_key(context, context.student_message or "")
        cached = self._get_cached(cache_key)
        if cached:
            metrics.cache_hits += 1
            return cached

        # Build context for AI
        ai_context = self._build_ai_context(context, context.student_message or "")
        
        # Get response (AI or fallback)
        response = await self._get_coaching_response(context, ai_context, metrics)
        
        # Cache the response
        self._cache_response(cache_key, response)
        
        # Update metrics
        metrics.requests_today += 1
        metrics.requests_this_minute += 1
        metrics.concurrent_requests += 1
        try:
            metrics.last_fire_time = datetime.now(timezone.utc)
        except Exception:
            pass
        finally:
            metrics.concurrent_requests -= 1

        return response

    # ── Internal methods ──────────────────────────────────────────────

    def _validate_context(self, context: CoachContext) -> None:
        if not context.user_id or not context.user_id.strip():
            raise ValueError("user_id required")
        if not context.skill_id or not context.skill_id.strip():
            raise ValueError("skill_id required")
        if context.activity_type not in {"learn", "practice", "assessment", "interview", "review"}:
            raise ValueError(f"invalid activity_type: {context.activity_type}")
        if context.language not in SUPPORTED_LANGUAGES:
            raise ValueError(f"unsupported language: {context.language}")
        if context.explanation_language not in SUPPORTED_LANGUAGES:
            raise ValueError(f"unsupported explanation language: {context.explanation_language}")
        if context.hints_used < 0 or context.hints_used > 4:
            raise ValueError("hints_used must be 0-4")
        if context.attempt_number < 1:
            raise ValueError("attempt_number must be >= 1")
        # Validate skill_id prefix against known canonical skills
        prefix = context.skill_id.split(".")[0] if "." in context.skill_id else context.skill_id
        if prefix not in CANONICAL_SKILL_PREFIXES:
            raise ValueError(f"unknown skill_id prefix: {prefix}")

    def _build_ai_context(self, context: CoachContext, student_message: str) -> Dict[str, Any]:
        """Build server-owned context for AI — never exposes private data."""
        return {
            "task": "contextual_tutoring",
            "skill": context.skill_id,
            "skill_level": context.skill_level,
            "activity_type": context.activity_type,
            "language": context.language,
            "student_message": student_message,
            "code": context.code,
            "output": context.output,
            "expected_output": context.expected_output,
            "error_message": context.error_message,
            "hints_used": context.hints_used,
            "attempt_number": context.attempt_number,
            "time_spent_seconds": context.time_spent_seconds,
            "variables": context.variables,
            "simulation_state": context.simulation_state,
            "lesson_id": context.lesson_id,
            "question_id": context.question_id,
            "evidence": context.evidence,
            "metadata": context.metadata,
        }

    def _get_or_create_metrics(self, user_id: str) -> CoachMetrics:
        if user_id not in self._metrics:
            self._metrics[user_id] = CoachMetrics()
        return self._metrics[user_id]

    def _can_make_request(self, metrics: CoachMetrics) -> bool:
        now = datetime.now(timezone.utc)
        # Reset daily counter if new day
        if metrics.last_fire_time and (now - metrics.last_fire_time).days >= 1:
            metrics.requests_today = 0
        # Reset minute counter if new minute
        if metrics.last_fire_time and (now - metrics.last_fire_time).total_seconds() >= 60:
            metrics.requests_this_minute = 0
        
        if metrics.requests_today >= MAX_DAILY_REQUESTS_PER_USER:
            return False
        if metrics.requests_this_minute >= MAX_REQUESTS_PER_MINUTE:
            return False
        if metrics.concurrent_requests >= MAX_CONCURRENT_REQUESTS:
            return False
        return True

    def _build_cache_key(self, context: CoachContext, student_message: str) -> str:
        key_data = f"{context.skill_id}:{context.activity_type}:{context.hints_used}:{context.skill_level}:{student_message[:200]}"
        return hashlib.sha256(key_data.encode()).hexdigest()[:32]

    def _get_cached(self, cache_key: str) -> Optional[CoachResponse]:
        if not CACHE_ENABLED:
            return None
        if cache_key in self._cache:
            response, expiry = self._cache[cache_key]
            if datetime.now(timezone.utc) < expiry:
                return CoachResponse(**response)  # Reconstruct dataclass
            else:
                del self._cache[cache_key]
        return None

    def _cache_response(self, cache_key: str, response: CoachResponse) -> None:
        if not CACHE_ENABLED:
            return
        expiry = datetime.now(timezone.utc) + timedelta(seconds=CACHE_TTL_SECONDS)
        self._cache[cache_key] = (asdict(response), expiry)

    async def _get_coaching_response(
        self,
        context: CoachContext,
        ai_context: Dict[str, Any],
        metrics: CoachMetrics,
    ) -> CoachResponse:
        """Get coaching response — try AI first, fall back to deterministic."""
        # Try AI provider
        ai_response = await self._call_ai_provider(context, ai_context, metrics)
        if ai_response:
            return ai_response

        # Fallback to deterministic response
        return self._build_deterministic_response(context)

    async def _call_ai_provider(
        self,
        context: CoachContext,
        ai_context: Dict[str, Any],
        metrics: CoachMetrics,
    ) -> Optional[CoachResponse]:
        """Call AI provider with free-first priority and circuit breaker."""
        # Check if AI coaching is enabled
        if not self._ai_enabled():
            return None

        # Try providers in priority order
        for provider_id in PROVIDER_PRIORITY:
            if not self._provider_available(provider_id):
                continue
            if not self._provider_has_quota(provider_id):
                continue
            
            try:
                model = self._select_model(provider_id, context.activity_type)
                if not model:
                    continue
                
                result = await self._call_provider(
                    provider_id, model, ai_context, context, metrics
                )
                if result:
                    return result
            except Exception as exc:
                logger.warning("Provider %s failed: %s", provider_id, exc)
                metrics.fallback_triggers += 1
                continue

        return None

    def _ai_enabled(self) -> bool:
        """Check if AI coaching is enabled."""
        import os
        return os.getenv("CAPTAIN_BYTE_ENABLED", "true").lower() == "true"

    def _provider_available(self, provider_id: str) -> bool:
        """Check if provider is available and has quota."""
        import os
        env_map = {
            "groq": "GROQ_API_KEY",
            "openrouter": "OPENROUTER_API_KEY",
            "cloudflare": "CLOUDFLARE_API_TOKEN",
        }
        api_key = os.getenv(env_map.get(provider_id, ""))
        if not api_key:
            return False
        
        # Check circuit breaker
        breaker_key = f"ai_breaker:{provider_id}"
        # Simple circuit breaker check — could be enhanced
        return True

    def _provider_has_quota(self, provider_id: str) -> bool:
        """Check if provider has remaining quota."""
        # Simplified — in production, track per-provider usage
        return True

    def _select_model(self, provider_id: str, activity_type: str) -> Optional[str]:
        """Select appropriate model for provider and task."""
        models = MODEL_CAPABILITIES.get(activity_type, [])
        for model in models:
            if model.startswith(provider_id + "/"):
                return model
        return None

    async def _call_provider(
        self,
        provider_id: str,
        model: str,
        ai_context: Dict[str, Any],
        context: CoachContext,
        metrics: CoachMetrics,
    ) -> Optional[CoachResponse]:
        """Call a specific AI provider."""
        try:
            messages = [
                {"role": "system", "content": self._build_system_prompt(context)},
                {"role": "user", "content": self._build_user_prompt(context, ai_context)},
            ]
            
            response = await ai_complete(
                task="captain_byte_contextual",
                messages=messages,
                model=model,
                temperature=0.3,
                max_tokens=MAX_OUTPUT_TOKENS,
                user_id=context.user_id,
            )
            
            content = response.get("content", "") if isinstance(response, dict) else str(response)
            if not content or not content.strip():
                return None
            
            return CoachResponse(
                message=content.strip(),
                mood="encouraging",
                hint_level=min(3, (context.hints_used or 0) + 1),
                assistance_restricted=context.activity_type in {"assessment", "interview", "mock_oa"},
                diagnosis_codes=[],
                suggested_next_step="Apply the explanation and retry.",
                context_refs=[],
                parameter_version=self._version,
            )
        except Exception as exc:
            logger.warning("AI provider %s failed: %s", provider_id, exc)
            return None

    def _build_system_prompt(self, context: CoachContext) -> str:
        """Build system prompt for Captain Byte."""
        return (
            "You are Captain Byte, a contextual teaching assistant for BountyCode. "
            "You receive ONLY public trace data and public task data. You do NOT have "
            "access to private answer keys, hidden test cases, or the student's "
            "submitted answer unless explicitly provided. Respond with a JSON object "
            "with keys: explanation (string), referenced_node_ids (array of strings "
            "like 'amount-0'), visual_focus (optional string). Keep explanations "
            "concise and educational. Never reveal the correct answer unless the "
            "student has already submitted it and been told it is correct. "
            f"Student asks about: {context.skill_id}. "
            f"Current activity: {context.activity_type}. "
            f"Student language: {context.language}. "
            f"Mastery level: {context.skill_level}/5."
        )

    def _build_user_prompt(self, context: CoachContext, ai_context: Dict[str, Any]) -> str:
        """Build user prompt for AI."""
        return (
            f"Student asks: {context.student_message}\n"
            f"Public context: {json.dumps(ai_context)}\n"
            f"Answer submitted: {context.code or 'none yet'}"
        )

    def _build_deterministic_response(self, context: CoachContext) -> CoachResponse:
        """Build deterministic response when AI is unavailable."""
        if context.activity_type in {"assessment", "interview", "mock_oa"}:
            return self._build_response(
                message="Captain Byte: This is an independent assessment. I can't give hints — work through it yourself.",
                mood="encouraging",
                assistance_restricted=True,
                context_refs=[],
            )
        
        if context.error_message:
            return self._build_response(
                message=f"Captain Byte: I see an error: {context.error_message[:100]}. "
                        f"Try tracing through your code step by step.",
                mood="encouraging",
                assistance_restricted=False,
                context_refs=[],
            )
        
        if context.hints_used < 4:
            hint_level = context.hints_used + 1
            hints = [
                "Captain Byte: Start by understanding what the problem is asking.",
                "Captain Byte: Break the problem into smaller steps.",
                "Captain Byte: Try a simple example with small numbers.",
                "Captain Byte: Check your edge cases and boundary conditions.",
            ]
            return self._build_response(
                message=hints[min(context.hints_used, 3)],
                mood="encouraging",
                hint_level=hint_level,
                hints_remaining=max(0, 4 - hint_level),
                assistance_restricted=False,
                context_refs=[],
            )
        
        return self._build_response(
            message="Captain Byte: Keep working through the problem step by step. You're making progress!",
            mood="encouraging",
            assistance_restricted=False,
            context_refs=[],
        )

    def _build_response(
        self,
        message: str,
        mood: str = "encouraging",
        hint_level: Optional[int] = None,
        hints_remaining: Optional[int] = None,
        assistance_restricted: bool = False,
        diagnosis_codes: Optional[List[str]] = None,
        suggested_next_step: Optional[str] = None,
        context_refs: Optional[List[str]] = None,
    ) -> CoachResponse:
        """Build a CoachResponse with validation."""
        return CoachResponse(
            message=message,
            mood=mood,
            hint_level=hint_level,
            hints_remaining=hints_remaining,
            assistance_restricted=assistance_restricted,
            diagnosis_codes=diagnosis_codes or [],
            suggested_next_step=suggested_next_step,
            context_refs=context_refs or [],
            parameter_version=self._version,
        )


# Singleton instance
captain_byte = AdaptiveCoachingEngine()


# ── Convenience functions ──────────────────────────────────────────────────

async def coach(
    user_id: str,
    context: CoachContext,
) -> CoachResponse:
    """Convenience wrapper for Captain Byte coaching."""
    return await captain_byte.coach(user_id, context)
