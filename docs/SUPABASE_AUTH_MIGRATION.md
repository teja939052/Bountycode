# BountyCode — Supabase Auth cutover runbook

Status: **Google OAuth cutover staged; full email/password cutover pending**

Repo: `teja939052/Bountycode`, branch `feature/supabase-google-production-cutover-2026-12-09`
Project: `sybbglsolcaczclwtrao`
Current production remains FastAPI-authenticated (`AUTH_PROVIDER=legacy`).
Do not merge or flip flags until the tests and provider configuration pass.

## 2026-12-09 — Google OAuth switched to Supabase, password migration staged

Google sign-in is now **Supabase Auth only**. FastAPI no longer provides
`GET /api/v1/auth/google`, the Google callback, the Google OAuth client
secret exchange, or any other Google-provider login endpoint.

Production is staged in **hybrid** mode to preserve the 32 existing students:

- Cloudflare/Vite: `VITE_AUTH_PROVIDER=legacy` keeps the existing email/password
  form functioning, while `VITE_GOOGLE_AUTH_PROVIDER=supabase` (plus the
  configured `VITE_SUPABASE_URL`, `VITE_SUPABASE_PUBLISHABLE_KEY`, and
  `VITE_GOOGLE_AUTH_ENABLED=true`) sends every Google sign-in directly to
  `https://sybbglsolcaczclwtrao.supabase.co/auth/v1/authorize`.
- Google Cloud authorized redirect URI is the immutable Supabase callback
  `https://sybbglsolcaczclwtrao.supabase.co/auth/v1/callback`.
- Supabase returns to the SPA at `https://bountycode.pages.dev/auth/callback`.
  React exchanges the authorization code using PKCE, stores the session,
  and calls `POST /api/v1/auth/supabase/session` through the Pages API proxy.
- Render backend: `AUTH_PROVIDER=hybrid` and server-only
  `SUPABASE_AUTH_URL`/`SUPABASE_PUBLISHABLE_KEY` permit both *verified*
  Supabase JWTs and existing legacy password JWTs. FastAPI's app endpoints,
  assessment grading, and admin authorization remain server-side.
- Supabase sessions are restored/refreshed in React for Google users. Logout
  clears the Supabase session; legacy login and logout remain available to
  existing students during migration.
- The founder account can be linked to its existing PostgreSQL record only
  after a verified Google Gmail identity matches its exact email AND immutable
  server-configured `ADMIN_USER_ID`. Other existing students must match
  their prior Google provider subject or prove their old password through
  `/auth/link-account`. No automatic email-only account takeover.
- Supabase email/password accounts and migration invitations are **not** turned
  on for all students yet; Resend custom SMTP and legacy account invitations
  remain pending. Neither legacy accounts nor progress are deleted.
- When all accounts and SMTP are verified, use `VITE_AUTH_PROVIDER=supabase`
  and `AUTH_PROVIDER=supabase` to retire legacy password authentication.
  Do not flip those two flags until all students are migrated and recovery
  emails work.

FastAPI does **not** hold the Google OAuth client secret or exchange a Google
authorization code. Its only Auth responsibility for Google users is
independently verifying Supabase-issued JWTs and enforcing BountyCode
authorization permissions.

## Architecture

- Cloudflare Pages hosts the Vite SPA.
- Browser calls **Supabase Auth directly** for Google PKCE, email registration,
  password sign-in, verification, recovery, refresh and logout. There is no
  Render redirect for Google authentication.
- FastAPI remains the PostgreSQL-backed application API. In Supabase mode,
  app API requests require a validated Supabase bearer JWT. The app persists
  its existing `public.users.id` UUID as the identifier for student progress,
  plans and payments; `users.supabase_auth_user_id` is an identity link.
- In HS256 projects, backend validates tokens via the Supabase Auth /user API
  (a bounded cache avoids calling it for every app request); for asymmetric
  tokens, validates JWKS, algorithm, issuer and audience.
- Only explicitly allowlisted owner email(s), in Render `ADMIN_EMAILS`, can
  access `/admin`; the backend independently enforces `require_admin`.

## Google OAuth redirect URI — verified 2026-12-09

Supabase displays a **fixed Google OAuth callback** for this project:
`https://sybbglsolcaczclwtrao.supabase.co/auth/v1/callback`.
**Do not change it** and do not put the Cloudflare Pages URL in Google Cloud
**Authorized redirect URIs** instead.

Two callbacks have distinct jobs:

1. Google Cloud Console > APIs & Services > Credentials > the OAuth 2.0
   **Web application** client used by Supabase > **Authorized redirect URIs**:
   `https://sybbglsolcaczclwtrao.supabase.co/auth/v1/callback`
   (exact path, no trailing slash). Save.
2. Supabase Dashboard > Authentication > URL Configuration > **Site URL**:
   `https://bountycode.pages.dev`; **Redirect URLs**:
   `https://bountycode.pages.dev/auth/callback` and the
   `?next=reset-password` variant.
3. BountyCode's `beginGoogleLogin` requests `/auth/v1/authorize` with a
   PKCE challenge and `redirect_to=https://bountycode.pages.dev/auth/callback`.
   Supabase handles the intermediate callback from Google, then sends users
   to that SPA route to exchange the session. This is intentional.

**Live smoke test:** Once Google was enabled in Supabase, starting OAuth via
`/auth/v1/authorize` reached Google's authentication endpoint but landed on
`redirect_uri_mismatch`: Google's Web OAuth client did not allow the fixed
Supabase callback. This is a **Google Cloud Credentials setting**, not a
frontend `redirect_to` bug. Update and save the correct OAuth 2.0 Web
client's Authorized redirect URI, then retest from the deployed SPA.

A regression test in `frontend/src/services/auth/supabaseClient.test.ts`
verifies the SPA redirect parameter is distinct from the fixed Google callback.

## Supabase one-time configuration

1. Supabase Auth > URL Configuration:
   - Site URL: `https://bountycode.pages.dev` (replace with owned domain).
   - Allowed redirects: `https://bountycode.pages.dev/auth/callback`
     and `https://bountycode.pages.dev/auth/callback?next=reset-password`.
     Include the corresponding preview URLs for testing, not unrestricted
     redirect wildcards.
2. Supabase Auth > Providers > Google:
   - Enable Google and provide your Google OAuth client ID/secret.
   - In Google Cloud OAuth authorized redirect URIs add
     `https://sybbglsolcaczclwtrao.supabase.co/auth/v1/callback`.
     **Do not use the Render callback** after cutover.
   - Configure consent-screen branding, publication status and test users
     as required by Google. Existing Render Google configuration does not
     automatically enable the Supabase Google provider.
3. Supabase Auth > Email: enable email sign-in, confirmation and email
   verification. Use a real custom SMTP provider for sending outside
   authorized project-team addresses.
4. Resend:
   - Verify a domain/subdomain you control; `pages.dev` alone does not
     confer permission to send email as `@bountycode.pages.dev`.
   - Configure SPF, DKIM and ideally DMARC using Resend's DNS instructions.
   - Use Supabase Auth > SMTP settings with Resend's documented SMTP host
     `smtp.resend.com`, user `resend`, TLS port `465` or `587`,
     a scoped credential, and a verified `From` address.
   - Do not put SMTP credentials or Resend API keys in frontend variables,
     GitHub commits or conversations. Keep email confirmation and
     password-recovery redirect templates pointed at `/auth/callback`.
   - Send real tests to at least two distinct email providers before launch.

## Frontend environment variables — Cloudflare Pages

Set these on the **preview environment first**:

```dotenv
VITE_AUTH_PROVIDER=supabase
VITE_SUPABASE_URL=https://sybbglsolcaczclwtrao.supabase.co
VITE_SUPABASE_PUBLISHABLE_KEY=<Supabase publishable key>
VITE_GOOGLE_AUTH_ENABLED=true
VITE_API_URL=<current Render API base URL, or configured app /api proxy>
```

The publishable key may be bundled in the browser. Never use Supabase
`service_role` or secret keys in the frontend.

## Backend environment variables — Render

Set these only **after the corresponding backend changes are deployed**:

```dotenv
AUTH_PROVIDER=supabase
SUPABASE_AUTH_URL=https://sybbglsolcaczclwtrao.supabase.co
SUPABASE_PUBLISHABLE_KEY=<same publishable key>
ADMIN_EMAILS=<verified owner email(s), comma-separated>
```

Render's current free service is `bountycode-api`, deploying `main`.
The Auth migration must land backend-first with `AUTH_PROVIDER=legacy`
(still old auth), followed by provider setup, SPA flags and finally
backend `AUTH_PROVIDER=supabase` during a coordinated cutover. Otherwise
new Supabase client sessions cannot access FastAPI.

## Existing 32 users — preserve progress

There were **32 `public.users` rows and zero `auth.users` rows** at
baseline. The migration added only `supabase_auth_user_id`, a nullable
unique index; it does not overwrite `id`, password hashes, plans, progress,
or user rows.

Existing students must create/verify a Supabase account using the same
email. Then BountyCode asks for their **previous BountyCode password**
once at `/auth/link-account`; this proves ownership before mapping a
new Supabase identity to the existing app ID. Google legacy accounts can
auto-link **only if the Google provider subject matches the old Google ID**.
Email equality alone never transfers progress. Users unable to prove the
old password need a support-led identity verification process; standard
Supabase recovery alone is NOT proof of ownership of the legacy account.
Do not bulk merge users by matching email.

## Admin console

- `/admin` is separate from student onboarding.
- Authenticated owner only; owner allowlist is in `ADMIN_EMAILS`.
- Dashboard backend paths are now `/api/v1/analytics/admin/realtime`,
  `visitors`, `pages`, `features`, `hourly`, `geo`,
  `retention`, `users`, `summary`.
- Metrics read actual `public.users` and the live
  `public.analytics_events` schema (`event`, `path`, `timestamp`),
  not the stale ORM mapping. Visitor and feature graphs will be empty
  until real page-view events accumulate. Financial revenue values are
  not fabricated; payments must be reconciled before exposing MRR.
- `/api/v1/admin/dashboard/overview`, owner-only search and plan
  counts were corrected for the PostgreSQL User model.

## Acceptance tests — MUST pass before cutover

```bash
# From repository checkout (not executed in this session)
cd frontend
npm ci
npm run check:ts
npm test
npm run build
cd ../backend
python -m pytest tests/test_supabase_auth_bridge.py -q
python -m pytest tests/test_launch_oauth.py -q
```

Additionally perform authenticated browser tests on a preview:
1. Google login from `/login` (Render must not appear before Google).
2. Email signup -> confirmation link -> app profile -> onboarding.
3. Wrong password, disabled provider, invalid or expired token.
4. Forgot password -> email delivery -> `/auth/callback` ->
   `/reset-password` -> new password -> fresh login.
5. Refresh near expiry; reload; cross-tab logout.
6. Existing legacy account -> verified Supabase identity -> prove old
   password -> unchanged `public.users.id` and existing progress.
7. Attempt to claim another student's email with a wrong old password.
8. Admin login opens `/admin` without onboarding, with real metrics.
9. Non-admin logged-in student and unauthenticated caller are denied
   on **every** admin backend endpoint, not just in React.
10. Protected dashboard, assessment, payment and WebSocket paths.
11. Network errors, Render cold start, Google cancelled/denied.
12. Confirm `public.users` count and identity-link count before/after.
13. Confirm neither API keys nor OAuth secrets appear in frontend output.

## Rollback

Set both `VITE_AUTH_PROVIDER=legacy` and backend
`AUTH_PROVIDER=legacy`, rebuild the SPA and redeploy; legacy JWT
authentication and password hashes are deliberately retained.
Restore previous redirects only if necessary. The additive identity
column and index can remain without affecting old auth.

### Remaining blockers

- Google OAuth settings in the connected Supabase Auth project.
- Resend domain verification and private SMTP credentials.
- Preview/build integration tests, owner role login, and E2E browser tests.
- A coordinated non-breaking deployment window.
- Do **not** claim that production auth is migrated yet.

## 2026-12-09 account migration audit / Resend readiness

Connected Resend account currently reports **0 domains** and **0 API keys**.
Connected Supabase project currently reports **32 public.users accounts**,
**0 auth.users accounts**, **0 identity links**. Password-format breakdown:
24 bcrypt hashes, 8 other credential formats; 2 prior Google IDs, 2 marked
legacy-email-verified. These are counts only; no addresses or password hashes
were exported to this document.

### Important: no blind account imports

Do not run a direct INSERT into Supabase-owned `auth.users` tables or copy
`public.users.password_hash` into a public or browser-accessible path. The
documented operational path is Auth Admin invitations, which create an
unconfirmed Supabase identity and send a controlled invitation; the student
proves email ownership, sets a Supabase password, and then proves the *old*
BountyCode password before the application progress is linked. Old Google
subject matches may be linked by the identity bridge. Users without a valid
legacy password require a separate reviewed ownership-recovery procedure.

### Controlled batch runner

```bash
# server-side, after SMTP has been verified in the Supabase dashboard:
cd backend
python scripts/invite_legacy_users.py                 # read-only dry run
# set SUPABASE_SECRET_KEY privately, plus SUPABASE_AUTH_URL,
# SUPABASE_DB_URL, SUPABASE_EMAIL_READY=verified
python scripts/invite_legacy_users.py --execute --limit 2
# verify inboxes, reset, sign-in, account linking and metrics first
python scripts/invite_legacy_users.py --execute
```

The runner deliberately **does not run** without `SUPABASE_EMAIL_READY=verified`;
this guard must only be set after the verified Resend sending domain,
Supabase custom SMTP credentials, allowed redirect URL and real deliverability
tests are complete. Re-running the runner recognizes already invited emails;
do not bypass email verification just to hit a numerical migration target.

Password recovery emails, signup verification and invitation emails should be
delivered by **Supabase Auth configured to use Resend SMTP**. Do not send
password-reset tokens using raw Resend marketing/broadcast API; Supabase must
issue, verify and expire its own recovery links.
