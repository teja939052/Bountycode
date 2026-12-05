"""Usage tests migrated from removed Mongo collection mocks to the SQLAlchemy contract."""
from datetime import datetime, timezone, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4
import pytest
from app.services import usage

@pytest.fixture
def setup(monkeypatch):
    now=datetime.now(timezone.utc)
    user=SimpleNamespace(id=uuid4(),plan="free",monthly_reset_date=now,
        interviews_used=0,resumes_used=0,aptitude_used=0,daily_usage={"other":42})
    session=SimpleNamespace(commit=AsyncMock())
    class Context:
        async def __aenter__(self): return session
        async def __aexit__(self,*args): return False
    monkeypatch.setattr(usage,"get_session_factory",lambda:Context)
    locked=AsyncMock(return_value=user)
    monkeypatch.setattr(usage,"_locked",locked)
    return user,session,locked

@pytest.mark.asyncio
async def test_no_reset_for_new_user(setup):
    user,session,_=setup
    user.monthly_reset_date=None
    result=await usage.check_and_reset_monthly_usage(str(user.id))
    assert result["monthly_reset_date"] is not None
    session.commit.assert_awaited_once()

@pytest.mark.asyncio
async def test_no_reset_for_pro_user(setup):
    user,_,_=setup
    user.plan="pro"; user.monthly_reset_date=datetime.now(timezone.utc)-timedelta(days=60); user.interviews_used=100
    before=user.monthly_reset_date
    result=await usage.check_and_reset_monthly_usage(str(user.id))
    assert result["interviews_used"]==100 and result["monthly_reset_date"]==before

@pytest.mark.asyncio
async def test_reset_when_month_changed(setup):
    user,_,_=setup
    user.monthly_reset_date=datetime.now(timezone.utc)-timedelta(days=40)
    user.interviews_used=3;user.resumes_used=3;user.aptitude_used=5
    user.daily_usage={"other":42,usage._KEY:{"company_mocks_used":1,"predictions_used":3,"question_bank_used":5,"streak_repairs_used":1}}
    before=user.monthly_reset_date
    result=await usage.check_and_reset_monthly_usage(str(user.id))
    assert result["monthly_reset_date"]>before
    for key in usage._COUNTERS.values(): assert result[key]==0
    assert user.daily_usage["other"]==42

@pytest.mark.asyncio
async def test_no_reset_within_same_month(setup):
    user,_,_=setup
    user.interviews_used=1; before=user.monthly_reset_date
    result=await usage.check_and_reset_monthly_usage(str(user.id))
    assert result["interviews_used"]==1 and user.monthly_reset_date==before

@pytest.mark.asyncio
@pytest.mark.parametrize("plan",["pro","lifetime"])
async def test_premium_user_can_use_known_feature(setup,plan):
    user,_,_=setup
    user.plan=plan;user.interviews_used=999
    assert await usage.can_use_feature(str(user.id),"interview")== (True,"")

@pytest.mark.asyncio
@pytest.mark.parametrize("feature",["interview","resume","aptitude"])
async def test_free_user_at_and_over_limit(setup,feature):
    user,_,_=setup
    key=usage._COUNTERS[feature];limit=usage._limits()[feature]
    for delta in (0,1):
        setattr(user,key,limit+delta)
        allowed,message=await usage.can_use_feature(str(user.id),feature)
        assert not allowed and "limit" in message.lower()

@pytest.mark.asyncio
async def test_free_user_within_limit(setup):
    user,_,_=setup
    user.interviews_used=0
    assert await usage.can_use_feature(str(user.id),"interview")==(True,"")

@pytest.mark.asyncio
async def test_unknown_feature_and_user_denied(setup):
    user,_,locked=setup
    assert not (await usage.can_use_feature(str(user.id),"unknown_feature"))[0]
    locked.return_value=None
    assert not (await usage.can_use_feature(str(user.id),"interview"))[0]

@pytest.mark.asyncio
async def test_mark_feature_used_increments_column_and_json_counter(setup):
    user,session,_=setup
    await usage.mark_feature_used(str(user.id),"interview")
    await usage.mark_feature_used(str(user.id),"question_bank")
    assert user.interviews_used==1
    assert user.daily_usage[usage._KEY]["question_bank_used"]==1
    assert user.daily_usage["other"]==42
    assert session.commit.await_count==2

@pytest.mark.asyncio
async def test_mark_feature_used_does_not_increment_for_pro(setup):
    user,_,_=setup
    user.plan="pro";user.interviews_used=100
    await usage.mark_feature_used(str(user.id),"interview")
    assert user.interviews_used==100

@pytest.mark.asyncio
async def test_auth_context_survives_monthly_usage_refresh(setup):
    user,_,_=setup
    result=await usage.check_and_reset_monthly_usage({"id":str(user.id),"email":"student@example.com","is_admin":False,"role":None})
    assert result["email"]=="student@example.com" and result["is_admin"] is False and result["role"] is None
    assert result["interviews_limit"]==usage._limits()["interview"]
