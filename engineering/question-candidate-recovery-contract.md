# Question-candidate recovery contract

This note defines the review boundary for
`app.services.question_candidate_recovery.recover_candidate_bank`. It does not
authorize a new serving path, a trust transition, or a database write. The
candidate service is currently an untracked worktree addition and remains
review-only; the existing read-only recovery ledger is still the evidence
authority.

## Existing contracts that remain authoritative

- `app.services.question_release.resolve_release` serves only when live
  metadata is `TRUSTED`, `PUBLISHED`, active, hash-bound, and normalized. A
  source label such as `verified`, `human_reviewed`, or `UNVERIFIED` is not a
  release decision.
- `app.services.question_release.normalize_question` validates an unambiguous
  question shape and never invents a grading key, hidden expected output, or
  other missing contract.
- `app.services.question_recovery_ledger` is a read-only, metadata-only
  evidence projection. Its source path, source row, file hash and content
  fingerprint are rollback evidence; its `KEEP`/canonical-candidate hint is
  never publication authority. Every ledger row is `QUARANTINE`.
- `app.services.compiler_contracts` is the compiler contract authority for
  `c`, `cpp`, `python`, and `java`. The browser compiler documentation says
  that four-language browser certification is still separate evidence; a
  declared language or a normalized contract is not proof that a runtime is
  available.

## Candidate-bank invariants

The service should return a `candidates` selection of full source records plus
safe review metadata. (`questions` is tolerated by the contract test only as a
temporary compatibility spelling because the untracked launcher currently
expects it.) Each selected record must satisfy all of these rules:

1. It remains non-serving: `trust_status == "UNVERIFIED"`,
   `serving_status` is `"UNPUBLISHED"` or `"QUARANTINED"`, the payload's
   `is_active is False`, and `release_eligible is False`. Passing the
   resolver's schema is not enough. The candidate payload, with metadata
   derived from its own untrusted state, must return `None` from
   `resolve_release`.
2. `source_evidence` preserves a stable rollback reference:
   `source_file_sha256` plus a `record` containing the source `path`, zero-based
   `record_index`, and `content_fingerprint`; `occurrences` retains duplicate
   source references. Its `provenance` object is explicitly
   `{"status": "UNVERIFIED", "promotion_allowed": False}`. Source tags or
   URLs can be reviewed as evidence, but they must not be rewritten into a
   trusted company/provenance claim.
3. Every selected record has a validated `canonical_skill_id`, its matching
   `domain`, and a `mapping` containing the same skill and domain plus the
   non-empty `mapping_source` and an empty `mapping_conflicts` list. Missing or
   ambiguous mapping excludes the record; the recovery service must not guess a
   skill.
4. `runtime_availability` has exactly four entries: `c`, `cpp`, `python`, and
   `java`. Each entry contains boolean `contract_declared`,
   `reference_evidence`, `runtime_evidence`, and `available`, plus a non-empty
   `reason`. `available` is true only when all three evidence booleans are
   true. A supported compiler contract, source-language tag, or reference
   solution alone cannot be reported as runtime availability.

The focused test file
`backend/tests/test_question_candidate_recovery_contract.py` exercises these
invariants against the real service when it exists. It deliberately uses no
fake question payloads, broad mocks, or alternate release implementation.

## Current implementation gap

The current untracked implementation returns a `candidates` collection with a
`mapping` object and a quarantined payload. It does not yet emit the
`runtime_availability` object required above, and its launcher expects a
`questions` key. Those are contract gaps, not reasons to promote a candidate.
The test therefore fails on the missing evidence when run against the current
implementation; it does not manufacture an implementation or claim runtime
availability. Wiring a new serving path or promoting candidates is outside
this review-only change.
