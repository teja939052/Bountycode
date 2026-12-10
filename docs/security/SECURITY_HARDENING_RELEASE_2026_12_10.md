# BountyCode security hardening — second production batch

Date: 2026-12-10
Branch: `security/authz-payment-hardening-2026-12-10`
Status: **IMPLEMENTED / AWAITING SECURITY TEST EXECUTION AND RELEASE VERIFICATION**
This report is an evidence-led patch log, not ASVS certification.

## Actual fixes in this branch

- **Payment and entitlements:** The legacy `POST /api/v1/invoices/generate`
  no longer fabricates invoices using client-supplied amounts/transaction IDs.
  `POST /api/v1/invoices/plan/upgrade` denies upgrades without verified
  payment, matching the already-denied billing route. Legacy coupon redemption
  and trial service methods fail closed until signed, idempotent webhooks
  and trusted entitlement calculation are built. Existing paid accounts are
  not modified by these changes.
- **Student data isolation:** DSA fingerprint `/{user_id}` rejects any UUID
  not identical to the authenticated user ID before querying PostgreSQL.
  `UserLearningProgressRepository.update` requires **both** authenticated
  `user_id` and `module_id` in the SQL WHERE clause. User ID/module ID/row
  ID cannot be changed through the update dictionary. The learning-module
  GET no longer writes progress. Step completion never grants unverified XP
  or badges; instructional progress remains separately recordable.
- **Cohort membership:** Enterprise cohort creation accepts no unverified
  self-declared student IDs (503); progress access is unavailable until
  verified membership and consent (503); cohort lists are admin-only and
  restricted by `Cohort.admin_id`.
- **Supabase sessions:** Symmetric-JWT positive cache entries are rechecked
  against each token's `exp` and optional `nbf`; an expired token is
  rejected even before the cache's nominal TTL. Cache TTL is capped by
  token lifetime.
- **Administrator MFA:** TOTP enrollment/challenge/verify UI in
  `/security/mfa` uses Supabase GoTrue. Setting
  `ADMIN_REQUIRE_MFA=true` makes all `require_admin` APIs verify a
  Supabase JWT with `aal2` AND an active matching session in `auth.sessions`.
  This flag is **OFF by default** because the owner has not yet enrolled a
  factor. Activate only once a real owner account is enrolled, MFA tested
  from a separate browser, and recovery procedures are documented.
- **CSRF/logging/caching:** Pages API proxy rejects cross-origin writes and
  cookie-backed writes lacking an Origin, with exceptions for bearer-only
  requests and signed webhooks (actual webhook signatures still require
  independent backend verification). Auth and admin HTML routes set
  `Cache-Control: no-store`. Both active and optional logging middleware
  omit user-controlled URL segments, tokens, and exception text.
- **Regression code:** Python tests for permission boundaries, expired JWT
  cache and MFA server-side checks; Vitest tests for GoTrue MFA operations
  and Cloudflare proxy CSRF handling.

## Required local checks

From repo root:

```bash
cd backend
python -m pytest -q tests/test_security_billing_and_cohorts.py \
  tests/test_tenant_isolation_hardening.py \
  tests/test_security_admin_mfa.py \
  tests/test_supabase_auth_bridge.py \
  tests/test_inprocess_trace_security.py
cd ../frontend
npm ci
npm run build
npx vitest run src/services/auth/supabaseClient.test.ts src/tests/pagesProxy.test.js
npx tsc --noEmit
```

Use staging/test accounts, **not real student accounts**, for any signed
privileged API test. Check /admin anonymously returns 401 and one student's
fingerprint cannot be read from a different signed-in student.

## Still blocked, not falsely marked done

1. **Historical repo PII:** removing the user export from HEAD did NOT remove
   Git history/clones. Coordinated secure backup, incident review, rotation
   decision, and history purge need repo collaborator coordination.
2. **Supabase migration and password resets:** only one Supabase Auth identity
   was linked when last checked; 31 historical accounts still need consentful
   transition. Resend custom domain/verified SMTP is not yet configured.
3. **Mandatory MFA:** owner has no verified TOTP factor currently, and flipping
   the flag immediately would lock out the owner. Enrollment & recovery first.
4. **Leaked password checks:** Supabase advisor flags them disabled. Project
   is on the Free tier; check plan feature availability with Supabase.
5. **Refresh-token storage:** browser `localStorage` still contains refresh
   tokens. A same-origin BFF HttpOnly/Secure-cookie migration, including
   rotation and CSRF design, is future architecture work.
6. **Isolated execution:** in-process Python traces are disabled, but a truly
   isolated compiler worker (microVM/gVisor), size/time limits and no secrets
   has not been deployed.
7. **Full API authorization:** targeted IDOR fixes are not a complete
   endpoint-by-endpoint two-account authorization matrix.
8. **Billing:** unverified payment flows remain closed by design. Enable
   checkout only with webhook signature/replay/idempotency checks and tests.
9. **Rate limiting, backups, supply chain:** shared limit store/WAF config,
   restore drill, SBOM, external DAST/pentest and credential lifecycle work
   remain; never claim these are implemented from a static audit alone.

## Rollout

1. Verify preview Cloudflare build and security test suite, document evidence.
2. Backup current `main` before a fast-forward merge (no PR, as requested).
3. Confirm Render deployed backend revision and Cloudflare production revision
   match Git `main`; smoke-test login, dashboard, auth endpoints.
4. Confirm 32 preexisting app users and 17 learning attempts are intact.
5. **Do not** toggle `AUTH_PROVIDER=supabase` or `ADMIN_REQUIRE_MFA=true`
   as part of this rollout. They need their own lockout-safe release gates.
6. Roll back via backup branch on any regression; avoid forced ref movement
   unless explicitly agreed and impact on collaborators is addressed.

References: OWASP ASVS 5.0, OWASP API Top 10 (BOLA/BFLA), NIST SP 800-63B-4,
RFC 9700 (OAuth), Supabase TOTP MFA and password security docs.
