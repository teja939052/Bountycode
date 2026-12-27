"""Founder visibility for persisted formative module attempts."""

from datetime import datetime, timezone

import pytest

from app.models.learning import LearningSession
from app.services.founder_analytics import founder_overview
from tests.pg_release_fixture import release_pg


@pytest.mark.integration
@pytest.mark.asyncio
async def test_founder_overview_counts_persisted_module_attempts_without_promoting_evidence(
    release_pg,
):
    """Scored module submissions are visible, but are not independent proof."""
    factory, user_id = release_pg

    async with factory.begin() as session:
        session.add(
            LearningSession(
                user_id=user_id,
                lesson_id="module-metrics-fixture",
                content_version="fixture-v1",
                created_at=datetime.now(timezone.utc),
                submissions=[
                    {
                        "submission_id": "attempt-1",
                        "is_submission": True,
                        "result": {"correct": False},
                    },
                    {
                        "submission_id": "attempt-2",
                        "is_submission": True,
                        "result": {"correct": True},
                    },
                    {
                        "submission_id": "exploration-1",
                        "is_submission": False,
                        "result": {"correct": None},
                    },
                ],
            )
        )
        await session.flush()

        overview = await founder_overview(session, days=30)

    lessons = overview["launch_metrics"]["lessons"]
    assert lessons["module_attempts"] == 2
    assert lessons["module_passes"] == 1
    assert lessons["module_attempt_users"] == 1
    assert overview["launch_metrics"]["independent_mastery"]["attempts"] == 0
