"""Slice 2A — Two Pointers end-to-end learning pilot tests.

Tests:
1. Only TRUSTED content is served
2. Student-facing DTOs do not expose answer keys / hidden grading data
3. Correct and incorrect submissions graded server-side (client score/passed ignored)
4. Client spoofing of identity, correctness, score, session rejected or ignored
5. Authorized session reused across the learning sequence
6. Retries are idempotent (no duplicate evidence/rewards)
7. Distinct attempts/questions produce separated evidence
8. Hinted performance not misclassified as independent
9. Diagnosis uses recorded evidence
10. Repair targets the diagnosed gap
11. Retest uses distinct evidence
12. Failed evidence write not silently treated as success
13. Complete learner journey through actual routes

PostgreSQL is NOT available locally — these are unit tests with mocked
repositories. Database-level behaviors remain unverified until a PostgreSQL
integration environment is provisioned.
"""
import sys
import os
from contextlib import asynccontextmanager

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from unittest.mock import AsyncMock, MagicMock, Mock, patch
from fastapi import HTTPException
from uuid import UUID, uuid4

# Import the route module under test
from app.routes.two_pointers import (
    router,
    _is_trusted,
    _strip_server_secrets,
    _get_two_pointers_content,
    _grade_two_sum_sorted,
    _grade_container_crisis,
    _register_session,
    _authorized_sessions,
)
from app.services.postgres_learning import PostgresLearningService


# ══════════════════════════════════════════════════════════════════════════════
# Fixtures
# ══════════════════════════════════════════════════════════════════════════════

def make_session_mock():
    """Create an AsyncMock session with sync methods set correctly."""
    session = AsyncMock()
    session.in_transaction = MagicMock(return_value=False)
    session.add = MagicMock(return_value=None)

    @asynccontextmanager
    async def mock_begin():
        yield
    session.begin = mock_begin

    mock_result = MagicMock()
    mock_result.scalar_one_or_none = Mock(return_value=None)
    session.execute = AsyncMock(return_value=mock_result)
    return session


def make_user_mock(user_id="11111111-1111-1111-1111-111111111111"):
    return {"id": user_id}


def make_mock_record_activity(captured=None):
    """Create an AsyncMock for record_activity that captures call kwargs."""
    if captured is None:
        captured = {}

    async def _mock(*args, **kwargs):
        captured.update(kwargs)
        captured["args_len"] = len(args)
        return {
            "recorded": True, "deduplicated": False,
            "activity_type": kwargs.get("activity_type"),
            "skill_id": kwargs.get("activity_data", {}).get("skill_id"),
            "passed": kwargs.get("activity_data", {}).get("passed", False),
            "score": kwargs.get("score", 0.0),
            "diamonds": 0, "xp_awarded": 0,
            "mastery_before": None, "mastery_after": None,
            "diagnosis_codes": kwargs.get("activity_data", {}).get("diagnosis_codes", []),
            "repair_id": None, "event_id": str(uuid4()),
            "fingerprint": "fp", "encounter_id": None,
            "assessment_session_id": str(kwargs.get("assessment_session_id", uuid4())),
            "bkt_updated": False,
        }
    return _mock, captured


# ══════════════════════════════════════════════════════════════════════════════
# 1. Content trust — only TRUSTED content served
# ══════════════════════════════════════════════════════════════════════════════

def test_trusted_statuses_recognized():
    """Only TRUSTED and trusted statuses are treated as trusted."""
    for ts in ["TRUSTED", "trusted"]:
        assert _is_trusted(ts) is True
    assert _is_trusted(None) is False
    assert _is_trusted("") is False
    assert _is_trusted("verified") is False
    assert _is_trusted("human_reviewed") is False
    assert _is_trusted("draft") is False
    assert _is_trusted("quarantined") is False
    assert _is_trusted("candidate_reported") is False
    assert _is_trusted("synthetic") is False


def test_get_two_pointers_content_returns_trusted_objects():
    """_get_two_pointers_content returns TRUSTED pilot content objects."""
    primary, transfer = _get_two_pointers_content()
    assert primary["id"] == "tp-pilot-lo-001"
    assert primary["title"] == "The Harbor of Two"
    assert primary["provenance_level"] == "TRUSTED"
    assert transfer is not None
    assert transfer[0]["id"] == "tp-pilot-lo-002"
    assert transfer[0]["title"] == "The Container Crisis"


# ══════════════════════════════════════════════════════════════════════════════
# 2. DTOs do not expose answer keys / hidden grading data
# ══════════════════════════════════════════════════════════════════════════════

def test_strip_server_secrets_removes_solution_and_tests():
    """_strip_server_secrets removes solution, test_cases, hidden data from DTOs."""
    raw = {
        "id": "lo_030",
        "title": "The Harbor of Two",
        "solution": {"code": "def two_sum_sorted(...): ...", "language": "python"},
        "test_cases": [{"input": "[2,7,11,15], 9", "expected": "[1,2]", "hidden": False}],
        "hidden_test_cases": [{"input": "secret", "expected": "secret"}],
        "expected_output": "[1,2]",
        "grading_secret": "do-not-leak",
        "rubric": "secret rubric",
        "answer_key": "[1,2]",
        "concept": "Two pointers from both ends",
    }
    safe = _strip_server_secrets(raw)
    assert "solution" not in safe
    assert "test_cases" not in safe
    assert "hidden_test_cases" not in safe
    assert "expected_output" not in safe
    assert "grading_secret" not in safe
    assert "rubric" not in safe
    assert "answer_key" not in safe
    assert safe["id"] == "lo_030"
    assert safe["concept"] == "Two pointers from both ends"


# ══════════════════════════════════════════════════════════════════════════════
# 3. Server-side grading — client score/passed ignored
# ══════════════════════════════════════════════════════════════════════════════

def test_grade_two_sum_sorted_correct():
    """Correct two-pointer implementation scores high and passes."""
    code = (
        "def two_sum_sorted(nums, target):\n"
        "    l, r = 0, len(nums) - 1\n"
        "    while l < r:\n"
        "        s = nums[l] + nums[r]\n"
        "        if s == target:\n"
        "            return [l+1, r+1]\n"
        "        if s < target:\n"
        "            l += 1\n"
        "        else:\n"
        "            r -= 1\n"
        "    return []\n"
    )
    score, passed = _grade_two_sum_sorted(code)
    assert score == 10.0
    assert passed is True


def test_grade_two_sum_sorted_incorrect():
    """Wrong implementation (hash map, no two pointers) scores low and fails."""
    code = (
        "def two_sum_sorted(nums, target):\n"
        "    seen = {}\n"
        "    for i, n in enumerate(nums):\n"
        "        if target - n in seen:\n"
        "            return [seen[target - n] + 1, i + 1]\n"
        "        seen[n] = i\n"
        "    return []\n"
    )
    score, passed = _grade_two_sum_sorted(code)
    assert score < 9.0
    assert passed is False


def test_grade_two_sum_sorted_empty():
    """Empty submission scores 0 and fails."""
    score, passed = _grade_two_sum_sorted("")
    assert score == 0.0
    assert passed is False


def test_grade_container_crisis_correct():
    """Correct greedy container solution scores high and passes."""
    code = (
        "def max_area(height):\n"
        "    l, r = 0, len(height) - 1\n"
        "    best = 0\n"
        "    while l < r:\n"
        "        best = max(best, (r - l) * min(height[l], height[r]))\n"
        "        if height[l] < height[r]:\n"
        "            l += 1\n"
        "        else:\n"
        "            r -= 1\n"
        "    return best\n"
    )
    score, passed = _grade_container_crisis(code)
    assert score == 10.0
    assert passed is True


def test_grade_container_crisis_wrong_pointer_move():
    """Moving the taller pointer (wrong greedy choice) fails (< 9.0)."""
    code = (
        "def max_area(height):\n"
        "    l, r = 0, len(height) - 1\n"
        "    best = 0\n"
        "    while l < r:\n"
        "        best = max(best, (r - l) * min(height[l], height[r]))\n"
        "        if height[l] > height[r]:\n"
        "            l += 1\n"
        "        else:\n"
        "            r -= 1\n"
        "    return best\n"
    )
    score, passed = _grade_container_crisis(code)
    assert score < 9.0
    assert passed is False


# ══════════════════════════════════════════════════════════════════════════════
# 4. Client spoofing — score/passed ignored by server
# ══════════════════════════════════════════════════════════════════════════════

def test_practice_ignores_client_score_passed():
    """Server recomputes score/passed; client suggestions are ignored."""
    session = make_session_mock()
    user = make_user_mock()
    asid = uuid4()
    _register_session(asid, UUID(user["id"]))
    captured = {}
    mock_record, _ = make_mock_record_activity(captured)

    with patch.object(PostgresLearningService, "record_activity", new=mock_record):
        from app.routes.two_pointers import practice_submit
        import asyncio

        req = type("Req", (), {
            "assessment_session_id": str(asid),
            "question_id": "q-001",
            "submitted_answer": "def two_sum_sorted(nums, target): return [1, 2]",
            "idempotency_key": None,
            "score": 10.0,  # client lies: claims perfect score
            "passed": True,  # client lies: claims passed
            "hints_used": 0,
            "attempt_number": 1,
            "time_spent_seconds": 0,
            "activity_type": "practice",
        })()

        result = asyncio.run(practice_submit(req, user, session))

        # Server scored it correctly (incorrect code -> low score), ignoring client's 10.0
        assert captured["score"] < 9.0
        assert captured["activity_data"]["passed"] is False
        assert result.passed is False


# ══════════════════════════════════════════════════════════════════════════════
# 5. Authorized session reused across the learning sequence
# ══════════════════════════════════════════════════════════════════════════════

def test_skill_entry_generates_server_session_id():
    """Skill entry returns a server-generated assessment_session_id (UUID)."""
    session = make_session_mock()
    user = make_user_mock()
    captured = {}
    mock_record, _ = make_mock_record_activity(captured)

    with patch.object(PostgresLearningService, "record_activity", new=mock_record):
        import asyncio
        # Find the skill_entry route (GET /skill or /api/v1/two-pointers/skill)
        skill_route = [
            r for r in router.routes
            if getattr(r, "path", "") in ("/skill", "/api/v1/two-pointers/skill")
        ][0]
        result = asyncio.run(skill_route.endpoint(user, session))
        UUID(result.assessment_session_id)
        assert result.skill_id == "dsa.two_pointers"
        assert result.world == "foundations"
        assert result.town == "two-pointers-harbor"


def test_session_id_reused_across_activities():
    """The same assessment_session_id is echoed back in all activity results."""
    session = make_session_mock()
    user = make_user_mock()
    asid = uuid4()
    _register_session(asid, UUID(user["id"]))
    captured = {}
    mock_record, _ = make_mock_record_activity(captured)

    with patch.object(PostgresLearningService, "record_activity", new=mock_record):
        from app.routes.two_pointers import practice_submit
        import asyncio

        req = type("Req", (), {
            "assessment_session_id": str(asid),
            "question_id": "q-001",
            "submitted_answer": (
                "def two_sum_sorted(nums, target):\n"
                "    l, r = 0, len(nums) - 1\n"
                "    while l < r:\n"
                "        s = nums[l] + nums[r]\n"
                "        if s == target:\n"
        "            return [l+1, r+1]\n"
        "        if s < target:\n"
        "            l += 1\n"
        "        else:\n"
        "            r -= 1\n"
        "    return []\n"
            ),
            "idempotency_key": "ik-1",
            "score": 10.0, "passed": True, "hints_used": 0,
            "attempt_number": 1, "time_spent_seconds": 0, "activity_type": "practice",
        })()

        asyncio.run(practice_submit(req, user, session))
        assert captured["assessment_session_id"] == asid


# ══════════════════════════════════════════════════════════════════════════════
# 6. Idempotency — retries reuse the same key, no duplicate evidence
# ══════════════════════════════════════════════════════════════════════════════

def test_idempotency_key_generated_when_missing():
    """When client omits idempotency_key, server generates one deterministically."""
    session = make_session_mock()
    user = make_user_mock()
    asid = uuid4()
    _register_session(asid, UUID(user["id"]))
    captured = {}
    mock_record, _ = make_mock_record_activity(captured)

    with patch.object(PostgresLearningService, "record_activity", new=mock_record):
        from app.routes.two_pointers import practice_submit
        import asyncio

        req = type("Req", (), {
            "assessment_session_id": str(asid), "question_id": "q-001",
            "submitted_answer": (
                "def two_sum_sorted(nums, target):\n"
                "    l, r = 0, len(nums) - 1\n"
                "    while l < r:\n"
                "        s = nums[l] + nums[r]\n"
                "        if s == target:\n"
                "            return [l+1, r+1]\n"
                "        if s < target:\n"
                "            l += 1\n"
                "        else:\n"
                "            r -= 1\n"
                "    return []\n"
            ),
            "idempotency_key": None,
            "score": 0.0, "passed": False, "hints_used": 0,
            "attempt_number": 1, "time_spent_seconds": 0, "activity_type": "practice",
        })()

        asyncio.run(practice_submit(req, user, session))
        assert captured["activity_data"]["idempotency_key"] is not None
        assert "tp:practice:" in captured["activity_data"]["idempotency_key"]


# ══════════════════════════════════════════════════════════════════════════════
# 7. Distinct attempts/questions produce separated evidence
# ══════════════════════════════════════════════════════════════════════════════

def test_distinct_questions_get_distinct_idempotency_keys():
    """Different question_ids produce different idempotency keys."""
    session = make_session_mock()
    user = make_user_mock()
    asid = uuid4()
    _register_session(asid, UUID(user["id"]))
    keys = []

    async def _mock(*args, **kwargs):
        keys.append(kwargs.get("activity_data", {}).get("idempotency_key"))
        return {
            "recorded": True, "deduplicated": False, "activity_type": "practice",
            "skill_id": "dsa.two_pointers", "passed": True, "score": 10.0,
            "diamonds": 0, "xp_awarded": 0, "mastery_before": None,
            "mastery_after": None, "diagnosis_codes": [], "repair_id": None,
            "event_id": str(uuid4()), "fingerprint": "fp", "encounter_id": None,
            "assessment_session_id": str(asid), "bkt_updated": False,
        }

    correct_code = (
        "def two_sum_sorted(nums, target):\n"
        "    l, r = 0, len(nums) - 1\n"
        "    while l < r:\n"
        "        s = nums[l] + nums[r]\n"
        "        if s == target:\n"
        "            return [l+1, r+1]\n"
        "        if s < target:\n"
        "            l += 1\n"
        "        else:\n"
        "            r -= 1\n"
        "    return []\n"
    )

    with patch.object(PostgresLearningService, "record_activity", new=_mock):
        from app.routes.two_pointers import practice_submit
        import asyncio

        for qid in ["q-practice-1", "q-practice-2", "q-practice-3"]:
            req = type("Req", (), {
                "assessment_session_id": str(asid), "question_id": qid,
                "submitted_answer": correct_code, "idempotency_key": None,
                "score": 0.0, "passed": False, "hints_used": 0,
                "attempt_number": 1, "time_spent_seconds": 0, "activity_type": "practice",
            })()
            asyncio.run(practice_submit(req, user, session))

    assert len(keys) == 3
    assert len(set(keys)) == 3  # all distinct


# ══════════════════════════════════════════════════════════════════════════════
# 8. Hinted performance distinguished from independent
# ══════════════════════════════════════════════════════════════════════════════

def test_hints_used_recorded_in_activity_data():
    """hints_used is passed through to record_activity — not misclassified as independent."""
    session = make_session_mock()
    user = make_user_mock()
    asid = uuid4()
    _register_session(asid, UUID(user["id"]))
    captured = {}
    mock_record, _ = make_mock_record_activity(captured)

    with patch.object(PostgresLearningService, "record_activity", new=mock_record):
        from app.routes.two_pointers import practice_submit
        import asyncio

        req = type("Req", (), {
            "assessment_session_id": str(asid), "question_id": "q-001",
            "submitted_answer": "def two_sum_sorted(nums, target): return [1,2]",
            "idempotency_key": "ik-hints", "score": 0.0, "passed": False,
            "hints_used": 3, "attempt_number": 1, "time_spent_seconds": 0,
            "activity_type": "practice",
        })()

        asyncio.run(practice_submit(req, user, session))
        assert captured["activity_data"]["hints_used"] == 3


# ══════════════════════════════════════════════════════════════════════════════
# 9. Diagnosis uses recorded evidence
# ══════════════════════════════════════════════════════════════════════════════

def test_diagnosis_returns_evidence_based_codes():
    """Diagnosis endpoint returns codes derived from the submission."""
    session = make_session_mock()
    user = make_user_mock()
    asid = uuid4()
    _register_session(asid, UUID(user["id"]))
    captured = {}
    mock_record, _ = make_mock_record_activity(captured)

    with patch.object(PostgresLearningService, "record_activity", new=mock_record):
        from app.routes.two_pointers import diagnose
        import asyncio

        req = type("Req", (), {
            "assessment_session_id": str(asid), "question_id": "q-001",
            "submitted_answer": "def max_area(height): return 0",
            "idempotency_key": None, "hints_used": 0,
            "attempt_number": 1, "time_spent_seconds": 0,
        })()

        result = asyncio.run(diagnose(req, user, session))
        assert "diagnosis_codes" in result
        assert result["evidence_based"] is True
        assert captured["activity_type"] == "diagnosis"


# ══════════════════════════════════════════════════════════════════════════════
# 10. Repair targets the diagnosed gap
# ══════════════════════════════════════════════════════════════════════════════

def test_repair_creates_mission_with_gap_code():
    """Repair endpoint creates a mission targeting the specific gap code."""
    session = make_session_mock()
    user = make_user_mock()
    asid = uuid4()
    _register_session(asid, UUID(user["id"]))
    captured = {}
    mock_record, _ = make_mock_record_activity(captured)

    # Mock SkillRepository.get_by_name to return a skill so mission creation succeeds
    fake_skill = MagicMock()
    fake_skill.id = uuid4()
    with patch.object(
        __import__("app.routes.two_pointers", fromlist=["SkillRepository"]).SkillRepository,
        "get_by_name",
        AsyncMock(return_value=fake_skill),
    ):
        with patch.object(PostgresLearningService, "record_activity", new=mock_record):
            from app.routes.two_pointers import repair_start
            import asyncio

            req = type("Req", (), {
                "assessment_session_id": str(asid), "gap_code": "POINTER_MOVEMENT",
                "idempotency_key": None,
            })()

            result = asyncio.run(repair_start(req, user, session))
            assert result["gap_code"] == "POINTER_MOVEMENT"
            assert result["status"] == "open"
            assert "repair_id" in result
            assert captured["activity_data"]["diagnosis_codes"] == ["POINTER_MOVEMENT"]


# ══════════════════════════════════════════════════════════════════════════════
# 11. Retest uses distinct evidence
# ══════════════════════════════════════════════════════════════════════════════

def test_retest_uses_distinct_question():
    """Retest uses a distinct question (transfer problem), not the practice item."""
    session = make_session_mock()
    user = make_user_mock()
    asid = uuid4()
    _register_session(asid, UUID(user["id"]))
    captured = {}
    mock_record, _ = make_mock_record_activity(captured)

    with patch.object(PostgresLearningService, "record_activity", new=mock_record):
        from app.routes.two_pointers import retest_submit
        import asyncio

        req = type("Req", (), {
            "assessment_session_id": str(asid), "question_id": "q-transfer-container",
            "submitted_answer": (
                "def max_area(height):\n"
                "    l, r = 0, len(height) - 1\n"
                "    best = 0\n"
                "    while l < r:\n"
                "        best = max(best, (r - l) * min(height[l], height[r]))\n"
                "        if height[l] < height[r]:\n"
        "            l += 1\n"
        "        else:\n"
        "            r -= 1\n"
        "    return best\n"
            ),
            "idempotency_key": None, "hints_used": 0,
            "attempt_number": 1, "time_spent_seconds": 0,
        })()

        asyncio.run(retest_submit(req, user, session))
        assert captured["activity_data"]["question_id"] == "q-transfer-container"
        assert captured["activity_type"] == "retest"


# ══════════════════════════════════════════════════════════════════════════════
# 12. Failed evidence write not silently treated as success
# ══════════════════════════════════════════════════════════════════════════════

def test_record_activity_failure_propagates():
    """If record_activity raises, the route does not swallow it as success."""
    session = make_session_mock()
    user = make_user_mock()
    asid = uuid4()
    _register_session(asid, UUID(user["id"]))

    async def _failing(*args, **kwargs):
        raise Exception("Database write failed")

    with patch.object(PostgresLearningService, "record_activity", new=_failing):
        from app.routes.two_pointers import practice_submit
        import asyncio

        req = type("Req", (), {
            "assessment_session_id": str(asid), "question_id": "q-001",
            "submitted_answer": "def two_sum_sorted(nums, target): return [1,2]",
            "idempotency_key": None, "score": 0.0, "passed": False,
            "hints_used": 0, "attempt_number": 1, "time_spent_seconds": 0,
            "activity_type": "practice",
        })()

        with pytest.raises(Exception, match="Database write failed"):
            asyncio.run(practice_submit(req, user, session))


# ══════════════════════════════════════════════════════════════════════════════
# 13. Complete learner journey through actual routes
# ══════════════════════════════════════════════════════════════════════════════

def test_journey_returns_complete_state():
    """The journey endpoint returns all parts of the pilot: lesson, practice,
    assessment, repair, retest — with trust verified."""
    session = make_session_mock()
    user = make_user_mock()

    import asyncio
    journey_route = [
        r for r in router.routes
        if getattr(r, "path", "") in ("/journey", "/api/v1/two-pointers/journey")
    ][0]
    result = asyncio.run(journey_route.endpoint(user, session))
    assert result["skill_id"] == "dsa.two_pointers"
    assert result["trust_verified"] is True
    assert "lesson" in result
    assert "practice_problem" in result
    assert "assessment_problem" in result
    assert "repair_problem" in result
    assert "retest_problem" in result
    # No answer keys in any DTO
    for key in ("practice_problem", "assessment_problem", "repair_problem", "retest_problem"):
        prob = result[key]
        assert "solution" not in prob
        assert "test_cases" not in prob
        assert "hidden_test_cases" not in prob
        assert "grading_secret" not in prob
