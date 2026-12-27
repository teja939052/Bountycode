# Offline learning verification evidence — 2026-12-11

Source commit: d59c252a6e9ed3e1106dc31ed000abfe6d283fac.

Actual isolated execution in this session, with source copied from the GitHub connector and verified against the committed Git blob hashes:

| File | Git blob SHA |
| --- | --- |
| backend/app/services/learning_studio/intelligence_policy.py | 67ecb07f86f5bf84d3d427f43dec1a808b170fcf |
| backend/tests/test_learning_intelligence.py | a35df6888d86b9e0c15614a78c5d922395e89a75 |
| frontend/src/components/learning/contrastModel.ts | 915d5a866047f5e40c4ab95a3c91efc5bd5f8606 |
| frontend/src/components/learning/learningBindingIdentity.ts | 3e3504a8b0dca00cbda4c4081474549de203e90a |
| frontend/src/components/learning/transferPracticeModel.ts | dfc9b775fbca18d1645d1370d0cf8b8eac7e4543 |

Python 3.13.5: repository unittest suite, 17 passed, 0 failures.
Node 22.16.0: standalone model harness, 23 passed, 0 failures.
Total: 40 isolated tests passed. The standalone harness is retained with repository-relative imports for reproduction.

Reproduce on a local checkout:
- From backend: python -m unittest discover -s tests -p test_learning_intelligence.py
- From frontend (Node 22.16+): npm run test:learning:offline

These are pure model tests, not the full Vitest component suite, typecheck, production build, browser rendering, PostgreSQL assessment/repair transaction, semantic review, or complete student journey. Full checkout failed because github.com could not resolve in the execution container; dependency installation and isolated PostgreSQL were unavailable. GitHub reported no push workflow runs for the tested commit. No CI triggers were enabled, no paid infrastructure was created, and no release flags were changed.
