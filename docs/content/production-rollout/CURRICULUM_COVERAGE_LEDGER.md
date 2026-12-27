# Curriculum coverage ledger

`CURRICULUM_COVERAGE_LEDGER.json` is a read-only, deterministic evidence index for the current checkout. It joins the canonical versioned lesson-package audit with the registered Kinetic intake and the two historical recovery blobs already used by `backend/scripts/audit_curriculum_reconciliation.py`.

It is not a release manifest and it does not promote content. In particular:

- Versioned packages use `lesson_package.notebook_beat_coverage`, so a seven-beat entry is present only when a package activity declares the canonical instructional intent.
- Draft Kinetic and historical recovery rows are mapped only from explicit source structures. Their states are labeled `draft_declared`, `specified_only`, or `tagged_only`; they are not canonical runtime evidence.
- Compiler, assessment, diagnostic, repair, and browser states for packages are copied from `audit_learning_release`. A missing hash-bound sidecar remains blocked.
- `RELEASE_ELIGIBLE` can only come from the canonical package audit. Every staged or recovery row is `DRAFT_UNPUBLISHED` and contributes zero to the reviewed target.
- Human review is recorded only when the canonical audit finds matching hash-bound approval evidence. Labels, source metadata, and `review_state` do not create approval.

Regenerate from the repository root:

```text
python backend/scripts/build_curriculum_coverage_ledger.py
```

The builder uses the current `HEAD` as provenance and deliberately omits wall-clock timestamps, database writes, trust transitions, answer keys, and publication actions. The generated JSON should be reviewed alongside `CURRICULUM_INVENTORY_RECONCILIATION.json`; neither artifact is an authorization to deploy.
