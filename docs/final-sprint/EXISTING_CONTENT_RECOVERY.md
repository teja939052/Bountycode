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

30,324 distinct review IDs: 17,848 primary, 12,476 historical-only. All 15,500 review shortlist slots filled from original existing sources. Recovered five 300-question programming intake packs and two static reasoning banks, with all seven exact Git blob hashes verified. 757 exact-family aliases remain in reserve and 594 conflicting identities are held (including additional skill conflicts). No near-duplicate, canonical skill, compiler, or human review gate is waived.

**Teja — codex/final-teja:** 2,394 exact lesson source tasks; 189 missing canonical skill review tasks; 326 unmatched historical fragment tasks. Of 334 historical fragments, 8 link to one missing skill review candidate. The current cohort still has 171 raw slot shortages: quantitative 158, reasoning 6, verbal 4, OOP 1, interview 2. Reconcile against the existing current outcome contract and Java notebook quality bar, then verify shared visual trace, prediction, diagnosis, repair, independent retest, mindmap/retrieval and persistence. Fragments and duplicate drafts are not completed modules.

**Jagadeesh — codex/final-jagadeesh:** 30,324 unique source-review tasks. Prioritize the 15,500 shortlist, 162 skill gap tasks, 853 source-bound exact-oracle proposed content repairs, 108 schema proposals and 145 embedded assessment families requiring a fresh retest. Review actual answers, hidden cases, canonical skills, purpose, cross-role near-duplicate leakage, company provenance, and privacy. Use existing grade/XP/Today/weekly/OA contracts; never expose grading keys or award mastery from a draft.

### Generate the 140 owner packets

From the repository backend directory, with fresh operator-only output paths outside the checkout:

```sh
python -m scripts.release_preflight --include-unverified --allocation --output /tmp/bountycode-review.json --queue-dir /tmp/bountycode-packets --private-repair-dir /tmp/bountycode-repair-patches
python -m unittest discover -s tests -p test_question_independent_verifier.py
python -m unittest discover -s tests -p test_content_allocation.py
python -m unittest discover -s tests -p test_release_preflight_repairs.py
```

42 focused tests passed. The latest full real-source scan produced and verified 140 packet hashes (2,909 Teja tasks, 30,324 Jagadeesh question tasks plus 162 skill gap tasks), maximum 500 tasks per packet. The preceding repair scan verified 961 private repair patches with matching source and proposed hashes. Do not commit or publish the private output. Missing tranche causes the expected nonzero preflight exit. The full application, server compiler, database, and release gates were not run. Source records were not modified. No release authority is asserted.

### Safe cleanup

Removed only `questions_bank_pre_unification_backup.json` (12,285,697-byte worktree alias), which is byte-identical to the retained `questions_bank_backup.json` (Git blob `438d75a4845ea77bb1f5ad9652290656c5787f20`). Scoped review of 233 scripts, services, docs and workflows found no direct reference to the removed path; default-branch code search also found none. The retained copy is explicitly referenced by the recovery script. The identical blob is preserved in Git, so Git object storage is not reduced. Other distinct banks, module assets, visuals and BountyOps remain untouched until real source selection and dependencies are verified.

## Module-to-question topic coverage — latest checkpoint

The existing allocation now builds a source-hash-bound review crosswalk: exact embedded parent reference → existing canonical skill → separate formative and independent candidate pools. It selects topic breadth before repeat volume and holds conflicting skill identities. Shared skills deliberately connect cross-entry lessons (such as coding OOP and placement OOP). No new bank, release resolver, public DTO or runtime was introduced.

| Actual source review metric | Count |
| --- | ---: |
| Existing lesson rows with both shared skill review pools | 2,394 / 2,394 |
| Lesson rows with both original direct embedded questions shortlisted | 2,176 / 2,394 |
| Direct embedded parent references retained | 4,788 |
| Shortlisted questions with explicit source skill | 4,685 |
| Shortlisted questions with unique source metadata suggestion | 4,850 |
| Shortlisted questions with targeted source-hash-bound C gap suggestion | 5 |
| Shortlisted questions needing unresolved skill review | 5,960 |
| Canonical skills with both review roles | 342 / 504 |
| Canonical skills with both explicit source roles | 319 / 504 |
| Skills missing one or both role pools | 162 |

The five C suggestions refer to exact original item/hash combinations; they close memory-address and file-I/O pool gaps in three registered lesson rows. They are proposals only. A shared skill match is not an exact outcome alignment, reviewed misconception probe, independent retest, or release approval. 218 rows do not have both original direct embedded items shortlisted; use their shared pools for actual per-outcome review, not as automatic replacements. No current lesson row lacks either shared review pool; the 162 role-gap skill IDs are outside this registered lesson set.

Recovered 32 exact Git source files for 604 existing public/private check pairs. 413 match a single planning ID in the current intake but lack a verified source skill, and 191 do not match current planning IDs. Export only IDs, source paths/indexes and hashes, never answers or check prompts. These are separate review references, not additional counted questions.

The report includes `skill_question_review_pools`, lesson-level `question_links`, historical paired check references, and `jagadeesh_skill_gap_review_queue` (packet group prefix `gap_`). The original planning and source labels are unchanged. This is a regenerable operator artifact, not a new runtime registry. Teja uses the source/skill/parent references to integrate the actual notebook/visual/repair journey; Jagadeesh validates source and objective mappings and gates server-owned sessions, hints, grading, fresh independent families, weekly/OA/Today/revision/mastery.

Feature audit on 15,500 selected IDs records source field presence only: hints 10,321; explanation 12,808; misconception material 2,108; provenance 8,926; visible cases 4,542; hidden cases 2,605 (cases are applicable to coding/SQL, not every MCQ). No recognized inline repair or visual-reference field was found in the selected source records. The existing separate visual manifest and repair engine have not been cross-verified in this scan; zero inline fields is not proof those engines/assets are missing. Source presence does not certify correctness or student eligibility.

Real-data checks confirmed 9,540 unique selected skill links, 4,788 direct parent/hash references, all 2,394 source module role pools and all 140 packet hashes. Focused tests: 24 allocation, 10 independent verifier, 8 schema repair. The missing tranche remains an expected incomplete gate. No release, compiler, database, runtime or production change.
