"""Daily planning and timetable system.

Generates daily study sessions using the adaptive scheduling kernel
(preparation_schedule.schedule_day) with the existing canonical scorer
(adaptive_action_planner.score_action), wired through the package's
candidate_catalog adapter (CatalogRecord → build_candidates → plan_from_snapshot).

Replaces the fixed-percentage balance template loop with evidence-based,
deadline-aware activity selection. Reuses existing scoring, learner state,
and content infrastructure.

Backward-compatible: DailyPlan/DailyTask dataclasses and get_daily_plan()
dict format are unchanged.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field, replace
from datetime import date, timedelta, datetime, timezone
from zoneinfo import ZoneInfo
from collections import Counter
from typing import Any, Dict, List, Optional
from uuid import UUID
import logging
import os
import asyncio
import time

from app.database import get_session_factory, AsyncSession
from app.models.identity import User, UserProfile
from app.services.skill_assessment import get_user_skills
from app.services.candidate_catalog import (
    CatalogRecord,
    plan_from_snapshot,
)
from app.services.preparation_schedule import Target, ExistingMission
from app.services.adaptive_action_planner import score_action
from app.services.learning_preference_fit import preference_fit
from app.data.company_blueprints import get_blueprint
from app.content.curriculum.registry import LESSON_REGISTRY, LESSON_SLUGS, get_lesson_dict
from app.content.curriculum_quarantine import is_servable
from app.content.lesson_access import lesson_available, lesson_skill_id
from app.content.lesson_player_adapter import adapt_for_lesson_player
from app.services.skill_taxonomy import is_canonical, all_canonical_ids, graph_skill_id
from app.services.question_store import find as released_questions
from app.services.released_assessment import catalog as assessment_catalog
from app.models.learning import Skill, LearningSession, ReviewCard, RepairMission
from app.services.learning_continuity import completed_checks, check_priority, CHECK_VERSION, adaptive_difficulty
from app.services.formative_progress import project_history, STATE as FORMATIVE_LESSON_STATE
from sqlalchemy import select
from app.services.prerequisite_graph import SKILL_PREREQUISITES
from app.services.daily_budget import saved_budget

logger = logging.getLogger(__name__)

# ─── Daily balance templates by student stage (kept for backward compat) ──

DAILY_BALANCE: Dict[str, Dict[str, float]] = {
    "absolute_beginner": {
        "new_learning": 0.45,
        "practical_application": 0.30,
        "dsa": 0.00,
        "aptitude": 0.00,
        "reasoning": 0.00,
        "core_cs": 0.00,
        "verbal": 0.00,
        "revision": 0.15,
        "projects": 0.10,
    },
    "beginner_plus": {
        "new_learning": 0.35,
        "practical_application": 0.30,
        "dsa": 0.10,
        "aptitude": 0.05,
        "reasoning": 0.00,
        "core_cs": 0.00,
        "verbal": 0.00,
        "revision": 0.15,
        "projects": 0.05,
    },
    "intermediate": {
        "new_learning": 0.25,
        "practical_application": 0.25,
        "dsa": 0.20,
        "aptitude": 0.10,
        "reasoning": 0.05,
        "core_cs": 0.05,
        "verbal": 0.00,
        "revision": 0.10,
        "projects": 0.00,
    },
    "placement_focused": {
        "new_learning": 0.15,
        "practical_application": 0.15,
        "dsa": 0.25,
        "aptitude": 0.15,
        "reasoning": 0.10,
        "core_cs": 0.05,
        "verbal": 0.05,
        "revision": 0.10,
        "projects": 0.00,
    },
}

MAX_DAILY_TASKS = 6
MIN_TASK_MINUTES = 10

# Company competency → skill domain mapping for blueprint weight distribution
_COMPETENCY_DOMAINS = {
    "quantitative_aptitude": "aptitude",
    "verbal_ability": "verbal",
    "reasoning_ability": "reasoning",
    "problem_solving": "programming",
    "coding": "programming",
    "analytical_reasoning": "reasoning",
    "technical_fundamentals": "core_cs",
}


@dataclass
class DailyTask:
    """A single task in the daily plan."""
    id: str
    type: str  # lesson | practice | review | repair | assessment | project
    title: str
    description: str
    reason: str
    estimated_minutes: int
    skill_id: Optional[str] = None
    question_id: Optional[str] = None
    to: Optional[str] = None  # navigation target
    priority: str = "medium"  # high | medium | low
    content_id: str = ""
    content_version: str = ""
    domain: str = ""
    status: str = "planned"
    session_id: Optional[str] = None


@dataclass
class DailyPlan:
    """Complete daily plan for a student."""
    user_id: str
    date: str
    total_estimated_minutes: int
    tasks: List[DailyTask]
    study_budget_minutes: int
    balance_applied: Dict[str, float]
    next_action: Optional[DailyTask] = None
    missed_days: int = 0
    catch_up_note: Optional[str] = None
    accounted_minutes: int = 0
    targets: List[dict] = field(default_factory=list)
    excluded: Dict[str, str] = field(default_factory=dict)
    eligible_catalog_count: int = 0
    revision: int = 0
    policy_version: str = "daily-schedule-v4-retention"
    resume: Optional[dict] = None
    review_obligations: List[dict] = field(default_factory=list)
    preference_revision: int = 0


class _Signal:
    """Lightweight signal wrapper for plan_from_snapshot."""
    __slots__ = ("skill_id", "mastery", "independent_count")

    def __init__(self, skill_id: str, mastery: Optional[float], independent_count: int):
        self.skill_id = skill_id
        self.mastery = mastery
        self.independent_count = independent_count


def earliest_due_by_skill(review_rows, skill_names):
    """Use the earliest owned review for each skill, independent of row order."""
    due_by_skill = {}
    for key, due in review_rows:
        name = skill_names.get(str(key))
        if name is not None and isinstance(due, datetime) and due.utcoffset() is not None and (name not in due_by_skill or due < due_by_skill[name]):
            due_by_skill[name] = due
    return due_by_skill


def active_assessment_resume(rows, checks):
    """Find the oldest owned, still-released independent encounter.

    The assessment catalog already validates the reserved version, skill and
    reviewed mapping. Never serialize the reserved prompt, family or state.
    """
    available = {(c["skill_id"], c.get("active_session_id")) for c in checks if c.get("available", 0) > 0}
    active = sorted((r for r in rows if r.state == "independent_assessment"
                     and not r.completed and ((r.simulation_states or {}).get("skill_id"), str(r.id)) in available),
                    key=lambda r: (r.created_at, str(r.id)))
    if not active:
        return None
    row = active[0]
    return {"session_id": str(row.id), "skill_id": row.simulation_states["skill_id"],
            "version": row.content_version, "kind": "independent_assessment"}


def review_obligations(due_by_skill, checks, day, *, now):
    """Expose actual review obligations even when fresh retrieval is unavailable.

    This is a read-only view, not a grade or a review completion. An ordinary
    independent check must not be represented as a verified delayed retrieval.
    """
    kinds = {c["skill_id"]: c.get("next_kind") for c in checks if c.get("available", 0) > 0}
    result = []
    valid_due = ((skill, due) for skill, due in due_by_skill.items()
                 if is_canonical(skill) and isinstance(due, datetime) and due.utcoffset() is not None)
    for skill, due in sorted(valid_due, key=lambda item: (item[1], item[0])):
        if due.astimezone(ZoneInfo("Asia/Kolkata")).date() > day:
            continue
        elapsed = due <= now
        status = ("scheduled_later" if not elapsed else
                  "retrieval_available" if kinds.get(skill) == "retention" else "retrieval_unavailable")
        result.append({"skill_id": skill, "due_at": due.isoformat(), "status": status,
                       "overdue": elapsed and due.astimezone(ZoneInfo("Asia/Kolkata")).date() < now.astimezone(ZoneInfo("Asia/Kolkata")).date()})
    return result


REFERENCE_MINUTES = 5

def reference_task(item, version, *, completed=False):
    return DailyTask(id="reference:" + item["id"], type="reference_review",
        title="Reference study: " + item["title"], description=item["id"],
        reason=("Recorded reference review; estimated time only." if completed else
                "Founder-authorized guided revision. Compare your reasoning with the source explanation; no independent grade or mastery."),
        estimated_minutes=REFERENCE_MINUTES, skill_id=item.get("canonical_skill"),
        content_id=item["id"], content_version=version, domain=item["domain"],
        status="completed" if completed else "planned")


def reference_history_tasks(rows, inventory, day):
    from app.services.curated_revision import REVISION_PREFIX, revision_version
    reviewed, completed = set(), []
    for key, version, finished in rows:
        if not key.startswith(REVISION_PREFIX):
            continue
        item_id = key[len(REVISION_PREFIX):]
        if item_id not in inventory or not version or revision_version(item_id) != version or item_id in reviewed:
            continue
        reviewed.add(item_id)
        if finished and finished.astimezone(ZoneInfo("Asia/Kolkata")).date() == day:
            completed.append(reference_task(inventory[item_id][0], version, completed=True))
    return reviewed, completed


def reference_fallback(inventory, reviewed, *, scope, language, companies, excluded, remaining, curriculum=None):
    """Separate non-graded reference activity; no release or prerequisite override."""
    from app.services.curated_revision import answer, revision_version
    if remaining < REFERENCE_MINUTES:
        return []
    pool = []
    for item, _, _ in inventory.values():
        sid = item.get("canonical_skill")
        if not sid or (scope is not None and sid not in scope):
            continue
        if item["id"] in reviewed or "reference:" + item["id"] in excluded:
            continue
        if item["languages"] and language not in item["languages"] and item["languages"] != ["sql"]:
            continue
        if item["difficulty"] not in {"easy", "beginner", "basic"} or len(item["id"]) > 220 or "/" in item["id"]:
            continue
        pool.append(item)
    pool.sort(key=lambda item: ((curriculum or {}).get(item["canonical_skill"], {}).get("rank", 999999),
                               not bool(set(item["companies"]) & companies),
                               item["domain"], item["topic"], item["id"]))
    selected, domains, used = [], set(), set()
    limit = min(MAX_DAILY_TASKS, remaining // REFERENCE_MINUTES)
    for diversify in (True, False):
        for item in pool:
            if len(selected) >= limit:
                return selected
            if item["id"] in used or (diversify and item["domain"] in domains):
                continue
            ref = answer(item["id"], language)
            if not ref or not any(ref.get(k) for k in ("answer", "explanation", "answer_key", "reference_code", "reference_implementations")):
                continue
            version = revision_version(item["id"])
            if version:
                selected.append(reference_task(item, version))
                domains.add(item["domain"])
                used.add(item["id"])
    return selected


class DailyPlanner:
    """Generates daily study plans using the adaptive scheduling kernel."""

    def __init__(self):
        self._version = "daily-planner-v2-adaptive"

    async def generate_daily_plan(
        self,
        user_id: str,
        study_budget_minutes: Optional[int] = None,
        target_date: Optional[date] = None,
        *, snapshot: Optional[dict] = None, shadow_result: Optional[dict] = None,
    ) -> DailyPlan:
        """Generate a personalized daily study plan.

        Uses plan_from_snapshot from candidate_catalog which wires
        CatalogRecord → build_candidates → schedule_day with score_action.
        """
        target_date = target_date or datetime.now(ZoneInfo('Asia/Kolkata')).date()

        snapshot = snapshot if snapshot is not None else await self.load_snapshot(user_id)
        preferences = snapshot["preferences"]
        skills = snapshot["skills"]
        signals = snapshot["signals"]
        legacy_target = snapshot["legacy_target"]

        # Target options come from the stored profile, not from the browser.
        selected = preferences.get("targets")
        if selected is None:
            selected = ([{"company_id": legacy_target[0], "role_id": legacy_target[1] or "general", "deadline": None}]
                        if legacy_target else [])
        if preferences.get("preparation_goal", "placements") != "placements":
            selected = []
        targets: List[Target] = []
        display_targets = []
        for item in selected:
            company = item["company_id"]
            role = item["role_id"]
            blueprint = get_blueprint(company)
            if not blueprint:
                continue
            deadline = date.fromisoformat(item["deadline"]) if item.get("deadline") else None
            display_targets.append({"company": blueprint.get("name", company), "role": role,
                                    "deadline": deadline.isoformat() if deadline else None})
            # Pattern-based relevance is a scheduling heuristic, not verified readiness.
            skill_weights = self._blueprint_skill_weights(blueprint, skills, role=role, company=company)
            if skill_weights and any(skill_weights.values()):
                targets.append(Target(company, role, deadline, skill_weights))

        history = project_history(snapshot.get("history", ()), snapshot["records"], day=target_date)
        existing = (*history["existing"], *completed_checks(snapshot.get("assessment_history", ()), target_date))

        # ── Budget ─────────────────────────────────────────────────────
        weekly = preferences.get("weekday_minutes")
        default_budget = weekly[target_date.weekday()] if isinstance(weekly, list) and len(weekly) == 7 and all(type(v) is int and 0 <= v <= 720 for v in weekly) else [30, 30, 30, 30, 30, 0, 0][target_date.weekday()]
        override, revision = saved_budget(snapshot.get("onboarding"), target_date)
        budget = (default_budget if override is None else override) if study_budget_minutes is None else study_budget_minutes

        reference_inventory = snapshot.get("reference_inventory", {})
        reviewed, reference_completed = reference_history_tasks(
            snapshot.get("reference_history", ()), reference_inventory, target_date)
        reference_minutes = sum(t.estimated_minutes for t in reference_completed)

        # Due reviews and repair steps use the current owned snapshot.

        # ── Language ───────────────────────────────────────────────────
        from app.services.study_horizon import selected_languages
        language, *additional_languages = selected_languages(preferences)

        # ── Catalog records: real versioned content ────────────────────
        raw_deadline = preferences.get("preparation_deadline")
        general_deadline = date.fromisoformat(raw_deadline) if raw_deadline else None
        forecast_excluded = snapshot.get("forecast_excluded", frozenset())
        from app.services.study_horizon import scope_skills
        scope = scope_skills(preferences) if general_deadline is not None or preferences.get("preparation_goal") else None
        from app.services.curriculum_sequence import sequence_for_inventory
        curriculum = snapshot.get("curriculum_sequence") or sequence_for_inventory(reference_inventory)
        records = [r for r in snapshot["records"] if r.action_id not in forecast_excluded
                   and (scope is None or r.skill_id in scope)]
        # Repairs are live obligations, not speculative future curriculum.
        if target_date == (snapshot.get("as_of") or datetime.now(timezone.utc)).astimezone(ZoneInfo("Asia/Kolkata")).date():
            for step in snapshot.get("repair_steps", ()):
                aid="repair-step:"+step["mission_id"]
                if aid in forecast_excluded:
                    continue
                records.append(CatalogRecord(action_id=aid,content_id=step["mission_id"],
                    version=step["version"],skill_id=step["skill_id"],domain=step["skill_id"].split(".",1)[0],
                    kind="repair",minutes=step["minutes"],trust="TRUSTED",publication="PUBLISHED",
                    available=True,quality=1.,difficulty_fit=1.,repair_urgency=1.,obligation_id=step["mission_id"]))
        # Due retrieval uses fresh reserved checks, not a repeated known answer.
        # An open repair raises its skill priority; this does not certify repair closure.
        prioritized = []
        for r in records:
            if r.kind == "assessment":
                due, repair = check_priority(r.skill_id, snapshot.get("due_by_skill", {}), snapshot.get("repair_skills", set()), target_date)
                r = replace(r, retention_urgency=max(due, r.retention_urgency) if r.retention_urgency else 0., repair_urgency=repair)
            if scope is not None and r.kind in {"lesson", "practice"}:
                r = replace(r, curriculum_priority=curriculum.get(r.skill_id, {}).get("priority", 0.))
            prioritized.append(r)
        records = prioritized

        # Resume a previously issued assessment before allocating new work.
        # The owned read endpoint revalidates its release on every use.
        now = snapshot.get("as_of") or datetime.now(timezone.utc)
        is_today = target_date == now.astimezone(ZoneInfo("Asia/Kolkata")).date()
        checks = snapshot.get("assessment_catalog", ())
        resume = active_assessment_resume(snapshot.get("assessment_history", ()), checks) if is_today else None
        resume_task = None
        if resume:
            available_minutes = budget - reference_minutes - sum(m.accounted_minutes for m in existing)
            # A rest day remains a rest day; expose the resume affordance but
            # do not schedule it outside the learner's remaining time.
            if available_minutes >= 5:
                sid = resume["skill_id"]
                resume_task = DailyTask(id="resume:" + resume["session_id"], type="assessment",
                    title="Resume independent check: " + sid, description="Continue the reserved encounter",
                    reason="An independent assessment is already in progress.",
                    estimated_minutes=5, skill_id=sid, domain=sid.split(".", 1)[0],
                    content_id="assessment:" + sid, content_version=CHECK_VERSION,
                    priority="high", to=f"/prepare/assessment/{sid}", session_id=resume["session_id"])
            records = [r for r in records if r.action_id != "assessment_" + resume["skill_id"]]
        resume_minutes = resume_task.estimated_minutes if resume_task else 0

        # ── Canonical persisted mastery levels, distinct from BKT ───────
        mastery_levels = self._mastery_levels(skills)

        # ── Schedule via package adapter ───────────────────────────────
        schedule = plan_from_snapshot(
            day=target_date,
            budget_minutes=max(0, budget - reference_minutes - resume_minutes),
            language=language,
            signals=signals,
            targets=targets,
            existing=existing,
            records=records,
            mastery_levels=mastery_levels,
            score_action=score_action,
            taught_skills=history["taught_skills"],
            practiced_skills=history["practiced_skills"],
            completed_content=history["completed_content"],
            general_deadline=general_deadline,
            additional_languages=additional_languages,
            parallel_curriculum=(preferences.get("preparation_goal") == "placements" and os.getenv("BOUNTYCODE_PARALLEL_CURRICULUM") == "1"),
            **({"shadow_result": shadow_result} if shadow_result is not None else {}),
        )

        # ── Convert Schedule → DailyPlan (backward-compatible format) ──
        by_id = {r.action_id: r for r in snapshot["records"]}
        tasks: List[DailyTask] = [DailyTask(
            id=m.action_id, type=m.kind, title=((get_lesson_dict(m.content_id) or {}).get("title", m.content_id)
                if m.kind == "lesson" else "Independent check: " + m.skill_id if m.kind == "assessment" else "Guided repair: " + m.skill_id if m.kind == "repair" else snapshot["question_titles"].get(m.content_id, "Guided practice")),
            description=m.content_id, reason="Recorded completed activity; estimated minutes only",
            estimated_minutes=m.accounted_minutes, skill_id=m.skill_id, domain=m.domain,
            content_id=m.content_id, content_version=CHECK_VERSION if m.kind == "assessment" else "cognitive-repair-v1" if m.kind == "repair" else by_id[m.action_id].version, status="completed")
            for m in existing]
        for mission in schedule.missions:
            tasks.append(DailyTask(
                id=mission.action_id,
                type=mission.kind,
                title=((get_lesson_dict(mission.content_id) or {}).get("title", mission.content_id) if mission.kind == "lesson" else ("Independent check: " + mission.skill_id if mission.kind == "assessment" else "Kestrel repair: " + mission.skill_id.replace("_"," ").replace("."," · ") if mission.kind == "repair" else snapshot["question_titles"].get(mission.content_id, "Guided practice"))),
                description=mission.content_id,
                reason="; ".join(mission.reason),
                estimated_minutes=mission.estimated_minutes,
                skill_id=mission.skill_id,
                priority="high" if mission.action_id == schedule.next_action_id else "medium",
                to=(f"/lessons/{mission.content_id}" if mission.kind == "lesson" else f"/prepare/assessment/{mission.skill_id}" if mission.kind == "assessment" else f"/prepare/practice/{mission.content_id}" if mission.kind == "practice" else f"/repair/{mission.skill_id}?mission={mission.content_id}" if mission.kind == "repair" else None),
                content_id=mission.content_id,
                content_version=mission.content_version,
                domain=mission.domain,
            ))

        next_action = None
        if schedule.next_action_id:
            for t in tasks:
                if t.id == schedule.next_action_id:
                    next_action = t
                    break

        if resume_task:
            tasks.insert(len(existing), resume_task)
            next_action = resume_task
        tasks = reference_completed + tasks
        fallback = []
        if next_action is None:
            fallback = reference_fallback(reference_inventory, reviewed, scope=scope,
                language=language, companies={item["company_id"] for item in selected},
                excluded=forecast_excluded, curriculum=curriculum if scope is not None else None,
                remaining=max(0, budget-reference_minutes-schedule.accounted_minutes-schedule.scheduled_minutes))
            if fallback:
                tasks.extend(fallback)
                next_action = fallback[0]

        return DailyPlan(
            user_id=user_id,
            date=target_date.isoformat(),
            total_estimated_minutes=resume_minutes + schedule.scheduled_minutes + sum(t.estimated_minutes for t in fallback),
            tasks=tasks,
            study_budget_minutes=budget,
            balance_applied={},
            next_action=next_action,
            missed_days=0,
            catch_up_note=None,
            accounted_minutes=schedule.accounted_minutes + reference_minutes,
            targets=display_targets,
            excluded=dict(schedule.excluded),
            eligible_catalog_count=len(records),
            revision=revision,
            policy_version=schedule.policy_version,
            resume=resume,
            preference_revision=preferences.get("revision", 0),
            review_obligations=review_obligations(snapshot.get("due_by_skill", {}), checks, target_date, now=now),

        )

    async def load_snapshot(self, user_id: str) -> dict:
        """One database/evidence snapshot for all seven forecast days."""
        # ── Server-owned user context ──────────────────────────────────
        started = time.perf_counter()
        uid = UUID(user_id)
        async with get_session_factory()() as session:
            row = (await session.execute(select(User.onboarding, UserProfile.target_company, UserProfile.target_role)
                .outerjoin(UserProfile, UserProfile.user_id == User.id).where(User.id == uid))).one_or_none()
            if row is None:
                raise ValueError(f"user_not_found: {user_id}")
            onboarding = dict(row[0] or {})
            preferences = onboarding.get("preparation_preferences_v1") or {}
            legacy_target = (row[1], row[2]) if row[1] else None
            # The user was resolved above; reuse the same DB connection.
            skills = await get_user_skills(user_id, session=session)

        # ── Evidence: BKT skill mastery from PostgreSQL ────────────────
        # Use the canonical skill name, not its PostgreSQL UUID, for the graph.
        skills = [{**s, "skill_id": s["name"], "domain": s["name"].split(".", 1)[0]}
                  for s in skills if is_canonical(s.get("name", ""))]
        signals: List[_Signal] = []
        for s in skills:
            mp = s.get("mastery_probability")
            if s.get("status") == "insufficient_evidence":
                mp = None  # unknown, not zero
            signals.append(_Signal(
                skill_id=s["skill_id"],
                mastery=mp,
                independent_count=int(s.get("distinct_questions", 0)),
            ))


        records = self._build_catalog_records(skills, preferences=preferences)
        # One release snapshot per request, not per forecast day. Only installed skills can collect evidence.
        async with get_session_factory()() as session:
            skill_names = {str(sid): name for sid, name in (await session.execute(
                select(Skill.id, Skill.name).where(Skill.is_active.is_(True))
            )).all()}
            installed = set(skill_names.values())
            records = [r for r in records if r.skill_id in installed]
            from sqlalchemy import or_, and_
            from app.services.curated_revision import REVISION_STATE
            formative_states = [FORMATIVE_LESSON_STATE, "formative_practice", REVISION_STATE]
            assessment_states = ["independent_assessment", "cognitive_repair_protocol"]
            history = (await session.execute(select(LearningSession).where(
                LearningSession.user_id == UUID(user_id), or_(
                    and_(LearningSession.completed.is_(True), LearningSession.state.in_(formative_states)),
                    LearningSession.state.in_(assessment_states))))).scalars().all()
            history_rows = [row for row in history if row.state in formative_states and row.state != REVISION_STATE]
            reference_history = [(row.lesson_id,row.content_version,row.completed_at) for row in history if row.state == REVISION_STATE]
            assessment_history = [row for row in history if row.state in assessment_states]
            review_rows = (await session.execute(select(ReviewCard.problem_id, ReviewCard.next_review).where(
                ReviewCard.user_id == UUID(user_id)
            ))).all()
            due_by_skill = earliest_due_by_skill(review_rows, skill_names)
            repair_skills = set((await session.execute(select(Skill.name).join(RepairMission, RepairMission.skill_id == Skill.id).where(
                RepairMission.user_id == UUID(user_id), RepairMission.status.in_(["open", "in_progress"]), Skill.is_active.is_(True)
            ))).scalars().all())
            questions = await released_questions(session=session)
            checks = await assessment_catalog(session, UUID(user_id))
            from app.services.cognitive_repair_runtime import available_repair_steps
            repair_steps = await available_repair_steps(session, UUID(user_id)) if repair_skills else []
        records.extend(self._build_question_records(questions, checks, installed, skills, preferences))
        from app.services.curated_revision import inventory
        try:
            reference_inventory, _ = await asyncio.to_thread(inventory)
        except (OSError, ValueError, TypeError, KeyError):
            logger.exception("Authorized reference inventory unavailable")
            reference_inventory = {}
        logger.info("planner.snapshot duration_ms=%.2f records=%d reference_records=%d", (time.perf_counter()-started)*1000, len(records), len(reference_inventory))
        from app.services.curriculum_sequence import sequence_for_inventory
        return {"curriculum_sequence": sequence_for_inventory(reference_inventory), "reference_inventory": reference_inventory, "reference_history": reference_history, "onboarding": onboarding, "preferences": preferences, "legacy_target": legacy_target, "skills": skills, "signals": signals, "records": records, "question_titles": {q["id"]: q["title"] for q in questions}, "questions": questions, "history": history_rows, "assessment_history": assessment_history, "due_by_skill": due_by_skill, "repair_skills": repair_skills, "repair_steps": repair_steps, "assessment_catalog": checks, "as_of": datetime.now(timezone.utc)}

    # ── Helpers ────────────────────────────────────────────────────────

    def _default_budget_from_skills(self, skills: List[dict]) -> int:
        """Default daily study budget based on assessed skills."""
        if not skills:
            return 30
        assessed = sum(1 for s in skills if s.get("status") != "insufficient_evidence")
        if assessed == 0:
            return 30
        avg = sum(s.get("mastery_probability", 0) for s in skills) / len(skills)
        if avg < 0.30:
            return 30
        if avg < 0.55:
            return 45
        if avg < 0.75:
            return 60
        return 75

    def _blueprint_skill_weights(
        self,
        blueprint: Dict[str, Any],
        skills: List[dict],
        *, role: str = "", company: str = "",
    ) -> Dict[str, float]:
        """Distribute company readiness weight across matching skill domains."""
        from app.services.company_lens import role_weights
        return role_weights(blueprint, role, company)

    def _build_catalog_records(
        self,
        skills: List[dict],
        due_reviews: List[dict] = None,
        open_repairs: List[dict] = None,
        *, preferences: Optional[dict] = None,
    ) -> List[CatalogRecord]:
        """Build CatalogRecord objects from real versioned content.

        Sources: curriculum registry lessons, due SRS reviews, open repairs.
        No placeholders — only content that exists in server-owned stores.
        """
        records: List[CatalogRecord] = []
        skill_by_id = {s["skill_id"]: s for s in skills}
        due_reviews = due_reviews or []
        open_repairs = open_repairs or []

        # Registry membership, a legacy review label, or a due obligation does not
        # establish TRUSTED + PUBLISHED. Until a versioned release resolver exists,
        # only explicitly released lessons can be scheduled. Reviews and repairs
        # must be resolved to released activities before they become candidates.
        seen = set()
        for slug in dict.fromkeys(LESSON_SLUGS):
            lesson = get_lesson_dict(slug)
            if not isinstance(lesson, dict):
                continue
            lesson_id = lesson.get("lesson_id", slug)
            if lesson_id in seen or not lesson_available(lesson, slug):
                continue
            trust = str(lesson.get("trust_status", "")).upper()
            publication = str(lesson.get("serving_status", lesson.get("publication_status", ""))).upper()
            if trust != "TRUSTED" or publication != "PUBLISHED":
                continue
            skill_id = lesson_skill_id(lesson)
            if not skill_id:
                continue
            version = lesson.get("content_version", lesson.get("version"))
            if not version:
                continue
            graph_refs, mapping_known = self._catalog_prerequisite_binding(skill_id)
            prereqs = set(graph_refs)
            authored = lesson.get("prerequisites") or []
            if not isinstance(authored, (list, tuple)):
                continue
            resolved = []
            for ref in authored:
                if not isinstance(ref, str):
                    resolved.append(None)
                    continue
                sid = graph_skill_id(ref)
                if sid is None:
                    previous = get_lesson_dict(ref)
                    if previous and lesson_available(previous, ref):
                        sid = lesson_skill_id(previous)
                resolved.append(sid)
            if None in resolved:
                continue
            prereqs.update(resolved)
            mapping_known = mapping_known and all(p in SKILL_PREREQUISITES for p in prereqs)
            if skill_id in prereqs or any(not is_canonical(p) for p in prereqs):
                continue
            minutes = lesson.get("estimated_minutes", lesson.get("est_minutes", 15))
            if type(minutes) is not int or not 1 <= minutes <= 720:
                continue
            language = lesson.get("language")
            if language is None and skill_id.split(".", 1)[0] in {"c", "cpp", "python", "java"}:
                language = skill_id.split(".", 1)[0]
            if language not in (None, "c", "cpp", "python", "java"):
                continue
            try:
                adapt_for_lesson_player(lesson, slug)
            except (TypeError, ValueError, AttributeError):
                continue
            seen.add(lesson_id)
            records.append(CatalogRecord(
                action_id=f"lesson_{lesson_id}", content_id=slug, version=str(version),
                skill_id=skill_id, domain=skill_id.split(".", 1)[0], kind="lesson",
                minutes=minutes, trust=trust, publication=publication, available=True,
                quality=0.9, difficulty_fit=adaptive_difficulty(
                    preference_fit(lesson.get("difficulty", "beginner"), skill_id.split(".", 1)[0], preferences),
                    lesson.get("difficulty", "beginner"), skill_by_id.get(skill_id)),
                prerequisites=tuple(sorted(prereqs)), language=language,
                prerequisite_mapping_known=mapping_known,
            ))
        return records

    @staticmethod
    def _catalog_prerequisite_binding(skill_id):
        """Only an explicit graph entry can certify a root; absence is unknown."""
        node = SKILL_PREREQUISITES.get(skill_id)
        if not isinstance(node, dict) or not isinstance(node.get("prerequisites"), (list, tuple)):
            return (), False
        refs = tuple(node["prerequisites"])
        if any(not isinstance(ref, str) or ref == skill_id or not is_canonical(ref) or ref not in SKILL_PREREQUISITES
               for ref in refs):
            return (), False
        return refs, True

    def _build_question_records(self, questions, checks, installed, skills, preferences):
        """Only schedule formats connected to actual student-facing routes.
        Independent checks with no measured skill history remain discoverable
        from the lesson handoff; no compulsory upfront diagnosis.
        """
        records = []
        skill_by_id = {s["skill_id"]: s for s in skills}
        for q in questions:
            sid = q.get("skill_id")
            if sid not in installed or not is_canonical(sid) or q.get("format") != "single":
                continue
            lang = q.get("language")
            if lang not in (None, "c", "cpp", "python", "java"):
                continue
            mins = q.get("estimated_minutes")
            if type(mins) is not int or not 1 <= mins <= 120:
                continue
            if not q.get("id") or not q.get("version"):
                continue
            prereqs, mapping_known = self._catalog_prerequisite_binding(sid)
            records.append(CatalogRecord(action_id="practice_" + q["id"], content_id=q["id"],
                version=q["version"], skill_id=sid, domain=sid.split(".",1)[0], kind="practice",
                minutes=mins, trust="TRUSTED", publication="PUBLISHED", available=True,
                quality=.9, difficulty_fit=adaptive_difficulty(self._difficulty_fit(q.get("difficulty","beginner"),preferences,sid.split(".",1)[0]), q.get("difficulty","beginner"), skill_by_id.get(sid)),
                prerequisites=prereqs, language=lang, prerequisite_mapping_known=mapping_known))
        # A skill-level assessment catalog delegates item selection to the
        # owned assessment runtime. It does not expose reserved question IDs.
        for check in checks:
            sid = check.get("skill_id")
            if sid not in installed or not is_canonical(sid) or check.get("available", 0) <= 0:
                continue
            prereqs, mapping_known = self._catalog_prerequisite_binding(sid)
            records.append(CatalogRecord(action_id="assessment_" + sid, content_id="assessment:" + sid,
                version="assessment-session-v1", skill_id=sid, domain=sid.split(".",1)[0], kind="assessment",
                minutes=5, trust="TRUSTED", publication="PUBLISHED", available=True,
                quality=.9, difficulty_fit=.8,
                retention_urgency=.8 if check.get("next_kind")=="retention" else 0.,
                prerequisites=prereqs, prerequisite_mapping_known=mapping_known))
        return records

    def _mastery_levels(self, skills: List[dict]) -> Dict[str, int]:
        """Read the canonical evidence writer's persisted level; never derive it from BKT."""
        levels = {}
        for skill in skills:
            value = skill.get("mastery_level")
            if isinstance(value, str) and value in {f"level_{n}" for n in range(6)}:
                value = int(value[-1])
            levels[skill["skill_id"]] = value if type(value) is int and 0 <= value <= 5 and int(skill.get("distinct_questions", 0)) >= 6 else 0
        return levels

    def _difficulty_fit(self, difficulty: str, preferences: Optional[dict] = None, domain: str = "") -> float:
        """Map lesson difficulty to a 0–1 fit score."""
        prefs = preferences or {}
        level = prefs.get("experience_level")
        difficulty = {"easy": "beginner", "medium": "intermediate", "hard": "advanced"}.get(difficulty, difficulty)
        if level == "beginner":
            fit = {"beginner": 1., "intermediate": .65, "advanced": .45, "expert": .35}
        elif level == "intermediate":
            fit = {"beginner": .9, "intermediate": 1., "advanced": .75, "expert": .6}
        else:
            fit = {"beginner": .9, "intermediate": .8, "advanced": .7, "expert": .6}
        base = fit.get(difficulty, .8)
        year = prefs.get("academic_year")
        foundations = {"coding", "computational_thinking", "pseudocode", "c", "cpp", "python", "java"}
        applications = {"dsa", "sql", "dbms", "cs_fundamentals", "os", "networking"}
        placement = {"aptitude", "reasoning", "verbal", "interview", "communication"}
        if type(year) is int and 1 <= year <= 4:
            favored = foundations if year == 1 else applications if year == 2 else applications | placement
            # A bounded year preference must never substitute for prerequisite evidence.
            if domain in favored:
                base = min(1., base + .05)
        return base



# Singleton
daily_planner = DailyPlanner()


# ── Convenience functions ───────────────────────────────────────────────

async def get_daily_plan(
    user_id: str,
    study_budget_minutes: Optional[int] = None,
    target_date: Optional[date] = None,
) -> dict:
    """Convenience wrapper for route handlers.

    Returns the PreparationWorkspace DailyPlan shape: revision, date,
    budget, accounted/scheduled/unallocated/over-budget minutes,
    next_action_id, missions, and targets.
    """
    plan = await daily_planner.generate_daily_plan(
        user_id, study_budget_minutes, target_date
    )
    return serialize_daily_plan(plan)


def serialize_daily_plan(plan: DailyPlan) -> dict:
    """One response contract for Today and Week, with honest empty states."""
    if plan.study_budget_minutes == 0:
        status = "rest_day"
    elif plan.next_action is not None:
        status = "ready"
    elif plan.accounted_minutes > 0:
        status = "completed_available"
    elif plan.eligible_catalog_count == 0:
        status = "no_released_content"
    else:
        status = "no_eligible_activity"
    return {
        "status": status,
        "policy_version": plan.policy_version,
        "catalog_count": plan.eligible_catalog_count,
        "excluded_counts": dict(Counter(plan.excluded.values())),
        "revision": plan.revision,
        "preference_revision": plan.preference_revision,
        "resume": plan.resume,
        "review_obligations": plan.review_obligations,
        "date": plan.date,
        "budget_minutes": plan.study_budget_minutes,
        "accounted_minutes": plan.accounted_minutes,
        "accounting_mode": "completed_activity_estimates",
        "scheduled_minutes": plan.total_estimated_minutes,
        "unallocated_minutes": max(0, plan.study_budget_minutes - plan.accounted_minutes - plan.total_estimated_minutes),
        "over_budget_minutes": max(0, plan.accounted_minutes - plan.study_budget_minutes),
        "next_action_id": plan.next_action.id if plan.next_action else None,
        "missions": [
            {
                "id": t.id,
                "title": t.title,
                "domain": t.domain,
                "kind": t.type,
                "content_id": t.content_id,
                "version": t.content_version,
                "skill_id": t.skill_id,
                "to": t.to,
                "estimated_minutes": t.estimated_minutes,
                "status": t.status,
                "session_id": t.session_id,
                "reason": t.reason.split("; ") if t.reason else [],
            }
            for t in plan.tasks
        ],
        "targets": plan.targets,
        "tasks": [asdict(t) for t in plan.tasks],
        "next_action": asdict(plan.next_action) if plan.next_action else None,
        "excluded": plan.excluded,
    }


async def get_weekly_plan(user_id: str, start: date) -> list[dict]:
    snapshot = await daily_planner.load_snapshot(user_id)
    days = []
    forecast_excluded = set()
    for offset in range(7):
        plan = await daily_planner.generate_daily_plan(user_id, target_date=start + timedelta(days=offset),
            snapshot={**snapshot, "forecast_excluded": frozenset(forecast_excluded)})
        view = serialize_daily_plan(plan)
        view["forecast_only"] = offset > 0
        # Reservations remove records from the forecast candidate catalog, but
        # they are not evidence that published content is missing or completed.
        if offset > 0 and forecast_excluded and view["status"] in (
            "no_eligible_activity", "no_released_content",
        ):
            view["status"] = "awaiting_progress"
        days.append(view)
        # Forecast reservations are NOT completions and cannot unlock prerequisites.
        forecast_excluded.update(t.id for t in plan.tasks if t.status == "planned")
    return days
