from datetime import datetime,timezone,timedelta
from app.services.company_mock_policy import select_questions, remaining_seconds, score_practice, pool_coverage, skill_review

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


def test_availability_and_selection_share_exact_pool():
    weights={"aptitude.percentages":1,"reasoning.series":1}
    items=[q(i) for i in range(20)]+[q(20,"reasoning.series"),q(21,options=["A"," a "]),
          q(22,assessment_only=True),q(23),q(23)]
    coverage=pool_coverage(items,"unified",weights,"python")
    assert coverage["total"]==21
    assert coverage["covered_skills"]==2
    assert coverage["sizes"][-1]=={"count":20,"minutes":40,"available":True}
    focus={"reasoning.series":1}
    assert pool_coverage(items,"unified",focus,"python")["total"]==1
    assert select_questions(items,"unified",focus,"python",5)==[]
    assert len(select_questions(items,"unified",weights,"python",20))==20


def test_skill_review_distinguishes_incorrect_from_unanswered_and_sorts():
    bindings=[{"id":"a","skill_id":"dsa.arrays"},{"id":"b","skill_id":"dsa.arrays"},
              {"id":"c","skill_id":"sql.inner_join"},{"id":"d","skill_id":"reasoning.series"}]
    answers={"a":{"correct":False},"c":{"correct":True},"outside":{"correct":True},"d":{"correct":"true"}}
    rows=skill_review(bindings,answers)
    assert rows==[
        {"skill_id":"dsa.arrays","total":2,"answered":1,"correct":0,"incorrect":1,"unanswered":1},
        {"skill_id":"reasoning.series","total":1,"answered":0,"correct":0,"incorrect":0,"unanswered":1},
        {"skill_id":"sql.inner_join","total":1,"answered":1,"correct":1,"incorrect":0,"unanswered":0}]
