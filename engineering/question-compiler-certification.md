# Question compiler certification

question-compiler-certification.v1 is a read-only evidence pass over every
compiler-applicable row in the materialized correction bank at
backend/app/data/candidates/question_corrections_v1/. It does not write the
question bank, PostgreSQL, MongoDB, routes, UI, trust state, or publication
state.

## Run

From the repository root:

    python backend/app/scripts/run_question_compiler_certification.py --backend-root backend --workers 4 --timeout 10 --output backend/docs/research/question_compiler_certification_v1.json

The command verifies the materialized manifest and every domain-file SHA-256,
selects all compiler-applicable rows, and prints an exact summary. The optional
artifact contains only safe evidence records.

## Evidence contract

Each record is bound to:

- candidate_id and question_id;
- the materialized source question identity;
- payload_sha256 and current_payload_sha256, computed from the exact current
  materialized payload using the canonical release SHA-256 policy.

The existing compiler_contracts normalizer is authoritative for stdin/stdout,
function, and class contracts. No function/class signal is downgraded to
stdin/stdout. The existing recovered-candidate validator's isolated Python
runner and native runner are reused. C, C++, and Java run only when gcc, g++,
or both javac/java are available. Python uses the current interpreter. Missing
runtimes produce pending with native_runtime_unavailable; they never pass.

Scores are derived only from redacted per-case outcomes (passed divided by the
current normalized case count). Executor-provided scores are ignored. Evidence
contains no test input, expected answer, reference solution, stdout, stderr, or
hidden-test value. Every row remains UNVERIFIED, QUARANTINED,
promotion_allowed: false, and release_eligible: false, even when all
executable cases pass.

## Acceptance checks

The focused certification tests cover count reconciliation, current-payload
digest binding, source identity binding, explicit runtime-unavailable pending
behavior, score derivation from case outcomes, hidden-value redaction, and
contract preservation for C/C++/Python/Java. The materialized loader also
asserts the bank count and per-file manifest hashes before any execution
begins.
