from datetime import date
from types import SimpleNamespace
from app.services.daily_reservations import project_reservations, STATE
from app.services.preparation_schedule import ExistingMission

DAY=date(2026,12,6)
record=SimpleNamespace(action_id="lesson_a",kind="lesson",content_id="a",version="v1",domain="coding",skill_id="coding.variables",minutes=15)
def row(**overrides):
    meta={"date":DAY.isoformat(),"action_id":"lesson_a","content_id":"a","status":"in_progress"}
    return SimpleNamespace(state=STATE,content_version="v1",completed=False,simulation_states={**meta,**overrides})
def history(existing=(),completed=()):
    return {"existing":existing,"completed_content":frozenset(completed)}
def test_active_reservation_counts_once():
    existing,active,cancelled=project_reservations([row(),row()],[record],history(),DAY)
    assert len(existing)==1 and existing[0].accounted_minutes==15 and existing[0].status=="in_progress"
    assert set(active)=={"lesson_a"} and not cancelled
def test_completion_wins_and_cannot_be_counted_twice():
    completed=ExistingMission("lesson_a","lesson","a","coding","coding.variables","completed",15)
    existing,active,_=project_reservations([row()],[record],history((completed,),(("a","v1"),)),DAY)
    assert existing==(completed,) and not active
def test_stale_cancelled_and_previous_day_reservations():
    stale=row();stale.content_version="old"
    existing,active,cancelled=project_reservations([stale,row(date="2026-12-05"),row(status="cancelled")],[record],history(),DAY)
    assert not existing and not active and cancelled=={"lesson_a"}


def test_reservation_identity_is_release_bound():
    from app.services.daily_reservations import key_for
    assert key_for(DAY,"lesson_a","v1") == key_for(DAY,"lesson_a","v1")
    assert key_for(DAY,"lesson_a","v1") != key_for(DAY,"lesson_a","v2")
    assert key_for(DAY,"lesson_a","v1") != key_for(date(2026,12,7),"lesson_a","v1")
