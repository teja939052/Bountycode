# PRISM first 41 — coordinator integration checkpoint

**Status: candidate preview, not approved production shipping content.**

Base branch: feature/final-teja-learning. Candidate scope: 41 lesson packages, 287 seven-beat activities, 41 implemented named targets out of 608 (not 608 teaching slots). Original canonical packages are unchanged; preview IDs are namespaced `prism-preview.<original-id>`, e.g. `/lab/prism-preview.aptitude.successive_percentage.01`. Existing preview config and environment gate must be enabled in staging/development/test; no production access, no deployment.

## Implemented
- Existing auth + LessonRuntime durable session, owner/version guards, idempotency, lock and progression; explicit stage identity and commit-before-reveal checkpoints. No new evidence or reward writer.
- One shared LessonLab widget for exact state traces, existing percentage scene, constraint board alternatives and authored evidence/reflection. No score or mastery claim, no compiler for non-code subjects. No independent grader.
- Corrected undefined conditional probability when first-red event has zero probability; authored explicit transfer fixtures for linear/circular/schedule constraints.
- Existing 29 original lesson packages remain preserved rather than replacing activities and breaking user sessions.

## Local evidence
`PYTHONPATH=backend python -m unittest discover -s backend/tests -p test_prism_preview.py -v`: six tests, with subtests for all 41 packages and 287 checkpoints; stale action, missing/invalid response, commit-before-continue, deterministic views, zero event, percentage exact trace, reverse percentage, transfer constraints. Tested with actual pinned schema, taxonomy and percentage source in a focused source subset. Python compile check also passes. No full API/PostgreSQL or frontend build/browser test executed in this environment.

## Blocking production graduation
1. Integrate existing shared scene engine, modality-specific manipulatives and exact Java notebook interaction design through Cresnel ownership. Current generic evidence explorer and state trace are staging-only and must be replaced/enhanced, not mistaken for full unique interactive visuals.
2. Human-reviewed, source-hash-bound independent question families per module; use canonical assessed encounter service, genuinely disjoint transfer/retest families, provenance and ambiguity checks. No generated canonical keys or approval.
3. Real learner diagnosis with competing hypotheses; canonical repair, independent retest, mastery, BKT, SRS, Today and Cresnel context. Connect and verify without duplicating writers. The teaching checkpoint is not a diagnostic.
4. Full actual frontend typecheck, keyboard/mobile/browser coverage; authenticated PostgreSQL session reload/ownership/stale-step/replay and an entire seven-beat journey for each module.
5. Reconcile existing 29 packages' stable activity IDs, scores, engine references and versioned migration; do not promote preview IDs into public curriculum.
6. Release resolver, reviewed manifest, CDN/offline and revocation checks, real browser/DB staging journey and founder GO. Zero production-approved in this checkpoint.

Rollback: revert this integration commit on the isolated Teja branch; never force push main. Keep candidate delivery unchanged and record conflicts. Remaining 567 named model targets may be reconciled and candidate-authored in disjoint worker packs, but no scaling or promotion claim before modality Golden slices pass the above gates. Worker must not overwrite shared runtime, rendering or intelligence services.
