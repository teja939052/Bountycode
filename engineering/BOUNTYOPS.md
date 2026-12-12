# BountyOps — baseline kernel (phase 1)

Run from the repository root in Ubuntu with the existing Python 3.12 virtual environment activated.

```bash
python -m unittest discover -s engineering -p test_bountyops.py
python engineering/bountyops.py doctor
python engineering/bountyops.py verify
python engineering/bountyops.py report
python engineering/bountyops.py diagnose
```

`verify --audit` additionally queries the npm registry for advisories. The runner records raw logs and JSON evidence in `~/.bountyops/runs/`. Reports include the starting commit and dirty-tree status. Failed, blocked, timed-out or interrupted steps do not count as successful verification. The frontend suite is bounded to two workers and a five-minute timeout (override with `--frontend-timeout`). The baseline covers selected backend tests, two existing PostgreSQL journey tests, frontend typechecking and frontend tests; it is not comprehensive release verification.

The backend stages require Python 3.12 and explicit local PostgreSQL/Redis URLs. The PostgreSQL database must be `bountycode_test` on port 5432, Redis must be local on port 6379 database 0. Root or backend `.env` files block backend test execution. Keep production credentials out of the test workspace. The subprocess environment is restricted, but this is not a security sandbox. Logs are private by default; inspect for secrets before sharing.

This kernel does not edit application code, install packages, repair failures, commit, push, deploy, or authorize releases. Diagnosis is rule-based triage, not proven root-cause analysis. Do not treat a passing baseline as production readiness.

## Phase 2 — diagnostic intelligence

`diagnose` now reads the latest existing run's logs and writes a separate `diagnosis.json` alongside the original report. It distinguishes observed assertion failures, zero-test suites, worker crashes, incomplete runs, npm advisory counts and invalid audit responses. It inspects current source imports for candidate Node/Vitest runner mismatches and prints targeted reproduction commands. Current checkout source is not historical evidence. Static import matching is heuristic, and a worker exit does not prove an OOM. No tests are removed or skipped; verification remains unchanged. Suggested dependency fixes are unverified and major upgrades require review. No application code, dependency versions or release state is changed.

Run all kernel tests with `python -m unittest discover -s engineering -p 'test_bountyops*.py'`.

## Phase 3 — controlled runner correction

`repair` previews a deterministic runner plan; `repair --verify` executes the corrected frontend-only baseline. `verify` also uses the corrected routing. This changes the BountyOps execution policy, not application files or assertions. Native JavaScript tests under the existing Vitest `src` include pattern run individually with Node's native runner, and the existing `scripts/pages-proxy.test.mjs` is included if present. Those exact native paths are excluded from the Vitest invocation only because they have a separate required check. Unknown imports stay in Vitest; mixed runners, unsupported native extensions and symlinked test paths block verification. Inventory is static and specific to the current repository layout; review the plan when the Vitest config changes. Vitest uses one forked worker as a resource/isolation mitigation, not a proven crash fix. Node suites have individual timeouts and TAP evidence checks. Vitest success also requires a completed passing file count matching the inventory. Audit success requires valid clean JSON. `repair --verify --audit` optionally refreshes npm audit evidence. Reports record the scope and inventory. This is not an automatic application repair engine, full CI parity or release authorization. Existing assertion failures and dependency upgrades still require review. No source files are changed by running the repair command.

### Phase 4: isolated failure reproduction

`bountyops isolate` runs suites identified in the latest verification's failure evidence, one process per suite. `bountyops isolate --all` additionally runs every currently inventoried frontend suite (known failures first). `--timeout 60` bounds each suite, not the entire run. No tests or dependencies are edited. Vitest uses its JSON reporter with one forked worker; Node uses TAP. Reports live in a new private `isolation-*` directory inside the original run, without replacing `report.json`. Inspect `isolation.json` and the individual logs. A passing isolated suite does not prove that the combined worker crash is fixed. Reports reflect the current checkout, including uncommitted changes, and are not release evidence. Test output can contain sensitive data; review before sharing.

### Phase 5: review and targeted retries

`bountyops review isolation-<id>` prints recorded failed assertion details for an isolation report under the latest verification run. Review output locally before sharing; it can contain sensitive test diagnostics.

`bountyops isolate --retry isolation-<id>` re-executes only recorded unsuccessful suites, checks the original commit and current runner inventory, and preserves the original report. A retry is not a full verification: dirty files may have changed, unattempted suites are not covered, and previously passing suites may regress. Run `bountyops isolate --all` again before considering frontend verification complete. Neither command changes application code or deploys.

### Phase 6: dependency intelligence (review only)

`bountyops dependencies` refreshes full and production npm advisories from the public npm registry. `bountyops dependencies --candidate` also attempts a non-forced, lockfile-only `npm audit fix` in a temporary directory with lifecycle scripts disabled, then independently audits the resulting lockfile. Only a candidate with improved package-level advisory evidence and no new or worsened package-level findings is exported to the private evidence directory. The source manifest must remain identical. Non-public registry URLs, workspaces, local/linked dependencies and custom frontend npm configuration block this path. This policy is intentionally conservative and does not establish exploitability, compatibility or complete advisory coverage. npm can access the network and sends dependency information to the registry. The temporary workspace and restricted environment are not an OS security sandbox. The checkout and installed packages are not modified. `CANDIDATE_REVIEW` is not a pass: inspect changes, verify installation, typecheck, build and all tests before accepting a candidate. Major upgrades, backend dependencies and unresolved advisories need separate review. Evidence lives under `~/.bountyops/dependencies/` and does not replace prior verification reports.

Dependency runner hotfix: use two distinct empty npm configuration files. npm rejects loading `/dev/null` as both user and global config. Capture npm JSON stdout and stderr in separate logs, preserve strict validation, and report the last step, exit code and log locations on failure. The npm version smoke test is offline; live advisory requests and candidate compatibility still require local verification.

Resolver recovery: only the exact npm internal `edgesOut` error triggers one alternative `npm update` attempt. It starts from the original manifest and lockfile in a fresh temporary workspace, with scripts disabled, no forced upgrades, and compatible advisory targets (production first). The alternative command must exit successfully; both independent audits and all existing candidate guards still apply. The fallback is not a guaranteed repair and can change additional transitive dependencies. Other errors remain blocked.

Dependency graph intelligence: every npm audit now records observed shortest lockfile chains from direct root dependencies, including peer dependencies and exact dependency ranges, and raw advisory identifiers/ranges. It reports unresolved chains rather than guessing. This is a lockfile model, not a complete npm solver or runtime reachability analysis. `bountyops dependencies --upgrade react-router-dom@7.18.3` explicitly requests one exact stable version, including a major upgrade if requested, in the original dependency section. An existing root-installed peer of a direct dependency may also be explicitly promoted to a direct dependency. No arbitrary new dependencies or overrides are introduced. npm resolves the modified manifest in a temporary directory with scripts disabled and no force or peer bypass. The requested manifest and resolved root version are checked, then both audits are repeated. If package-level findings improve without new or worsened packages, both candidate files are exported for review. This is not approval to install or deploy: same-severity advisory changes, runtime compatibility and full build/test verification still need review. An explicit upgrade can change other transitive lockfile entries. The original checkout and installed dependencies remain untouched.

### Phase 7: change impact (read-only)

`bountyops impact` compares HEAD with staged, unstaged and untracked nonignored changes.
`bountyops impact --base origin/main` additionally includes committed changes since the
specified comparison commit (a direct tree comparison, not a merge-base calculation).
The planner builds a bounded reverse import graph from frontend JS/TS static relative
and conventional `@/` imports and backend Python AST imports. It reports transitive
priority tests, risk domains, changed-file SHA-256 hashes and scan issues. Deleted
paths are retained as possible import targets; renames are treated as delete/add.
Reports are private under `~/.bountyops/impact/`. No tests run, no dependencies change,
and no application files are edited. A successful plan is **not** a passing test run.
Dynamic imports with computed paths, runtime dispatch, other aliases, content/data,
ignored files and external dependencies are not comprehensively modeled. Full
verification is always required; changed-file hashes are not an immutable snapshot.

### Phase 8: bounded generated edge-case discovery

`bountyops discover --seed 20261211 --cases 64` runs two new normal application
suites, independently of historical reports. The frontend probes local redirect
normalization/idempotence and stateful control updates across the authored demo
registry. The backend compares synthetic independent evidence event sequences
with a small eligibility/first-question reference model and tests replay invariance.
No new packages are required. The seed and case count are recorded, as are exact
failing test names and bounded diagnostic messages. Re-run with the same seed and
case count on the same source/toolchain to reproduce. Try other seeds for breadth.
The backend retains the existing local-service guard; the frontend receives no DB
or Redis URL. Neither suite is a network or filesystem sandbox. A discovery failure
is evidence to investigate, not an instruction to weaken an invariant. A pass
requires complete single-suite JSON and expected pytest XML case identities. The
new suites also participate in ordinary frontend inventory and backend pytest
collection. Only selected contracts are exercised; no coverage claim for all
routes, all inputs, concurrent database writes or deployment. Hashes cover selected
entry files, not every transitive source file. Reports are private under
`~/.bountyops/discovery/`. No production code, dependencies or deployment are edited.

## Phase 9: bounded PostgreSQL concurrency probes

`bountyops race --workers 4` (2–8 workers, default timeout 180s) runs two
synthetic independent-assessment scenarios using real PostgreSQL transactions.
Every contender acquires a separate connection before a barrier. The probes
check concurrent starts, same-operation replay, competing submissions,
cross-account and stale-version rejection, and exactly one durable attempt,
evidence record, observation and learner state. This exercises service methods,
not HTTP throughput, production authentication or payment races.

The test uses the explicit local `bountycode_test` database and unique committed
schemas named `bountyops_race_<uuid>`. The normal cleanup drops only its own
schema. A hard kill can leave that schema behind; inspect the recorded schema
name in `race.log` before any manual cleanup. No production database is intended
or permitted. The CLI requires the existing local-service guards and Python 3.12.
Reports under `~/.bountyops/races/` require exact JUnit scenario evidence and
unchanged selected source fingerprints. These fingerprints are not a full
checkout snapshot. A pass is not release authorization. Run separately from
`verify` until live compatibility has been established.

## Phase 10: incident history and deterministic triage

`bountyops incidents` rebuilds a private JSON ledger at
`~/.bountyops/incidents/ledger.json` from finalized discovery and race reports.
It checks Git commit ancestry, raw JSON/JUnit case identities, summary counts,
process status and selected source fingerprints. Incomplete or invalid evidence
is reported separately. It groups repeated failures by exact suite and test
identity, with separate configurations for each seed/case count or worker count.
A comparable retest requires a later UTC second, the same configuration and
unchanged test-file hash, the same case identity and a complete passing suite.
A later failure reopens the configuration. A passing retest with unchanged
selected sources is distinguished from one with changed sources. Current source
fingerprints are compared with the historical retest, not treated as a new test.
The original reports and raw case evidence are never modified. The ledger
retains evidence hashes and run references, not raw failure messages. Explicit
triage rules suggest source files and invariants; they do not infer a proven root
cause or generate a patch. A passing historical retest is not proof of causality
or release authorization. This is a bounded history index, not a complete
immutable engineering memory: legacy reports lack repository identity and
full transitive source/toolchain fingerprints. Older verification, dependency
and isolation reports are not yet indexed. No tests, network calls or application
edits are performed. Full verification remains necessary.

## Phase 11: exact-source repair candidate replay

`bountyops repair-candidate --run 20261211T115609Z-d5e45ca2` consumes a
historical discovery failure, not arbitrary instructions from a log. The first
rule recognizes only the two redirect-normalization properties and the exact
original `returnTo.ts` SHA-256. It checks Git ancestry, raw/summary evidence,
selected supporting source fingerprints and the original test hash. It obtains
the historical subject from Git, generates one bounded source-only edit and
requires the current subject to equal either the original or generated bytes.
Unknown source revisions, unrelated failures and changed tests are blocked.

The independent Node 22 verifier copies only the exact subject and a separate
probe into a private temporary directory, strips TypeScript types and runs
both original and candidate with the historical seed and case budget. It checks
four known counterexamples, ordinary local routes, invalid inputs and seeded
locality/idempotence/preservation properties. Exact case identities, counts,
exit status and unchanged verifier/subject bytes are required. The original
must fail all four counterexamples without unrelated ordinary-contract failures;
the candidate must pass every probe. No production credentials are inherited.
This is process isolation with a temporary HOME, not an OS security sandbox.

If the current subject already equals the candidate, `REPLAY_VERIFIED` returns
zero and exports no patch. Otherwise `CANDIDATE_REVIEW` exports a source-only
unified diff and returns nonzero to require human review. Reports are private
under `~/.bountyops/repairs/`. No checkout changes, test edits, installs, network
requests or deployment are performed by the rule. Authentication changes always
require human approval and full application verification. This is one authored
repair template and a pure-function verifier, not arbitrary autonomous repair,
full historical environment reconstruction, browser exploit testing or a release
gate. The existing Vitest properties and regression tests remain unchanged.

## Phase 12: scoped mutation testing

`bountyops mutate --seed 20261211 --cases 64` measures the independent Phase 11
redirect verifier against twelve deterministic single-anchor mutations. The
repaired subject and reviewed probe must match their exact SHA-256 fingerprints.
An unmodified passing baseline is mandatory. Each mutation runs in a temporary
copy with a restricted environment, without installing dependencies or changing
checkout files. The JSON report and separate logs live under
`~/.bountyops/mutations/`. A killed mutant requires complete case evidence and a
matching failing exit status; timeouts, syntax/import failures and incomplete
results are inconclusive and invalidate the score. `GAPS_FOUND` returns 1;
`ALL_KILLED` returns 0 but does not authorize a release. Survivors can be missing
assertions or equivalent/redundant mutations and need human review. The score
covers this exact catalog and independent probe, not Vitest or the whole app.

## Phase 13: mutation-guided verifier strengthening

The reviewed independent probe revision 2 adds 19 exact checks: raw controls,
relative/query-only/fragment-only input, same-origin network-path references,
case-insensitive blocked routes, and the returnState query/fragment contract.
These reflect existing guards and return-state behavior; no application logic
is changed. Ordinary Vitest redirect regressions are added too. The original
Phase 8 discovery test is unchanged, so historical repair evidence remains
comparable. Both repair and mutation now require the reviewed probe hash and
exact expanded case inventory. Historical reports are not rewritten; compare
scores with their recorded probe fingerprints and configuration.

Run `bountyops mutate --seed 20261211 --cases 64` and repeat with seed 42 and
256 cases. The expected scoped score is 11/12 (91.67%), not 100%. The remaining
origin-guard mutant may be redundant under the raw single-slash/control guards,
but equivalence is not proven. Keep the guard and count the survivor; do not
exclude it from the denominator. `GAPS_FOUND` still returns 1. The report lists
survivors for review. No automated test generation, whole-app mutation score,
production changes, or release authorization is implied.

### Phase 14: assessment fault recovery

`bountyops faults --timeout 180` runs five real service-level scenarios in
unique local `bountyops_fault_<uuid>` PostgreSQL schemas. It injects an exception
*after* successful activity writes (correct and incorrect answers), removes the
synthetic grading source, holds a real user-row lock until a second transaction
hits SQLSTATE 55P03, and simulates a lost response after commit. Rollback checks
use a new transaction; the same operation must recover without duplicate
attempts, evidence, BKT observations or learner state. Wrong-answer rollback
also checks review cards and repair missions. The original assessment session
and encounter must survive unsuccessful answers. No external service is stopped.

Requires Python 3.12 and the existing explicit local test service configuration.
Evidence: `~/.bountyops/faults/<run>/faults.json`, XML and log. Only five exact
passing scenarios, successful process exit and unchanged selected fingerprints
can yield PASS. This is not HTTP middleware, production migration, Redis outage,
network-disconnect, payment, or load testing. A hard kill can leave the printed
synthetic schema behind; no automatic cleanup of unknown schemas is attempted.

## Phase 15: integrated local verification gate

`bountyops gate` runs eleven required stages in a new private directory under
`~/.bountyops/gates/`: kernel, existing routed baseline, fresh frontend build,
two seeded discovery runs, four- and eight-worker PostgreSQL races, fault
recovery, two scoped mutation runs, and isolated full/production npm advisory
checks. `--frontend-timeout 600` bounds the combined Vitest baseline; other
stages have their own limits. It continues after ordinary failures to collect
independent evidence, but stops on interruption. No stage can be skipped via
CLI options. It never installs dependencies, applies repairs or deploys.

The policy intentionally requires all mutation rules to be killed and both npm
advisory scopes to be clean. The existing origin-guard survivor therefore remains
`REVIEW_REQUIRED` (do not remove the guard to satisfy the gate), and current
advisories remain `BLOCKED`. `CHECKS_PASSED` means only that these selected checks
passed; `release_authorized` is always false. No waivers are implemented yet.

The gate rejects active dotenv files at the repository, backend and frontend
roots (example/sample/template/dist files excepted) and requires the local
Python 3.12 and PostgreSQL/Redis guard. It fingerprints tracked and nonignored
untracked file bytes/modes, HEAD and the index at the start/end, and binds each
fresh report by SHA-256. Unsupported paths, symlinks, conflicts, missing evidence
and source changes prevent a pass. This is not an immutable snapshot: transient
changes, ignored files, installed packages, external services and toolchains are
not fully bound. The build is written outside the repository and its artifact
file hashes are summarized; it uses local test/build settings, not production
configuration. Existing scripts/tests are trusted local code, not sandboxed.
The npm audit queries the public registry and does not prove installed package
integrity or cover Python dependencies. The baseline is still selected backend
coverage, not full CI, migration, browser, load or security verification.

Read `gate.json` for exact child report paths and results. These nested reports
are not automatically imported by the standalone historical incident scanner
or `report`/`diagnose`; those commands still use their original directories.
Review logs locally before sharing. Do not run simultaneous gate/test commands
against the same local services or edit the checkout during verification.

### Phase 15 build-output correction

The Vite visualizer writes `frontend/bundle-report.html` by default, independently
of `--outDir`. The gate now supplies `BOUNTYOPS_BUNDLE_REPORT` only to its build
process, pointing to the private gate build directory outside the checkout.
The build stage requires a fresh nonempty regular report and records its SHA-256.
Ordinary Vite builds retain the existing default filename. The tracked report
is still included in source fingerprints; no source-integrity exception is added.
The gate does not restore or overwrite previously changed tracked files.

### Interface audit (Phase 16 foundation)

`bountyops interfaces` scans backend Python source without importing the app.
Use `bountyops interfaces --workspace /absolute/review/repo` to inspect an isolated
candidate. It detects direct module redefinitions, known service objects replaced
by functions, and the known analytics worker keyword mismatch. Python source
encoding declarations and BOMs are honored. Reports are private, hash source files,
and require human review. No source changes, database access, or release authorization.
Conditional bindings, dynamically resolved interfaces, and arbitrary call signatures
are not covered. This audit is not yet a mandatory release-gate stage.

### Focused schema audit (Phase 17)

`bountyops schema --workspace /absolute/review/repo --live` compares two analytics
column inventories from operations.py and the initial Supabase SQL migration,
then optionally reads the local public schema via asyncpg. It prompts for the
local password, uses fixed loopback/database/role, verifies connection identity
and a read-only transaction, and retains only schema metadata. Omit `--live`
for static comparison only. No application import, DDL or production access.
This is not migration replay or a full SQL parser: later migrations, types,
constraints, indexes, policies and row data are not audited. Findings require
review; this command is not yet in the mandatory gate.

### Existing runtime audit (Phase 18)

`bountyops runtime --workspace /absolute/review/repo` inspects Linux/WSL
loopback listeners on ports 8000 and 4173. It checks visible process owner,
working directory, command shape and process start time, compares source
modification times to backend start/frontend build, then verifies readiness,
comprehensive health, anonymous direct/proxied auth rejection, and served
index equality. Reports omit HTTP response bodies and process arguments.
No process is started, stopped or restarted. Timestamp checks are heuristic;
this does not attest installed dependencies or all loaded sources. Background
workers, authenticated journeys and browser execution are outside its scope.
Not yet a mandatory release stage. Normal HTTP logs/counters may change.

### Phase 20: owned local session

`bountyops session --workspace /path/to/local/candidate` starts a fresh backend
and Vite preview, checks runtime and anonymous Chromium contracts, and stops
its own process groups on normal exit, failure or Ctrl+C. Stop any existing
manual servers first; occupied ports are refused, never taken over. Uses an
existing frontend build and dependencies, Python 3.12, Linux/WSL, and a
password prompt with explicit local `bountycode_test`/`bountyops_test` identity
verification. Redis uses local DB 15. Active root/backend/frontend dotenv
files are rejected. `--runtime-only` explicitly skips Chromium.

Evidence and raw server logs are private under `~/.bountyops/sessions/`.
Do not share raw logs without redaction. Startup and normal test requests may
write local test data. No OS sandbox, production OAuth, full release gate,
rebuild, deployment or persistent daemon. Forced termination/power loss may
leave processes alive; the supervisor never adopts or kills existing listeners.

### Phase 21: opt-in synthetic student API journey

`bountyops session --workspace /path/to/review/repo --student-journey`
starts the existing local test application and runs the anonymous browser smoke
plus a two-account legacy-auth HTTP probe through the local frontend proxy.
It checks registration, login, identity, student admin denial, durable onboarding
isolation, refresh rotation and logout refresh revocation. Independent read-only
PostgreSQL queries verify persisted state. The test deliberately leaves synthetic
`bountyops-...@example.com` users and associated test/audit/email records; no data
is deleted. The flag is opt-in and uses the existing password prompt. Private
`student.json` contains check names/statuses and synthetic account emails, not
passwords, tokens, or response bodies. It is not a Supabase Auth or authenticated
browser UI test. A failure blocks the session, and owned servers are stopped.

Phase 21 rate-limit isolation: every opt-in student phase waits 61 seconds
after preceding runtime/browser checks and revalidates owned listeners before
and after the cooldown. This targets the pinned backend's 60-second IP window.
No limiter configuration, Redis counters or client IPs are changed. No automatic
HTTP retries, including POST requests. Further 429 responses still block the
session. The cooldown is not a capacity or distributed limiter correctness test.

### Phase 22A: live independent-assessment contract

Run `bountyops session --workspace <local review copy> --learning-journey`.
Use the same isolated local database and legacy-auth supervisor. The probe
creates two new synthetic users, validates release metadata, checks real HTTP
ownership denial, idempotent starts, answer replay/conflict, and independent
PostgreSQL attempt/evidence/observation counts. No raw answers or tokens are
included in learning.json. Empty eligible catalogs block the round trip and
never count as a pass. No release metadata or question content is changed.
The probe deliberately leaves synthetic rows in the local test database.
It checks one existing released assessment, not answer-key correctness,
complete lesson/repair/retest workflows, or production Supabase authentication.
The existing fixture-based PostgreSQL tests remain separate evidence.

### Phase 23: bounded local HTTP load baseline

`bountyops session --workspace <local review copy> --runtime-only --load-baseline`
starts owned servers, verifies runtime, waits for the existing rate-limit window,
then checks 64 direct `/health` requests in four stages (1/4/8/16 workers).
Two synthetic legacy-auth accounts are registered via the proxy and 32 direct
`/api/v1/auth/me` reads at 4/8 workers verify identity and privileges on every
response. No limiter bypass or retries. Stop at the first failed stage; save
`load.json` with counts, status codes, p50/p95/max latency and achieved request
rate, never tokens or response bodies. Synthetic users remain in the local DB.
This is a small closed-loop baseline, not a production capacity claim, sustained
load test, latency SLO, or authorization to deploy. Real learning availability
remains a separate release requirement.

### Phase 23B: paced local load

`bountyops session --workspace <local review copy> --runtime-only --sustained-load`
uses the owned supervisor and existing cooldown. Twenty batches of 16 health
requests are paced at one-second intervals, followed by 12 batches of four
identity reads at five-second intervals (48 reads plus two registrations).
Each batch checks ownership, correctness, latency and elapsed time; a failed
response or missed interval stops the run. No catch-up traffic, retries,
rate-limit changes or configurable targets. `sustained.json` preserves aggregate
and batch-level timing, not credentials. Synthetic accounts remain locally.
This is a paced burst workload, not continuous traffic or a capacity estimate.

### Phase 24: unified local pipeline

Run `bountyops pipeline` from the engineering tool installed in the single
consolidated Git checkout, with Python 3.12, PostgreSQL/Redis running, the
frontend's locked dependencies installed, and all active dotenv files absent.
The command prompts for the local test DB password once. Do not run other
builds, servers or edits concurrently. The old `gate` and `session` commands
remain available for diagnosis.

The pipeline retains all eleven original gate stages (kernel, baseline with
PostgreSQL fixture journeys, private fresh frontend build, two seeded discovery
runs, two contention runs, faults, two mutation runs, npm audit). It appends
interface and local analytics schema audits, a full runtime/browser/student/load
session, and a separate live learning session so absent released content does
not suppress the other live checks. All fifteen stages are required; review
findings and empty published catalogs block the overall pass. No content is
promoted or rate limit changed. The fixture and live learning results are
separate. The selected baseline uses Redis DB 0; owned live servers use DB 15.

Live sessions temporarily preview a verified copy of the fresh private build
in ignored `frontend/dist`, then restore the prior directory. Existing dist
must be ignored and untracked. If restoration fails, the original backup is
retained in the reported `.bountyops-preview-*` directory. A power loss or
SIGKILL can prevent restoration. No immutable OS sandbox is provided. Private
stage and child report hashes are checked again at gate completion. Build hashes
are checked before each live session and on normal exit. Source/HEAD/index
fingerprints are endpoint comparisons, not protection against transient changes
or modified ignored dependencies. This is still selected local verification,
not full production CI, migration replay, production auth/capacity, or deploy
permission. Candidate code/dependency changes must first be reconciled into one
Git checkout; evidence from the previous copied workspace is not reused.
