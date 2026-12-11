# Curriculum intelligence: first source-pinned mapping batch

This is a review-only authoring catalogue, not a release, mastery rule, or student-facing question bank.

## Implemented
- `backend/app/data/research/cognitive_lesson_bindings_v1.json`: 124 proposed knowledge components, 130 explicit lesson bindings, 36 existing-question proposals across 38 canonical skills.
- Exact source Git blob SHA and record counts pin 11 lesson intake files and 3 question sources. Lesson identity, title, version, and canonical skill must match; question proposals retain the original skill binding, including explicit absence.
- The component graph uses explicit prerequisite proposals. Acyclicity is checked, but these edges are not promoted to canonical scheduling authority.
- Inclusive binary-search repair conventions remain separate from half-open lower-bound teaching conventions. Cross-skill similarity does not silently rebind an existing lesson.
- Questions have 23 proposed families, including 12 shared-family groups. Repeated variants are deliberately grouped for review rather than treated as automatically independent evidence.
- `app.services.cognitive_curriculum`: validates catalogue identities, canonical skills, component references, cycles, source pins, duplicate identities and conflicting explicit skills. Emits review-only source hashes, mapping proposals, exact-prompt and numeric-template review groups. Missing or drifted bindings abstain. No automatic trust transitions, evidence writes, or publication.
- `scripts.audit_cognitive_curriculum`: scans registered Kinetic intake files and question-governance inventory; optionally includes other registry/world lessons. Missing files and stale pins are reported rather than hidden. Output is an operator-only JSON report without answer keys.
- `tests/test_cognitive_curriculum.py`: regression tests authored for drift, ambiguity, cycle rejection, duplicate family triage, no release authority and source path containment.

## Source verification performed
Using GitHub connector reads on the branch:
- 14/14 pinned source blobs matched; 179 lesson records and 87 question records in these pinned files.
- 130/130 explicit lesson identities matched their recorded title, canonical skill and version.
- 36/36 explicit question identities and original skill bindings matched.
- 124 unique component IDs, 38 canonical skills (including the registry's explicit graph additions), no prerequisite cycles.
- 23 proposed question families, 12 containing multiple question variants.
- Five question banks inspected separately: foundation (12), company candidate (3), SQL (72), interview (100), verified placement (254). 441 records total; 426 lacked the explicit canonical skill fields checked. This is a sampled inventory finding, not a claim about the entire question corpus. One additional governance bank, tranche_promoted.json, was not found at the requested branch path.
- The full Python audit and pytest suite have not been executed in a complete checkout: github.com DNS resolution blocked the execution environment. Connector validation is structural, not semantic review or an end-to-end test.

## Reproduce (from backend, in a full checkout)
    python -m scripts.audit_cognitive_curriculum --output cognitive_curriculum_review.json --include-registry
    python -m pytest tests/test_cognitive_curriculum.py -q

Use a fresh output filename. The CLI rejects output within application content and will not overwrite an existing report.

## Next review and authoring gates
1. Run the full inventory and reconcile missing sources, duplicates, and canonical binding conflicts.
2. Independently review each micro-component and its semantic family. The whole-file pin is intentionally conservative; any source change requires refreshed review.
3. Expand exact mappings across C, C++, Java, other DSA patterns, core CS, verbal, reasoning and interview content. Do not infer a diagnostic signal from a broad skill tag.
4. Author fresh diagnostic probes, explicit worked interventions and genuinely independent transfer/retrieval material for the mapped components. Keep lesson checks formative.
5. Connect only reviewed hash-bound mappings through the existing release governance; verify learner-facing rendering, assistance tracking, repair/assessment integrity, and planning in staging before release.
6. Compiler integration remains deferred. No PR, deployment or production database mutation was performed.

The catalogue is an explicit first batch, not complete coverage of the reported thousands of lessons/questions.
