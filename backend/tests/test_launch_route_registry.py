"""Registered launch routes must have a single owner and dispatch correctly."""
from starlette.routing import Match
from app.services.router_registry import collect_all_routers,validate_no_duplicate_paths

def test_router_registry_has_no_duplicate_routes():
    assert validate_no_duplicate_paths()==[]

def test_launch_route_first_match():
    routes=[r for _,router,_,_ in collect_all_routers() for r in router.routes]
    cases=[
        ("GET","/api/v1/study/today","study"),
        ("PUT","/api/v1/study/today/budget","study"),
        ("GET","/api/v1/study/preferences","study"),
        ("GET","/api/v1/study/reviews","study"),
        ("POST","/api/v1/study/missions/start","study"),
        ("GET","/api/v1/questions/assessment/catalog","questions"),
        ("POST","/api/v1/questions/assessment/start","questions"),
        ("POST","/api/v1/questions/practice/start","questions"),
        ("POST","/api/v1/questions/solve/submit","questions_solve"),
        ("GET","/api/v1/company-prep/directory","company_prep"),
        ("GET","/api/v1/company-prep/revision/catalog","company_prep"),
        ("GET","/api/v1/lessons/search","lessons"),
        ("POST","/api/v1/lessons/formative-check","lessons"),
        ("GET","/api/v1/daily/challenge","daily_challenge"),
        ("POST","/api/v1/daily/challenge/submit","daily_challenge"),
        ("GET","/api/v1/daily-problem/today","daily_problem"),
        ("POST","/api/v1/daily-problem/submit","daily_problem"),
        ("POST","/api/v1/mock-interview/start","mock_interview"),
        ("POST","/api/v1/interview/start","interview"),
        ("GET","/api/v1/health/ready","health"),
        ("GET","/api/v1/billing/checkout-status","billing"),
    ]
    for method,path,owner in cases:
        scope={"type":"http","method":method,"path":path,"root_path":""}
        matches=[r for r in routes if r.matches(scope)[0]==Match.FULL]
        assert matches, f"Unregistered: {method} {path}"
        assert matches[0].endpoint.__module__=="app.routes."+owner,(method,path,matches[0].endpoint.__module__)

def test_code_case_validation_rejects_empty_hidden_cases():
    from fastapi import HTTPException
    import pytest
    from app.routes.questions_solve import validated_code_cases
    with pytest.raises(HTTPException) as e:
        validated_code_cases({"visible_test_cases":[],"hidden_test_cases":[]})
    assert e.value.status_code==422
    assert validated_code_cases({"hidden_test_cases":[{"input":"1","expected":"1"}]})==[{"input":"1","expected":"1","is_hidden":True}]
