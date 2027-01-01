# BountyCode — repository engineering router

## Start here
Read [PRD task index](docs/prd/INDEX.md), then the [architecture and delivery lock](docs/prd/ARCHITECTURE_LOCK.md) for architecture, module work, or cross-cutting changes. Read only the relevant sections named by the index; this founder-authorized workflow overrides blanket full-PRD/all-doc reading instructions. The unchanged [Final PRD](docs/BOUNTYCODE_FINAL_PRD.md) is the sole product scope/behavior authority; lock supplements implementation and delivery. Preserve pinned original [Java notebook](docs/final-sprint/references/java-foundations-notebook.html) blob f979bf996579f291968d8d9cf2b37ead097a6415 and use the live reference/handbook for visual work. Never infer implementation or release status from docs.

- Targets: 2,200 teaching slots, 1,359 outcomes, 504 skills, 27 domains, 36 units, 15,500 unique items (7,950 formative / 7,550 independent), 20 company lenses; planned, not released counts.
- Owners: Teja `codex/final-teja` public visual/interaction/compiler UI; Jagadeesh `codex/final-jagadeesh` canonical contracts, official grading, diagnosis, evidence, planner and persistence. One versioned seam; BountyOps untouched.
- React/Vite, FastAPI modular monolith, Supabase/PostgreSQL, Cloudflare, existing BountyForge. Reuse existing schemas/registries/services before adding abstractions. No duplicate bank, router, skill graph, visual runtime, planner, grader or reward writer.
- Compose unique subject scenes and meaningful interactions: Feel → Discover → Predict → Build → Break → Transfer → Return; separate independent check, diagnosis/probe, repair, fresh retest, SRS/revision and shared progress. Preserve 1.5× default, exact resume, comparison and state-driven visual integrity. Cresnel is contextual teacher, not authority.
- Use scoped file reads and targeted tests; do not open JSON banks above 1 MB in agent context. Read specific records, counts and provenance with scripts. Never delete/move bank/runtime/backup copies without source and dependency review. Maintain task/checkpoint evidence; avoid redundant docs.
- Five-day measured vertical slice, then conditional scale per lock. Quarantine all generated content; human review and release eligibility before serving. 10× is a measured target, not a guarantee. No fixed-time breadth quota.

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

