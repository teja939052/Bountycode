"""Owned daily lesson reservation and navigation, using the existing session table.
A reservation is not a formative pass, mastery, actual time, or reward.
"""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from hashlib import sha256
from sqlalchemy import select
from fastapi import HTTPException
from app.models.identity import User
from app.models.learning import LearningSession
from app.content.curriculum.registry import get_lesson_dict
from app.content.lesson_access import lesson_available
from app.content.lesson_player_adapter import adapt_for_lesson_player

STATE = "daily_lesson_reservation"
PREFIX = "daily-reservation:"

def today():
    return datetime.now(ZoneInfo("Asia/Kolkata")).date()

def key_for(day, action_id, version):
    # Distinct immutable reservation identities prevent stale-device writes after release changes.
    import json
    identity = json.dumps([action_id,version],separators=(",",":"))
    return PREFIX + day.isoformat() + ":" + sha256(identity.encode()).hexdigest()

def project_reservations(rows, records, history, day):
    """Only current-day, current-version, eligible reservations consume a budget.
    A completed formative pass always wins; never count a reservation twice.
    """
    from app.services.preparation_schedule import ExistingMission
    by_id = {r.action_id:r for r in records if r.kind == "lesson"}
    existing = list(history["existing"])
    accounted = {m.action_id for m in existing}
    active = {}
    cancelled = set()
    for row in rows:
        meta = row.simulation_states or {}
        if row.state != STATE or meta.get("date") != day.isoformat():
            continue
        action = meta.get("action_id")
        record = by_id.get(action)
        if not record or record.version != row.content_version or record.content_id != meta.get("content_id"):
            continue
        if action in accounted or (record.content_id, record.version) in history["completed_content"]:
            continue
        if meta.get("status") == "cancelled":
            cancelled.add(action)
        elif meta.get("status") == "in_progress" and not row.completed and not active:
            active[action] = row
            existing.append(ExistingMission(action, "lesson", record.content_id, record.domain, record.skill_id, "in_progress", record.minutes))
            accounted.add(action)
    return tuple(existing), active, cancelled

def steps(row):
    meta = row.simulation_states or {}
    slug = meta.get("content_id")
    raw = get_lesson_dict(slug) if isinstance(slug,str) else None
    if not lesson_available(raw, slug, preview=False) or str(raw.get("content_version",raw.get("version"))) != row.content_version:
        raise HTTPException(409,"Lesson release changed; return to today's plan")
    items = adapt_for_lesson_player(raw,slug).get("steps")
    if not items:
        raise HTTPException(409,"Lesson navigation unavailable")
    return items

def view(row):
    m = row.simulation_states or {}
    return {"mission_id":str(row.id),"action_id":m["action_id"],"content_id":m["content_id"],"version":row.content_version,"date":m["date"],"status":m["status"],"revision":m["revision"],"step_index":row.current_step_index,"phase":m["phase"],"verified_completion":False}

async def lock_user(session,uid):
    if (await session.execute(select(User.id).where(User.id==uid).with_for_update())).scalar_one_or_none() is None:
        raise HTTPException(404,"User not found")

async def owned(session,uid,mission_id,lock=False):
    stmt=select(LearningSession).where(LearningSession.id==mission_id,LearningSession.user_id==uid,LearningSession.state==STATE)
    if lock: stmt=stmt.with_for_update()
    row=(await session.execute(stmt)).scalar_one_or_none()
    if row is None: raise HTTPException(404,"Mission not found")
    return row

async def start(session,uid,action_id,version,budget):
    from app.services.daily_planner import daily_planner, serialize_daily_plan
    await lock_user(session,uid)
    day=today()
    snapshot=await daily_planner.load_snapshot(str(uid),session=session)
    plan=serialize_daily_plan(await daily_planner.generate_daily_plan(str(uid),target_date=day,snapshot=snapshot))
    if plan["budget_minutes"] != budget:
        raise HTTPException(409,"Saved daily budget changed; reload")
    item=next((x for x in plan["missions"] if x["id"]==action_id),None)
    if not item or item["kind"]!="lesson" or item["version"]!=version or plan["next_action_id"]!=action_id:
        raise HTTPException(409,"Plan changed; reload the next recommended activity")
    if item["status"]=="in_progress" and item.get("mission_id"):
        from uuid import UUID
        row=await owned(session,uid,UUID(item["mission_id"]),lock=True)
        steps(row)
        return view(row)
    if item["status"]!="planned": raise HTTPException(409,"Mission is not available")
    key=key_for(day,action_id,version)
    row=(await session.execute(select(LearningSession).where(LearningSession.user_id==uid,LearningSession.lesson_id==key).with_for_update())).scalar_one_or_none()
    if row and row.state!=STATE: raise HTTPException(409,"Conflicting mission identity")
    if row: raise HTTPException(409,"Mission already closed")
    meta={"date":day.isoformat(),"action_id":action_id,"content_id":item["content_id"],"status":"in_progress","revision":0,"phase":"learn"}
    # A prior-day navigation bookmark may be resumed only if this lesson is the current canonical recommendation.
    prior=(await session.execute(select(LearningSession).where(
        LearningSession.user_id==uid, LearningSession.state==STATE,
        LearningSession.content_version==version, LearningSession.completed.is_(False),
        LearningSession.simulation_states["action_id"].astext==action_id,
        LearningSession.simulation_states["content_id"].astext==item["content_id"],
        LearningSession.simulation_states["status"].astext=="in_progress",
        LearningSession.simulation_states["date"].astext<day.isoformat()
    ).order_by(LearningSession.created_at.desc(),LearningSession.id.desc()).limit(1))).scalar_one_or_none()
    row=LearningSession(user_id=uid,lesson_id=key,state=STATE,content_version=version,current_step_index=0,simulation_states=meta,step_results={},submissions=[],hints_used={},completed=False)
    count=len(steps(row))
    if prior and 0<=prior.current_step_index<count:
        row.current_step_index=prior.current_step_index
        phase=(prior.simulation_states or {}).get("phase")
        row.simulation_states={**meta,"phase":"assessment" if phase=="assessment" and row.current_step_index==count-1 else "learn"}
    session.add(row)
    await session.flush()
    return view(row)

async def bookmark(session,uid,mission_id,revision,step_index,phase):
    await lock_user(session,uid)
    row=await owned(session,uid,mission_id,lock=True)
    m=row.simulation_states or {}
    if m.get("date")!=today().isoformat() or m.get("status")!="in_progress":
        raise HTTPException(409,"Mission is no longer active today")
    count=len(steps(row))
    if not 0<=step_index<count or (phase=="assessment" and step_index!=count-1):
        raise HTTPException(422,"Invalid lesson position")
    if revision==m["revision"]-1 and (row.current_step_index,m["phase"])==(step_index,phase):
        return view(row)
    if revision!=m["revision"]: raise HTTPException(409,"Mission changed on another device; reload")
    row.current_step_index=step_index
    row.simulation_states={**m,"revision":revision+1,"phase":phase}
    await session.flush()
    return view(row)

async def cancel(session,uid,mission_id):
    await lock_user(session,uid)
    row=await owned(session,uid,mission_id,lock=True)
    m=row.simulation_states or {}
    if m.get("status")=="completed": raise HTTPException(409,"Completed mission cannot be cancelled")
    if m.get("status")=="in_progress":
        row.simulation_states={**m,"status":"cancelled","revision":m["revision"]+1}
    await session.flush()
    return view(row)

async def finish_matching(session,uid,slug,version):
    # Caller holds the user lock and has saved a server-graded formative pass.
    rows=(await session.execute(select(LearningSession).where(LearningSession.user_id==uid,LearningSession.state==STATE,LearningSession.content_version==version,LearningSession.completed.is_(False),LearningSession.simulation_states["content_id"].astext==slug,LearningSession.simulation_states["status"].astext=="in_progress").with_for_update())).scalars().all()
    for row in rows:
        m=row.simulation_states or {}
        if m.get("content_id")==slug and m.get("status")=="in_progress":
            row.simulation_states={**m,"status":"completed","revision":m["revision"]+1}
            row.completed=True;row.completed_at=datetime.now(timezone.utc)
    await session.flush()
