# BountyCode — Founder vision and implementation contract (December 16, 2026)

## Authority and scope
This is the active product authority. The October vision lock, PRD, fixed pirate UI and legacy MongoDB/PayPal architecture are historical, not active requirements. Preserve service-company focus, shared skill graph, trusted content and deterministic evidence. This contract and its current linked specifications supersede earlier plans where they conflict; no launch date is implied. It is a product contract, not a claim that the platform satisfies it.

## North star
Transform a beginner into a student who independently understands, solves and transfers unfamiliar problems and demonstrates placement competence. One curriculum. Two preparation lenses. One intelligent learning engine. Student learning outcomes outrank lesson counts, commits, animations, or deployment status.

## Student journey
1. Authenticate; select academic year 1–4 and immediately show the corresponding illustrative roadmap.
2. Collect self-reported beginner/intermediate level, preferred C/C++/Python/Java language, goals/company targets, available minutes and days. Self-report is not mastery evidence.
3. Present a manageable Today plan, weekly forecast and a graphical voyage map. No compulsory upfront diagnostic. Optional diagnostics and natural formative interactions provide evidence for appropriately gated decisions.
4. Teach purpose and intuition first. Why → Understand → Experiment → Connect → Verify → Solve → Continue. Use relevant subsets of Feel/Discover/Predict/Build/Break/Transfer/Return. Do not force a simulation, quiz or animation onto every concept.
5. Keep formative learning, independent practice and independent assessment distinct. Use progressive hints that do not give away the answer, worked explanations after appropriate attempts, language-specific implementations, complexity, edge cases and transfer tasks.
6. Persist server-verified evidence. Diagnose mistakes or uncertain knowledge, select repair, retest with a fresh question family, schedule spaced retrieval and update readiness. Let the learner resume across devices.
7. Use unified pattern preparation and company/role blueprint lenses over the same canonical skills/questions/evidence, not duplicated courses or separate planners.

## Curriculum
Computational thinking and pseudocode; language foundations (C, C++, Python, Java), OOP, libraries and data structures; DSA patterns and independent solving; SQL and DBMS, OS, CN, Git and software engineering; quantitative aptitude, reasoning, verbal; HR/technical interviews and company-style mocks. Beginner-to-placement progression is prerequisite/evidence driven, not fixed weeks or arbitrary readiness gates. All four languages need appropriate teaching and runnable, reviewed examples; no label-only language switching. Target initial company lenses: TCS, Infosys, Wipro, Accenture, Cognizant, Capgemini, HCLTech, Tech Mahindra, LTIMindtree, IBM, Deloitte, CGI, Mphasis, Hexaware, Persistent, Virtusa, NTT DATA, DXC, Coforge, Genpact. Company claims need traceable sources; original pattern practice is not an actual past exam question. Coverage targets are planning goals, not publication criteria.

## Ownership and security
- PostgreSQL-only learner state. One canonical skill identity and acyclic prerequisite graph, one content catalogue and immutable versions, one evidence writer, one next-action owner, one SRS writer, one reward writer. Reuse existing canonical services; do not introduce parallel Academy, planner, or tutoring authority.
- BKT probability, demonstrated mastery, retention and weighted company readiness are different measures. Preserve established evidence thresholds and orchestrator policies unless a documented, tested change is approved. No click-based mastery.
- Grading and activity/encounter identity are server-authoritative; authenticated ownership, atomic/idempotent writes and replay handling are mandatory. Private answer keys and hidden test cases never enter student DTOs.
- Serve only TRUSTED and PUBLISHED questions; follow the established content trust and release boundary for lessons. Automated checks do not substitute for human review. AI-authored drafts remain in intake until approved. No fabricated company mapping, raw copyrighted question copying or bulk trust promotion.
- Cresnel is the original repository bird and an advisory, grounded storytelling guide. Use short narration, visual interaction, optional voice and separate contextual doubts. It uses authorized public lesson context, progressive hints and deterministic assistance restrictions. It cannot grade, award mastery/rewards, choose next action, change readiness or bypass release/assessment controls. Provider failures have an authored fallback. No generic chatbot as the main learning experience.
- Purposeful motion, accessible controls, reduced motion, mobile responsiveness and subject-specific interactions over generic templates. Appearance and layout are changeable independently of content and intelligence. Streaks and badges reflect genuine progress; gamification is a retention layer, not a separate economy or curriculum.

## Initial gap register (not an exhaustive audit)
Baseline inspected: main 194587f4f522d1455f64ac1a53cba855ec0c433a.
- P0 verified source gap: frontend/src/services/api/experience.ts has unavailable server submission, session-grounded coaching, interview and default command paths. Reconcile typed adapter with actual canonical authenticated endpoints; no fake success.
- P0 verified source gap: backend/app/services/daily_planner.py explicitly lacks connected durable daily mission history. Persist/resume missions and link completion to canonical evidence; weekly forecasts must not claim reserved future completion.
- P0 previously observed live DB gap: no PUBLISHED question_metadata rows at prior inspection; recheck live inventory and release provenance. Never auto-promote intake to fill empty views.
- P0 release gate: CI and Learning Experience workflows reported failures. Diagnose, retain meaningful tests, verify on clean checkout and PostgreSQL. A successful deploy/authentication is not full product acceptance.
- P1 audit needed: end-to-end year roadmap and preference influence, four-language beginner progression, subject-specific teaching depth, per-skill assessment and transfer, repair/retest/SRS, 20 company lenses, timed mocks/interviews and verified readiness; identify actual connected versus isolated functionality.
- P1 audit needed: compiler isolation/availability, Cresnel permitted-context/voice integration, analytics and metrics, performance, accessibility and cross-device resume.
- Do not merge newer experimental runtime branches wholesale. Compare against production, extract useful changes, validate behavior, preserve working auth and deployments.

## Definition of done for each implementation batch
Name the vision requirement and concrete learner outcome; identify current owners and paths; implement a vertical slice using the existing canonical services; test normal, failure, authorization, replay and content-release boundaries; verify frontend/API/database journey with real state; report evidence and remaining gaps separately. A document, compile, screenshot, fixture, branch merge, or generated lesson alone does not satisfy runtime acceptance. Do not declare a batch production-ready with failed or unrun mandatory tests. Keep main stable; work on development branches and merge reviewed compatible changes. Never invent test results or human approval.

## Current architecture extensions
- [Unified learning and intelligence](BOUNTYCODE_UNIFIED_LEARNING_BLUEPRINT_V1.md): one reusable runtime and browser/CDN/edge/backend responsibilities.
- [Placement mastery](PLACEMENT_MASTERY_INTEGRATION_V1.md): revised 2,000-lesson and 10,000-question targets, 20 company lenses and progressive independent assessments; this allocation supersedes older targets.
- [Modular monolith and visual engine](MODULAR_MONOLITH_VISUAL_ENGINE_V1.md): shared primitives across questions, hints, solutions, lessons and repair.
- [Experience architecture](EXPERIENCE_ARCHITECTURE_V1.md): independent presentation manifests and scoped redesign; no permanent skin lock.
- [Cresnel baseline](CRESNEL_V1_DESIGN_LOCK.md) and [Learning engine constitution](LEARNING_ENGINE_CONSTITUTION.md): guide, content, evidence and release invariants.
These extensions specify intended implementation, not verified coverage or production deployment. Existing runtime and release gates must be validated before rollout.
