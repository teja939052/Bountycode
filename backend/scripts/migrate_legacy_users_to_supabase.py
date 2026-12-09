"""Import usable legacy BountyCode accounts into Supabase Auth through GoTrue Admin.

Run this one-off command from backend/ using trusted server-side credentials.
Dry-run is the default and NEVER writes. --apply requires SMTP_READY=true
because most existing users did not verify their email and must receive a
confirmation message before using Supabase sign-in.

- Uses SUPABASE_SERVICE_ROLE_KEY only on the server (never committed or printed).
- Preserves public.users.id, bcrypt hashes, plans, and all student progress.
- Passes bcrypt password_hash to supported GoTrue Admin createUser API.
- Maps new Supabase Auth UUIDs in public.users.supabase_auth_user_id.
- Never marks previously unverified email addresses confirmed.
- Never imports the 8 test-placeholder accounts as usable student identities.
- Idempotent: interrupted runs reconcile already-created auth.users rows.
- Never prints user emails or password hashes to output or logs.
"""
import argparse
import asyncio
import os
import re
import sys
from uuid import UUID
from urllib.parse import urlparse

import httpx
from sqlalchemy import text
from app.database import get_session_factory

BCRYPT = re.compile(r"^\$2[aby]\$\d{2}\$[./A-Za-z0-9]{53}$")


def is_usable_hash(value: str | None) -> bool:
    return bool(value and BCRYPT.fullmatch(value))


def settings():
    base = os.environ.get("SUPABASE_AUTH_URL", "").rstrip("/")
    if not base.startswith("https://"):
        raise RuntimeError("SUPABASE_AUTH_URL must use HTTPS")
    hostname = urlparse(base).hostname or ""
    if not hostname.endswith(".supabase.co"):
        raise RuntimeError("Expected hosted Supabase project URL")
    return base, hostname.split(".")[0]


async def preflight(session):
    rows = (await session.execute(text("""
        select id, email, name, password_hash, email_verified,
               supabase_auth_user_id, google_id
        from public.users order by id
    """))).mappings().all()
    ids = set()
    emails = set()
    for row in rows:
        if row["id"] in ids or row["email"].lower().strip() in emails:
            raise RuntimeError("Duplicate app user identity; stop migration")
        ids.add(row["id"])
        emails.add(row["email"].lower().strip())
    candidates = [r for r in rows if is_usable_hash(r["password_hash"])]
    placeholders = len(rows) - len(candidates)
    unverified = sum(not r["email_verified"] for r in candidates)
    linked = sum(r["supabase_auth_user_id"] is not None for r in candidates)
    return rows, candidates, {
        "application_records": len(rows), "eligible_bcrypt": len(candidates),
        "excluded_invalid_hash": placeholders, "unverified_email": unverified,
        "already_linked": linked,
    }


async def get_auth_user(session, user_id: UUID, email: str):
    """Never adopt a user with a different subject or email."""
    matches = (await session.execute(text("""
        select id, lower(email) as email from auth.users
        where id = :id or lower(email) = :email
    """), {"id": user_id, "email": email.lower().strip()})).mappings().all()
    for match in matches:
        if match["id"] != user_id or match["email"] != email.lower().strip():
            raise RuntimeError("Conflicting Auth identity; manual investigation required")
    return matches[0]["id"] if matches else None


async def run(apply: bool, expected: int | None, confirm_project: str | None):
    base, project_ref = settings()
    factory = get_session_factory()
    async with factory() as session:
        rows, candidates, stats = await preflight(session)
        print("Preflight:", stats)
        if not apply:
            print("DRY RUN: No Supabase Auth accounts created or modified.")
            return 0
        if not confirm_project or confirm_project != project_ref:
            raise RuntimeError("Refuse write: --confirm-project must match Supabase URL project reference")
        if expected is None or expected != len(candidates):
            raise RuntimeError("Refuse write: --expected-eligible must equal live eligible count")
        if os.getenv("SMTP_READY", "").lower() != "true":
            raise RuntimeError("Refuse write: configure and test Resend SMTP, then set SMTP_READY=true")
        key = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
        if not key or key.startswith("sb_publishable_"):
            raise RuntimeError("SUPABASE_SERVICE_ROLE_KEY must be a server-only secret/service key")
        if len(rows) != len(candidates):
            print("Note: invalid-hash/test records excluded, not treated as live identities.")

        created = linked = skipped = failed = 0
        async with httpx.AsyncClient(timeout=20.0, follow_redirects=False) as http:
            for legacy in candidates:
                old_id = legacy["id"]
                email = legacy["email"].lower().strip()
                if legacy["supabase_auth_user_id"] is not None:
                    if legacy["supabase_auth_user_id"] != old_id:
                        raise RuntimeError("Existing app/Auth identity mismatch; stop")
                    linked += 1
                    continue
                try:
                    existing_auth_id = await get_auth_user(session, old_id, email)
                    if existing_auth_id is None:
                        response = await http.post(
                            f"{base}/auth/v1/admin/users",
                            headers={
                                "apikey": key,
                                "Authorization": f"Bearer {key}",
                                "Content-Type": "application/json",
                            },
                            json={
                                "id": str(old_id),
                                "email": email,
                                "password_hash": legacy["password_hash"],
                                "email_confirm": bool(legacy["email_verified"]),
                                "user_metadata": {"name": legacy["name"][:255]},
                                "app_metadata": {"legacy_app_id": str(old_id)},
                            },
                        )
                        # Avoid logging any response body, URL or email.
                        if response.status_code not in (200, 201):
                            raise RuntimeError(f"GoTrue createUser returned HTTP {response.status_code}")
                        returned_id = UUID(str(response.json()["id"]))
                        if returned_id != old_id:
                            raise RuntimeError("GoTrue returned unexpected subject; stop")
                        created += 1
                    result = await session.execute(text("""
                        update public.users
                           set supabase_auth_user_id = :auth_id
                         where id = :legacy_id
                           and supabase_auth_user_id is null
                        returning id
                    """), {"auth_id": old_id, "legacy_id": old_id})
                    if result.scalar_one_or_none() != old_id:
                        raise RuntimeError("Legacy identity changed concurrently")
                    await session.commit()
                    linked += 1
                except Exception as exc:
                    await session.rollback()
                    failed += 1
                    print("One account failed migration (details redacted):", type(exc).__name__)
                    # Stop on first failure. Idempotent rerun resumes safely.
                    break
        print("Completed:", {"auth_accounts_created": created,
                             "app_accounts_linked": linked,
                             "skipped": skipped, "failed": failed,
                             "excluded_invalid_hash": stats["excluded_invalid_hash"],
                             "need_email_confirmation": stats["unverified_email"]})
        return 0 if failed == 0 else 1


def main():
    parser = argparse.ArgumentParser(description="Safe one-off legacy -> Supabase Auth migration")
    parser.add_argument("--apply", action="store_true", help="Create/link accounts; default dry-run")
    parser.add_argument("--confirm-project", default=None, help="Exact target Supabase project ref")
    parser.add_argument("--expected-eligible", type=int, default=None)
    args = parser.parse_args()
    try:
        code = asyncio.run(run(args.apply, args.expected_eligible, args.confirm_project))
    except Exception as exc:
        print("Preflight failed:", type(exc).__name__, str(exc)[:180], file=sys.stderr)
        return 1
    return code


if __name__ == "__main__":
    sys.exit(main())
