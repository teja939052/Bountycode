from __future__ import annotations

from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest

from app.routes import question_learning_flow as route
from app.services.question_learning_flow import QuestionLearningFlowService


USER_ID = uuid4()
SKILL_ID = uuid4()
QUESTION_ID = "released-arrays-1"


class FakeSession:
    def add(self, row):
        if getattr(row, "id", None) is None:
            row.id = uuid4()

    async def flush(self):
        return None


class FakeAttemptRepo:
    def __init__(self, attempt=None):
        self.attempt = attempt
        self.created_key = None

    async def get_by_idempotency_key(self, user_id, key):
        self.created_key = key
        return None

    async def get_by_id(self, attempt_id):
        return self.attempt if self.attempt and self.attempt.id == attempt_id else None

    async def get_by_user(self, user_id, limit=500):
        return [self.attempt] if self.attempt else []


class FakeEvidenceRepo:
    def __init__(self, rows=None):
        self.rows = rows or []

    async def get_by_attempt(self, attempt_id):
        return self.rows


class FakeSubmissionRepo:
    def __init__(self, submission):
        self.submission = submission

    async def get_by_id(self, submission_id):
        return self.submission if self.submission.id == submission_id else None


class FakeLearningService:
    def __init__(self, attempt_repo, evidence_repo, attempt, evidence):
        self.attempt_repo = attempt_repo
        self.evidence_repo = evidence_repo
        self.attempt = attempt
        self.evidence = evidence
        self.calls = []

    async def record_activity(self, **kwargs):
        self.calls.append(kwargs)
        self.attempt_repo.attempt = self.attempt
        self.evidence_repo.rows = [self.evidence]
        return {
            "event_id": str(self.attempt.id),
            "passed": self.attempt.passed,
            "score": self.attempt.score,
            "repair_id": None,
            "mastery_after": "level_1",
            "deduplicated": False,
        }


class FakeSkillRepo:
    async def get_by_id(self, skill_id):
        return SimpleNamespace(id=SKILL_ID, name="dsa.arrays") if skill_id == SKILL_ID else None

    async def get_by_name(self, name):
        return SimpleNamespace(id=SKILL_ID, name=name)


class FakeMissionRepo:
    def __init__(self, mission):
        self.mission = mission

    async def get_by_id(self, mission_id):
        return self.mission if self.mission and self.mission.id == mission_id else None


class FakeSkillStateRepo:
    async def get_weak_skills(self, user_id):
        return []


def _attempt(*, passed=False, attempt_id=None):
    return SimpleNamespace(
        id=attempt_id or uuid4(),
        user_id=USER_ID,
        skill_id=SKILL_ID,
        question_id=QUESTION_ID,
        activity_type="practice",
        score=4,
        evidence_type="independent",
        attempt_number=1,
        passed=passed,
        created_at=None,
        attempt_metadata={
            "server_graded": True,
            "trust_status": "TRUSTED",
            "content_version": "v1",
            "grading_version": "released-coding-v1",
            "source": "released_coding_submission",
            "diagnosis_codes": ["implementation_error"],
        },
    )


def _evidence(attempt):
    return SimpleNamespace(
        id=uuid4(),
        attempt_id=attempt.id,
        evidence_type="independent",
        evidence_data={
            "passed": False,
            "score": 4,
            "time_spent_seconds": 31,
            "hints_used": 0,
            "attempt_number": 1,
            "diagnosis_codes": ["implementation_error"],
        },
    )


@pytest.mark.asyncio
async def test_persist_submission_derives_score_from_authoritative_case_outcomes(monkeypatch):
    attempt = _attempt()
    evidence = _evidence(attempt)
    attempt_repo = FakeAttemptRepo()
    evidence_repo = FakeEvidenceRepo()
    learning = FakeLearningService(attempt_repo, evidence_repo, attempt, evidence)
    submission = SimpleNamespace(
        id=uuid4(),
        user_id=USER_ID,
        question_id=QUESTION_ID,
        language="python",
        code="print('private draft')",
        status="wrong_answer",
        idempotency_key="submission-key",
        execution_result={
            "execution_state": "completed",
            "grading_valid": True,
            "passed_count": 1,
            "total_count": 2,
            "all_passed": False,
            "results": [{"passed": True}, {"passed": False}],
        },
    )
    async def trusted_question(question_id, *, session):
        return {"id": question_id, "version": "v1", "skill_id": "dsa.arrays", "source": "stock"}

    monkeypatch.setattr("app.services.question_store.get_grading_question", trusted_question)
    service = QuestionLearningFlowService(
        FakeSession(),
        attempt_repo=attempt_repo,
        evidence_repo=evidence_repo,
        submission_repo=FakeSubmissionRepo(submission),
        learning_service=learning,
    )

    response = await service.persist_submission(USER_ID, submission.id)

    assert response["status"] == "persisted"
    assert response["attempt"]["attempt_id"] == str(attempt.id)
    assert response["evidence"][0]["passed"] is False
    assert learning.calls[0]["score"] == 5.0
    assert learning.calls[0]["activity_data"]["passed_count"] == 1
    assert "submitted_answer" in learning.calls[0]["activity_data"]
    assert "private draft" not in response


@pytest.mark.asyncio
async def test_incomplete_compiler_evidence_has_no_learning_or_mastery_effect():
    submission = SimpleNamespace(
        id=uuid4(), user_id=USER_ID, question_id=QUESTION_ID, status="timeout",
        execution_result={"execution_state": "timeout", "grading_valid": False},
    )
    learning = SimpleNamespace(record_activity=lambda **kwargs: pytest.fail("must not write learning evidence"))
    service = QuestionLearningFlowService(
        FakeSession(), submission_repo=FakeSubmissionRepo(submission), learning_service=learning
    )

    response = await service.persist_submission(USER_ID, submission.id)

    assert response["status"] == "infrastructure_failure"
    assert response["persisted"] is False
    assert response["mastery_impact"] == "none"


@pytest.mark.asyncio
async def test_diagnosis_and_repair_projection_removes_answer_material():
    attempt = _attempt()
    mission = SimpleNamespace(
        id=uuid4(), user_id=USER_ID, title="Repair arrays", description="Guided arrays repair",
        status="open", tier="repair", estimated_minutes=12,
    )
    dangerous = {
        "status": "repair_pending", "attempt_id": str(attempt.id), "question_id": QUESTION_ID,
        "diagnosis": {
            "status": "observed", "codes": ["implementation_error"], "misconceptions": [{
                "misconception_id": "prog.off_by_one", "name": "Boundary", "subject": "programming",
                "confidence": 0.8, "diagnostic_question": "secret prompt", "counterexample": "secret answer",
                "unfamiliar_retest": "secret retest", "repair_activity": "Trace the boundary.",
            }],
        },
        "repair": {
            "status": "open", "mission_id": str(mission.id),
            "plan": {
                "version": "repair-plan-v1", "next_action": "guided_repair", "guided_step": "Trace it.",
                "diagnosis_codes": ["implementation_error"], "misconception": {
                    "name": "Boundary", "diagnostic_question": "secret", "counterexample": "secret",
                    "repair_activity": "Trace the boundary.",
                }, "steps": [{"kind": "verify", "description": "secret retest question"}],
            },
        },
        "retest": {"required": True, "status": "ready", "hints_allowed": False},
        "mastery": {"advance_allowed": False},
        "visualization": {"status": "available", "request": {"pattern": "arrays"}},
    }
    intelligence = SimpleNamespace(analyze_incorrect_attempt=lambda user_id, attempt_id: _async_value(dangerous))
    service = QuestionLearningFlowService(
        FakeSession(), attempt_repo=FakeAttemptRepo(attempt), evidence_repo=FakeEvidenceRepo(),
        mission_repo=FakeMissionRepo(mission), intelligence=intelligence,
    )

    response = await service.guided_repair(USER_ID, attempt.id)

    encoded = str(response)
    assert response["status"] == "guided_repair_ready"
    assert response["mission"]["mission_id"] == str(mission.id)
    assert response["plan"]["steps"][0]["description"].startswith("Complete a fresh")
    assert "secret prompt" not in encoded
    assert "secret answer" not in encoded
    assert "secret retest" not in encoded


async def _async_value(value):
    return value


@pytest.mark.asyncio
async def test_retest_uses_owned_mission_and_released_assessment(monkeypatch):
    attempt = _attempt()
    mission = SimpleNamespace(id=uuid4(), user_id=USER_ID, status="open")
    starter_calls = []

    async def starter(session, user_id, skill_name, *, repair_mission_id):
        starter_calls.append((user_id, skill_name, repair_mission_id))
        return {"session_id": str(uuid4()), "question": {"id": "fresh-q", "prompt": "safe prompt", "options": [{"id": "0", "text": "A"}]}}

    intelligence_result = {
        "status": "repair_pending", "attempt_id": str(attempt.id),
        "repair": {"status": "open", "mission_id": str(mission.id)},
        "diagnosis": {}, "retest": {}, "mastery": {},
    }
    service = QuestionLearningFlowService(
        FakeSession(), attempt_repo=FakeAttemptRepo(attempt), evidence_repo=FakeEvidenceRepo(),
        mission_repo=FakeMissionRepo(mission), skill_repo=FakeSkillRepo(),
        intelligence=SimpleNamespace(analyze_incorrect_attempt=lambda *_: _async_value(intelligence_result)),
        retest_starter=starter,
    )

    response = await service.start_independent_retest(USER_ID, attempt.id)

    assert response["status"] == "independent_retest_ready"
    assert response["independent"] is True
    assert response["hints_allowed"] is False
    assert starter_calls[0][1] == "dsa.arrays"
    assert starter_calls[0][2] == mission.id
    assert "correct" not in str(response).lower()


@pytest.mark.asyncio
async def test_next_recommendation_does_not_repeat_an_attempted_question():
    attempted = _attempt(passed=True)
    service = QuestionLearningFlowService(
        FakeSession(), attempt_repo=FakeAttemptRepo(attempted), skill_repo=FakeSkillRepo(),
        skill_state_repo=FakeSkillStateRepo(),
        question_finder=lambda query, *, session: _async_value([
            {"id": QUESTION_ID, "question": "already done", "answer": "hidden"},
            {"id": "released-arrays-2", "question": "fresh", "solution": "hidden"},
        ]),
    )

    response = await service.next_recommendation(USER_ID, skill_id="dsa.arrays")

    assert response["kind"] == "practice"
    assert response["question"]["id"] == "released-arrays-2"
    assert "answer" not in response["question"]
    assert "solution" not in response["question"]


@pytest.mark.asyncio
async def test_route_uses_submission_identity_only_and_returns_service_response(monkeypatch):
    captured = {}

    class StubService:
        def __init__(self, session):
            captured["session"] = session

        async def persist_submission(self, user_id, submission_id):
            captured["args"] = (user_id, submission_id)
            return {"status": "persisted", "persisted": True, "mastery_impact": "updated"}

    monkeypatch.setattr(route, "QuestionLearningFlowService", StubService)
    response = await route.persist_attempt_evidence(
        route.PersistSubmissionRequest(submission_id=uuid4()),
        user={"id": str(USER_ID)},
        session=object(),
    )

    assert response["status"] == "persisted"
    assert response["persisted"] is True
    assert captured["args"][0] == str(USER_ID)
    assert isinstance(captured["args"][1], UUID)
    assert "score" not in route.PersistSubmissionRequest.model_fields


def test_router_exposes_the_complete_flow_without_a_client_grading_endpoint():
    paths = {(route_item.path, tuple(sorted(route_item.methods or ()))) for route_item in route.router.routes}
    assert ("/api/v1/question-learning/attempts", ("POST",)) in paths
    assert ("/api/v1/question-learning/attempts/{attempt_id}", ("GET",)) in paths
    assert ("/api/v1/question-learning/attempts/{attempt_id}/diagnose", ("POST",)) in paths
    assert ("/api/v1/question-learning/attempts/{attempt_id}/repair", ("POST",)) in paths
    assert ("/api/v1/question-learning/attempts/{attempt_id}/retest", ("POST",)) in paths
    assert ("/api/v1/question-learning/next", ("GET",)) in paths
    assert ("/api/v1/question-learning/recommendation", ("GET",)) in paths
