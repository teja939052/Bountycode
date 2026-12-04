# BountyCode Learning Studio — Mega Batch 002

## Scope and release boundary

Extends Mega Batch 001 from 38 to 73 bounded teaching families. Adds 35 models, state-driven tables, SVG direction paths, CPU timelines and sales charts, a corrective experiment phase, and an untimed six-question mixed practice mode. The existing array, tree, memory and graph renderers remain intact. This is a closed preview, not a production release or full curriculum. No AI API is required. The mock is original practice, not an actual company OA or a timed exam. SQL examples use fixed queries on isolated SQLite fixtures, not the production PostgreSQL database or arbitrary user SQL.

## Run locally

Python 3.10+; standard library only. From this folder:

```
python demo.py
# http://127.0.0.1:8769
python -m unittest discover -s tests -q
PYTHONPATH=. python tests/http_smoke.py
node --input-type=module --check < frontend/studio.js
```

## Integrate into plus-work (baseline e3af8db0)

1. Compare against the current branch before copying; preserve newer unrelated work. Copy `backend/domains.py`, `backend/mock.py`, `backend/engine.py`, `backend/session.py` into `backend/app/services/learning_studio/`. Keep existing `patterns.py`, `advanced.py`, `guidance.py`, `preview_store.py` unchanged. The included copies support standalone preview. No new route or database migration is needed for this preview. The existing authenticated route returns the complete public view from PreviewStore; preserve ownership, TTL, idempotency, flag and router registration.
2. Copy `frontend/studio.js` and `frontend/studio.css` into `frontend/src/components/learning/studio/`. Merge the explicit family list from `integration/InteractiveLaboratoryPage.tsx`; preserve the stable transport and no-fallback mapping. Do not replace unrelated existing lesson renderers. Do not treat a Studio preview as a scored lesson completion. The current page adapter does not bind authored lesson parameters or completion to canonical runtime; that is a production blocker.
3. Copy `tests/test_domains.py` to `backend/tests/test_studio_domains.py`, adjusting `from backend.*` to `from app.services.learning_studio.*`. Run existing regression suite and new tests. Test frontend build and authenticated browser in a permitted environment. Exercise actual input changes, all renderer types, wrong answer → probe → repair lab → fresh retest, mock review, refresh, cross-user isolation and feature flag. Do not claim browser pass from JS syntax check.
4. Keep `content/` out of serving. Draft variants include private answers, input parameters and explanations. All are UNVERIFIED/UNPUBLISHED, original procedural practice, no company attribution. No promotion without content review. Do not copy demo.py into production.
5. Keep learning_studio flag disabled. No canonical XP/mastery/readiness/evidence writes. Do not introduce a second evidence writer or planner. Durable PostgreSQL session/encounter/attempt ownership, versioned lesson binding, trusted serving, independent code grading, integration with existing Captain Byte and Today/Journey/Practice/Progress, company blueprints and timed mock/interviewer remain separate release gates.

## Behavior

Each new model validates bounded integer parameters and computes intermediate frames and an assessment from those parameters. SQL fixtures actually execute SQL; CPU scheduling executes bounded ready-queue operations; FIFO memory replacement tracks faults; aptitude uses integer or rational arithmetic. Most assessments are numeric, with selected binary/grammar choice formats. Hints are model-specific authored strategies and computed worked explanations, not free-form AI. Difficulty uses bounded parameter ranges; this is not calibrated psychometric difficulty. A failed probe reconstructs the exact probe inputs in a corrective experiment; a fresh different prompt is required for the next domain retest. The preview policy does not infer a student's mental state with certainty. Existing 38 families retain their previous repair policy. Mixed practice withholds per-question feedback until the end, then displays review and topic links. No timer, company claims, canonical grading or persistent evidence.

## Verified locally

25 unittest methods passed (20 prior plus 5 new), including 35 known-answer examples, input validation, repair/retest, mock privacy and scoring, and public DTO checks. Existing task consistency test loops through 73 families × 200 seeds × 3 levels (43,800 generated task checks; not independent oracle checks for every question). HTTP smoke exercised all 73 families and repair/retest and mock flows. JS syntax passed. Browser rendering, TypeScript integration, actual PostgreSQL and full repository regression not verified in this environment.

## Known remaining gaps

Not 4,500–5,000 lessons, not complete curricula. Most new scenes are state tables, with specialized SVGs for selected domains. No full language interpreter, compiler construction exercises, free-form tutor, complete reasoning/verbal/CS coverage, authentic company bank, AI interviewer, production personalization or gamification integration. Generated variants are not unique conceptual objectives. This package is an extension of the existing closed preview, not a replacement for the canonical learning system.
