from datetime import datetime,timezone,timedelta
from app.services.company_mock_policy import select_questions, remaining_seconds, score_practice

def q(i,skill="aptitude.percentages",**extra):
    return {"id":str(i),"version":"1","skill_id":skill,"format":"single",
            "options":["A","B"],"trust_status":"TRUSTED","serving_status":"PUBLISHED",
            "companies":[],**extra}

def test_only_public_released_unique_questions():
    good=[q(i) for i in range(5)]
    bad=[q(9,assessment_only=True),q(8,trust_status="UNVERIFIED"),q(7,cognitive_check={}),
         q(6,cognitive_protocol={}),q(0)]
    assert not select_questions(good+bad,"unified",{"aptitude.percentages":1},"python",5)
    assert len(select_questions(good,"unified",{"aptitude.percentages":1},"python",5))==5

def test_balanced_deterministic_selection():
    items=[q(i,"aptitude.percentages") for i in range(8)]+[q(i+10,"reasoning.series") for i in range(8)]
    weights={"aptitude.percentages":1,"reasoning.series":1}
    result=select_questions(items,"unified",weights,"python",5)
    assert result==select_questions(list(reversed(items)),"unified",weights,"python",5)
    assert len({x["skill_id"] for x in result})==2
    assert set(result[0])=={"id","version","skill_id"}

def test_deadline_and_unanswered_questions():
    now=datetime(2026,12,17,tzinfo=timezone.utc)
    assert remaining_seconds((now+timedelta(milliseconds=10)).isoformat(),now)==1
    assert remaining_seconds(now.isoformat(),now)==0
    assert remaining_seconds("bad",now)==0
    result=score_practice([{"id":"a"},{"id":"b"}],{"a":{"correct":True},"outside":{"correct":True}})
    assert result["score"]==50 and result["answered"]==1 and not result["mastery_credit"]


def test_repeat_practice_prefers_less_used_questions_within_domain():
    items=[q(i) for i in range(10)]
    weights={"aptitude.percentages":1}
    first=select_questions(items,"unified",weights,"python",5)
    second=select_questions(items,"unified",weights,"python",5,prior_use={x["id"]:1 for x in first})
    assert not ({x["id"] for x in first}&{x["id"] for x in second})
