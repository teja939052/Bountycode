# Initial pathway release review

**Status: BLOCKED — no lesson or question in this packet is approved by this document.** Review the exact source and record a genuine, named human decision with evidence for each source hash. A request to launch is not evidence that a review occurred.

## Shared first lessons

The six `coding.variables` drafts below are used by both coding-fundamentals and placement-preparation pathways. Their full content, hashes, formative answers and transfer tasks are in [the existing founder review packet](FOUNDATION_RELEASE_REVIEW.md). Verify its hashes against `python -m scripts.foundation_review_packet` from `backend` before reviewing. The packet contains answer keys and is operator material, not student content.

1. `kinetic.beginner.state.01.v1` — Literal versus variable.
2. `kinetic.beginner.state.02.v1` — Name versus value.
3. `kinetic.beginner.state.03.v1` — Assignment direction.
4. `kinetic.beginner.state.04.v1` — Reassignment.
5. `kinetic.beginner.state.05.v1` — Trace a sequence of assignments.
6. `kinetic.beginner.state.06.v1` — Swap with a temporary.

For each lesson, review the explanation and example for correctness, the meaningfulness and clarity of its guided interaction and formative check, hints without answer leakage, the transfer task, accessibility and rendering against the pinned Java notebook reference. Check that the content is appropriate for the chosen language and that learning does not claim verified mastery. Review on desktop and a representative mobile device. The source hash must match the reviewed content; changes require a new hash and review.

## Python question candidates

The same packet contains 12 existing, unpublished Python candidates bound to `coding.variables`: two guided practice questions (`bc-launch-vars-practice-reassign`, `bc-launch-vars-practice-copy`) and ten reserved checks (`bc-launch-vars-check-literal`, `-target`, `-update`, `-dependent`, `-swap`, `-independent`, `-lost-value`, `-accumulator`, `-retest`, `-delayed`; each abbreviated ID has the `bc-launch-vars-check` prefix).

**Exposure blocker:** this repository is public and the source and packet contain answer keys. These ten items cannot be treated as confidential independent, retest or hidden assessment material merely by changing where the keys are stored. Review them only as exposed candidates; obtain fresh, appropriately protected question families for any assessment that depends on unseen content.

For every exact question hash, independently check the full program, expected output, distractors, ambiguity, explanation, hints and provenance. Review whether the guided, independent, retest and later-retrieval families are actually distinct enough to avoid answer exposure or inflated mastery. Local execution is useful evidence but does not establish human approval or pedagogical independence. Do not approve an item whose contract or family separation is unclear.

## C, C++ and Java

The Python candidates above are not suitable as C, C++ or Java assessments. No approved first-module assessment set for those languages was established by this review. Identify suitable independently authored sources and verify their licenses, language versions, output, edge cases, distinct families, hints and server grading before review and release. Do not label missing content approved or substitute Python checks.

The unpublished draft `kinetic.java.002.v2` (Primitive types) has a guided hint that refers to multiplication although its example asks about addition. The separate [revision candidate](../backend/app/data/intake/review_candidates/java_primitive_types_v2_1.json) corrects that hint while preserving the original draft. Its source SHA-256 is `e1e5e815f8e428b8bb821694b388d7f47b81eeb68b9d3fdaee4df0c7aa36aaa4`. Both worked examples produced their expected output with the local Java 21 source launcher; the installed runtime could not verify `--source 17`, so the stated Java 17 target remains unverified. The revision is not registered or published. Review the entire revision, not just the hint, and verify all required independent practice, retest, accessibility and learner flow before considering registration and approval.

## Release and deployment

After real review, use the existing lesson approval manifest and question-release operator workflow described at the end of `FOUNDATION_RELEASE_REVIEW.md`. Never promote from a test fixture. Verify reviewed inventory, chosen-goal and language selection, real authenticated planning, lesson rendering and saved progress, independent assessment/retest separation, mobile interaction and rollback. Confirm the production API version and database schema are compatible with the exact frontend/backend commit before deploying. Record which combinations were actually tested and keep unsupported content unavailable.

Read-only check on 2026-12-31: the live Render API was serving `47dcf0767cc5238668fc3d11e1ba9428ee518ab4`, which diverged from current main. The production analytics schema did not have eight canonical analytics columns found in the separately initialized staging schema. Production contained 18 legacy rollup rows; `20261212182549_analytics_canonical_contract.sql` explicitly stops if historical rollups exist. A reviewed conversion preserving those rows and a tested rollback are needed before applying that migration or deploying a backend that requires the new contract. Never run the existing migration blindly against production.
