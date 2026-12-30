# Teja content baseline — T00

**Baseline:** `feature/final-sprint-teja`, Git commit `f5379f8ad1cfc0542e52cd5474178c4ba04e7d2d`. **Status:** inventory audited; release blocked. PRD authority: current main commit `42949716036075058cdd0f8dd462b92b86c61ba2`, v1.5 (1,359 named model targets, 2,200 teaching slots, 15,500 question items; 7,950 formative and 7,550 private independent). The PRD is not present at this Teja baseline; coordinate the shared baseline update with Jagadeesh rather than copying/altering contracts. The original Java notebook blob on this branch is the pinned `f979bf996579f291968d8d9cf2b37ead097a6415`.

## Scope and reproducibility

The main audit ran using Python 3 in the isolated checkout at the above base SHA, with `PYTHONDONTWRITEBYTECODE=1`. The following commands were run from `backend/` and completed (exit 0). Only frontend changes were present in the isolated checkout; `git status --short -- backend` returned empty. No source question or lesson payload was edited; no database/release/publishing operation was performed.

```sh
python -c "from app.content.curriculum.kinetic_intake import load_kinetic_intake,DRAFT_FILES; from collections import Counter; r=load_kinetic_intake(); print(len(DRAFT_FILES),len(r),Counter((x.get('trust_status'),x.get('publication_status')) for x in r.values()))"
python -c "from app.scripts.audit_learning_release import audit_versioned_packages; d=audit_versioned_packages(); print({k:v for k,v in d.items() if k in ('package_files','unique_lesson_ids','schema_valid','canonical_contract_valid','automated_checks_clear','human_reviewed','release_eligible','blockers','findings','acceptance_counts','acceptance_state_counts')}); print(d['deterministic_engine_smoke']['package_state_counts'],d['deterministic_engine_smoke']['activity_state_counts'],d['deterministic_engine_smoke']['passed_check_counts'])"
python -c "from app.services.question_bank_audit import audit_question_banks; r=audit_question_banks(max_examples=0); print(r['summary']); print(r['issue_counts']); print(r['schema_error_counts'])"
```

Read-only Git tree and approval inspection also confirmed 553 package-directory files, 618 intake-directory files, 79 candidate-directory files, 69 legacy lesson-directory files, 7 question-directory files; these are file counts with overlapping scope, not counts of unique lessons/questions. No generated `backend/app/data/drafts/lesson_packages/` files exist at the audited commit. Both `backend/app/data/releases/lesson_approvals.json` and `public_content_approvals.json` contain empty approvals arrays. Historical rollout documents under `docs/content/production-rollout/` are useful prior evidence, but their older counts and commit stamps are not treated as current.

A preliminary audit of the separate existing D: worktree at the same HEAD found pre-existing modified aptitude packages and obtained subtly different lesson results (512 content-complete, 500 hint findings, 65 declared-engine package passes). Those are working-tree figures, **not** pinned-baseline figures. The isolated baseline below supersedes them. Preserve those edits for their owner.

## Lesson package inventory

| Metric | Observed / denominator | Meaning |
|---|---:|---|
| Versioned packages / unique lesson IDs | 553 / 553 | Existing reusable authored assets |
| Schema valid | 553 / 553 | Structural validation only |
| Canonical contract valid / automated checks clear | 520 / 553 | Existing static contract, not proof of independent learning |
| Content-complete acceptance | 511 / 553 | Audit-defined content only; 42 blocked |
| Missing independent assessment | 41 / 553 | Needs source-bound eligible refs |
| Missing progressive hints | 499 / 553 | Audit finding |
| Canonical contract invalid | 33 / 553 | Resolve against existing registry |
| Missing release metadata | 553 / 553 | Cannot promote |
| Assessment / diagnosis / repair / browser / human review acceptance | 0 / 553 each | All blocked |
| Compiler acceptance | 0 / 452 applicable | 452 blocked; 101 not applicable |
| Human reviewed / release eligible | 0 / 553 each | No production-ready claim |
| Declared engine smoke | 63 passed / 553 | 482 no declaration; 8 blocked |
| Declared engine activity smoke | 113 passed / 1,542 total activities | 84 bounded program runs + 29 public view initializations; 1,418 undeclared, 11 unconfigured |

These engine checks use the actual registry and are valuable reusable evidence. They cannot substitute for browser execution, compiler execution of arbitrary source, independent grading, repair, retention, or authenticated persistence. Category counts are not a partition unless explicitly stated.

## Registered Kinetic intake vs PRD planning targets

80 registered source files return 2,204 unique loader records; all 2,204 are `UNVERIFIED` and `UNPUBLISHED`. These are not additional confirmed or non-overlapping packages. 83 consolidated kinetic-named files exist; do not treat the three outside the registered loader as automatically eligible sources. Existing staged content can overlap versioned packages and PRD models; reconcile on canonical skill, model outcome, semantic content and source hash rather than counting file names.

| Intake domain | Registered records | PRD slot allocation |
|---|---:|---:|
| Computational thinking (`ct`) | 90 | 152 |
| Pseudocode | 90 | 122 |
| C | 100 | 101 |
| C++ | 120 | 121 |
| Python | 110 | 111 |
| Java | 120 | 131 |
| DSA | 478 | 408 |
| Quantitative aptitude (`quant`) | 175 | 338 |
| Reasoning | 115 | 146 |
| Verbal | 90 | 96 |
| SQL | 99 | 79 |
| DBMS | 81 | 57 |
| OS | 85 | 62 |
| CN | 70 | 62 |
| OOP | 60 | 61 |
| Git / SE | 55 | 61 |
| Interviews | 76 | 92 |
| Shared programming | 190 | Cross-cutting; no new standalone quota |

The compared numbers are for prioritization, **not** a coverage gap calculation: 175 raw quantitative records against 338 intended named models indicates an audit priority, not exactly 163 missing models. DSA has more raw rows than its allocation, but that does not prove full named-model coverage. The PRD main branch also reports a different broad structural intake scope of 2,386 unique drafts; this branch's actual registered loader returns 2,204. Reconcile sources instead of adding the two counts.

## Governed question source audit

`audit_question_banks` processed all 17 governed banks (46 batches, size 500), no missing/unreadable files, without database access or mutations. Offline pipeline artifacts excluded. No hidden keys or sample payloads are reproduced here.

| Metric | Result |
|---|---:|
| Raw source records | 17,462 |
| Normalizer schema-valid | 8,648 / 17,462 |
| Normalizer schema-invalid | 8,814 / 17,462 |
| Records with missing required metadata | 17,462 / 17,462 |
| Missing source URL / section | 17,462 each |
| Missing company / expected output | 12,568 / 12,739 |
| Records with hidden-test violations | 6,243 |
| Hidden-test contract violations | 7,126 |
| Duplicate ID groups / participating rows / extra rows | 3,699 / 8,063 / 4,364 |
| Duplicate content-fingerprint groups / participating rows / extra rows | 259 / 1,095 / 836 |
| Missing serving status | 17,462 |
| Source release-label eligible | 0 |

These groups overlap. Distinct source-record labels are not independent question families or unique verified questions. Among schema failures, 4,985 missing hidden coding cases, 2,500 invalid choice-count/container, 570 unsupported deterministic format and 534 unsupported type are the largest categories. Other failures include missing interview rubrics, SQL schema/hidden cases, ambiguous answer text, invalid options, conflicting keys and prompts. Missing source URL is a provenance/metadata gap; preserve original source records and use reviewed provenance rules instead of inventing links or company attributions. The source audit's raw count is not the current number of live questions; `question_store.py` resolves authoritative trust and publication from PostgreSQL and source hash. It explicitly disables legacy synchronous reads. Therefore historical `backend/scripts/validate_question_inventory.py` (calls `question_store.load_all()`) and the 17 November inventory baseline are not valid present-day serving evidence.

## Reuse and prioritized next action

1. **Golden lesson first.** Use existing `computational_thinking.nested_loops.01` with the original reference in `docs/final-sprint/reference-module/` (test-only fixtures stay private). Bind shared renderer/widget and canonical lesson runtime, actual compiler/trace capabilities, formative prediction and independent server-reserved question. Verify repair then a *different* valid family, durable evidence and resume. No new lesson identity or competing renderer. The existing Golden20 certification slice records three bounded old-runtime examples and 38 *unverified* question candidates across 18 skills; reuse as candidate inventory, not certification.
2. **Build source-to-model ledger from existing code.** `backend/scripts/audit_curriculum_reconciliation.py` distinguishes canonical packages, registered intake and historical recovery blobs; `backend/scripts/build_curriculum_coverage_ledger.py` gives deterministic hash-bound evidence states. Both retain a historical 2,000 target and should be interpreted alongside current PRD J1. Use current PRD G/H/I/J named outcomes to map unique eligible existing content before authoring. Prioritize quantitative expansion, placement core, missing assessment refs and high-impact canonical errors, and record explicit unsupported model families. Do not write generated bulk packages before the shared vertical slice passes.
3. **Bounded lesson repairs.** `backend/app/content/curriculum/kinetic_package_drafts.py` transforms existing authorship into draft-only packages and removes private answers; `kinetic_lesson_upgrade.py`, `lesson_package.py`, `curriculum_manifest.py` and `app/scripts/audit_learning_release.py` remain existing boundaries. Use them in small reviewed batches. Add genuine domain-specific interactions and formative hints; discrepancies in 33 canonical packages and 499 hint findings do not justify a new schema or batch promotion.
4. **Question reconciliation.** Coordinate with the question lane/owner before changes to candidate banks. Reuse `backend/app/scripts/question_bank_audit.py`, `question_bank_reconcile.py`, `app/services/question_governance.py` and `question_release.py`. Validate stable source IDs, preserve best provenance, quarantine duplicates and missing keys/test contracts, independently verify reference solutions, and confirm fresh family separation. Unit paths include `backend/tests/test_question_bank_audit.py`, `test_question_bank_reconcile.py`, `test_question_release_contract.py`, `test_question_governance_contract.py`, and `test_question_visualization.py`. Do not expose independent keys or hidden tests through lesson or frontend payloads. Current question audit did not execute solutions nor establish correctness or release eligibility.
5. **Cross-owner gate:** Jagadeesh provides actual shared contracts and isolated authenticated DB/judge evidence for assessment, diagnostic probe, repair, retest, mastery and retention; Teja connects and verifies presentation and reviewed public content. Both founders approve release only once the existing human review and source/hash-bound metadata requirements are met.

## Not run / outstanding

No production or staging DB, authenticated E2E learner journey, UI browser test, compiler parity, native reference-solution certification, delayed retention, protected independent family eligibility, or human review was exercised by this baseline audit. The 35 PRD acceptance fixtures and full production release gates remain to be verified. No trust transition, database mutation or push was performed by the content audit. This is a T00 evidence checkpoint, not a release declaration.
