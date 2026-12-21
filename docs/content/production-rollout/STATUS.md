# Curriculum rollout — all 2,000 draft slots integrated

Base: f43221f. Branch: codex/quality-audit-scalability. No main, production, BountyOps or approval changes.

| Batch | Candidate modules | Checkpoints |
| --- | ---: | ---: |
| 001–002 | 800 | 160 |
| 003 | 400 | 80 |
| 004 | 400 | 80 |
| 005 | 400 | 80 |
| Total | 2,000 | 400 |

All allocation targets now match. Final 145 slots comprise 138 original formative drafts (Java 10, CT 60, pseudocode 30, quantitative aptitude 2, reasoning 23, interview/OA 13) and seven existing source records in quant, reasoning and interview. New drafts use existing Kinetic format, concrete worked examples, paired formative decisions with authored hints, separate formative checks and transfer tasks; Java uses runnable A/B cases. Paired choices are explicit low-stakes decisions, not independent assessment questions. The 196 shared-programming drafts remain unassigned; no domain relabeling. Exact title/ID disjointness is checked but semantic uniqueness and human pedagogical review remain required.

Four existing DSA lessons (difference arrays, fixed sliding windows, topological sort and union-find) now include two genuine executable variants for each of C, C++, Python and Java. Their unpublished source versions were bumped to 1.1.0 and checkpoint digests refreshed. Restore the existing binary-search comparison data provider with true inspected-position counts, not timings. A shared adapter now orders 246 exact-match exercises as formative predictions before the worked reveal, with contiguous step numbers; these are not fresh independent evidence. All changes use canonical graph/release/adaptation owners.

Verification:
- 4,104 focused backend tests passed, one pre-existing canonical draft-bank normalization test failed (duplicate case-insensitive options in concept.interview.expand.sql.020.v1). No question bank edit or relaxed assertion.
- 14,000 real ASGI preview/formative/release-boundary requests, with isolated auth and no DB mutation.
- 663/663 frontend unit tests and TypeScript passed; prior two comparison tests fixed.
- 52/52 stdout fixtures executed: 24 C/C++/Python and 28 Java 21 source-launcher cases. 25 targeted C/C++/Python language-lens/coverage tests passed. Strict javac --release 17 unavailable; mandatory Java test remains in suite.
- Two isolated PostgreSQL 16 tests passed, covering authenticated independent assessment and foundation planner journeys with real synthetic ORM state; the disposable local server was stopped. No production data used.
- 2,000 canonical graph mappings, no unknown prerequisite references or graph cycles. 0 production-approved/release-eligible modules.

Remaining release gaps: 96 activities still specification-only, 26 existing labs require browser verification, 1,242 modules lack valid exact-scope independent assessment drafts (758 have draft candidates, not trusted published supply), 2,000 need human lesson approval. Full native/browser compiler parity, visual pedagogical depth, semantic originality, staged/physical-device journeys and production migration gates not certified. Canonical question-bank authoring, tagging and approval are human-owned under AGENTS.md. Do not substitute generated formative checks for approved independent questions.

Run from backend: `python -m scripts.audit_mission_rollout --batch all` to regenerate source-bound review queues; `--live` only for an authorized configured database. Exact candidate identities are in the five manifests and the execution tracker. No deployment or release implied.

## Cresnel deterministic guidance, practice review and compiler handoff

Continuation from the complete draft allocation (remote commit 5935c5e). No lesson source versions, question bank, approvals or canonical evidence policy were modified.

- All 2,000 source-bound modules contain 2,004 authored practice items, 2,000 distinct lesson knowledge-check items, 4,004 answer explanations, 8,008 authored hints (two per item), and 2,000 transfer tasks. The formative practice projection conservatively removes an exact literal answer/explanation duplicate; 4,007 practice hints remain, with at least one for every practice item. The other 4,000 authored hints belong to formative checks and remain private before submission; the audit flags 46 exact duplicates in those private hints. This narrow duplicate guard is not semantic hint or answer correctness verification.
- Cresnel's context now includes the current visible question; the guide offers the same sequential hint state as the lesson. After a valid formative practice attempt, the student can reveal the reviewed answer/explanation after exhausting hints, then retry. Full formative check submission returns correct-choice feedback, including after an incorrect answer. None of this is independent evidence or grants XP, mastery or readiness.
- 400 five-module groups each contain five existing formative knowledge checks, but these exposed checks are not a new independent checkpoint bank. Canonical checkpoint handoff still requires eligible exact-scope independent questions. 758 modules have structurally valid independent draft candidates; 1,242 lack them. All 2,000 need human review.
- Existing progressive-overload policy remains unchanged: eligibility before ranking, skill-specific difficulty fit, two distinct unassisted acquisition families before reviewed transfer and sequential delayed retention at 7/21/45 days. This is an evidence-sensitive policy, not a validated guarantee of learning or universal item availability.
- All 400 DSA drafts have C/C++/Python/Java teaching lenses, 3,200 authored runnable case specifications. Reconnect ten existing exact identity/version algorithm labs to the current lesson player (same FoundationDemo/Cresnel controls); animate code-case transitions with reduced-motion support. Shared browser notebook now compares the actual runtime stdout to authored output only when unchanged source and empty stdin match the authored case; edited cases get raw observation without invented expected output. No new runtime or external judge.
- The exact canonical topic mapping audit is now part of audit_mission_rollout. It exposes mapped skills and unrepresented canonical IDs in each domain, not a claim of exhaustive placement preparation. High-priority mapping review includes ratio/proportion, simplification, speed/time/distance, DSA queue/deque and shortest path. Broad existing lessons can cover related topics under a different canonical ID; inspect content before adding mappings. SQL window functions, DBMS isolation/recovery, architecture/SDLC/system design and timed OA also require explicit depth review. Do not equate allocation counts or title matches with topic mastery.

Verification: 4,051 targeted backend tests passed (includes all 2,000 module HTTP preview/formative check/release journeys, exact post-submission choices/reasoning, source binding and progression policy); 667 frontend Vitest tests passed, TypeScript passed, and eight Cresnel reference Node tests passed. The notebook output comparison is tested with a mocked runner, not certified WebAssembly execution. Chromium could not launch (installed wrapper points to missing binary); actual interactive browser, physical-device and compiler certification remain open. Existing canonical draft bank failure noted above remains unresolved and was not part of the focused suite.
