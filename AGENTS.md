# BountyCode — repository engineering instructions

## Current source of truth — PINNED

**Read [BountyCode Final PRD](docs/BOUNTYCODE_FINAL_PRD.md) first for every task.** It is the sole current product scope, target, curriculum and engineering design authority. The exact [Java Foundations Notebook 01–05](docs/final-sprint/references/java-foundations-notebook.html) (Git blob `f979bf996579f291968d8d9cf2b37ead097a6415`) is the pinned design/interaction reference; reuse its behavior through existing rendering, not a separate app. Do not overwrite either pinned artifact without explicit founder approval. Existing detailed architecture, learning and release specifications are supporting contracts; this file's safety, engineering, evidence and Gamification Law remain binding. Older scopes, quotas, world/pirate themes and dates are historical. Never infer implementation or release status from these docs.

Current design: 2,000 initial lesson references, 504 canonical skills in 27 domains, 36 units, 400 existing checkpoint groups, 10,000+ unique questions with a proposed 5,500 formative / 4,500 independent allocation, 20 company lenses. Verify actual reviewed inventory and real learner flows. No BountyOps work. The PRD includes all development owners, DB contracts, rate limits, founder analytics and rollout gates.

## Architecture and product
One React/Vite application, one FastAPI modular monolith, PostgreSQL/Supabase learner state and auth, Cloudflare delivery/eligible edge endpoints, browser-first BountyForge for C/C++/Python/Java. Untrusted code and official judges stay isolated. Keep existing provider integrations unless an authorized migration is validated; no direct student writes to official scores, rewards or payments. Do not introduce duplicate routers, skill registries, question banks, planners, diagnostic writers or visual runtimes. Reuse canonical services before adding abstractions.

Cresnel is the original repository bird and a lesson-aware storyteller, not a pirate chatbot or a decision authority. Feel → Discover → Predict → Build → Break → Transfer → Return, with appropriate meaningful interactions. Shared visual primitives and scene player power lessons, neutral problems, visual hints, worked solutions and repair. Separate structured content, domain logic and selectable presentation recipes. Improve shared behavior once across compatible content; do not embed bespoke executable UI in thousands of lessons. The visual style is revisable, not a permanent lock. Current planning targets: 2,000 lessons, 10,000 unique trusted questions, 20 company lenses over one skill graph, not 20 duplicated curricula.

## Evidence and content
Use the existing canonical release resolver and human-reviewed source-hash-bound approval. Never promote content merely because metadata exists, a solution compiles or an LLM generates a plausible answer. Preserve question-bank residency in versioned source content and canonical release metadata; do not create a parallel database question bank. No LLM in the canonical bank's authoring, tagging, grading keys, company attribution or promotion; candidate drafts remain quarantined until the established trust pipeline approves them. Serve only eligible TRUSTED/PUBLISHED items. Coding requires independently verified outputs, visible/hidden tests and edge cases; aptitude, reasoning and verbal require independently verified answers, reasoning and ambiguity checks. Company claims require verified provenance or explicit pattern-relevant labels. Preserve license/source records and independent assessment family separation. Never send private answers/tests through student DTOs, static caches or AI. Use server-owned authenticated encounters and idempotent canonical evidence writes. Assisted practice is formative. Wrong answers alone are not diagnoses. Probe competing hypotheses; repair and retest with fresh independent evidence; schedule retrieval. Mastery, BKT, retention and readiness are distinct; no hiring probabilities from scores.

### Gamification Law (binding)

1. The only writer of XP, coins, stars, streak, combo, badges, and weekly/monthly league XP is `record_practice()` (plus `spend_xp()` for shop debits). Direct `$inc`/`$set` on those fields elsewhere is a bug. Hearts stay local to the lesson engine.
2. Callers pass a 0–10 pedagogical score (engine normalizes 0–100 percents centrally); world/language/company travel in `metadata`, never as `activity_type`.
3. Ship position, stars, and level derive from server state. Never incremented on the client, never stored in localStorage. The frontend renders backend `level`/`xp_into_level`/`xp_level_span`, never its own curve.
4. Every award appends one immutable `gamification_events` row (inputs, outputs, `reward_policy_version`). `profile.xp == sum(ledger)` must reconcile (modulo pre-ledger history).
5. Weekly/monthly league counters reset lazily on UTC ISO period change with last-period snapshot. Quarantine is sticky: reboot re-verify never clears it.
6. Badges are stored as string IDs, hydrated on read. No new collections, no new XP formulas, no parallel reward engines without explicit sign-off.
7. "Verified" means a pasted response body or a test asserting real numbers. `compileall` / `npm run build` is not evidence.


Legacy implementation names in the reward law describe existing contracts; verify current canonical owners and schema before changes, and do not reintroduce MongoDB. Retain security, release, content-provenance, assessment and evidence controls.

## Engineering workflow
1. Inspect actual code, dependencies, tests, deployment config and existing owners. Work on an isolated branch; preserve unrelated changes; do not push to main or deploy without authorization.
2. Implement a vertical slice with typed interfaces, deterministic state, accessible mobile/desktop interactions and failure handling. Avoid arbitrary remote scripts and exposed keys. Preserve RLS, authorization, transactional/idempotent writes and safe execution boundaries.
3. Run relevant tests from backend/tests and frontend package scripts, then required learner journeys and release gates. Check actual data and outcomes. Do not claim production readiness from compilation, a screenshot or a mock response. Check current CI workflow for required PostgreSQL integration and release tests; older Makefile MongoDB commands may be stale.
4. Report exact modifications, measured evidence, unresolved blockers and rollback. Preserve tests even when they fail. Never fabricate review or approvals.

## Repository hygiene
Keep reusable maintained tools in their existing scripts directories, not duplicate root utilities. Keep canonical architecture, current runbooks, security, provenance, quality review and meaningful regression tests. Do not commit local debug dumps, one-off patch scripts, temporary generated UI or redundant session reports. Historical files are recoverable from Git; do not rewrite history. Verify dependencies before deleting real runtime code, content, migrations, tests, backups or release evidence.
