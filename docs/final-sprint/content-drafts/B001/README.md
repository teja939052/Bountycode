# B001 — quarantined curriculum authoring handoff

Founder requested the content factory lane separately from Teja renderer and Jagadeesh canonical backend. This is an isolated content branch based on Teja 8088fac6, not an executable content store or release. Existing Final PRD and approved design ledgers remain authoritative.

## Exact inventory
- 70 distinct named design outcomes, 10 each in quant, programming, DSA, reasoning, verbal, SQL/DBMS and CS/career. One concrete, source-hash-bound seven-beat draft per outcome.
- 70 individually authored public FORMATIVE_DRAFT_ONLY question drafts, with candidate answers and hint/repair anchors.
- 500 deterministic public formative parameterized drafts in 20 proposed source families; 490 numeric/reference checks, 10 authored analogy table entries requiring review. These are unique prompt instances, not 500 independent families or certified unique curriculum items.
- 70 additional prospective independent question drafts and keys delivered privately to the founder, **not in this public GitHub repository**. They are not eligible, reviewed, family-isolated or reserved. Do not request publication in this public repo; use the existing authenticated private review/import path after approval.
- 20 fixed authored Python examples parsed with Python AST and executed in a local isolated process with exact expected stdout; AST spans are static syntax, NOT observed traces. Two DSA combination examples are explicitly brute reference oracles, not optimized algorithm playback.
- 10 SQLite in-memory fixture/query result checks, not PostgreSQL parity or query plans. 44 selected drafted answers checked locally against explicit arithmetic/combination oracles. Not all answer keys, examples, derivations, pedagogy or distractors checked.
- No renderer/animation implemented here; visual descriptions and semantic-state requests are **specs only**. No canonical IDs fabricated. 0 approved/eligible modules or questions. No official scores, reward, learner records, private test cases or live database writes.

Files:
- B001_lessons.jsonl — draft content with seven beats, comparison, prediction, diagnosis/probe/repair, hints, revision, visual choreography, source references and example evidence.
- B001_formative.jsonl — individual formative drafts.
- B001_formative_variants.jsonl — 500 grouped, reproducible practice candidates.
- B001_example_evidence.jsonl — narrow reference checks.
- generate_formative_variants.py — stdlib deterministic generator; never publishes or writes canonical data. Reproduce in a temporary directory with a copy of B001_lessons.jsonl.

## Teja renderer/compiler handoff
Use exact design_ref and design_row_sha256 to recover the existing canonical source and check semantics before binding. Compose distinct visual states using the existing registry, notebook/scene adapters, 1.5x playback, prediction gate and source synchronization. Public Python AST positions are UTF-8 byte columns and one-based line numbers; normalize carefully. Do not turn these static anchors into fake observed trace events. Implement actual supported runtime tracing and AST providers on the compiler path. SQL fixtures use SQLite semantics; compare with authoritative dialect where relevant. The visuals are authored requirements, not measured screenshots.

## Jagadeesh canonical intelligence handoff
Recover exact ID/version/skill/prerequisites through existing crosswalk; run existing validators and human approval. Apply draft question family dedup and question verification; the 500 variants stay formative and never feed fresh independent/retest supply. The private prospective independent drafts require authorized private review, actual source/family pinning, protected keys, cross-exposure checks and fresh retest families. Link source-bound hypothesis/probe to intervention and fresh retest, canonical evidence, SRS/Today and placement. Never treat a wrong answer alone as diagnostic confirmation. Do not auto-promote these drafts or introduce new runtime schema/bank/grade writers.

## Next content batch
Continue the remaining exact design rows by capability using the existing workpack exporter. Preserve PRD J1 totals: 2,200 teaching slots, 1,359 named outcomes, 7,950 formative + 7,550 independent = 15,500 unique planned items. The 70 new draft outcomes do not prove 70 completed teaching slots; the 640 candidate question instances do not prove the 15,500 unique/family-reviewed target. Measure composition and genuine approval separately. No BountyOps, main or production deployment.
