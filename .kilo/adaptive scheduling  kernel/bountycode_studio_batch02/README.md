# BountyCode Learning Studio — Batch 02

Baseline: plus-work commit 289591c0 (source reviewed). This is a tested, additive reference capability bundle, not a production release. It retains Batch 01's six families and adds six pattern families. No external AI or frontend dependency is required for the standalone preview.

## Run

From this directory: `python demo.py`, then open http://127.0.0.1:8767. Run `python -m unittest discover -s tests -v` for the pure-engine and preview-store tests. The preview server binds to loopback only. No actual browser was exercised in the authoring environment.

## New capabilities

- Two pointers: sorted pair search, editable sorted arrays and target, explicit elimination proof, successful/absent pair.
- Fixed sliding window: editable array and k, initial accumulation, outgoing/incoming updates, running and maximum sums; negative-only arrays supported.
- Prefix sum: editable array and inclusive range, cumulative table and range subtraction.
- Hash pair: editable array and target, complement-before-insert, first-index map, duplicate-safe distinct indices.
- Monotonic stack: next strictly greater index, waiting stack and resolved output indices, equal values and unresolved indices.
- Kadane: nonempty maximum subarray, extend/restart decisions, all-negative cases.

Frames are computed from the inputs by executable Python algorithms. The UI displays only the current frame, animates keyed SVG elements, and supports editing, stepping, undo and reset. The shared adaptive session policy selects independent challenges, probes and simpler repairs; this is bounded deterministic teaching, not open-ended dialogue. Some question families test only a subskill (e.g. complement calculation), not full algorithm implementation. No production mastery is awarded. 1,080 unique-prompt original variants are draft only; no company provenance is claimed. They use one initial task format per family with three size/difficulty parameters, not 1,080 distinct concepts. Candidate skill IDs require mapping to the canonical graph.

## Integration: copy exact source, not rewrite

1. Compare the current branch with baseline 289591c0. Copy `backend/patterns.py`, `backend/preview_store.py` into `backend/app/services/learning_studio/`. Merge the small dispatch changes from `backend/engine.py` and hint cap from `backend/session.py`; preserve concurrent edits. Copy `frontend/studio.js` into `frontend/src/components/learning/studio/`. The original CSS and bridge are included for standalone preview; do not overwrite unrelated newer changes.
2. `integration/learning_studio.py` is a concrete replacement for the closed-preview route at `backend/app/routes/learning_studio.py`. It adds owner checks, bounded TTL/capacity, key replay and payload conflict detection, and returns full public view including can_back and independent_successes. It remains single-process memory only. Keep feature rollout at 0%. Confirm actual auth/feature flag contracts and register the router exactly once (the inspected router_registry did not contain learning_studio). Do not double-prefix routes. Do not enable the preview on multiworker deployments.
3. `integration/InteractiveLaboratoryPage.tsx` is an explicit Studio-only adapter. Use it as a separate Studio page or route for matching Studio capabilities. Do NOT replace the generic lesson renderer globally: existing generic simulation engine IDs do not uniquely identify these families. The baseline incorrectly maps join_v1 to insertion sort and programming_state_v1 to stack. Remove those misleading aliases. Use explicit IDs `studio_<family>_v1` for approved preview configurations, with stable transport callbacks. Preview must not call onStepComplete or award mastery. Existing lessons continue using their appropriate renderer. The Studio currently starts a fresh seeded scene, not the lesson's authored simulationParameters; that mapping is a future integration task.
4. Adapt imports in `tests/test_patterns.py` and `tests/test_preview_store.py` to the repository package path. Run existing and new tests, full TypeScript build, authenticated HTTP tests and real browser checks for each family. Test two users, duplicate action, failed action retry, keyboard/reduced motion, negative arrays, duplicate values and narrow mobile layout. Existing `LessonPlayer.tsx` errors are not resolved here.
5. Keep `content/draft_variants.json` outside production serving and public frontend assets. Do not add it to .kilo or publish it as actual interview questions. Use existing intake trust pipeline. Do not ship demo.py. Before paid release, replace PreviewStore with canonical durable PostgreSQL sessions and atomic evidence/encounter/reward integration, versioned trusted content and server-side authorization. No new planner or mastery writer is introduced.

## Verification

See content/verification.txt. 15 unit test methods, including 2,400 randomized algorithm/oracle comparisons and 1,800 new task consistency checks, plus Batch 01 regression checks. Task consistency checks verify grading and projections, not independent human review of every generated prompt. HTTP smoke and JS syntax checks pass. React build, actual browser animation and repository integration remain unverified.
