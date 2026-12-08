"""Founder-only analytics reads and privacy-minimal public page events."""
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_session
from app.middleware.auth import require_admin, decode_token, _user_from_payload, COOKIE_NAME
from app.services.founder_analytics import clean_page, record_page, founder_overview

router = APIRouter(prefix="/api/v1/analytics/admin", tags=["analytics-admin"])


class PageView(BaseModel):
    event: str = Field(default="page_view", max_length=32)
    path: str = Field(max_length=512)
    area: str = Field(default="", max_length=32)
    device: str = Field(default="unknown", max_length=16)
    source: str = Field(default="unknown", max_length=16)


@router.post("/track")
async def track(request: Request, body: PageView, db: AsyncSession = Depends(get_session)):
    if request.headers.get("Sec-GPC") == "1" or request.headers.get("DNT") == "1":
        return {"ok": True, "recorded": False}
    if body.event != "page_view":
        raise HTTPException(status_code=422, detail="Unsupported event")
    page = clean_page(body.path, body.area)
    if page is None:
        return {"ok": True, "recorded": False}
    user_id = None
    raw = request.cookies.get(COOKIE_NAME)
    if raw:
        try:
            user = await _user_from_payload(decode_token(raw), db)
            user_id = UUID(user["id"])
        except HTTPException:
            pass
    # Country is a coarse, best-effort edge header. Never authorization evidence.
    # No IP, raw URL, search string, referrer URL or browser identifier is stored.
    await record_page(db, path=page, user_id=user_id, device=body.device,
                      source=body.source, country=request.headers.get("X-Bounty-Country", ""))
    return {"ok": True, "recorded": True}


@router.get("/overview")
async def overview(response: Response, days: int = Query(30, ge=1, le=90),
                   admin=Depends(require_admin), db: AsyncSession = Depends(get_session)):
    response.headers["Cache-Control"] = "private, no-store"
    return await founder_overview(db, days)


@router.get("/users")
async def user_directory(response: Response, page: int = Query(1, ge=1, le=10000),
                         limit: int = Query(25, ge=1, le=100),
                         admin=Depends(require_admin), db: AsyncSession = Depends(get_session)):
    """Owner-only directory. Explicit field projection excludes all credentials."""
    from sqlalchemy import select, func
    from app.models.identity import User
    response.headers["Cache-Control"] = "private, no-store"
    total = (await db.execute(select(func.count()).select_from(User))).scalar_one()
    rows = (await db.execute(
        select(User.id, User.name, User.email, User.email_verified, User.plan,
               User.google_id.is_not(None).label("has_google"), User.created_at, User.last_active)
        .order_by(User.created_at.desc(), User.id)
        .offset((page - 1) * limit).limit(limit)
    )).mappings().all()
    return {"total": total, "page": page, "limit": limit,
            "users": [{"id": str(row["id"]), "name": row["name"], "email": row["email"],
                       "email_verified": row["email_verified"], "plan": row["plan"],
                       "login_method": "Google linked" if row["has_google"] else "Email/password",
                       "created_at": row["created_at"], "last_active": row["last_active"]}
                      for row in rows]}
