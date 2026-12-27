# Question-bank audit

This audit is an evidence-producing, read-only inventory for BountyCode's
versioned question banks. It follows the locked Vision and service-based PRD:
the files are immutable source payloads, the trust pipeline is
`UNVERIFIED → AUTOMATED_CHECKED → HUMAN_REVIEWED → TRUSTED`, and only current
release metadata can authorize serving.

## Scope and ownership

The default source of bank paths is `app.services.question_governance.BANK_OWNERSHIP`.
That is the canonical 17-bank registry owned by `question_store` and
`quiz_service`. It includes trusted runtime files, review candidates, isolated
unverified files, and curated quiz files. `OFFLINE_PIPELINE_ARTIFACTS` is opt-in
because it contains reports and repair evidence as well as historical payloads;
use `--include-offline-artifacts` when that wider evidence inventory is needed.

The audit does not import `question_store`, connect to PostgreSQL or MongoDB,
call an LLM, register a route, or write any question content. It reports source
labels and a conservative `source_release_label_eligible_records` count; that
count is not a serving claim because the live release hash/status/skill gate is
owned by `question_release` plus PostgreSQL metadata.

## Checks

Each JSON list (or `{ "questions": [...] }` envelope) is scanned in 500-record
batches by default. The accepted range is 500–1,000. The report contains:

- exact total, schema-valid, invalid, missing-file, unreadable-file, and batch counts;
- duplicate ID groups and duplicate content-fingerprint groups across all selected banks;
- `normalize_question` failures with the original error message, never silently discarded;
- exact normalization-error frequency counts, in addition to bounded examples;
- Vision-lock required metadata: `source_url`, company (`company` or canonical `companies`),
  `section`, `topic`, and `difficulty`; coding records additionally require
  top-level `expected_output`;
- coding/SQL hidden-test violations: missing or conflicting aliases, missing
  inputs, missing/conflicting expected outputs, invalid case lists, and missing
  SQL schema;
- record trust and serving-status counts, plus declared bank trust counts; and
- bounded, stable issue examples with bank path, record index/number, ID when
  available, finding code, and error message. Payload text, answers, and tests
  are never copied to the report.

Fingerprints hash content-bearing fields through the canonical `digest` helper
after identity, provenance, trust and operational metadata are excluded. This
allows the same content under different IDs or source-bank labels to be
reviewed as a duplicate without making a deletion decision.

## Usage

From the repository root:

```powershell
cd backend
python -m app.scripts.question_bank_audit --pretty
```

To audit a bounded fixture or selected file set:

```powershell
cd backend
python -m app.scripts.question_bank_audit `
  --backend-root . `
  --bank app/data/verified_placement_questions.json `
  --batch-size 500 `
  --max-examples 100 `
  --pretty
```

The CLI prints JSON to stdout and does not provide an output-file option, so it
cannot accidentally overwrite a payload or create a second persistence path.

Focused behavioral tests:

```powershell
python -m pytest backend/tests/test_question_bank_audit.py -q
```

## Safe reconciliation plan

The generated `reconciliation_plan` is advisory and always has
`mode: AUDIT_ONLY`:

1. Freeze the inventory, file hashes, counters, and finding codes as evidence.
2. Repair schema/provenance/metadata only through a reviewed versioned-file
   change, with independent verification evidence.
3. Review every duplicate ID/fingerprint group with an explicit keep/merge/
   quarantine mapping. Do not delete from audit output.
4. Independently run visible/hidden tests and human-review explanations,
   provenance, relevance, and ambiguity before any trust transition.
5. If approved, a separate release operator may reconcile stable IDs and exact
   file hashes with current release metadata. This audit performs no promotion,
   deletion, database write, or question-content migration.

Uncertain records remain quarantined. No LLM output is treated as a grading key,
trust decision, provenance proof, or promotion authority.
