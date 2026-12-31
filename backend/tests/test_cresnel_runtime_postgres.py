"""Cresnel synthetic teaching fixture; actual isolated PostgreSQL, no production access."""
from uuid import uuid4
import pytest
from fastapi import HTTPException
from app.services import lesson_runtime as service
from app.routes import lesson_runtime as routes
from app.services.simulation_engines import MathematicalEngine, ConstraintEngine, ProgrammingStateEngine
from tests.pg_release_fixture import release_pg

PROGRAM = [
    {"op":"assign","variable":"i","expression":{"kind":"literal","value":1}},
    {"op":"assign","variable":"total","expression":{"kind":"literal","value":0}},
    {"op":"while","condition":{"kind":"binary_op","operator":"<","left":{"kind":"variable","name":"i"},"right":{"kind":"literal","value":4}},"exit_line":6},
    {"op":"assign","variable":"total","expression":{"kind":"binary","operator":"+","left":{"kind":"variable","name":"total"},"right":{"kind":"variable","name":"i"}}},
    {"op":"assign","variable":"i","expression":{"kind":"binary","operator":"+","left":{"kind":"variable","name":"i"},"right":{"kind":"literal","value":1}}},
    {"op":"jump","target":2},
    {"op":"print","variable":"total"},
]

def test_loop_exact_rewind_and_reset():
    engine=ProgrammingStateEngine()
    s=engine.initialize({"program":PROGRAM},0)
    for _ in range(16):
        if s["completed"]: break
        s=engine.transition(s,"step_forward",{})
    while not s["completed"]:
        s=engine.transition(s,"step_forward",{})
        assert len(s["history"])<30
    assert engine.public_view(s)["output"]==["6"]
    assert s["variables"]=={"i":4,"total":6}
    previous=engine.transition(s,"step_backward",{})
    assert not previous["completed"] and previous["output"]==[]
    assert engine.public_view(engine.transition(previous,"step_forward",{}))==engine.public_view(s)
    assert engine.transition(s,"reset",{})["variables"]=={}
    with pytest.raises(ValueError):engine.initialize({"program":[{"op":"while","condition":{"kind":"literal","value":1}}]},0)

def test_math_and_constraint_models():
    m=MathematicalEngine();s=m.initialize({"base_value":100},0)
    s=m.transition(s,"apply_percentage",{"percentage":20});s=m.transition(s,"apply_percentage",{"percentage":-20})
    assert s["current_value"]==96
    assert m.transition(s,"undo",{})["current_value"]==120
    assert m.transition(s,"reset",{})["current_value"]==100
    with pytest.raises(ValueError):m.transition(s,"apply_percentage",{"percentage":float("nan")})
    assert m.evaluate_submission({"predicted_value":96},{}).correct is None
    c=ConstraintEngine();b=c.initialize({"entities":["A","B","C"],"positions":[0,1,2],"constraints":[{"type":"before","entity1":"A","entity2":"B"}]},0)
    for e,p in [("A",0),("C",1),("B",2)]:b=c.transition(b,"assign_entity",{"entity":e,"position":p})
    assert c.completion_condition(b)
    assert not c.completion_condition(c.transition(b,"undo",{}))
    assert not c.evaluate_submission({"submitted_assignment":{"A":1}},{"state":b}).correct

@pytest.mark.asyncio
async def test_durable_api_cursor_revision_and_resume(release_pg, monkeypatch):
    factory,uid=release_pg
    runtime=object.__new__(service.LessonRuntime);runtime._session_factory=factory
    monkeypatch.setattr(routes,"LESSON_RUNTIME",runtime)
    lesson={"id":"cresnel-fixture","version":"test-1","steps":[
        {"step_type":"interactive","title":"Change the base","simulation_engine_id":"mathematical_v1","simulation_parameters":{"base_value":100}},
        {"step_type":"interactive","title":"Trace","simulation_engine_id":"programming_state_v1","simulation_parameters":{"program":PROGRAM}},
        {"step_type":"explain","title":"Recap"},
    ]}
    monkeypatch.setattr(service,"_available_runtime_lesson",lambda lid: lesson if lid=="cresnel-fixture" else None)
    monkeypatch.setattr(service,"is_servable",lambda lid: lid=="cresnel-fixture")
    user={"id":str(uid)}
    start=await routes.start_session(routes.StartSessionRequest(lesson_id="cresnel-fixture"),user)
    assert start.current_step_index==0 and start.revision==0 and not start.completed
    from uuid import UUID
    sid=UUID(start.session_id)
    first=await routes.get_simulation_view(sid,"cresnel-fixture_step_0",user)
    assert first.view["current_value"]==100
    async def action(name,step,rev,op=None,**payload):
        return await routes.interact(sid,routes.InteractRequest(action=name,submission_id=op or str(uuid4()),expected_step_index=step,expected_revision=rev,**payload),user)
    op=str(uuid4())
    one=await action("apply_percentage",0,0,op,percentage=20)
    assert one.revision==1
    replay=await action("apply_percentage",0,0,op,percentage=20)
    assert replay.revision==1
    with pytest.raises(HTTPException) as stale:
        await action("apply_percentage",0,0,percentage=-20)
    assert stale.value.status_code==409
    two=await action("apply_percentage",0,1,percentage=-20)
    assert two.revision==2
    resumed=await routes.start_session(routes.StartSessionRequest(lesson_id="cresnel-fixture"),user)
    assert resumed.session_id==start.session_id and resumed.current_step_index==0 and resumed.revision==2
    assert (await routes.get_simulation_view(sid,"cresnel-fixture_step_0",user)).view["current_value"]==96
    with pytest.raises(HTTPException) as private:
        await routes.get_simulation_view(sid,"cresnel-fixture_step_0",{"id":str(uuid4())})
    assert private.value.status_code==403
    result=await action("exploration_complete",0,2);assert result.current_step_index==1 and result.max_score==0
    revision=result.revision
    for _ in range(25):
        result=await action("step_forward",1,revision);revision=result.revision
        frame=(await routes.get_simulation_view(sid,"cresnel-fixture_step_1",user)).view
        if frame["completed"]:break
    assert frame["output"]==["6"] and revision>8
    resumed=await routes.start_session(routes.StartSessionRequest(lesson_id="cresnel-fixture"),user)
    assert resumed.current_step_index==1 and resumed.revision==revision
    result=await action("exploration_complete",1,revision);assert result.current_step_index==2
    result=await action("continue",2,result.revision)
    assert result.completed and result.next_state=="completed"
    resumed=await routes.start_session(routes.StartSessionRequest(lesson_id="cresnel-fixture"),user)
    assert resumed.completed and resumed.session_id==start.session_id
