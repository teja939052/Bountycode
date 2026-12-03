# Experience gap closure — review branch, not release

Baseline: plus-work 97c227743935d71b04044591818892d8090b46ab.
This branch contains actual source changes. Do not merge into main or plus-work until the following gates pass.

## Implemented changes (static review, not integrated verification)

- Today: validated budget query, no six-task truncation, correct accounting, actual content identity, proposal status, no mastery-derived mission completion.
- Preferences: use the existing AcademyLearnerProfile model, authenticated upsert, actual company IDs, role, assessment/placement dates, daily minutes and weekly capacity. No new profile table.
- Trust: explicit TRUSTED and PUBLISHED plus version required for the new catalog and planner; duplicate question IDs rejected. No promotion of intake drafts. Missing bindings result in no eligible activities.
- Mastery: read canonical level_N instead of converting BKT. Company weights must be explicitly reviewed and skill-keyed.
- UI: remove duplicate /prepare, route Today to real budget endpoint and lesson links, mount preference editor. Unfinished workspace areas route to existing pages; these are not validated.
- Runtime: fix eager attribute default evaluation, persist simulation state, do not count exploration as scored retries, lock session row, compare replay payload, require submission ID for scored activity, normalize score, use stable assessment session ID, rollback on failed evidence write.
- Lesson public responses: strip nested answer fields; await async graders; block legacy client score completion.
- Questions: replace invalid SQLAlchemy selection of Pydantic CuratedQuestion with read-only released file catalog.
- Interviews: remove invalid import and duplicate unowned in-memory routes; owned history/result reads only. Start/answer disabled until durable reviewed turn storage exists.
- Readiness: correct package function call, do not fill five evidence dimensions with one BKT value. Missing evidence is unknown.
- Repair: remove generic skill-pass completion hook; explicit repair/retest binding still required.
- API client: invalidate cached responses on auth change and writes; refresh retry headers.

## Verification

Eight pure question-catalog tests passed locally against a copy of the new helper. The branch includes additional regression tests in backend/tests/test_experience_gap_closure.py. They have not been run against the complete repository here. Baseline CI #981 failed; review-branch CI has also failed. No live PostgreSQL, browser or full build verification was performed. Do not treat syntax, source inspection or prior package test counts as a release pass.

## Remaining release blockers

1. Run full backend import/startup, route uniqueness, migration and regression suite. Fix CI before merge.
2. Verify AcademyLearnerProfile table exists in deployed schema; test upsert and subsequent planner read for two users. Profile supports daily minutes + weekly days, not a distinct budget per weekday.
3. Connect durable daily mission records and actual activity/obligation IDs. Current Today is a proposal; budget override is temporary. No fabricated progress.
4. Connect a released lesson/question catalog with verified canonical skill and version mappings. Existing legacy labels and draft lessons cannot be automatically promoted. Connect actual practice, review, repair, mock and interview candidates only after their launch/grading bindings exist.
5. Complete one canonical lesson session API with owned current-step DTO, server grading, hint accounting, durable revisions, and content-version pinning. The runtime changes need PostgreSQL concurrency and rollback tests. Legacy score completion returns 409 intentionally.
6. Complete real assessment and interview session lifecycle, timer, question ownership, idempotency, answer persistence and results. Interview start/answer return 503 intentionally; old unowned in-memory routes are removed.
7. Connect contextual coaching to authenticated server session context, actual mistakes and safe simulation views.
8. Collect separate mastery, assessment, transfer, retention and consistency evidence; review company blueprints. Readiness remains unknown until those gates pass.
9. Wire remaining workspace pages to actual APIs and verify the entire browser journey, including refresh, retry, cross-user isolation and mobile layout.
10. Human review the 23 intake lessons and all question content. No trust promotion from this branch.

The changes deliberately fail closed instead of claiming success for unsupported features. Some legacy flows may be unavailable until their replacement is connected. This is a review checkpoint, not a complete production product.
