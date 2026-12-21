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
