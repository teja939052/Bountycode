"""Verified Supabase Auth identity bridge.

FastAPI remains the application backend. Supabase owns passwords, OAuth and
session refresh. No token signature or email address supplied by a client is
trusted without verification by Supabase Auth.
"""
import hashlib
import logging
import time
from uuid import UUID

import httpx
from fastapi import HTTPException
from jose import JWTError, jwt
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.config import get_settings
from app.models.identity import User

log = logging.getLogger(__name__)
settings = get_settings()
_verified_cache = {}
_jwks_cache = {"until": 0.0, "keys": []}


def _config():
    base = settings.SUPABASE_AUTH_URL.rstrip("/")
    if not base.startswith("https://") or not settings.SUPABASE_PUBLISHABLE_KEY:
        raise HTTPException(503, "Supabase authentication is not configured")
    return base, settings.SUPABASE_PUBLISHABLE_KEY


async def _fetch_identity(token: str) -> dict:
    """Ask GoTrue itself to authenticate the bearer token (HS256 fallback too)."""
    base, key = _config()
    async with httpx.AsyncClient(timeout=6.0) as client:
        try:
            response = await client.get(
                f"{base}/auth/v1/user",
                headers={"apikey": key, "Authorization": f"Bearer {token}"},
            )
        except httpx.HTTPError as exc:
            log.warning("Supabase identity service unavailable: %s", type(exc).__name__)
            raise HTTPException(503, "Identity service temporarily unavailable") from exc
    if response.status_code != 200:
        raise HTTPException(401, "Invalid or expired Supabase session")
    user = response.json()
    if not user.get("id"):
        raise HTTPException(401, "Invalid Supabase identity response")
    return user


def _assert_unexpired_session(claims: dict) -> None:
    """Enforce token expiry even on cached GoTrue introspection results.

    Supabase's /auth/v1/user verifies an HS256 token when first received, but
    a short-lived positive cache must not extend the token's own lifetime.
    """
    expires = claims.get("exp")
    if type(expires) not in (int, float) or expires <= time.time():
        raise HTTPException(401, "Invalid or expired Supabase token")
    not_before = claims.get("nbf")
    if not_before is not None and (
        type(not_before) not in (int, float) or not_before > time.time()
    ):
        raise HTTPException(401, "Supabase session is not yet valid")


async def verified_claims(token: str) -> dict:
    """Validate asymmetric JWT offline, or symmetric JWT remotely with GoTrue.

    JWKS is cached, never user-controlled. A signed token must have the exact
    issuer, authenticated audience, authenticated role, UUID subject and expiry.
    """
    base, _ = _config()
    issuer = f"{base}/auth/v1"
    try:
        header = jwt.get_unverified_header(token)
        alg = header.get("alg")
        if alg not in ("RS256", "ES256", "HS256"):
            raise HTTPException(401, "Unsupported session signature")
        if alg in ("RS256", "ES256"):
            now = time.monotonic()
            if now >= _jwks_cache["until"]:
                async with httpx.AsyncClient(timeout=6.0) as client:
                    response = await client.get(f"{issuer}/.well-known/jwks.json")
                    response.raise_for_status()
                _jwks_cache.update(keys=response.json().get("keys", []), until=now + 600)
            key = next((item for item in _jwks_cache["keys"]
                        if item.get("kid") == header.get("kid")
                        and item.get("alg", alg) == alg), None)
            if key is None:
                # Key rotation: invalidate cache for next request, but do not accept token.
                _jwks_cache["until"] = 0.0
                raise HTTPException(401, "Unknown signing key")
            claims = jwt.decode(
                token, key, algorithms=[alg],
                audience="authenticated", issuer=issuer,
            )
        else:
            # Supabase legacy HS256 projects cannot expose their symmetric
            # signing key. Let GoTrue authenticate instead of trusting claims.
            token_hash = hashlib.sha256(token.encode()).hexdigest()
            hit = _verified_cache.get(token_hash)
            if hit and hit[0] > time.monotonic():
                cached_claims = hit[1]
                _assert_unexpired_session(cached_claims)
                return cached_claims
            user = await _fetch_identity(token)
            unsigned = jwt.get_unverified_claims(token)
            if (unsigned.get("iss") != issuer
                    or unsigned.get("aud") != "authenticated"
                    or unsigned.get("role") != "authenticated"
                    or unsigned.get("sub") != user["id"]):
                raise HTTPException(401, "Invalid Supabase token claims")
            claims = dict(unsigned)
            # Bounded short cache to reduce remote lookups on backend requests.
            if len(_verified_cache) > 1000:
                _verified_cache.clear()
            _verified_cache[token_hash] = (
                time.monotonic() + min(45, max(0, int(claims.get("exp", 0) - time.time()))),
                claims,
            )
        _assert_unexpired_session(claims)
        if claims.get("role") != "authenticated" or claims.get("is_anonymous"):
            raise HTTPException(401, "Authenticated session required")
        UUID(claims["sub"])
        return claims
    except HTTPException:
        raise
    except (JWTError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(401, "Invalid or expired Supabase token") from exc
    except httpx.HTTPError as exc:
        log.warning("Supabase key endpoint unavailable: %s", type(exc).__name__)
        raise HTTPException(503, "Identity verification temporarily unavailable") from exc


async def current_app_user(session, token: str):
    claims = await verified_claims(token)
    result = await session.execute(select(User).where(
        User.supabase_auth_user_id == UUID(claims["sub"])
    ))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(409, "ACCOUNT_SETUP_REQUIRED")
    if (claims.get("email") or "").lower().strip() != user.email.lower().strip():
        raise HTTPException(409, "ACCOUNT_EMAIL_SYNC_REQUIRED")
    return user


async def establish_app_user(session, token: str):
    """Link only proven Google provider identities; never auto-claim by email."""
    claims = await verified_claims(token)
    auth_user = await _fetch_identity(token)
    if auth_user.get("id") != claims["sub"]:
        raise HTTPException(401, "Supabase identity mismatch")
    email = str(auth_user.get("email") or "").lower().strip()
    if not email or not auth_user.get("email_confirmed_at"):
        raise HTTPException(403, "Verify your email before continuing")
    subject = UUID(claims["sub"])
    found = await session.execute(select(User).where(User.supabase_auth_user_id == subject))
    user = found.scalar_one_or_none()
    if user:
        if user.email.strip().lower() != email:
            raise HTTPException(409, "ACCOUNT_EMAIL_SYNC_REQUIRED")
        return user

    found = await session.execute(select(User).where(func.lower(User.email) == email).with_for_update())
    existing = found.scalar_one_or_none()
    if existing:
        if existing.supabase_auth_user_id is not None:
            raise HTTPException(409, "ACCOUNT_ALREADY_LINKED")
        google_ids = set()
        verified_google_subjects = set()
        for identity in auth_user.get("identities") or []:
            if identity.get("provider") != "google":
                continue
            details = identity.get("identity_data") or {}
            ids = {str(v) for v in (identity.get("id"), details.get("sub")) if v}
            google_ids.update(ids)
            # For founder recovery require a provider-verified Google identity,
            # not just a confirmed Supabase email or editable user metadata.
            if (details.get("email_verified") is True
                    and str(details.get("email") or "").strip().lower() == email):
                verified_google_subjects.update(ids)

        if existing.google_id and str(existing.google_id) in google_ids:
            existing.supabase_auth_user_id = subject
            existing.email_verified = True
            await session.flush()
            return existing

        # Narrow founder recovery: exact server-pinned existing account,
        # a Google-verified Gmail identity, and no different provider already
        # linked to this account. Other students must prove their old password.
        from app.middleware.auth import _owner_user_id
        if (existing.id == _owner_user_id() and not existing.google_id
                and email.endswith("@gmail.com") and verified_google_subjects):
            existing.google_id = sorted(verified_google_subjects)[0]
            existing.supabase_auth_user_id = subject
            existing.email_verified = True
            existing.email_verification_token = None
            existing.email_verification_expires = None
            await session.flush()
            log.info("Linked pinned founder to verified Supabase Google identity")
            return existing

        # Never claim arbitrary student progress by email match alone.
        raise HTTPException(409, "LEGACY_CLAIM_REQUIRED")

    metadata = auth_user.get("user_metadata") or {}
    name = (str(metadata.get("full_name") or metadata.get("name") or
                email.split("@")[0])).strip()[:255] or "Student"
    user = User(
        email=email, name=name, password_hash="!supabase-managed!",
        plan="free", email_verified=True, supabase_auth_user_id=subject,
        onboarding={}, daily_usage={}, all_time_usage={},
    )
    session.add(user)
    try:
        await session.flush()
    except IntegrityError as exc:
        raise HTTPException(409, "Account changed while signing in; please retry") from exc
    return user


async def claim_legacy_user(session, token: str, password: str):
    """Requires BOTH an independently validated Supabase email and old password."""
    from app.middleware.auth import verify_password
    from app.middleware.rate_limiter import check_login_rate_limit, record_login_failure, clear_login_attempts

    claims = await verified_claims(token)
    auth_user = await _fetch_identity(token)
    if claims["sub"] != auth_user.get("id") or not auth_user.get("email_confirmed_at"):
        raise HTTPException(403, "Verify your email before linking accounts")
    email = str(auth_user.get("email") or "").lower().strip()
    check_login_rate_limit(email)
    lookup = await session.execute(
        select(User).where(func.lower(User.email) == email).with_for_update()
    )
    user = lookup.scalar_one_or_none()
    if not user or user.supabase_auth_user_id not in (None, UUID(claims["sub"])):
        record_login_failure(email)
        raise HTTPException(401, "Unable to link account")
    if user.supabase_auth_user_id is None:
        if not user.password_hash.startswith("$2") or not verify_password(password, user.password_hash):
            record_login_failure(email)
            raise HTTPException(401, "Old BountyCode password is incorrect")
        user.supabase_auth_user_id = UUID(claims["sub"])
        user.email_verified = True
        await session.flush()
    clear_login_attempts(email)
    return user
