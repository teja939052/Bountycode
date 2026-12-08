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
import hashlib
import hmac
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any
from uuid import UUID
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, Request, Response, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi import WebSocket
from app.config import get_settings
from app.database import get_session, RepositoryBase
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


def _matches_owner_identity(user_id: str, email: str) -> bool:
    """Match the configured account, but do not by itself authorize admin access."""
    try:
        return (UUID(str(user_id)) == UUID(settings.ADMIN_USER_ID.strip())
                and email.strip().lower() in _admin_emails())
    except (ValueError, AttributeError, TypeError):
        return False


def _is_owner(user: User) -> bool:
    """Require pinned identity and independently verified email."""
    return bool(user.email_verified) and _matches_owner_identity(str(user.id), user.email)


def _finalize_user(user: User) -> Dict[str, Any]:
    """Strip sensitive fields and compute server-authoritative role/is_admin.

    Admin status is derived ONLY from ADMIN_EMAILS (the owner). Subscription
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
        "plan": user.plan,
        "uid": user.uid,
        "honor": user.honor,
        "created_at": user.created_at.isoformat() if user.created_at else None,
        "email_verified": bool(user.email_verified),
        "password_hash": None,  # Never expose password hash
    }
    is_admin = _is_owner(user)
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
        if len(password.encode("utf-8")) > 72:
            return False, "Password exceeds the supported maximum length"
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
        password: Plain-text password (maximum 72 UTF-8 bytes).

    Returns:
        str: Bcrypt-hashed password string.
    """
    pwd_bytes = password.encode('utf-8')
    if len(pwd_bytes) > 72:
        raise ValueError("Password exceeds the supported maximum length")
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
    pwd_bytes = plain_password.encode('utf-8')
    if len(pwd_bytes) > 72:
        return False
    hash_bytes = hashed_password.encode('utf-8')
    try:
        return bcrypt.checkpw(pwd_bytes, hash_bytes)
    except Exception:
        return False


def create_access_token(user_id: str, refresh_jti: str | None = None) -> str:
    """Create a short-lived JWT access token.

    Args:
        user_id: MongoDB user ID to embed in the token payload.

    Returns:
        str: Encoded JWT access token string.
    """
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.JWT_ACCESS_MINUTES)
    payload = {
        "user_id": user_id,
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "type": "access",
        "sid": hashlib.sha256(refresh_jti.encode()).hexdigest() if refresh_jti else None,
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
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM], options={"require_exp": True, "require_iat": True})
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
    # Bind the access token to the current server-tracked refresh session.
    sid = payload.get("sid")
    if not isinstance(sid, str) or not user.refresh_jti or not hmac.compare_digest(sid, hashlib.sha256(user.refresh_jti.encode()).hexdigest()):
        raise HTTPException(status_code=401, detail="Session expired or revoked")
    return _finalize_user(user)


async def get_current_user_ws(
    websocket: WebSocket,
) -> Dict[str, Any]:
    """Authenticate a WebSocket connection from the httpOnly `pp_token` cookie.

    Args:
        websocket: The incoming WebSocket connection.

    Returns:
        Dict[str, Any]: Sanitized user document.

    Raises:
        HTTPException: 401 if no valid token is provided.
    """
    cookies = websocket.cookies
    raw = cookies.get(COOKIE_NAME)
    if not raw:
        raise HTTPException(status_code=401, detail="Missing token")
    payload = decode_token(raw)
    async for session in get_session():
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
    secure = settings.APP_ENVIRONMENT.lower() == "production" or samesite == "none" or settings.CORS_ORIGINS.split(",")[0].strip().startswith("https")
    response.set_cookie(
        key=cookie_name,
        value=token,
        httponly=True,
        secure=secure,
        samesite=samesite,
        max_age=max_age if max_age is not None else settings.JWT_ACCESS_MINUTES * 60,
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
    try:
        token = _extract_token(request, credentials)
        payload = decode_token(token)

        # Ensure this is an access token
        if payload.get("type") != "access":
            raise HTTPException(status_code=401, detail="Invalid token type")

        user_id = payload.get("user_id")
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid token payload")

        # Re-read the authoritative account on every request. Cached roles must
        # never survive revocation or a changed owner configuration.
        return await _user_from_payload(payload, session)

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


async def require_admin(user=Depends(get_current_user)):
    """Dependency that enforces admin-only access.

    Admin status is derived ONLY from ADMIN_EMAILS in config.
    Subscription plan never grants admin rights.

    Args:
        user: Authenticated user dict from get_current_user dependency.

    Returns:
        Dict[str, Any]: Sanitized user document.

    Raises:
        HTTPException: 403 if the user is not an admin.
    """
    if user.get("role") == "admin" and user.get("is_admin") is True:
        return user
    raise HTTPException(status_code=403, detail="Admin access required")
