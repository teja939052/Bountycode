import pytest
from fastapi import HTTPException

from app.routes.profile_stats import update_integration


@pytest.mark.asyncio
async def test_unpersisted_external_integration_is_not_acknowledged():
    with pytest.raises(HTTPException) as error:
        await update_integration(
            {"platform": "github", "username": "learner"},
            {"id": "user-1"},
        )
    assert error.value.status_code == 503
