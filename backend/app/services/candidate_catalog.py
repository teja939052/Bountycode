"""Adapter from normalized repository records to existing scheduling candidates.
No fake content, default company or alternate planner. Caller resolves content IDs,
versions, prerequisites, publication and route bindings from authoritative stores.
"""
from dataclasses import dataclass
try:
    from .preparation_schedule import Candidate, SkillEvidence, ExistingMission, PlanningContext, schedule_day
except ImportError:  # standalone reference tests
    from preparation_schedule import Candidate, SkillEvidence, ExistingMission, PlanningContext, schedule_day

@dataclass(frozen=True)
class CatalogRecord:
    action_id: str
    content_id: str
    version: str
    skill_id: str
    domain: str
    kind: str
    minutes: int
    trust: str
    publication: str
    available: bool
    quality: float
    difficulty_fit: float
    prerequisites: tuple[str,...]=()
    language: str|None=None
    obligation_id: str|None=None
    retention_urgency: float=0.
    repair_urgency: float=0.
    novelty: float=1.
    dependency_importance: float=.5
    curriculum_priority: float=0.
    # Explicit source graph binding, distinct from a known root (empty prerequisites).
    prerequisite_mapping_known: bool=True


def build_candidates(records, mastery_levels, *, minimum_prerequisite_level=3):
    """Mastery levels are canonical discrete 0–5, not BKT or readiness percentages.
    Missing prerequisite evidence fails closed. Source adapters must distinguish
    question, lesson, assessment and interview IDs and their launch capabilities.
    """
    if type(minimum_prerequisite_level) is not int or not 1<=minimum_prerequisite_level<=5: raise ValueError('invalid prerequisite threshold')
    if any(type(v) is not int or not 0<=v<=5 for v in mastery_levels.values()): raise ValueError('invalid mastery level')
    return [Candidate(action_id=r.action_id,skill_id=r.skill_id,domain=r.domain,kind=r.kind,content_id=r.content_id,content_version=r.version,estimated_minutes=r.minutes,trust_status=r.trust,serving_status=r.publication,prerequisites_met=r.prerequisite_mapping_known and all(mastery_levels.get(s,0)>=minimum_prerequisite_level for s in r.prerequisites),available=r.available,quality=r.quality,difficulty_fit=r.difficulty_fit,novelty=r.novelty,dependency_importance=r.dependency_importance,retention_urgency=r.retention_urgency,repair_urgency=r.repair_urgency,language=r.language,obligation_id=r.obligation_id,curriculum_priority=r.curriculum_priority,prerequisite_mapping_known=r.prerequisite_mapping_known) for r in records]


def plan_from_snapshot(*, day,budget_minutes,language,signals,targets,existing,records,mastery_levels,score_action,taught_skills=(),practiced_skills=(),completed_content=(),general_deadline=None,shadow_result=None,parallel_curriculum=False,additional_languages=()):
    """Pure entrypoint for DailyPlanner after loading one consistent server snapshot.
    ExistingMission values must come from durable mission records, not skill state.
    """
    evidence={s.skill_id:SkillEvidence(s.mastery if s.independent_count else None,s.independent_count) for s in signals}
    context=PlanningContext(day,budget_minutes,language,evidence,tuple(targets),tuple(existing),frozenset(taught_skills),frozenset(practiced_skills),frozenset(completed_content),general_deadline,parallel_curriculum,tuple(additional_languages))
    candidates=build_candidates(records,mastery_levels)
    if shadow_result is not None:
        from .cognitive_planning import compare
        # Explicit operator evaluation only. No change to the returned schedule.
        shadow_result.update(compare(context,candidates,score_action=score_action,width=6,branch_limit=8,depth=12))
    return schedule_day(context,candidates,score_action=score_action)
