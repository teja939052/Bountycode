# Git collaboration — two people, three isolated writers

Branches are remote history/ownership. Worktrees are local checkout directories; both are useful. A separate report branch alone does not isolate concurrent writes. Use one shared integration branch, two human/Kilo implementation lanes, one temporary Codex question lane. Docs and reference are in the integration history and inherited by the three lanes.
- integration/final-sprint-20261228: Jayesh as merge coordinator; both approve. Do not deploy it.
- feature/final-sprint-teja: Teja + Kilo product and lesson-intelligence UX.
- feature/final-sprint-jayesh: Jayesh + Kilo backend intelligence and integration.
- feature/final-sprint-questions: Teja's Codex only, based on shared seed; PR into Teja lane after review (shared backend adapters require Jayesh approval and separate patch).
- main: no direct pushes; final approved release only.
- feature/bountyops*: untouched. Do not merge, delete, rewrite, or include this work in sprint.

## Set up on Windows PowerShell or Git Bash
Run from an existing clone; preserve uncommitted work (git status; commit/stash intentionally, do not reset). Each person can fetch the same remote from their own GitHub account. Remote collaborator access required.
```sh
git fetch origin --prune
git worktree list
# Teja machine:
git worktree add -b local/final-sprint-teja ../bc-teja origin/feature/final-sprint-teja
git worktree add -b local/final-sprint-questions ../bc-questions origin/feature/final-sprint-questions
# Jayesh machine:
git worktree add -b local/final-sprint-jayesh ../bc-jayesh origin/feature/final-sprint-jayesh
# optional coordinator checkout:
git worktree add -b local/final-sprint-integration ../bc-integration origin/integration/final-sprint-20261228
```
If the local branch/path already exists, inspect it and reuse it rather than running add again. Open only the matching worktree directory in each Kilo/Codex session. Don't launch two writers in one worktree. Keep per-worktree .env untracked, separate dev DB/schema/ports as needed.
```sh
git status --short
git branch --show-current
git log -1 --oneline
# commit only explicitly reviewed files:
git add -- path/to/changed-file
git diff --cached --stat
git commit -m "sprint: <bounded outcome>"
# Teja Kilo:
git push origin HEAD:feature/final-sprint-teja
# Jayesh Kilo:
git push origin HEAD:feature/final-sprint-jayesh
# Teja Codex:
git push origin HEAD:feature/final-sprint-questions
```
Only run your matching push command. Open PR to integration for implementation lanes; question lane PR into Teja branch. Merge small reviewed slices in dependency order. Coordinator checks current remote head before merge. Sync local lane: git fetch origin; git merge origin/integration/final-sprint-20261228 ; review any conflicts, run tests, push own lane. Avoid rebasing shared work, force-push, blanket ours/theirs, branch deletion, git add -A, generated bulk file churn. Preserve original sources and pinned content hashes; no unreviewed production migration or release. Report any conflict rather than guessing.

## First reconciliation (Jayesh)
Compare seed to main and vision with git log --left-right and git diff merge-base...head; list every unique change by module; reconcile migration order and API endpoints before accepting new feature PRs. Main changes must not disappear. P0A-P0D were compared to P0E: identical changes 6/5/10/11, differing 1/4/5/5. Review LessonPlayer, analytics, App/AppRoutes, Compiler, request/offline tests, content audit and DryRunReplay line-by-line. Compiler readiness is an ancestor of P0E. Vision contains unique Golden pilot, targeted repair/retest and release review material. Do not merge old branches wholesale. Create a checked-in reconciliation ledger of source SHA, file, decision, reason, tests. No production secrets or data.
