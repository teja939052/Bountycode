# BountyCode — current state and release gaps (2027-01-02 IST)

## Consolidation lock and cleanup
Baseline `3fcb23b2`. Retired the disconnected old frontend mission runtime, fake compiler success path, Nova prototype and local mastery store (seven frontend files), backend placeholder mission shim and the unreferenced direct evidence-writing function. Git history retains the old source; canonical module packages, question sources, runtime and tracked tests remain. Existing evidence dashboard route still references unavailable legacy aggregation methods; reconcile to the canonical read-only evidence projection rather than delete the route or invent answers. No production deployment. The five active sprint lanes and unique historical recovery work are not safe to delete without verification. Branch refs already merged are eligible only after checking PRs/deployments and permissions. No new parallel engines; see architecture lock.

## Decision
Keep `codex/final-teja` as the single integration line; preserve the five active lanes while closing gates. Do not generate more bulk content, introduce another visual engine, or replace verified material until the existing curriculum can be delivered end to end. Do not touch BountyOps, main, live DB or production. Historical branches are recovery sources, not competing product specifications.

## Founder snapshot
Evidence: clean integration baseline `c6f3882d`, read-only release preflight with allocation and unverified intake, source inspection, and the consolidated tree. Counts describe draft inventory, not approved content.

| Area | Observed | Gap |
|---|---|---|
| Modules | 2,394 distinct draft lesson IDs; 2,200 target slots | Explicit mapping covers 315/504 skills; 189 missing. Lesson approval manifest has 0 entries. |
| Questions | 33,271 review IDs; 15,500 shortlist | 171 missing raw allocation slots (158 quant, 6 logical, 4 verbal, 1 OOP, 2 interview); 5,151 shortlist items lack skill mapping and 135 are ambiguous. |
| Independent assessment | 172/504 skills have both review roles | 332 skill-role coverage gaps; 293 independent-skill gaps; 1,115 lesson sources lack distinct independent review pool. |
| Company prep | 20 lenses; 3,635 shortlist IDs carry source company tags | Six configured but unverified blueprints, 14 pending. Tags do not establish authentic company questions. |
| Visual runtime | Recovered private 10,000 visual records; 492 merged default runtime profiles executed and projected predictions | Source and deterministic runtime checks are not visual, educational, independent answer or release acceptance. |
| Release | Preflight exit 1; complete_for_scope=false; no publication | Declared tranche_promoted.json absent; do not substitute fabricated data or approvals. Full dependency-backed audits and live tests pending. |
| UI/UX | Shell, dashboard, prepare, practice and other paths exist; App.tsx has 130 distinct literal paths and 37 redirect elements | Source shows parallel legacy pages, inconsistent UI and disabled unverified StudentExperience actions. Browser rendering not inspected. |
| Repository | 5,479 tracked files, 115 root files, 234 Markdown docs; 414 MiB backend data at baseline | Overlapping implementations, 45 identical-blob groups; duplicates need usage analysis before deletion. |

## Reconciliation
The active programming and DSA snapshots were already ancestors of the integration baseline. Merge learning intelligence (32799b4f), SQL/CS (1b09257c), aptitude/reasoning (cc9789eb), and main (9a51e345) into integration, preserving current contracts and additive runtime models. Resolve syntax, duplicate imports, exact-oracle regex and aptitude preview failures. Remove nine stale root logs/screenshots/debug artifacts after reference checks. Preserve old assets and backups. No branch deletion, real DB migration, approval or deploy.

Checks: 492/492 default runtime profiles ran with nonempty frames and consistent formatted prediction (Node scratch import resolution); 76 focused unit tests passed (19 exact oracle, 19 aptitude, 30 Prism, 4 trace, 3 formative, 1 Java verification). Full frontend typecheck/build, browser, backend integration and PostgreSQL tests were not available locally. These checks do not prove production readiness.

## Branch inventory (baseline; pinned snapshots, active tips can advance)
Remote refs counted once; exclude the symbolic origin alias and the five BountyOps refs. 38 non-BountyOps refs other than integration: 11 already ancestors, 4 newly reconciled, 23 unresolved historical divergent refs. Do not merge stale snapshots blindly: some contain thousands of divergent paths and hundreds of overlaps. Recover only missing, source-identical content or verified behavior, then retire refs after checking open PRs/deployments.

| Branch | Branch-only commits at audit | Divergent path overlaps | Disposition |
|---|---:|---:|---|
| archive/dec21-original | 28 | 93 | Preserve; review selective recovery |
| codex/compiler-editor-preview-20261231 | 0 | 0 | Already integrated |
| codex/compiler-startup-preview-20261231 | 0 | 0 | Already integrated |
| codex/final-content | 0 | 0 | Already integrated |
| codex/final-experience | 0 | 0 | Already integrated |
| codex/final-intelligence | 0 | 0 | Already integrated |
| codex/final-jagadeesh | 0 | 0 | Already integrated |
| codex/launch-p0a-student-journey | 419 | 109 | Preserve; review selective recovery |
| codex/launch-p0b-learning-intelligence | 421 | 107 | Preserve; review selective recovery |
| codex/launch-p0c-performance | 419 | 109 | Preserve; review selective recovery |
| codex/launch-p0d-content-visuals | 420 | 108 | Preserve; review selective recovery |
| codex/question-intelligence-production | 562 | 308 | Preserve; review selective recovery |
| compiler/runtime-worker-production-readiness | 419 | 107 | Preserve; review selective recovery |
| content/factory-drafts | 6 | 0 | Preserve; review selective recovery |
| feature/final-jagadeesh-intelligence | 0 | 0 | Already integrated |
| feature/final-sprint-jayesh | 687 | 313 | Preserve; review selective recovery |
| feature/final-sprint-questions | 687 | 313 | Preserve; review selective recovery |
| feature/final-sprint-teja | 698 | 316 | Preserve; review selective recovery |
| feature/final-teja-learning | 0 | 0 | Already integrated |
| fix/compiler-resource-pressure-20261229 | 2 | 7 | Preserve; review selective recovery |
| fix/compiler-timeout-performance | 5 | 5 | Preserve; review selective recovery |
| fix/question-production-sprint-20261230 | 560 | 308 | Preserve; review selective recovery |
| fix/single-fast-compiler | 50 | 10 | Preserve; review selective recovery |
| hotfix/compiler-runtime-reuse-20261231 | 7 | 6 | Preserve; review selective recovery |
| hotfix/compiler-terminal-ui-20261231 | 3 | 3 | Preserve; review selective recovery |
| hotfix/demo-compiler-20261231 | 2 | 2 | Preserve; review selective recovery |
| hotfix/minimal-public-compiler-20261231 | 3 | 3 | Preserve; review selective recovery |
| integration/bountycode-p0e | 686 | 315 | Preserve; review selective recovery |
| integration/final-sprint-20261228 | 687 | 313 | Preserve; review selective recovery |
| integration/vision-consolidation-review | 1249 | 59 | Preserve; review selective recovery |
| main | 15 | 6 | Merged snapshot |
| recovery/existing-content | 0 | 0 | Already integrated |
| sprint/aptitude-reasoning | 52 | 9 | Merged snapshot |
| sprint/dsa-visual-runtime | 0 | 0 | Already integrated |
| sprint/learning-intelligence | 177 | 2 | Merged snapshot |
| sprint/programming-execution | 0 | 0 | Already integrated |
| sprint/sql-cs | 189 | 11 | Merged snapshot |
| staging/onboarding-journey-20261231 | 1 | 2 | Preserve; review selective recovery |

## P0 execution order
1. Freeze bulk generation and new architecture. Inventory learner routes and select the canonical journey: home/today → skill lesson → manipulation/prediction → independent practice → error repair → retest → mastery → revision → company OA.
2. Finish one vertical slice using existing Golden/Prism modules; create a single mature light design system and shared workspace/player, test responsive visual quality with real browser screenshots. Remove legacy routes only after parity and redirect tests.
3. Reconcile canonical catalogue and provenance. Repair bank declaration with actual source; complete skill mappings, independent question coverage and human review. No automatic approvals.
4. Unify execution, trace and visualization, use authoritative submission results, bounded runtimes, validated complexity and hint/solution access. Prove performance with cold/warm benchmarks, not promises.
5. Wire evidence, mastery, repair, revision, OA and company projections to real persisted contracts and shared dashboard. Company blueprint provenance and content checks required before marketing.
6. Gate publication on full CI, real staging database, browser journey, accessibility, performance, security and independent approved content. Only then retire redundant code/branches.

This document supersedes optimistic count-based progress reports, not the locked product vision or technical contracts. Update evidence and remaining gaps here after each coordinated integration; do not treat raw generation as completion.


## Exact-head inventory and integration CI — 2027-01-02 IST

Source: the read-only sprint inventory in [coverage run 53310789722](https://github.com/teja939052/Bountycode/actions/runs/53310789722), on commit `329642c4be2b18db13e3a240997ac13bd6c24b27`. Its coverage, release-boundary, focused-family, isolated-PostgreSQL and browser jobs passed. Full frontend and backend jobs were skipped by the workflow conditions; this run is not full-suite certification.

| Measure | Observed | Meaning |
|---|---:|---|
| Canonical lesson registry slugs | 2,567 | Registered identities, not approved lessons |
| Staged Kinetic records | 2,394 | Draft records; no release credit |
| Connected-journey lesson projections | 2,517 | Projected rows; 50 rejected or missing; not persisted journey certification |
| Independent assessments certified by source audit | 0 | Independent review and assessment evidence remain open |
| End-to-end journeys certified by source audit | 0 | No source-audited complete student journey |
| Lesson release manifest entries | 0 | No lesson eligible for publication |
| Release candidates certified / production gates open | 0 / 0 | Release stays closed |
| Lesson package files / unique parsed IDs | 548 / 541 | 7 schema-rejected; 534 pass structural and semantic checks; one semantic error and six warnings remain |
| Question source records / distinct nonempty source IDs | 1,334 / 1,140 | 163 duplicate source IDs; 158 normalization passes; 0 published by this audit |
| Configured unverified / pending company blueprints | 6 / 14 | All 20 company experiences remain unverified or pending |
| Explicit prerequisite graph nodes / canonical skills | 248 / 504 | 256 skills lack explicit graph nodes |
| Verified runtime mappings from design rows | 0 / 1,359 | All design rows remain `UNMAPPED_DESIGN`; source identity checks do not establish mapping or review |

These are exact audit outputs for commit `329642c4`, not counts for later integration commits. Keep the ledger’s earlier baseline context intact until the same read-only audit is rerun against a newer exact head. No manifest, approval, question bank or learner state was changed.
