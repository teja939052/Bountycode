"""Authentication middleware and utilities for BountyCode.

Provides JWT-based authentication with httpOnly cookies, password hashing,
WebSocket auth, and plan-based access control dependencies.

Migrated to PostgreSQL via SQLAlchemy async + UserRepository.
Legacy MongoDB ObjectId → PostgreSQL UUID mapping is supported via
UserIdentityMap for backward-compatible auth resolution during transition.
"""
import logging
import re
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any
from uuid import UUID
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, Request, Response, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi import WebSocket
from app.config import get_settings
from app.database import get_session, get_session_factory, RepositoryBase
from app.database import AsyncSession
from app.services.cache import cache
from app.repositories.identity import (
    UserRepository,
    UserIdentityMapRepository,
)
from app.models.identity import User

logger = logging.getLogger(__name__)
settings = get_settings()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer(auto_error=False)
COOKIE_NAME = "pp_token"
USER_CACHE_TTL = 300


def _admin_emails() -> set:
    """Return the set of owner/admin email addresses from config.

    Parses the comma-separated ADMIN_EMAILS environment variable and returns
    a normalized set of lowercase email strings.

    Returns:
        set: Lowercased, stripped admin email addresses.
    """
    emails = settings.ADMIN_EMAILS or ""
    return {e.strip().lower() for e in emails.split(",") if e.strip()}


def _owner_user_id() -> UUID | None:
    """Return a trusted owner identity only if ADMIN_USER_ID is a valid UUID.

    Never interpret an invalid or partial ID as an email, wildcard, or role.
    """
    configured = (settings.ADMIN_USER_ID or "").strip()
    if not configured:
        return None
    try:
        return UUID(configured)
    except (ValueError, AttributeError):
        logger.warning("ADMIN_USER_ID is set but not a valid UUID; owner pin ignored")
        return None


def _finalize_user(user: User) -> Dict[str, Any]:
    """Strip sensitive fields and compute server-authoritative role/is_admin.

    Admin status is derived only from server-configured ADMIN_EMAILS or\n    a strictly validated ADMIN_USER_ID. Subscription
    plan never grants admin rights — so Pro/Lifetime customers cannot escalate
    to admin. Role/is_admin is recomputed on every request (never cached).

    Args:
        user: SQLAlchemy User model instance.

    Returns:
        Dict[str, Any]: Sanitized user dict with 'id', 'is_admin', and 'role' fields.
    """
    user_dict = {
        "id": str(user.id),
        "email": user.email,
        "name": user.name,
        "onboarding_completed": (getattr(user, "onboarding", None) or {}).get("completed") is True,
        "plan": user.plan,
        "uid": user.uid,
        "honor": user.honor,
        "created_at": user.created_at.isoformat() if user.created_at else None,
        "password_hash": None,  # Never expose password hash
    }
    owner_id = _owner_user_id()
    is_admin = (
        (owner_id is not None and user.id == owner_id)
        or user.email.strip().lower() in _admin_emails()
    )
    user_dict["is_admin"] = is_admin
    user_dict["role"] = "admin" if is_admin else None
    return user_dict


class PasswordValidator:
    """Password strength validation against configured security policies."""

    @staticmethod
    def validate(password: str) -> tuple[bool, str]:
        """Validate a password against configured security rules.

        Checks minimum length, required numbers, and required special characters
        based on Settings.

        Args:
            password: Plain-text password to validate.

        Returns:
            tuple[bool, str]: (is_valid, message) where message describes the result.
        """
        if len(password) < settings.PASSWORD_MIN_LENGTH:
            return False, f"Password must be at least {settings.PASSWORD_MIN_LENGTH} characters long"
        
        if settings.PASSWORD_REQUIRE_NUMBER and not re.search(r"\d", password):
            return False, "Password must contain at least one number"
        
        if settings.PASSWORD_REQUIRE_SPECIAL and not re.search(r"[!@#$%^&*(),.?\":{}|<>]", password):
            return False, "Password must contain at least one special character"
        
        return True, "Password is valid"


import bcrypt

def hash_password(password: str) -> str:
    """Hash a password using bcrypt.

    Args:
        password: Plain-text password (truncated to 72 bytes for bcrypt).

    Returns:
        str: Bcrypt-hashed password string.
    """
    pwd_bytes = password.encode('utf-8')[:72]
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(pwd_bytes, salt).decode('utf-8')


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain-text password against a bcrypt hash.

    Args:
        plain_password: User-provided plain-text password.
        hashed_password: Stored bcrypt hash.

    Returns:
        bool: True if the password matches the hash, False otherwise.
    """
    pwd_bytes = plain_password.encode('utf-8')[:72]
    hash_bytes = hashed_password.encode('utf-8')
    try:
        return bcrypt.checkpw(pwd_bytes, hash_bytes)
    except Exception:
        return False


def create_access_token(user_id: str) -> str:
    """Create a short-lived JWT access token.

    Args:
        user_id: MongoDB user ID to embed in the token payload.

    Returns:
        str: Encoded JWT access token string.
    """
    expire = datetime.now(timezone.utc) + timedelta(days=settings.JWT_EXPIRY_DAYS)
    payload = {
        "user_id": user_id,
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "type": "access"
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def create_refresh_token(user_id: str) -> tuple:
    """Create a rotating JWT refresh token with a server-side jti.

    The jti enables server-side revocation if needed.

    Args:
        user_id: MongoDB user ID to embed in the token payload.

    Returns:
        tuple[str, str]: (encoded JWT refresh token, jti string).
    """
    jti = secrets.token_urlsafe(16)
    expire = datetime.now(timezone.utc) + timedelta(days=settings.JWT_REFRESH_EXPIRY_DAYS)
    payload = {
        "user_id": user_id,
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "type": "refresh",
        "jti": jti,
    }
    token = jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
    return token, jti


def decode_token(token: str) -> Dict[str, Any]:
    """Decode and validate a JWT token.

    Args:
        token: Raw JWT string from the Authorization header or cookie.

    Returns:
        Dict[str, Any]: Decoded token payload.

    Raises:
        HTTPException: 401 if the token is invalid or expired.
    """
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
        return payload
    except JWTError as e:
        logger.warning(f"JWT decode error: {e}")
        raise HTTPException(status_code=401, detail="Invalid or expired token")


async def _user_from_payload(
    payload: Dict[str, Any],
    session: AsyncSession,
) -> Dict[str, Any]:
    """Fetch a user from an authenticated JWT payload, or raise 401.

    Resolves the user_id from the JWT. First tries PostgreSQL UUID lookup,
    then falls back to legacy MongoDB ObjectId → UUID mapping via
    UserIdentityMap for backward compatibility during migration.

    Args:
        payload: Decoded JWT payload dict.
        session: SQLAlchemy async session.

    Returns:
        Dict[str, Any]: Sanitized user document with id, is_admin, and role.

    Raises:
        HTTPException: 401 if token type is wrong, user_id is missing, user not found,
            or the user ID is invalid.
    """
    if payload.get("type") != "access":
        raise HTTPException(status_code=401, detail="Invalid token type")
    user_id = payload.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid token payload")

    user_repo = UserRepository(session)

    # Try PostgreSQL UUID lookup first
    try:
        parsed_uuid = UUID(str(user_id))
        user = await user_repo.get_by_id(parsed_uuid)
    except (ValueError, AttributeError):
        parsed_uuid = None
        user = None

    # Fall back to legacy MongoDB ObjectId → UUID mapping
    if user is None:
        legacy_id = await UserIdentityMapRepository(session).get_postgres_id(str(user_id))
        if legacy_id:
            user = await user_repo.get_by_id(legacy_id)

    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return _finalize_user(user)


async def get_current_user_ws(
    websocket: WebSocket,
    token: Optional[str] = None,
) -> Dict[str, Any]:
    """Authenticate WebSocket identity without accepting Supabase tokens in URLs.

    Supabase mode takes the access token from a browser WebSocket subprotocol:
    Sec-WebSocket-Protocol: bountycode-auth.<token>.
    Legacy mode retains the httpOnly cookie and optional old query token.
    """
    if settings.AUTH_PROVIDER in ("supabase", "hybrid"):
        from app.services.supabase_identity import current_app_user

        protocols = [
            item.strip() for item in
            websocket.headers.get("sec-websocket-protocol", "").split(",")
        ]
        supplied = next(
            (p[len("bountycode-auth."):] for p in protocols
             if p.startswith("bountycode-auth.")), None
        )
        if supplied:
            async with get_session_factory()() as session:
                return _finalize_user(await current_app_user(session, supplied))
        if settings.AUTH_PROVIDER == "supabase":
            raise HTTPException(status_code=401, detail="Missing WebSocket session")

    raw = websocket.cookies.get(COOKIE_NAME) or token
    if not raw:
        raise HTTPException(status_code=401, detail="Missing token")
    payload = decode_token(raw)
    async with get_session_factory()() as session:
        return await _user_from_payload(payload, session)


def set_auth_cookie(response: Response, token: str, max_age: int = None, cookie_name: str = COOKIE_NAME):
    """Set the authentication httpOnly cookie on the response.

    Args:
        response: FastAPI Response object to modify.
        token: JWT token string to store.
        max_age: Cookie max-age in seconds (defaults to JWT expiry days).
        cookie_name: Name of the cookie (default: 'pp_token').
    """
    samesite = settings.COOKIE_SAMESITE.lower()
    secure = samesite == "none" or settings.CORS_ORIGINS.split(",")[0].strip().startswith("https")
    response.set_cookie(
        key=cookie_name,
        value=token,
        httponly=True,
        secure=secure,
        samesite=samesite,
        max_age=max_age or (settings.JWT_EXPIRY_DAYS * 86400),
        path="/",
    )


def clear_auth_cookie(response: Response, cookie_name: str = COOKIE_NAME):
    """Clear the authentication cookie from the response.

    Args:
        response: FastAPI Response object to modify.
        cookie_name: Name of the cookie to delete (default: 'pp_token').
    """
    response.delete_cookie(key=cookie_name, path="/")


def _extract_token(request: Request, credentials: HTTPAuthorizationCredentials = None) -> str:
    """Extract JWT token from the request (Authorization header or cookie).

    Args:
        request: Incoming FastAPI Request.
        credentials: Optional HTTPBearer credentials from the request header.

    Returns:
        str: Raw JWT token string.

    Raises:
        HTTPException: 401 if no token is found in header or cookie.
    """
    if credentials and credentials.credentials:
        return credentials.credentials
    token = request.cookies.get(COOKIE_NAME)
    if token:
        return token
    raise HTTPException(status_code=401, detail="Not authenticated")


async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    session: AsyncSession = Depends(get_session),
):
    """Get current authenticated user with caching.

    Only the user document is cached; is_admin/role are recomputed on every
    request via _finalize_user so privilege changes are never served stale.

    Args:
        request: Incoming FastAPI Request.
        credentials: HTTPBearer credentials from the Authorization header.
        session: SQLAlchemy async session (injected via Depends).

    Returns:
        Dict[str, Any]: Sanitized user document with id, is_admin, and role.

    Raises:
        HTTPException: 401 if the token is missing, invalid, or the user does not exist.
    """
    if settings.AUTH_PROVIDER in ("supabase", "hybrid"):
        # In hybrid mode, existing password sessions remain valid while Google
        # identities use exclusively Supabase Auth. JWT issuer here is a routing
        # hint, never an authorization decision: current_app_user verifies the
        # Supabase token's signature/claims before trusting its identity.
        from app.services.supabase_identity import current_app_user
        supplied = _extract_token(request, credentials)
        use_supabase = settings.AUTH_PROVIDER == "supabase"
        if not use_supabase:
            try:
                unverified = jwt.get_unverified_claims(supplied)
                use_supabase = (
                    unverified.get("iss") ==
                    settings.SUPABASE_AUTH_URL.rstrip("/") + "/auth/v1"
                )
            except (JWTError, ValueError, TypeError):
                pass
        if use_supabase:
            authenticated_user = await current_app_user(session, supplied)
            user_dict = _finalize_user(authenticated_user)
            request.state.audit_actor_id = user_dict.get("id")
            return user_dict

    try:
        token = _extract_token(request, credentials)
        payload = decode_token(token)

        # Ensure this is an access token
        if payload.get("type") != "access":
            raise HTTPException(status_code=401, detail="Invalid token type")

        user_id = payload.get("user_id")
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid token payload")

        # Check cache first (sanitized user dict only — no derived privileges cached)
        cache_key = f"user:{user_id}"
        cached_user = await cache.get("auth", cache_key)
        if cached_user:
            # Older cache entries lack current owner flags. Never reuse stale
            # authorization attributes from Redis; recompute from the trusted
            # server configuration for the authenticated user identity.
            owner_id = _owner_user_id()
            allowed = (
                (owner_id is not None and str(owner_id) == str(cached_user.get("id")))
                or str(cached_user.get("email") or "").strip().lower() in _admin_emails()
            )
            request.state.audit_actor_id = cached_user.get("id")
            return {**cached_user, "is_admin": allowed,
                    "role": "admin" if allowed else None}

        # Fetch from database via repository
        user_dict = await _user_from_payload(payload, session)

        # Cache the sanitized user dict
        await cache.set("auth", cache_key, user_dict, ttl=USER_CACHE_TTL)
        request.state.audit_actor_id = user_dict.get("id")
        return user_dict

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Authentication error: {e}")
        raise HTTPException(status_code=401, detail="Authentication failed")


async def optional_get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    session: AsyncSession = Depends(get_session),
):
    """Get current user if authenticated, otherwise None.

    Useful for public routes that behave differently for logged-in users.

    Args:
        request: Incoming FastAPI Request.
        credentials: Optional HTTPBearer credentials.
        session: SQLAlchemy async session (injected via Depends).

    Returns:
        Dict[str, Any] | None: Sanitized user document, or None if not authenticated.
    """
    try:
        return await get_current_user(request, credentials, session)
    except HTTPException:
        return None


async def get_current_user_with_plan(user=Depends(get_current_user)):
    """Get current user with plan information.

    Args:
        user: Authenticated user dict from get_current_user dependency.

    Returns:
        Dict[str, Any]: User document including plan field.
    """
    return user


def require_plan(required_plan: str):
    """Dependency factory for plan-based access control.

    Args:
        required_plan: Minimum plan tier required ('free', 'premium', 'pro', 'enterprise').

    Returns:
        Callable: FastAPI dependency that raises 403 if the user's plan is too low.

    Raises:
        HTTPException: 403 if the user's plan is below the required tier.
    """
    def dependency(user=Depends(get_current_user)):
        plan = user.get("plan", "free")
        plan_hierarchy = {"free": 0, "premium": 1, "pro": 2, "enterprise": 3}
        if plan_hierarchy.get(plan, 0) < plan_hierarchy.get(required_plan, 0):
            raise HTTPException(
                status_code=403,
                detail=f"This feature requires a {required_plan} plan or higher"
            )
        return user
    return dependency


async def _verified_admin_session_is_live(claims: dict) -> bool:
    """AAL2 is necessary but insufficient: require an active GoTrue session.

    JWTs are self-contained and can remain valid after session revocation.
    Rechecking auth.sessions on sensitive admin calls closes that window.
    """
    from sqlalchemy import text

    try:
        session_id = UUID(str(claims.get("session_id") or ""))
        subject = UUID(str(claims.get("sub") or ""))
    except (TypeError, ValueError):
        return False
    try:
        async with get_session_factory()() as db:
            result = await db.execute(
                text(
                    "SELECT EXISTS(SELECT 1 FROM auth.sessions "
                    "WHERE id = :session_id AND user_id = :subject "
                    "AND (not_after IS NULL OR not_after > now()))"
                ),
                {"session_id": session_id, "subject": subject},
            )
            return result.scalar() is True
    except Exception:
        logger.exception("Unable to verify active administrator session")
        # Never grant access on a database or identity-service failure.
        raise HTTPException(503, "Administrator session verification unavailable")


async def require_admin(user=Depends(get_current_user), request: Request = None):
    """Dependency that enforces admin-only access.

    Admin status is derived only from the server-owned owner ID or email allowlist.
    Subscription plan never grants admin rights.

    Args:
        user: Authenticated user dict from get_current_user dependency.

    Returns:
        Dict[str, Any]: Sanitized user document.

    Raises:
        HTTPException: 403 if the user is not an admin.
    """
    if user.get("role") != "admin" or user.get("is_admin") is not True:
        raise HTTPException(status_code=403, detail="Admin access required")

    if settings.ADMIN_REQUIRE_MFA:
        # A subscription tier, user metadata, or React flag cannot grant
        # privileged access. Reverify a valid Supabase access token and require
        # its server-signed authenticator assurance level (aal2).
        if request is None:
            raise HTTPException(status_code=403, detail="Administrator MFA required")
        from app.services.supabase_identity import verified_claims
        # Use the same bearer-first credential as get_current_user, even
        # when a legacy cookie is still present in this browser.
        token = _extract_token(request, await security(request))
        claims = await verified_claims(token)
        if claims.get("aal") != "aal2":
            raise HTTPException(status_code=403, detail="Administrator MFA verification required")
        if not await _verified_admin_session_is_live(claims):
            raise HTTPException(status_code=401, detail="Administrator session is no longer active")
    return user
