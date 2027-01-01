from types import SimpleNamespace
from app.services.study_horizon import curriculum_tracker, curriculum_horizon
from datetime import date


def item(skill, name, *, version="1", trust="TRUSTED", publication="PUBLISHED", language=None, prerequisites=()):
    return SimpleNamespace(skill_id=skill, content_id=name, version=version, kind="lesson",
                           minutes=15, available=True, trust=trust, publication=publication,
                           language=language, prerequisites=prerequisites, prerequisite_mapping_known=True)


def projection(**kwargs):
    defaults = dict(language="java", required={"java.loops", "dsa.arrays", "java.variables", "java.types"},
                    records=[], completed=set(), mastery_levels={}, skills=[], taught=set(),
                    practiced=set(), prerequisites={}, due_skills=set(), repair_skills=set())
    return curriculum_tracker(**{**defaults, **kwargs})


def test_unmeasured_is_not_zero_and_formative_is_not_mastery():
    v = projection(taught={"java.loops"}, skills=[{"skill_id":"java.variables","distinct_questions":3}],
                   mastery_levels={"java.variables":0})
    assert v["summary"]["mastered"] == 0
    assert v["summary"]["learning"] == 2
    assert v["summary"]["unmeasured"] == 2
    assert all(r["mastery_level"] is None for d in v["domains"] for r in d["skills"])


def test_mastery_and_obligations_are_independent_and_match_horizon():
    skills = [{"skill_id":"java.variables","distinct_questions":7},{"skill_id":"java.loops","distinct_questions":6}]
    levels = {"java.variables":5,"java.loops":2}
    required = {"java.variables","java.loops"}
    v = projection(required=required, skills=skills, mastery_levels=levels, due_skills={"java.variables"},
                   repair_skills={"java.variables"})
    h = curriculum_horizon(today=date(2026,12,29), deadline=None, weekly=[30]*7,
                           language="java", required=required, records=[], completed=set(), mastery_levels=levels)
    assert v["summary"]["mastered"] == h["mastered_skills"] == 1
    assert v["summary"]["developing"] == 1
    assert v["summary"]["review_due"] == v["summary"]["repair_open"] == 1
    assert v["summary"]["content_gap"] == h["missing_skills"] == 1


def test_inventory_respects_version_release_language_dedup_and_prerequisites():
    a = item("java.variables","variables",version="2")
    records = [a,a,item("java.loops","loop",prerequisites=("java.variables",)),
               item("java.types","draft",publication="DRAFT"),
               item("java.types","foreign",language="python"),
               item("java.types","untrusted",trust="UNVERIFIED")]
    v = projection(records=records, completed={("variables","1")}, prerequisites={"java.loops":{"prerequisites":["java.variables"]}})
    rows = {r["skill_id"]:r for d in v["domains"] for r in d["skills"]}
    assert rows["java.variables"]["released_activities"] == rows["java.variables"]["remaining_activities"] == 1
    assert rows["java.loops"]["inventory_status"] == "prerequisite_blocked"
    assert rows["java.loops"]["unmet_prerequisites"] == ["java.variables"]
    assert rows["java.types"]["inventory_status"] == "no_release"
    assert sum(v["summary"][s] for s in ("mastered","developing","learning","unmeasured")) == 4


def test_current_completion_does_not_award_mastery():
    v = projection(records=[item("java.loops","loop")], completed={("loop","1")}, taught={"java.loops"})
    r = next(r for d in v["domains"] for r in d["skills"] if r["skill_id"]=="java.loops")
    assert r["inventory_status"] == "completed_inventory"
    assert r["status"] == "learning" and r["mastery_level"] is None


def test_empty_scope_and_outside_scope_evidence():
    v = projection(required=set(), skills=[{"skill_id":"java.loops","distinct_questions":9}],
                   mastery_levels={"java.loops":5})
    assert v["summary"]["required"] == 0 and v["domains"] == []
