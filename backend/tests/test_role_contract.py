"""Role endpoints must project canonical content and evidence."""

import pytest
from fastapi import HTTPException

from app.routes import roles
from app.services.role_content_service import record_role_activity


@pytest.mark.asyncio
async def test_role_activity_rejects_client_only_score():
    with pytest.raises(ValueError, match="server-graded attempt_id"):
        await record_role_activity("00000000-0000-0000-0000-000000000001", "sde", {"score": 100})


@pytest.mark.asyncio
async def test_role_route_translates_missing_attempt_to_422():
    with pytest.raises(HTTPException) as error:
        await roles.record_activity("sde", {}, user={"id": "00000000-0000-0000-0000-000000000001"})
    assert error.value.status_code == 422
