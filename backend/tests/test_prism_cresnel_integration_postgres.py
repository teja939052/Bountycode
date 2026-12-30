"""Real isolated PostgreSQL: PRISM preview through merged Cresnel routes."""
from uuid import UUID, uuid4
import pytest
from fastapi import HTTPException
from app.content import lesson_access
from app.services import lesson_runtime as service
from app.routes import lesson_runtime as routes
from tests.pg_release_fixture import release_pg

@pytest.mark.asyncio
async def test_prism_seven_stages_resume_and_release_gate(release_pg, monkeypatch):
    factory, uid = release_pg
    runtime=object.__new__(service.LessonRuntime)
    runtime._session_factory=factory
    monkeypatch.setattr(routes,'LESSON_RUNTIME',runtime)
    monkeypatch.setattr(lesson_access,'preview_enabled',lambda: True)
    slug='prism-preview.aptitude.fractions.decimals.01'
    user={'id':str(uid)}
    lesson=service._available_runtime_lesson(slug)
    assert lesson and len(lesson['steps'])==7
    start=await routes.start_session(routes.StartSessionRequest(lesson_id=slug),user)
    assert start.current_step_index==0 and start.revision==0
    sid=UUID(start.session_id); revision=0
    for i,step in enumerate(lesson['steps']):
        step_id=f'{slug}_step_{i}'
        with pytest.raises(HTTPException):
            await routes.get_simulation_view(sid,step_id,user)
        payload={'prism_step_id':step_id,'prism_response':'I considered the values.'}
        if step.get('options'):
            payload['selected_option_id']=step['options'][0]['id']
        op=str(uuid4())
        req=routes.InteractRequest(action='prism_commit',submission_id=op,expected_step_index=i,expected_revision=revision,**payload)
        result=await routes.interact(sid,req,user)
        assert result.current_step_index==i and result.revision==revision+1 and result.max_score==0
        replay=await routes.interact(sid,req,user)
        assert replay.revision==result.revision
        with pytest.raises(HTTPException) as stale:
            await routes.interact(sid,routes.InteractRequest(action='prism_continue',submission_id=str(uuid4()),expected_step_index=i,expected_revision=revision,prism_step_id=step_id),user)
        assert stale.value.status_code==409
        revision=result.revision
        view=await routes.get_simulation_view(sid,step_id,user)
        assert view.view['current_step_index']==i and view.view['revision']==revision
        resumed=await routes.start_session(routes.StartSessionRequest(lesson_id=slug),user)
        assert resumed.current_step_index==i and resumed.revision==revision
        response=await routes.interact(sid,routes.InteractRequest(action='prism_continue',submission_id=str(uuid4()),expected_step_index=i,expected_revision=revision,prism_step_id=step_id),user)
        revision=response.revision
        assert response.current_step_index==i+1 and response.completed==(i==6)
    resumed=await routes.start_session(routes.StartSessionRequest(lesson_id=slug),user)
    assert resumed.completed and resumed.session_id==start.session_id
    with pytest.raises(HTTPException) as forbidden:
        await routes.get_simulation_view(sid,f'{slug}_step_0',{'id':str(uuid4())})
    assert forbidden.value.status_code==403
    monkeypatch.setattr(lesson_access,'preview_enabled',lambda: False)
    assert service._available_runtime_lesson(slug) is None
