# BountyCode learning production rollout

## Batch 000 — audit checkpoint

This checkpoint records the actual checkout state before any new lesson content is authored. It does not treat draft inventory, metadata, or plausible generated material as production lessons.

### Current state

- Checkout: `codex/runtime-worker-production-readiness` at `00a319a8`.
- Requested reference branch `feature/learning-missions-quality-batch-01` is not available locally or under `origin`.
- The working tree was already dirty. Existing runtime-browser changes, generated evidence, and the Java notebook preview are preserved.
- `docs/content/QUALITY_MISSION_ROLLOUT.md` is required by the execution prompt but is absent. The rollout does not invent a replacement policy; it follows the existing vision lock, service PRD, lesson-package contract, trust gates, and curriculum-quality owners.

### Recalculated inventory

| Evidence source | Count | Meaning |
| --- | ---: | --- |
| Versioned `backend/app/content/lesson_packages/*.json` files | 548 | Authored package files, not automatically releasable |
| Registered or staged lesson identities | 2,433 | Registry/intake identities audited by the release script |
| Staged Kinetic records | 2,204 | Draft intake records; not published |
| Cresnel story-sidecar lessons in the eight named batches | 70 | Candidate sidecars, all still `UNVERIFIED_UNPUBLISHED` |
| Legacy inventory rows | 1,112 | Historical/legacy inventory, not the canonical release count |
| Legacy template-filler rows | 1,023 | Known quality debt; not counted as unique production lessons |
| Legacy broken prerequisite links | 1,013 | Known progression debt |
| Production-gate-open lessons | 0 | No content may be promoted from this audit |
| Certified release candidates | 0 | Human review and release evidence are still required |

The versioned-package audit added in this checkpoint found 548 package files, of which 544 pass Pydantic schema validation and 337 pass the canonical skill/widget/engine/intent contract. No package records human review or release approval. Four files fail schema validation, 207 fail the canonical contract, 36 have no independent assessment reference, and 492 have incomplete progressive-hint coverage.

### Release-audit blockers

The canonical read-only release audit found 2,433 audited identities and no release candidates. The main blockers are:

- 2,271 records have no independent review recorded.
- 2,433 are behind the production gate.
- 150 interactive activities are specification-only.
- 137 records have a missing or invalid canonical skill.
- 51 records are rejected by the runtime adapter.
- 4 DSA records lack the required four-language instruction contract.
- 1 record reuses an exact practice prompt as an assessment prompt.

It also found 800 cross-lesson exact prompt reuses, 246 worked examples reused as practice, 175 choice activities without hints, 113 interactive labs needing browser verification, and 38 worked-code execution contracts missing required fields.

### Validation evidence

The focused suites passed:

```text
pytest -q tests/test_lesson_package_contract.py tests/test_curriculum_quality.py tests/test_cresnel_catalogue.py tests/test_golden20_review_candidates.py
............................                                             [100%]
```

The pinned native example verifiers remain blocked by the checkout environment: `javac`, `gcc`, and `g++` are not installed or discoverable. Their `FileNotFoundError` results are retained as a blocker; no Java, C, or C++ candidate was marked execution-verified.

The backend imports successfully. The full curriculum-quality CLI currently encounters a Windows console encoding error while printing an emoji in its report; this is a reporting defect, not evidence that the curriculum passed. It remains an open Batch 000 repair item.

### Next executable action

The first five-module candidate group is the Java Cresnel batch (`java.jvm.architecture.01`, `coding.variables.intro.01`, `java.types_objects.01`, `java.arrays.declaration.01`, and `java.methods.01`). It already has the seven Cresnel phases and formative transfer records, but remains `UNVERIFIED`/`UNPUBLISHED`; its examples are `PENDING_EXECUTION` and its independent assessments are `REFERENCE_ONLY_NOT_RESOLVED`.

Repair the shared release/audit foundation before authoring more content:

1. Add a machine-readable lesson-package production audit that preserves separate authored, enriched, automated-checked, human-reviewed, approved, release-eligible, and deployed statuses.
2. Identify the first five canonical foundation objectives with valid skills, real assessment coverage, and no duplicate prompt reuse.
3. Enrich only that micro-batch with meaningful deterministic scenes, progressive hints, transfer, and interview rehearsal.
4. Validate browser behavior, assessment confidentiality, source hashes, and execution evidence before any status promotion.

No staged lesson is considered production-ready from this checkpoint alone.
