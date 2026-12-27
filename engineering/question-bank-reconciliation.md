# Question-bank reconciliation manifest

`app.services.question_bank_reconcile` is a deterministic, read-only
projection over the governed source files and the findings from
`question_bank_audit`. It creates review evidence; it is not a release tool.

## Guarantees

- Source question payloads remain in versioned files under `backend/app/data/`
  and `backend/app/content/`. No question content is written to PostgreSQL or
  MongoDB, and the service does not import `question_store` or register a route.
- The manifest is versioned as `question-bank-reconciliation.v1` and records
  exact SHA-256 hashes, record indexes, stable IDs where present, and content
  fingerprints without copying question text, answers, options, or test cases.
- Every processed record gets an explicit `KEEP` or `QUARANTINE` decision.
  `KEEP` means “retain this exact source record as a review candidate”; it
  never means trusted, published, or eligible to serve students.
- Any audit finding quarantines its record. Missing required provenance,
  schema failures, and hidden-test contract failures are surfaced both in the
  per-record findings and in summary counters.
- Duplicate IDs and exact content fingerprints are grouped globally. The first
  source-order occurrence without audit findings is the deterministic keeper;
  other occurrences are quarantined. If one stable ID maps to different
  content fingerprints, every occurrence in that ID group is quarantined.
- Rollback references are `(bank path, source SHA-256, JSON record index)` plus
  the stable ID/content fingerprint when available. The manifest contains no
  replacement payload, so restoring a source file remains an explicit operator
  action.

## Batch selection

The service processes each source file through `question_bank_audit.iter_batches`
with a required batch size from 500 through 1,000. The CLI exposes a stable
global selector over sorted bank paths and source indexes:

```powershell
cd backend
python -m app.scripts.question_bank_reconcile --pretty

# Select one zero-based global batch, or a range.
python -m app.scripts.question_bank_reconcile --batch 3 --batch-size 500
python -m app.scripts.question_bank_reconcile --batch 2:5 --batch-size 750
python -m app.scripts.question_bank_reconcile --batch 2-5 --batch-size 750
```

`N:M` is half-open; `N-M` is inclusive. The default is `all`. The audit and
duplicate decisions still cover the complete selected bank set, so selecting a
batch changes only which record decision rows are emitted, not the decision
policy or source hashes.

The manifest is printed to stdout. `--output PATH` may be used to save the
manifest as a separate evidence artifact; it never overwrites a bank unless an
operator explicitly chooses that path.

## Opt-in source inventory

The default command remains governed by `question_governance.BANK_OWNERSHIP`.
Use inventory mode only when looking for unregistered, potentially recoverable
question sources:

```powershell
cd backend
python -m app.scripts.question_bank_reconcile --inventory --pretty
```

Inventory mode scans only JSON below `app/data/` and `app/content/`. A file
must have a question-bank path signal (for example `questions`, `bank`,
`placement`, `coding`, `dsa`, `aptitude`, `sql`, or `interview`), must not be
under excluded lesson/curriculum/report paths, and must use the existing bank
container shape: a JSON list or an object with a `questions` list. Records are
counted as question-shaped only when they have a non-empty `id`, a prompt/text
alias, and a supported question type. This is shape evidence, not a trust
decision.

The inventory output contains relative source paths, exact SHA-256 hashes,
container/shape labels, and counts only. It never emits question payloads,
answers, options, tests, or record IDs. Every discovered source is marked
`QUARANTINE`; the mode never serves, promotes, rewrites, or registers content.
Lesson packages, curriculum JSON, reports, and other non-bank-shaped files are
not discovered. `--inventory` cannot be combined with `--bank`.

## Decision and trust boundary

This manifest never promotes, deletes, rewrites, or publishes a question. A
later operator workflow must independently review the cited record, verify
visible and hidden expected outputs, confirm provenance, and use the canonical
release path if a trust transition is approved. LLM output is not used as a
grading key, provenance proof, duplicate resolution authority, or promotion
authority.

Focused evidence:

```powershell
python -m pytest backend/tests/test_question_bank_reconcile.py -q
```
