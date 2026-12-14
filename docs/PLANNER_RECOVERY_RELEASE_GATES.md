# Planner recovery — integration gates

Branch: fix/planner-production-recovery, PR #34. Keep PR #33's unverified durable mission migration separate.

## Confirmed production state before this batch
- Today endpoint responded 200. Week endpoint took 8.5–9.6 seconds in Render logs.
- The 392 canonical identities from the previous taxonomy were installed and verified on Supabase; 14 noncanonical test identities preserved. Supabase migration history 20261206145931 corresponds to repository 20261206150000_seed_canonical_skill_identities.sql. Do not blindly replay the migration history.
- No question metadata rows, trust records, or released questions. No measured learner skill state at last inspection.

## Graph reconciliation
- Original 250 distinct graph keys (253 definitions), 342 effective edges. 190 edges had a noncanonical endpoint.
- Merge duplicate definitions conservatively by union of their prerequisites. Normalize nine exact equivalent graph aliases. Preserve 112 granular/language-specific identities from the existing graph rather than infer that broad competencies are interchangeable. This expands the taxonomy from 392 to 504; 248 normalized graph nodes and 343 edges. Structural validation found no missing references or cycles. Remaining canonical skills outside this explicit graph are not claimed to have complete prerequisite coverage.
- No historical evidence rekeying or mastery grants. The new identity definitions are not yet installed in production. Reconcile against the deployed taxonomy only after code verification:
  - `python -m scripts.reconcile_skill_registry` (read-only)
  - `python -m scripts.reconcile_skill_registry --apply` (add missing definitions only)
- Lesson prerequisite references resolve only exact canonical names, explicit aliases or released lesson identities. No suffix guessing or silent removal of unresolved prerequisites.
- Live prerequisite handoff uses the level-3 gate with six distinct independent questions; no fabricated diagnostic or private lesson payload.

## Release preflight
Seven readable release-eligible source files contained 1,319 rows in the checked-out main snapshot:
254 verified placement, 72 SQL, 100 interview, 85 India placement depth, 589 curated, 158 learning objects, 61 placement questions. The listed tranche_promoted.json could not be retrieved. None of these rows had explicit canonical skill_id/canonical_skill_id/canonical_skill fields or assessment_only=true. Counts are raw inventory, not validated publishable items. Legacy verified and human_reviewed labels alone do not establish authorization.
Run `python -m scripts.release_preflight --output question-release-preflight.json`. It emits structural errors, exact hashes, missing bindings, cross-bank duplicate IDs and reserved-check coverage. No writes or publication. The existing question_release operator remains the exclusive per-item release path after actual independent review and explicit skill/version/minutes binding. Reviewed lesson releases are also needed. Keep answer keys and private tests off the learner payload.

## Required before production cutover
Green focused and full backend/frontend CI; verify installed identities, release inventory, authenticated Today and Week, beginner lesson handoff, independent check and prerequisite unlock, practice launch, review and repair; measure actual live latency. Do not report working daily plans merely because a request returns HTTP 200. No draft publication, no forced upfront diagnostic, and no simulated mastery.


## 2026-12-14 production recovery follow-up
- Read-only production inspection: 470 active skill identities, zero question_metadata, zero learner_skill_state, zero repair_missions. Main's Kinetic approval manifest has zero entries. These are separate release prerequisites, not scheduler bugs. Do not promote drafts or create synthetic evidence to hide the gap.
- Render was serving fe6b1aeb while main was 1173bfdc; auto deploy disabled, free Singapore instance. Verify the exact tested release commit and distinguish cold-start latency from warm service latency.
- Dashboard priority: Today first, then secondary requests; Week requested on disclosure; deadline-bound reads and explicit errors; no automatic mutation replay. Regression tests cover cancellation, response envelopes, account transitions and earliest due-review ordering.
- Remaining release gate: independently review and approve a small cross-language beginner lesson cohort; reconcile skill identities; use the existing per-item question release operator for guided practice and six distinct reserved checks per prerequisite skill. Validate actual authenticated launch/submit/replan, not just 200. Measure mobile LCP/INP and warm/cold endpoint p50/p95 under concurrent load before production cutover.
