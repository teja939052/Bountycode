# Curriculum intelligence batch 2: language semantics and core placement subjects

Status: review-only content and authoring tools. No student-facing publication, compiler merge, PR, deployment, or database mutation.

## Changes
- Expanded the exact source-pinned cognitive lesson catalogue by 149 lessons across nine existing intake files (C 28, C++ 4, Java 45, OS 10, DBMS 10, networking 10, reasoning 15, verbal 15, interview 12). The catalogue now contains 279 lesson proposals, 36 existing-question proposals, 274 proposed components across 116 canonical skills. Of the components, 263 have at least one lesson proposal. The six older repair component IDs absent from the catalogue are now represented; three of them are linked to existing binary-search teaching, without equating inclusive and half-open interval contracts.
- Added `cognitive_core_subject_repairs_v1.json`: 64 original repair question candidates across eight components. Each has two diagnostic probes, two teaching interventions and four retest candidates. Topics: widening before arithmetic in C, const access in C++, Java reference aliasing, lost updates in concurrent code, foreign-key uniqueness, local next-hop ARP, inclusive ranking overlap, parallel grammar.
- Registered new bank in read-only cognitive review preflight. Extended preflight with per-component lesson proposals, existing-question proposals, draft role counts and minimum repair inventory. Invalid and duplicate draft IDs do not contribute to the proposed inventory; unknown component IDs fail preflight. These are authoring metrics, not release or learner evidence.
- Added regression test covering duplicate draft identities, repeated families and unknown component IDs. No application or database changes required.

## Connector verification
All nine newly pinned blobs and 149 lesson identity/title/skill/version bindings matched after the commit. The catalogue contains 274 unique component IDs, all referencing valid canonical skills, and no prerequisite cycle. The five draft banks contain 199 unique IDs and proposed family labels: 46 diagnostic, 43 intervention, 86 repair retest, 8 acquisition, 10 transfer and 6 retention candidates. Answer indices, option uniqueness, draft flags, diagnostic signals and component/skill bindings passed the connector checks; zero identical normalized prompts and zero unknown component IDs.

Raw draft inventory contains 23 components with at least two diagnostic, one intervention and two retest family labels for a single discriminator; 18 of those have lesson proposals. This count is before executing the Python review preflight and is not semantic family validation. Five repair components lack an exact lesson binding: signed-array accumulator invariant, graph discovery invariant, sequential assignment, successive percentage changing base and syllogism direction of implication. Cross-skill similarities require explicit reviewed mapping; no lesson identity or skill was silently changed.

Full Python preflight, pytest, frontend build and database integration not executed. A fresh git ls-remote attempt failed because github.com could not resolve in the execution container. GitHub connector writes and source reads succeeded.

## Reproduction
From a complete backend checkout:
    python -m scripts.audit_cognitive_curriculum --output cognitive_curriculum_review_batch2.json --include-registry
    python -m scripts.cognitive_review_preflight --output cognitive_review_batch2.json
    python -m pytest tests/test_cognitive_curriculum.py tests/test_cognitive_protocol.py -q

## Next gates
Expand remaining language and DSA intake files and original question banks. Link the five uncovered repair components to exact teaching content after semantic review; do not collapse canonical IDs by topic similarity. Extend component-level repair and independent context-check pools, add interactive teaching mechanics and verify the release path and UI in staging. All new content stays unpublished until the existing trust and review requirements are satisfied.
