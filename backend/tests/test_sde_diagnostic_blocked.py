"""Unpersisted SDE diagnostic stubs must not acknowledge fake evidence."""
import pytest
from fastapi import HTTPException

from app.routes import sde_diagnostic


@pytest.mark.asyncio
async def test_unavailable_sde_diagnostic_fails_closed():
    with pytest.raises(HTTPException) as get_error:
        await sde_diagnostic.get_sde_diagnostic(user={"id": "fixture-user"})
    assert get_error.value.status_code == 503

    with pytest.raises(HTTPException) as submit_error:
        await sde_diagnostic.submit_sde_diagnostic(
            {"q1": "answer"}, user={"id": "fixture-user"}
        )
    assert submit_error.value.status_code == 503
