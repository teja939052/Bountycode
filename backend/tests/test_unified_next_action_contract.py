"""Response-body tests for the canonical student next-action contract."""

import pytest

from app.services.daily_planner import DailyTask, serialize_next_action_contract


def test_contract_maps_all_student_journey_phases_to_real_planner_kinds():
    cases = {
        "lesson": "learn",
        "practice": "practice",
        "repair": "repair",
        "assessment": "prove",
        "review": "revise",
    }

    for kind, phase in cases.items():
        body = serialize_next_action_contract(
            DailyTask(
                id=f"{kind}-1",
                type=kind,
                title=f"{kind.title()} task",
                description="server-selected",
                reason="evidence says continue",
                estimated_minutes=10,
                skill_id="python.variables",
                content_id=f"content.{kind}",
                content_version="v1",
                domain="python",
                to=f"/prepare/{kind}",
            )
        )

        assert body == {
            "contract_version": "next-action-v1",
            "available": True,
            "phase": phase,
            "kind": kind,
            "id": f"{kind}-1",
            "content_id": f"content.{kind}",
            "content_version": "v1",
            "skill_id": "python.variables",
            "domain": "python",
            "title": f"{kind.title()} task",
            "to": f"/prepare/{kind}",
            "estimated_minutes": 10,
            "status": "planned",
            "reason": ["evidence says continue"],
            "source": "daily_planner",
            "server_authoritative": True,
        }


def test_empty_contract_is_explicit_and_does_not_invent_an_action():
    body = serialize_next_action_contract(None, empty_reason="no_released_content")

    assert body["available"] is False
    assert body["phase"] is None
    assert body["id"] is None
    assert body["reason"] == ["no_released_content"]
    assert body["server_authoritative"] is True


def test_unknown_planner_kind_is_blocked_instead_of_misclassified():
    task = DailyTask(
        id="unknown-1",
        type="surprise",
        title="Unknown",
        description="",
        reason="",
        estimated_minutes=5,
    )

    body = serialize_next_action_contract(task)

    assert body["available"] is False
    assert body["status"] == "blocked"
    assert body["reason"] == ["unsupported_planner_action", "surprise"]


@pytest.mark.asyncio
async def test_journey_next_action_returns_the_same_contract_as_today(monkeypatch):
    from app.routes import journey

    contract = serialize_next_action_contract(
        DailyTask(
            id="repair-42",
            type="repair",
            title="Repair variables",
            description="repair",
            reason="failed independent check",
            estimated_minutes=12,
            skill_id="python.variables",
            content_id="mission-42",
            content_version="repair-v1",
            domain="python",
            to="/repair/python.variables?mission=mission-42",
        )
    )
    today = {"date": "2026-12-24", "next_action_contract": contract}
    monkeypatch.setattr(journey, "get_daily_plan", _async_return(today))

    response = await journey.get_next_action(user={"id": "student-1"})

    assert response == {
        "success": True,
        "user_id": "student-1",
        "next_action": contract,
        "source": "daily_planner",
        "date": "2026-12-24",
    }


@pytest.mark.asyncio
async def test_journey_state_exposes_the_same_contract_without_recomputing_it(monkeypatch):
    from app.routes import journey

    contract = serialize_next_action_contract(None, empty_reason="completed_available")
    today = {"date": "2026-12-24", "next_action": None, "next_action_contract": contract}
    monkeypatch.setattr(journey, "get_daily_plan", _async_return(today))
    monkeypatch.setattr(journey, "get_user_skills", _async_return([]))
    monkeypatch.setattr(journey, "get_readiness_score", _async_return({"status": "insufficient_evidence"}))

    response = await journey.get_journey_state(user={"id": "student-1"})

    assert response["next_action"] is None
    assert response["next_action_contract"] == contract
    assert response["assessed_skills"] == 0


def _async_return(value):
    async def _inner(*args, **kwargs):
        return value

    return _inner
