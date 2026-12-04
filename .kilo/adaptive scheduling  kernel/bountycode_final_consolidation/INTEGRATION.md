# Integration — one final consolidation, not another architecture replacement

## Repository evidence

At `cf222067`, inspected `engine.py`, `domains.py`, `expansion.py`, `InteractiveLaboratoryPage.tsx`, `StudioBridge.tsx`, `scenario_routes.py`, `studio_workshop.py`, `workshop_store.py`, `router_registry.py`, `feature_flags.py`, `coding.ts`, `compiler.py`, and `code_executor.py`. The earlier 151 engines are registered indirectly through domains/expansion; the frontend explicit family list has duplicates and unsupported IDs. Generated registry eliminates that mismatch. Scenario and workshop stores remain temporary. The laboratory page previously lacked actual completion wiring and rendered an alert for unsupported IDs. Do not bypass canonical lesson completion just by invoking a preview callback.

## Exact merge destinations

1. Start from a clean checkpoint of `plus-work` (report current HEAD and working tree; do not discard existing edits). Inspect differences between repo and this package before copying. Preserve unrelated improvements, existing API prefixes, `identity()` and feature flag, all prior engine semantics.
2. Under `backend/app/services/learning_studio/`:
   - New: `deep_experiments.py`, `journey.py`, `career.py`, `code_practice.py`, `company_lenses.py`, `curriculum.json`.
   - Merge `domains.py` import/registration and dispatch of `deep_experiments` into existing `SPECS`/`META` (retain expansion). Confirm exactly 162 supported model families for this baseline. `engine.py` need not hardcode the new IDs because it consumes `domains.META`.
   - Merge `scenario_runtime.py` and `lessons.json`: retain the original 36 and append the 173 new entries by ID; enforce assisted retry tracking and two-hint cap. The existing 36-lesson tests must be updated to check the expanded inventory, not removed.
   - Merge `workshop_store.py`'s owner-scoped `read` method and preserve existing constructor callables and TTL/capacity/idempotency. `journey` uses the parameterized existing store, not a second grading authority. The package includes reference copies of earlier modules for standalone testing; don't overwrite changes indiscriminately.
3. Copy `integration/curriculum_routes.py` to `backend/app/routes/curriculum_routes.py`. Register exactly once using the same `RouteEntry` conventions as `scenario_routes`:

```
RouteEntry("app.routes.curriculum_routes", "router", "/api/learning-studio/curriculum", ["studio-curriculum"], True),
```

Verify the effective route paths: POST `/api/learning-studio/curriculum/catalog`, `/start`, `/view`, `/action`. Do not double-prefix. Keep `learning_studio` at 0% rollout. The existing flag implementation intentionally denies beta rollouts below 100%; use a test dependency override or an explicitly authorized internal test gate in staging, never a global 100% enable just to inspect the UI.

4. Under `frontend/src/components/learning/studio/`, add `curriculum.js`, `curriculum.css`, `curriculum.d.ts`, `registry.js`, `registry.d.ts`; merge `studio.js`, `studio.css`, `studio.d.ts`, `spatial.js`. Preserve the existing React `StudioBridge` contract and workshop/scenario components. Use `registry_mapping.ts` in the explicit Studio dispatch, not a manually typed list. A non-Studio lesson must remain routed to its real original renderer. This package does not implement the repository's ordinary lesson fallback because its full player wiring has not been runtime-verified.
5. Copy `integration/CurriculumPreview.tsx` to the same frontend Studio directory. Mount it in the existing protected internal-preview route, not as a new primary production navigation. Adapter uses the actual `requestWithRetry` interface and the authenticated existing compiler endpoint. Do not expose private JSON through Vite public assets. If not already installed, resolve Three.js and Anime.js v4 against the current package manager/lockfile. Earlier version targets were `three@0.180.0` and `animejs@4.2.2`; verify actual registry/API resolution and lockfile, not a blind install. Don't remove existing renderers.
6. Copy/adapt tests into repo tests, changing standalone `backend.*` imports to `app.services.learning_studio.*` and preserving test logic. Add `integration/test_curriculum_routes.py` as a repository-only route-contract test; run with existing dependencies. Generate a backend-versus-frontend registry assertion from actual code. Preserve existing CI tests. The local browser test is runnable from this standalone package. Add real repository browser test with actual auth, staging flag grant, real lesson player, all four languages and existing ordinary widgets. Do not label dependency-override auth as a real login test.
7. Run complete repo test suite, typecheck and production build; fix actual failures, don't merely classify new failures as preexisting. Test mobile layout, keyboard controls, animation and WebGL fallback. Report exact commit SHA and logs. Keep all draft assets unpublished and flag disabled.

## Canonical integration boundary

`journey.act` checks expected revision and the store deduplicates mutations; `journey.view` returns sanitized preview data. `activity_done` means that preview activity reached its review phase only. It cannot be forwarded as `onStepComplete(true)` for a scored lesson. The production adapter must resolve versioned TRUSTED+PUBLISHED content to real canonical skill IDs, server-generated encounter/session identities, and the canonical evidence writer. `canonical_skill_id` is null in the draft mapping because no full graph validation was performed. The production planner remains the only global next-action authority. No production mastery/XP/readiness/SRS updates, payment operations, or new canonical tables are present in this package.

Required production exercise: actual PostgreSQL transaction with server-owned lesson/version/skill/encounter; validate revision and idempotency under concurrent requests; canonical grade and evidence writer once in same durable transaction; no XP for exploration/assisted repair; refresh/resume and process restart; correct rollback; prove legacy lessons remain usable. See release gates for remaining requirements. No implementation claim for these unverified production bindings.
