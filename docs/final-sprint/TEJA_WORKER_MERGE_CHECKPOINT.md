# Teja Worker integration checkpoint

Base: `feature/final-teja-learning` at `49bea7e3138b99a062b313c373545e5cb7abf561`; worker deliveries pinned to `42949716036075058cdd0f8dd462b92b86c61ba2`. All candidate content remains subject to the existing unpublished/preview and release gates. No approval, bank release or production deployment is asserted.

## Integration

- FORGE: programming source changes, supplementary drafts, pinned review-only checkpoint/catalogue updates and tests.
- ATLAS: DSA, SQL and DBMS source changes, bounded SQL teaching exercises, shared teaching-case labs and audit/tests.
- PRISM: prior 41-lesson preview is retained. The existing notebook and Cresnel lab use a small shared-route dispatcher; PRISM now sends authoritative step/revision preconditions and handles a final `completed` receipt.
- NEXUS: CS, engineering and careers candidate sources, proposed registry and tests.
- CRESNEL: shared runtime, simulation engines, widgets, durable sessions and lesson player changes. Runtime conflicts were reconciled with PRISM's gated resolver, diagnostics and post-attempt public view; no mastery is awarded for formative practice.
- Reconciled 18 ATLAS SQL/DBMS source hashes in the draft-only 400-group checkpoint manifests. The group membership and release status are unchanged; this is not an approval.

## Verification

- Source and base hashes for worker manifest entries checked before applying; overlapping files merged from the exact pinned base. A pre-existing PRISM JSX delimiter and a missing test-facing `validCursor` export were fixed.
- Frontend TypeScript check passed; production build passed; 562 pre-existing and worker Vitest tests passed before the final PRISM revision-precondition change, and directly affected component tests passed afterward. Node test suites: 268 passed.
- Focused Python suite: 111 passed, 461 parameterized executable-language examples deselected because a JDK compiler was unavailable; 41 PRISM package subtests passed. Separate FORGE/ATLAS and safety tests are recorded in the integration work log.
- Real isolated disposable PostgreSQL: Cresnel runtime and reserved-assessment fixture tests passed, plus a seven-stage PRISM lesson: commit, idempotent replay, stale revision rejection, resume, completion, owner check and preview-off gating. Synthetic fixtures are not evidence that released learner content exists or that deployment migrations are ready.

## Known blocker: catalog source review

`tests/test_cognitive_curriculum.py::test_committed_catalogue_and_pinned_sources` correctly fails because ATLAS changed the contents of `kinetic_sql_v2_foundations.json` and `kinetic_dbms_v2_foundations.json` after the cognitive review catalog pinned them. Old hashes are intentionally retained. Its inventory rejects those mappings as `binding_source_drift`; do not update those hashes until the changed lesson-to-component bindings have been reviewed. The changed SQL and DBMS candidates remain in this integration branch so reviewers can compare their content. This failure blocks a clean full suite and production claims.

Additional release blockers: the previously observed live `question_metadata` count was zero; lesson approval manifest was empty; independent assessment supply and all-module diagnosis/repair/retest remain unverified. Physical browser/device, full staging authentication, production migrations, offline recovery and end-to-end learner journeys have not been verified. Recheck live state and use approved release procedures; do not change live data based on this report.

Rollback: revert the integration commit on the integration branch after checking concurrent work; do not force-push or overwrite unrelated branches.
