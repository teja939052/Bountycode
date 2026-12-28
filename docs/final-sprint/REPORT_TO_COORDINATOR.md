# Send this exact report to ChatGPT after each bounded task

No generic "completed" summaries. Report a push before requesting the next task. Never paste secrets, actual student data, hidden production cases or grading keys. If a limit approaches, commit verified changes and send checkpoint, not an unverified completion claim.
```text
OWNER: Teja Codex | Teja Kilo | Jagadeesh Kilo
TASK ID:
BRANCH:
BASE SHA:
PUSHED HEAD SHA:
FILES CHANGED:
WHAT ACTUALLY WORKS:
TEST COMMANDS + EXACT RESULTS (pass/fail/skip):
WHAT WAS NOT RUN:
DEMO EVIDENCE (sanitized screenshot/response/log path):
COUNTS (input / structurally valid / independently checked / reviewed / eligible / quarantined; if relevant):
CROSS-LANE DEPENDENCIES / CONFLICTS:
REGRESSIONS / KNOWN LIMITS:
NEXT RECOMMENDED TASK:
```
Include git status --short, git log -1 --oneline and git diff --stat BASE..HEAD. A separate report checkpoint should remain in Git when needed, not another branch. ChatGPT will inspect the actual GitHub ref and diff, compare with pinned baseline, validate contract and content examples, request targeted tests when remote access cannot run local environment, classify each work package VERIFIED / FIX / BLOCKED / NOT REVIEWED, and return one precise next prompt. Real live verification requires execution in an authorized local/staging environment; screenshots, test evidence and code review are not interchangeable. The shared reference module must pass real app integration before bulk promotion.

Coordinator endgame: compare all three latest heads; reject unrelated changes; review PRs into Jagadeesh branch, reconcile conflicts at source, run regression and full learner flow on final candidate; both founders approve release, verify staging/rollback, then authorized main/deployment. No BountyOps work, no implicit release.
