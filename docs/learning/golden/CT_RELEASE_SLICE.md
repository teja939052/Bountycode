# Computational thinking release slice — current verification

This is a release worklist, not a release approval. No new concept is production-verified.

## Canonical package identity and runtime routing

The ten authored models match eight existing package files. The active enriched CT registry also uses ct-lXX-YY slugs and ct.* objective identifiers. Do not replace those existing identities or count duplicate lessons. The following exact developer-preview aliases are explicitly mapped from existing lesson content and OBJECTIVE_MAP.

| Golden authoring ID | Canonical package suffix (computational_thinking.) | Existing enriched runtime slug | Runtime objective |
|---|---|---|---|
| GL-001-001 | decomposition_abstraction.01 | ct-l02-01 | ct.problem_decomposition |
| GL-001-002 | pattern_recognition.01 | ct-l03-01 | ct.pattern_recognition |
| GL-001-003 | decomposition_abstraction.01 | ct-l01-01 | ct.abstraction |
| GL-001-004 | what_computers_execute.01 | ct-l04-01 | ct.algorithmic_thinking |
| GL-001-005 | input_processing_output.01 | ct-l08-03 | ct.sequential_execution |
| GL-001-006 | variables_and_state.01 | not yet mapped | not yet mapped |
| GL-001-007 | what_computers_execute.01 | ct-l08-03 | ct.sequential_execution |
| GL-001-008 | conditional_execution.01 | not yet mapped | not yet mapped |
| GL-001-009 | repetition_and_loops.01 | not yet mapped | not yet mapped |
| GL-001-010 | testing_debugging.01 | ct-l05-01 | ct.understanding_problems |

Exact package skill+ID matching remains supported. The aliases are solely for the optional development preview; they do not assert equivalent assessment identities. No alias is a new skill or mastery writer. Seven concept previews can now match six existing runtime slug/objective pairs in code; browser reachability remains unverified.

## Implemented improvement

The existing DecompositionBuilder now constructs a task order, checks dependencies at action time, rejects incomplete/invalid sequences, supports undo and reset, and returns a typed formative result. The LessonPlayer continuation guard for this widget respects the actual correct flag. No client score is awarded. The other CT widgets are not covered by this change.

The exact new pure helper source was copied into an isolated local TypeScript harness, compiled with strict checking, and passed 33 assertions (all 27 length-three action combinations, three prerequisite checks and three invalid/cycle cases). Repository Vitest tests added; full suite not executed.

## Release blockers discovered

- All eight inspected lesson packages have exclusively unscored activities and null assessment refs.
- The enriched CT registry builds its assessment from the same quiz used during the teaching steps. This is not fresh independent transfer evidence. It must be replaced or routed through the established private assessment engine before the new slice is released.
- Inspected CT question bank entries have draft trust status; do not promote or serve them merely because they exist. Exact canonical objective/skill mapping must be reconciled, distinct question families reviewed, and approved private assessment references bound.
- Three model aliases for state, condition and repetition remain unresolved for the enriched runtime. Do not infer matching from a broad skill name.
- Mode persistence, advanced independent revision, assessment/repair/retest integration, actual mobile/desktop GSAP behavior and student-level effectiveness still require implementation and verification.
- Full repository clone failed in the current execution environment (GitHub DNS resolution). The full frontend build, typecheck, Vitest, integration, browser suite and deployment gates have not been executed.

No publication flags changed. No merge or deployment. Keep the developer-only preview guard in place until the entire release slice meets the teaching standard.
