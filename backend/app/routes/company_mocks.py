"""Timed placement practice using the existing owned learning-session table.

The former company mock routes depended on retired synchronous question APIs
and a nonexistent attempt metadata field. This replacement offers timed,
server-scored formative MCQ practice only. Coding and official hiring mocks
remain unavailable until a reviewed reserved inventory and judge are certified.
"""
from datetime import datetime, timezone, timedelta
from collections import Counter
from uuid import UUID, uuid4
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from app.middleware.auth import get_current_user
from app.database import get_session
from app.models.learning import LearningSession, Skill
from app.services.company_lens import company_id, directory, preparation_weights, selected_role
from app.services.company_mock_policy import SIZES, select_questions, remaining_seconds, score_practice, pool_coverage, skill_review
from app.services.released_assessment import _lock_user
from app.services.question_store import find, get_grading_question
from app.services.question_release import public_question
from app.services.cognitive_evidence import record_exposure
from app.services.practice_walkthrough import project_choice_review
from app.services.practice_visuals import practice_visuals

router=APIRouter(prefix="/api/v1/company-mocks",tags=["company-mocks"])
STATE="company_mock_practice"
VERSION="company-mock-practice-v1"
PREFIX="company-mock-practice:"

class StartPractice(BaseModel):
    role: str=Field(default="",max_length=100)
    language: str=Field(default="python",max_length=20)
    count: int=Field(default=5,strict=True)
    skill_id: str=Field(default="",max_length=200)

class Choice(BaseModel):
    question_id: str=Field(min_length=1,max_length=255)
    version: str=Field(min_length=1,max_length=100)
    option_id: int=Field(ge=0,le=5,strict=True)

def uid(user):
    return UUID(str(user["id"]))

def now():
    return datetime.now(timezone.utc)

def state(row):
    return row.simulation_states or {}

def answers(row):
    return (row.step_results or {}).get("answers",{})

def finish(row, stamp, reason="finished"):
    if not row.completed:
        row.completed=True
        row.completed_at=stamp
        row.simulation_states={**state(row),"completion_reason":reason}

async def owned(session,user,session_id):
    key=uid(user)
    await _lock_user(session,key)
    row=(await session.execute(select(LearningSession).where(
        LearningSession.id==session_id,LearningSession.user_id==key,
        LearningSession.state==STATE,LearningSession.content_version==VERSION,
        LearningSession.lesson_id.startswith(PREFIX)).with_for_update())).scalar_one_or_none()
    if row is None:
        raise HTTPException(404,"Timed practice session not found")
    return row

async def view(session,row):
    s=state(row)
    stamp=now()
    remaining=remaining_seconds(s.get("ends_at"),stamp)
    if not remaining:
        finish(row,stamp,"time_expired")
    result={"session_id":str(row.id),"company":s["company"],"role":s["role"],
            "language":s["language"],"focus_skill":s.get("focus_skill",""),"ends_at":s["ends_at"],
            "time_remaining_seconds":0 if row.completed else remaining,
            "status":"completed" if row.completed else "in_progress",
            "answered_ids":list(answers(row)),
            "questions":[],"scope":"formative_timed_practice"}
    if row.completed:
        result["result"]=score_practice(s["bindings"],answers(row))
        result["skill_review"]=skill_review(s["bindings"],answers(row))
        result["completion_reason"]=state(row).get("completion_reason","finished")
        if result["completion_reason"]!="release_changed":
            result["review_items"]=[{"id":b["id"],"skill_id":b["skill_id"],"outcome":
                "unanswered" if b["id"] not in answers(row) else
                "correct" if answers(row)[b["id"]].get("correct") is True else "incorrect"}
                for b in s["bindings"]]
    else:
        for item in s["bindings"]:
            q=await get_grading_question(item["id"],session=session,version=item["version"])
            if not q or q.get("skill_id")!=item["skill_id"] or q.get("format")!="single":
                # Never serve a revoked or replaced item. Stop the session
                # without representing its partial results as a certified exam.
                finish(row,stamp,"release_changed")
                result.update(status="completed",time_remaining_seconds=0,questions=[],
                    skill_review=skill_review(s["bindings"],answers(row)),completion_reason="release_changed",
                    result=score_practice(s["bindings"],answers(row)),
                    message="A released question changed; this practice session was closed.")
                break
            result["questions"].append(public_question(q))
    await session.flush()
    return result

@router.get("/companies")
async def companies(user=Depends(get_current_user)):
    return {"companies":[{"id":"unified","name":"Unified preparation","roles":[],"status":"shared_practice"}]+directory(),
            "scope":"formative_timed_practice","unsupported_rounds":["Coding judge","Official employer exam"]}

@router.get("/active")
async def active(user=Depends(get_current_user),session=Depends(get_session)):
    key=uid(user)
    await _lock_user(session,key)
    rows=(await session.execute(select(LearningSession).where(
        LearningSession.user_id==key,LearningSession.state==STATE,
        LearningSession.content_version==VERSION,LearningSession.completed.is_(False)
    ).order_by(LearningSession.created_at.desc()).with_for_update())).scalars().all()
    for row in rows:
        result=await view(session,row)
        if result["status"]=="in_progress":
            return result
    return {"session_id":None}

@router.get("/{company}/config")
async def config(company:str,user=Depends(get_current_user)):
    item=next((c for c in (await companies(user))["companies"] if c["id"]==company_id(company)),None)
    if not item:
        raise HTTPException(404,"Unknown company lens")
    return {**item,"sizes":[{"count":n,"minutes":m} for n,m in SIZES.items()],
            "scope":"formative_timed_practice"}

async def installed_weights(session, company, role, language, skill_id=""):
    try:
        weights=preparation_weights(company,role,language)
    except ValueError as exc:
        raise HTTPException(422,str(exc)) from exc
    if skill_id and skill_id not in weights:
        raise HTTPException(422,"Skill is outside the selected preparation lens")
    installed=set((await session.execute(select(Skill.name).where(Skill.is_active.is_(True)))).scalars().all())
    return {k:v for k,v in weights.items() if k in installed and (not skill_id or k==skill_id)}


@router.get("/{company}/availability")
async def availability(company:str, role:str=Query("",max_length=100), language:str=Query("python",max_length=20),
                       user=Depends(get_current_user),session=Depends(get_session)):
    key=company_id(company)
    role=selected_role(key,role)
    weights=await installed_weights(session,key,role,language)
    items=await find(session=session)
    return {"company":key,"role":role,"language":language,**pool_coverage(items,key,weights,language)}


@router.post("/{company}/start")
async def start(company:str,request:StartPractice,round_name:str|None=Query(None),
                user=Depends(get_current_user),session=Depends(get_session)):
    if round_name:
        raise HTTPException(503,"Official timed coding rounds are not certified.")
    company=company_id(company)
    if request.count not in SIZES:
        raise HTTPException(422,"Choose 5, 10 or 20 questions")
    role=selected_role(company,request.role)
    weights=await installed_weights(session,company,role,request.language,request.skill_id)
    current=await active(user,session)
    if current.get("session_id"):
        return current
    items=await find(session=session)
    past=(await session.execute(select(LearningSession.simulation_states).where(
        LearningSession.user_id==uid(user),LearningSession.state==STATE,
        LearningSession.content_version==VERSION).order_by(LearningSession.created_at.desc()).limit(100))).scalars().all()
    use=Counter(x["id"] for old in past if isinstance(old,dict)
        for x in old.get("bindings",[]) if isinstance(x,dict) and isinstance(x.get("id"),str))
    bindings=select_questions(items,company,weights,request.language,request.count,prior_use=use)
    if not bindings:
        raise HTTPException(409,"Not enough released single-choice practice questions for this selection.")
    exposure={}
    for item in bindings:
        q=await get_grading_question(item["id"],session=session,version=item["version"],lock=True)
        if not q or q.get("skill_id")!=item["skill_id"] or q.get("format")!="single":
            raise HTTPException(409,"Released content changed; choose another practice session.")
        exposure=record_exposure(exposure,q)
    stamp=now()
    row=LearningSession(user_id=uid(user),lesson_id=PREFIX+str(uuid4()),content_version=VERSION,
        state=STATE,current_step_index=0,step_results={"answers":{}},submissions=[],hints_used={},
        simulation_states={**exposure,"company":company,"role":role,"language":request.language,
            "bindings":bindings,"focus_skill":request.skill_id,"ends_at":(stamp+timedelta(minutes=SIZES[request.count])).isoformat()},
        max_retries_per_step=1,completed=False)
    session.add(row)
    await session.flush()
    return await view(session,row)

@router.get("/{session_id}/status")
async def status(session_id:UUID,user=Depends(get_current_user),session=Depends(get_session)):
    return await view(session,await owned(session,user,session_id))

@router.post("/{session_id}/answer")
async def answer(session_id:UUID,request:Choice,user=Depends(get_current_user),session=Depends(get_session)):
    row=await owned(session,user,session_id)
    s=state(row)
    saved=dict(answers(row))
    prior=saved.get(request.question_id)
    if prior is not None:
        if prior.get("option_id")!=request.option_id or prior.get("version")!=request.version:
            raise HTTPException(409,"An answer is already locked for this question.")
        return await view(session,row)
    if row.completed or not remaining_seconds(s.get("ends_at"),now()):
        return await view(session,row)
    binding=next((x for x in s["bindings"] if x["id"]==request.question_id and x["version"]==request.version),None)
    if not binding:
        raise HTTPException(409,"Question or version does not belong to this session.")
    q=await get_grading_question(binding["id"],session=session,version=binding["version"],lock=True)
    if not q or q.get("skill_id")!=binding["skill_id"] or q.get("format")!="single":
        return await view(session,row)
    if request.option_id>=len(q["options"]):
        raise HTTPException(422,"Invalid option")
    if not remaining_seconds(s.get("ends_at"),now()):
        return await view(session,row)
    saved[binding["id"]]={"version":binding["version"],"option_id":request.option_id,
                          "correct":request.option_id==q["correct_index"]}
    row.step_results={"answers":saved}
    row.current_step_index=len(saved)
    if len(saved)==len(s["bindings"]):
        finish(row,now(),"all_answered")
    return await view(session,row)

@router.post("/{session_id}/complete")
async def complete(session_id:UUID,user=Depends(get_current_user),session=Depends(get_session)):
    row=await owned(session,user,session_id)
    stamp=now()
    finish(row,stamp,"finished_early" if remaining_seconds(state(row).get("ends_at"),stamp) else "time_expired")
    return await view(session,row)

@router.get("/{session_id}/results")
async def results(session_id:UUID,user=Depends(get_current_user),session=Depends(get_session)):
    row=await owned(session,user,session_id)
    result=await view(session,row)
    if not row.completed:
        raise HTTPException(409,"Finish timed practice before viewing results.")
    return result


@router.get("/{session_id}/review/{question_id}")
async def review_question(session_id:UUID,question_id:str,user=Depends(get_current_user),session=Depends(get_session)):
    row=await owned(session,user,session_id)
    s=state(row)
    if not row.completed or s.get("completion_reason")=="release_changed":
        raise HTTPException(409,"Finish an eligible timed practice session before reviewing answers.")
    binding=next((b for b in s["bindings"] if b["id"]==question_id),None)
    saved=answers(row).get(question_id)
    if not binding or not isinstance(saved,dict) or saved.get("version")!=binding["version"]:
        raise HTTPException(404,"No submitted answer to review.")
    option=saved.get("option_id")
    if type(option) is not int or option<0:
        raise HTTPException(409,"Stored answer is invalid.")
    q=await get_grading_question(question_id,session=session,version=binding["version"],lock=True)
    if not q or q.get("skill_id")!=binding["skill_id"]:
        raise HTTPException(409,"This question release is no longer available.")
    review=project_choice_review(q,str(option),saved.get("correct"))
    if review is None:
        raise HTTPException(409,"This submitted answer cannot be reviewed.")
    visual=practice_visuals(q,hints_used=0,answered=True)
    return {"question":public_question(q),"review":review,
            "explanation":q.get("explanation") if isinstance(q.get("explanation"),str) else "",
            **({"visuals":visual} if visual is not None else {}),
            "scope":"formative_timed_practice","mastery_credit":False}
