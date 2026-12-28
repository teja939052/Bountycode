# Three active Git branches — one checkout per agent
Remote branch controls ownership; local worktree isolates each AI writer. Both people use their own GitHub collaborator identities. Do not create another remote branch. Existing integration/final-sprint-20261228 is historical only. Jagadeesh's feature/final-sprint-jayesh is the single integration endpoint. Use the legacy spelling of this branch exactly.

From your existing clone (PowerShell or Git Bash), first check git status, preserve any changes intentionally. Do NOT reset or overwrite.
```sh
git fetch origin --prune
git worktree list
# Bhanu Teja — two separate sessions
git worktree add -b local/final-sprint-teja ../bc-teja origin/feature/final-sprint-teja
git worktree add -b local/final-sprint-questions ../bc-questions origin/feature/final-sprint-questions
# Jagadeesh — run only on his machine
git worktree add -b local/final-sprint-jayesh ../bc-jayesh origin/feature/final-sprint-jayesh
```
If local path/branch is present already, inspect and reuse. Open bc-teja in Kilo, bc-questions in Codex, bc-jayesh in Jagadeesh's Kilo. Use separate dev env/DB/schema/ports; never read/write production or check in secrets. Check branch and current head before each task. Don't let two agents write a worktree.
```sh
git status --short
git branch --show-current
git log -1 --oneline
git add -- path/to/reviewed-file
git diff --cached --stat
git commit -m "sprint: TASK-ID bounded result"
# run only your matching push
git push origin HEAD:feature/final-sprint-teja
git push origin HEAD:feature/final-sprint-questions
git push origin HEAD:feature/final-sprint-jayesh
```
No git add -A, force pushes, blanket ours/theirs, branch deletion, broad rewrites or automatic merge. Both Teja branches submit small PRs to feature/final-sprint-jayesh. ChatGPT checks pinned commits/diffs and verification receipts and recommends merge order or fixes. Jagadeesh owns integration; merge reviewed PRs only after explicit coordinator/founder approval. Do not merge the whole question source branch; port bounded source-backed changes. After an approved integration update, Teja agents fetch and merge that known Jagadeesh commit into their own lanes with tests; never rebase shared commits or independently merge other lanes.
 
First task: Jagadeesh reconciles main, vision review and P0E, writes a ledger of source SHA, file, decision and test. P0A-P0D compare with P0E yielded identical changes 6/5/10/11 and differing files 1/4/5/5 respectively. Review LessonPlayer, analytics, App/AppRoutes, Compiler, request/offline tests, content audit and DryRunReplay with Teja; compiler-readiness already ancestor. Preserve unique main/vision work including targeted repair and review materials. Don't touch BountyOps branches, files or services except to preserve inherited unchanged content. Final PR to main only after both founders approve staged acceptance and rollback.
