# December 15–21 original work — source recovery priority (2027-01-02 IST)

Founder reminder: inspect and reuse the actual December implementation before generating new modules, questions, models, engines or UI. This is a read-only historical source audit, not a new curriculum map, release attestation or authorization to transplant obsolete routes.

## Exact Git anchors
- [Dec 21 2,000-slot completion, 5935c5e](https://github.com/teja939052/Bountycode/commit/5935c5eb080a42f5dca7e5a5610fb949a6ab4a00), 09:57:59 UTC.
- [Dec 21 final source checkpoint, c1d6930](https://github.com/teja939052/Bountycode/commit/c1d6930fcdd01cd900275ffeb38af4f95e73cf9d), 17:07:53 UTC, historical codex/quality-audit-scalability branch (branch name no longer resolves, immutable commit does).
- [Original detailed status](https://github.com/teja939052/Bountycode/blob/c1d6930fcdd01cd900275ffeb38af4f95e73cf9d/docs/content/production-rollout/STATUS.md) contains actual implementation and recorded historical test evidence.
- [Original Dec 17 public spectrum/GSAP commit](https://github.com/teja939052/Bountycode/commit/d3557a6f5b889945c1bd326d5e7f8d99c38172ca).
- Compared historical f43221f..c1d6930 (18 commits, 156 changed paths) to pinned integration snapshot [116f093d](https://github.com/teja939052/Bountycode/commit/116f093d928cf76fa5b45b454a745ff3746d946b). At audit time GitHub comparison showed divergence (28 historical-only commits and 509 integration-only commits); don't merge whole branch or reset modern work.

## Verified directly from GitHub blobs
- All five original rollout_400_* checkpoint manifests exist. Parsed both snapshots: 2,000 distinct lesson IDs at both, 1,972 exact same source digests, 28 changed digests, zero missing IDs. These are manifest records, not proof of release.
- Every one of 87 file entries in current recovery inventory (84 lesson-bearing files; 2,394 draft records) exists on integration with the exact recorded Git blob SHA. Of these, 86 paths existed at Dec 21, 73 byte-identical, 13 modified, one later path; zero absent in current inventory. Source content remains at backend/app/data/intake/experience_v1/consolidated/.
- All eight archived visual packets and the V2 manifest survive byte-identically at backend/app/data/intake/cresnel_v1/question_visual_drafts/. This includes rollout_v1.json.gz, pseudocode_trace_v1.json.gz, dsa_workbook_trace_v1.json.gz and v2/batch_01 through batch_05.json.gz. Git blob identity proves archive bytes survive; no fresh decompression/semantic/visual verification in this audit. Historical manifest counts: 10,000 slots, 4,844 existing V1, 5,156 V2; 14,707 solution frames and 9,529 hint frames. All are intake/review assets, not release.
- 156 paths changed between f43221f and c1d6930: exactly 14 identical, 48 changed, 94 absent **at the original paths** on integration snapshot. No claim that all 94 capabilities are gone; inspect current equivalents/renames. No code restored by this audit.
- The historical activity binding manifest has 96 records, and the old status documents 96 deterministic new labs plus 32 existing lab identities. Its backend source-bound binding and frontend per-family registry files are absent at original paths. The 374 private independent recipe drafts (quant/programming/core) and many AST/visual-generation/test tools are also absent at original paths, but retrievable from c1d6930. Historical status had 758/2,000 exact-scope independent draft candidates and 1,242 gaps, zero production-approved modules. No auto-promotion.

## Immediate recovery instruction by owner
All chats: before implementing a new relevant capability, inspect the original file at c1d6930, check modern equivalent, selectively recover tested leaf semantics/code or adapt into the current canonical runtime. Keep source-bound restrictions, hidden keys, modern compiler/diagnostic/private release contracts. Do not copy obsolete routes, regress current behavior, or reinstate unsafe serving. Use historical tests as regression targets, run current tests, keep actual evidence. If an original file is missing from your branch use immutable GitHub ref above, not old branch name.

1 programming: recover relevant bounded AST/source-analysis, pseudocode teaching interpreter/trace harness, runtime/diagnostic tests, code replay; check actual runtime parity. 2 DSA and shared visuals: inspect original 96 activity models/registry, 32 DSA bindings, visual sequence and trace builders, restore compatible semantic behaviors to shared registry and reuse existing 10k archived assets. 3 SQL/CS: old systems visual labs and source-bound bindings; adapt actual behavior, retain true SQL/DBMS semantics. 4 aptitude/reasoning/verbal: quant, reasoning, text labs, reasoning model and hint recipes; reuse real original activities, actual source question material and verified oracles. 5 intelligence: old exact-scope assessment checks, 374 private recipe drafts, source identity/duplicate checks and registration/review tools; only use through current canonical evidence/review gate, do not serve draft keys. 6 platform: inspect original GSAP/visual UI/lesson/practice/review controls and browser harness; recover useful UI without replacing current premium design or secure routes; coordinate selective integration.

## Missing original paths (exact historical paths, not proof of lost equivalent capabilities)
- `backend/app/content/rollout_activity.py` — historical blob `8d3b3ca4e0dd0ea6888051e0d857a9f0769f6c69`
- `backend/app/data/intake/cresnel_v1/rollout_activity_bindings_v1.json` — historical blob `f009860f89c9346621743102a6b32fe2bec6e783`
- `backend/app/services/concept_assessment_scope.py` — historical blob `4c41ddbef8e57cfbed9cb56d1ef68206e00fef26`
- `backend/app/services/content_duplicate_audit.py` — historical blob `ffc10e96569a6017ce1c45e829fa2695fe7da83f`
- `backend/app/services/formative_hints.py` — historical blob `9539730525ca19bedf58e6b4788992ee6e1819ce`
- `backend/app/services/question_identity.py` — historical blob `1aee2c16619d01e79a2422506f01926d74b52f22`
- `backend/app/services/source_analysis.py` — historical blob `647db9991cc4d00fde36e83ec2399f42e07088b7`
- `backend/app/services/static_code_analysis.py` — historical blob `547202169d3aa7a3b169fdc684f3c91f44a24829`
- `backend/scripts/assessment_closure_core.py` — historical blob `6c37de06db6ed1c31076947f57a0a83ee902b024`
- `backend/scripts/assessment_closure_programming.py` — historical blob `d30ea644f08409395aa198f38c173c47e5930aab`
- `backend/scripts/assessment_closure_quant.py` — historical blob `6e04417bb9b499f863416b6a96d84e54e67bffe8`
- `backend/scripts/audit_mission_rollout.py` — historical blob `64d675ca0a39d1358f41f6379ec3a070bdf63e06`
- `backend/scripts/build_dsa_teaching_traces.py` — historical blob `295b2d37514e9d9af54f312598deb33b3e74e757`
- `backend/scripts/build_pseudocode_teaching_traces.py` — historical blob `0648e011b9b589abbb1e0323c58f5d058bb77c60`
- `backend/scripts/build_question_visual_drafts.py` — historical blob `8fcdac94581fc810ff87349418422d8a7281ab6f`
- `backend/scripts/build_question_visual_v2.py` — historical blob `db1d279802d05193cbb059518b2426d6f71c7b25`
- `backend/scripts/explicit_pseudocode_models.py` — historical blob `db84c22591e96c76e0993887f33be70698d7dd46`
- `backend/scripts/export_public_content.py` — historical blob `e8341cf0ca6128b6d5068f211971f6e264ae8554`
- `backend/scripts/founder_question_inventory.mjs` — historical blob `6ce446d972e0fec87924d0e5c0df7bdbf16adeb8`
- `backend/scripts/founder_question_inventory.test.mjs` — historical blob `064c968fba3ef91aeed0cf667de388719a5096fb`
- `backend/scripts/parametric_review_handoff.py` — historical blob `22bc43dee07c343bfee6ae439b876338ebd6f5ef`
- `backend/scripts/question_hint_recipes.py` — historical blob `e708b6153e7591d35fe1fec44e3f5f5a77447c75`
- `backend/scripts/question_visual_rollout.py` — historical blob `069c32cbe6a9422a1728fb73082fa63d213cb72e`
- `backend/scripts/reasoning_visual_models.py` — historical blob `2a026e8507a1f7210962b8f4bea9cace7d8363b7`
- `backend/scripts/recover_interview_candidates.py` — historical blob `79ac3cb246d49c2f625db0f637ca67c9649a5557`
- `backend/scripts/register_review_candidates.py` — historical blob `e738733d31e26aeef6541deb0c23705336363d1d`
- `backend/scripts/run_founder_question_inventory.mjs` — historical blob `c9d735da4948c30d2f72b2bb96e907c5e9e01fab`
- `backend/scripts/stage_parametric_review.py` — historical blob `395129bfe28b77e5f708095b343f3b3e3024d337`
- `backend/tests/test_assessment_closure_recipe_checkpoint.py` — historical blob `d122e582d963872b43f207465d2c83281e4dada0`
- `backend/tests/test_concept_assessment_scope.py` — historical blob `ed0d4ccd84e153d5a9dcbf25cc18894e65c95e87`
- `backend/tests/test_content_duplicate_identity.py` — historical blob `a02e2ccbc350a35c937db422cb62a2c8d928aa47`
- `backend/tests/test_dsa_teaching_traces.py` — historical blob `0869b5bf34fc11efed847e4e5f01ccdbe6f3dbd5`
- `backend/tests/test_mission_rollout.py` — historical blob `ff64ed70049b6ea6f7921d28dd6182c72b8f1d49`
- `backend/tests/test_parametric_review_handoff.py` — historical blob `bfc74e2d0c08374b57763a759166befd4e9fe87d`
- `backend/tests/test_practice_visuals.py` — historical blob `97f6490ae6c8d275a1cc6683d47873772b07628f`
- `backend/tests/test_practice_walkthrough.py` — historical blob `55715643e1ebc8aeed807886161fb425794b5a6d`
- `backend/tests/test_pseudocode_teaching_traces.py` — historical blob `5c86429ae1d0d3d61ad93af3b6444b264f71dc68`
- `backend/tests/test_public_content_export.py` — historical blob `7d069fcb8480776d8967bbda3963bd7384fdbb42`
- `backend/tests/test_question_governance_postgres.py` — historical blob `5109b57f725a39ac7285052f3b5521b21955057e`
- `backend/tests/test_question_visual_drafts.py` — historical blob `8d2574b8453afa1a32ef5c2482c278e197318b77`
- `backend/tests/test_question_visual_rollout.py` — historical blob `7dad7efbd2192352c78512f7749a059945aaa1bc`
- `backend/tests/test_question_visual_v2.py` — historical blob `17384cd07904f0d332a9e28afa34081661fa773b`
- `backend/tests/test_register_review_candidates.py` — historical blob `c8499530b374205302f8d1231494f5aec8b9699a`
- `backend/tests/test_rollout_activity.py` — historical blob `b7be09f0f19561f325a80b786e910bd7b8fcd096`
- `backend/tests/test_rollout_formative_guidance.py` — historical blob `9cce2e310c0c9b8769baacd88e69dfaccd475434`
- `backend/tests/test_source_analysis.py` — historical blob `40323bc51de4281c8d5ebef0255f3d7d31fb458d`
- `docs/content/production-rollout/EXECUTION_TRACKER.json` — historical blob `c03e66f14be596991243a92f242b467fc8f1d26b`
- `docs/content/production-rollout/QUESTION_EXECUTION_TRACKER.json` — historical blob `132af2d9ac1b31ff05dc57b935d261e815bd4d30`
- `docs/content/production-rollout/QUESTION_VISUAL_DRAFT_CHECKPOINT.json` — historical blob `d66286e201e5f12d9d53e4947d38a552d7f48f41`
- `docs/content/production-rollout/STATUS.md` — historical blob `de7d4ce10e284f940bf5390689d428bbaad3a676`
- `docs/content/QUALITY_MISSION_ROLLOUT.md` — historical blob `1442022d5e7ba2b5a8a96b5c643b6726c760a3f3`
- `frontend/scripts/browser-labs/harness.tsx` — historical blob `b5b383d2a385cca92e2165265c0b2c997c23ff13`
- `frontend/scripts/browser-labs/index.html` — historical blob `e6076891df4473e18ab1c5c142fe6a4561375a9b`
- `frontend/scripts/browser-labs/README.md` — historical blob `7e54702639658b067db3454d01fbb5b3341a7d87`
- `frontend/scripts/browser-labs/trace-harness.tsx` — historical blob `94d6c1c421f7d43042a7809972e8c1c40bb5c09e`
- `frontend/scripts/browser-labs/trace.html` — historical blob `9479272a520496fb772f768efe2788f5db2ea0e6`
- `frontend/scripts/browser-labs/verify-trace.mjs` — historical blob `ad366caac7e3cf80f89c972b5a50727dbc5ad644`
- `frontend/scripts/browser-labs/verify.mjs` — historical blob `a3e378b08035ad46d0deba85ed08d14dfa89b88e`
- `frontend/src/components/learning/BrowserDiagnosticReview.test.tsx` — historical blob `424919d0291f5bf143a95f5cd4685945e7c0b93b`
- `frontend/src/components/learning/BrowserDiagnosticReview.tsx` — historical blob `6d2ee6b8931c1c440ebfa799cf78c20e2441e507`
- `frontend/src/components/learning/CresnelDoubts.test.tsx` — historical blob `cac33a4fa5dda01de3d70e05d45ad476dbd26bec`
- `frontend/src/components/learning/CresnelDoubts.tsx` — historical blob `18cf489fef02504a7edbe828891f8c26f25b3500`
- `frontend/src/components/learning/DryRunReplay.tsx` — historical blob `0951ded94b029fab4e6923f20b624910a29f7740`
- `frontend/src/components/learning/foundation-labs/foundationVisual.css` — historical blob `2c0cc6741c95a4e9fb85d3f84955da1dde659949`
- `frontend/src/components/learning/foundation-labs/rolloutActivityInteraction.test.tsx` — historical blob `96d1472e72088e3480b70a0636321dc614d7f8d8`
- `frontend/src/components/learning/foundation-labs/rolloutActivityModel.ts` — historical blob `b5b406ef280ab85f0069ba586967e46e849e4370`
- `frontend/src/components/learning/foundation-labs/rolloutActivityRegistry.test.ts` — historical blob `4ef8fa03b350a7116e4f13c5c30e0dd62f47d30a`
- `frontend/src/components/learning/foundation-labs/rolloutActivityRegistry.ts` — historical blob `645fc4280406f65d17b2e6ba461af58bb1415de9`
- `frontend/src/components/learning/foundation-labs/RolloutActivitySlot.tsx` — historical blob `96e69ff06278e4f1f202a64df606e669a188dabd`
- `frontend/src/components/learning/foundation-labs/rolloutDsaLabIdentities.test.ts` — historical blob `d0cf16b4cfb36e711a0aee817a824ad97c6287c5`
- `frontend/src/components/learning/foundation-labs/rolloutDsaLabIdentities.ts` — historical blob `2d881260ea2c3f96475dfe48a830358996fd9068`
- `frontend/src/components/learning/foundation-labs/rolloutQuantLabs.ts` — historical blob `d81e45e49ce558774762560a8b912782cbb314aa`
- `frontend/src/components/learning/foundation-labs/rolloutReasoningLabs.ts` — historical blob `b6dd064bf68e1203f9c626eea53091982fab2e06`
- `frontend/src/components/learning/foundation-labs/rolloutSystemsLabs.ts` — historical blob `725a4408c7b754d00bf8e01098942609d2351a59`
- `frontend/src/components/learning/foundation-labs/rolloutTextLabs.ts` — historical blob `d1c9939178b7b0654f0785e91c02e5da5c699edc`
- `frontend/src/components/learning/NotebookProgram.test.tsx` — historical blob `23d55bdd8c67356a7e60b08989584485e0b796e2`
- `frontend/src/components/learning/NotebookProgram.tsx` — historical blob `99d75e5decc92d895ff7a5611b8cb688bdd8c51d`
- `frontend/src/components/learning/PracticeExplanation.test.tsx` — historical blob `f82c9169774f09c2ce73876493676dd88084b781`
- `frontend/src/components/learning/PracticeExplanation.tsx` — historical blob `99111c46d8ac7759f1ce7977a9c95cb695d34581`
- `frontend/src/components/learning/PracticeVisualSequence.test.tsx` — historical blob `7869902ae4831e105d039872480ea70fb4fa2f5d`
- `frontend/src/components/learning/PracticeVisualSequence.tsx` — historical blob `192ade1cad5479b38c821fc3db893436d202f7a6`
- `frontend/src/components/learning/ReferenceSourceReview.tsx` — historical blob `bd36554ec566f8c97b6ab5139a0095147cfa56fe`
- `frontend/src/components/learning/TimedAnswerReview.tsx` — historical blob `9839f466e29552678796d7bcaff4d167aaf97aeb`
- `frontend/src/components/learning/VisualState.tsx` — historical blob `1abb603153a7a15ef156db38e12d33c1581ff32f`
- `frontend/src/utils/cresnelContext.mjs` — historical blob `ab9ff4d22cd7cafb72e88c5d1409be4ad0ed14ba`
- `frontend/src/utils/cresnelContext.test.mjs` — historical blob `97db44ea6e12e5cb99781130be02d2e3c85c122f`
- `frontend/src/utils/dryRunModel.d.mts` — historical blob `3f91256c6933af8cfb7aa7bbc31989f1791f498d`
- `frontend/src/utils/dryRunModel.mjs` — historical blob `7167b5b9f0ff68c1d83700fa7f824d0add7f83d3`
- `frontend/src/utils/dryRunModel.test.mjs` — historical blob `2eb1b4861e13a87fad18f30221746d451e93f9f9`
- `frontend/src/utils/learningTimeline.mjs` — historical blob `cea3a480a2d2231b1dc628fca948ea79f702da05`
- `frontend/src/utils/pythonTraceHarness.mjs` — historical blob `3724b9c301e8d03fbcda2847bbb8ed92dc3ab6f6`
- `frontend/src/utils/pythonTraceHarness.test.mjs` — historical blob `b20c0bd3eb72fba27e6df1414f30d080dfd89c5f`
- `frontend/src/utils/questionVisualCorpus.test.mjs` — historical blob `2c9b563b340d47965f385244ba0df01e0a0d57ed`
- `frontend/src/utils/tracePresentation.d.mts` — historical blob `aca1285f0a8519fc65a6baeb25f0a63241e1be54`

## Audit limitations
Read-only GitHub blob/manifest comparison; no tests, deployment, human review or production eligibility run. This is a bounded Dec 21 checkpoint comparison, not exhaustive history of every Dec 15–21 branch or uncommitted local work. Old status explicitly records blockers. Do not regenerate already-recovered material or treat mapping alone as implementation. The canonical release and architecture locks remain binding.
