# BountyOps V1 — guarded release controller

This is a **candidate** operational extension. A commit on this branch is not a
passing gate, release approval, or proof of provider recovery.

## Safety model

- Local 15-stage evidence is inspected before shipping and re-inspected before
  production. Source and artifact hashes are separate.
- The verified local checkout has no active dotenv files. A separate detached
  worktree is used for the production frontend build, with the committed public
  production configuration and the operator's public Google OAuth client ID.
- Pin npm 11.21.3 and Wrangler 4.173.1 (the previously exercised versions).
- Exact same static package and Pages Functions sources are used for staging and
  production. Cloudflare compiles Functions on each upload; compiled bundle
  identity is not independently attested.
- Confirm staging, then production explicitly. Require main to be an ancestor
  of the candidate, use only a normal fast-forward push, and deploy Render by
  exact commit. Never disable or enable deployment settings from this script.
- Check provider targets, auto-deploy settings, live deployment identities,
  staging identity, artifact hashes and remote main before production changes.
  Automatic production deployments must remain disabled. Preview auto-builds
  must be disabled or restricted to exactly the existing
  `release/bountyforge-integration` branch (no wildcard or extra branch).
  The controller does not push that branch or modify provider configuration.
- Verify anonymous health, frontend routes and authentication rejection.
- Record each mutation intent and resulting identifiers in private evidence.
- Never automatically repeat a provider write after a timeout or ambiguous
  response. A stopped release requires review.
- Explicit recovery uses the recorded previous aligned frontend/backend pair,
  verifies targets and current ownership, restores Pages then Render, and
  checks health again. No recovery if a new external deployment is detected.
- No DB migrations, automatic DB restore, credential changes, student writes,
  force pushes or automatic rollback without approval.

This local lock is not a distributed lock. Provider administrators can bypass
the procedure, and external deployments can race API calls. The script is not
a replacement for branch protections, least-privilege credentials, or a
separately authorized migration/backup plan.

## Local validation

From the root of a checkout of this feature branch, with the existing
BountyCode Python 3.12 virtual environment:

```bash
python -m py_compile engineering/bountyops_ship.py engineering/test_bountyops_ship.py
python -m unittest discover -s engineering -p test_bountyops_ship.py -v
```

The tests use fake provider adapters and HTTP mock transport, not live
production. Run the full existing pipeline on the new commit before promoting
the controller to main. Keep the existing integration checkout and evidence
untouched; use another worktree and the documented local test environment.

## Read-only production audit

```bash
python engineering/bountyops_ship.py audit
```

A successful audit proves the anonymous health checks passed, not that a new
release is authorized. The journal records whether production versions align.
If the backend and frontend commit IDs differ, the audit reports a release
blocker and shipping refuses to proceed. Reconcile the live pair under a fresh
verified release plan before attempting a controller-managed release.

Credentials are entered through hidden terminal prompts. Use authorized Render
credentials and a scoped Cloudflare account token with Pages read/write access
for shipping/recovery (read access is sufficient for audit). Never paste tokens
in chat, source, shell history, or the journal. Wrangler receives the Cloudflare
token only through its subprocess environment. No API keys are written by this
controller.

## Future release

After local verification has passed, from the verified checkout:

```bash
python engineering/bountyops_ship.py ship --run /absolute/path/to/fresh/pipeline
```

The command refuses a candidate already deployed, a stale or blocked gate,
unexpected worktree differences, a non-fast-forward promotion, or changes to
CI workflow files requiring manual audit. Fetch current main before invoking.
It builds a private production package, deploys staging only after STAGE
approval, and promotes/deploys production only after RELEASE approval.
Staging uses the live Render API; the smoke tests are anonymous. Use a separate
isolated environment for destructive or write-heavy tests.

## Recovery

If a new release fails after a confirmed mutation, first review its
operations.json and provider dashboards. Only use the controller when the
live pair is accounted for and no incompatible database changes have occurred:

```bash
python engineering/bountyops_ship.py recover --journal /absolute/path/to/operations.json
```

The required NO MIGRATIONS ROLLBACK phrase is an operator attestation, not
database proof. Recovery does not revert Git main, database contents,
environment variables or third-party side effects. Ambiguous writes and
interrupted recovery require manual reconciliation. Previous provider
deployments must still be eligible for rollback. Do not perform a production
rollback merely to exercise the code; validate on isolated disposable
services first.

## Evidence and limitations

Each invocation prints the private evidence path under ~/.bountyops.
Successful release smoke does not certify Google login, student/admin
authorization, lesson progress, published content or capacity. Record actual
authenticated journey evidence separately. The initial integrated live release
is not retroactively attested by this controller.

Provider references:
- https://api-docs.render.com/reference/create-deploy
- https://api-docs.render.com/reference/rollback-deploy
- https://developers.cloudflare.com/api/pages/deployments/methods/rollback/
- https://developers.cloudflare.com/workers/wrangler/commands/pages/

Continuous execution while the laptop is off, comprehensive repair coverage,
database migration automation, production rollback rehearsal and scale testing
are not established by this implementation.
