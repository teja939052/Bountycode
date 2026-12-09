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

## Google sign-in on the CURRENT legacy production mode

The existing React Google button points to `/api/v1/auth/google`, which is
handled by FastAPI on Render via the Cloudflare Pages `/api/*` proxy. This
route sends Google the **exact** redirect URI:
`https://bountycode.pages.dev/api/v1/auth/google/callback`.

Google Cloud Console > the **Web application** OAuth client configured via
Render's `GOOGLE_CLIENT_ID` > Authorized redirect URIs must include this
exact URL. The distinct Supabase callback
`https://sybbglsolcaczclwtrao.supabase.co/auth/v1/callback` remains
necessary for the FUTURE Supabase Auth cutover, not for the active legacy flow.
Do not substitute either callback for the other; add both if using one OAuth
client for both systems.

The legacy callback normally refuses to auto-link existing email/password
accounts by email. To recover the explicitly configured founder only, it may
link a previously unlinked account **only** when the account ID equals the
server-configured, valid `ADMIN_USER_ID`, the account's normalized email
exactly matches a **Google-verified Gmail inbox**, and that account does not
already have a Google provider identity. The Google OAuth state + PKCE flow
must complete as usual. It never makes other students admins and never
creates a duplicate founder account. The old password hash and learning
history remain intact. On successful proof, the owner account's email is
marked verified and its Google subject is linked. This limited recovery
route must be retired/re-reviewed when `AUTH_PROVIDER=supabase` is activated.
