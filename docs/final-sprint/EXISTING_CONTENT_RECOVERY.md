# Existing content recovery and gap closure

This is a source recovery and operator review handoff, not a second curriculum, question bank, runtime or release attestation. Use the existing canonical sources and shared notebook runtime.

## Verified source recovery

- 2,394 distinct draft lessons across 84 registered lesson-bearing files. All explicit skill IDs passed taxonomy validation; every planning identity is unique. The older Kinetic plan has 2,050 exact source matches (not the newer 2,200-slot contract).
- All 15 readable declared standalone banks are now reconstructed and verified against their original Git blob SHA, including the 31 MB main bank: 17,424 records / 13,060 distinct IDs. One declared path is missing (`tranche_promoted.json`).
- 4,788 distinct embedded lesson choice IDs (2,394 formative and 2,394 assessment), none overlapping the standalone IDs. Combined raw IDs: **17,848**. This is not proof of unique educational items, independent question allocation or release.
- The existing visual manifest lists 10,000 bindings. The eight compressed source packets remain in Git; their packet bytes were not independently validated during this run.

## Concrete repair batch

The existing read-only `scripts.release_preflight` now proposes exact, lossless legacy option/index normalization, numeric-choice conversion, and explicit CS multiple-choice representation. It never modifies raw sources or emits answer keys in shared reports. Explicit private repair output can contain proposed choices and grading data and must stay outside the checkout. Source and proposed payload digests, changed field names and source indexes are recorded.

| Legacy preflight result | Count |
| --- | ---: |
| Structurally valid as-is | 8,610 |
| Structural failures | 8,814 |
| Genuine schema-only proposals | 108 |
| Deterministic content repair proposals (quarantined) | 853 |
| Other structural failures | 7,853 |
| Repeated standalone IDs | 3,699 |
| Exact standalone choice-family collisions | 77 |
| Embedded cross-role exact choice families | 145 |
| Releases authorized by recovery | 0 |

The main bank's 2,173 letter-index records contain literal placeholder choices and all declare option A. 853 now have source-bound exact-oracle content repair proposals; 1,320 remain blocked. Existing solution, test and provenance fields must be reconciled before promotion. The preflight now reports aggregate position concentration, and the lesson release audit identifies and blocks embedded assessment families repeated in formative material. The JSON report contains the 145 affected lesson IDs and per-bank proposal-set hashes. An existing source or structurally valid representation is not an approved question. No content source, metadata, or production database was mutated.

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

## Current allocation and owner split

Locked Final PRD target: **2,200 teaching slots; 7,950 formative and 7,550 independent questions.** The interim 7,500 / 7,000 review shortlist count is exceeded, but neither role is released. Source labels and exact-family separation are review signals, not approval.

| Question group | Formative shortlist / target | Independent shortlist / target |
| --- | ---: | ---: |
| quantitative | 1200 / 1200 | 1200 / 1200 |
| programming ct pseudocode | 1840 / 1840 | 1740 / 1740 |
| dsa | 1650 / 1650 | 1550 / 1550 |
| reasoning | 785 / 785 | 685 / 685 |
| verbal communication | 735 / 735 | 635 / 635 |
| sql dbms | 640 / 640 | 640 / 640 |
| cs career | 1100 / 1100 | 1100 / 1100 |
| **Total** | **7,950 / 7,950** | **7,550 / 7,550** |

30,324 distinct review IDs: 17,848 primary, 12,476 historical-only. All 15,500 review shortlist slots filled from original existing sources. Recovered five 300-question programming intake packs and two static reasoning banks, with all seven exact Git blob hashes verified. 757 exact-family aliases remain in reserve and 292 conflicting identities are held. No near-duplicate, canonical skill, compiler, or human review gate is waived.

**Teja — codex/final-teja:** 2,394 exact lesson source tasks; 189 missing canonical skill review tasks; 326 unmatched historical fragment tasks. Of 334 historical fragments, 8 link to one missing skill review candidate. The current cohort still has 171 raw slot shortages: quantitative 158, reasoning 6, verbal 4, OOP 1, interview 2. Reconcile against the existing current outcome contract and Java notebook quality bar, then verify shared visual trace, prediction, diagnosis, repair, independent retest, mindmap/retrieval and persistence. Fragments and duplicate drafts are not completed modules.

**Jagadeesh — codex/final-jagadeesh:** 30,324 unique source-review tasks. Prioritize the 15,500 shortlist, 853 source-bound exact-oracle proposed content repairs, 108 schema proposals and 145 embedded assessment families requiring a fresh retest. Review actual answers, hidden cases, canonical skills, purpose, cross-role near-duplicate leakage, company provenance, and privacy. Use existing grade/XP/Today/weekly/OA contracts; never expose grading keys or award mastery from a draft.

### Generate the 115 owner packets

From the repository backend directory, with fresh operator-only output paths outside the checkout:

```sh
python -m scripts.release_preflight --include-unverified --allocation --output /tmp/bountycode-review.json --queue-dir /tmp/bountycode-packets --private-repair-dir /tmp/bountycode-repair-patches
python -m unittest discover -s tests -p test_question_independent_verifier.py
python -m unittest discover -s tests -p test_content_allocation.py
python -m unittest discover -s tests -p test_release_preflight_repairs.py
```

37 focused tests passed. Full real-source scan produced and verified 115 packet hashes (2,909 Teja tasks, 30,324 Jagadeesh tasks), maximum 500 tasks per packet, and 961 private repair patches with matching source and proposed hashes. Do not commit or publish the private output. Missing tranche causes the expected nonzero preflight exit. The full application, server compiler, database, and release gates were not run. Source records were not modified. No release authority is asserted.

### Safe cleanup

Removed only `questions_bank_pre_unification_backup.json` (12,285,697-byte worktree alias), which is byte-identical to the retained `questions_bank_backup.json` (Git blob `438d75a4845ea77bb1f5ad9652290656c5787f20`). Scoped review of 233 scripts, services, docs and workflows found no direct reference to the removed path; default-branch code search also found none. The retained copy is explicitly referenced by the recovery script. The identical blob is preserved in Git, so Git object storage is not reduced. Other distinct banks, module assets, visuals and BountyOps remain untouched until real source selection and dependencies are verified.
