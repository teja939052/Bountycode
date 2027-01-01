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

## Final allocation and owner split

The locked Final PRD §3/J1 target remains **2,200 teaching slots; 7,950 formative and 7,550 independent questions**. Do not count drafts, archived records, or a group label as completion. A fresh operator scan now generates the two existing-owner queues, with no overlapping task identities, source IDs, hashes and explicit holds. The 170 extra archive files were verified against their original Git blobs (164 topic/expanded files and six additional JSON/static Python sources). Python bank assignments are parsed as literals; no historical code is executed. The nonliteral behavioral bank remains preserved, not evaluated.

| PRD question group | Formative | Independent | Primary candidate IDs | Additional historical-only IDs |
| --- | ---: | ---: | ---: | ---: |
| Quantitative | 1,200 | 1,200 | 1,935 | 1,020 |
| Programming / CT / pseudocode | 1,840 | 1,740 | 1,880 | 215 |
| DSA | 1,650 | 1,550 | 956 | 370 |
| Reasoning | 785 | 685 | 1,073 | 471 |
| Verbal / communication | 735 | 635 | 525 | 1,316 |
| SQL / DBMS | 640 | 640 | 1,335 | 180 |
| CS / career | 1,100 | 1,100 | 1,308 | 4,578 |

There are **26,767 unique review IDs**, of which 17,848 are primary standalone/embedded IDs and 8,919 historical-only IDs. Another **9,449 coding IDs** have unresolved programming/DSA allocation. The 3,359 raw count shortfall across programming and DSA could be supplied from that pool only after exact skill and purpose review. CS/career archival volume is heavily interview-oriented and is not proof of OS/OOP/CN depth. Only 2,404 identities currently declare independent candidate intent, 3,176 formative candidate intent, and 21,187 remain purpose-unassigned. No independent gate can be satisfied by raw totals.

**Teja `codex/final-teja`:** 2,394 exact lesson source tasks. Prioritize the raw-count cohort shortages: quantitative 158, reasoning 6, verbal 4, OOP 1, interview 2. The 196 shared-programming drafts and other cohort surpluses remain cross-coverage candidates, not automatic replacements. 315/504 canonical skills have explicit lesson source IDs; review the 189 absent exact mappings and all current design outcomes, retaining the unique notebook behaviors, visual engine and connected repair/retest/revision flow. Use the existing design workpack exporter for actual choreography, not wholesale new lesson generation.

**Jagadeesh `codex/final-jagadeesh`:** one deduplicated source-review task per 26,767 candidate IDs, with duplicate occurrences and historical-only intake held, not counted as released. Triage by the seven target groups, exact skills, purpose and independent family separation, then close correctness, compiler/SQL, hidden cases, hints, grading, persistence and Today/weekly/OA/company evidence. A raw source label is not company provenance.

### Generate the 77 owner packets

From the repository `backend/` directory:

```sh
python -m scripts.release_preflight --include-unverified --allocation --output ../content-review.json --queue-dir ../content-review-packets
```

Choose a new writable packet directory for each run. One JSONL packet contains at most 500 tasks; `index.json` contains per-packet counts and SHA-256 hashes. The generated reports/packets must remain operator-only, not committed or served to students. The full run generated and verified 77 packets, 2,394 Teja rows and 26,767 Jagadeesh rows. The absent declared tranche still causes the expected nonzero preflight exit after reports are written. Review the outputs rather than fabricating the missing file. All 10 allocation and 8 schema-repair unittest checks passed. Full application/DB release tests remain unexecuted.

### Safe cleanup

Removed only `questions_bank_pre_unification_backup.json` (12,285,697-byte worktree alias), which is byte-identical to the retained `questions_bank_backup.json` (Git blob `438d75a4845ea77bb1f5ad9652290656c5787f20`). Scoped review of 233 scripts, services, docs and workflows found no direct reference to the removed path; default-branch code search also found none. The retained copy is explicitly referenced by the recovery script. The identical blob is preserved in Git, so Git object storage is not reduced. Other distinct banks, module assets, visuals and BountyOps remain untouched until real source selection and dependencies are verified.
