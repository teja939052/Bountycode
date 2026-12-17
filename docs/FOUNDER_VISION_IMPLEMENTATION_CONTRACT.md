# BountyCode — Founder vision and implementation contract (December 6, 2026)

## Authority and scope
This companion to [Vision Lock](BOUNTYCODE_VISION_LOCK.md) and [Service-based PRD](PRD_SERVICE_BASED_V1.md) records the founder's later November 28 and December 4–6 decisions. Preserve their service-company focus, shared skill graph, trusted content and deterministic evidence. Where older wording conflicts, the explicit updates below govern implementation. The historical October launch date is not a current release promise. This document is a product contract, not a claim that the platform satisfies it.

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
- Captain Byte is an advisory, grounded teaching companion (voice-first/voice-only learner interaction per founder direction). It uses authorized public lesson context, progressive hints and deterministic assistance restrictions. It cannot grade, award mastery/rewards, choose next action, change readiness or bypass release/assessment controls. Provider failures have an authored fallback. No generic chatbot as the main learning experience.
- Premium light UI, purposeful smooth motion, accessible controls, reduced motion, mobile responsiveness; subject-specific interactions over generic templates. Voyage map, streaks and badges reflect genuine progress. Gamification is a retention layer, not a separate economy or curriculum.

## Initial gap register (not an exhaustive audit)
Baseline inspected: main 194587f4f522d1455f64ac1a53cba855ec0c433a.
- P0 verified source gap: frontend/src/services/api/experience.ts has unavailable server submission, session-grounded coaching, interview and default command paths. Reconcile typed adapter with actual canonical authenticated endpoints; no fake success.
- P0 verified source gap: backend/app/services/daily_planner.py explicitly lacks connected durable daily mission history. Persist/resume missions and link completion to canonical evidence; weekly forecasts must not claim reserved future completion.
- P0 previously observed live DB gap: no PUBLISHED question_metadata rows at prior inspection; recheck live inventory and release provenance. Never auto-promote intake to fill empty views.
- P0 release gate: CI and Learning Experience workflows reported failures. Diagnose, retain meaningful tests, verify on clean checkout and PostgreSQL. A successful deploy/authentication is not full product acceptance.
- P1 audit needed: end-to-end year roadmap and preference influence, four-language beginner progression, subject-specific teaching depth, per-skill assessment and transfer, repair/retest/SRS, 20 company lenses, timed mocks/interviews and verified readiness; identify actual connected versus isolated functionality.
- P1 audit needed: compiler isolation/availability, Captain Byte permitted-context/voice integration, analytics and metrics, performance, accessibility and cross-device resume.
- Do not merge newer experimental runtime branches wholesale. Compare against production, extract useful changes, validate behavior, preserve working auth and deployments.

## Definition of done for each implementation batch
Name the vision requirement and concrete learner outcome; identify current owners and paths; implement a vertical slice using the existing canonical services; test normal, failure, authorization, replay and content-release boundaries; verify frontend/API/database journey with real state; report evidence and remaining gaps separately. A document, compile, screenshot, fixture, branch merge, or generated lesson alone does not satisfy runtime acceptance. Do not declare a batch production-ready with failed or unrun mandatory tests. Keep main stable; work on development branches and merge reviewed compatible changes. Never invent test results or human approval.


## December 17 recovery scope correction — full founder target, not a batch count

The 32-batch roadmap is an organizational milestone, not a completion criterion. The founder's December 16 vision remains in scope. Reconcile the existing curated and historical banks before expanding; do not replace them with synthetic variants. Count distinct canonical, trusted, published items only toward the 10,000 release target, separating raw records, exact/semantic duplicates, unverified candidates, independent families, released inventory and launchable formats. Do not count language variants of the same coding contract as additional questions.

| Domain | Question target |
|---|---:|
| DSA | 2000 |
| C | 400 |
| C++ | 400 |
| Python | 400 |
| Java | 400 |
| Quantitative aptitude | 1500 |
| Logical reasoning | 1200 |
| Verbal | 700 |
| Pseudocode | 900 |
| SQL/DBMS | 700 |
| OS | 350 |
| Networking | 350 |
| Software engineering | 300 |
| Interviews | 400 |
| Total | 10000 |

The original 500 coding-problem collection requires equivalent C/C++/Python/Java implementations, contracts and tests, not 2000 counted language copies. The full curriculum target is 2000 reviewed lessons. A source-bound story, animation or formative draft is not a published lesson.

### Mandatory remaining workstreams and acceptance
- Content: reconcile existing banks, correct and deduplicate, map canonical skills and prerequisites, attach graded contracts, staged hints, explanations, misconception and transfer metadata; review per applicable format; verify distinct released and launchable totals by domain.
- Delivery: immutable atomic JSON, small manifests/index shards, Cloudflare CDN, bounded memory and IndexedDB caches, constrained prefetch, revocation/version checks and safe online fallback. Public content requires exact release and public distribution approval; private grading keys, hidden tests and official assessment payloads remain server-side. Measure cold/warm/mobile loading. The repository public manifest currently has count 0; the exporter is not a live content rollout.
- Question intelligence: reusable visual models with input manipulation and deterministic reversible snapshots, trace player, dry-run tables, algorithm/complexity models, AST source analysis, recorded execution where supported, progressive hints, error explanations, bug hunts, Parsons tasks and contextual Cresnel guidance. Label illustrative models separately from measured runtime; do not fabricate execution or evidence. Require suitable explanations for every question, not forced animations for unsuitable formats.
- Learning intelligence: skill graph, optional level detection, evidence-based planner, mastery, misconception diagnosis, repair, fresh retest, SRS, transfer, readiness and cross-device resume. One canonical writer per authority.
- Company preparation: all 20 named company/role lenses over the same bank and skill graph; blueprint coverage, pattern practice, timed OA, technical/HR interview, Arena and verified evidence; never claim unsupported employer attribution.
- Execution and UX: BountyForge four-language practice, trusted server grading, responsive and accessible navigation, purposeful Cresnel movement/voice, offline-safe public learning, actual authenticated mobile/desktop student flows.
- Final release: exact content and CDN inventory, schema/security checks, full native and browser regression, isolated PostgreSQL and real authenticated integration, provider performance/capacity, physical mobile tests, deployment/rollback evidence. Human review and explicit production authorization remain mandatory.

Organize subsequent work into cross-domain vertical slices. Each batch must report actual changes, tests, remaining gaps and counts by release state, rather than a percentage inferred from batch numbers.
