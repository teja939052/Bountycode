# Curriculum gap analysis and implementation handoff

Scope: integration/bountycode-p0e, inspected through GitHub file access after the reported c22bde2458911ce533b13409fdf5e9464aa2ad78 checkpoint. Individual files may change; resolve the branch HEAD before acting. This is a focused source inspection, not a full 2,000-module audit or proof that prior tests were run here.

## Evidence and confidence

- The curriculum checkpoint reports zero modules completed in that pass and 2,204 Kinetic candidates unverified and unpublished. Counts are reported by the checkpoint; they were not independently recomputed in this inspection.
- The variables package, package adapter, candidate generator, runtime and repository instructions were inspected directly.
- The checkpoint reports a browser inspection of the Java preview's variables page; mobile fidelity and a complete browser journey remain unverified. This inspection did not itself compare the UI.
- PostgreSQL, compiler, desktop/mobile and content review have not been run in this inspection. The checkpoint lists prior test results, including a typecheck that was still running.
- Candidate and package records must not be treated as independently reviewed lessons.

## Module: coding.variables.intro.01

Source: backend/app/content/lesson_packages/coding.variables.intro.01.json (content version 5 at inspection).

| Area | Observed state | Required action |
| --- | --- | --- |
| Feel | Formative choice about copying values | Confirm the selection and continue are saved in a real session. |
| Discover | Execution stepper shows score changing from 10 to 18 | Verify visible state and print order match execution. |
| Predict | Trace of assignment from a to b | Require an actual prediction before showing the trace, without falsely scoring it. |
| Build | Scored code sandbox refers to coding.variables.intro.01.assess; parameters are empty | Resolve through canonical trusted assessment/release infrastructure. Supply an appropriate public task and independently reviewed private tests, not client answers. Verify language and grading contract. |
| Break/repair | Two authored debug traces for value copying | Verify meaningful learner action; connect wrong assessment evidence to a targeted repair rather than relying on static metadata. |
| Transfer | Python subtotal example is unscored | Confirm browser compiler runs; create a distinct independent assessment when trusted content is available. Practice output alone must not grant mastery. |
| Return | Unscored choice, no verified delayed assessment | Connect a separately sourced or reviewed retrieval item and scheduling. |
| Persistence | Content version changed; checkpoint reports a visible version conflict | Design and test safe migration/resume of older owned sessions. Do not discard history or grant completion. |
| UI | Shared notebook and stepper exist | Compare with the preview at desktop/mobile sizes; verify keyboard, reduced motion, explanatory animations and meaningful controls. |
| Release | Checkpoint reports no approved grader and no complete journey | Keep unapproved content gated until evidence is available. |

Next implementation: locate the canonical release resolver and existing independent assessment encounter writer. Connect a reviewed assessment contract to the build activity and a different assessment family to retest, then prove failure → diagnosis → repair → independent retest → saved progress → reload and revision on isolated PostgreSQL. Treat unavailable infrastructure as an error, not incorrect work.

## Cross-cutting gaps

| Area | Evidence / limitation | Work |
| --- | --- | --- |
| Adapter | activity_to_step maps unscored activities to visual_lab and scored ones to assessment; private refs remain server-side | Verify each actual widget receives its expected inputs, the public projection redacts secrets, and scored activities reach an approved server grader. |
| Candidate authoring | kinetic_lesson_upgrade.py emits candidate-only packages and supports explicit blocked topic selections | Run its selection audit against actual intake; persist per-ID blocked reasons and resolve with suitable concept-specific engines. Do not substitute a generic scenario as proof. |
| Choice contracts | Generator falls back to manual_review_required when source options do not match | Review exact question, option order, answer and explanation; bind approval to source hash. |
| Code contracts | Generator includes code_judge policy stubs | Implement or connect real language-specific contracts, visible/hidden tests, boundaries and sandboxed grading; validate expected outputs independently. |
| Independent retest | Metadata and transfer prompts exist in some packages | Verify actual fresh independent assessment family and server-owned evidence, not reused hints or solution. |
| Visual engines | IDs and scenarios can exist without a tested widget/engine combination | Execute representative behavior and negative cases; validate correct state transitions, no fabricated trace, accessibility, reset and error handling. |
| Progressive overload | Prerequisite metadata is generated | Validate canonical skill IDs, prerequisite direction/cycles and difficulty progression across each unit; do not assume domain defaults establish pedagogy. |
| Lesson identity/version | Existing sessions can be pinned to older content | Provide a tested migration or safe resume strategy; preserve old evidence and event idempotency. |
| Java preview UI | Checkpoint confirms only partial preview inspection | Compare real pages and interactions on desktop and mobile; match requested design while preserving existing accessibility and reduced motion. |
| Student/founder analytics | Existing evidence pathways are present elsewhere in repository | Confirm actual lesson → attempt → repair → retest → revision events, consent and student partitioning against real persisted data. |
| Offline | Existing architecture includes an offline queue | Verify ownership, idempotency, retry and server-authoritative reconciliation end to end. |
| Delivery | Drafts are explicitly unverified and unpublished | Retain canonical source-hash review/release mechanism; release only approved items. |

## Next 500: execution order and per-module record

Start with variables, then verify the actual existence and prerequisites of c.conditions.if_else.01, c.loops.for.01 and equivalent Python/Java modules listed in the checkpoint. Select subsequent modules across programming, DSA, databases, CS core, aptitude, reasoning and verbal in curriculum order. The checkpoint list is a proposed sequence, not proof those IDs are complete.

For every selected module record: ID, source/version/hash, skill/prerequisites, seven-beat content, visual engine and widget, specific interaction, assessment reference and independent review evidence, misconception/repair link, distinct retest ID/family, persistence and revision evidence, desktop/mobile result, trust/publication state, exact test results, owner, blocker and commit. Record unknown as unknown. A 500 target does not change these criteria.

Batch procedure: complete one end-to-end exemplar; fix reusable infrastructure; process remaining modules with domain-specific authoring and verification; keep a durable cursor; run appropriate focused checks and representative PostgreSQL/compiler/browser journeys; record failures and skipped checks. Never label draft conversion, metadata or registered visual IDs as production completion.

## Continuation

Read AGENTS.md and engineering/curriculum-production-checkpoint.md; compare the current branch HEAD and worktree. Preserve user changes. Resolve the variables grader first and keep the existing release architecture. Update the per-module ledger with real evidence and continue in curriculum order. Commit coherent work and record exact results. Do not deploy or merge main.

## Recovered intake inventory

See [recovered-lesson-inventory.md](recovered-lesson-inventory.md) for all 2,204 records from the 80 registered intake files. It flags missing source fields per module and marks existing fields for review. This is an automated presence inventory, not a deep per-module correctness, visual, assessment, accessibility or release audit; those findings must be added as modules are verified. The 2,204 candidates must be reconciled with canonical packages before selecting 2,000 distinct modules. Inventory commit: 4b768eff581bf926e35565072c96312e319ba782.
