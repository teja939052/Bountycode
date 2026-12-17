from datetime import date, datetime, timezone, timedelta
from types import SimpleNamespace
from uuid import uuid4
from app.services.learning_continuity import completed_checks, retention_priority, check_priority

DAY = date(2026, 12, 9)
NOW = datetime(2026, 12, 9, 12, tzinfo=timezone.utc)

def check(skill="dsa.binary_search", correct=True, **overrides):
    values = dict(id=uuid4(), lesson_id="released-assessment:sample", state="independent_assessment", completed=True,
        completed_at=NOW, simulation_states={"skill_id": skill},
        step_results={"result":{"status":"accepted","correct":correct,"attempt_id":str(uuid4())}})
    values.update(overrides)
    return SimpleNamespace(**values)

def test_accepted_checks_count_time_even_if_incorrect_and_replay_is_deduplicated():
    first = check()
    second = check(correct=False)
    missions = completed_checks([first, second, first], DAY)
    assert len(missions) == 1
    assert missions[0].accounted_minutes == 10
    assert missions[0].content_id == "assessment:dsa.binary_search"

def test_unaccepted_unfinished_or_wrong_day_checks_do_not_count():
    assert completed_checks([check(completed=False), check(completed_at=NOW-timedelta(days=1)),
        check(step_results={}), check(state="formative_practice")], DAY) == ()

def test_retention_priority_respects_calendar_day_and_bounds():
    assert retention_priority(None, DAY) == 0
    assert retention_priority(NOW+timedelta(days=1), DAY) == 0
    assert retention_priority(NOW, DAY) == .8
    assert retention_priority(NOW-timedelta(days=100), DAY) == 1

def test_repair_priority_does_not_invent_review_dates():
    assert check_priority("dsa.binary_search", {}, {"dsa.binary_search"}, DAY) == (0., 1.)
    assert check_priority("dsa.binary_search", {}, set(), DAY) == (0., 0.)


def test_adaptive_difficulty_uses_evidence_not_self_report_alone():
    from app.services.learning_continuity import adaptive_difficulty
    beginner = {"distinct_questions": 18, "mastery_probability": .2}
    advanced = {"distinct_questions": 18, "mastery_probability": .92}
    assert adaptive_difficulty(.8, "easy", beginner) > adaptive_difficulty(.8, "hard", beginner)
    assert adaptive_difficulty(.8, "hard", advanced) > adaptive_difficulty(.8, "easy", advanced)
    assert adaptive_difficulty(.8, "hard", {"distinct_questions": 2, "mastery_probability": 1}) == .8
    assert adaptive_difficulty(.8, "easy", {"distinct_questions": 18, "mastery_probability": float("nan")}) == .8


def test_actionable_repair_displaces_only_competing_generic_check():
    from app.services.learning_continuity import without_competing_checks
    def row(kind, skill, *, available=True, urgency=0, minutes=5):
        return SimpleNamespace(kind=kind, skill_id=skill, available=available, retention_urgency=urgency, minutes=minutes)
    generic = row("assessment", "coding.variables")
    due = row("assessment", "coding.variables", urgency=.8)
    other = row("assessment", "dsa.binary_search")
    repair = row("repair", "coding.variables")
    assert without_competing_checks([generic, due, other, repair], remaining=5) == [due, other, repair]
    unavailable = row("repair", "coding.variables", available=False)
    assert without_competing_checks([generic, unavailable], remaining=5) == [generic, unavailable]
    assert without_competing_checks([generic, other], remaining=5) == [generic, other]
    expensive = row("repair", "coding.variables", minutes=15)
    assert without_competing_checks([generic, expensive], remaining=5) == [generic, expensive]


def test_due_priority_is_applied_before_repair_competition():
    from app.services.candidate_catalog import CatalogRecord
    from app.services.learning_continuity import prioritize_checks
    def record(kind, skill):
        return CatalogRecord(action_id=kind+skill, content_id=kind+skill, version="1",
            skill_id=skill, domain="coding", kind=kind, minutes=5, trust="TRUSTED",
            publication="PUBLISHED", available=True, quality=1., difficulty_fit=1.)
    skill = "coding.variables"
    generic, repair = record("assessment", skill), record("repair", skill)
    records = [generic, repair]
    result = prioritize_checks(records, due_by_skill={skill: NOW}, repair_skills={skill}, day=DAY, remaining=10)
    assert [r.kind for r in result] == ["assessment", "repair"]
    assert result[0].retention_urgency == .8
    assert generic.retention_urgency == 0
    assert prioritize_checks(records, due_by_skill={}, repair_skills={skill}, day=DAY, remaining=10) == [repair]
    assert [r.kind for r in prioritize_checks(records, due_by_skill={}, repair_skills={skill}, day=DAY, remaining=4)] == ["assessment", "repair"]


def test_accounting_deduplicates_attempt_and_ignores_invalid_sessions():
    first = check()
    duplicate = check(step_results=first.step_results)
    invalid = [check(lesson_id="other:sample"), check(completed_at=NOW.replace(tzinfo=None)),
        check(simulation_states=[]), check(step_results={"result": []}),
        check(step_results={"result": {"status": "accepted", "correct": True, "attempt_id": " "}})]
    assert completed_checks(invalid, DAY) == ()
    assert completed_checks([first, duplicate], DAY)[0].accounted_minutes == 5
