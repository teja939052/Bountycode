import pytest
from fastapi import HTTPException

from app.routes.roles import record_activity


@pytest.mark.asyncio
async def test_client_supplied_role_score_cannot_be_recorded_as_evidence():
    with pytest.raises(HTTPException) as error:
        await record_activity(
            "sde",
            {"type": "assessment", "activity_id": "unknown", "passed": True, "score": 100},
            {"id": "user-1"},
        )
    assert error.value.status_code == 503
