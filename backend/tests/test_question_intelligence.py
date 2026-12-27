"""Behavioral evidence for the question-to-mastery orchestration boundary."""
from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.services.question_intelligence import QuestionIntelligenceService


class Attempts:
    def __init__(self, attempt):
        self.attempt = attempt

    async def get_by_id(self, attempt_id):
        return self.attempt if self.attempt.id == attempt_id else None


class Evidence:
    def __init__(self, rows):
        self.rows = rows

    async def get_by_attempt(self, attempt_id):
        return self.rows


class Skills:
    def __init__(self, skill):
        self.skill = skill

    async def get_by_id(self, skill_id):
        return self.skill if self.skill.id == skill_id else None

    async def get_by_name(self, name):
        return self.skill if self.skill.name == name else None


class Missions:
    def __init__(self):
        self.open = None
        self.by_id = {}

    async def get_open_by_user_and_skill(self, user_id, skill_id):
        if self.open and self.open.user_id == user_id and self.open.skill_id == skill_id:
            return self.open
        return None

    async def get_by_id(self, mission_id):
        return self.by_id.get(mission_id)


class Cards:
    async def get_by_user_and_problem(self, user_id, problem_id):
        return SimpleNamespace(
            id=uuid4(),
            next_review=datetime(2026, 12, 30, tzinfo=timezone.utc),
        )


class SkillStates:
    async def get_by_user_and_skill(self, user_id, skill_id):
        return SimpleNamespace(mastery_level="level_2", score=40)


def make_service(
    *,
    evidence_type="independent",
    server_graded=True,
    hints_used=0,
    question_payload=None,
):
    user_id = uuid4()
    attempt_id = uuid4()
    skill_id = uuid4()
    mission_id = uuid4()
    skill = SimpleNamespace(
        id=skill_id,
        name="aptitude.percentages",
        topic="aptitude",
    )
    attempt = SimpleNamespace(
        id=attempt_id,
        user_id=user_id,
        skill_id=skill_id,
        question_id="trusted-aptitude-1",
        score=2,
        passed=False,
        evidence_type=evidence_type,
        attempt_number=1,
        attempt_metadata={
            "server_graded": server_graded,
            "trust_status": "TRUSTED" if server_graded else "UNVERIFIED",
            "question_type": "aptitude",
            "diagnosis_codes": ["NOT_A_REAL_CODE"],
        },
    )
    evidence = SimpleNamespace(
        evidence_data={
            "time_spent_seconds": 88,
            "hints_used": hints_used,
            "passed_count": 0,
            "total": 1,
        }
    )
    attempts = Attempts(attempt)
    evidence_repo = Evidence([evidence])
    skills = Skills(skill)
    missions = Missions()
    cards = Cards()
    states = SkillStates()
    creator_calls = []

    async def create_mission(user, labels, *, source):
        creator_calls.append((user, labels, source))
        mission = SimpleNamespace(
            id=mission_id,
            user_id=user_id,
            skill_id=skill_id,
            status="open",
        )
        missions.open = mission
        missions.by_id[mission_id] = mission
        return mission

    async def select_retest(session, user, selected_skill):
        assert selected_skill == "aptitude.percentages"
        return [{"skill_id": selected_skill, "available": 1}]

    async def get_question(question_id, **kwargs):
        return question_payload or {
            "id": question_id,
            "type": "aptitude",
            "format": "single",
            "skill_id": "aptitude.percentages",
            "version": "release-2026-01",
            "pattern": "percentages",
            "examples": [{"input": [1000, 20, 20], "expected": 960}],
        }

    service = QuestionIntelligenceService(
        object(),
        attempt_repo=attempts,
        evidence_repo=evidence_repo,
        skill_repo=skills,
        mission_repo=missions,
        review_card_repo=cards,
        skill_state_repo=states,
        repair_creator=create_mission,
        question_selector=select_retest,
        question_getter=get_question,
    )
    return service, user_id, attempt_id, missions, creator_calls


@pytest.mark.asyncio
async def test_incorrect_trusted_attempt_returns_targeted_repair_and_independent_retest_gate():
    service, user_id, attempt_id, missions, creator_calls = make_service()

    first = await service.analyze_incorrect_attempt(user_id, attempt_id)

    assert first["status"] == "repair_pending"
    assert first["evidence"]["quality"] == "trusted_independent_failure"
    assert first["diagnosis"]["source"] == "deterministic_failure_fields"
    assert "CONCEPT_GAP" in first["diagnosis"]["codes"]
    assert first["diagnosis"]["misconceptions"] == []  # no unsupported precise claim
    assert first["repair"]["status"] == "open"
    assert first["repair"]["mission_id"] == str(missions.open.id)
    assert first["repair"]["plan"]["next_action"] == "guided_repair"
    assert first["repair"]["plan"]["retest"] == {
        "required": True,
        "evidence_type": "independent",
        "fresh_question": True,
        "hints_allowed": False,
    }
    assert first["retest"]["status"] == "ready"
    assert first["retest"]["fresh_question"] is True
    assert first["retest"]["independent"] is True
    assert first["retest"]["hints_allowed"] is False
    assert first["retest"]["start_endpoint"].endswith("/follow-up")
    assert first["mastery"]["advance_allowed"] is False
    assert first["mastery"]["gate"] == "independent_retest"
    assert first["srs"]["status"] == "scheduled"
    assert first["visualization"]["status"] == "available"
    assert first["visualization"]["binding"] == {
        "question_id": "trusted-aptitude-1",
        "content_version": "release-2026-01",
        "input_source": "released_question.examples[0]",
    }
    assert first["visualization"]["request"] == {
        "topic": "aptitude.percentages",
        "pattern": "aptitude.percentages",
        "input_data": {"base": 1000, "up": 20, "down": 20},
        "speed": 1.0,
        "playback": {"mode": "manual", "start_step": 0, "loop": False},
    }
    assert first["visualization"]["context"]["question_id"] == "trusted-aptitude-1"
    assert first["visualization"]["context"]["diagnosis_codes"] == first["diagnosis"]["codes"]
    assert len(creator_calls) == 1

    # The second call reuses the persisted open mission and returns the same
    # state; it does not create a second mission or invoke a reward writer.
    second = await service.analyze_incorrect_attempt(user_id, attempt_id)
    assert second["repair"]["mission_id"] == first["repair"]["mission_id"]
    assert second["retest"] == first["retest"]
    assert second["diagnosis"]["codes"] == first["diagnosis"]["codes"]
    assert len(creator_calls) == 1


@pytest.mark.asyncio
async def test_assisted_or_untrusted_failure_preserves_insufficient_evidence():
    service, user_id, attempt_id, _missions, creator_calls = make_service(
        evidence_type="assisted", server_graded=False, hints_used=1
    )

    result = await service.analyze_incorrect_attempt(user_id, attempt_id)

    assert result["status"] == "insufficient_evidence"
    assert result["diagnosis"]["status"] == "unknown"
    assert result["diagnosis"]["codes"] == []
    assert result["diagnosis"]["misconceptions"] == []
    assert result["repair"] == {
        "status": "not_created",
        "mission_id": None,
        "plan": None,
    }
    assert result["retest"]["required"] is True
    assert result["retest"]["status"] == "blocked"
    assert result["mastery"]["advance_allowed"] is False
    assert len(creator_calls) == 0


@pytest.mark.asyncio
async def test_conflicting_score_and_passed_fields_are_not_promoted_to_diagnosis():
    service, user_id, attempt_id, _missions, creator_calls = make_service()
    service.attempt_repo.attempt.score = 8

    result = await service.analyze_incorrect_attempt(user_id, attempt_id)

    assert result["status"] == "insufficient_evidence"
    assert result["reason"] == "score_and_passed_fields_conflict"
    assert result["diagnosis"]["codes"] == []
    assert result["repair"]["plan"] is None
    assert len(creator_calls) == 0


@pytest.mark.asyncio
async def test_visualization_never_uses_engine_defaults_without_released_input():
    service, user_id, attempt_id, _missions, creator_calls = make_service(
        question_payload={
            "id": "trusted-aptitude-1",
            "type": "aptitude",
            "format": "single",
            "skill_id": "aptitude.percentages",
            "version": "release-2026-01",
            "pattern": "percentages",
            "examples": [],
        }
    )

    result = await service.analyze_incorrect_attempt(user_id, attempt_id)

    assert result["visualization"]["status"] == "unsupported"
    assert result["visualization"]["request"] is None
    assert "structured visible input" in result["visualization"]["reason"]
    assert len(creator_calls) == 1


@pytest.mark.asyncio
async def test_infrastructure_failure_does_not_create_student_repair():
    service, user_id, attempt_id, _missions, creator_calls = make_service()
    service.attempt_repo.attempt.attempt_metadata["failure_category"] = "compiler_unavailable"

    result = await service.analyze_incorrect_attempt(user_id, attempt_id)

    assert result["status"] == "insufficient_evidence"
    assert result["reason"] == "infrastructure_failure"
    assert result["evidence"]["failure_classification"] == "infrastructure_failure"
    assert result["diagnosis"]["status"] == "unknown"
    assert result["repair"]["status"] == "not_created"
    assert len(creator_calls) == 0


@pytest.mark.asyncio
async def test_invalid_grading_evidence_does_not_reduce_mastery():
    service, user_id, attempt_id, _missions, creator_calls = make_service()
    service.attempt_repo.attempt.attempt_metadata["grading_valid"] = False

    result = await service.analyze_incorrect_attempt(user_id, attempt_id)

    assert result["status"] == "insufficient_evidence"
    assert result["reason"] == "invalid_grading_evidence"
    assert result["mastery"]["advance_allowed"] is False
    assert result["repair"]["mission_id"] is None
    assert len(creator_calls) == 0


@pytest.mark.asyncio
async def test_broken_question_does_not_become_a_misconception():
    service, user_id, attempt_id, _missions, creator_calls = make_service()
    service.attempt_repo.attempt.attempt_metadata["question_valid"] = False

    result = await service.analyze_incorrect_attempt(user_id, attempt_id)

    assert result["status"] == "insufficient_evidence"
    assert result["reason"] == "question_content_invalid"
    assert result["diagnosis"]["misconceptions"] == []
    assert len(creator_calls) == 0
