from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.routes.interview_chat import _report_from_rubric
from app.routes.gamification import _skill_graph_projection
from app.services import interview_learning_context as context_module
from app.services.skill_assessment import _next_readiness_action
from app.services.interview_learning_context import (
    build_interview_learning_context,
    format_interview_learning_context,
)


def test_interview_report_only_turns_verified_quotes_into_diagnosis():
    report = _report_from_rubric(
        {
            "rubric_version": "1.0",
            "overall_score": 3,
            "criteria": [
                {
                    "id": "correctness",
                    "label": "Correctness",
                    "score": 1,
                    "max": 3,
                    "quote": "I would use a hash map.",
                    "quote_verified": True,
                },
                {
                    "id": "depth",
                    "label": "Depth",
                    "score": 0,
                    "max": 2,
                    "quote": "",
                    "quote_verified": False,
                },
            ],
        },
        "product_chat",
    )

    assert report["degraded"] is False
    assert report["evaluation_evidence"]["method"] == "quote_or_zero"
    assert report["evaluation_evidence"]["verified_criteria"] == 1
    assert len(report["diagnosis"]) == 1
    assert report["diagnosis"][0]["competency"] == "Correctness"
    assert report["diagnosis"][0]["evidence"] == "I would use a hash map."


def test_interview_report_marks_evaluator_failure_as_degraded():
    report = _report_from_rubric(
        {"error": True, "rubric_version": "1.0", "criteria": []},
        "service_chat",
    )

    assert report["degraded"] is True
    assert report["overall_score"] == 0
    assert report["evaluation_evidence"]["status"] == "degraded"
    assert report["evaluation_evidence"]["authoritative_for_readiness"] is False


def test_interview_context_is_bounded_and_explicitly_read_only():
    prompt = format_interview_learning_context(
        {
            "status": "available",
            "learning": {
                "tracked_skills": 4,
                "weak_skills": [
                    {"name": "Binary Search", "topic": "DSA", "mastery_probability": 0.42}
                ],
            },
            "repairs": {
                "open": [{"title": "Repair: Binary Search", "skill_id": "skill-1"}]
            },
            "assessments": {
                "recent_mocks": [
                    {"company": "TCS", "role": "Ninja", "status": "completed", "score": 62.0}
                ]
            },
        }
    )

    assert "Binary Search" in prompt
    assert "TCS" in prompt
    assert "read-only" in prompt
    assert "Never treat it as proof" in prompt


def test_unavailable_interview_context_does_not_claim_personalization():
    prompt = format_interview_learning_context({"status": "unavailable"})

    assert "unavailable" in prompt
    assert "Do not claim to know" in prompt


@pytest.mark.asyncio
async def test_context_builder_projects_canonical_learning_and_mock_state(monkeypatch):
    skill_rows = [
        {
            "name": "SQL joins",
            "topic": "DBMS",
            "mastery_probability": 0.35,
            "status": "developing",
        },
        {
            "name": "Arrays",
            "topic": "DSA",
            "mastery_probability": 0.91,
            "status": "mastered",
        },
    ]
    mission = SimpleNamespace(
        id=uuid4(),
        title="Repair: SQL joins",
        status="open",
        skill_id=uuid4(),
    )
    mock = SimpleNamespace(
        company="tcs_nqt",
        role="ninja",
        status="completed",
        started_at=None,
        blueprint={
            "__runtime": {"result": {"overall_readiness": 64.5}}
        },
    )

    async def fake_skills(user_id, *, session):
        assert user_id
        assert session == "session"
        return skill_rows

    class FakeRepairRepository:
        def __init__(self, session):
            assert session == "session"

        async def get_by_user(self, user_id):
            assert user_id
            return [mission]

    class FakeOARepository:
        def __init__(self, session):
            assert session == "session"

        async def list_by_user(self, user_id, limit):
            assert limit == 3
            return [mock]

    monkeypatch.setattr(context_module, "get_user_skills", fake_skills)
    monkeypatch.setattr(context_module, "RepairMissionRepository", FakeRepairRepository)
    monkeypatch.setattr(context_module, "OASessionRepository", FakeOARepository)

    result = await build_interview_learning_context(
        "session",
        uuid4(),
        company="tcs_nqt",
        role="ninja",
    )

    assert result["status"] == "available"
    assert result["learning"]["tracked_skills"] == 2
    assert result["learning"]["weak_skills"][0]["name"] == "SQL joins"
    assert result["repairs"]["open_count"] == 1
    assert result["assessments"]["recent_mocks"][0]["score"] == 64.5


def test_readiness_next_action_is_deterministic_and_prioritizes_repair():
    skills = [{"skill_id": "skill-1", "status": "developing"}]

    assert _next_readiness_action(skills, [], 2)["type"] == "RETAIN"
    assert _next_readiness_action(
        skills,
        [{"id": "mission-1", "skill_id": "skill-1"}],
        2,
    ) == {
        "type": "REPAIR",
        "label": "Complete your highest-priority repair",
        "mission_id": "mission-1",
        "skill_id": "skill-1",
        "reason": "A demonstrated weakness has an open repair mission.",
    }


def test_readiness_next_action_requires_proof_before_judging():
    assert _next_readiness_action(
        [{"skill_id": "skill-1", "status": "insufficient_evidence"}],
        [],
        0,
    )["type"] == "PROVE"


def test_gamification_skill_endpoint_projects_canonical_graph_without_new_state():
    projected = _skill_graph_projection(
        {
            "user_id": "user-1",
            "skills": [
                {
                    "name": "Binary Search",
                    "topic": "DSA",
                    "mastery_probability": 0.75,
                    "total_attempts": 3,
                    "last_practiced": "2026-12-26T00:00:00+00:00",
                }
            ],
            "mastered": 0,
            "developing": 1,
            "not_assessed": 0,
        }
    )

    assert projected["categories"]["dsa"]["name"] == "DSA"
    assert projected["categories"]["dsa"]["skills"]["Binary Search"]["score"] == 0.75
    assert projected["overall_score"] == 0.75
