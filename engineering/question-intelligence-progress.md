# Question Intelligence Production Tracker

Branch: `codex/question-intelligence-production`
Base: `c7646b9298b3dee47daffade1f12d205addcdf65`

This tracker records verified work for the question-to-mastery slice. It does not
authorize database writes to live systems or promotion of unverified content.

## Guardrails

- Question payloads remain versioned files under `backend/app/data/` or
  `backend/app/content/`; PostgreSQL stores release metadata and student state.
- Only the canonical question store/release path may serve trusted questions.
- Deterministic grading owns correctness, readiness, repair transitions, and
  rewards; AI assistance cannot replace those decisions.
- Changes must not overlap the curriculum/lesson ownership of the parallel
  learning session.

## Batch ledger

| Batch | Scope | Status | Evidence |
|---|---|---|---|
| 0 | Baseline inventory and branch isolation | IN PROGRESS | Branch created from the confirmed checkpoint |
| 1 | Question schema/deduplication audit | PENDING | |
| 2 | Visual trace provenance and playback contract | PENDING | |
| 3 | Compiler/function-contract grading | PENDING | |
| 4 | Diagnostic → repair → retest intelligence | PENDING | |
| 5 | Founder/student analytics and offline event durability | PENDING | |
| 6 | Integration/runtime verification | PENDING | |

## Baseline observations

- Existing canonical release code requires PostgreSQL release metadata and a
  source-file hash before serving a question.
- Existing question records must be audited before any scale/content claim is
  made; no bulk generated content will be promoted by this branch.
- Runtime proof will be recorded as test output or pasted response bodies, not
  compilation alone.
