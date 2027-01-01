# Existing content recovery and gap closure

This is a source recovery and operator review handoff, not a second curriculum, question bank, runtime or release attestation. Use the existing canonical sources and shared notebook runtime.

## Verified source recovery

- 2,394 distinct draft lessons across 84 registered lesson-bearing files. All explicit skill IDs passed taxonomy validation; every planning identity is unique. The older Kinetic plan has 2,050 exact source matches (not the newer 2,200-slot contract).
- All 15 readable declared standalone banks are now reconstructed and verified against their original Git blob SHA, including the 31 MB main bank: 17,424 records / 13,060 distinct IDs. One declared path is missing (`tranche_promoted.json`).
- 4,788 distinct embedded lesson choice IDs (2,394 practice and 2,394 end-of-lesson checks; both formative when served by the existing lesson player), none overlapping the standalone IDs. Combined raw IDs: **17,848**. This is not proof of unique educational items, independent question allocation or release.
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

30,324 distinct review IDs: 17,848 primary, 12,476 historical-only. All 15,500 review shortlist slots filled from original existing sources. Recovered five 300-question programming intake packs and two static reasoning banks, with all seven exact Git blob hashes verified. 902 exact-family aliases remain in reserve and 304 conflicting identities are held. No near-duplicate, canonical skill, compiler, or human review gate is waived.

**Teja — codex/final-teja:** 2,394 exact lesson source tasks; 189 missing canonical skill review tasks; 326 unmatched historical fragment tasks. Of 334 historical fragments, 8 link to one missing skill review candidate. The current cohort still has 171 raw slot shortages: quantitative 158, reasoning 6, verbal 4, OOP 1, interview 2. Reconcile against the existing current outcome contract and Java notebook quality bar, then verify shared visual trace, prediction, diagnosis, repair, independent retest, mindmap/retrieval and persistence. Fragments and duplicate drafts are not completed modules.

**Jagadeesh — codex/final-jagadeesh:** 30,324 unique source-review tasks. Prioritize the 15,500 shortlist, 340 skill gap tasks, 853 source-bound exact-oracle proposed content repairs, 108 schema proposals and 145 embedded assessment families requiring a fresh retest. Review actual answers, hidden cases, canonical skills, purpose, cross-role near-duplicate leakage, company provenance, and privacy. Use existing grade/XP/Today/weekly/OA contracts; never expose grading keys or award mastery from a draft.

### Generate the 141 owner packets

From the repository backend directory, with fresh operator-only output paths outside the checkout:

```sh
python -m scripts.release_preflight --include-unverified --allocation --output /tmp/bountycode-review.json --queue-dir /tmp/bountycode-packets --private-repair-dir /tmp/bountycode-repair-patches
python -m unittest discover -s tests -p test_question_independent_verifier.py
python -m unittest discover -s tests -p test_content_allocation.py
python -m unittest discover -s tests -p test_release_preflight_repairs.py
```

46 focused tests passed. The latest full real-source scan produced and verified 141 packet hashes (2,909 Teja tasks, 30,324 Jagadeesh question tasks plus 340 skill gap tasks), maximum 500 tasks per packet. The preceding repair scan verified 961 private repair patches with matching source and proposed hashes. Do not commit or publish the private output. Missing tranche causes the expected nonzero preflight exit. The full application, server compiler, database, and release gates were not run. Source records were not modified. No release authority is asserted.

### Safe cleanup

Removed only `questions_bank_pre_unification_backup.json` (12,285,697-byte worktree alias), which is byte-identical to the retained `questions_bank_backup.json` (Git blob `438d75a4845ea77bb1f5ad9652290656c5787f20`). Scoped review of 233 scripts, services, docs and workflows found no direct reference to the removed path; default-branch code search also found none. The retained copy is explicitly referenced by the recovery script. The identical blob is preserved in Git, so Git object storage is not reduced. Other distinct banks, module assets, visuals and BountyOps remain untouched until real source selection and dependencies are verified.

## Connected learner journey — actual source and engine verification

Pinned Teja `8088fac6f8d479303d3a06ae8bf8db12a037d8fb`, Jagadeesh `fa74af73c5f697b5d3ca02a3710c0eff2efbd528`, recovery `46dcee0302ed93edaafc45185ec2162fb546c6c8`. Verified the real lesson registry/adapter/public projection (108 exact Python source blobs reconstructed; Kinetic source files unchanged across recovery and Teja). The separate Teja Java fix is `54ef3e6a97311809efadbadfe829cf173afc3e14`. The current player calls the end-of-lesson assessment as a **formative check**; the read-only learning-context service exposes independent assessment availability only for a released lesson and an installed skill. The existing source pool report must not mislabel an exposed check as independent. This supersedes the earlier 2,394 dual-role coverage claim.

| Actual full-registry source projection | Count |
|---|---:|
| Registered lesson slugs audited | 2,567 |
| Real public lesson projection succeeded | 2,517 |
| Legacy world lessons rejected by adapter | 50 |
| Valid unique public step IDs and no structured private grading fields | 2,517 |
| Source worked example replay | 1,441 |
| Two or more authored teaching case variants | 831 |
| Multilanguage comparison material | 475 |
| Prediction step, replay or case input contract (union) | 2,326 |
| Explicit interactive-step structure | 92 |
| Formative quiz steps present | 2,461 |
| Formative quiz steps with hints | 2,426 |
| Embedded formative check present | 2,517 |
| Transfer step present | 2,414 |
| Inline SRS cards present | 0 |
| Production gate open / fully verified journey | 0 / 0 |

No automatic mastery or release credit follows from source projection. The source audit now writes per-lesson `journey_projection` fields and explicit NOT_EXECUTED / REQUIRES_AUTHENTICATED_EVIDENCE statuses. The 50 legacy world lessons lack compatible teaching content; 131 invalid/missing skill IDs, 150 spec-only activities, 146 assessment/practice family reuse rows, 795 cross-lesson prompt reuse findings and other existing gates remain. SRS uses backend state; zero inline cards does not prove no SRS implementation.

### Corrected role allocation

The 4,788 embedded questions are formative-exposed. They cannot be selected for independent review, even when authored as `assessment`. Exact family collision guards continue to protect external reserved candidates. A fresh full allocation still fills the 7,950 / 7,550 review budgets from existing sources, with zero embedded identities in the independent shortlist.

| Actual corrected review metric | Count |
|---|---:|
| Existing lessons with formative pool | 2,394 |
| Existing lessons with both separate pools | 1,226 |
| Existing lessons missing distinct independent pool | 1,168 |
| Existing lessons with practice and formative check shortlisted | 2,227 |
| Selected source-backed skill links or suggestions | 9,631 |
| Selected unresolved skills | 5,869 |
| Canonical skills with both roles | 164 / 504 |
| Canonical skills with both explicit-source roles | 83 / 504 |
| Canonical skill role-gap tasks | 340 |

604 historical public/private check pairs remain separate review references (413 planning match without confirmed skill, 191 unmatched). No private values in packets. Exact objective, independent grade/eligibility and human review still required. Existing visual/repair bindings are not certified merely by a source field. Source feature presence among selected 15,500: hints 10,371; explanations 12,845; misconception material 2,087; provenance 8,806; visible case material 4,462; hidden case material 2,522. Inline repair and visual references recognized by scanner: 0; separate assets/engines remain outside this scan.

### Teja and Jagadeesh runtime verification

- Teja 100-row cohort: exact source hashes and public projections verified 100/100. 33 exact interactive-model ledger bindings, 67 unbound. Every one of the 100 still has all six scene/formative/independent/diagnosis-repair-retest/retrieval/release cells UNVERIFIED.
- Shared-model test suite: reproduced native Java OOP source-file launch failure, repaired Main-first source order on Teja's branch, retained separate top-level Account and private-access compile rejection, and ran **207/207** Node tests (native Java and SQLite included). No browser test or full build in this source-only environment.
- Jagadeesh's current actual server-owned assessment/reservation, family-bound cognitive repair protocol, Today/study horizon, and read-only lesson context routes exist. Teja's dedicated assessment and repair routes use those contracts; the generic StudentExperience adapter still marks unsupported adaptive interview, general submission and coaching unavailable. Source inspection is not authenticated API/DB verification. No live data or production change.
- 46 focused backend unittest checks (24 allocation, 10 verifier, 8 schema repair, 4 lesson projection/family). Full 2,567-row actual source audit ran with 0 release candidates. 141 packet hashes verified. No full end-to-end learner journey certified, and no new approval, runtime registry, or bank.

Generate the updated per-lesson audit with `python -m app.scripts.audit_learning_release --output /tmp/bountycode-journey-review.json` from backend. Review the generated operator files in the established owner lanes. The next release work is distinct independent supply for the 1,168 lesson rows, the actual objective-level compare/prediction/probe/repair/fresh retest/retrieval journey, and real authenticated persistence/browser tests. Do not promote source draft coverage or former embedded-check counts into independent evidence.

## Latest content lock: company and topic coverage

Supersedes earlier allocation count snapshots above, not the actual journey source audit. The PRD budgets remain **2,200 slots, 7,950 formative and 7,550 independent**. No new question generation. Twelve existing, exact Git-blob-verified intake packs (2,950 rows) are included in the source review; the review inventory is now **33,271 distinct IDs**, 15,500 selected. One question ID is reused across company, topic and learning views, never copied for each company.

| Topic group | Selected | Skill review link | Source topic label |
|---|---:|---:|---:|
| quantitative | 2400 | 1387 | 1934 |
| reasoning | 1470 | 1274 | 1114 |
| cs_career | 2200 | 881 | 586 |
| verbal_communication | 1370 | 645 | 1196 |
| dsa | 3200 | 3200 | 2317 |
| programming_ct_pseudocode | 3580 | 2419 | 1532 |
| sql_dbms | 1280 | 395 | 915 |

10,336 selected IDs have a skill review link (not confirmed mapping); 914 lack both a source topic label and a skill link. 172/504 canonical skills have both separate review roles; **332 skill-role gaps remain**. 1,279/2,394 existing lesson rows have both separate skill review pools; 1,115 lack independent supply. All 4,788 embedded questions remain excluded from the independent shortlist.

### Company lenses (review only)

Source-tagged means an explicit label in existing material, not verified employer provenance. Skill-pattern means a match to existing configured blueprint skills, not a company-authored question. Counts overlap between lenses. No duplicate question IDs, no inferred company origin, no publication. 3,560 selected IDs have at least one recognized source company tag.

| Company | Blueprint | Source F | Source I | Pattern F | Pattern I |
|---|---|---:|---:|---:|---:|
| TCS NQT | configured_unverified | 1032 | 1244 | 6113 | 3890 |
| Accenture | configured_unverified | 260 | 448 | 5239 | 3721 |
| Infosys | configured_unverified | 948 | 935 | 5767 | 3591 |
| Wipro NLTH | configured_unverified | 773 | 784 | 5239 | 3721 |
| Capgemini | configured_unverified | 161 | 168 | 5239 | 3721 |
| IBM | configured_unverified | 0 | 0 | 5239 | 3721 |
| Cognizant | blueprint_pending | 307 | 240 | 0 | 0 |
| HCLTech | blueprint_pending | 0 | 0 | 0 | 0 |
| Tech Mahindra | blueprint_pending | 0 | 0 | 0 | 0 |
| LTIMindtree | blueprint_pending | 70 | 65 | 0 | 0 |
| Deloitte | blueprint_pending | 0 | 0 | 0 | 0 |
| CGI | blueprint_pending | 0 | 0 | 0 | 0 |
| Mphasis | blueprint_pending | 0 | 0 | 0 | 0 |
| Hexaware | blueprint_pending | 0 | 0 | 0 | 0 |
| Persistent | blueprint_pending | 0 | 0 | 0 | 0 |
| Virtusa | blueprint_pending | 0 | 0 | 0 | 0 |
| NTT DATA | blueprint_pending | 0 | 0 | 0 | 0 |
| DXC | blueprint_pending | 0 | 0 | 0 | 0 |
| Coforge | blueprint_pending | 0 | 0 | 0 | 0 |
| Genpact | blueprint_pending | 0 | 0 | 0 | 0 |

Six configured, unverified blueprints; fourteen pending. Thirteen companies lack selected source-tagged questions. Shared pattern counts are **not** evidence of exam readiness. Jagadeesh must review the source/role/round/provenance and blueprint before company-specific mock OA assembly. Teja uses the same question IDs and skill links for topic discovery, module follow-through, practice, repair and retrieval, and does not create separate company banks. Keep company preparation and general practice distinct in UI; independently assessed evidence remains server-owned.

Latest owner packet run: 148 SHA-256 verified packets, 2,909 Teja tasks, 33,271 Jagadeesh question tasks + 332 gap tasks. 27 focused allocation tests passed. Full real-source scan and packet hash/length verification completed, no full runtime/app/DB/release gate. Private generated packets remain outside Git.

Cleanup: removed the 25,031-byte `backend/app/data/served_quarantine.backup.pre_verify_backlog.json` exact alias of the retained `backend/app/data/served_quarantine.json` (blob `b414fb3b79377abb37a694f45478326883a4921b`). No direct path reference found in reconstructed source or default-branch search. Historical unique intake and visual assets retained; no Git object storage saving claimed. Do not delete unmatched sources or create another canonical bank.
