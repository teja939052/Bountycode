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
| 0 | Baseline inventory and branch isolation | COMPLETE | Branch created from the confirmed checkpoint; existing summary reported 6,389 legacy records |
| 1 | Question schema/deduplication audit | COMPLETE | 17,462 records / 46 batches; 8,648 schema-valid; 8,814 invalid; 3,699 duplicate-ID groups; 7,126 hidden-test contract violations; read-only |
| 2 | Visual trace provenance and playback contract | COMPLETE | Deterministic trace API; focused 9 tests plus adjacent visualization/practice tests |
| 3 | Compiler/function-contract grading | COMPLETE | Strict C/C++/Python/Java contracts; 17 focused tests; timeout/cancellation persistence |
| 4 | Diagnostic → repair → retest intelligence | COMPLETE | Canonical persisted-attempt orchestration; 49 focused/adjacent tests; fresh independent retest gate |
| 5 | Founder/student analytics and offline event durability | COMPLETE | PostgreSQL projections with insufficient-data/privacy states; 3 backend tests and 5 Vitest tests |
| 6 | Integration/runtime verification | PENDING | |

## Baseline observations

- Existing canonical release code requires PostgreSQL release metadata and a
  source-file hash before serving a question.
- Existing question records must be audited before any scale/content claim is
  made; no bulk generated content will be promoted by this branch.
- Runtime proof will be recorded as test output or pasted response bodies, not
  compilation alone.

## Batch 1 evidence

The governed-bank audit is intentionally an audit-only operation. It accessed no
database and mutated no content. It reports `records_missing_required_metadata`
for all 17,462 records because the current source corpus does not carry the
locked provenance fields consistently; those records remain quarantined until a
reviewed reconciliation supplies independent evidence.
