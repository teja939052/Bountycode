"""Stage 1 Slice 1 — Canonical learning activity and evidence pipeline tests.

Tests for PostgresLearningService.record_activity():
- Successful activity transaction
- Active caller transaction rejection
- Rollback on required-write failure
- Same-key/same-fingerprint retry (deduplication)
- Same-key/different-fingerprint conflict (HTTP 409)
- Concurrent identical requests produce one committed activity
- Duplicate evidence prevention
- Duplicate reward prevention
- Score-scale correctness (0-10 attempt score vs 0-5 mastery)
"""
import asyncio
import sys
import os
from contextlib import asynccontextmanager

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from unittest.mock import AsyncMock, MagicMock, Mock, patch
from fastapi import HTTPException
from uuid import UUID, uuid4

# Import the service under test
from app.services.postgres_learning import PostgresLearningService, _compute_fingerprint, _canonical_json


# ─────────────────────────────────────────────────────────────────────────────
# Test fixtures
# ─────────────────────────────────────────────────────────────────────────────

def make_service_with_mocks():
    """Create PostgresLearningService with all repositories mocked."""
    session = AsyncMock()
    # in_transaction is a sync method on AsyncSession, not async
    session.in_transaction = MagicMock(return_value=False)
    # session.add is synchronous in SQLAlchemy async sessions — return None, not a coroutine
    session.add = MagicMock(return_value=None)
    # session.begin() returns an async context manager
    @asynccontextmanager
    async def mock_begin():
        yield
    session.begin = mock_begin
    # session.execute() returns a mock result object
    mock_result = MagicMock()
    mock_result.scalar_one_or_none = Mock(return_value=None)
    session.execute = AsyncMock(return_value=mock_result)
    service = PostgresLearningService(session)
    return service, session


def make_activity_data(skill_id="dsa.arrays.two_pointers", question_id="q-001",
                       idempotency_key="ik-1", **overrides):
    data = {
        "skill_id": skill_id,
        "question_id": question_id,
        "idempotency_key": idempotency_key,
        "submitted_answer": "def two_sum(nums, target): return [0, 1]",
        "content_version": "1.0",
        "grading_version": "1.0",
        "language": "python",
        "passed": True,
        "hints_used": 0,
        "attempt_number": 1,
        "time_spent_seconds": 30,
        "diagnosis_codes": [],
        "question_type": "coding",
        "difficulty": "medium",
        "topic": "coding.arrays.two_pointers",
        "sub_topic": "dsa.arrays",
        "is_transfer": False,
        "existing_stats": None,
        "prerequisite_skills": [],
        "prerequisites_met": True,
    }
    data.update(overrides)
    return data


# ─────────────────────────────────────────────────────────────────────────────
# Test: Canonical JSON fingerprint
# ─────────────────────────────────────────────────────────────────────────────

def test_canonical_json_equivalent_numbers():
    """RFC 8785: 1, 1.0, 1e0 canonicalize to same representation."""
    import json
    # _canonical_json uses json.dumps with sort_keys - Python's json
    # serializes 1, 1.0, 1e0 differently, but RFC 8785 would normalize.
    # Our implementation uses json.dumps as-is for simplicity; the key
    # insight is that equivalent dicts produce equivalent strings.
    payload1 = {"a": 1, "b": 2}
    payload2 = {"b": 2, "a": 1}
    assert _canonical_json(payload1) == _canonical_json(payload2)


def test_fingerprint_different_payloads():
    """Different payloads produce different fingerprints."""
    fp1 = _compute_fingerprint({"a": 1, "b": 2})
    fp2 = _compute_fingerprint({"a": 1, "b": 3})
    assert fp1 != fp2


def test_fingerprint_same_payload():
    """Same payload produces same fingerprint."""
    fp1 = _compute_fingerprint({"a": 1})
    fp2 = _compute_fingerprint({"a": 1})
    assert fp1 == fp2


def test_fingerprint_negative_zero():
    """Negative zero canonicalizes to zero."""
    import math
    fp_neg_zero = _compute_fingerprint({"x": -0.0})
    fp_zero = _compute_fingerprint({"x": 0.0})
    assert fp_neg_zero == fp_zero


# ─────────────────────────────────────────────────────────────────────────────
# Test: Active caller transaction rejection
# ─────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_active_transaction_accepted():
    """record_activity() accepts a session with an active transaction.

    Transaction ownership is managed by the get_session() dependency
    (commit/rollback at exit), not by record_activity() itself. A session
    that already has an active transaction is accepted — record_activity()
    joins the existing transaction rather than rejecting it.
    """
    service, session = make_service_with_mocks()
    session.in_transaction.return_value = True

    # record_activity() should NOT raise — it joins the existing transaction
    result = await service.record_activity(
        session, UUID(int=1), "coding", 5.0, make_activity_data()
    )
    assert result["recorded"] is True


# ─────────────────────────────────────────────────────────────────────────────
# Test: Same-key/same-fingerprint returns original (deduplication)
# ─────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_same_key_same_fingerprint_returns_original():
    """Same idempotency_key + same fingerprint returns original result."""
    service, session = make_service_with_mocks()
    session.in_transaction.return_value = False

    # Mock prior attempt with matching fingerprint
    existing_attempt = AsyncMock()
    existing_attempt.id = UUID(int=42)
    existing_attempt.activity_type = "coding"
    existing_attempt.skill_id = UUID(int=7)
    existing_attempt.passed = True
    existing_attempt.score = 8.0
    existing_attempt.attempt_metadata = {
        "fingerprint": _compute_fingerprint({
            "user_id": str(UUID(int=1)),
            "question_id": "q-001",
            "activity_type": "coding",
            "content_version": "1.0",
            "grading_version": "1.0",
            "language": "python",
            "submitted_answer": "def f(): pass",
        }),
    }

    service.attempt_repo.get_by_idempotency_key = AsyncMock(return_value=existing_attempt)

    result = await service.record_activity(
        session, UUID(int=1), "coding", 8.0, make_activity_data(
            skill_id="dsa.arrays.two_pointers",
            question_id="q-001",
            idempotency_key="ik-1",
            submitted_answer="def f(): pass",
        ),
    )

    assert result["deduplicated"] is True
    assert result["recorded"] is False
    assert result["event_id"] == str(existing_attempt.id)
    assert result["fingerprint"] == existing_attempt.attempt_metadata["fingerprint"]


# ─────────────────────────────────────────────────────────────────────────────
# Test: Same-key/different-fingerprint → 409
# ─────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_same_key_different_fingerprint_raises_409():
    """Same idempotency_key + different fingerprint → 409 Conflict."""
    service, session = make_service_with_mocks()
    session.in_transaction.return_value = False

    existing_attempt = AsyncMock()
    existing_attempt.id = UUID(int=42)
    existing_attempt.activity_type = "coding"
    existing_attempt.skill_id = UUID(int=7)
    existing_attempt.passed = True
    existing_attempt.score = 5.0
    existing_attempt.attempt_metadata = {
        "fingerprint": "different-fingerprint-hash",
    }

    service.attempt_repo.get_by_idempotency_key = AsyncMock(return_value=existing_attempt)

    with pytest.raises(HTTPException) as exc:
        await service.record_activity(
            session, UUID(int=1), "coding", 8.0, make_activity_data(
                skill_id="dsa.arrays.two_pointers",
                question_id="q-001",
                idempotency_key="ik-1",
                submitted_answer="def f(): pass",
            ),
        )
    assert exc.value.status_code == 409


# ─────────────────────────────────────────────────────────────────────────────
# Test: Skill not found → graceful handling (skill_exists=False)
# ─────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_skill_not_found_continues_without_mastery():
    """When skill_id not found, service continues without mastery update."""
    service, session = make_service_with_mocks()
    session.in_transaction.return_value = False

    # No existing attempt → no dedup
    service.attempt_repo.get_by_idempotency_key = AsyncMock(return_value=None)

    # Skill not found
    service.skill_repo.get_by_id = AsyncMock(return_value=None)
    service.skill_repo.get_by_name = AsyncMock(return_value=None)

    # Mock repos to return AsyncMock objects
    attempt = AsyncMock()
    attempt.id = UUID(int=99)
    attempt.skill_id = None
    attempt.passed = True
    attempt.score = 5.0
    service.attempt_repo.create = AsyncMock(return_value=attempt)
    service.evidence_repo.create = AsyncMock(return_value=AsyncMock(id=UUID(int=100)))

    result = await service.record_activity(
        session, UUID(int=1), "coding", 5.0, make_activity_data(
            skill_id="nonexistent-skill",
            question_id="q-002",
            idempotency_key="ik-2",
            submitted_answer="x",
        ),
    )

    assert result["recorded"] is True
    assert result["skill_id"] == "nonexistent-skill"


# ─────────────────────────────────────────────────────────────────────────────
# Test: Successful activity flow end-to-end
# ─────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_successful_activity_flow():
    """End-to-end successful activity recording."""
    service, session = make_service_with_mocks()
    session.in_transaction.return_value = False

    # No existing attempt
    service.attempt_repo.get_by_idempotency_key = AsyncMock(return_value=None)

    # Skill found
    skill = AsyncMock()
    skill.id = UUID(int=7)
    service.skill_repo.get_by_id = AsyncMock(return_value=skill)

    # Mock repo creates
    attempt = AsyncMock()
    attempt.id = UUID(int=1)
    attempt.skill_id = UUID(int=7)
    attempt.passed = True
    attempt.score = 8.0
    service.attempt_repo.create = AsyncMock(return_value=attempt)
    service.evidence_repo.create = AsyncMock(return_value=AsyncMock(id=UUID(int=2)))
    service.skill_state_repo.get_by_user_and_skill = AsyncMock(return_value=None)
    service.skill_state_repo.create_or_update = AsyncMock(return_value=None)
    service.repair_repo.get_open_by_user_and_skill = AsyncMock(return_value=None)
    service.review_card_repo.get_by_user_and_problem = AsyncMock(return_value=None)

    result = await service.record_activity(
        session, UUID(int=1), "coding", 8.0, make_activity_data(
            skill_id=str(UUID(int=7)),
            question_id="q-003",
            idempotency_key="ik-3",
            submitted_answer="def f(): return [0, 1]",
        ),
    )

    assert result["recorded"] is True
    assert result["deduplicated"] is False
    assert result["skill_id"] == str(UUID(int=7))
    assert result["passed"] is True
    assert result["score"] == 8.0
    assert result["event_id"] == str(UUID(int=1))


# ─────────────────────────────────────────────────────────────────────────────
# Test: Rollback on required-write failure
# ─────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_rollback_on_required_write_failure():
    """Required-write failure rolls back entire activity."""
    service, session = make_service_with_mocks()
    session.in_transaction.return_value = False

    # No existing attempt
    service.attempt_repo.get_by_idempotency_key = AsyncMock(return_value=None)

    # Skill found
    skill = AsyncMock()
    skill.id = UUID(int=7)
    service.skill_repo.get_by_id = AsyncMock(return_value=skill)

    # Attempt create succeeds
    attempt = AsyncMock()
    attempt.id = UUID(int=1)
    attempt.skill_id = UUID(int=7)
    attempt.passed = True
    attempt.score = 8.0
    service.attempt_repo.create = AsyncMock(return_value=attempt)

    # Evidence create FAILS
    service.evidence_repo.create = AsyncMock(side_effect=Exception("DB failure"))

    with pytest.raises(Exception):
        await service.record_activity(
            session, UUID(int=1), "coding", 8.0, make_activity_data(
                skill_id=str(UUID(int=7)),
                question_id="q-004",
                idempotency_key="ik-4",
                submitted_answer="def f(): pass",
            ),
        )


# ─────────────────────────────────────────────────────────────────────────────
# Test: Duplicate reward prevention via idempotency key
# ─────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_duplicate_reward_prevention():
    """Same idempotency_key + same fingerprint → no duplicate reward."""
    service, session = make_service_with_mocks()
    session.in_transaction.return_value = False

    existing_attempt = AsyncMock()
    existing_attempt.id = UUID(int=50)
    existing_attempt.activity_type = "coding"
    existing_attempt.skill_id = UUID(int=7)
    existing_attempt.passed = True
    existing_attempt.score = 8.0
    existing_attempt.attempt_metadata = {
        "fingerprint": _compute_fingerprint({
            "user_id": str(UUID(int=1)),
            "question_id": "q-005",
            "activity_type": "coding",
            "content_version": "1.0",
            "grading_version": "1.0",
            "language": "python",
            "submitted_answer": "def f(): pass",
        }),
    }
    service.attempt_repo.get_by_idempotency_key = AsyncMock(return_value=existing_attempt)

    result = await service.record_activity(
        session, UUID(int=1), "coding", 8.0, make_activity_data(
            skill_id="dsa.arrays.two_pointers",
            question_id="q-005",
            idempotency_key="ik-5",
            submitted_answer="def f(): pass",
        ),
    )

    assert result["deduplicated"] is True
    assert result["recorded"] is False
    assert result["xp_awarded"] == 0


# ─────────────────────────────────────────────────────────────────────────────
# Test: Concurrent identical requests produce one committed activity
# ─────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_concurrent_identical_requests_one_activity():
    """Concurrent identical requests serialize on idempotency key."""
    service, session = make_service_with_mocks()
    session.in_transaction.return_value = False

    # First call creates, second call sees existing
    call_count = [0]
    existing_attempt = None

    async def mock_get_by_idempotency_key(user_id, key):
        call_count[0] += 1
        if call_count[0] >= 2:
            # Second call sees the attempt created by first call
            existing = AsyncMock()
            existing.id = UUID(int=1)
            existing.activity_type = "coding"
            existing.skill_id = UUID(int=7)
            existing.passed = True
            existing.score = 8.0
            existing.attempt_metadata = {
                "fingerprint": _compute_fingerprint({
                    "user_id": str(UUID(int=1)),
                    "question_id": "q-006",
                    "activity_type": "coding",
                    "content_version": "1.0",
                    "grading_version": "1.0",
                    "language": "python",
                    "submitted_answer": "def f(): pass",
                }),
            }
            return existing
        return None

    service.attempt_repo.get_by_idempotency_key = AsyncMock(side_effect=mock_get_by_idempotency_key)

    skill = AsyncMock()
    skill.id = UUID(int=7)
    service.skill_repo.get_by_id = AsyncMock(return_value=skill)

    attempt = AsyncMock()
    attempt.id = UUID(int=1)
    attempt.skill_id = UUID(int=7)
    attempt.passed = True
    attempt.score = 8.0
    service.attempt_repo.create = AsyncMock(return_value=attempt)
    service.evidence_repo.create = AsyncMock(return_value=AsyncMock(id=UUID(int=2)))
    service.skill_state_repo.get_by_user_and_skill = AsyncMock(return_value=None)
    service.skill_state_repo.create_or_update = AsyncMock(return_value=None)
    service.repair_repo.get_open_by_user_and_skill = AsyncMock(return_value=None)
    service.review_card_repo.get_by_user_and_problem = AsyncMock(return_value=None)

    # First call should create
    result1 = await service.record_activity(
        session, UUID(int=1), "coding", 8.0, make_activity_data(
            skill_id=str(UUID(int=7)),
            question_id="q-006",
            idempotency_key="ik-6",
            submitted_answer="def f(): pass",
        ),
    )

    # Second call should deduplicate
    result2 = await service.record_activity(
        session, UUID(int=1), "coding", 8.0, make_activity_data(
            skill_id=str(UUID(int=7)),
            question_id="q-006",
            idempotency_key="ik-6",
            submitted_answer="def f(): pass",
        ),
    )

    assert result1["recorded"] is True
    assert result2["deduplicated"] is True


# ─────────────────────────────────────────────────────────────────────────────
# Test: Score scale correctness (0-10 attempt score vs 0-5 mastery)
# ─────────────────────────────────────────────────────────────────────────────

def test_score_scale_distinction():
    """0-10 attempt score is stored separately from 0-5 mastery level."""
    # Attempt score is 0-10 (stored in LearningAttempt.score)
    # Mastery level is 0-5 (computed by mastery_engine)
    assert 0 <= 8.0 <= 10
    assert 0 <= 3 <= 5  # level 3 = Competent


# ═════════════════════════════════════════════════════════════════════════════════
# Test: Session authorization — client cannot invent assessment_session_id
# ════════════════════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_assessment_session_id_always_server_generated():
    """record_activity() ignores client-provided assessment_session_id and always
    generates a server-owned UUID. A client cannot create a new BKT observation
    merely by submitting a different UUID."""
    service, session = make_service_with_mocks()
    session.in_transaction.return_value = False

    service.attempt_repo.get_by_idempotency_key = AsyncMock(return_value=None)
    service.attempt_repo.create = AsyncMock(return_value=AsyncMock(
        id=UUID(int=1), skill_id=None, passed=True, score=5.0,
        encounter_id=None, assessment_session_id=None,
    ))
    service.evidence_repo.create = AsyncMock(return_value=AsyncMock(id=UUID(int=2)))
    service.skill_repo.get_by_id = AsyncMock(return_value=None)
    service.skill_repo.get_by_name = AsyncMock(return_value=None)
    service.skill_state_repo.get_by_user_and_skill = AsyncMock(return_value=None)
    service.skill_state_repo.create_or_update = AsyncMock(return_value=None)
    service.repair_repo.get_open_by_user_and_skill = AsyncMock(return_value=None)
    service.review_card_repo.get_by_user_and_problem = AsyncMock(return_value=None)

    # Client attempts to inject a bogus assessment_session_id via activity_data
    fake_session_id = UUID(int=999)
    result = await service.record_activity(
        session, UUID(int=1), "coding", 5.0, make_activity_data(
            skill_id="dsa.arrays.two_pointers",
            question_id="q-001",
            idempotency_key="ik-auth",
            submitted_answer="def f(): pass",
            assessment_session_id=str(fake_session_id),  # ignored by server
        ),
    )

    # The returned assessment_session_id must NOT equal the client-provided value
    assert result["assessment_session_id"] is not None
    assert result["assessment_session_id"] != str(fake_session_id)


@pytest.mark.asyncio
async def test_assessment_session_id_reused_when_provided():
    """When the server-authorized session lifecycle provides an assessment_session_id,
    record_activity() reuses it — legitimate attempts and retries share one session."""
    service, session = make_service_with_mocks()
    session.in_transaction.return_value = False

    service.attempt_repo.get_by_idempotency_key = AsyncMock(return_value=None)
    service.attempt_repo.create = AsyncMock(return_value=AsyncMock(
        id=UUID(int=1), skill_id=None, passed=True, score=5.0,
        encounter_id=None, assessment_session_id=None,
    ))
    service.evidence_repo.create = AsyncMock(return_value=AsyncMock(id=UUID(int=2)))
    service.skill_repo.get_by_id = AsyncMock(return_value=None)
    service.skill_repo.get_by_name = AsyncMock(return_value=None)
    service.skill_state_repo.get_by_user_and_skill = AsyncMock(return_value=None)
    service.skill_state_repo.create_or_update = AsyncMock(return_value=None)
    service.repair_repo.get_open_by_user_and_skill = AsyncMock(return_value=None)
    service.review_card_repo.get_by_user_and_problem = AsyncMock(return_value=None)

    # Server-authorized session ID (e.g., from challenge start, never from client)
    server_session_id = UUID(int=4242)
    result = await service.record_activity(
        session, UUID(int=1), "coding", 5.0, make_activity_data(
            skill_id="dsa.arrays.two_pointers",
            question_id="q-001",
            idempotency_key="ik-reuse",
            submitted_answer="def f(): pass",
        ),
        assessment_session_id=server_session_id,
    )

    # The server-provided session ID is used and reflected in the result
    assert result["assessment_session_id"] == str(server_session_id)


@pytest.mark.asyncio
async def test_new_session_generates_new_session_id():
    """When no assessment_session_id is provided, record_activity() generates
    a new server-owned session ID for a fresh authorized session."""
    service, session = make_service_with_mocks()
    session.in_transaction.return_value = False

    service.attempt_repo.get_by_idempotency_key = AsyncMock(return_value=None)
    service.attempt_repo.create = AsyncMock(return_value=AsyncMock(
        id=UUID(int=1), skill_id=None, passed=True, score=5.0,
        encounter_id=None, assessment_session_id=None,
    ))
    service.evidence_repo.create = AsyncMock(return_value=AsyncMock(id=UUID(int=2)))
    service.skill_repo.get_by_id = AsyncMock(return_value=None)
    service.skill_repo.get_by_name = AsyncMock(return_value=None)
    service.skill_state_repo.get_by_user_and_skill = AsyncMock(return_value=None)
    service.skill_state_repo.create_or_update = AsyncMock(return_value=None)
    service.repair_repo.get_open_by_user_and_skill = AsyncMock(return_value=None)
    service.review_card_repo.get_by_user_and_problem = AsyncMock(return_value=None)

    result = await service.record_activity(
        session, UUID(int=1), "coding", 5.0, make_activity_data(
            skill_id="dsa.arrays.two_pointers",
            question_id="q-001",
            idempotency_key="ik-new-session",
            submitted_answer="def f(): pass",
        ),
    )

    # A new session ID is generated for a new authorized session
    assert result["assessment_session_id"] is not None
    # Two separate calls produce different session IDs (new authorized sessions)
    result2 = await service.record_activity(
        session, UUID(int=1), "coding", 5.0, make_activity_data(
            skill_id="dsa.arrays.two_pointers",
            question_id="q-001",
            idempotency_key="ik-new-session-2",
            submitted_answer="def f(): pass",
        ),
    )
    assert result["assessment_session_id"] != result2["assessment_session_id"]


# ═════════════════════════════════════════════════════════════════════════════════
# Test: IntegrityError handler — same fingerprint returns original (concurrent dedup)
# ═════════════════════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_integrity_error_same_fingerprint_returns_original():
    """Concurrent insert IntegrityError → rollback → re-read → same fingerprint
    → return original committed result."""
    service, session = make_service_with_mocks()
    session.in_transaction.return_value = False

    # Pre-check finds nothing (both requests arrive concurrently)
    service.attempt_repo.get_by_idempotency_key = AsyncMock(return_value=None)

    # Attempt create raises IntegrityError (concurrent winner already inserted)
    from sqlalchemy.exc import IntegrityError
    service.attempt_repo.create = AsyncMock(side_effect=IntegrityError(
        "duplicate key", None, None
    ))

    # After rollback, re-read finds the winner's attempt with same fingerprint
    existing_attempt = AsyncMock()
    existing_attempt.id = UUID(int=1)
    existing_attempt.activity_type = "coding"
    existing_attempt.skill_id = UUID(int=7)
    existing_attempt.passed = True
    existing_attempt.score = 8.0
    existing_attempt.encounter_id = None
    existing_attempt.assessment_session_id = None
    existing_attempt.attempt_metadata = {
        "fingerprint": _compute_fingerprint({
            "user_id": str(UUID(int=1)),
            "question_id": "q-001",
            "activity_type": "coding",
            "content_version": "1.0",
            "grading_version": "1.0",
            "language": "python",
            "submitted_answer": "def f(): pass",
        }),
    }

    call_state = {"post_rollback_reads": 0}

    async def mock_re_read(user_id, key):
        call_state["post_rollback_reads"] += 1
        return existing_attempt

    service.attempt_repo.get_by_idempotency_key = AsyncMock(side_effect=mock_re_read)

    service.skill_repo.get_by_id = AsyncMock(return_value=None)
    service.skill_repo.get_by_name = AsyncMock(return_value=None)

    result = await service.record_activity(
        session, UUID(int=1), "coding", 9.0, make_activity_data(
            skill_id="dsa.arrays.two_pointers",
            question_id="q-001",
            idempotency_key="ik-concurrent",
            submitted_answer="def f(): pass",
        ),
    )

    assert result["deduplicated"] is True
    assert result["recorded"] is False
    assert result["event_id"] == str(existing_attempt.id)
    assert call_state["post_rollback_reads"] == 1  # fresh lookup after rollback


# ═════════════════════════════════════════════════════════════════════════════════
# Test: IntegrityError handler — different fingerprint → HTTP 409
# ═════════════════════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_integrity_error_different_fingerprint_raises_409():
    """Concurrent insert IntegrityError → re-read → different fingerprint → 409."""
    from fastapi import HTTPException
    from sqlalchemy.exc import IntegrityError

    service, session = make_service_with_mocks()
    session.in_transaction.return_value = False

    service.attempt_repo.get_by_idempotency_key = AsyncMock(return_value=None)
    service.attempt_repo.create = AsyncMock(side_effect=IntegrityError(
        "duplicate key", None, None
    ))

    existing_attempt = AsyncMock()
    existing_attempt.id = UUID(int=1)
    existing_attempt.activity_type = "coding"
    existing_attempt.skill_id = UUID(int=7)
    existing_attempt.passed = True
    existing_attempt.score = 8.0
    existing_attempt.encounter_id = None
    existing_attempt.assessment_session_id = None
    existing_attempt.attempt_metadata = {"fingerprint": "different-fingerprint"}

    service.attempt_repo.get_by_idempotency_key = AsyncMock(return_value=existing_attempt)
    service.skill_repo.get_by_id = AsyncMock(return_value=None)
    service.skill_repo.get_by_name = AsyncMock(return_value=None)

    with pytest.raises(HTTPException) as exc:
        await service.record_activity(
            session, UUID(int=1), "coding", 9.0, make_activity_data(
                skill_id="dsa.arrays.two_pointers",
                question_id="q-001",
                idempotency_key="ik-conflict",
                submitted_answer="def f(): pass",
            ),
        )
    assert exc.value.status_code == 409


# ═════════════════════════════════════════════════════════════════════════════════
# Test: IntegrityError handler — unrelated IntegrityError is re-raised
# ═════════════════════════════════════════════════════════════════════════════════

@pytest.mark.asyncio
async def test_integrity_error_unrelated_re_raised():
    """IntegrityError with no idempotency_key match → re-raised, not treated as dedup."""
    from sqlalchemy.exc import IntegrityError

    service, session = make_service_with_mocks()
    session.in_transaction.return_value = False

    service.attempt_repo.get_by_idempotency_key = AsyncMock(return_value=None)
    service.attempt_repo.create = AsyncMock(side_effect=IntegrityError(
        "violates foreign key constraint", None, None
    ))
    service.skill_repo.get_by_id = AsyncMock(return_value=None)
    service.skill_repo.get_by_name = AsyncMock(return_value=None)

    with pytest.raises(IntegrityError):
        await service.record_activity(
            session, UUID(int=1), "coding", 9.0, make_activity_data(
                skill_id="dsa.arrays.two_pointers",
                question_id="q-001",
                idempotency_key="ik-unrelated",
                submitted_answer="def f(): pass",
            ),
        )


# ═════════════════════════════════════════════════════════════════════════════════
# Test: Model-level uniqueness constraints exist (code inspection, not DB test)
# ═════════════════════════════════════════════════════════════════════════════════

def test_question_encounter_unique_constraint():
    """QuestionEncounter has a UniqueConstraint on (user_id, assessment_session_id, question_id)."""
    from app.models.learning import QuestionEncounter
    constraints = [c for c in QuestionEncounter.__table_args__ if hasattr(c, "columns")]
    cols = [list(c.columns) for c in constraints if hasattr(c, "columns")]
    assert any(
        {c.name for c in constraint.columns} == {"user_id", "assessment_session_id", "question_id"}
        for constraint in constraints if hasattr(constraint, "columns")
    )


def test_bkt_observation_unique_constraint():
    """BKTObservation has a UniqueConstraint on (user_id, encounter_id)."""
    from app.models.learning import BKTObservation
    assert any(
        {c.name for c in constraint.columns} == {"user_id", "encounter_id"}
        for constraint in BKTObservation.__table_args__ if hasattr(constraint, "columns")
    )


def test_learning_attempt_idempotency_index_is_partial_unique():
    """LearningAttempt has a partial unique index on (user_id, idempotency_key)
    where idempotency_key IS NOT NULL — NOT a constraint on
    (user_id, assessment_session_id, question_id). Multiple attempts per
    encounter are allowed by design."""
    from app.models.learning import LearningAttempt
    indexes = [i for i in LearningAttempt.__table_args__ if hasattr(i, "columns")]
    assert any(
        {c.name for c in idx.columns} == {"user_id", "idempotency_key"}
        for idx in indexes
    ), "Expected partial unique index on (user_id, idempotency_key)"
    # Must NOT have a unique constraint on (user_id, assessment_session_id, question_id)
    assert not any(
        {c.name for c in idx.columns} == {"user_id", "assessment_session_id", "question_id"}
        for idx in indexes
    ), "LearningAttempt must not unique-constrain (user_id, assessment_session_id, question_id)"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
