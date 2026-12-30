# Question release-readiness artifact

`question_release_readiness.v1` is the deterministic hand-off between the
materialized correction bank and final human content review. It is not a
publisher, serving path, database writer, or trust-transition service.

## Run the full bank

From `backend/`:

```powershell
python -m app.scripts.build_question_release_readiness `
  --backend-root . `
  --compiler-evidence docs/research/question_execution_certification_v2.json `
  --independent-evidence docs/research/question_independent_verification_v1.json `
  --output docs/research/question_release_readiness_v1.json
```

Build deterministic non-compiler evidence first when the versioned artifact is
not already present:

```powershell
python -m app.scripts.run_question_independent_verification `
  --backend-root . `
  --output docs/research/question_independent_verification_v1.json
```

The command refuses to run a partial bank. It verifies the correction-bank
manifest and every domain-file hash, then processes exactly 10,000 materialized
records. The output is written atomically and includes the artifact SHA-256 in
the command response.

## Gate contract

Each record is evaluated against the existing deterministic services:

1. Structural/release-schema evidence has no unresolved content errors or
   quality warnings.
2. Current payload-bound independent correctness/runtime evidence exists, has
   all cases checked and passed, and includes per-case results.
3. The actual question visual resolver returns a non-empty concept-specific
   experience with an engine/adapter and provenance.
4. Canonical skill, domain, concept, pattern, lesson and independent
   assessment-family mappings are explicit and consistent.
5. Coding and SQL questions additionally require current payload-bound,
   contract-preserving compiler evidence. Non-compiler questions mark this
   gate `not_applicable`.

Evidence from an older certification file without a current payload digest is
explicitly rejected as stale. No stdin/stdout downgrade is performed.

## State and safety policy

The only automated state this artifact can classify is `AUTOMATED_CHECKED`.
Every other record is `UNVERIFIED` and `QUARANTINED`. Even an
`AUTOMATED_CHECKED` record remains `QUARANTINED`, `release_eligible: false`,
and `promotion_allowed: false` until a human completes the existing trust
pipeline:

```text
UNVERIFIED → AUTOMATED_CHECKED → HUMAN_REVIEWED → TRUSTED
```

The artifact contains candidate identity, current-content digest, source
provenance, gate summaries, and remediation queues. It deliberately omits
question payloads, answer keys, expected outputs, reference solutions, and
private tests. It uses no LLM, PostgreSQL, MongoDB, or network access.

## Review queues

`remediation_queues.by_gate` groups every blocked candidate by structural,
execution, visual, mapping, or compiler work. `by_reason` gives deterministic
reason codes for batch repair. Counts in `summary` are exact and must reconcile
with `processed`, `status_counts`, `gate_counts`, and the queue lengths.

## Latest bounded run

The full-bank command was rerun against the committed correction bank with
current compiler and bounded deterministic non-compiler evidence. The evidence
artifacts are content-digest bound and contain no answer keys or private tests.

| Measure | Count |
|---|---:|
| Records processed | 10,000 |
| `AUTOMATED_CHECKED` | 0 |
| `UNVERIFIED` | 10,000 |
| Visual gate passed | 10,000 |
| Structural gate passed | 0 |
| Execution gate passed | 1,116 |
| Mapping gate passed | 0 |
| Compiler gate | 6,407 not applicable; 3,593 failed; 0 passed |
| Provenance records preserved | 10,000 |
| Quarantined / release eligible / promoted | 10,000 / 0 / 0 |

This is the expected safe result for the current bank: 1,116 records now have
real bounded deterministic answer evidence, while 8,884 remain blocked and all
10,000 still lack the complete structural/mapping/trust chain. The compiler
artifact currently certifies only the executable Python records available in
the bank; missing C/C++/Java implementations and failed/pending contracts stay
blocked. No record was promoted.

## 2026-12-30 continuation: independent evidence v2

The version 1 report is historical, not a release input. Its permissive
substring recognizers and stored-expected-answer shortcut were replaced with
whole-prompt, exact-rational, bounded grammars. Current records include
candidate identity, content digest, oracle kind and outcome only; neither
declared nor computed option indices are emitted. Previously published v1
history is not erased. Current readiness rejects outdated and replay-mismatched
versioned independent evidence; by default it recomputes v2 on the canonical
bank. The verifier itself is standard-library only and validates the manifest
sidecar, canonical hash, domain files and aggregate hash before processing.

From `backend/`, regenerate the full evidence and compact review summary:

```bash
python -m app.scripts.run_question_independent_verification \
  --output /tmp/question_independent_verification_v2.json \
  --summary-output docs/research/question_independent_verification_v2_summary.json
python -m unittest discover -s tests -p test_question_verifier_production.py -v
# With the normal backend dependencies installed:
python -m app.scripts.build_question_release_readiness \
  --backend-root . \
  --compiler-evidence docs/research/question_execution_certification_v2.json \
  --independent-evidence /tmp/question_independent_verification_v2.json \
  --output /tmp/question_release_readiness_v2.json
```

The full v2 artifact is reproducible rather than checked in; the compact
summary is checked in and carries its exact SHA-256. All 10,000 source records
and hashes are unchanged. Full-bank results:

| Measure | v1 | v2 |
|---|---:|---:|
| Records with computed answer match | 1,116 | 3,752 |
| Blocked independent answer checks | 8,884 | 6,248 |
| Checked answer variants with distinct normalized wording | not measured | 1,117 |
| Released/promoted | 0 | 0 |

2,637 new records matched, 1,115 prior matches retained, and one ambiguous
clock item lost its pass because it does not specify smaller/reflex angle.
Five warmed verifier runs (including payload hashing, excluding file loading)
had median 359 ms for 10,000 candidates in this workspace. This is not a
student compiler or browser benchmark. The complete manifest + evidence
regression passed with 4 unittest methods containing 26 formula/adversarial
subcases; 14 curriculum assertion tests ran directly. Full readiness tests
requiring the application dependency stack could not run here (SQLAlchemy
and pytest absent); no new visual/production/compiler-runtime claim is made.

**Production gate remains closed.** Among 10,000 records, only 6,484 distinct
normalized prompts were found; 4,287 rows participate in wording collisions.
Of 3,752 answer-checked records, 2,882 participate in wording collisions.
Identity correction additionally identifies 902 rows sharing source question
IDs. Curriculum alignment now blocks duplicate wording/source identity,
private records without explicit family identity, and private families shared
with formative material even across groups. The full readiness mapping gate
consumes this alignment report. Neither a computed answer nor a distinct
prompt is sufficient for release: all 3,752 checked records still need time
estimates, progressive hints and explicit canonical mapping; 2,437 need stronger
explanations. The allocation remains 0/5,500 formative and 0/4,500 private.
Prior compiler case matches were not independently sourced expected outputs.
Do not publish, deduce tags, populate private family IDs, or mark human review
from these numbers. Prioritize deduplicating and reviewing the independently
calculated questions, then obtain original, source-backed missing content and
contract-preserving independent C/C++/Python/Java/SQL tests.

## 2026-12-30 continuation: conservative repair and duplicate resolution

The safe repair path was applied to the versioned correction bank and rewrote
3,365 records using only equivalent aliases, explicit numeric time values, and
direct ordered renderings of existing reasoning steps. All 10,000 source
evidence pointers and hashes were preserved; all 10,000 remain
`UNVERIFIED`/`QUARANTINED`.

The connected duplicate resolver found 6,477 representatives from 10,000
records: 6,481 normalized prompt keys, 9,424 source-question identities, 774
overlapping duplicate components, and 3,523 duplicate representatives dropped
from allocation consideration. It never mutates or deletes source content.

The current readiness rerun reports:

| Measure | Count |
|---|---:|
| Records processed | 10,000 |
| Visual gate passed | 10,000 |
| Execution gate passed | 3,752 |
| Structural gate passed | 0 |
| Canonical curriculum allocation | 0 / 5,500 formative; 0 / 4,500 private |
| Compiler gate passed | 0 |
| Automated checked / release eligible | 0 / 0 |

The compiler service now recognizes explicit C/C++/Python/Java solution
matrices and preserves function, class and stdin/stdout contracts. It does not
generate missing implementations or treat a partial matrix as certified.

## Batch 43 — hash-bound question review workbench

The generated queue is now connected to a founder-only review surface rather
than remaining a report artifact. The workbench loads the exact candidate from
the integrity-checked versioned bank and shows the statement, options,
progressive hints, explanation, mappings, visual summary and test-case counts.
Answers, expected outputs and private test payloads are deliberately omitted
from this review projection. Each decision includes the current payload
SHA-256 and authenticated reviewer identity. Hash changes return a conflict,
rejection requires notes, identical retries are idempotent, and decisions are
written atomically to an append-only review artifact.

The route is protected by `require_admin` and is separate from the student
catalog. Approve means “human review evidence recorded” only; it never mutates
trust state, serving state, question files or the database, and cannot bypass
independent correctness, mapping, compiler or release gates. The founder
console now links to `/admin/question-review`.

Evidence: six review-workbench tests, four publication-contract tests, the
publication/release regression suite, and frontend TypeScript checking passed.
Release eligibility remains 0 until deterministic gates pass and real human
review evidence exists for the exact current payloads.
