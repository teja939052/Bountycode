# BountyCode unified learning and intelligence blueprint V1

Proposed implementation plan, not a production certification. Preserve the Cresnel V1 lock at https://e415ab61.bountycode-java-notebook.pages.dev/. Four engines are logical modules, not new microservices. One skill graph, one versioned content registry, one evidence writer. Reuse existing canonical packages and avoid duplicate skills or employer-specific copies. Initial five Cresnel drafts remain unpublished.

## Shared runtime
Cresnel original bird, blossom notebook, one primary action and separate doubts. Feel → Discover → Predict → Build → Break → Transfer → Return. Each scene binds a semantic anchor, concise narration, deterministic visual state, allowed action, feedback, hint and fallback. Meaningful motion, accessible controls, reduced motion, forward/back/reset/cancel. After progressive hints give explanation and a fresh formative attempt; no endless guessing. Extend GuideCreature, CaptainConcept, foundation-labs registry, MemoryDiagram, CodeTracer, GuidedTraceLab and existing widgets. Use versioned parameter schemas, pure reducers and snapshot-derived animation. No custom UI per lesson; upgrading a shared primitive improves compatible lessons. Version changes and test affected bindings.

Primitive families: CodeSync; memory cells/reference arrows; array/matrix/pointer; expression/calculation; branch/flowchart/truth table; counter/loop; stack/call/recursion; queue/deque; hash; tree/graph; DP; algorithm race/operation counts; SQL relations/join/group; OS timeline/page table/resource; network packet/path; aptitude ratio/number line/work/time/probability; reasoning arrangement and verbal evidence annotation. Reuse existing registry before creating any primitive.

## Problem engine
Extend QuestionRenderer and released question/assessment services. Canonical metadata: skill, prerequisites, difficulty, item family, version, source/license, constraints, input/output, examples, format, solution reference, staged hints, misconception/probe links, independent eligibility. Render choices, numeric, text, output/pseudocode, ordering/Parsons, trace, coding, SQL and domain interactions. Worked solution journey: understand → brute force → insight → visual trace → code → edge cases → complexity → transfer. Record assistance. Formative answers can be public; private keys/tests and unreleased independent items cannot reach CDN or browser. Server-owned encounters and trusted scoring only. Seeded variants require reviewed generators, bounds/property checks, family policy and provenance. No LLM-canonical bank or invented employer attribution.

## BountyForge
Preserve existing browser-first C/C++/Python/Java runtime and staged integration; lazy-load selected language, adaptive prewarm, cache versioned artifacts. Explicit run/cancel, worker isolation, bounded time/memory/output, no secret/network access. SQLite sandbox is dialect-specific. Trace contract: run ID, code hash, language/runtime, source location, step, stdout/stderr, diagnostic category, bounded variable/stack/heap deltas where supported, completeness/termination. Authored deterministic traces first, then validated student-code subsets per language. Acorn parses JavaScript, not all four languages; C/C++ and Java need appropriate instrumentation/debug support, Python tracing has limits. Never fabricate trace states. AST differences are evidence clues, not diagnoses. Algorithm race illustrates operation counts under stated assumptions. Official code scoring stays in isolated trusted judge.

## Diagnostic intelligence
Use cognitive_diagnosis, misconception_intelligence, cognitive_evidence, cognitive_tutoring, assessment_engine, mastery_engine, daily_planner and canonical writer. Observe → classify infrastructure/syntax/runtime/logic/edge/complexity errors → competing hypotheses including unknown → reviewed discriminating probe → targeted visual repair → fresh independently graded distinct-family retests → delayed retrieval/transfer. Wrong answers alone do not establish a misconception. Record assistance, exposure family, content/runtime version, event/encounter/operation IDs and policy. Deduplicate and validate transactionally; only canonical writer changes mastery/SRS/repair/rewards. Guided success is formative. Reuse existing BKT/PFA/HLR research, keep uncalibrated policies advisory until held-out chronological learner-disjoint evaluation, uncertainty/calibration and delayed transfer evidence. Persist planner snapshots and reconcile asynchronously; respect eligibility, time, prerequisites and available released inventory. No fabricated missions.

## Hybrid reliability
Browser: eligible shell, public released lessons, formative practice/compiler, cached scoped summaries, pending low-risk practice events. CDN: immutable public content and runtime assets. Supabase Auth direct session; RLS-scoped reads and narrowly authorized low-risk writes; secret/service_role keys server only. No direct client mastery/score/payment writes. Edge: lightweight authenticated routing/cache, optional quota-bounded AI proxy, signed/idempotent payment handling via canonical server processing. FastAPI/authorized server: evidence transactions, official assessments/judge, planning/advanced diagnosis. No duplicate writers. Cached offline practice clearly marked pending sync; reconcile version conflicts and clear private cache on logout. Trusted assessments may be unavailable during outage; never pretend accepted. AI answers advisory, reviewed/cache-first, minimized context and budget limits; no arbitrary tool/code execution. Preserve backend before launch. No guaranteed zero cold starts, zero cost or 5,000 concurrent students on free tier. Provider references: https://developers.cloudflare.com/workers/platform/limits/ ; https://render.com/docs/free ; https://supabase.com/docs/guides/database/postgres/row-level-security .

## Curriculum planning target (not a verified inventory)
- Computational thinking and foundations: 160
- C: 100
- C++: 110
- Python: 120
- Java: 130
- DSA and complexity: 400
- Pseudocode: 130
- SQL and DBMS: 150
- OS and networking: 120
- OOP, software engineering and Git: 80
- Quantitative aptitude: 200
- Logical reasoning: 160
- Verbal: 100
- Interview and OA integration: 40
Total 2,000 lesson targets, subject to canonical audit. Existing 548 package files are not 548 certified lessons. Count lessons separately from scenes and questions. Company tracks are projections, not duplicate curriculum.

## Release order
- P0: Canonical inventory and contracts
- P1: One Cresnel scene runtime and one problem renderer; integrate initial five
- P2: Golden 20, representative primitives, verified examples and reviewed assessments
- P3: Diagnostic vertical slices and canonical evidence/retest integration
- P4: Frontend-first startup, scoped synchronization and backend outage resilience
- P5: 100-lesson pilot and actual student/device/load tests
- P6: 200–300 candidate batches, item-level review and release
- P7: Advanced tracing and optional retention modes
Launch critical: core teaching/question runtime, compiler reliability, trusted evidence/assessment, startup resilience. Defer broad arbitrary-code tracing, peer duels (signaling/TURN can incur costs), advanced OA analytics and experimental AI policies until validated.

## Per-item gates
Schema + canonical skill/version mapping; real registered anchors; factual and pinned-language execution checks; correct trace/solution/hints/edge cases; deterministic replay; accessibility/device tests; provenance and duplicate/family review; no private answers leaked; server assessment resolution; human review with hash-bound approval through existing trust gates. No automatic TRUSTED/PUBLISHED promotion. Batch ledger: draft, validated, reviewed, released; rollback compatible versions. Measure mobile cold/warm, time to interaction, p95 APIs, frame/trace cost, failure/reconciliation and cohort concurrency. Measure first unassisted success on fresh families and delayed transfer, not engagement alone. No blanket claims of production readiness.

Audit scope: selected source files and repository paths, not a full endpoint or deployment audit. No runtime code, database migrations or production modifications in this planning commit.
