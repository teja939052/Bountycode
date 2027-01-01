# Existing content recovery

This is a recovery handoff, not a new curriculum, question bank, runtime, or release attestation. Use the existing canonical sources and shared notebook runtime. Do not generate thousands of substitutes.

- Exact inspected snapshot: `b2ba6e9f488a7044c060ab406303412ee9e2b6ce`.
- 2,394 distinct draft lessons in 84 registered lesson-bearing files; 3 additional coverage/plan files examined. Every lesson's explicit skill ID passed the existing taxonomy; planning identities are distinct. 2,394 practice and 2,394 assessment records exist inside these lessons. This is not evidence of independent item families or model bindings.
- 5,648 question source records across 14 declared banks; 4,863 distinct IDs (591 repeated IDs). Do not add overlapping counts to claim 15,500 questions. The 31 MB main bank remains unread in full via connector; one declared path is absent.
- No release is authorized. All recovered lesson rows are UNVERIFIED/UNPUBLISHED.

## Continue from a real checkout

From `backend/` run:

```sh
python -m scripts.release_preflight --include-unverified --output /tmp/bountycode-question-recovery.json
python -m app.scripts.audit_learning_release --output /tmp/bountycode-lesson-recovery.json
python -m pytest -q tests/test_release_preflight.py
````

On Windows replace /tmp paths with a writable local operator-only path. These reports contain source identity/evidence and are not public assets. The full question scan intentionally exits nonzero if any declared bank is missing or unreadable; review the report rather than inventing a replacement. Use existing release tooling and do not alter trust or publish on this basis.

For Teja: use exact source IDs to reuse the existing notebook registry, with compare/predict/repair animation, compiler trace and accessibility. For Jagadeesh: use the existing canonical question store, verified assessment/session contracts, diagnostic and retrieval evidence, and correct duplicate identities by provenance. Both consume the same source IDs and hashes; do not add a parallel bank. Continue in verified batches without changing production until evidence gates pass.

See `EXISTING_CONTENT_RECOVERY.json` for per-file Git blob references and counts. Full app/DB tests were not executed in the connector-only environment. The question preflight was checked using real source modules in a temporary local Python checkout with direct assertions; pytest is unavailable here.

## Preserve question visual assets and alternative banks

The existing Cresnel v2 manifest lists five batches of 2,000 bindings (10,000 total: 4,844 v1 and 5,156 v2). The compressed packets remain in Git; the manifest is not proof that their contents were independently checked here. Run `python -m scripts.audit_visual_intake` against the actual checkout to verify packet/source hashes, identity, and visual shapes before integration. The JSON report also identifies alternative and backup bank blobs; do not count them as unique records or copy them into student-facing storage. Resolve them against the canonical bank using provenance and exact IDs first.
