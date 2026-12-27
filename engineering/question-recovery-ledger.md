# Question recovery ledger

The recovery ledger is a deterministic, read-only evidence projection for
question-shaped JSON sources discovered by the existing
`question_bank_reconcile` inventory. It does not register a source, promote a
record, alter a source file, write question content, or access a database.

## Flow

1. Inventory discovers unregistered question-shaped JSON under `app/data` and
   `app/content` and supplies source paths and file SHA-256 values.
2. The ledger loads those sources in bounded batches of 500–1,000 records and
   computes normalization, fingerprints, duplicate groups, and source-order
   keeper decisions in one local pass. The full reconciliation service remains
   the authority for governed-bank issue examples; the recovery ledger avoids
   re-materializing those expensive examples for every batch.
3. `normalize_question` is used only as a validation oracle. Its normalized
   payload is discarded.
4. `content_fingerprint` is used as the stable content identity. The digest is
   emitted, but no content used to calculate it is emitted.
5. The ledger projects one safe row per source record. Every row has
   `publication_decision: QUARANTINE`, including a clean source-order recovery
   candidate. A canonical candidate is only a reviewer-facing source-order
   hint, never a trust or publication decision.

## CLI

Run from `backend` or with the repository root on `PYTHONPATH`:

```text
python -m app.scripts.question_recovery_ledger \
  --backend-root backend \
  --batch-size 500 \
  --batch-selector all \
  --offset 0 \
  --limit 500
```

`--batch-selector` accepts `all`, a zero-based batch index (`N`), a half-open
range (`N:M`), or an inclusive range (`N-M`). `--offset` and `--limit` apply
after that batch selection. Batch size remains constrained to 500–1,000 by the
canonical audit/reconciliation implementation.

## Per-record safety contract

Each row contains only:

- stable source path, zero-based source row, one-based row number, and source
  SHA-256;
- stable ID when the source has a valid string ID;
- content fingerprint;
- normalization result and a deterministic validation error, if any;
- stable-ID/content-fingerprint duplicate status and canonical-candidate flag;
- explicit company tags labeled `unverified`;
- explicit skill, concept, and pattern values with their source field names;
- educational-contract presence booleans only; and
- the fixed `QUARANTINE` publication decision.

The ledger never contains prompts, answer values, options, solutions, grading
cases, or provenance claims. Company tags are source labels only and do not
assert that a question was asked by or belongs to a company. The ledger is
machine-readable JSON and can be written to a separate output file with
`--output`; it never writes to MongoDB, PostgreSQL, the question store, or
question source files.
