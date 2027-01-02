import pytest
from fastapi import HTTPException

from app.routes import study_extended


@pytest.mark.asyncio
async def test_stub_30_day_plan_fails_with_canonical_horizon_guidance():
    with pytest.raises(HTTPException) as exc:
        await study_extended.get_30_day_plan("sde", "company", {"id": "learner"})
    assert exc.value.status_code == 503
    assert "canonical study horizon" in exc.value.detail


@pytest.mark.asyncio
async def test_stub_mock_oa_diagnosis_requires_owned_assessment():
    with pytest.raises(HTTPException) as exc:
        await study_extended.post_mock_oa_diagnosis({"answers": []}, {"id": "learner"})
    assert exc.value.status_code == 503
    assert "owned server-graded assessment session" in exc.value.detail
