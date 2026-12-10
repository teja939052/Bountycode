# BountyCode security baseline — 2026-12-10

**Status:** Evidence-based initial audit, not a certification or a penetration-test report.
**Scope:** Cloudflare Pages SPA/API proxy; Render FastAPI; Supabase Auth/PostgreSQL;
student-code execution; owner dashboard; learning data; payment integration.
**Change policy:** feature branch, no PR until requested, never expose secrets in
frontend, do not migrate/delete student database records during code hardening.

## Security objectives

1. No student-submitted code executes in the FastAPI process or with production
   database, signing, billing or API credentials.
2. No privilege is inferred from user-editable fields, subscription tiers,
   an email string alone or a UI-only role check.
3. Student A can never read, overwrite, grade or access student B's records.
4. Sessions are verifiable, revocable, short-lived, correctly scoped and
   resistant to cross-origin and browser-script attacks.
5. Payment truth and assessment truth are written only by trusted backend
   processes. Client-reported scores, rewards and paid-plan flags are untrusted.
6. Identity, billing, AI output, learning events and debugging logs are
   minimal, auditable and have defined data-retention/incident-response rules.
7. Every release has a rollback path and documented security test evidence.

## Threat boundaries and controls

| Boundary | Threat | Current controls / observations | Work required |
| --- | --- | --- | --- |
| Student code → FastAPI | Arbitrary Python execution, credential theft, persistent compromise | **Critical:** /compiler/trace and /visualizations/trace reached in-process exec(). This branch disables Python runtime tracing across both routes, engine and helper. | Build separately deployed microVM/gVisor worker with no network, no secrets, non-root, seccomp, memory/CPU/pid quotas, stdout size limits and per-user quota before re-enabling. |
| Browser → Supabase Auth | OAuth mix-up, callback interception, session theft | Google PKCE, fixed Supabase callback, issuer/audience verification, server-side owner gate. Google Auth routed to Supabase. Supabase refresh tokens currently stored in browser localStorage. | Move to same-origin BFF HttpOnly Secure cookies with CSRF defense and short session TTL; add MFA/passkey for administrators; test revocation. |
| Browser → FastAPI | Broken object-level authorization, IDOR, CSRF | User identity is resolved server-side; admin API checks require_admin. Pages /api proxy validates upstream HTTPS and Origin for state-changing cross-site requests. | Exhaustive cross-tenant authorization matrix, deny-by-default, 401/403 and cookie/Origin tests; verify all ID parameters and bulk APIs. |
| Backend → PostgreSQL | Overprivileged DB credentials, SQL injection, data loss | All 65 public tables have RLS enabled; Supabase linter reports 65 tables without policies, so direct Supabase client access is denied by default. Backend uses SQLAlchemy and a server-side database connection. | Least-privilege DB role, audit grants, per-table owner policies before using Data API, encrypted tested backups, PITR/recovery rehearsals. |
| Source repo → users | Credential hashes, personal-data exposure | Private GitHub repo contained a historical 72-record user export, including 49 password hashes. This branch deletes it from HEAD and adds ignore rules. | Move legitimate backups to encrypted access-controlled storage, rotate affected credentials as appropriate, plan audited Git history purge (deleting HEAD does NOT remove history), review repo access. |
| Browser → content | Cross-site scripting and token access | React escaping; limited page-level CSP added for frame/object/base/form restrictions; signed Supabase tokens may be JS-accessible. | Inventory inline scripts/third parties and phase in nonce/hash-based strict CSP and Trusted Types. |
| Code/dependencies → deploy | Compromised package/CI or secret leakage | Cloudflare + Render build code from Git branch, existing tests. Manual preview builds are available. | Run private secret scanning, dependency audit, CodeQL/Semgrep/Bandit, signed provenance/SBOM; lock CI privileges and review releases. |
| Student → paid features | Price tampering, webhook replay, elevated plans | Backend is authority for role. Payment/webhook review not yet complete. | Verify provider signatures against raw bodies, replay protection, idempotency, entitlement recomputation, cross-user billing tests. |
| Student → AI tutor | Prompt injection, answer-key leakage, unsafe tool actions | Tutor boundaries are specified; real implementation not fully audited. | Treat all retrieved text as data, not instructions; isolate tools, keep grading server-side, redact PII, adversarially test. |

## Validated findings — do not overclaim

- **Confirmed pre-fix critical execution path:** `backend/app/services/code_tracer.py`
  called Python `exec(compile(...))` in-process, with unrestricted builtins
  and process-global stdout/input mutation; `timeout` was not enforced.
  Both authenticated trace endpoints allowed submitted Python to reach it.
  No active exploit was performed. Branch code now blocks the path.
- **Current backend local sandbox fallback:** `code_executor.py` restricts
  `USE_LOCAL_SANDBOX` fallback to development/test. Other execution providers
  and language runners still require a complete security review.
- **Repository data exposure:** export was tracked in *private* repo and thus
  was not verified publicly accessible. It may remain in historic commits,
  existing clones, caches and backups. Removal from HEAD does not purge it.
- **Supabase data:** 65/65 public tables have RLS enabled. No policies is
  default-deny for direct Auth clients, not per-user isolation for the
  server's high-privilege DB connection. Supabase Auth leaked-password
  protection is disabled in current project settings.
- **Authentication migration:** 32 preexisting `public.users` records;
  Supabase Auth users were zero at last live count. Hybrid auth leaves
  legacy password sessions working; password recovery SMTP is not ready.
- **Verification limits:** code review and static checks are not the same
  as full pytest/Vitest, DAST, authenticated end-to-end, dependency scanning,
  adversarial testing, or independent penetration testing.

## Required release gates (ASVS 5.0 level 2 target)

### Gate 0 — emergency trace isolation
- [x] Remove in-process Python execution from tracer helper.
- [x] Compiler trace blocks Python before sync *and* queued execution.
- [x] Visualization trace blocks Python instead of falling through to AI.
- [x] Bound input size on visualization trace endpoint.
- [x] Add tests for failure responses and absence of execution.
- [ ] Run security unit tests in a test environment; verify live 503 after deployment.
- [ ] Isolated execution worker with robust platform-level sandboxing.

### Gate 1 — identity, owner and billing
- [ ] Confirm complete Supabase Google PKCE sign-in, callback and logout
  end-to-end with a real test account.
- [ ] MFA/WebAuthn/passkeys for privileged users; invalidate older sessions.
- [ ] Migrate and verify 32 historical accounts while preserving data.
- [ ] Replace localStorage bearer tokens with BFF/session cookie design
  guarded by CSRF protections and session revocation.
- [ ] Configure verified email SMTP/recovery and anti-automation protections.
- [ ] Security-test payment webhooks, signed entitlements and audit logging.

### Gate 2 — data, browser and infrastructure
- [ ] IDOR/BOLA matrix: each protected endpoint under anonymous, student A,
  student B and owner roles; assert cross-user 403/404.
- [ ] Require server-side rate limits with a shared persistent counter.
- [ ] Progressive strict CSP and XSS tests, including user-generated code and
  markdown rendered as data.
- [ ] Secrets scans, review backups and retention, Git history cleanup after
  verified secure export, rotate exposed credentials when required.
- [ ] Audit Supabase DB grants, RLS policies, view definer context, and
  server DB role privileges. Never grant client Data API access casually.
- [ ] Backups + restore drill; incident playbook; request/audit log redaction.

### Gate 3 — software supply chain and verification
- [ ] SAST (Semgrep/CodeQL/Bandit) and dependency audits (pip-audit/npm audit).
- [ ] CI tests on *explicit* user-approved triggers to conserve free-tier usage.
- [ ] Signed build provenance and SBOM (SLSA), dependency update procedure.
- [ ] OWASP ZAP baseline + API DAST in isolated staging with test identities.
- [ ] Independent security review/pentest before broad public onboarding.

## Sources and research that inform these controls

1. OWASP ASVS 5.0 — https://owasp.org/projects/asvs
2. OWASP Top 10:2025 — https://top10.owasp.org/
3. OWASP API Top 10 — https://owasp.org/projects/api-security-project
4. RFC 9700 OAuth 2.0 Security BCP — https://www.rfc-editor.org/rfc/rfc9700
5. RFC 10017 OAuth for Browser-Based Applications — https://www.rfc-editor.org/rfc/rfc10017
6. NIST SP 800-63B-4 authentication — https://csrc.nist.gov/pubs/sp/800/63/B/4/final
7. NIST SP 800-218 SSDF — https://csrc.nist.gov/pubs/sp/800/218/final
8. NIST AI RMF GenAI Profile — https://www.nist.gov/publications/artificial-intelligence-risk-management-framework-generative-artificial-intelligence
9. Fett, Küsters, Schmitz, *A Comprehensive Formal Security Analysis of OAuth 2.0* — https://arxiv.org/abs/1601.01229
10. Firecracker lightweight virtualization paper and microVM design — https://firecracker-microvm.github.io/
11. gVisor security model — https://gvisor.dev/docs/architecture_guide/security/
12. OWASP CSP guidance — https://cheatsheetseries.owasp.org/cheatsheets/Content_Security_Policy_Cheat_Sheet.html
13. SLSA supply chain specification — https://slsa.dev/spec/v1.2/
14. Supabase password security — https://supabase.com/docs/guides/auth/password-security

This document is a starting evidence-led baseline. It is not an assertion of
compliance with ASVS, NIST or SLSA, nor evidence the application is free of bugs.
