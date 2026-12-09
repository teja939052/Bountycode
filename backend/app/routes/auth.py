from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status as http_status
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, EmailStr
from typing import Optional
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
import secrets
import hashlib
import base64
from urllib.parse import urlencode, urlsplit
from sqlalchemy.exc import IntegrityError
import logging
import asyncio
import re
import httpx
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

    # Readiness + per-category scores (async, fail-soft)
    try:
        from app.services.skill_assessment import get_readiness_score, get_weak_areas
        readiness = await get_readiness_score(uid)
        if readiness:
            state["readiness"] = readiness.get("overall")
            cats = {}
            for name, cat in (readiness.get("categories") or {}).items():
                try:
                    cats[name] = round(float(cat.get("score", 0)))
                except (TypeError, ValueError):
                    continue
            state["categories"] = cats

            # Derive a Next Best Action from the weakest available category
            cat_map = readiness.get("categories") or {}
            scored = []
            for name, cat in cat_map.items():
                try:
                    scored.append((name, float(cat.get("score", 0))))
                except (TypeError, ValueError):
                    continue
            if scored:
                scored.sort(key=lambda kv: kv[1])
                weakest = scored[0][0]
                state["next_mission"] = _MISSION_BY_CATEGORY.get(weakest)
    except Exception:
        pass

    # Weak areas (top 3)
    try:
        weak = await get_weak_areas(uid, top_n=3)
        if weak:
            state["weak_areas"] = [
                {"category": w.get("category_name") or w.get("category", ""),
                 "skill": w.get("skill", ""), "score": w.get("score", 0)}
                for w in weak
            ]
    except Exception:
        pass

    return state


_MISSION_BY_CATEGORY = {
    "dsa": {"label": "Solve a DSA problem", "to": "/problems", "minutes": 12},
    "cs_fundamentals": {"label": "CS Fundamentals drill", "to": "/coding", "minutes": 15},
    "interview": {"label": "Book a mock interview", "to": "/interview-booking", "minutes": 30},
    "resume": {"label": "Optimize your resume", "to": "/ats", "minutes": 10},
    "coding": {"label": "Solve a coding challenge", "to": "/coding", "minutes": 20},
    "aptitude": {"label": "Take an aptitude test", "to": "/aptitude", "minutes": 20},
}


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


# Browser-bound, short-lived OAuth transaction. Never link an arbitrary existing
# student account solely by email. The explicitly pinned founder identity is a
# narrow exception when Google has independently verified the exact Gmail inbox.
def _can_link_pinned_google_owner(existing_user, verified_google_email: str) -> bool:
    from app.middleware.auth import _owner_user_id

    owner_id = _owner_user_id()
    return bool(
        owner_id is not None
        and existing_user is not None
        and existing_user.id == owner_id
        and not existing_user.google_id
        and isinstance(existing_user.email, str)
        and existing_user.email.strip().lower() == verified_google_email
        and verified_google_email.endswith("@gmail.com")
    )


# Browser-bound, short-lived OAuth transaction. Never link by email alone.
_OAUTH_COOKIE = "bc_google_oauth"
_OAUTH_PATH = "/api/v1/auth/google"


def _google_config():
    origin = settings.CORS_ORIGINS.split(",")[0].strip().rstrip("/")
    callback = settings.GOOGLE_REDIRECT_URI
    if not settings.GOOGLE_CLIENT_ID or not settings.GOOGLE_CLIENT_SECRET:
        raise HTTPException(status_code=503, detail="Google sign-in is not configured")
    # Use the frontend's same-origin Pages proxy in production.
    if settings.APP_ENVIRONMENT == "production":
        if urlsplit(origin).scheme != "https" or callback != origin + _OAUTH_PATH + "/callback":
            raise HTTPException(status_code=503, detail="Google sign-in callback configuration is invalid")
    return origin, callback


@router.get("/google")
async def google_login():
    if settings.AUTH_PROVIDER == "supabase":
        raise HTTPException(410, "Use Supabase Google OAuth")
    origin, callback = _google_config()
    state, verifier = secrets.token_urlsafe(32), secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    params = urlencode({
        "client_id": settings.GOOGLE_CLIENT_ID,
        "redirect_uri": callback,
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
        "prompt": "select_account",
    })
    redirect = RedirectResponse("https://accounts.google.com/o/oauth2/v2/auth?" + params, status_code=303)
    redirect.set_cookie(_OAUTH_COOKIE, state + "." + verifier, max_age=600,
                        httponly=True, secure=callback.startswith("https://"),
                        samesite="lax", path=_OAUTH_PATH)
    redirect.headers["Cache-Control"] = "no-store"
    return redirect


@router.get("/google/callback")
async def google_callback(
    request: Request,
    session: AsyncSession = Depends(get_session),
):
    if settings.AUTH_PROVIDER == "supabase":
        raise HTTPException(410, "Use Supabase Google OAuth")
    origin, callback = _google_config()

    def finish(destination):
        redirect = RedirectResponse(origin + destination, status_code=303)
        redirect.delete_cookie(_OAUTH_COOKIE, path=_OAUTH_PATH,
                               secure=callback.startswith("https://"), httponly=True, samesite="lax")
        redirect.headers["Cache-Control"] = "no-store"
        return redirect

    cookie = request.cookies.get(_OAUTH_COOKIE, "")
    saved_state, separator, verifier = cookie.partition(".")
    state = request.query_params.get("state", "")
    code = request.query_params.get("code")
    if not separator or not saved_state or not verifier or not state or not secrets.compare_digest(saved_state, state):
        return finish("/login?oauth=invalid_state")
    if not code or request.query_params.get("error"):
        return finish("/login?oauth=cancelled")

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            token_resp = await client.post("https://oauth2.googleapis.com/token", data={
                "client_id": settings.GOOGLE_CLIENT_ID,
                "client_secret": settings.GOOGLE_CLIENT_SECRET,
                "code": code,
                "code_verifier": verifier,
                "grant_type": "authorization_code",
                "redirect_uri": callback,
            })
            token_resp.raise_for_status()
            access_token = token_resp.json().get("access_token")
            if not isinstance(access_token, str) or not access_token:
                return finish("/login?oauth=provider_error")
            user_resp = await client.get("https://openidconnect.googleapis.com/v1/userinfo",
                                         headers={"Authorization": "Bearer " + access_token})
            user_resp.raise_for_status()
            claims = user_resp.json()
    except (httpx.HTTPError, ValueError, AttributeError):
        return finish("/login?oauth=provider_error")

    subject = claims.get("sub")
    email = claims.get("email")
    if not isinstance(subject, str) or not subject or len(subject) > 255 or not isinstance(email, str) or claims.get("email_verified") is not True:
        return finish("/login?oauth=unverified_email")
    email = email.strip().lower()
    if not email or "@" not in email or len(email) > 255:
        return finish("/login?oauth=unverified_email")
    auth_service = PostgresAuthService(session)
    try:
        user = await auth_service.get_user_by_google_id(subject)
        if user is None:
            existing = await auth_service.get_user_by_email(email)
            if existing:
                # Only the immutable ADMIN_USER_ID account can be linked by
                # verified Google email without an existing password session.
                # This is founder recovery, NOT a generic student email-link.
                if not _can_link_pinned_google_owner(existing, email):
                    return finish("/login?oauth=existing_account")
                existing.google_id = subject
                existing.email_verified = True
                existing.email_verification_token = None
                existing.email_verification_expires = None
                user = existing
            else:
                # Google is not authoritative for arbitrary third-party emails.
                if not email.endswith("@gmail.com") and not claims.get("hd"):
                    return finish("/login?oauth=unverified_email")
                name = str(claims.get("name") or email.split("@")[0])[:255]
                # The existing schema requires a password hash. Use an unknowable random password.
                user, created = await auth_service.create_user(
                    email=email, password_hash=hash_password(secrets.token_urlsafe(32)),
                    name=name, google_id=subject, country="unknown", ip=None,
                )
                if not created:
                    return finish("/login?oauth=existing_account")
        user_id = str(user.id)
        access_jwt = create_access_token(user_id)
        refresh_jwt, refresh_jti = create_refresh_token(user_id)
        await auth_service.set_refresh_jti(user.id, refresh_jti)
        await session.commit()
    except IntegrityError:
        await session.rollback()
        return finish("/login?oauth=existing_account")

    # Google sign-in must land owners on the founder console too.
    owner = _finalize_user(user)
    redirect = finish("/admin" if owner["is_admin"] else "/dashboard")
    set_auth_cookie(redirect, access_jwt)
    set_auth_cookie(redirect, refresh_jwt, cookie_name="pp_refresh_token",
                    max_age=settings.JWT_REFRESH_EXPIRY_DAYS * 86400)
    return redirect


# --- Supabase Auth cutover. Existing app user UUIDs remain authoritative. ---
class ClaimLegacyAccountRequest(BaseModel):
    password: str


def _supabase_bearer(request: Request) -> str:
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer ") or not auth_header[7:].strip():
        raise HTTPException(401, "Supabase bearer token required")
    if settings.AUTH_PROVIDER != "supabase":
        raise HTTPException(503, "Supabase auth cutover is not enabled")
    return auth_header[7:].strip()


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
