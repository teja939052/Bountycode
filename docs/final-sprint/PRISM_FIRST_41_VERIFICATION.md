# PRISM first 41 — notebook/intelligence integration verification

Checkpoint: PRISM preview branch, not a production release.

## Implementation
- Pinned Java notebook palette, paper/ink typography, sequential seven-beat stage rail, responsive two-column lesson workspace, visible saved progression and shared Cresnel guide.
- Existing shared VisualReplay, including its playback/scrubbing and accessible graphical primitives; 287 server views projected to 855 frames. Contrast labels use the shared replay's optional alternate label, not a duplicate player.
- All previously reflection-only stages now have evidence projections (94). Text selection uses exact server-validated source character offsets; this verifies literal evidence selection, not semantic entailment or assessment correctness.
- The percentage Predict activity uses the existing exact percentage model to check a numerical prediction, probe a competing base-vs-arithmetic hypothesis, reveal a repair hint, and compare a different formative scenario. It never creates independent evidence, mastery, or a resolved repair mission. Other PRISM skills do not have verified diagnostic probes/repair retests yet.
- Completion uses the actual shared LessonLearningHandoff and canonical read-only learning context and NextMission. Preview route remains gated; no reserved independent question offered on unreleased content.
- No new question bank, official grader, planner, skill or reward writer; no live writes.

## Verification
- Focused Python unittest suite: 14 passing tests; actual source subset, 41 packages, 287 stage actions and exact-offset checks, percentage probe/repair/fresh-practice path. Compile succeeded.
- Node 24 ran actual TypeScript projection across all 287 server views; 855 nonempty frames with unique cell labels, supported layout, and string values. This is not a UI render, frontend typecheck or end-to-end journey. Vitest regression source added; not run locally because dependencies/full checkout unavailable.
- Connected Supabase SELECT-only audit: question_metadata contains 0 rows. 470 skills total, 30 of the 34 distinct PRISM skill IDs active. Exact missing skills: aptitude.ages, aptitude.geometry, aptitude.ratio_proportion, aptitude.simplification. Repository lesson_approvals.json has zero approvals.
- Per-package source hashes and review blockers in PRISM_FIRST_41_RELEASE_LEDGER.json.

## Production GO: NO
0/41 released. Real independent acquisition, distinct diagnostic probe/repair/retest, retention and mastery cannot be verified with no authorized question metadata. The PRD forbids LLM-generated canonical bank grading keys or fabricated human approval. A human reviewer must review the existing source items, assign source-bound release metadata with the canonical operator, and review the 41 lessons. Install the four missing skills through the established migration/operator after review; do not guess aliases.
The full React build, browser at mobile/desktop, authenticated staging Postgres journeys, release revocation, idempotence and evidence/reward tests remain not run. These require a full checkout and staging environment plus reviewed release fixtures. No DB changes, no production deployment. Roll back by reverting this checkpoint on the isolated branch.
