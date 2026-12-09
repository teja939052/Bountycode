# BountyCode — owner dashboard and login routing

## Why an owner could land on the student dashboard

Previously, the legacy `POST /api/v1/auth/login` returned `id/email/name/plan`
without the server-computed `is_admin` and `role`. The React route guard
therefore saw `undefined` and redirected the owner to `/dashboard`, while
normal login itself also defaulted to `/dashboard`. The site navigation had
no working owner link.

## Current behavior

- `/admin` is a separate route protected by `AdminGuard`; it does not go
  through student onboarding.
- `POST /api/v1/auth/login`, `GET /api/v1/auth/me` and Supabase profile
  bootstrap return server-authoritative `is_admin` and `role`.
- Direct owner sign-in goes to `/admin` unless the user explicitly requested
  a different safe route. Returning to `/admin` after authentication is
  preserved for both methods. Legacy Google callback returns owners to
  `/admin`; Supabase Google PKCE callback and legacy account claim use the
  same owner-aware destination.
- Only accounts with `is_admin === true` AND `role === "admin"` see the
  owner console and its desktop/mobile menu link. A premium subscription
  never gives administrator privileges.
- An authenticated but unauthorized account sees **Owner access required**
  with **Recheck access**; no silent redirect to the student dashboard.
- Backend `require_admin` independently rejects unauthorized API requests.

## Server-only owner configuration — Render

Two supported server-owned ways to identify a founder account:

1. `ADMIN_USER_ID` — exact UUID of the owner's existing `public.users.id`.
   Invalid UUID strings are rejected; no substring or name matching.
2. `ADMIN_EMAILS` — comma-separated, exact, case-insensitive email allowlist.

Neither field belongs in `VITE_` browser variables. Never assign the owner
role from subscription tier or browser-editable profile metadata. The backend
recomputes admin flags even for legacy users obtained from the auth cache.

### Diagnosing a remaining denial

Sign in with the intended owner account, navigate to `/admin`, and use
**Recheck access**. If access is still denied, check the logged-in identity by
opening the authenticated `/api/v1/auth/me` response. In the Render service
settings, confirm that `ADMIN_USER_ID` equals that user's exact UUID, or
that `ADMIN_EMAILS` contains its exact account email. Do not disclose
passwords or private owner identifiers in public logs. Rebuild/redeploy backend
after changing configuration. Signing in again then obtains fresh owner role
information.

## Rollout and safety

`AUTH_PROVIDER` remains `legacy` on Render and
`VITE_AUTH_PROVIDER` remains unset on Cloudflare until real Supabase Auth
users, recovery delivery, account linking and end-to-end tests are ready.
Existing `public.users` IDs and student progress are not modified by the
owner-routing fix.

## Google sign-in: Supabase Auth only

The Google button no longer calls FastAPI `/api/v1/auth/google` or its
callback. The frontend starts Supabase PKCE OAuth, Google redirects to the
fixed Supabase `/auth/v1/callback`, then Supabase returns to the SPA
`/auth/callback`. FastAPI only verifies Supabase-issued JWTs, enforces
permissions and maps the existing app user identity.

During the migration, Render `AUTH_PROVIDER=hybrid` accepts both validated
Supabase Google JWTs and existing legacy password sessions. Google-verified
founder identity is linked only to the exact server-pinned `ADMIN_USER_ID`
account; arbitrary student progress is never auto-claimed by email.
