"""Retired aptitude aliases must not return fabricated results."""

import pytest
from fastapi import HTTPException

from app.routes import aptitude


@pytest.mark.asyncio
async def test_legacy_start_fails_with_canonical_migration():
    with pytest.raises(HTTPException) as error:
        await aptitude.start_legacy_test(user={"id": "student"})
    assert error.value.status_code == 410
    assert error.value.detail["canonical"] == "/api/v1/aptitude-tests"


@pytest.mark.asyncio
async def test_legacy_history_never_reports_empty_success():
    with pytest.raises(HTTPException) as error:
        await aptitude.get_legacy_history(user={"id": "student"})
    assert error.value.status_code == 410
