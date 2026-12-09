#!/usr/bin/env python3
"""Owner-operated, resumable BountyCode legacy -> Supabase Auth invitations.

USAGE (after verified SMTP / Google / redirect config):
  cd backend
  python scripts/invite_legacy_users.py                     # dry run: counts only
  python scripts/invite_legacy_users.py --execute --limit 2 # first pilot
  python scripts/invite_legacy_users.py --execute            # remaining users

Environment (server/CLI only, NEVER the frontend or repository):
  SUPABASE_DB_URL         existing PostgreSQL connection string
  SUPABASE_AUTH_URL       e.g. https://<project>.supabase.co
  SUPABASE_SECRET_KEY     Supabase secret key; an admin/service-role key
  SUPABASE_EMAIL_READY=verified  explicit SMTP/redirects rollout gate

This script never copies password hashes or marks email_confirmed_at.
It sends real invitation emails, preserving original application users.
A verified Supabase identity is linked to the old application account only
after the student proves their old BountyCode password in /auth/link-account.
"""
import argparse
import asyncio
import os
import ssl
from urllib.parse import urlparse

import asyncpg
import httpx


def db_url(raw: str) -> str:
    return raw.replace("postgresql+asyncpg://", "postgresql://", 1)


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--execute", action="store_true", help="Send real Supabase invitations")
    parser.add_argument("--limit", type=int, default=32, help="Cap invitation batch size")
    args = parser.parse_args()
    if args.limit <= 0 or args.limit > 32:
        parser.error("Batch size must be between 1 and 32")
    raw_db = os.environ.get("SUPABASE_DB_URL", "")
    if not raw_db:
        parser.error("SUPABASE_DB_URL is required")
    conn = await asyncpg.connect(dsn=db_url(raw_db), ssl="require" if "supabase" in raw_db else None)
    try:
        rows = await conn.fetch(
            "SELECT email FROM public.users WHERE supabase_auth_user_id IS NULL "
            "ORDER BY created_at, id LIMIT $1", args.limit
        )
        all_count = await conn.fetchval("SELECT count(*) FROM public.users")
        linked = await conn.fetchval("SELECT count(*) FROM public.users WHERE supabase_auth_user_id IS NOT NULL")
    finally:
        await conn.close()
    print(f"Current application accounts: {all_count}; already linked: {linked}; in this invitation batch: {len(rows)}")
    if not args.execute:
        print("DRY RUN: no invitations sent and no user identities modified.")
        return
    if os.environ.get("SUPABASE_EMAIL_READY") != "verified":
        parser.error("Only run after SMTP and Auth redirect smoke tests: set SUPABASE_EMAIL_READY=verified")
    base = os.environ.get("SUPABASE_AUTH_URL", "").rstrip("/")
    secret = os.environ.get("SUPABASE_SECRET_KEY", "")
    if urlparse(base).scheme != "https" or not secret:
        parser.error("SUPABASE_AUTH_URL and a server-only SUPABASE_SECRET_KEY are required")
    redirects = os.environ.get("BOUNTYCODE_INVITE_REDIRECT", "https://bountycode.pages.dev/auth/callback")
    if urlparse(redirects).scheme != "https":
        parser.error("An HTTPS invite redirect is required")
    # Never print tokens or emails. Email delivery and student claims remain auditable in Supabase.
    created = skipped = failed = 0
    async with httpx.AsyncClient(timeout=20) as client:
        for row in rows:
            try:
                res = await client.post(
                    f"{base}/auth/v1/invite?redirect_to={redirects}",
                    headers={"apikey": secret, "Authorization": f"Bearer {secret}",
                             "Content-Type": "application/json"},
                    json={"email": row["email"]},
                )
                if res.status_code in (200, 201):
                    created += 1
                elif res.status_code in (409, 422) or "already" in res.text.lower():
                    skipped += 1
                else:
                    failed += 1
                    print(f"Invitation failed: HTTP {res.status_code} (address not logged)")
            except httpx.HTTPError:
                failed += 1
                print("Invitation delivery transport failure (address not logged)")
            await asyncio.sleep(0.4)
    print(f"Invitation requests: created={created}, already_exists={skipped}, failed={failed}")
    print("Invited users remain UNLINKED until verified email and previous password proof.")


if __name__ == "__main__":
    asyncio.run(main())
