"""Pure scheduling kernel for the existing DailyPlanner, not a second service.

No DB writes, grading, AI calls, or content generation. All input must come
from authenticated server repositories. Uses the existing score_action policy
via dependency injection. Policy values are uncalibrated heuristics.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from datetime import date
from math import isfinite
from typing import Callable, Mapping, Any, Iterable

POLICY_VERSION = "daily-schedule-v4-retention"
PARALLEL_POLICY_VERSION = "daily-schedule-v5-parallel-preview"
KINDS = frozenset({"diagnostic", "lesson", "practice", "review", "repair", "retest", "assessment", "mock_oa", "interview", "transfer"})
LANGUAGES = frozenset({"c", "cpp", "python", "java"})


def unit(value: float, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value) or not 0 <= value <= 1:
        raise ValueError(f"invalid {name}: expected finite number in [0,1]")
    return float(value)


def minutes(value: int, name: str, *, allow_zero: bool = False) -> int:
    if type(value) is not int or value < (0 if allow_zero else 1):
        raise ValueError(f"invalid {name}: expected integer minutes")
    return value


@dataclass(frozen=True)
class SkillEvidence:
    mastery_probability: float | None  # None means unknown, not zero.
    independent_observations: int

    def __post_init__(self):
        if self.mastery_probability is not None:
            unit(self.mastery_probability, "mastery_probability")
        minutes(self.independent_observations, "independent_observations", allow_zero=True)
        if self.mastery_probability is not None and self.independent_observations == 0:
            raise ValueError("mastery requires independent evidence; use None for unknown")


@dataclass(frozen=True)
class Target:
    company_id: str
    role_id: str
    deadline: date | None
    skill_weights: Mapping[str, float]  # from a verified company/role blueprint
    priority: float = 1.0

    def __post_init__(self):
        if not self.company_id or not self.role_id or not self.skill_weights:
            raise ValueError("target requires a company, role and nonempty blueprint")
        unit(self.priority, "target priority")
        for value in self.skill_weights.values():
            unit(value, "blueprint weight")
        if not any(self.skill_weights.values()):
            raise ValueError("blueprint must have positive weight")


@dataclass(frozen=True)
class Candidate:
    action_id: str
    skill_id: str
    domain: str
    kind: str
    content_id: str
    content_version: str
    estimated_minutes: int
    trust_status: str
    serving_status: str
    prerequisites_met: bool
    available: bool
    quality: float
    difficulty_fit: float
    novelty: float = 1.0
    dependency_importance: float = 0.5
    retention_urgency: float = 0.0
    repair_urgency: float = 0.0
    language: str | None = None
    # Actual server-owned due review / repair / retest identity, not a label.
    obligation_id: str | None = None
    curriculum_priority: float = 0.0
    prerequisite_mapping_known: bool = True

    def __post_init__(self):
        if not all((self.action_id, self.skill_id, self.domain, self.content_id, self.content_version)) or self.kind not in KINDS:
            raise ValueError("candidate requires a concrete versioned activity and valid kind")
        minutes(self.estimated_minutes, "estimated_minutes")
        for key in ("quality", "difficulty_fit", "novelty", "dependency_importance", "retention_urgency", "repair_urgency", "curriculum_priority"):
            unit(getattr(self, key), key)
        if (type(self.prerequisites_met) is not bool or type(self.available) is not bool
                or type(self.prerequisite_mapping_known) is not bool):
            raise ValueError("eligibility flags must be bool")
        if self.language is not None and self.language not in LANGUAGES:
            raise ValueError("unsupported language")
        if self.kind in {"review", "repair", "retest"} and not self.obligation_id:
            raise ValueError("review/repair/retest requires server obligation identity")

    @property
    def content_key(self) -> str:
        # Globally namespaced canonical content identity, independent of activity kind.
        return self.content_id


@dataclass(frozen=True)
class ExistingMission:
    action_id: str
    kind: str
    content_id: str
    domain: str
    skill_id: str
    status: str  # completed | in_progress
    accounted_minutes: int  # completed: actual; in_progress: elapsed + reserved remainder
    obligation_id: str | None = None

    def __post_init__(self):
        if self.status not in {"completed", "in_progress"} or self.kind not in KINDS or not all((self.action_id, self.content_id, self.domain, self.skill_id)):
            raise ValueError("invalid existing mission")
        minutes(self.accounted_minutes, "accounted_minutes", allow_zero=True)


@dataclass(frozen=True)
class PlanningContext:
    day: date
    budget_minutes: int
    language: str | None
    evidence: Mapping[str, SkillEvidence]
    targets: tuple[Target, ...] = ()
    existing: tuple[ExistingMission, ...] = ()
    taught_skills: frozenset[str] = frozenset()
    practiced_skills: frozenset[str] = frozenset()
    completed_content: frozenset[tuple[str, str]] = frozenset()
    general_deadline: date | None = None
    parallel_curriculum: bool = False  # explicitly opted-in placement policy
    additional_languages: tuple[str, ...] = ()

    def __post_init__(self):
        if type(self.parallel_curriculum) is not bool:
            raise ValueError("invalid parallel curriculum switch")
        minutes(self.budget_minutes, "budget_minutes", allow_zero=True)
        if self.budget_minutes > 720:
            raise ValueError("budget exceeds reference policy maximum (720 study minutes)")
        if self.language is not None and self.language not in LANGUAGES:
            raise ValueError("unsupported language")
        if len(set(self.additional_languages)) != len(self.additional_languages) or self.language in self.additional_languages or any(l not in LANGUAGES for l in self.additional_languages):
            raise ValueError("invalid additional languages")
        ids = [m.action_id for m in self.existing]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate existing mission identity")
        if sum(m.status == "in_progress" for m in self.existing) > 1:
            raise ValueError("multiple active missions require reconciliation")


@dataclass(frozen=True)
class Mission:
    action_id: str
    skill_id: str
    domain: str
    kind: str
    content_id: str
    content_version: str
    estimated_minutes: int
    obligation_id: str | None
    reason: tuple[str, ...]
    priority_score: float


@dataclass(frozen=True)
class Schedule:
    budget_minutes: int
    accounted_minutes: int
    scheduled_minutes: int
    unallocated_minutes: int
    over_budget_minutes: int
    existing: tuple[ExistingMission, ...]
    missions: tuple[Mission, ...]
    next_action_id: str | None
    excluded: Mapping[str, str] = field(default_factory=dict)
    policy_version: str = POLICY_VERSION


def _target_fit(skill: str, context: PlanningContext) -> tuple[float, float, str | None]:
    """Best applicable target, urgency rises toward deadline; no fake deadline."""
    if not context.targets:
        return 0.5, 0.0, None
    best = (0.0, 0.0, None)
    for target in sorted(context.targets, key=lambda t: (t.company_id, t.role_id)):
        weight = target.skill_weights.get(skill, 0.0) * target.priority
        # Passed deadlines are not treated as upcoming events.
        days = (target.deadline - context.day).days if target.deadline else None
        urgency = 1 / (1 + days / 14) if days is not None and days >= 0 else 0.0
        if weight > 0 and weight * (1 + urgency) > best[0] * (1 + best[1]):
            best = (weight, urgency, f"{target.company_id}/{target.role_id}")
    return best


def _policy_input(c: Candidate, ctx: PlanningContext) -> tuple[dict[str, Any], tuple[str, ...], float]:
    ev = ctx.evidence.get(c.skill_id)
    known = ev is not None and ev.mastery_probability is not None
    mastery = ev.mastery_probability if known else None
    relevance, urgency, target = _target_fit(c.skill_id, ctx)
    if ctx.general_deadline is not None and ctx.general_deadline >= ctx.day:
        urgency = max(urgency, 1 / (1 + (ctx.general_deadline - ctx.day).days / 14))
    uncertainty = 1 / (1 + ev.independent_observations / 4) if known else 1.0
    gap = 1 - mastery if known else 0.5  # prior for ranking only, never displayed as mastery
    factors = {"diagnostic": 0.05, "lesson": 0.85, "practice": 0.7, "review": 0.35,
               "repair": 0.9, "retest": 0.2, "assessment": 0.15, "mock_oa": 0.2,
               "interview": 0.3, "transfer": 0.45}
    gain = gap * factors[c.kind]
    if c.kind in {"assessment", "mock_oa", "interview", "transfer"} and known:
        gain = max(gain, 0.15 * mastery)  # value of demonstrating application, not a calibrated gain
    diagnostic_value = uncertainty if c.kind == "diagnostic" else uncertainty * 0.15
    reasons = []
    if not known:
        reasons.append("Independent evidence is insufficient; establish understanding.")
    else:
        reasons.append(f"Current mastery estimate: {mastery:.0%} (not placement readiness).")
    if target:
        reasons.append(f"Relevant to {target}.")
    if ctx.general_deadline and ctx.general_deadline >= ctx.day:
        reasons.append(f"Preparation goal: {ctx.general_deadline.isoformat()}.")
    if c.kind in {"repair", "retest"}:
        reasons.append("Open remediation obligation.")
    if c.kind == "review":
        reasons.append("Scheduled retention review.")
    if c.kind == "assessment" and c.retention_urgency > 0:
        reasons.append("A recorded retention review is due; retrieve the skill on a fresh question.")
    if c.kind == "assessment" and c.repair_urgency > 0:
        reasons.append("An open repair exists for this skill; a fresh check provides evidence, not verified repair closure.")
    return ({"action_id": c.action_id, "skill_id": c.skill_id, "kind": c.kind,
             "available": True, "estimated_minutes": c.estimated_minutes,
             "prerequisites_met": c.prerequisites_met, "expected_mastery_gain": gain,
             "goal_relevance": relevance, "dependency_importance": c.dependency_importance,
             "retention_urgency": c.retention_urgency, "uncertainty_reduction": diagnostic_value,
             "content_quality": c.quality, "difficulty_fit": c.difficulty_fit,
             "novelty": c.novelty, "fatigue_penalty": 0.0}, tuple(reasons), urgency)


def content_block_reason(c: Candidate, *, known: bool, language: str,
                         additional_languages=(), taught_skills=(), completed_content=()):
    """Common content eligibility for scheduling and read-only browsing.

    Budget, existing reservations, scoring and ranking remain the planner's
    responsibility; a company lens cannot override graph/evidence gates.
    """
    if c.trust_status.upper() != "TRUSTED" or c.serving_status.upper() != "PUBLISHED":
        return "not_trusted_and_published"
    if not c.available:
        return "unavailable"
    if not c.prerequisite_mapping_known:
        return "prerequisite_mapping_unknown"
    if not c.prerequisites_met and c.kind != "diagnostic":
        return "prerequisites_not_met"
    if c.language is not None and c.language not in (language, *additional_languages):
        return "language_mismatch"
    if c.kind in {"lesson", "practice"} and (c.content_id, c.content_version) in completed_content:
        return "formative_activity_finished"
    if (not known and c.kind not in {"diagnostic", "lesson", "review", "repair", "retest"}
            and not (c.kind in {"practice", "assessment"} and c.skill_id in taught_skills)):
        return "independent_evidence_missing"
    return None


def requires_guided_practice(c, *, known, practice_ready, practiced_skills):
    return (c.kind == "assessment" and not known and c.skill_id in practice_ready
            and c.skill_id not in practiced_skills)


def eligible_pool(context: PlanningContext, candidates: Iterable[Candidate], *, score_action):
    """Shared first-pass canonical eligibility and uncalibrated utility.

    Both serving and research policies consume this pool. Sequence-specific
    restrictions still apply after selection. No new eligibility authority.
    """
    items = list(candidates)
    if len({c.action_id for c in items}) != len(items):
        raise ValueError("duplicate candidate action_id")
    used_ids = {m.action_id for m in context.existing}
    used_content = {m.content_id for m in context.existing}
    used_obligations = {m.obligation_id for m in context.existing if m.obligation_id}
    domain_counts = Counter(m.domain for m in context.existing)
    skill_counts = Counter(m.skill_id for m in context.existing)
    accounted = sum(m.accounted_minutes for m in context.existing)
    remaining = max(0, context.budget_minutes - accounted)
    excluded: dict[str, str] = {}
    pool = []
    for c in items:
        ev = context.evidence.get(c.skill_id)
        known = ev is not None and ev.mastery_probability is not None
        reason = None
        if c.action_id in used_ids or c.content_key in used_content or (c.obligation_id and c.obligation_id in used_obligations):
            reason = "already_accounted"
        else:
            reason = content_block_reason(c, known=known, language=context.language,
                additional_languages=context.additional_languages, taught_skills=context.taught_skills,
                completed_content=context.completed_content)
            if reason is None and c.estimated_minutes > remaining:
                reason = "exceeds_remaining_budget"
        if reason:
            excluded[c.action_id] = reason
            continue
        inputs, reasons, urgency = _policy_input(c, context)
        try:
            result = score_action(inputs, time_budget_minutes=remaining)
        except ValueError as exc:
            excluded[c.action_id] = f"scorer_rejected:{exc}"
            continue
        base = result["score"]
        if c.kind in {"lesson", "practice"} and c.curriculum_priority:
            base *= 1 + 0.18 * c.curriculum_priority
            reasons = (*reasons, "Canonical curriculum sequence preference.")
        if isinstance(base, bool) or not isinstance(base, (int, float)) or not isfinite(base) or base < 0:
            raise ValueError("canonical scorer returned invalid score")
        # Deadline/obligation urgency is explicit policy, not an AI prediction.
        obligation = max(c.repair_urgency, c.retention_urgency) if c.kind == "assessment" else c.repair_urgency if c.kind in {"repair", "retest"} else c.retention_urgency if c.kind == "review" else 0.0
        # Floor the effective duration for ranking (not budget accounting):
        # a flood of tiny activities must not outrank coherent instruction.
        utility = (base * (1 + urgency) + 0.10 * obligation / c.estimated_minutes) * min(1., c.estimated_minutes / 15)
        if utility <= 0:
            excluded[c.action_id] = "no_positive_utility"
            continue
        pool.append((c, utility, reasons, obligation))

    # First formative practice precedes the first independent check when
    # a feasible practice release exists. No speculative completion.
    practice_ready = {c.skill_id for c, *_ in pool if c.kind == "practice"}
    filtered = []
    for c, utility, reasons, obligation in pool:
        ev = context.evidence.get(c.skill_id)
        known = ev is not None and ev.mastery_probability is not None
        if requires_guided_practice(c, known=known, practice_ready=practice_ready, practiced_skills=context.practiced_skills):
            excluded[c.action_id] = "guided_practice_first"
            continue
        filtered.append((c, utility, reasons, obligation))
    pool = filtered

    return pool, excluded


def curriculum_lane(domain: str) -> str:
    """Presentation/ranking groups only; never a new skill taxonomy."""
    root = domain.split(".", 1)[0]
    if root in {"aptitude", "quant", "quantitative", "reasoning", "logical_reasoning", "verbal", "verbal_ability", "data_interpretation"}:
        return "cognitive"
    if root in {"sql", "dbms", "cs", "cs_fundamentals", "os", "networking", "cn", "git", "software_engineering", "system_design", "projects", "interview", "behavioral"}:
        return "support"
    if root in {"computational_thinking", "pseudocode", "coding", "programming", "c", "cpp", "python", "java", "dsa", "debugging", "oop"}:
        return "technical"
    return "other"


def _parallel_multiplier(c: Candidate, lane_minutes: Counter, learning_minutes: int) -> float:
    # Soft breadth preference, not a quota: only eligible activities are ranked.
    # No pressure to split a coherent task, fabricate an item, or delay due repair.
    if c.kind in {"review", "repair", "retest", "diagnostic", "assessment", "mock_oa", "transfer"}:
        return 1.0
    lane = curriculum_lane(c.domain)
    share = {"technical": .55, "cognitive": .30, "support": .15}.get(lane)
    if share is None:
        return 1.0
    if learning_minutes < 15:
        return 1.10 if lane == "technical" else 1.0
    coverage = lane_minutes[lane] / learning_minutes
    return 1.30 if coverage < share / 2 else .75 if coverage > share + .15 else 1.0


def schedule_day(context: PlanningContext, candidates: Iterable[Candidate], *,
                 score_action: Callable[..., Mapping[str, Any]]) -> Schedule:
    """Select concrete missions within remaining budget, reusing canonical scorer.

    Replan only unstarted missions. No optimistic mastery/prerequisite updates.
    Greedy marginal utility with diversity penalties; not globally optimal.
    No fabricated filler if eligible content runs out. No arbitrary task cap.
    """
    pool, excluded = eligible_pool(context, candidates, score_action=score_action)
    used_content = {m.content_id for m in context.existing}
    used_obligations = {m.obligation_id for m in context.existing if m.obligation_id}
    domain_counts = Counter(m.domain for m in context.existing)
    skill_counts = Counter(m.skill_id for m in context.existing)
    accounted = sum(m.accounted_minutes for m in context.existing)
    remaining = max(0, context.budget_minutes - accounted)

    missions: list[Mission] = []
    new_teaching_skills = set()
    focus_skill = context.existing[-1].skill_id if context.existing else None
    focus_run = 0
    parallel = context.parallel_curriculum and context.budget_minutes >= 45
    lane_minutes = Counter()
    for mission in context.existing:
        if mission.kind in {"lesson", "practice", "interview"}:
            lane_minutes[curriculum_lane(mission.domain)] += mission.accounted_minutes
    learning_minutes = sum(lane_minutes.values())
    while pool and remaining > 0:
        eligible = []
        for c, utility, reasons, obligation in pool:
            if c.content_key in used_content or (c.obligation_id and c.obligation_id in used_obligations):
                excluded[c.action_id] = "duplicate_activity_or_obligation"
            elif (c.kind == "lesson" and c.skill_id in new_teaching_skills and
                  (context.evidence.get(c.skill_id) is None or context.evidence[c.skill_id].mastery_probability is None)):
                excluded[c.action_id] = "await_formative_progress"
            elif c.estimated_minutes > remaining:
                excluded[c.action_id] = "exceeds_remaining_budget"
            else:
                # Favor short coherent application blocks without inventing learning evidence.
                # Urgent obligations retain priority; repeated drills still have diminishing returns.
                continuation = c.skill_id == focus_skill and c.kind in {"practice", "assessment", "transfer"} and focus_run < 2
                marginal = utility * (1.35 if continuation else 1.0) / (1 + 0.18 * domain_counts[c.domain] + 0.55 * skill_counts[c.skill_id])
                if parallel and not continuation and obligation == 0:
                    factor = _parallel_multiplier(c, lane_minutes, learning_minutes)
                    marginal *= factor
                    if factor > 1 and learning_minutes >= 15:
                        reasons = (*reasons, "Balance today's preparation across eligible skill areas.")
                if continuation:
                    reasons = (*reasons, "Continue the same skill while the context is fresh.")
                eligible.append((c, utility, reasons, obligation, marginal))
        if not eligible:
            break
        def priority(item):
            c = item[0]
            ev = context.evidence.get(c.skill_id)
            unknown = ev is None or ev.mastery_probability is None
            followup = unknown and c.skill_id in context.taught_skills and c.kind in {"practice", "assessment"}
            # A practiced skill is ready for its first independent observation.
            phase = 2 if followup and c.kind == "assessment" and c.skill_id in context.practiced_skills else 1 if followup else 0
            return (-int(item[3] >= 0.8), -phase, -round(item[4], 7), -c.estimated_minutes, c.action_id)
        eligible.sort(key=priority)
        c, utility, reasons, obligation, marginal = eligible[0]
        missions.append(Mission(c.action_id, c.skill_id, c.domain, c.kind, c.content_id,
                                c.content_version, c.estimated_minutes, c.obligation_id, reasons, round(marginal, 10)))
        remaining -= c.estimated_minutes
        focus_run = focus_run + 1 if c.skill_id == focus_skill else 1
        focus_skill = c.skill_id
        if c.kind == "lesson":
            new_teaching_skills.add(c.skill_id)
        if c.kind in {"lesson", "practice", "interview"}:
            lane_minutes[curriculum_lane(c.domain)] += c.estimated_minutes
            learning_minutes += c.estimated_minutes
        domain_counts[c.domain] += 1
        skill_counts[c.skill_id] += 1
        used_content.add(c.content_key)
        if c.obligation_id:
            used_obligations.add(c.obligation_id)
        pool = [x[:4] for x in eligible[1:]]
    active = next((m.action_id for m in context.existing if m.status == "in_progress"), None)
    return Schedule(context.budget_minutes, accounted, sum(m.estimated_minutes for m in missions),
                    remaining, max(0, accounted - context.budget_minutes), context.existing,
                    tuple(missions), active or (missions[0].action_id if missions else None), excluded,
                    PARALLEL_POLICY_VERSION if parallel else POLICY_VERSION)
