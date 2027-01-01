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
