# Learning-first misconception expansion

## Scope
Compiler integration is intentionally deferred. The existing feature/browser-first-compiler branch is not merged here. No production deployment, PR, database deletion or migration.

## Route retirement
Remove /compete, /leaderboard, /rank, /contests, /daily-challenge, /daily-challenge/leaderboard and /challenge-packs from the route registries that mounted them. Remove corresponding lazy imports, navigation links, mobile league strip and visible ranking panels from inspected legacy pages. Battles/tournaments/campus-wars/trending were already not mounted in the inspected registries. Preserve personal streaks, earned badges and achievements. Archived page source, backend APIs, generated clients and historical competition records are not deleted; further repository-wide retirement requires dependency and retention review. Do not introduce new competition navigation.

## Cognitive changes
- A reviewed distractor in an owned, accepted failed assessment may suggest the first probe; it is not diagnosis. Re-read the exact current released version and mapping. Unmapped items use the normal deterministic selection.
- Probe across alternative misconceptions after a non-supporting response. Two distinct mapped diagnostic families supporting the same discriminator are necessary; conflicting evidence does not establish that discriminator. Cap diagnostic investigation at eight probes. A complete remaining route is required before beginning a hypothesis. Lack of inventory or conclusive evidence leaves a repair open.
- Reviewed instructional text is shown only during intervention; never expose answer keys during diagnostic or retest phases.
- The canonical repair closure still re-reads and validates every transition and linked independent retest evidence. A failed retest requires a new successful intervention.
- Today reads available owned repair steps and schedules the next eligible released step only, using the actual item estimate. No speculative completion or future repair allocation. Mission URL identifies the owned repair. Availability is rechecked on launch; a planning projection does not reserve an item. Repair may be blocked by insufficient inventory or other eligibility restrictions.
- Pure exact-signal inference is not a calibrated causal account of a learner's thinking. Bayesian information-gain engine remains research/advisory.

## Curriculum
Two new original research draft banks: dsa_misconception_curriculum_v1.json (64 items, eight pathways) and cross_domain_misconception_curriculum_v1.json (32 items, four pathways). Each pathway has two diagnostic items, two interventions with authored teaching text, four retest candidates (including reserve material). Question families are proposed, not certified semantically distinct. All drafts stay UNVERIFIED/UNPUBLISHED, outside the serving bank. No company provenance claimed. Future compiler signatures are descriptive only. Review content and family distinctions independently before release; the reserve pool does not guarantee recovery after arbitrary failures.

## Verification
Compared mounted paths before/after in App.tsx (130→123), app/AppRoutes.tsx (118→112), routes/catalog.ts (86→81). Only targeted competition routes removed; zero of the named competition mounts remain in these three registries. Parsed 96 new draft items: unique IDs, eight proposed families per pathway, role counts 24/24/48, draft flags, valid answer indices, noncorrect diagnostic signal indices, matching skill bindings. Structural checks passed. Two DSA diagnostic prompts were corrected during review to align wrong-choice signals with the intended gap.
Local isolated pytest: 10/10 passed against cognitive_protocol.py exact source (git blob 9bcbbb8614bbbe43270e4286c080fb715aea283b) and a copied mapping_snapshot function. Cases cover viability, alternate hypotheses, contradictory evidence, preference, reset, cap, reviewed distractors, instruction gate, full history and family overlap. Tests in backend/tests/test_cognitive_protocol.py are authored but full repository suite not run.
Git clone/ls-remote failed due to github.com DNS resolution in execution container. Full TypeScript compile, API tests, PostgreSQL transaction/JSONB tests, browser and real planner verification remain pending. No claims of production readiness or human-level diagnostic coverage.

## Remaining
Review and release draft curriculum using canonical hash-bound trust pipeline; expand misconception inventory across all skills; instrument step-level independent evidence and assistance; review family coverage across lesson and practice routes; connect future isolated compiler evidence adapter only after compiler merge; validate repair scheduling, ownership, replay, revocation and UI in staging; measure diagnosis precision/abstention and delayed independent transfer on real learners. Never infer mastery or resolve a repair from browser results or an unreviewed signal.
