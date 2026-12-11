# Guided experiments and curriculum expansion

## Implementation
- Added 45 source-pinned lesson proposals for scans, linked lists, stacks and queues. Catalogue totals: 324 lessons, 319 proposed components, 24 lesson source files and 36 existing-question proposals.
- Added two misconception pathways (16 draft questions) for preserving linked-list successors and postfix operand order. Six research banks now contain 215 draft questions.
- Added guided-trace-v1: bounded, continuous, authored state transitions, alternative scenarios, prediction, correction and replay. No code execution or external AI.
- Eight experiments across maximum initialization, window shrinking, references, concurrency, outer joins, percentages, linked-list insertion and postfix operators. Sixteen scenarios, 34 prediction steps after final maximum trace correction.
- The canonical reviewed repair metadata validates the lab contract and only exposes it during the owned intervention stage. The public question allowlist remains unchanged. Guided predictions are formative, local UI state only: no XP, mastery, persisted answer evidence or repair completion. The separate server-graded intervention and independent retests remain necessary.
- White and green responsive renderer, focus indicators, scenario controls, state-change highlights and reduced-motion support. Preflight reports interactive-lab counts per component.
- All authored content remains UNVERIFIED/UNPUBLISHED, outside released inventory. Human review must confirm correct traces, semantic family separation (including shown examples), duration estimates and accessibility before release.

## Verification
- Exact cognitive_lab.py source copied locally; git blob 3e87359bb2e5a48967f125495179e14dba76e361 matches committed source. 17 targeted Python assertions passed: valid contract and 16 invalid mutations, including answer index, malformed fields, duplicate choices/cells, oversized text and broken trace continuity.
- Connector parsed all six banks and checked 215 unique IDs and proposed family labels, answer indices, draft status, distractor signals, component identity and eight lab contracts with continuous states. Final correction removed redundant comparison of the first maximum element.
- Added repository regression tests for phase isolation, draft lab shape and public projection, not executed in full checkout.
- Git ls-remote failed with DNS resolution of github.com. Full frontend build, browser test, Python repository tests, database and release integration not executed. Do not call this production ready.

## Remaining work
Run complete curriculum audit and review all mappings; expand across the remaining registered lesson files. Extend labs to ordinary reviewed lessons, and capture owned formative interaction history only if validated and required. Complete exposure-family accounting across all teaching examples before any independent evidence claim. Staging tests must cover phase isolation, revocation, resume and replay, planner time budgets, release and accessibility. Keep compiler branch separate. No PR, production deployment or database mutation.
