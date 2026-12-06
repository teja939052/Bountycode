"""Regression tests for the actual canonical scheduling kernel (no DB required)."""
from datetime import date, timedelta
from dataclasses import replace
from types import SimpleNamespace
from random import Random
from app.services.candidate_catalog import CatalogRecord, plan_from_snapshot
from app.services.preparation_schedule import ExistingMission, Target
from app.services.adaptive_action_planner import score_action

DAY = date(2026, 12, 7)
SKILL = "coding.variables"

def item(id, skill=SKILL, kind="lesson", mins=15, **kw):
    return CatalogRecord(**(dict(action_id=id,content_id=id,version="v1",
        skill_id=skill,domain=skill.split(".")[0],kind=kind,minutes=mins,
        trust="TRUSTED",publication="PUBLISHED",available=True,quality=.9,
        difficulty_fit=.9) | kw))

def plan(records, *, budget=120, language="python", signals=(), targets=(), existing=(),
         levels=None, taught=(), practiced=(), completed=()):
    return plan_from_snapshot(day=DAY,budget_minutes=budget,language=language,
        signals=signals,targets=targets,existing=existing,records=records,
        mastery_levels=levels or {},score_action=score_action,
        taught_skills=taught,practiced_skills=practiced,completed_content=completed)

def ids(result):
    return [m.action_id for m in result.missions]

def bank():
    return [item("variables",language="python"),
            item("loops","coding.loops",prerequisites=(SKILL,),language="python"),
            item("practice",kind="practice",mins=5),
            item("check",kind="assessment",mins=5)]

def test_cold_start_does_not_assume_progress():
    result=plan(bank())
    assert ids(result)==["variables"]
    assert result.excluded["check"]=="independent_evidence_missing"

def test_recorded_formative_pass_unlocks_practice_without_mastery():
    result=plan(bank(),taught={SKILL},completed={("variables","v1")})
    assert ids(result)==["practice"]
    assert result.excluded["check"]=="guided_practice_first"
    assert result.excluded["loops"]=="prerequisites_not_met"

def test_actual_practice_attempt_unlocks_first_check():
    result=plan(bank(),taught={SKILL},practiced={SKILL},
                completed={("variables","v1"),("practice","v1")})
    assert ids(result)==["check"]
    assert result.excluded["loops"]=="prerequisites_not_met"

def test_no_practice_release_does_not_deadlock_first_check():
    result=plan([r for r in bank() if r.kind!="practice"],taught={SKILL},
                completed={("variables","v1")})
    assert ids(result)==["check"]

def test_released_version_change_requires_current_teaching():
    result=plan(bank(),completed={("variables","old-version")})
    assert ids(result)==["variables"]

def test_verified_mastery_unlocks_dependent_concept():
    signal=SimpleNamespace(skill_id=SKILL,mastery=.8,independent_count=6)
    result=plan(bank(),signals=[signal],levels={SKILL:3})
    assert "loops" in ids(result)

def test_microtask_flood_cannot_displace_foundation_or_repeat_unknown_skill():
    short=[item(f"short{i}","aptitude.quantitative",mins=2) for i in range(60)]
    result=plan([bank()[0],*short],budget=30)
    assert result.next_action_id=="variables"
    assert len(result.missions)==2
    assert result.scheduled_minutes==17

def test_urgent_owned_obligation_preempts_followup():
    review=item("review",kind="review",mins=10,obligation_id="due-card",retention_urgency=1)
    result=plan([*bank(),review],taught={SKILL},completed={("variables","v1")})
    assert result.next_action_id=="review"

def test_foreign_language_and_unreleased_followup_do_not_unlock_checks():
    draft=item("draft",kind="practice",trust="UNVERIFIED",mins=5)
    other=item("java",kind="practice",language="java",mins=5)
    result=plan([bank()[3],draft,other],taught={SKILL})
    assert ids(result)==["check"]

def test_time_budget_and_completed_estimates():
    done=ExistingMission("variables","lesson","variables","coding",SKILL,"completed",15)
    result=plan(bank(),budget=20,existing=[done],taught={SKILL},
                completed={("variables","v1")})
    assert result.accounted_minutes==15 and result.scheduled_minutes==5
    assert ids(result)==["practice"]

def test_empty_inventory_has_no_fabricated_content():
    result=plan([],budget=120)
    assert result.scheduled_minutes==0 and result.unallocated_minutes==120

def test_randomized_500_invariants():
    rng=Random(20261206)
    for _ in range(500):
        budget=rng.choice([0,1,5,15,30,60,120,240,720])
        language=rng.choice(["python","c","cpp","java"])
        records=[item(f"r{i}",rng.choice([SKILL,"coding.loops","aptitude.quantitative"]),
            mins=rng.randint(1,40),language=rng.choice([None,"python","c","cpp","java"]),
            trust=rng.choice(["TRUSTED","TRUSTED","UNVERIFIED"]),
            publication=rng.choice(["PUBLISHED","PUBLISHED","UNPUBLISHED"]),
            prerequisites=rng.choice([(),(SKILL,)])) for i in range(rng.randint(0,45))]
        levels={SKILL:rng.randint(0,5)}
        result=plan(records,budget=budget,language=language,levels=levels)
        by_id={r.action_id:r for r in records}
        assert result.scheduled_minutes+result.unallocated_minutes==budget
        assert len(ids(result))==len(set(ids(result)))
        for m in result.missions:
            r=by_id[m.action_id]
            assert r.trust=="TRUSTED" and r.publication=="PUBLISHED"
            assert r.language in (None,language)
            assert all(levels.get(p,0)>=3 for p in r.prerequisites)
        assert ids(result)==ids(plan(list(reversed(records)),budget=budget,language=language,levels=levels))
