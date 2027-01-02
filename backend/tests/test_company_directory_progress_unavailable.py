import pytest
from fastapi import HTTPException
from starlette.requests import Request

from app.routes.company_directory import get_progress, save_progress


@pytest.mark.asyncio
async def test_company_progress_read_does_not_claim_an_empty_saved_state():
    with pytest.raises(HTTPException) as error:
        await get_progress("acme", {"id": "user-1"})
    assert error.value.status_code == 503


@pytest.mark.asyncio
async def test_company_progress_write_does_not_acknowledge_unpersisted_data():
    request = Request({"type": "http", "method": "POST", "path": "/", "headers": []})
    with pytest.raises(HTTPException) as error:
        await save_progress("acme", request, {"id": "user-1"})
    assert error.value.status_code == 503
