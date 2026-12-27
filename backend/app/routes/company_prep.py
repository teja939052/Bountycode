"""Company preparation is a lens over the canonical released learning inventory."""
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query
from app.middleware.auth import get_current_user
from app.database import get_session
from pydantic import BaseModel, Field
from app.services import question_store
from app.services.company_lens import BLUEPRINTS, PLANNED, directory, company_id, role_weights, GENERAL, preparation_weights, coverage_summary, selected_role
from app.services.skill_taxonomy import all_canonical_ids
from app.services.daily_planner import daily_planner
from app.services.formative_progress import project_history
from app.content.curriculum.registry import get_lesson_dict
from datetime import datetime
from zoneinfo import ZoneInfo

router=APIRouter(prefix="/api/v1/company-prep",tags=["company-prep"])

def get_company_blueprint(company_name):
    return BLUEPRINTS.get(company_id(company_name)) or next(
        (bp for bp in BLUEPRINTS.values() if bp.get("name","").casefold()==company_name.casefold()),None)

@router.get("/blueprints")
async def list_blueprints():
    return {"blueprints":list(BLUEPRINTS.values()),"directory":directory()}

@router.get("/blueprints/{company_name}")
async def get_blueprint(company_name:str):
    bp=get_company_blueprint(company_name)
    if not bp:
        raise HTTPException(404,"Company blueprint not found")
    return bp

@router.get("/directory")
async def company_directory(user=Depends(get_current_user)):
    from app.services.curated_revision import company_coverage
    coverage=company_coverage()
    return {"companies":[{**c,"tagged_questions":coverage[c["id"]]} for c in directory()]}

@router.get("/lens/{company}")
async def company_lens(company:str,role:str=Query(""),domain:str=Query(""),page:int=Query(1,ge=1),
                       limit:int=Query(24,ge=1,le=100),skill:str=Query(""),user=Depends(get_current_user)):
    key=company_id(company)
    bp=BLUEPRINTS.get(key)
    if key!="unified" and not bp and key not in PLANNED:
        raise HTTPException(404,"Unknown company lens")
    role=selected_role(key,role)
    snapshot=await daily_planner.load_snapshot(str(UUID(str(user["id"]))))
    prefs=snapshot["preferences"]
    language=prefs.get("language") or "python"
    if language not in {"c","cpp","python","java"}:
        language="python"
    try:
        weights=preparation_weights(key,role,language)
    except ValueError as exc:
        raise HTTPException(422,str(exc)) from exc
    if skill and skill not in weights:
        raise HTTPException(422,"Skill is not in this preparation lens")
    levels=daily_planner._mastery_levels(snapshot["skills"])
    history=project_history(snapshot.get("history",()),snapshot["records"],
                            day=datetime.now(ZoneInfo("Asia/Kolkata")).date())
    # Use the exact same released candidates and prerequisite thresholds as Today.
    # Browsing is not a second scheduler, and never writes evidence or grants mastery.
    records=[r for r in snapshot["records"] if r.skill_id in weights and r.language in (None,language,"sql")
             and r.kind in {"lesson","practice","assessment"} and r.available
             and r.trust.upper()=="TRUSTED" and r.publication.upper()=="PUBLISHED"]
    known={s.skill_id for s in snapshot["signals"] if s.mastery is not None}
    practice_ready={r.skill_id for r in records if r.kind=="practice" and (r.content_id,r.version) not in history["completed_content"] and all(levels.get(p,0)>=3 for p in r.prerequisites)}
    sections={}
    activities=[]
    def section(domain_key):
        return sections.setdefault(domain_key, {"domain":domain_key,"skills":set(),
            "released_lessons":0,"released_practice":0,"available_checks":0,
            "eligible_activities":0,"completed_lessons":0,"completed_practice":0})
    public={q["id"]:q for q in snapshot["questions"]}
    for r in records:
        sid=r.skill_id
        entry=section(r.domain)
        entry["skills"].add(sid)
        entry[{"lesson":"released_lessons","practice":"released_practice","assessment":"available_checks"}[r.kind]]+=1
        complete=(r.content_id,r.version) in history["completed_content"]
        if complete and r.kind in {"lesson","practice"}:
            entry["completed_lessons" if r.kind=="lesson" else "completed_practice"]+=1
        ready=all(levels.get(p,0)>=3 for p in r.prerequisites)
        if r.kind in {"practice","assessment"} and not (sid in known or sid in history["taught_skills"]):
            ready=False
        if r.kind=="assessment" and sid not in known and sid in practice_ready and sid not in history["practiced_skills"]:
            ready=False
        relation="shared_pattern"
        if r.kind=="practice":
            q=public.get(r.content_id)
            if not q:
                continue
            relation="source_company_tag" if key!="unified" and key in {company_id(t) for t in q.get("companies",[])} else "shared_pattern"
            title=q["title"]
            destination="/prepare/practice/"+r.content_id
        elif r.kind=="lesson":
            title=(get_lesson_dict(r.content_id) or {}).get("title",r.content_id)
            destination="/lessons/"+r.content_id
        else:
            title="Independent check: "+sid.replace("."," · ").replace("_"," ")
            destination="/prepare/assessment/"+sid
        eligible=ready and not complete
        entry["eligible_activities"]+=int(eligible)
        activities.append({"id":r.action_id,"title":title,"domain":r.domain,"kind":r.kind,
            "minutes":r.minutes,"difficulty":"mixed","launchable":eligible,
            "destination":destination if eligible else None,"skill_id":sid,"relevance":relation,
            "reason":"Already completed" if complete else "Learn required foundations first" if not ready else
                     "Source company tag (not verified past-exam attribution)" if relation=="source_company_tag" else
                     "Shared skill preparation"})
    # Keep uncovered role skills visible. Count independent mastery separately
    # from formative lesson completion; neither is a hiring prediction.
    for sid in weights:
        section(sid.split(".",1)[0])
    summaries=[]
    for domain_key, v in sorted(sections.items()):
        required={sid for sid in weights if sid.split(".",1)[0]==domain_key} | v["skills"]
        summaries.append({**v,"skills":len(v["skills"]),
                          "required_skills":len(required),
                          "mastered_skills":sum(sid in known and levels.get(sid,0)==5 for sid in required),
                          "measured_skills":sum(sid in known for sid in required)})
    filtered=[a for a in activities if (not domain or a["domain"]==domain) and (not skill or a["skill_id"]==skill)]
    filtered.sort(key=lambda a:(not a["launchable"],levels.get(a["skill_id"],0),
                               a["relevance"]!="source_company_tag",-weights[a["skill_id"]],a["id"]))
    n=len(filtered)
    coverage=coverage_summary(weights,known,levels)
    return {"company":key,"role":role,"language":language,"blueprint_status":"configured_unverified" if bp else
            "unified" if key=="unified" else "blueprint_pending",
            "sections":summaries,"activities":filtered[(page-1)*limit:page*limit],"total":n,
            "page":page,"pages":max(1,(n+limit-1)//limit),
            "readiness":coverage,
            "measured_relevant_skills":coverage["measured_skills"],
            "note":"Shared evidence and role-relevant skills; no employer-certified readiness or hiring probability."}

@router.get("/{company}/questions")
async def company_questions(company:str,difficulty:str|None=Query(None),limit:int=Query(50,ge=1,le=100),
                            user=Depends(get_current_user)):
    key=company_id(company)
    if key not in BLUEPRINTS and key not in PLANNED:
        raise HTTPException(404,"Unknown company lens")
    items=await question_store.find({"difficulty":difficulty} if difficulty else {})
    questions=[q for q in items if key in {company_id(t) for t in q.get("companies",[])}][:limit]
    return {"company":key,"questions":questions,"count":len(questions),"difficulty":difficulty}

@router.get("/{company}/readiness")
async def company_readiness(company:str,role:str=Query(""),user=Depends(get_current_user)):
    key=company_id(company)
    bp=BLUEPRINTS.get(key)
    if key!="unified" and not bp and key not in PLANNED:
        raise HTTPException(404,"Unknown company lens")
    role=selected_role(key,role)
    snapshot=await daily_planner.load_snapshot(str(UUID(str(user["id"]))))
    language=snapshot["preferences"].get("language") or "python"
    if language not in {"c","cpp","python","java"}:
        language="python"
    try:
        weights=preparation_weights(key,role,language)
    except ValueError as exc:
        raise HTTPException(422,str(exc)) from exc
    known={s.skill_id for s in snapshot["signals"] if s.mastery is not None}
    levels=daily_planner._mastery_levels(snapshot["skills"])
    return {"company":key,"role":role,"language":language,
        "readiness":coverage_summary(weights,known,levels),
        "note":"Measured skill coverage only; no employer-certified readiness."}

@router.post("/{company}/start-assessment")
async def start_company_assessment(
    company: str,
    role: str = Query(""),
    total_questions: int = Query(20, ge=5, le=40),
    duration_minutes: int | None = Query(None, ge=10, le=200),
    user=Depends(get_current_user),
    session=Depends(get_session),
):
    """Start the canonical server-authoritative company mock.

    This endpoint is retained as the company-prep entry point, but it must not
    create a second assessment implementation. Delegate to the same OA engine
    used by ``/api/v1/oa/*`` so the blueprint, private answer keys, timer,
    persistence, grading and diagnosis remain one source of truth.
    """
    key = company_id(company)
    if key != "unified" and key not in BLUEPRINTS and key not in PLANNED:
        raise HTTPException(404, "Unknown company lens")

    from app.routes.oa import StartOARequest, start_oa

    blueprint = get_company_blueprint(key) or {}
    selected = selected_role(key, role)
    resolved_role = selected or "swe"
    resolved_duration = duration_minutes or int(blueprint.get("duration_minutes", 90) or 90)
    return await start_oa(
        company=key,
        req=StartOARequest(
            company=key,
            role=resolved_role,
            total_questions=total_questions,
            duration_minutes=resolved_duration,
            mode="calm",
            integrity=False,
            verified_only=True,
        ),
        user=user,
        session=session,
    )


@router.get("/revision/catalog")
async def revision_catalog(company:str=Query("unified"),domain:str=Query(""),topic:str=Query(""),
                           difficulty:str=Query(""),language:str=Query(""),search:str=Query("",max_length=200),
                           page:int=Query(1,ge=1),limit:int=Query(24,ge=1,le=100),
                           tagged_only:bool=Query(False),pattern:str=Query("",max_length=300),question_format:str=Query("",max_length=100),user=Depends(get_current_user),session=Depends(get_session)):
    from app.services.curated_revision import browse, reviewed_items
    key=company_id(company)
    if key!="unified" and key not in BLUEPRINTS and key not in PLANNED:
        raise HTTPException(404,"Unknown company")
    result=browse(key,domain,topic,difficulty,language,search,page,limit,tagged_only,pattern,question_format)
    reviewed=await reviewed_items(session,UUID(str(user["id"])),[q["id"] for q in result["items"]])
    return {**result,"items":[{**q,"reviewed":q["id"] in reviewed} for q in result["items"]]}

@router.get("/revision/hybrid")
async def revision_hybrid(user=Depends(get_current_user)):
    from app.services.curated_revision import hybrid
    return hybrid()

@router.get("/revision/item/{item_id}")
async def revision_item(item_id:str,user=Depends(get_current_user)):
    from app.services.curated_revision import question
    item=question(item_id)
    if item is None:raise HTTPException(404,"Revision item unavailable")
    return item

@router.get("/revision/item/{item_id}/answer")
async def revision_answer(item_id:str,language:str=Query(""),user=Depends(get_current_user)):
    from app.services.curated_revision import answer, LANGS
    if language and language not in LANGS:raise HTTPException(422,"Unsupported language")
    result=answer(item_id,language)
    if result is None:raise HTTPException(404,"Revision item unavailable")
    return result


class RevisionReviewed(BaseModel):
    version:str=Field(min_length=64,max_length=64)

@router.post("/revision/item/{item_id}/reviewed")
async def revision_reviewed(item_id:str,req:RevisionReviewed,user=Depends(get_current_user),session=Depends(get_session)):
    from app.services.curated_revision import mark_reviewed
    try:
        saved=await mark_reviewed(session,UUID(str(user["id"])),item_id,req.version)
    except ValueError as exc:
        raise HTTPException(409,str(exc)) from exc
    if not saved:
        raise HTTPException(409,"Conflicting revision state")
    await session.commit()
    return {"id":item_id,"reviewed":True,"graded":False}
