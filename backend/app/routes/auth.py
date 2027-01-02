from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status as http_status
from pydantic import BaseModel, EmailStr
from typing import Optional
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
import secrets
import logging
import asyncio
import re
from app.services.email import send_email, welcome_email, password_reset_email
from app.models.user import UserCreate, UserLogin, UpdateProfileRequest, ChangePasswordRequest
from app.database import get_session, get_session_no_commit
from app.middleware.auth import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
    get_current_user,
    optional_get_current_user,
    _finalize_user,
    PasswordValidator,
    set_auth_cookie,
    clear_auth_cookie,
)
from app.services.audit_log import log_audit
from app.services.postgres_auth import PostgresAuthService
from app.middleware.rate_limiter import (
    check_login_rate_limit,
    record_login_failure,
    clear_login_attempts,
)
from app.services.usage import check_and_reset_monthly_usage, get_usage_stats
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    email: EmailStr
    token: str
    new_password: str


class VerifyEmailRequest(BaseModel):
    token: str


@router.post("/register")
async def register(
    req: UserCreate,
    response: Response,
    request: Request = None,
    session: AsyncSession = Depends(get_session),
):
    if settings.AUTH_PROVIDER == "supabase":
        raise HTTPException(410, "This authentication route is retired; use Supabase Auth")
    auth_service = PostgresAuthService(session)

    existing = await auth_service.get_user_by_email(req.email)
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    valid, msg = PasswordValidator.validate(req.password)
    if not valid:
        raise HTTPException(status_code=400, detail=msg)
    # Best-effort geolocation for the admin dashboard (country breakdown).
    country = "unknown"
    client_ip = None
    if request is not None:
        country = (
            request.headers.get("CF-IPCountry")
            or request.headers.get("x-vercel-ip-country")
            or request.headers.get("X-Country")
            or "unknown"
        ).upper()
        client_ip = (
            request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
            or (request.client.host if request.client else None)
        )

    user, created = await auth_service.create_user(
        email=req.email,
        password_hash=hash_password(req.password),
        name=req.name,
        country=country,
        ip=client_ip,
    )
    if not created:
        raise HTTPException(status_code=409, detail="Email already registered")
    user_id = str(user.id)

    # Fire-and-forget lifecycle email (must not block or fail the signup).
    try:
        asyncio.create_task(send_email(req.email, *welcome_email(req.name)))
    except Exception:
        pass

    token = create_access_token(user_id)
    refresh_token, refresh_jti = create_refresh_token(user_id)
    set_auth_cookie(response, token)
    set_auth_cookie(response, refresh_token, cookie_name="pp_refresh_token", max_age=settings.JWT_REFRESH_EXPIRY_DAYS * 86400)

    await auth_service.set_refresh_jti(user.id, refresh_jti)

    # Beta funnel: track signup completion
    try:
        from app.services.analytics_service import track_event
        asyncio.create_task(track_event(
            event="beta_signup_complete",
            path="/api/v1/auth/register",
            user_id=user_id,
            meta={"email": req.email, "name": req.name},
        ))
    except Exception:
        pass

    return {
        "token": token,
        "user": {"id": user_id, "email": req.email, "name": req.name, "plan": "free"},
    }


@router.post("/login")
async def login(
    req: UserLogin,
    response: Response,
    request: Request,
    session: AsyncSession = Depends(get_session),
):
    if settings.AUTH_PROVIDER == "supabase":
        raise HTTPException(410, "This authentication route is retired; use Supabase Auth")
    auth_service = PostgresAuthService(session)
    check_login_rate_limit(req.email)

    user = await auth_service.get_user_by_email(req.email)
    pw_hash = user.password_hash if user else None
    if not user or not pw_hash or not verify_password(req.password, pw_hash):
        record_login_failure(req.email)
        raise HTTPException(status_code=401, detail="Invalid email or password")

    try:
        clear_login_attempts(req.email)
        user_id = str(user.id)
        token = create_access_token(user_id)
        refresh_token, refresh_jti = create_refresh_token(user_id)
        set_auth_cookie(response, token)
        set_auth_cookie(response, refresh_token, cookie_name="pp_refresh_token", max_age=settings.JWT_REFRESH_EXPIRY_DAYS * 86400)
        await auth_service.set_refresh_jti(user.id, refresh_jti)
        await log_audit(user_id, "auth.login", "session", ip_address=(request.client.host if request.client else None))
    except Exception as e:
        logger.exception("login error: %s", repr(e))
        raise HTTPException(status_code=500, detail="Login session error. Contact support.")

    # Send the same server-computed role on initial login as /auth/me.
    # Otherwise React treats a legitimate owner as a student until a reload.
    return {"token": token, "user": _finalize_user(user)}


@router.post("/refresh")
async def refresh_token(
    request: Request,
    response: Response,
    session: AsyncSession = Depends(get_session),
):
    if settings.AUTH_PROVIDER == "supabase":
        raise HTTPException(410, "This authentication route is retired; use Supabase Auth")
    auth_service = PostgresAuthService(session)

    refresh_token = request.cookies.get("pp_refresh_token")
    if not refresh_token:
        raise HTTPException(status_code=401, detail="Missing refresh token")

    try:
        payload = decode_token(refresh_token)
        if payload.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Invalid token type")

        jti = payload.get("jti")
        user_id = payload.get("user_id")
        if not jti or not user_id:
            raise HTTPException(status_code=401, detail="Invalid refresh token")

        # The issued jti must match the server-tracked current refresh jti.
        # This makes stolen refresh tokens unusable once the user rotates them
        # (logout / password change / next refresh).
        user = await auth_service.get_user_by_id(UUID(user_id))
        if not user or not user.refresh_jti or user.refresh_jti != jti:
            raise HTTPException(status_code=401, detail="Invalid or revoked refresh token")

        # Rotate: mint a new jti and invalidate the old one.
        new_access_token = create_access_token(user_id)
        new_refresh_token, new_jti = create_refresh_token(user_id)
        await auth_service.set_refresh_jti(user.id, new_jti)
        set_auth_cookie(response, new_access_token)
        set_auth_cookie(response, new_refresh_token, cookie_name="pp_refresh_token", max_age=settings.JWT_REFRESH_EXPIRY_DAYS * 86400)
        await log_audit(user_id, "auth.refresh", "session", ip_address=(request.client.host if request.client else None))
        return {"token": new_access_token}
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid refresh token")


@router.post("/logout")
async def logout(
    response: Response,
    user=Depends(optional_get_current_user),
    session: AsyncSession = Depends(get_session),
):
    auth_service = PostgresAuthService(session)
    # Revoke the server-side refresh jti so a stolen refresh token can no
    # longer be rotated. Done best-effort: if there's no valid access token
    # we still clear the cookies client-side.
    if user:
        await auth_service.clear_refresh_jti(UUID(user["id"]))
        await log_audit(user["id"], "auth.logout", "session")

    clear_auth_cookie(response)
    response.delete_cookie(key="pp_refresh_token", path="/")
    return {"message": "Logged out"}


@router.get("/me")
async def get_me(user=Depends(get_current_user)):
    user = await check_and_reset_monthly_usage(user)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    usage = {k: v for k, v in user.items() if k == "plan" or k.endswith(("_used", "_limit"))}
    plan = user.get("plan", "free")
    # is_admin/role are now server-authoritative (owner emails only) via _finalize_user
    uid = user.get("id")
    if not uid:
        raise HTTPException(status_code=404, detail="User identity missing from token")
    return {
        "id": uid,
        "email": user.get("email") or "",
        "name": user.get("name") or "",
        "plan": plan,
        "usage": usage,
        "is_admin": user.get("is_admin", False),
        "role": user.get("role"),
    }


@router.get("/me/state")
async def get_user_state(user=Depends(get_current_user)):
    """Canonical aggregate student state for the Home screen.

    One request returns readiness, per-category scores, journey progress
    (DSA / CS / Interview / Resume rings), streak, level and the Next Best
    Action. Each piece is fetched independently and fails soft — a degraded
    analytics sub-service never breaks the Home screen (it just omits that field).
    """
    uid = user.get("id")
    if not uid:
        raise HTTPException(status_code=404, detail="User identity missing from token")

    plan = user.get("plan", "free")
    state = {
        "id": uid,
        "name": user.get("name") or "",
        "plan": plan,
        "level": user.get("level", 1),
        "diamonds": user.get("diamonds", 0),
        "streak": user.get("streak", 0),
        "readiness": None,
        "categories": {},
        "next_mission": None,
        "weak_areas": [],
    }

    # Use the same independent evidence projection as the progress and journey APIs.
    try:
        from app.services.skill_assessment import get_user_skills, project_readiness
        skills = await get_user_skills(str(uid))
        readiness = project_readiness(str(uid), skills)
        state["readiness"] = readiness["overall_readiness"]
        by_domain = {}
        assessed = [s for s in skills if s.get("status") in {"mastered", "developing"}]
        for skill in assessed:
            domain = skill.get("domain") or skill.get("topic")
            if domain:
                by_domain.setdefault(domain, []).append(skill["mastery_probability"])
        state["categories"] = {
            domain: round(sum(values) / len(values) * 100)
            for domain, values in by_domain.items()
        }
        state["weak_areas"] = [
            {"category": skill.get("domain") or skill.get("topic") or "",
             "skill": skill["name"], "score": round(skill["mastery_probability"] * 100, 1)}
            for skill in sorted(assessed, key=lambda s: s["mastery_probability"])
            if skill["mastery_probability"] < 0.60
        ][:3]
    except Exception:
        pass

    # Today's canonical planner selects the mission and respects the learner's schedule.
    try:
        from datetime import datetime
        from zoneinfo import ZoneInfo
        from app.services.daily_planner import get_daily_plan
        today = await get_daily_plan(str(uid), target_date=datetime.now(ZoneInfo("Asia/Kolkata")).date())
        next_id = today.get("next_action_id")
        mission = next((m for m in today.get("missions", []) if next_id and m.get("id") == next_id), None)
        if mission and mission.get("to"):
            state["next_mission"] = {
                "label": mission["title"], "to": mission["to"],
                "minutes": mission["estimated_minutes"],
            }
    except Exception:
        pass

    return state


@router.post("/update-profile")
async def update_profile(
    req: UpdateProfileRequest,
    user=Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    if settings.AUTH_PROVIDER == "supabase" and req.email:
        raise HTTPException(410, "Change your email through Supabase Auth, not the legacy profile endpoint")
    auth_service = PostgresAuthService(session)
    updates = {}
    if req.name:
        updates["name"] = req.name
    if req.email:
        existing = await auth_service.get_user_by_email(req.email)
        if existing and str(existing.id) != user["id"]:
            raise HTTPException(status_code=400, detail="Email already in use")
        updates["email"] = req.email

    if not updates:
        raise HTTPException(status_code=400, detail="No fields to update")

    await auth_service.update_user(UUID(user["id"]), updates)
    return {"message": "Profile updated", "updates": updates}


@router.post("/change-password")
async def change_password(
    req: ChangePasswordRequest,
    user=Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    if settings.AUTH_PROVIDER == "supabase":
        raise HTTPException(410, "Change password through Supabase Auth")
    auth_service = PostgresAuthService(session)
    valid, msg = PasswordValidator.validate(req.new_password)
    if not valid:
        raise HTTPException(status_code=400, detail=msg)

    db_user = await auth_service.get_user_by_id(UUID(user["id"]))
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")

    if not verify_password(req.current_password, db_user.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect")

    await auth_service.update_user(
        UUID(user["id"]),
        {
            "password_hash": hash_password(req.new_password),
            "refresh_jti": None,
        },
    )
    await log_audit(user["id"], "auth.change_password", "user")
    return {"message": "Password changed successfully", "relogin_required": True}


@router.post("/forgot-password")
async def forgot_password(
    req: ForgotPasswordRequest,
    session: AsyncSession = Depends(get_session),
):
    if settings.AUTH_PROVIDER == "supabase":
        raise HTTPException(410, "Password recovery is handled by Supabase Auth")
    auth_service = PostgresAuthService(session)

    user = await auth_service.get_user_by_email(req.email)
    if not user:
        return {"message": "If an account exists with this email, a reset link has been sent."}

    token = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=15)

    await auth_service.set_reset_token(user.id, token, expires_at)

    frontend_origin = settings.CORS_ORIGINS.split(",")[0].strip().rstrip("/")
    reset_link = f"{frontend_origin}/reset-password?token={token}&email={req.email}"

    subject, html = password_reset_email(user.name, reset_link)
    await send_email(req.email, subject, html)

    return {"message": "If an account exists with this email, a reset link has been sent."}


@router.post("/reset-password")
async def reset_password(
    req: ResetPasswordRequest,
    session: AsyncSession = Depends(get_session),
):
    if settings.AUTH_PROVIDER == "supabase":
        raise HTTPException(410, "Password recovery is handled by Supabase Auth")
    auth_service = PostgresAuthService(session)

    user = await auth_service.get_user_by_email(req.email)
    if not user:
        raise HTTPException(status_code=400, detail="Invalid request")

    stored_token = user.reset_token
    expires_at = user.reset_token_expires

    if not stored_token or stored_token != req.token:
        raise HTTPException(status_code=400, detail="Invalid or expired reset token")

    if expires_at and datetime.now(timezone.utc) > expires_at.replace(tzinfo=timezone.utc):
        raise HTTPException(status_code=400, detail="Reset token has expired")

    if len(req.new_password) < 8:
        raise HTTPException(status_code=400, detail="Password must be at least 8 characters")

    valid, msg = PasswordValidator.validate(req.new_password)
    if not valid:
        raise HTTPException(status_code=400, detail=msg)

    await auth_service.update_user(
        user.id,
        {
            "password_hash": hash_password(req.new_password),
            "reset_token": None,
            "reset_token_expires": None,
            "refresh_jti": None,
        },
    )
    await log_audit(str(user.id), "auth.reset_password", "user")

    return {"message": "Password reset successful. You can now log in."}


class OnboardingData(BaseModel):
    klass: Optional[str] = None
    target_companies: list = []
    skill_self_assessment: dict = {}
    career_goals: list[str] = []
    tech_interests: list[str] = []


@router.get("/onboarding-status")
async def onboarding_status(
    user=Depends(get_current_user),
    session: AsyncSession = Depends(get_session_no_commit),
):
    auth_service = PostgresAuthService(session)
    db_user = await auth_service.get_user_by_id(UUID(user["id"]))
    onboarding = db_user.onboarding if db_user else {}
    return {
        "completed": onboarding.get("completed", False),
        "class": onboarding.get("class"),
        "career_goals": onboarding.get("career_goals", []),
        "tech_interests": onboarding.get("tech_interests", []),
    }


@router.post("/onboarding-complete")
async def onboarding_complete(
    req: OnboardingData,
    user=Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    auth_service = PostgresAuthService(session)
    onboarding = {
        "completed": True,
        "class": req.klass,
        "target_companies": req.target_companies,
        "skill_self_assessment": req.skill_self_assessment,
        "career_goals": req.career_goals,
        "tech_interests": req.tech_interests,
        "completed_at": datetime.now(timezone.utc).isoformat(),
    }
    await auth_service.update_onboarding(UUID(user["id"]), onboarding)

    # Beta funnel: track onboarding completion
    try:
        from app.services.analytics_service import track_event
        asyncio.create_task(track_event(
            event="beta_onboarding_complete",
            path="/api/v1/auth/onboarding-complete",
            user_id=user["id"],
            meta={"klass": req.klass, "target_companies": req.target_companies},
        ))
    except Exception:
        pass

    return {"status": "ok", "onboarding": onboarding}


@router.post("/verify-email")
async def verify_email(
    req: VerifyEmailRequest,
    session: AsyncSession = Depends(get_session),
):
    if settings.AUTH_PROVIDER == "supabase":
        raise HTTPException(410, "Verify email through Supabase Auth")
    auth_service = PostgresAuthService(session)

    user = await auth_service.verify_email_token(req.token)
    if not user:
        raise HTTPException(status_code=400, detail="Invalid or expired verification token")

    await auth_service.mark_email_verified(user.id)
    return {"message": "Email verified successfully"}


# Google login has moved entirely to Supabase Auth (browser PKCE OAuth).
# This API module has no Google authorize, callback, token-exchange or
# Google client secret handling. Existing password accounts are supported
# temporarily during the staged migration.

# --- Supabase Auth cutover. Existing app user UUIDs remain authoritative. ---
class ClaimLegacyAccountRequest(BaseModel):
    password: str


def _supabase_bearer(request: Request) -> str:
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer ") or not auth_header[7:].strip():
        raise HTTPException(401, "Supabase bearer token required")
    if settings.AUTH_PROVIDER not in ("supabase", "hybrid"):
        raise HTTPException(503, "Supabase auth cutover is not enabled")
    return auth_header[7:].strip()


@router.get("/supabase/session")
async def restore_supabase_session(request: Request, session: AsyncSession = Depends(get_session_no_commit)):
    """Read-only bootstrap for an already linked, verified account.
    First login and account linking still require the full POST verification.
    """
    from app.services.supabase_identity import current_app_user
    user = await current_app_user(session, _supabase_bearer(request))
    if not user.email_verified:
        raise HTTPException(409, "ACCOUNT_SETUP_REQUIRED")
    return {"user": _finalize_user(user)}


@router.post("/supabase/session")
async def establish_supabase_session(
    request: Request,
    session: AsyncSession = Depends(get_session),
):
    """Idempotent app profile bootstrap; verified JWT + confirmed email required."""
    from app.services.supabase_identity import establish_app_user
    from app.middleware.auth import _finalize_user

    user = await establish_app_user(session, _supabase_bearer(request))
    return {"user": _finalize_user(user)}


@router.post("/supabase/claim")
async def claim_supabase_legacy_account(
    data: ClaimLegacyAccountRequest,
    request: Request,
    session: AsyncSession = Depends(get_session),
):
    """Bind an existing app account only after proving its old password."""
    from app.services.supabase_identity import claim_legacy_user
    from app.middleware.auth import _finalize_user

    user = await claim_legacy_user(session, _supabase_bearer(request), data.password)
    return {"user": _finalize_user(user)}
