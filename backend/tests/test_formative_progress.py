from datetime import date, datetime, timezone
from types import SimpleNamespace
from app.services.candidate_catalog import CatalogRecord
from app.services.formative_progress import project_history

DAY = date(2026,12,7)

def record(id,kind="lesson",version="v1"):
    return CatalogRecord(id,id,version,"coding.variables","coding",kind,15,
                         "TRUSTED","PUBLISHED",True,.9,.9)

def row(**kw):
    return SimpleNamespace(**({"completed":True,"completed_at":datetime(2026,12,6,20,0,tzinfo=timezone.utc),
        "state":"formative_lesson_check","lesson_id":"formative-lesson:vars","content_version":"v1",
        "step_results":{"formative_pass":True},"simulation_states":{"skill_id":"coding.variables"}} | kw))

def test_owned_current_release_history_counts_local_day():
    h=project_history([row()], [record("vars")], day=DAY)
    assert h["taught_skills"]=={"coding.variables"}
    assert h["completed_content"]=={("vars","v1")}
    assert len(h["existing"])==1 and h["existing"][0].accounted_minutes==15
    h=project_history([row()], [record("vars")], day=date(2026,12,8))
    assert h["taught_skills"]=={"coding.variables"} and h["existing"]==()

def test_revoked_stale_or_unpassed_session_never_unlocks():
    for rows,records in [([row(content_version="old")],[record("vars")]),
        ([row() ],[]),([row(step_results={})],[record("vars")]),
        ([row(simulation_states={"skill_id":"coding.loops"})],[record("vars")]),
        ([row(completed=False)],[record("vars")])]:
        h=project_history(rows,records,day=DAY)
        assert not h["taught_skills"] and not h["completed_content"] and not h["existing"]

def test_accepted_guided_attempt_is_not_mastery_even_when_wrong():
    h=project_history([row(state="formative_practice",lesson_id="released-practice:p",
        step_results={"verdict":{"status":"accepted","correct":False}})],
        [record("p","practice")],day=DAY)
    assert h["practiced_skills"]=={"coding.variables"}
    assert not h["taught_skills"]


def test_duplicate_history_is_accounted_once_and_naive_timestamps_are_ignored():
    h=project_history([row(),row(),row(completed_at=datetime(2026,12,7,10))],
                      [record("vars")],day=DAY)
    assert len(h["existing"])==1
    assert h["existing"][0].accounted_minutes==15


def test_unavailable_or_ambiguous_catalogue_cannot_unlock_guided_progress():
    from dataclasses import replace
    good=record("vars")
    for records in ([replace(good,available=False)],[replace(good,trust="UNVERIFIED")],
                    [replace(good,publication="UNPUBLISHED")],[good,good]):
        h=project_history([row()],records,day=DAY)
        assert not h["taught_skills"] and not h["completed_content"] and not h["existing"]
