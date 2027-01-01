# Existing content recovery and gap closure

This is a source recovery and operator review handoff, not a second curriculum, question bank, runtime or release attestation. Use the existing canonical sources and shared notebook runtime.

## Verified source recovery

- 2,394 distinct draft lessons across 84 registered lesson-bearing files. All explicit skill IDs passed taxonomy validation; every planning identity is unique. The older Kinetic plan has 2,050 exact source matches (not the newer 2,200-slot contract).
- All 15 readable declared standalone banks are now reconstructed and verified against their original Git blob SHA, including the 31 MB main bank: 17,424 records / 13,060 distinct IDs. One declared path is missing (`tranche_promoted.json`).
- 4,788 distinct embedded lesson choice IDs (2,394 formative and 2,394 assessment), none overlapping the standalone IDs. Combined raw IDs: **17,848**. This is not proof of unique educational items, independent question allocation or release.
- The existing visual manifest lists 10,000 bindings. The eight compressed source packets remain in Git; their packet bytes were not independently validated during this run.

## Concrete repair batch

The existing read-only `scripts.release_preflight` now proposes exact, lossless legacy option/index normalization, numeric-choice conversion, and explicit CS multiple-choice representation. It never modifies raw sources or emits answer keys. Source and proposed payload digests, changed field names and source indexes are recorded.

| Legacy preflight result | Count |
| --- | ---: |
| Structurally valid as-is | 8,610 |
| Structural failures | 8,814 |
| Reproducible schema repair proposals (subset of failures) | 2,281 |
| Other structural failures | 6,533 |
| Repeated standalone IDs | 3,699 |
| Exact standalone choice-family collisions | 77 |
| Embedded cross-role exact choice families | 145 |
| Releases authorized by recovery | 0 |

The main bank's 2,173 explicit letter-index records all declare option A. Do not treat this as valid independent evidence. The preflight now reports aggregate position concentration, and the lesson release audit identifies and blocks embedded assessment families repeated in formative material. The JSON report contains the 145 affected lesson IDs and per-bank proposal-set hashes. An existing source or structurally valid representation is not an approved question. No content source, metadata, or production database was mutated.

## Continue from a real checkout

From `backend/`:

```sh
python -m scripts.release_preflight --include-unverified --output /tmp/bountycode-question-recovery.json
python -m app.scripts.audit_learning_release --output /tmp/bountycode-lesson-recovery.json
python -m scripts.audit_visual_intake
python -m unittest discover -s tests -p test_release_preflight_repairs.py
python -m pytest -q tests/test_release_preflight.py tests/test_embedded_choice_recovery.py
```

Use a writable operator-only report location (on Windows replace /tmp paths). The question preflight exits nonzero when any bank is missing; use the generated report rather than fabricating a file. The canonical grading/release resolver remains authoritative. Never publish these reports or promote source records based on a proposal.

Teja: reuse the existing exact notebook source registry and reconcile the current 2,200-slot/outcome allocation; close the 145 independent family defects using reviewed fresh questions and integrated repair/retest. Jagadeesh: apply reviewed source-hash-bound corrections through existing operator/grade contracts, reconcile purpose/company/canonical skill, verify execution, privacy and DB evidence. The 15,500 item allocation (7,950 formative / 7,550 independent) is not achieved by raw counts.

## Validation

Eight executable unittest checks passed for the repair proposals, conflicting keys, family collisions, and position concentration. The dependency-free lesson audit functions ran on all 4,788 actual extracted embedded choice rows (145 cross-role family collisions). The full preflight completed across all 15 readable banks; the missing declared path is an intentional incomplete gate. Full app/DB, current owner grading/runtime integration, and the registry-imported lesson tests were not run here; pytest and a full checkout are unavailable.

See `EXISTING_CONTENT_RECOVERY.json` for per-file source hashes, exact repair-set hashes, historical bank candidates and visual packet references.
