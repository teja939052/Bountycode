# Password recovery on the free stack

This branch keeps existing FastAPI users in Supabase PostgreSQL. Do not migrate or duplicate them in auth.users. Supabase's default Auth email service is restricted to team-member addresses and Render free services block outbound SMTP on 25/465/587.

## Owner recovery (no SMTP)
1. Deploy this branch only after the security and full integration suites pass.
2. Keep ADMIN_USER_ID and ADMIN_EMAILS pinned in Render. Google OAuth configuration must match the same-origin callback.
3. Visit /forgot-password and choose Recover owner account with Google. Select the exact registered Gmail account.
4. Set a new password on /reset-password?mode=owner. The server validates a short-lived HttpOnly cookie, pinned account and same-origin request. It verifies email, clears reset credentials and revokes prior sessions only upon successful password replacement.
5. Sign in normally and visit /admin. Enable Google MFA. No default administrator password or secret in Git.

## Student reset by email
Configure RESEND_API_KEY (restricted sending key) and RECOVERY_EMAIL_FROM (verified sender address) privately in Render. Use a verified sending domain and disable click/open tracking on recovery mail. Alternatively configure an SMTP provider on a permitted port. No new database tables required. Delivery is not enabled until a provider is configured. The public endpoint returns generic account-independent messages and refuses globally unconfigured mail delivery. Tokens are hashed, expire after 15 minutes, and are consumed once with row locking. Cooldown is stored in PostgreSQL. Reset link secrets use a URL fragment and are scrubbed before telemetry.

## Verify
Run pytest tests/test_password_recovery.py tests/test_launch_oauth.py tests/test_security_boundaries.py and all existing auth/browser integration tests in a disposable environment. Test real provider delivery and OAuth callback with a test account before public release. Add distributed rate limits and provider quotas before high-volume use. No production database changes or deploys were made by this branch.
