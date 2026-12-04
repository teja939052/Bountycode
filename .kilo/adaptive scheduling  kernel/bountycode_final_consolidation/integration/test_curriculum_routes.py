"""Run inside the real repository. Auth dependency overrides are test-only.
This is a route-contract test, not a real login or production database test.
"""
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.middleware.auth import get_current_user
from app.routes import curriculum_routes,learning_studio
from app.services.feature_flags import FEATURE_FLAGS

def test_draft_gate_and_ownership(monkeypatch):
    app=FastAPI();app.include_router(curriculum_routes.router);identity={'id':'preview-owner-a','plan':'free'}
    app.dependency_overrides[get_current_user]=lambda:identity
    client=TestClient(app);base='/api/learning-studio/curriculum'
    monkeypatch.setitem(FEATURE_FLAGS,'learning_studio',{'enabled':True,'status':'beta','rollout_percentage':0})
    assert client.post(base+'/catalog',json={}).status_code==403
    # Explicit grant at the existing gate for this test only, never modify production flag.
    monkeypatch.setattr(learning_studio,'is_feature_enabled',lambda *_:True)
    r=client.post(base+'/catalog',json={});assert r.status_code==200 and len(r.json()['topics'])==327
    topic=next(t for t in r.json()['topics'] if t['activities'][0]['kind']=='s')
    r=client.post(base+'/start',json={'selection':topic['id']});assert r.status_code==200;v=r.json();sid=v['session']
    identity['id']='preview-owner-b';assert client.post(base+'/view',json={'session':sid}).status_code==404
    action={'session':sid,'action':'activity','value':{'revision':0,'value':{'action':'begin'}},'idempotency_key':'test-a'}
    assert client.post(base+'/action',json=action).status_code==404
    identity['id']='preview-owner-a';r=client.post(base+'/action',json=action);assert r.status_code==200 and 'answer' not in r.json()['activity'];assert client.post(base+'/action',json=action).json()==r.json()
    action['idempotency_key']='test-b';assert client.post(base+'/action',json=action).status_code==409
