# Remote Product Branch Inventory

Snapshot: 2026-12-26T17:37:47Z  
Repository: `https://github.com/teja939052/Bountycode.git`  
Audit worktree: `D:\Project-Fremen\.worktrees\p0e-integration`  
Audit baseline: `origin/integration/bountycode-p0e` at `be9f3d3297622b06dba26fa4fb25082da3164e21`

## Scope and method

- Read-only branch audit; no branch was merged, deleted, force-updated, or deployed.
- Refreshed local remote-tracking metadata with `git fetch origin --no-tags`; the remote was not modified.
- Enumerated current remote heads with `git ls-remote --heads origin`.
- Excluded every remote ref whose name contains `bountyops` (five refs; listed below only to document the exclusion).
- Relative counts use `git rev-list --left-right --count origin/integration/bountycode-p0e...origin/<branch>`; the first number is **behind**, the second is **ahead**.
- File statistics are `git diff --shortstat <merge-base>..origin/<branch>`.

The worktree contained unrelated dirty files during the audit. None were changed or staged:

```text
M  backend/scripts/audit_p0d_content.py
M  frontend/bundle-report.html
M  frontend/src/pages/Compiler.tsx
M  frontend/src/utils/runtimeEvidence.mjs
M  frontend/src/utils/runtimeEvidence.test.mjs
?? backend/tests/test_content_audit.py
```

## Non-BountyOps remote heads

| Remote branch | HEAD | Behind / ahead of P0-E | Branch-specific change from merge-base | Functionality / disposition |
|---|---|---:|---|---|
| `backup/main-before-mfa-qr-repair-2026-12-10` | `dc4f6ef7` | 779 / 0 | 0 files changed | Historical backup. Retain; do not merge or delete as cleanup. |
| `backup/main-before-student-redesign-2026-12-11` | `a2882234` | 766 / 0 | 0 files changed | Historical backup. Retain; do not merge or delete as cleanup. |
| `codex/launch-p0a-student-journey` | `a2279f60` | 30 / 1 | 7 files, +259/-9 | Formative lesson resume checkpoints and lesson completion contracts. Stale release-track candidate; matching functionality is represented in P0-E by `9d62c366` with the same subject. |
| `codex/launch-p0b-learning-intelligence` | `2bd830d9` | 30 / 3 | 9 files, +621/-28 | Explainable learner projection, consent-aware founder analytics, and metric contracts. Stale release-track candidate; matching subjects are represented in P0-E by `4c488727`, `2a07d092`, and `c0fa89e1`. |
| `codex/launch-p0c-performance` | `ec13a175` | 30 / 1 | 15 files, +338/-39 | Account-scoped drafts, offline queue/retry/deduplication, and dashboard recovery. Stale release-track candidate; matching functionality is represented in P0-E by `bd45fe7a`. |
| `codex/launch-p0d-content-visuals` | `31a0a3ed` | 30 / 2 | 16 files, +468/-4 | Content trust/visual audit contracts, practice visuals, and dry-run replay. Stale release-track candidate; matching subjects are represented in P0-E by `f9dfb06e` and `4e3a0a20`. |
| `compiler/runtime-worker-production-readiness` | `523ce014` | 30 / 0 | 0 files changed | Exact ancestor/pointer to the P0-E base. No branch-only functionality; obsolete as an active development head, but preserve until release ownership confirms archival. |
| `integration/bountycode-p0e` | `be9f3d32` | 0 / 0 | Baseline | Current integration branch. Contains the P0-E student, learning-intelligence, performance/offline, content/visual, PostgreSQL gate, dashboard, compiler invalidation, visual trace, founder metrics, repair, and lint-baseline work. |
| `integration/vision-consolidation-review` | `4197c01c` | 65 / 936 | 852 files, +631,006/-27,882 | Broad historical integration aggregator: compiler/runtime, auth/recovery, learning runtime, motion/content assets, telemetry, planner, and many repository-wide docs/workflows. Highly divergent and not a focused merge candidate; preserve for deliberate review only. |
| `main` | `9c0cf074` | 448 / 70 | 594 files, +1,010,892/-20,149 | Protected production-facing line. Its unique recent subjects include planner forecast state, PostgreSQL smoke identity, source-bound visual learning/crash recovery, Render keepalive, compiler telemetry/prewarm/native-worker work, and public runtime integration. Do not merge wholesale into P0-E. |

## Duplicate or obsolete candidates

These are candidates for archival review, not deletion authorization:

1. **P0-A through P0-D heads:** each is 30 commits behind P0-E and has only 1–3 branch-only commits. P0-E contains corresponding subject-level commits under different SHAs, which indicates cherry-picked/replayed work. Because the histories are not hash-ancestors, perform a final file-level equivalence check before archiving.
2. **`compiler/runtime-worker-production-readiness`:** 0 commits ahead and 30 behind P0-E, with no branch-specific diff from its merge-base. It is a stale pointer rather than an independent feature line.
3. **`integration/vision-consolidation-review`:** broad, 936 commits ahead and 65 behind, with 852 changed files. It is not safe to treat as a duplicate of one feature or merge directly; if retained only as historical evidence, archive it through the normal approval process.

No branch was deleted because this task authorizes inventory only. No branch is proven safe to delete solely from ahead/behind counts.

## Protected and excluded refs

Git refs alone do not prove GitHub branch-protection-rule settings. The following are protected by repository policy and were not mutated:

- `main` (`9c0cf074`)
- Production, even though no `production` head appeared in this `ls-remote` snapshot
- All BountyOps refs, excluded from functionality analysis:
  - `feature/bountyops-release-controller` (`1173bfdc`)
  - `feature/bountyops-ultimate` (`1a28dda7`)
  - `feature/bountyops-v1` (`3d053526`)
  - `feature/bountyops-v1-finalization` (`4670bc35`)
  - `feature/bountyops-v1-integration` (`fe6b1aeb`)
- The two `backup/*` refs above are retained backups and should be treated as protected from cleanup.

## Exact audit evidence

Remote heads came from `git ls-remote --heads origin` after the metadata refresh. The key comparison output was:

```text
backup/main-before-mfa-qr-repair-2026-12-10       behind=779 ahead=0
backup/main-before-student-redesign-2026-12-11    behind=766 ahead=0
codex/launch-p0a-student-journey                  behind=30  ahead=1
codex/launch-p0b-learning-intelligence            behind=30  ahead=3
codex/launch-p0c-performance                      behind=30  ahead=1
codex/launch-p0d-content-visuals                  behind=30  ahead=2
compiler/runtime-worker-production-readiness      behind=30  ahead=0
integration/bountycode-p0e                        behind=0   ahead=0
integration/vision-consolidation-review           behind=65  ahead=936
main                                               behind=448 ahead=70
```

The integration log contains the replayed P0-E subjects:

```text
9d62c366 fix(lesson): persist formative resume checkpoints
4c488727 feat(student-state): expose explainable learner projection
2a07d092 fix(analytics): require explicit consent for founder metrics
c0fa89e1 feat(analytics): expose consent-aware launch metrics
bd45fe7a fix(p0c): harden dashboard offline recovery
f9dfb06e fix(content): remove missing registered question bank
4e3a0a20 test(content): close p0d visual and trust contracts
```

This report is the only file intended to be committed for this bounded audit.
