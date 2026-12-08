from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status as http_status
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, EmailStr
from typing import Optional
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
import secrets
import hashlib
import hmac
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
    PasswordValidator,
    _finalize_user,
    _matches_owner_identity,
    _user_from_payload,
    COOKIE_NAME,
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

    refresh_token, refresh_jti = create_refresh_token(user_id)
    token = create_access_token(user_id, refresh_jti)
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
            meta={},
        ))
    except Exception:
        pass

    return {
        "token": token,
        "user": {k: v for k, v in _finalize_user(user).items() if k != "password_hash"},
    }


@router.post("/login")
async def login(
    req: UserLogin,
    response: Response,
    request: Request,
    session: AsyncSession = Depends(get_session),
):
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
        refresh_token, refresh_jti = create_refresh_token(user_id)
        token = create_access_token(user_id, refresh_jti)
        set_auth_cookie(response, token)
        set_auth_cookie(response, refresh_token, cookie_name="pp_refresh_token", max_age=settings.JWT_REFRESH_EXPIRY_DAYS * 86400)
        await auth_service.set_refresh_jti(user.id, refresh_jti)
        await log_audit(user_id, "auth.login", "session", ip_address=(request.client.host if request.client else None))
    except Exception as e:
        logger.exception("login error: %s", repr(e))
        raise HTTPException(status_code=500, detail="Login session error. Contact support.")

    return {
        "token": token,
        "user": {k: v for k, v in _finalize_user(user).items() if k != "password_hash"},
    }


@router.post("/refresh")
async def refresh_token(
    request: Request,
    response: Response,
    session: AsyncSession = Depends(get_session),
):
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
        user = await auth_service.get_user_for_update(UUID(user_id))
        if not user or not user.refresh_jti or user.refresh_jti != jti:
            raise HTTPException(status_code=401, detail="Invalid or revoked refresh token")

        # Rotate: mint a new jti and invalidate the old one.
        new_refresh_token, new_jti = create_refresh_token(user_id)
        new_access_token = create_access_token(user_id, new_jti)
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
        "email_verified": user.get("email_verified", False),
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
    auth_service = PostgresAuthService(session)
    updates = {}
    if req.name:
        updates["name"] = req.name
    if req.email and req.email.strip().lower() != user["email"].strip().lower():
        raise HTTPException(status_code=403, detail="Email changes require a verified ownership flow")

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
    auth_service = PostgresAuthService(session)

    user = await auth_service.get_user_by_email(req.email)
    if not user:
        return {"message": "If an account exists with this email, a reset link has been sent."}

    token = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=15)

    await auth_service.set_reset_token(user.id, hashlib.sha256(token.encode()).hexdigest(), expires_at)

    frontend_origin = settings.CORS_ORIGINS.split(",")[0].strip().rstrip("/")
    reset_link = f"{frontend_origin}/reset-password?{urlencode({'token': token, 'email': str(req.email)})}"

    subject, html = password_reset_email(user.name, reset_link)
    await send_email(req.email, subject, html)

    return {"message": "If an account exists with this email, a reset link has been sent."}


@router.post("/reset-password")
async def reset_password(
    req: ResetPasswordRequest,
    session: AsyncSession = Depends(get_session),
):
    auth_service = PostgresAuthService(session)

    user = await auth_service.get_user_by_email_for_update(req.email)
    if not user:
        raise HTTPException(status_code=400, detail="Invalid request")

    stored_token = user.reset_token
    expires_at = user.reset_token_expires

    if not stored_token or not secrets.compare_digest(stored_token, hashlib.sha256(req.token.encode()).hexdigest()):
        raise HTTPException(status_code=400, detail="Invalid or expired reset token")

    if not expires_at or datetime.now(timezone.utc) > expires_at.replace(tzinfo=timezone.utc):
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


@router.post("/resend-verification")
async def resend_verification(user=Depends(get_current_user), session: AsyncSession = Depends(get_session)):
    auth_service = PostgresAuthService(session)
    account = await auth_service.get_user_for_update(UUID(user["id"]))
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    if account.email_verified:
        return {"message": "Email already verified"}
    now = datetime.now(timezone.utc)
    expiry = account.email_verification_expires
    if expiry and expiry > now + timedelta(minutes=14):
        # New requests expire after 15 minutes; legacy 24-hour tokens are replaced.
        if expiry <= now + timedelta(minutes=15):
            raise HTTPException(status_code=429, detail="Please wait before requesting another email")
    token = secrets.token_urlsafe(32)
    await auth_service.set_email_verification_token(account.id, hashlib.sha256(token.encode()).hexdigest(), now + timedelta(minutes=15))
    from html import escape
    delivered = await send_email(account.email, "Verify your BountyCode email",
        "<p>Enter this one-time verification code in your signed-in BountyCode account.</p><p>" + escape(token) + "</p><p>Expires in 15 minutes.</p>")
    if not delivered:
        raise HTTPException(status_code=503, detail="Email delivery is unavailable")
    return {"message": "Verification code sent to your registered email"}


@router.post("/verify-email")
async def verify_email(
    req: VerifyEmailRequest,
    current=Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    auth_service = PostgresAuthService(session)

    user = await auth_service.get_user_for_update(UUID(current["id"]))
    if (not user or not user.email_verification_token or not user.email_verification_expires
        or user.email_verification_expires <= datetime.now(timezone.utc)
        or not secrets.compare_digest(user.email_verification_token, hashlib.sha256(req.token.encode()).hexdigest())):
        raise HTTPException(status_code=400, detail="Invalid or expired verification token")

    await auth_service.mark_email_verified(user.id)
    return {"message": "Email verified successfully"}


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


def _google_authorization_url(callback, state, verifier):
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
    return "https://accounts.google.com/o/oauth2/v2/auth?" + params


def _owner_oauth_signature(value: str) -> str:
    return hmac.new(settings.JWT_SECRET.encode(), ("owner-google-verification:" + value).encode(), hashlib.sha256).hexdigest()


def _owner_transaction(cookie: str, now: int):
    """Validate owner verification intent, expiry and signed session binding."""
    parts = cookie.split(".")
    if len(parts) != 7 or parts[2] != "owner":
        return None
    state, verifier, mode, uid, sid, expiry, signature = parts
    if (not state or not verifier or not sid or not expiry.isascii() or not expiry.isdigit()
            or len(expiry) > 12 or int(expiry) <= now
            or not hmac.compare_digest(signature, _owner_oauth_signature(".".join(parts[:-1])))):
        return None
    return uid, sid


def _write_google_cookie(response, callback, value):
    response.set_cookie(_OAUTH_COOKIE, value, max_age=600,
                        httponly=True, secure=callback.startswith("https://"),
                        samesite="lax", path=_OAUTH_PATH)
    response.headers["Cache-Control"] = "no-store"


@router.get("/google")
async def google_login():
    origin, callback = _google_config()
    state, verifier = secrets.token_urlsafe(32), secrets.token_urlsafe(48)
    redirect = RedirectResponse(_google_authorization_url(callback, state, verifier), status_code=303)
    _write_google_cookie(redirect, callback, state + "." + verifier)
    return redirect


@router.post("/google/verify-owner")
async def google_verify_owner(request: Request, response: Response, session: AsyncSession = Depends(get_session)):
    """Explicitly verify the pinned existing owner using both login and Google proof."""
    raw = request.cookies.get(COOKIE_NAME, "")
    payload = decode_token(raw)
    current = await _user_from_payload(payload, session)
    if not _matches_owner_identity(current["id"], current["email"]):
        raise HTTPException(status_code=403, detail="Owner verification is restricted")
    if not current["email"].lower().endswith("@gmail.com"):
        raise HTTPException(status_code=403, detail="This verification path requires a Gmail account")
    origin, callback = _google_config()
    state, verifier = secrets.token_urlsafe(32), secrets.token_urlsafe(48)
    expiry = str(int(datetime.now(timezone.utc).timestamp()) + 600)
    transaction = ".".join((state, verifier, "owner", current["id"], payload["sid"], expiry))
    _write_google_cookie(response, callback, transaction + "." + _owner_oauth_signature(transaction))
    return {"authorization_url": _google_authorization_url(callback, state, verifier)}


@router.get("/google/callback")
async def google_callback(
    request: Request,
    session: AsyncSession = Depends(get_session),
):
    origin, callback = _google_config()

    def finish(destination):
        redirect = RedirectResponse(origin + destination, status_code=303)
        redirect.delete_cookie(_OAUTH_COOKIE, path=_OAUTH_PATH,
                               secure=callback.startswith("https://"), httponly=True, samesite="lax")
        redirect.headers["Cache-Control"] = "no-store"
        return redirect

    cookie = request.cookies.get(_OAUTH_COOKIE, "")
    parts = cookie.split(".")
    owner_intent = len(parts) != 2
    error_page = "/admin?verify=" if owner_intent else "/login?oauth="
    if len(parts) not in (2, 7):
        return finish(error_page + "invalid_state")
    saved_state, verifier = parts[:2]
    state = request.query_params.get("state", "")
    code = request.query_params.get("code")
    if not saved_state or not verifier or not state or not secrets.compare_digest(saved_state, state):
        return finish(error_page + "invalid_state")
    owner = None
    owner_sid = None
    if owner_intent:
        transaction = _owner_transaction(cookie, int(datetime.now(timezone.utc).timestamp()))
        if transaction is None:
            return finish(error_page + "invalid_state")
        uid, owner_sid = transaction
        try:
            payload = decode_token(request.cookies.get(COOKIE_NAME, ""))
            owner = await _user_from_payload(payload, session)
            if (owner["id"] != uid or payload.get("sid") != owner_sid
                    or not _matches_owner_identity(owner["id"], owner["email"])):
                return finish(error_page + "wrong_session")
        except HTTPException:
            return finish(error_page + "sign_in_again")
    if not code or request.query_params.get("error"):
        return finish(error_page + "cancelled")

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
                return finish(error_page + "provider_error")
            user_resp = await client.get("https://openidconnect.googleapis.com/v1/userinfo",
                                         headers={"Authorization": "Bearer " + access_token})
            user_resp.raise_for_status()
            claims = user_resp.json()
    except (httpx.HTTPError, ValueError, AttributeError):
        return finish(error_page + "provider_error")

    subject = claims.get("sub")
    email = claims.get("email")
    if not isinstance(subject, str) or not subject or len(subject) > 255 or not isinstance(email, str) or claims.get("email_verified") is not True:
        return finish(error_page + "unverified_email")
    email = email.strip().lower()
    if not email or "@" not in email or len(email) > 255:
        return finish(error_page + "unverified_email")
    auth_service = PostgresAuthService(session)
    try:
        user = await auth_service.get_user_by_google_id(subject)
        if owner is not None:
            # Both the existing local session and the exact verified Gmail identity
            # must agree; ordinary Google sign-in still never links by email alone.
            if email != owner["email"].strip().lower() or not email.endswith("@gmail.com"):
                return finish(error_page + "wrong_google_account")
            account = await auth_service.get_user_for_update(UUID(owner["id"]))
            if (account is None or not _matches_owner_identity(str(account.id), account.email)
                    or account.email.strip().lower() != email or not account.refresh_jti
                    or not hmac.compare_digest(hashlib.sha256(account.refresh_jti.encode()).hexdigest(), owner_sid)
                    or (account.google_id and account.google_id != subject)
                    or (user is not None and user.id != account.id)):
                return finish(error_page + "wrong_session")
            user = await auth_service.update_user(account.id, {
                "google_id": subject, "email_verified": True,
                "email_verification_token": None, "email_verification_expires": None,
            })
            if user is None:
                return finish(error_page + "wrong_session")
        elif user is None:
            # Existing password accounts must authenticate normally; do not silently link.
            if await auth_service.get_user_by_email(email):
                return finish(error_page + "existing_account")
            # Google is not authoritative for arbitrary third-party email addresses.
            if not email.endswith("@gmail.com") and not claims.get("hd"):
                return finish(error_page + "unverified_email")
            name = str(claims.get("name") or email.split("@")[0])[:255]
            # The existing schema requires a password hash. Use an unknowable random password.
            user, created = await auth_service.create_user(
                email=email, password_hash=hash_password(secrets.token_urlsafe(32)),
                name=name, google_id=subject, country="unknown", ip=None,
            )
            if not created:
                return finish(error_page + "existing_account")
        user_id = str(user.id)
        refresh_jwt, refresh_jti = create_refresh_token(user_id)
        access_jwt = create_access_token(user_id, refresh_jti)
        await auth_service.set_refresh_jti(user.id, refresh_jti)
        await session.commit()
    except IntegrityError:
        await session.rollback()
        return finish(error_page + "existing_account")

    redirect = finish("/admin" if owner is not None else "/dashboard")
    set_auth_cookie(redirect, access_jwt)
    set_auth_cookie(redirect, refresh_jwt, cookie_name="pp_refresh_token",
                    max_age=settings.JWT_REFRESH_EXPIRY_DAYS * 86400)
    return redirect
