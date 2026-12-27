import pytest
from uuid import uuid4

from app.routes import company_prep


@pytest.mark.asyncio
async def test_company_prep_starts_the_canonical_oa(monkeypatch):
    captured = {}

    async def fake_start_oa(*, company, req, user, session):
        captured.update({"company": company, "request": req, "user": user, "session": session})
        return {"session_id": "oa-session-1", "company": company}

    from app.routes import oa
    monkeypatch.setattr(oa, "start_oa", fake_start_oa)
    user = {"id": str(uuid4()), "plan": "free"}
    session = object()

    result = await company_prep.start_company_assessment(
        "tcs",
        role="ninja",
        total_questions=20,
        duration_minutes=190,
        user=user,
        session=session,
    )

    assert result == {"session_id": "oa-session-1", "company": "tcs_nqt"}
    assert captured["company"] == "tcs_nqt"
    assert captured["request"].role == "ninja"
    assert captured["request"].verified_only is True
    assert captured["request"].total_questions == 20
    assert captured["request"].duration_minutes == 190
    assert captured["user"] == user
    assert captured["session"] is session
