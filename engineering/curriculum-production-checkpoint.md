# Curriculum production checkpoint

Branch: `integration/bountycode-p0e`. Update the exact HEAD and remote state after each push with `git log -1 --format=%H` and `git status --short`.

## Counted modules

- Technically complete in this pass: **0**. A candidate count or schema pass does not meet the student journey and content trust gates.
- In progress: `coding.variables.intro.01`. Its Feel choice, value-copy visual, repair trace, transfer and retrieval are authored. The scored build activity references `coding.variables.intro.01.assess`, but the runtime currently returns "not connected to an approved server-side grader" for assessment refs. The independent grader, fresh retest, PostgreSQL learner-state persistence, and desktop/mobile journey remain unverified.
- Blocked: Kinetic candidates explicitly listed by `selection_audit.blocked_lessons`; their topic rule has no supported visual adapter. All 2,204 Kinetic candidates remain `UNVERIFIED` and `UNPUBLISHED`.

## Current implementation

- The canonical coverage ledger now includes module production phases and a deterministic resume cursor. It records evidence without promoting content.
- The existing Kinetic candidate factory has auditable topic selection and explicit blocked activities for unmatched topics. Its authoring sequence is seven canonical intents; the wider intent registry contains aliases, so it is not used as the activity sequence. Private choice contracts are keyed only when public options match the source options.
- A browser capability audit inspects engine registration and playback accessibility contracts without claiming an execution trace.
- The lesson-session start route distinguishes an owned session pinned to older content (HTTP 409) from an unavailable lesson (HTTP 404). The learner page surfaces the preserved-progress conflict while leaving the lesson readable; it does not silently discard the session or grant completion.

## Next module sequence

1. Finish `coding.variables.intro.01` through the real student route: resolve the trusted assessment reference and create a distinct retest, then verify fail → hint → repair → retest, saved evidence and SRS. Confirm mobile and desktop behavior.
2. Then `c.conditions.if_else.01`, `c.loops.for.01`, and the first Python/Java equivalents in curriculum order. Verify each ID before counting it.
3. Reconcile blocked Kinetic topic rules against the canonical visual registry; author concept-specific adapters only where behavior can be validated.

## Verification and blockers

- `python -m pytest -q backend/tests/test_curriculum_coverage_ledger.py backend/tests/test_curriculum_production_cursor.py`: 6 passed in this session.
- `python -m pytest -q backend/tests/test_kinetic_lesson_upgrade.py backend/tests/test_kinetic_candidate_factory_audit.py backend/tests/test_curriculum_production_cursor.py --maxfail=1`: 16 passed after reconciling the latest remote lesson work.
- `npx vitest run src/components/learning/production/capabilityAudit.test.tsx src/components/learning/foundation-labs/variables.test.ts`: 7 passed.
- `npm run check:ts`: passed after merging the latest remote lesson work.
- `python -m pytest -q backend/tests/test_student_lesson_payloads.py backend/tests/test_lesson_runtime_route_contract.py --maxfail=1`: 17 passed after adding the variables Feel activity.
- `python -m pytest -q backend/tests/test_lesson_runtime_route_contract.py backend/tests/test_student_lesson_payloads.py --maxfail=1`: 18 passed for the version-conflict route change.
- `npx vitest run src/pages/LessonLab.test.tsx`: 4 passed, including a learner-visible preserved-progress conflict.
- `npm run check:ts`: still running at this checkpoint edit.
- PostgreSQL integration needs an isolated test database. The Java preview was inspected in a browser: its variables page has a manipulable marks value and a "Try text instead" action that exposes a type error and repair action. Mobile behavior and visual parity with BountyCode remain unverified.
- No human content approval, public publication, main merge, or production deployment is implied by this checkpoint.

## Resume

Run `git status --short`, inspect latest remote HEAD, and read `docs/BOUNTYCODE_VISION_LOCK.md` and `docs/PRD_SERVICE_BASED_V1.md`. Then run the focused package, candidate factory, and student route tests. Continue the in-progress module before generating more candidates.

## Latest continuation: variables discovery trace

- Commit a6febd3f627bfaedd45ec05dc30e8df270a595d3 aligns the Discover trace with the Feel question by copying score into saved before changing score. The lesson content version was increased; existing sessions must retain their progress and remain subject to the version-conflict handling until a tested migration is available.
- The assessment reference remains unresolved, no fresh independent retest is approved, and the PostgreSQL/browser student journey remains unverified. No additional module is counted complete.
- GitHub connector file access works. A local clone attempt failed with a TLS certificate-chain error; do not disable certificate verification. Use a trusted CA configuration or a verified existing checkout to execute integration tests.

## Latest continuation: variables prediction and mobile reference

- Based on `c6b7bace069061fe275ea47c43e41485fc092599`, `coding.variables.intro.01` content version 7 adds an authored prediction about the `a`/`b` copy before the trace runs. The shared concept simulation holds playback until a choice, then displays named values and printed output from deterministic frames. This is formative only; no grade, mastery, or approval is inferred. Existing sessions pinned to earlier content remain protected by the HTTP 409 version-conflict response; migration is still unimplemented.
- The Java notebook preview at `https://a5f0f6ed.bountycode-java-notebook.pages.dev/#variables` was inspected at a 390 × 844 browser viewport. The headline, explanation and code were readable; the section navigation required horizontal scrolling. "Try text instead" produced a String-to-int type error and a Repair code action. This checks the reference, not BountyCode mobile parity.
- `backend/app/data/releases/public_content_approvals.json` and `lesson_approvals.json` both contain empty approval arrays. The scored variables Build reference appears in the candidate intake and package but has no approved server grader. Independent retest, PostgreSQL journey, revision and publication are blocked; completed modules remain **0**.
- `npx vitest run src/components/learning/ConceptSimulation.test.tsx`: 19 passed, including prediction-before-trace and value-copy state/output checks. `python -m pytest -q backend/tests/test_student_lesson_payloads.py backend/tests/test_kinetic_lesson_upgrade.py --maxfail=1`: 5 passed. `npm run check:ts` was still running when this checkpoint was edited.
- Changed files in this continuation: `backend/app/content/lesson_packages/coding.variables.intro.01.json`, `frontend/src/components/learning/ConceptSimulation.tsx`, its test, and this checkpoint. `frontend/bundle-report.html` remains an unrelated dirty generated file and must not be staged.

## Latest continuation: variables Build preview

- `coding.variables.intro.01` content version 8 now has an authored Python score-copy task and editable starter code. The protected reviewer notebook reuses the existing CodeSandbox in unscored browser-run mode for code-sandbox activities. Its Submit control is hidden and it does not create a grading session; the approved server grader is still missing.
- `npx vitest run src/pages/CandidateNotebook.test.tsx src/components/widgets/CodeSandbox.test.tsx`: 2 passed, asserting a local Python run, visible ungraded output, no Submit control and no grading-session start. `python -m pytest -q backend/tests/test_student_lesson_payloads.py --maxfail=1`: 6 passed. `npm run check:ts`: passed after the Build preview change.
- This work improves the reviewer Build experience; it does not establish a public student journey, independent retest, PostgreSQL persistence, human review or publication. Technically complete modules: **0**. Next: connect an independently reviewed Build/retest assessment contract through the canonical release flow, then test failure → repair → retest and safe session migration against isolated PostgreSQL.
- Push checkpoint: `45271134b1ea063ab239bfd70232719970235168` (authored prediction and trace) followed by `7e674927` (runnable protected Build preview), both on `integration/bountycode-p0e`. `frontend/bundle-report.html` remains uncommitted and untouched. The approval manifests were checked directly and both have empty approval arrays; no candidate was promoted.

## Batch target update: 10 × 100 lessons

- User target: 1,000 production-ready lessons in ten batches. Actual technically complete: **0/1,000**; human reviewed and published in this pass: **0/1,000**. The repository has 548 canonical lesson-package files and 2,204 staged Kinetic candidates. File presence is not teaching or assessment evidence.
- The protected reviewer notebook now uses the existing ungraded decision widget for authored Feel/Return choices, rather than an unsupported generic simulation. Feel navigation is functional. Its mobile stage rail scrolls horizontally, its desktop page list stays visible, and headings better match the inspected Java reference while retaining the BountyCode orange identity and Cresnel branding.
- Verification in this batch: `npx vitest run src/pages/CandidateNotebook.test.tsx src/components/widgets/DecisionCard.test.tsx` — 3 passed, including navigation back to Feel and an ungraded choice. `npx vitest run src/pages/CandidateNotebook.test.tsx` — 2 passed after the final option-shape change. `npm run check:ts` — passed. BountyCode mobile browser inspection, isolated PostgreSQL journey and approved independent grader remain unverified.
- Content gates: `backend/app/data/releases/lesson_approvals.json` and `public_content_approvals.json` both contain empty approval arrays. The repository's no-LLM question-bank rule bars generated assessment keys and promotion. Do not label any module complete or publish candidates until independent human review and the full student journey pass.
- Current branch: `integration/bountycode-p0e`, pushed UI commit `c2f86d0d6b33ff34d0c0c12d327795b03632b442`. Only this verification checkpoint remains to commit; preserve the unrelated dirty `frontend/bundle-report.html`.


## Shared grader and saved-cursor continuation

- The teaching runtime now has a server-authoritative coding path for existing released **ordinary** code questions, bound by exact `assessment_ref`, `simulation_parameters.assessment_version`, skill and language. It uses the existing compiler contracts, executor and aggregate redaction. Only the currently supported stdin/stdout formative contract is accepted; reserved, function/class, missing, revoked, mismatched or invalid releases fail closed rather than being downgraded. Missing or malformed compiler verdicts return 503, without consuming a scored retry or advancing the lesson.
- A successful teaching grade advances the persisted cursor, never writes independent mastery evidence, and records available reviewed family exposure. The student API returns the saved step index and completion flag; LessonLab uses that cursor rather than assuming the server returns `transitioning`. CodeSandbox accepts the parent-owned grading callback so one submission does not send a second completion action. Explicit unscored code sandbox continuation remains formative.
- Actual variables lesson remains blocked: `coding.variables.intro.01.assess` has no approved pinned released question, and the two approval manifests still contain empty arrays. Do not create a grading key or publish on the basis of the synthetic fixtures. Independent checks and fresh repair retests must continue using the existing `released_assessment` and cognitive repair services. A distinct human-reviewed fresh family and approval are required.
- Added backend and frontend regression cases for grading/availability, saved cursor, and 503. Extracted grader contract tests use the real compiler contract normalization/redaction and synthetic resolver/executor fixtures; these are not native compiler or PostgreSQL end-to-end evidence. The standalone environment has no verified checkout or installed pytest/SQLAlchemy/Postgres/frontend dependencies, so the full test suites and actual browser journeys were not executed here.
- Completed new modules: **0/100**. The common runtime changes apply across the existing packages, but do not satisfy the per-module animation, game, assessment, repair, persistence, and publication checks. Next: supply reviewed build and independent retest releases, pin the build ref to the approved version, exercise the real student route against isolated PostgreSQL, then advance by the existing deterministic curriculum cursor in groups of 100. No main merge, live DB, or deployment.

## Continuous 1,000-lesson queue

- Baseline `bb03eb2f6ce8b3e72507502291433486f51ec573` on `integration/bountycode-p0e`. [Queue](curriculum-1000-queue.json) freezes 1,000 distinct existing IDs in ten groups of 100. It starts with the current foundation slice and inserts explicit lesson prerequisites where available. Other skill prerequisites and progression still need review per module.
- Six packages received teaching activities and have all seven beats covered by the package check: `c.loops.for.01`, `computational_thinking.loop_tracing.01`, `java.arrays.02`, `java.methods.01`, `python.conditionals.if_else.01`, `python.conditionals.if_elif_else.01`. Semantic validation passed and the authored `programming_state_v1` traces reached their stop states. The learner player now uses the existing prediction gate on authored formative program traces and resets widget state on activity changes. These six packages remain in progress.
- Two PostgreSQL tests passed on a disposable local PostgreSQL 16 instance: `test_learning_cycle_postgres.py` verified persisted failure, retest, mastery and revision; `test_coding_submission_learning_postgres.py` verified persisted repair for a failed coding submission. Both use test-owned content. The variables journey still needs approved content and an end-to-end browser run.
- `python -m pytest -q -rA backend/tests/test_student_lesson_payloads.py backend/tests/test_lesson_released_code_grader.py backend/tests/test_lesson_runtime_route_contract.py --maxfail=1` reported 26 passing cases after updating the Java arrays route contract to cover the new repair activity. `npx vitest run src/pages/LessonPlayer.test.tsx src/components/learning/ConceptSimulation.test.tsx` passed 22 cases.
- UI and first lesson changes were pushed as `e6455716f457bb77b607045b3e891670dfb3ae20`. The subsequent Java Methods repair restored the discarded-return trace (the helper returns 12 and the caller prints 0). `python -m pytest -q backend/tests/test_loop_conditional_package_slice.py backend/tests/test_lesson_release_audit.py --maxfail=3` and `npm run check:ts` passed. The C loop tests locate the Discover and Predict activities by ID after adding Feel at the start.
- Reviewer design reference is the Java notebook previously inspected on desktop and at 390 × 844. Actual learner mobile parity and an end-to-end journey for the six revised packages remain unverified.
- Technically complete, reviewed and published in this continuation: **0/1,000**. Resume with the variables release binding when reviewed material exists, the six in-progress IDs above, and the first unfinished queue entry. Verify each lesson's actual interactions, approved assessment, repair and retest before counting it.

## Student route and next queue entries

- Continued from `e49df5ca`. The durable lab keeps the final saved trace on screen until the learner proceeds; the trace widget requests an authored prediction before its first step when configured. The lesson player routes an empty embedded assessment to the existing independent learning handoff.
- The actual variables package passed an HTTP route test on migrated PostgreSQL 16 with test identity and preview enabled. It verified Feel, both trace outputs, idempotent replay, session resume, and four unavailable Build submissions that left the saved cursor unchanged. The database-backed repair → retest → mastery → revision test also passed with reviewed-release fixtures. Commands: `python -m pytest -q -rA backend/tests/test_lesson_student_route_postgres.py backend/tests/test_learning_cycle_postgres.py` against an isolated local `bountycode_test` database.
- `python.variables.types.01`, `c.variables.01`, `c.conditionals.01`, and `aptitude.algebra.01` now have seven authored beats and pass per-package semantic validation. They remain in progress. The next groups are the two averages packages and the two calendars packages. The older broader agent run reported a variables output-order expectation that disagrees with the authored runtime outputs `[18, 10]` and `[9, 5]`; the actual HTTP trace assertions confirmed those outputs.
- `npx vitest run src/pages/LessonLab.test.tsx src/pages/LessonPlayer.test.tsx src/components/widgets/ExecutionStepperLab.test.tsx` passed 11 tests. The foundations regression expectation now follows the verified variables trace, and `python.conditionals.if_elif_else.01` declares the skill of its authored prerequisite.
- The variables Build and independent retest still need released content. Browser login/mobile checks and the complete live student path are pending. Complete count remains **0/1,000**.
