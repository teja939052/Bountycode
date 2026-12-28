# Question release-readiness artifact

`question_release_readiness.v1` is the deterministic hand-off between the
materialized correction bank and final human content review. It is not a
publisher, serving path, database writer, or trust-transition service.

## Run the full bank

From `backend/`:

```powershell
python -m app.scripts.build_question_release_readiness `
  --backend-root . `
  --output docs/research/question_release_readiness_v1.json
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

The full-bank command was run against the committed correction bank and emitted
the temporary artifact with SHA-256
`093be4f04fc02b416edcbecdba66e73fad687f8648f0821fb676bc05c3bb2fae`.

| Measure | Count |
|---|---:|
| Records processed | 10,000 |
| `AUTOMATED_CHECKED` | 0 |
| `UNVERIFIED` | 10,000 |
| Visual gate passed | 10,000 |
| Structural gate passed | 0 |
| Execution gate passed | 0 |
| Mapping gate passed | 0 |
| Compiler gate | 6,407 not applicable; 3,593 failed; 0 passed |
| Provenance records preserved | 10,000 |
| Quarantined / release eligible / promoted | 10,000 / 0 / 0 |

This is the expected safe result for the current bank: the visual requirement
is complete, while current content-bound execution evidence and explicit
canonical mappings are not present in the materialized records. The existing
legacy compiler artifact was loaded only as evidence inventory; its rows lack a
current payload digest and were therefore rejected as stale rather than used
for readiness.
