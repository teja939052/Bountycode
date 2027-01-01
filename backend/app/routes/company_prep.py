"""Company preparation is a lens over the canonical released learning inventory."""
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query
from app.middleware.auth import get_current_user
from app.database import get_session
from pydantic import BaseModel, Field
from app.services import question_store
from app.services.company_lens import BLUEPRINTS, PLANNED, directory, company_id, role_weights, GENERAL, LANGUAGES, preparation_coverage
from app.services.skill_taxonomy import all_canonical_ids
from app.services.daily_planner import daily_planner
from app.services.candidate_catalog import build_candidates
from app.services.preparation_schedule import content_block_reason, requires_guided_practice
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
    if bp:
        if role not in bp.get("hiring_tracks",[]):
            raise HTTPException(422,"Select a configured role")
        weights=role_weights(bp,role,key)
    else:
        if role:
            raise HTTPException(422,"Role blueprint is not configured")
        weights={s:1.0 for s in all_canonical_ids() if s.split(".",1)[0] in GENERAL}
    if skill and skill not in weights:
        raise HTTPException(422,"Skill is not in this preparation lens")
    snapshot=await daily_planner.load_snapshot(str(UUID(str(user["id"]))))
    prefs=snapshot["preferences"]
    from app.services.study_horizon import selected_languages
    language, *additional_languages = selected_languages(prefs)
    selected = {language, *additional_languages}
    weights = {sid: weight for sid, weight in weights.items()
               if sid.split(".", 1)[0] not in LANGUAGES or sid.split(".", 1)[0] in selected}
    if skill and skill not in weights:
        raise HTTPException(422, "Skill is outside selected language scope")
    levels=daily_planner._mastery_levels(snapshot["skills"])
    history=project_history(snapshot.get("history",()),snapshot["records"],
                            day=datetime.now(ZoneInfo("Asia/Kolkata")).date())
    # Use the exact same released candidates and prerequisite thresholds as Today.
    # Browsing is not a second scheduler, and never writes evidence or grants mastery.
    records=[r for r in snapshot["records"] if r.skill_id in weights and r.language in (None,language,*additional_languages)
             and r.kind in {"lesson","practice","assessment"} and r.available
             and r.trust.upper()=="TRUSTED" and r.publication.upper()=="PUBLISHED"]
    known={s.skill_id for s in snapshot["signals"] if s.mastery is not None and s.independent_count > 0}
    candidates={c.action_id:c for c in build_candidates(records, levels)}
    blockers={c.action_id:content_block_reason(c, known=c.skill_id in known, language=language,
        additional_languages=additional_languages, taught_skills=history["taught_skills"],
        completed_content=history["completed_content"]) for c in candidates.values()}
    practice_ready={c.skill_id for c in candidates.values()
                    if c.kind=="practice" and blockers[c.action_id] is None}
    sections={}
    activities=[]
    def section(domain_key):
        return sections.setdefault(domain_key, {"domain":domain_key,"skills":set(),
            "released_lessons":0,"released_practice":0,"available_checks":0,
            "eligible_activities":0,"completed_lessons":0,"completed_practice":0,
            "prerequisite_mapping_blocked_activities":0})
    public={q["id"]:q for q in snapshot["questions"]}
    for r in records:
        sid=r.skill_id
        entry=section(r.domain)
        entry["skills"].add(sid)
        entry[{"lesson":"released_lessons","practice":"released_practice","assessment":"available_checks"}[r.kind]]+=1
        complete=(r.content_id,r.version) in history["completed_content"]
        if complete and r.kind in {"lesson","practice"}:
            entry["completed_lessons" if r.kind=="lesson" else "completed_practice"]+=1
        blocked=blockers[r.action_id]
        if blocked is None and requires_guided_practice(candidates[r.action_id],
                known=sid in known, practice_ready=practice_ready, practiced_skills=history["practiced_skills"]):
            blocked="guided_practice_first"
        if not complete and blocked=="prerequisite_mapping_unknown":
            entry["prerequisite_mapping_blocked_activities"]+=1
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
        eligible=blocked is None and not complete
        entry["eligible_activities"]+=int(eligible)
        activities.append({"id":r.action_id,"title":title,"domain":r.domain,"kind":r.kind,
            "minutes":r.minutes,"difficulty":"mixed","launchable":eligible,
            "destination":destination if eligible else None,"skill_id":sid,"relevance":relation,
            "blocked_reason":blocked if not eligible else None,
            "reason":"Already completed" if complete else
                     "Platform prerequisite mapping is incomplete" if blocked=="prerequisite_mapping_unknown" else
                     "Learn required foundations first" if blocked in {"prerequisites_not_met","independent_evidence_missing"} else
                     "Complete guided practice before the first check" if blocked=="guided_practice_first" else
                     "Activity is unavailable" if blocked else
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
                          "mastered_skills":sum(levels.get(sid,0)==5 for sid in required),
                          "measured_skills":sum(sid in known for sid in required)})
    filtered=[a for a in activities if (not domain or a["domain"]==domain) and (not skill or a["skill_id"]==skill)]
    filtered.sort(key=lambda a:(not a["launchable"],levels.get(a["skill_id"],0),
                               a["relevance"]!="source_company_tag",-weights[a["skill_id"]],a["id"]))
    n=len(filtered)
    measured=[s for s in snapshot["skills"] if s.get("skill_id") in weights and s.get("distinct_questions",0)>0]
    return {"company":key,"role":role,"language":language,"additional_languages":additional_languages,"blueprint_status":"configured_unverified" if bp else
            "unified" if key=="unified" else "blueprint_pending",
            "sections":summaries,"activities":filtered[(page-1)*limit:page*limit],"total":n,
            "page":page,"pages":max(1,(n+limit-1)//limit),
            "readiness":{"status":"blueprint_unverified","score":None,
                         "coverage":preparation_coverage(weights, records, snapshot["skills"], levels)},
            "measured_relevant_skills":len(measured),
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
async def company_readiness(company:str,user=Depends(get_current_user)):
    bp=get_company_blueprint(company)
    if not bp:
        raise HTTPException(404,"Company blueprint not found")
    return {"company":company,"readiness":"Not yet assessed","blueprint":bp.get("name",company),
            "competencies":bp.get("competencies",[]),"suggested_study_plan":"Use the company preparation lens; readiness has not been measured."}

@router.post("/{company}/start-assessment")
async def start_company_assessment(company:str,ai_mode:str=Query("prohibited"),user=Depends(get_current_user)):
    if not get_company_blueprint(company):
        raise HTTPException(404,"Company blueprint not found")
    raise HTTPException(503,"Full timed company mock integration is not verified; use independent concept checks")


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
