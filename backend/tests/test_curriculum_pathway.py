from datetime import date
from app.services.study_horizon import selected_languages, scope_skills, curriculum_horizon, curriculum_tracker
from app.services.candidate_catalog import CatalogRecord, plan_from_snapshot
from app.services.adaptive_action_planner import score_action
from app.services.skill_taxonomy import all_canonical_ids


def r(skill, lang):
    return CatalogRecord(action_id=skill, content_id=skill, version="1", skill_id=skill,
        domain=skill.split(".")[0], kind="lesson", minutes=15, trust="TRUSTED", publication="PUBLISHED",
        available=True, quality=.9, difficulty_fit=.9, language=lang)


def test_goal_scope_and_language_selection():
    assert selected_languages({"language":"c","additional_languages":["java","java","c","bogus"]}) == ("c","java")
    foundation=scope_skills({"preparation_goal":"foundations","language":"c","additional_languages":["java"]})
    placement=scope_skills({"preparation_goal":"placements","language":"c","additional_languages":["java"]})
    assert any(s.startswith("c.") for s in foundation) and any(s.startswith("java.") for s in foundation)
    assert not any(s.startswith(("python.","cpp.")) for s in placement)
    assert {"aptitude","reasoning","verbal","sql","cs_fundamentals","behavioral_interview"} <= {s.split(".")[0] for s in placement}
    assert foundation < placement
    assert not any(s.startswith("aptitude.") for s in foundation)


def test_company_targets_are_lenses_not_curriculum_copies():
    base={"preparation_goal":"placements","language":"java"}
    assert scope_skills(base)==scope_skills({**base,"targets":[{"company_id":"tcs","role_id":"graduate"}]})
    assert scope_skills(base) <= set(all_canonical_ids())


def test_multi_language_scheduler_and_inventory_agree():
    records=[r("c.pointers","c"),r("java.interfaces","java"),r("python.generators","python")]
    required={x.skill_id for x in records}
    args=dict(language="c",additional_languages=("java",),records=records,required=required,completed=set(),mastery_levels={})
    h=curriculum_horizon(today=date(2026,12,29),deadline=None,weekly=[60]*7,**args)
    t=curriculum_tracker(**args,skills=[],taught=set(),practiced=set(),prerequisites={},due_skills=set(),repair_skills=set())
    assert h["remaining_activities"]==2 and t["summary"]["content_gap"]==1
    plan=plan_from_snapshot(day=date(2026,12,29),budget_minutes=60,language="c",additional_languages=["java"],
        signals=[],targets=[],existing=[],records=records,mastery_levels={},score_action=score_action)
    assert {m.skill_id for m in plan.missions}=={"c.pointers","java.interfaces"}
    assert plan.excluded["python.generators"]=="language_mismatch"
    assert plan.scheduled_minutes<=60
