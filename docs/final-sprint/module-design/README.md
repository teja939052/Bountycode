# Module design index — execution work queue

Read [Module implementation handbook](../../MODULE_IMPLEMENTATION_HANDBOOK.md), [Final PRD](../../BOUNTYCODE_FINAL_PRD.md), [Connected Learning Architecture](../../CONNECTED_LEARNING_ARCHITECTURE.md), [Teja's instructions](../../BHANU_FRONTEND_PROMPT.md) and [Jagadeesh's instructions](../../JAGADEESH_BACKEND_PROMPT.md) first.

This is a mechanical index of the founder-approved 1,359 named model and transfer targets in the PRD G/H/I/J1. Original source is the PRD blob 7984ae3ea62b6d0406022b4fe4d47986433b0c1e. Each design_ref points to the exact section and line of that pinned version. These are not runtime IDs, released modules or approved question keys. UNMAPPED_DESIGN means we have not asserted a mapping in this design index; actual existing modules may already implement some rows. Do not demote existing approved content because of this label. The suggested recipe is a starting family selected from title/topic; refine per actual reviewed model and language, including composite interactions.

| Stream | Named outcomes | Design file |
|---|---:|---|
| Quant | 338 | [quant.tsv](quant.tsv) |
| Programming / CT / pseudocode | 223 | [programming.tsv](programming.tsv) |
| DSA | 240 | [dsa.tsv](dsa.tsv) |
| Logical reasoning | 139 | [reasoning.tsv](reasoning.tsv) |
| Verbal / communication | 131 | [verbal.tsv](verbal.tsv) |
| SQL / DBMS | 100 | [sql-dbms.tsv](sql-dbms.tsv) |
| CS / OOP / SE / career | 188 | [cs-career.tsv](cs-career.tsv) |
| Total | 1,359 | 7 streams |

The 2,200 teaching slots represent planned variants and activities, not a requirement to create 2,200 standalone components. Each row requires the universal seven teaching beats, independent check, hint ladder, diagnostic/probe/repair/retest and revision integration where appropriate, as defined in the handbook. When H/I/J only supplies one task/discrimination brief, the verification column refers to it instead of inventing a hidden answer.

## How Teja uses this work queue
1. Match each design row to real existing canonical skill(s), module/profile/version and review evidence, respecting language and family boundaries. Classify KEEP, REPAIR, RECOVER, MERGE, ADD DISTINCT or BLOCK.
2. For mapped rows record actual scene adapter, inputs, action/state transitions and boundary tests; write a meaningful Feel/Discover/Predict/Build/Break/Transfer/Return profile, hint ladder, precise visual/question links, reviewed misconception hypotheses/probe/repair/retest/revision anchors. Reuse released source material and existing engines, no fake canonical content.
3. Record actual reviewed formative and independent eligible supply separately. Independent fields stay server-only. Coordinate Jagadeesh's actual backend route/contract and run end-to-end tests. Mark dependencies and blockers explicitly.
4. Record implementation progress in a maintained source mapping/verification ledger using real IDs and test references (not a new runtime database). Keep the original design_ref for audit. Statuses must be separate for mapped, implemented, scene-tested, question-bound, independent-eligible, diagnosis/repair/retention connected, and released. Only the existing release resolver can certify eligibility.
5. Preserve the named target list, planning totals and source provenance. Do not treat every index row as a separate module nor count generated metadata as release. Start with one vertical slice per recipe family, expand tested batches and commit to owner branch.

Start now with the existing Java input/loops modules, SQL joins, DSA fixed-window and a real cross-entry OOP outcome. Then cover all recipes and remaining ledger rows. Report actual counts and test evidence, not completion claims based solely on this design index.

### Candidate runtime crosswalk (operator-only)

[`runtime-binding-candidates.json`](runtime-binding-candidates.json) pins initial source/ledger identities for candidate alignment review. It is not a new skill registry, runtime package, review manifest, or permission to promote an item. The sprint audit validates exact row/source/version/skill bindings against the existing Kinetic intake and registry; source changes invalidate the candidate identity. Every binding remains candidate-only until the actual semantic, graph, scene, independent family, recovery, review and release gates pass. Do not change the source ledger's `UNMAPPED_DESIGN` marker on the strength of this candidate file.

**Local mechanical validation acceleration (operator only).** From `backend/`, run
`python -m app.scripts.audit_sprint_coverage --cache-dir .sprint-validation-cache --output /tmp/bountycode-scan-new.json`.
Use a unique output path and optionally `--previous-report /tmp/bountycode-scan-old.json` for affected dependency groups and focused test paths. Only exact-byte per-package shape and semantic validator results are cached; duplicate identity, release inventory, lesson gates, bank findings and graph checks are recomputed. The cache is excluded from Git, invalidated by package bytes, filename, canonical skill set, interpreter/validator versions and repository dependency hashes; missing relevant dependencies disable it. It neither stores nor transfers approvals, official grades, family eligibility or review evidence. The test-selection plan is advisory, not test execution or production acceptance.


## Family-based completion queue — solo development

Verified at base `10bf4a181b188315ef56dcedc9b64af7f4270413`: seven streams, 23 existing uppercase recipe buckets, 1,359 named design rows. These are work-group hints over the existing ledgers, not a second registry or released modules. Partition by actual verified behavior, dialect/input constraints and objective. A work-group hint, a choreography recipe, and a protected assessment equivalence family are different identities.

| Stream | Existing buckets | Named rows | Reusable semantic focus |
|---|---|---:|---|
| Programming | CODE, MEM, LOOP | 223 | Source trace, scope, stack, memory, compiler |
| DSA | ARRAY, WINDOW, LINK, GRAPH, DP | 240 | Structures, invariants, recurrence, complexity |
| SQL / DBMS | SQL, DBMS | 100 | Relational transformations and transactions |
| CS / career | OOP, OS, CN, SE, CAREER | 188 | Objects, scheduling, packets, Git and interviews |
| Quantitative | NUM, FACT, RATIO, DATA, RATE, ALG, COUNT | 338 | Arithmetic, factors, proportions, data, rates, equations, counting |
| Reasoning | LOGIC | 139 | Constraint and arrangement manipulation |
| Verbal | VERBAL | 131 | Passage evidence, sentence comparisons and retrieval |
| **Total** | **23 buckets** | **1,359** | |

Exact bucket counts: CODE 163; MEM 48; LOOP 12; ARRAY 78; WINDOW 37; LINK 36; GRAPH 59; DP 30; SQL 67; DBMS 33; OOP 19; OS 48; CN 54; SE 48; CAREER 19; NUM 18; FACT 40; RATIO 91; DATA 50; RATE 48; ALG 62; COUNT 29; LOGIC 139; VERBAL 131.

Current 100-candidate ledger at base: 46 model-bound, 54 unbound; all 100 still UNVERIFIED in scene, formative, independent, diagnostic/repair/retest, retrieval and release cells. Latest branch includes v2 choreography and validate_recipe_depth. Extend these, not a parallel schema. Legacy aptitude, historical results and old placement/mock paths were restricted pending verified replacements; prioritize real replacements through authoritative contracts, never reopen unsafe paths.

### Execute in clusters, not isolated lessons

1. From repo root use `python frontend/scripts/export_curriculum_workpacks.py --out ../bountycode-packets --max-rows 500` (fresh destination), optionally `--recipe SQL` or another exact bucket. Use existing validation command when proposals are supplied. From backend run `python -m app.scripts.audit_sprint_coverage --cache-dir .sprint-validation-cache --output /tmp/bountycode-family-audit.json` with a fresh output path. Use existing recovery allocation operator queues for question IDs; keep private output outside Git.
2. For each compatible cluster, select exact source IDs/hashes and objective/skill mappings. Extend one tested behavior, typed inputs, renderer and domain-specific choreography; supply concept-specific hints and probe/repair links. Test boundary cases; batch-bind all actually compatible sources through the existing package pipeline. Hold incompatible items explicitly. Review actual desktop/mobile scene families; creative identity is not a copy of the Java notebook.
3. Group assessment items by objective, grade contract and reviewed equivalence family: choices/exact numeric, deterministic constraints, code verdict, SQL result contract, reviewed rubric response where implemented. Formative, independent, repair fresh retest and delayed retrieval supplies must remain separated; weekly and company mock OA compose eligible unseen families from the same bank. Never duplicate a bank or expose private answers. Verify authority and persistence.
4. Test real connected journeys: learn → practice → independent → probe → repair → fresh retest → retrieval → Today/progress/company. Check meaningful actions, replay, cancellation, mobile, keyboard, reduced motion, account isolation and idempotent server evidence. Keep unapproved items quarantined.
5. Track matched sources, bindings, semantics, scene-family review, formative and independent supply, repair/retrieval and release eligibility separately. Measure actual reuse, minutes, browser performance and exceptions. Push coherent verified batches and move immediately to the next family. The first 20-package quality gate is not a scope limit or waiting period.

### Technical references

- Package: `backend/app/content/lesson_package.py`, `backend/app/tools/validate_curriculum_semantic.py` (validate_recipe_depth), `backend/app/services/lesson_runtime.py`, `simulation_engines.py`; `frontend/src/types/lesson-package.ts`.
- Visual runtime: frontend/src/components/learning/ — teachingCapabilityRegistry.ts, ComputedModelExperiment.tsx, LessonNotebook.tsx, VisualReplay.tsx, useScenePlayback.ts; frontend/src/components/bc2/content_enrichment_v2/ — engines.mjs, referenceSemantics.mjs. Compiler trace: frontend/src/services/compilerVisualization.ts and worker. Use installed motion libraries, benchmark new dependencies.
- Assessment: backend/app/routes/questions.py; backend/app/services/ — question_release.py, question_store.py, question_independent_verifier.py, cognitive_checks.py, cognitive_protocol.py, cognitive_repair_runtime.py, cognitive_evidence.py. Test backend/tests/test_independent_assessment_postgres.py.
- Connected journey: backend/app/services/ — daily_planner.py, study_horizon.py, skill_assessment.py, company_lens.py; backend/app/routes/ — study.py, srs.py, company_prep.py, company_mocks.py, oa.py. Inspect actual DTOs and route eligibility before wiring. [Recovery allocation](../EXISTING_CONTENT_RECOVERY.md), [architecture lock](../../prd/ARCHITECTURE_LOCK.md), [checkpoint](../TEJA_CONTINUATION.md) remain authoritative.

Single branch codex/final-teja; no parallel runtime, bank, architecture, new experiment branch or production mutation. 
