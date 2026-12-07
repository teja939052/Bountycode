from datetime import date,timedelta
import pytest
from app.services.daily_budget import saved_budget,budget_update,KEY
DAY=date(2026,12,7)
def test_daily_budget_is_date_scoped_and_preserves_profile():
    original={"preparation_preferences_v1":{"language":"java","targets":[]}}
    assert saved_budget(original,DAY)==(None,0)
    updated=budget_update(original,DAY,90,0)
    assert updated["preparation_preferences_v1"]==original["preparation_preferences_v1"]
    assert saved_budget(updated,DAY)==(90,1)
    assert saved_budget(updated,DAY+timedelta(days=1))==(None,0)
    assert budget_update(updated,DAY,90,0) is None
    assert budget_update(updated,DAY,90,1) is None
    with pytest.raises(ValueError):budget_update(updated,DAY,120,0)
    assert saved_budget(budget_update(updated,DAY,0,1),DAY)==(0,2)
@pytest.mark.parametrize("minutes",[-1,721,True,1.5])
def test_invalid_budget_rejected(minutes):
    with pytest.raises(ValueError):budget_update({},DAY,minutes,0)
