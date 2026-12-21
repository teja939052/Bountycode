"""Read-only handoff from formative teaching to authoritative learning services.

This service never creates evidence, schedules a next action, or closes repair
missions. All independent assessment attempts use released_assessment.
"""
from uuid import UUID
from sqlalchemy import select
from app.models.learning import Skill, LearnerSkillState, RepairMission
from app.services.skill_taxonomy import is_canonical
from app.services import released_assessment
from app.services.concept_assessment_scope import passed_scopes


async def read_context(session, uid: UUID, skill_id: str | None, *, released: bool, lesson_id: str | None = None):
    context = {"skill_id": skill_id, "status": "preview_only" if not released else "unmapped",
               "assessment_available": 0, "concept_assessment_available": 0, "mastery": None, "open_repair_count": 0}
    if not released or not isinstance(skill_id, str) or not is_canonical(skill_id):
        return context
    skill = (await session.execute(select(Skill).where(
        Skill.name == skill_id, Skill.is_active.is_(True)
    ))).scalar_one_or_none()
    if skill is None:
        context["status"] = "skill_not_installed"
        return context
    state = (await session.execute(select(LearnerSkillState).where(
        LearnerSkillState.user_id == uid, LearnerSkillState.skill_id == skill.id
    ))).scalar_one_or_none()
    repairs = (await session.execute(select(RepairMission.id).where(
        RepairMission.user_id == uid, RepairMission.skill_id == skill.id,
        RepairMission.status.in_(["open", "in_progress"])
    ))).scalars().all()
    available = await released_assessment.catalog(session, uid, skill_id=skill_id)
    general = next((entry for entry in available if entry["skill_id"] == skill_id), {})
    count = general.get("available", 0)
    if count and general.get("next_kind") in {"acquisition", "transfer", "retention"}:
        context["next_check_kind"] = general["next_kind"]
    exact = await released_assessment.catalog(session, uid, skill_id=skill_id, lesson_id=lesson_id) if lesson_id is not None else []
    concept_count = next((entry["available"] for entry in exact if entry["skill_id"] == skill_id), 0)
    context["concept_assessment_available"] = concept_count
    if lesson_id is not None:
        from app.services.concept_assessment_scope import released_scope
        scope = released_scope(lesson_id, skill_id)
        if scope is not None:
            outcomes = await released_assessment.completed_concept_checks(session, uid, {lesson_id: scope})
            outcome = outcomes.get(lesson_id)
            formative_ready = (outcome in {"passed", "attempted"} or concept_count > 0
                               or lesson_id in await passed_scopes(session, uid, {lesson_id: scope}))
            context["concept_check_status"] = ("passed" if outcome == "passed" else
                "available" if concept_count else "fresh_check_needed" if outcome == "attempted"
                else "no_eligible_check" if formative_ready else "formative_required")
    context.update(status="available" if count or concept_count else "no_released_check",
                   assessment_available=count, open_repair_count=len(repairs))
    if state is not None:
        context["mastery"] = {"level": state.mastery_level, "recorded_attempts": state.total_attempts}
    return context


async def read_five_module_checkpoint(session, uid: UUID, lesson_id: str):
    """Expose the authored group only at its final module.

    Existing exact-concept assessment scopes determine eligible unused items.
    This is a read-only handoff to the canonical assessment engine, not a
    competing grader or a claim the student completed the five modules.
    """
    from app.content.cresnel_quality import QUALITY_GROUPS
    from app.content.curriculum.registry import get_lesson_dict
    from app.content.lesson_access import lesson_available, lesson_skill_id

    match = next(((group_id, ids) for group_id, (_, ids) in QUALITY_GROUPS.items()
                  if lesson_id == ids[-1]), None)
    if match is None:
        from app.content.curriculum.mission_rollout import checkpoint_for
        match = checkpoint_for(lesson_id)
    if match is None:
        return None
    group_id, ids = match
    from app.services.concept_assessment_scope import lesson_identity

    records = {slug: get_lesson_dict(slug) for slug in ids}
    scopes = {}
    for slug, raw in records.items():
        if lesson_available(raw, slug, preview=False):
            scope = lesson_identity(raw, slug, lesson_skill_id(raw))
            if scope is not None:
                scopes[slug] = scope
    completed = await released_assessment.completed_concept_checks(session, uid, scopes)
    # Skip catalogue resolution for unfinished modules; distinguish the
    # formative prerequisite from absence of fresh independent questions.
    pending = {slug: scope for slug, scope in scopes.items() if completed.get(slug) != "passed"}
    formative_passes = await passed_scopes(session, uid, pending)
    items = []
    for slug in ids:
        raw = records[slug]
        skill = lesson_skill_id(raw)
        title = (raw or {}).get("title", slug)
        count = 0
        eligible = lesson_available(raw, slug, preview=False)
        outcome = completed.get(slug)
        if eligible and skill and outcome != "passed" and slug in formative_passes:
            rows = await released_assessment.catalog(session, uid, skill_id=skill, lesson_id=slug)
            count = next((row["available"] for row in rows if row["skill_id"] == skill), 0)
        status = ("unreleased" if not eligible else "passed" if outcome == "passed"
                  else "available" if count else "fresh_check_needed" if outcome == "attempted"
                  else "formative_required" if slug in scopes and slug not in formative_passes
                  else "no_eligible_check")
        items.append({"lesson_id": slug, "skill_id": skill, "title": title, "available": count,
                      "status": status})
    passed = sum(item["status"] == "passed" for item in items)
    status = ("completed" if passed == len(items) else
              "available" if all(item["status"] in {"available", "passed"} for item in items)
              else "coverage_gap")
    return {"group_id": group_id, "status": status, "passed_modules": passed,
            "modules": items}
