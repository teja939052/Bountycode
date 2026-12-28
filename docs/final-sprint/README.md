# BountyCode final sprint — THREE active branches

**Deadline:** December 29–31 IST; January 1 contingency. No BountyOps work, no new engine families, no production changes until acceptance. This document supersedes the previous four-branch operating model. The old integration/final-sprint-20261228 ref is a frozen historical handoff only, never a fourth working lane.

## Just three agents, three branches
| Agent | Branch | First prompt |
|---|---|---|
| Bhanu Teja — Codex | feature/final-sprint-questions | prompts/TEJA_CODEX_QUESTIONS.md |
| Bhanu Teja — Kilo | feature/final-sprint-teja | prompts/TEJA_KILO.md |
| Jagadeesh — Kilo | feature/final-sprint-jayesh | prompts/JAYESH_KILO.md (legacy branch/file spelling retained to avoid renaming) |

Jagadeesh's branch is the final integration destination. Only after reviewed PRs, test evidence and both founder approvals may it become the release candidate for main. No extra integration branch.
 
**Start now**: open assigned worktree, read assigned prompt, complete the first task and report using REPORT_TO_COORDINATOR.md. All agents report to ChatGPT with pinned commits. ChatGPT reviews actual remote diffs, claims and evidence and supplies the next task/prompt; it cannot monitor silently, and must not claim local/production verification without evidence.

Read WORKSTREAMS.md for ownership, GIT_WORKTREES.md for setup, INTELLIGENCE_CONTRACT.md and ACCEPTANCE.md for common rules. Original unmodified five Java notebooks: references/java-foundations-notebook.html. Tested nested loops reference: reference-module/README.md and VERIFICATION.md. Synthetic fixture keys are NOT production data or public CDN content. Reference package is not live or release-approved.

Recovery seed: integration/bountycode-p0e @ 54b9fd89305044c958eb23fb83506d96b73d33eb. Main at c7b2ad6f9cf8dfc7dc218f38a132f0f5255751cd and vision review at 4197c01c1dcf8dfcdff1a31ae85539a00fc4d1a5 must be reconciled by Jagadeesh before broad integration. Codex recovery source 46baf4211f7e268eec7d5f172351c2776e7af5a3. Preserve every useful source and do not wholesale merge. Reconcile BountyOps neither directly nor incidentally; preserve existing untouched engineering systems.

Product: mature light theme with original notebook fidelity, meaningful animated state, code/flow/variables, mobile, no childish world or generic gradients. Seven beats (Feel, Discover, Predict, Build, Break, Transfer, Return), plus revision mind map, interview and fresh independent assessment. Progressive curriculum, real misconception repair, retest, SRS, transfer, company readiness; Cresnel teaches and hints, never owns grading/planner/rewards. Optional diagnostic, no compulsory upfront barrier. One modular monolith, shared widgets and canonical services; no per-lesson TSX. 2,000+ modules and 10,000 questions are targets, not approved counts. Quarantine unverified items rather than pretending completion.

Sequence: Jagadeesh reconciles baseline and freezes real REST contracts; Teja Kilo integrates first verified reference slice and UI; Teja Codex reconciles and validates question candidates independently. Then merge the smallest reviewed, tested changes (shared backend changes owned by Jagadeesh); run real end-to-end learner lifecycle and staging tests. Keep all unapproved inventory. Founder authorization required before main/deployment.
