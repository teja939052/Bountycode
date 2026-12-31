# BountyCode — FINAL PRODUCT REQUIREMENTS & ENGINEERING CONTRACT
**Version:** 1.6 (locked connected architecture and execution contract) · **Decision baseline:** 2026-12-29 (IST) · **Expanded model-level curriculum and engineering contract:** 2026-12-30 (IST) · **Product owners:** Bhanu Teja and Jagadeesh · **Status:** approved scope by founder direction; implementation and publication remain subject to verification. **One product, one active PRD.** This is not a claim of a production-ready deployment.

## 0. Authority, pinned vision and reference

Read this PRD first for every BountyCode product/engineering task. It supersedes contradictory historical scope, fixed fantasy-world/pirate UI, old curriculum quotas, MongoDB architecture, PayPal-as-required architecture and earlier launch dates. `AGENTS.md` remains binding for engineering and governance. Specific safety, provenance, reward, grading, security and release controls in compatible technical specifications remain binding; report contradictions rather than silently weakening them. The current code and actual tested behavior are implementation evidence, not permission to ignore the intended product or to claim every feature is working. No unrelated BountyOps work, branch deletion, or production mutation under this PRD.

**Immutable design reference:** [Java Foundations Notebook 01–05](final-sprint/references/java-foundations-notebook.html), original Git blob `f979bf996579f291968d8d9cf2b37ead097a6415`, recovered byte-identically from `feature/final-sprint-teja` at `f5379f8ad1cfc0542e52cd5474178c4ba04e7d2d` and identical copy on `feature/final-sprint-jayesh`. This is the pinned authoring/interaction reference, NOT a second production app. Verify hash when replacing. Do not overwrite it; intentionally changed creative reference gets a new version and explicit approval. Reference lesson UI uses light paper/ink, botanical accents, real concept-specific visualizations, synchronized code + flow + state + output and Cresnel guidance. It does not require the same layout or initial color for all subjects. Retain the original examples and physics of the interactions; no generic animation placeholders. The [Cresnel V1 lock](CRESNEL_V1_DESIGN_LOCK.md) remains a supporting artifact. No remote untrusted executable UI in content. Serve previews only with appropriate access and isolation.

**Required authoring and implementation navigation:** [Appendix D — connected module contract](#appendix-d--mandatory-per-module-linked-learning-contract-and-deterministic-intelligence-development-gate) (see Appendix D below; existing audit and deterministic rules), [Appendix E — concrete model curriculum](#appendix-e--concrete-problem-model-curriculum-and-production-authoring-specification-2026-12-30-ist), and [Appendix F — efficient implementation and tracking](#appendix-f--efficient-implementation-state-tracing-and-hard-acceptance-contract-2026-12-30-ist). Start with named problem models, not bulk skill-ID counts. [Appendix G — quantitative aptitude: 338 priority-ordered model outcomes, drive evidence and formulas](#appendix-g--quantitative-aptitude-depth-drive-evidence-and-importance-ordered-authoring-plan-2026-12-30-ist) expands E3 and the original quantitative allocation. [Appendix H — remaining 512 placement-aligned learning models, round mapping, question blueprints and test contracts](#appendix-h--placement-round-curriculum-granular-modelquestion-blueprint-and-shared-learning-intelligence-2026-12-30-ist) expands E4–E8; G + H contain the original 850 named coverage outcomes. [Appendix I — FINAL placement-first coverage, practical transfer catalog, and release gates](#appendix-i--final-placement-first-coverage-freeze-practical-transfer-catalog-and-production-acceptance-2026-12-30-ist) adds 461 practical outcome variants and records the v1.4 scope freeze. **[Appendix J — final implementation playbook](#appendix-j--final-implementation-playbook-screen-behavior-module-recipes-intelligence-algorithms-and-acceptance-fixtures-2026-12-30-ist)** is mandatory for all implementation tasks: 48 additional practical transfer blueprints, 21 screen contracts, 12 Golden module recipes, exact intelligence behavior, persistence and 35 acceptance fixtures. J1 governs current planning counts (1,359 named targets, 2,200 teaching slots, 15,500 question items); earlier planning totals are historical. J does not weaken existing governance, evidence or release rules. All appendices are part of this same PRD.

**Product promise:** BountyCode transforms an engineering student from a beginner into someone who independently understands, solves, debugs and transfers unfamiliar problems, retains knowledge and can demonstrate job-relevant placement competencies. We compete through the teaching and correction loop, not accumulated past-paper dumps, AI-generated answers, generic dashboards or hollow game progress.

**Audience:** Indian Tier-2/3 engineering students, especially service-company and campus placement preparation; all academic years, beginner to advanced. Secondary goals: coding fundamentals and internship preparation. Personalized year/goal guidance but no grade-level assumptions about learner competence. Ethical, original or licensed content, honest evidence-based readiness; do not promise hiring outcomes, expose private keys, or impersonate official exams.

## 0A. LOCKED NORTH STAR — one connected adaptive learning platform (2026-12-31 IST)

**This section is the primary architectural decision and acceptance invariant.** BountyCode is not a collection of courses, question pages, charts or isolated AI features. It is a visual, interactive, adaptive placement-learning system that helps an individual student understand, independently apply, correct, transfer and retain the knowledge needed for their goals. Every feature must advance that journey. Appendix J1 is the authoritative allocation: 2,200 teaching slots, 1,359 named outcomes, 504 canonical skills, 27 domains, 36 units, 15,500 unique planned questions (7,950 formative / 7,550 independent) and 20 company lenses. Older numeric targets elsewhere are historical baselines, not competing requirements. All numbers are planning targets, not publication counts.

### 0A.1 The connected journey and domain coverage

Onboarding (goal, time, language, preferences; no mandatory upfront diagnostic) → Today/plan → meaningful interactive module or due action → guided practice → independent proof → evidence → diagnosis/probe when warranted → focused visual repair → fresh independent retest → delayed retrieval → next plan. Weekly cumulative mixed assessments, company-pattern practice, sectional and full mock OAs, interview exercises and cross-domain transfer feed the SAME evidence pipeline and dashboard; they are not separate products. Students can enter from any eligible surface, resume precisely, browse reference material and pursue a goal without being forced through every lesson in order.

The graph spans C, C++, Python, Java, computational thinking/pseudocode/debugging, all DSA models, quantitative aptitude, logical reasoning, verbal/communication, SQL/DBMS, OOP, OS, CN, Git/software engineering, system design, project/resume and technical/behavioral interviews per Appendices G–J. For each named outcome resolve canonical skill/prerequisite IDs, teaching scenes, aligned formative families, distinct private independent families, transfer models, targeted misconception probes/repair, retest families, revision/mind-map nodes and supported placement lenses. A missing link is a visible coverage gap, never invented content. Company lens membership is many-to-many over canonical skills/items; preserve verified evidence and clearly distinguish pattern relevance from actual employer attribution.

### 0A.2 The architecture: one curriculum graph, one intelligence loop, one student record

- **Knowledge and content:** Existing canonical taxonomy, prerequisite DAG, outcome-to-module-to-item crosswalk, versioned approved content and source/family exposure registry. Content service resolves eligible versions by role, locale, modality, assistance policy, prerequisites and release status. Distinguish module slots, authored assets, unique families/items, vetted coverage and eligible live supply. No duplicate banks or parallel curriculum.
- **Experience and visualization:** Shared light-theme shell and reusable deterministic scene/recipe player (see pinned Java notebook); domain-specific model semantics, stable anchors, prediction, interaction, pause/step/seek/replay/default 1.5×, exact resume, accessible nonanimated equivalents. Model state drives visuals, not arbitrary time/decoration. Same semantic model renders lesson, neutral question, progressive formative hint, worked solution, diagnostic contrast, repair, revision and mind-map; independent screens never receive answers/traces that reveal keys. Actual runtime traces are separately identified and only show supported state. Cresnel is the authored explanation/hint guide, not a planner, classifier or grader.
- **Attempt and assessment:** One server-owned encounter/attempt/grade/evidence contract for module independent checks, weekly cumulative mixed assessments, mock OA sections/full, company practice, diagnostic probes, retests and due retrieval. Resolved question/source/version/family and skill/outcome IDs, modality, assistance/exposure, purpose, grading authority, policy and deterministic result. Formative practice uses the same identity and telemetry but cannot grant independent proof. Never reuse an exposed or near-duplicate family as fresh proof; unavailable eligible supply is a blocker. Weekly/mock test plans use reviewed blueprints, time/difficulty/model coverage and unseen eligibility; results route errors back to their teaching/repair nodes, not just a marks screen.
- **Intelligence:** Existing deterministic planner, prerequisite/candidate catalog, grading/evidence, mastery/BKT, misconception/probe, repair, retest, SRS/retention, readiness and reward owners collaborate by canonical contracts, not direct untracked writes or duplicated page logic. Evidence is durable before recomputation; diagnosis requires discriminating observations and uncertainty handling. Repair is formative, retest is fresh, delayed retrieval measures retention separately. Task choice considers goal/deadline, estimated time, actual independent knowledge, due obligations, prerequisite readiness, forgotten/weak skills, model/difficulty breadth and content eligibility. Prioritize a feasible mixed plan (new learning, repair, retrieval, practice, transfer and assessment as appropriate); avoid repeating mastered easy work or forcing one subject at a time. Explain why each next action was selected, preserve revision/history and replan on evidence, budget or goal change. Core path works with AI APIs disabled.
- **State and surfaces:** PostgreSQL/Supabase owns learner identity and durable account-scoped evidence, checkpoints/drafts, objectives, mastery, review obligations, diagnosis/probe/repair/retest, plan revisions, assessments and entitlements. Idempotent writes and revision-aware reads; authorization on each resource, analytics redacted and asynchronous/reconcilable. Today, Learn/Journey, subject lab, Practice, Assessments, Review, Progress, Placement/Company, Interview and dashboard read coherent projections of the same record. Display completed vs demonstrated vs retained, coverage gaps, due reviews, next action and real mastery/readiness evidence; never recalculate grades/XP/mastery independently in the client. Mind maps connect prerequisites, formulas/definitions, examples, common error patterns, personal due review and transfer links. No promotion on clicks, hints, copied answers, browser runs or animation completion.
- **Runtime and delivery:** One browser-first BountyForge adapter for all four languages and all public/learning workspaces; isolate/cancel/timeout untrusted code, cache immutable versions and warm selected runtime, recover from failure and never attach stale output. Public landing compiler deliberately minimal: language, editor, stdin, visible Run/Stop, output/error, no decorative lesson visualization. Embedded learning view adds appropriate trace when supported. Official assessments use trusted isolated server grading with protected cases. Cloudflare serves versioned safe public assets; no private keys/solutions in client/CDN, no device or C:/D: dependency for production. IndexedDB may cache safe released assets and drafts with sync/revision/staleness policy, never official grade.
- **Presentation:** Mature light theme, distinctive paper/ink identity and meaningful semantic colors; sharp transitions tied to learning state, no childish world maps, decorative gradients, empty badges or generic card grids. Keep real controls obvious, readable mobile/desktop, keyboard and reduced-motion support, clear loading/error/empty/recovery. No parallel preview-only product. The pinned notebook is the behavior reference, not an invitation to restyle everything generically.

### 0A.3 Cross-surface acceptance (must be real, not mocked)

Shared vertical slice: learner fails an unfamiliar arrays/loop-bound problem in weekly assessment or mock OA → trusted grade and one deduplicated observation → distinguish index/boundary, syntax, invariant and language misconception with probes (unknown if insufficient) → planner schedules a targeted visual lesson/repair and appropriate practice while preserving other due study → fresh eligible unseen retest → delayed retrieval → updated Today/Journey/Progress, revision mind map, relevant company preparedness and founder aggregate. Force refresh/relogin and verify the same authenticated state, authorization, no answer leakage, no duplicate evidence/rewards, no fabricated mastery, correct blocked-state when no new family. Repeat equivalent slices for quantitative base error, logical inference, verbal comprehension, SQL join cardinality, OS scheduling, CN and OOP, and each language runtime. Verify cross-domain mixed weekly scheduling and readiness mapping, not just module completion. Use the full Appendix J8 acceptance matrix and actual isolated DB/runtime/browser tests; report unavailable gates truthfully.

### 0A.4 Execution ownership and change control

Two active Codex owners are specified in [CODEX_EXECUTION.md](CODEX_EXECUTION.md). Bhanu Teja (`codex/final-teja`) owns experience, frontend, scene/player, curriculum/content reconciliation, canonical/family mapping, visual bindings and content-side validation (workstreams A+B). Jagadeesh (`codex/final-jagadeesh`) owns shared contracts, backend learner state, grading/compiler/runtime/delivery, intelligence, integration and release verification (workstream C). Both work from verified main ancestry with tested commits, shared contracts and coordinated ownership; reconcile older work without discarding unique changes. The product vision, target allocation, notebook, all release gates and responsibilities are unchanged. No other active roadmap, duplicate product spec, speculative engine, BountyOps changes, unauthorized feature merge or live DB/cloud mutation. Final integration is a tested candidate and joint owner release decision.

**Required two-owner implementation supplement (founder clarification):** [Connected Learning Architecture](CONNECTED_LEARNING_ARCHITECTURE.md), [Bhanu frontend/content prompt](BHANU_FRONTEND_PROMPT.md) and [Jagadeesh backend/intelligence prompt](JAGADEESH_BACKEND_PROMPT.md). They elaborate the cross-subject canonical linking, subject-specific visual language, universal student journey, assessment/diagnosis/repair/retest/retrieval, Today/weekly planning by target date and company lenses. Java notebook is a quality and behavior reference, not one layout/palette for every subject. The PRD remains the single scope authority; no new target or release-policy change.

## 1. Product targets and the decision on how much work

| Target | Decision | What counts |
|---|---:|---|
| Canonical skills | 504 across 27 domains | Current taxonomy; one ID per canonical concept, reviewed aliases |
| Teaching modules | 2,200 planned slots (2,000 original references; 2,158 intermediate; 338 quantitative) | Unique useful source-bound instructional objectives with verified interactions; actual inventory and release reviewed separately; see J1 |
| Major instructional units | 36 | Presentation grouping, not another curriculum service or IDs |
| Existing checkpoints | 400 | Five-module authoring groups; actual independent evidence objectives must resolve |
| Unique question target | 15,500 final planning budget (10,000 original; 11,214 and 15,000 intermediate) | 7,950 formative + 7,550 private independent (subject to real eligible family supply); see J1; no duplicates or fabricated supply |
| Company lenses | 20 | One shared catalogue/skill graph, source-based role relevance, not twenty copies |
| Language support | C, C++, Python, Java | Real local browser runtime for eligible practice; trusted isolated judge for official assessments |
| Depth | D1 understand, D2 apply, D3 combine, D4 debug/optimize, D5 unfamiliar transfer | Higher-order complexity, not five mandatory new modules per skill |

See mandatory Appendix D for the subsequent 83-file structural audit and per-module linked contract: 2,386 unique Kinetic drafts, 291 exact primary skills among selected 2,000 and 314 in the full intake. The current allocation must be rebalanced and gaps reconciled rather than assumed complete.

There are 2,000 unique lesson references in five 400-record manifests: all marked DRAFT_REVIEW_ONLY when verified, and main's hash-bound Kinetic lesson approval list is empty. Therefore **up to all 2,000 rollout items require review**; the number needing edits is unknown until audit. This is not permission to rebuild 2,000 from scratch. Historical reports of 2,204 drafts/548 packages, 2,433 lesson records, 17k+ raw questions, and other branches are different inventory scopes, not additive production counts. The canonical prerequisite graph has 248 explicit entries, leaving 256 canonical IDs without explicit entries; review graph coverage rather than fabricate relationships. Six independent observations is an existing tracker evidence threshold, not a universal mastery pass threshold. A conservative six-distinct-primary-family supply design across 504 skills needs 3,024 reserved items before retries, delayed transfer and retests; 4,500 initial private slots leave 1,476 provisional alternatives. Increase budget if actual eligible family counts require it. No arbitrary quota promotion.

**Launch policy:** release only an actually reviewed, end-to-end verified cohort. Begin with a cross-subject Golden pilot (target 20 representative vertical slices, then 100 reviewed lessons), expand by bounded 200–300 candidate batches or the existing 5-module cohorts, parallel with question reconciliation. 2,200/15,500 planned full-coverage envelope is the target, not the gate to claim a narrower pilot is usable. Clearly label pilot scope and missing content; never claim A–Z launch until real gate counts qualify. Example staffing reality: even a 5-minute human review of 2,000 modules is about 167 reviewer-hours; verify real effort before scheduling. Three days is a rescue/integration deadline, not a license to fake approvals. Do not split a single shared file across competing agents.

## 2. Student journeys and navigation — mature light UI

**Public:** landing communicates outcomes in a working brief tutorial; no invented testimonials/ratings, false visitor counts or hiring promises. Optional first-visit brand intro “The Convergence”: original geometric wordmark, independent glyph reconstruction, metallic sweep; short, skippable, reduced-motion, never block login or use protected assets/music. Login using Supabase Google OAuth; account recovery and session sync are real, not custom auth bypass. No student data in public cache. Verify callbacks, redirects, login/logout and expired sessions. Admin authentication/role protections remain independent of student onboarding.

**Onboarding:** year 1–4 → illustrative year roadmap → goal (Coding fundamentals / Internship preparation / Placement preparation) → preferred language, optional second language, beginner/intermediate self-report → available days/minutes and optional date → company/role targets where applicable → personalized pathway preview → first Today activity. No compulsory diagnostic. Optional skip-able, low-stakes check or learn-first; self-report remains unmeasured. Year map (illustrative): Y1 foundations + CT; Y2 DSA, projects + SQL; Y3 internships/CS depth/placement; Y4 company-focused preparation and mocks. Learner evidence and goals override year suggestions; plan recalculates when preferences change, never discard progress.

**Post-login shell:** One responsive app. Desktop left collapsible navigation, mobile bottom/nav drawer with clear focus and safe areas; persistent command/search, profile, plan status and real next activity. Layout variants per surface, one token system. Primary navigation and destinations:
| Surface | Student experience / required behavior |
|---|---|
| Home / Today | Immediately resumes exact last valid activity; plan in real time budget, next action/reason, due review/repair and capacity warning; weekly plan expandable, edit time; no fake mission or blank loading. |
| Learn / Journey | Goal-driven animated mastery pathway with connected subject strands, concept/units, prerequisite inspector, released inventory and evidence; foundation → models → breadth; search by skill and subject; optional language selection only where authentic. |
| Lesson player | Original Java notebook style when teaching code, appropriate scene for each topic; code, variables, flow, output, prediction, manipulation, deliberate break, repair, transfer, recap/mind map and entry to independent check. Resume exact valid simulation step. |
| Practice | Unified question library, filters/search by skill, difficulty, language, released supply, pattern and company relevance; active selected question, hints, solution walkthrough, run/cancel for code, related repair, not duplicate practice libraries. |
| Subject studios | Quant, logical, verbal as first-class pages, scroll-aware animated section switch, curriculum topics, relevant pattern counts (not measured exam frequency), formula/rule sheets, worked models and practice; SQL/CS/programming use their own appropriate interactive lab layouts. |
| Compiler / labs | Standalone BountyForge accessible with code, stdin, output, errors, tests and trace; integrated with learning, question solving, debugging and official assessment (separate execution boundary). |
| Revision | Due review cards, skill recap/mind map, reference solutions, fresh retrieval, open repair queue, formula sheets and review history; offline reference permitted if released. |
| Progress | Canonical tracker across selected domains: unmeasured/learning/developing/mastered plus release gaps, prerequisites, due reviews, repair status, independent evidence count, coverage by stage, weekly consistency; drill down to actual evidence, no false completion or forced journey. |
| Placement | Unified pattern path and company lens, role/deadline, company-relevant models, unmeasured skill gaps, mock setup, interview prep, project/resume readiness; derived from same curriculum and evidence. |
| Assessments | Independent concept check, checkpoint, unit/subject, mixed OA and reviewed company mocks; clear no-hint state, owner/resume/deadline, progress, server-graded feedback, follow-up. |
| Interviews & career | HR/technical, AI advisory mock/coaching, rubric feedback only when valid grader, resume/project guidance, honest role-specific interview; text-first, optional voice with consent; not a fabricated independent score. |
| Profile / settings | Account, target/date, weekly schedule, language(s), accessibility/reduced motion, data/privacy controls, plan/entitlements, billing history and support. |

**Visual identity:** Mature light theme (ivory/paper, ink, calm restrained palette), semantic distinct lane colors, dark text contrast, readable hierarchy; GSAP purposeful navigation transitions, selection indicator, drawing semantic paths, synchronized model transitions, no purple AI-space backgrounds, decorative gradient/particle spam, childish cartoon worlds or arbitrary level XP gating. The bird is original Cresnel, contextual small guide, not pirate. Visual flow graph or levels are navigation/progress representations, not teaching/mastery engines. Responsive code/visual split desktop and stacked tabs on mobile; controls play/pause/step/replay/jump/reset, default playback preference 1.5×, accessibility reduced motion, keyboard, focus, proper labels, screen-reader descriptions, no motion-only information. All meaning retained on low-end device. Use existing semantic token/slot/primitive registry, design recipes by subject, no copying 2,000 TSX screens. Achievements remain restrained and genuine. No arbitrary remote code in content. A failed service shows retry, status and eligible offline practice; optional small local fallback activity must not falsely write progress or hide outage.

## 3. Curriculum and the full module budget

Placement follows parallel programming/CT, DSA as eligible, aptitude, reasoning, verbal, SQL/CS and professional/interview lanes. Coding foundation narrows scope to programming, CT/pseudocode and DSA; internship adds SQL, CS, engineering, projects and technical interview per existing scope. Extra language reuses shared concepts; no duplicated DSA or evidence credit. Foundations → high-value/recurring models → mixed/advanced → full breadth. Rank using reviewed scope, existing curated authorized source record counts and distinct company associations, prerequisites, learner need and role weights. Tags are catalog associations, not verified frequency. User sees topic coverage honestly; deadline forecasts shortfalls instead of giving fake progress.

| Existing rollout subject | Original source reference allocation | Final teaching slot planning target (J1) |
|---|---:|---:|
| Computational thinking | 150 | 152 |
| Pseudocode | 120 | 122 |
| C | 100 | 101 |
| C++ | 120 | 121 |
| Python | 110 | 111 |
| Java | 130 | 131 |
| DSA | 400 | 408 |
| Quantitative aptitude | 180 | 338 |
| Reasoning | 140 | 146 |
| Verbal | 90 | 96 |
| SQL | 75 | 79 |
| DBMS | 55 | 57 |
| OS | 60 | 62 |
| Networking | 60 | 62 |
| OOP | 60 | 61 |
| Git/SE | 60 | 61 |
| Interview | 90 | 92 |
| **Total** | **2,000** | **2,200** |

**Current aptitude expansion:** Appendix G specifies 338 concrete named model outcomes and their priorities; historical 180 references are audited against the new coverage. Neither 2,200 planned slots nor 338 quantitative model outcomes imply that the additional assets exist, have been reviewed, or must be authored from scratch.

Remaining affected domains (architecture, internet, communication, resume, projects, system design, behavioral, technical/HR, SDLC, shared coding/CS) cross these cohorts. Coverage must be proven by source skill mapping; missing independent objectives are gaps, not labels to add. Required placement core + strong/advanced extension, full canonical breadth retained. Specialist topics (advanced range structures/DP, string algorithms, SQL windows, advanced system design) assigned only after review existing skill mapping and prerequisites. No arbitrary new skill IDs. Appendix A includes all 36 instructional units; Appendix B is the complete advanced-model/assessment matrix; Appendix C contains all 504 existing canonical skills. Runtime ordering remains in `backend/app/services/curriculum_sequence.py` and existing graph; appendix is a pinned readable design snapshot, never parsed as a second registry.

## 4. The learning experience — every module

**Every released module must be independently teachable, assessable, diagnosable, repairable, retestable and resumable using shared canonical engine contracts (Appendix H5).** This is a per-module binding and independent evidence requirement, not permission to build duplicate engines.

Use Golden Java notebook as interaction reference and authoring contract, with reusable domain recipes rather than forced same animation. Module is a versioned teaching object, not a page. Stable ID, canonical skill(s) with reviewed primary objective, prerequisite, source/provenance/license, difficulty and expected minutes, version/hash, reviewer/release state. Stable semantic anchor and validated visual parameter schema. Author example with correct expected state/output and pinned runtime; independent verification of examples, nonambiguous prediction, formative exercise, progressive hints/explanation, misconception/probe references, repair/retest references, related model/transfer and revision. Check accessibility, state reset, progress resume exact, rendering latency, no private assessment keys.

Seven formative beats: **Feel** (purpose/intuition/scenario) → **Discover** (manipulate or animate principle / definition and interview takeaway) → **Predict** (commit an answer before replay; explain distractors) → **Build** (construct or interact) → **Break** (error case, constraint or wrong assumption; show grounded trace) → **Transfer** (recognize new context, one axis harder, optional hints) → **Return** (recap, formula/rule, mind map, next action). Add separate **independent assessment** after appropriate lesson/practice, no answer assistance. Not every atomic idea requires seven complex bespoke scenes. Teaching tools include comparison, examples, counterexamples, analogies, visual flow and code/state, meaningful controls. Use lab variants for arrays, sorting, graph, DBMS, OS, CN, reasoning, quant and verbal.

**Universal visual engine:** deterministic reducers, typed immutable frame snapshots, bounded trace events, semantics vs view separate; reusable CodeSync, memory/reference cell/array/matrix, pointer, expression, flowchart/truth table, counters/loops, stack/queue/call, heap/hash/tree/graph/DP, searching/sorting comparison, ratio bar/number line/work rates, constraint grid/relationships, passage annotation, SQL rows/joins/group, OS time/pages/resources, CN request/packet. Teach the mechanism, not decoration. Animations consume frames/events and never author or alter state/grades. Pausing/step backward/resume restores same authoritative authored or supported trace snapshot; no guessing code line from title. Label authored simulation vs actual student execution. Version changes test all compatible consumers. Use original references, not imported copyrighted content or cloned proprietary interfaces.

**Cresnel tutor:** original bird; short narration, clear language for beginners, movement anchored to semantic focus, optional show/hide and contextual doubts, progressive hint ladder and reviewed fallback; optional voice based on consent and supported provider (no required runtime LLM). Only grounded released lesson/practice context, no private keys, no grading/plan/reward authority, no fake mastery or unrestricted tool execution. Hints do not reveal all answers up front; independent assessment coaching disabled or only neutral navigation help. Standard fallback when AI unavailable. Never call external models for deterministic grading or source-of-truth evidence. Founder desire for deep intelligence is realized through measured reasoning/evidence, not LLM token consumption.

## 5. Question bank, visual solving and independent assessment

**Executable item gate (Appendix H4):** exactly one designated visible sample and at least two separately verified protected hidden cases (minimum three) for each released coding/DSA/SQL/executable exercise. Add private correctness/scale/regression checks when needed. Non-executable items require reviewed answers/rubrics and genuinely unseen independent/retest/retention families, not fake code tests. No published hidden inputs or answers; docs contain formative blueprints only.

One versioned canonical question store, existing source-bank ownership, reviewed metadata and hash-bound release. No copy per company or language; primary skill, secondary mappings when reviewed, prerequisites, domain, difficulty, family, provenance, license, version/hash, trust/publication, time estimate, format, reviewed constraints, input/output, examples and graded solution/test contract, visual data, hint references, misconception associations, company relevance evidence. Use source-bound visual models and truthful optimal approach under constraints. Source similarity/family dedup, independent answer reference and structural checks, ambiguity and language/dialect/precision check. Treat raw candidate, normalized, validated, independently verified, human-reviewed, trusted/published, reserved, quarantined and actually launchable as distinct, never merge counts. Never use LLM as canonical author/key/tagger/approver; draft assistance only per existing governance. Unreviewed candidates stay quarantined and are not in official questions. No leaked company question provenance, no scraped protected material if unauthorized.

**Question-solving UI:** understand problem including constraints and input/output → dry run own hypothesis → brute-force baseline → model/invariant → efficient solution → code or expression and visual trace → test cases and edge cases → complexity/assumptions → transfer variant. Guided hint system (nudge → concept → partial trace → full reviewed explanation only after appropriate attempt). Model diagrams adapt to question: compiler/code/AST diagnostics, variable tracking, array pointers, graph traversal, DP table, ratio model, SQL row transformations, inference annotations. Not every MCQ needs AST, and not every solution is uniquely optimal. Coding test visible/hidden separation, independent official judge, no client-provided scores. SQL syntax/dialect and test data; numeric tolerance explicitly reviewed; subjective free text/voice and interview require reviewed rubric and validated evaluator, advisory otherwise. Server reserves private questions, answers/hidden tests remain private; exposed family cannot be used for fresh evidence.

| Group | Namespaces | Canonical skills | Formative target | Private independent target | Total |
|---|---|---:|---:|---:|---:|
| Programming | coding, c, cpp, python, java | 139 | 1050 | 1034 | 2084 |
| Computational thinking and pseudocode | computational_thinking, pseudocode | 64 | 350 | 534 | 884 |
| DSA | dsa | 53 | 1500 | 768 | 2268 |
| Quantitative aptitude | aptitude | 31 | 1200 | 1200 | 2400 |
| Logical reasoning | reasoning | 22 | 650 | 307 | 957 |
| Verbal & communication | verbal, communication | 20 | 400 | 245 | 645 |
| SQL/DBMS | sql | 23 | 250 | 238 | 488 |
| CS core & internet | cs_fundamentals, architecture, os, networking, internet | 65 | 250 | 430 | 680 |
| Engineering/projects/design | software_engineering, sdlc, system_design, projects | 43 | 100 | 274 | 374 |
| Interview/resume/behavioral | interview, technical_interview, behavioral, behavioral_interview, resume | 44 | 150 | 284 | 434 |
| **Total** | 27 namespaces | **504** | **5,900** | **5,314** | **11,214** |

These are the previous intermediate 11,214 planning allocations (Appendix G revised original quant); **Appendix I2 records the intermediate 15,000 planning budget; Appendix J1 supersedes it with the current 15,500 budget.** Keep this table as historical trace, not live bank supply or a second current allocation. Key correctness and true family independence outrank quotas; add more unique released supply only for measured uncovered skills, retest and retention. Private review pool never exported in CDN, public lesson hints or reference solution collection.

**Assessment scales:**
- A0 each beat: formative prediction/manipulation, record exposure/help; no mastery reward.
- A1 after applicable lesson/practice: fresh reserved single-question concept acquisition, application, transfer/retention with no hints; verified owner/eligibility, attempt version, family and exact question. Existing tracker uses at least six distinct observations before measured level; preserve actual mastery policy and no universal automatic pass.
- A2 checkpoint after related five-module cohort: planned 2 recognition/retrieval + 2 apply + 1 unfamiliar transfer/probe. Cohort is review-only until eligible; do not infer all five skills mastered.
- A3 major unit: planned 10 activities (2 basic, 3 standard, 3 complex/mixed/debug, 2 unfamiliar transfer); use modality-appropriate construction with trusted judge when available. Subject synthesis planned 20 (4,6,6,4).
- A4 company/placement: example practice simulation 12 quant, 10 reasoning, 8 verbal, 8 pseudocode/CS/SQL, 2 coding. Only label role-specific exact exam time, format, cutoff from reviewed sources, otherwise practice simulation. Time pressure begins after reliable accuracy and accommodations; show timer from server clock, not fake counts. Pause/resume rules from verified blueprint. Grade/store server-side; mixed results are per-skill evidence and coverage, not hiring probability.
- A5 interviews/project: unseen task and reviewed rubric (technical accuracy, strategy, edge case/tests, alternatives/complexity, clarity, truthful project evidence, communication). Mock AI coaching is formative unless vetted evaluator. No fabricated behavioral score.
- On missing supply: explicit unavailable/missing release, no fallback to already exposed formative answer or fake grade. Reserve/reuse, retry, interrupted attempt handling and new family resolution through canonical owners. Names/targets of session templates do not imply they exist in app today.

## 6. Learning intelligence and end-to-end student flow tracing

Logical modular monolith, one authority per operation. Canonical skill graph and prerequisite eligibility + versioned content pool → observe learner actions → evidence and estimate → next eligible action → lesson/practice → independent check → diagnostic/probe → repair → fresh retest → SRS/retention → progress/readiness → new plan. Use deterministic state and explainable policies; model estimates (BKT/PFA/HLR etc.) advisory until measured calibration on chronological held-out learner-disjoint data. No autonomous AI grading or planner override. Explicit missing evidence and unmeasured state. Source families track exposure, hint use, solution seen, assistance, independent checks, retries and grade authority. Maintain differential evidence categories: formative completion, independent score, confidence/unknown, verified mastery, retained knowledge, company preparedness. They are distinct values; not one percent. Company readiness coverage/accuracy/independence/retention/pacing; no guaranteed hiring.

**Planner:** ingest saved goal/prefs/year/languages/company roles/deadline/weekday minutes, current user-owned evidence, review/repair, scope, prerequisite graph, eligible versioned release inventory, estimated time and prior accounted tasks. Existing `daily_planner` / `preparation_schedule` / `adaptive_action_planner` / `candidate_catalog` and `curriculum_sequence` are owners. Prioritize due obligations, fresh independent follow-up, appropriate learning/practice, deadlines/relevance and balanced lanes; bounded curriculum preference (current 18% for eligible learning/practice, not hard override). Avoid obligatory diagnostic, excessive task repetition, forced all-language, or scheduling over budget. Current parallel feature flag must be verified before enabling. Forecast weekly remaining capacity with gap, not a guarantee. Replan after accepted evidence/budget change; plan revision/operation ownership, display reason and next action. Unknown or blocked content remains visible, manual reference fallback non-graded. Use server cache and invalidate on accepted state changes; stale cached plan labeled, no fake anemic plan.

**Correctional intelligence:** classify syntax/compilation, runtime, logic, boundary/edge, efficiency/complexity, conceptual, infrastructure/unknown. Actual compiler error/source location and trace evidence plus question response, not magical AST diagnosis. Generate competing hypotheses, choose reviewed discriminating probe, verify evidence before diagnosing, select visual targeted repair (e.g. percentage base vs arithmetic; input Scanner newline; binary search boundary; sliding-window invariant; join cardinality; logical existential inference). Repair completion is formative. Fresh independently graded distinct-family retest specific to intended skill/diagnosis, verify no solution exposure; failure continues support, do not revoke unrelated mastery. Follow current cognitive retest/retention and SRS schedules (7/21/45-day targets as applicable, SM-2 owner where configured), overdue carry-forward; reliability of independent delayed assessment is itself a gate. Only canonical authorized writer changes skill state, evidence, obligations, review, rewards. Don't grant mastery on animation, clicking, preview, XP, hints, AI feedback, infrastructure error or local browser run. No duplicated loops for different page types.

**Flow trace contract:** correlate authenticated pseudonymous learner ID (server only), operation ID/idempotency key, session/encounter/attempt IDs, skill/primary objective, content/question family/version/hash, route/action, scene/step/state revision, timestamps server time, assistance exposure, source code hash/runtime/diagnostic/trace completeness (do not record unnecessary code or keystrokes), grade authority/version, score/outcome, evidence ID, mastery prior/after and policy version, repair/probe/retest/review IDs, plan revision/decision reason, request/trace ID and performance. Independent sensitive answer and code only in authorized grading/storage; analytics receives minimal event type/result category, not keys, PII or raw code. Identity never sent to sandbox runtime. Use durable server events, explicit dedup and reconciliation; client events telemetry-only, not source of official academic progress. User can resume exact valid progress across devices via versioned session; reject stale operation, return current snapshot on conflict; never overwrite with old cache. Error classes and user-safe error reference; service outage doesn't count as incorrect. Admin can follow sanitized cohort funnel and own-service error span without reading every student's private code.

## 7. BountyForge — ultra-fast, trustworthy browser compiler

Reuse existing `compiler-browser/` runtimes and shared execution adapter, the existing standalone workspace, existing lesson and coding question integration. C/C++ browsercc/Clang/LLD + WASI; Python pinned Pyodide/CPython; Java 21 browser split worker / hash-bound TeaVM candidate and Ristretto fallback where configured; confirm actual deployed manifest and supported subset. No label-only language switch, fake outputs, silent remote fallback or unsupported-feature success. Do not swap provider/runtime without approved measured parity. Create one interface: selected language, source, code hash, runtime/version, stdin/test inputs, run ID, start/cancel/status, bounded stdout/stderr, compile/runtime failure category + source span, time/output limits, optional supported trace and completeness. Authoring examples show actual code and output. Code editor per-language saved draft, keyboard shortcuts, syntax highlighting, file or function contract only when validated, visible tests and separate official submit. Show run/stop/reset, runtime loading stage, output/errors and step-based visual state; mobile tabs. Distinguish supported trace vs authored teaching trace vs unsupported; no arbitrary all-language AST/time travel promise. Debug difference views and deterministic replay only for valid real event sequence.

**Runtime boundaries:** isolated HTTPS origin/frame approved origins, strict CSP, no credentials/private question keys; verify postMessage origin/source/run IDs and payload schema; workers per execution or reset guest state, bounded CPU/memory/output/time, timeout/cancellation forcibly terminate, no network access or host escape, no stale result after cancel. Cache compiled artifact only by exact source/runtime/flags/harness and supported safe input-independent contracts; always fresh guest state on run. Official code/SQL grading and hidden cases remain trusted isolated service, server owned and quota bounded, with visible result summary, no hidden expected outputs leaked. Do not accept browser stdout as official grade. SQL local sandbox dialect labelled and separate from production DB, no arbitrary learner execution against platform schema.

**Speed plan:** lazy initialize only chosen language after navigation/editor intent; versioned immutable packages + compression/chunks/checksum; CDN/R2 serving validated artifacts, range/chunk loading where supported, bounded IndexedDB/cache with integrity/version and data-saving/mobile eviction; adaptive idle prewarm, compile driver/worker cache, warm reuse under isolation, cancel on route/user change, cache exact pinned manifest. Runtime assets belong in appropriate object/CDN storage; don't cram gigabytes into Workers code. Worker coordinates delivery/authorized routing as appropriate; verify hosting limits and costs before changes. Windows laptop storage cleanup only after verified cloud artifacts, rollback and recoverable local source; never delete untracked work or sole package copies. 
**Engineering SLO targets (not measured guarantees):** separate cold download/init/compile, cache-warm compile and run latency p50/p95 by language, device and program class. Target warm trivial run/response in milliseconds (e.g. <250 ms Python and supported warm Java execution, <1 s warm C/C++ small compile/run initially; set final targets after baseline). No universal sub-50 ms compile promise. Prior Java runtime candidates had very different measured latency; reproduce exact deployed artifact. Benchmark slow mobile, cold, warm, offline, cancellation and repeated runs; parity tests stdin, multi-test cases, types, overflow, output, compile/runtime errors and isolation. Prevent compiler heavy work at app startup. Official judge queue idempotency with separate concurrent capacity, timeout and backpressure.

## 8. Modular monolith and system boundaries

One React/Vite/TypeScript front end; existing FastAPI modular monolith with explicit router registry; PostgreSQL/Supabase identity + transactional learner data; source-backed versioned lesson/question catalogue, CDN public projections; Cloudflare Pages/Workers and object assets as configured, existing backend provider (verify Render service rather than invent migration); isolated compiler runtime and official grading service; Resend where transactional mail needed, Razorpay entitlement billing as authorized. No Mongo as authoritative learner state, no needless microservices, no client-side privileged secrets, no separate new planner/evidence engine.

| Logical module | Authority / source | Public contract / inputs and outputs |
|---|---|---|
| Identity & preferences | existing Supabase JWT verification, user/profile repository, onboarding JSONB namespaced preference | own user/profile, selected languages/goal/date/company, revision and session |
| Content/taxonomy | `skill_taxonomy`, prerequisite graph, curriculum registry, Kinetic intake, lesson release approvals, question_store/question_release | stable IDs and versioned eligible metadata; sanitized public projections |
| Visual teaching | existing LessonPlayer, adapters, scene/lab/QuestionRenderer slots + deterministic visual primitives | validated authored scene, UI interaction input, frame/feedback/hint; no grade writes |
| Practice/assessment | `released_practice`, `released_assessment`, assessment owners, cognitive checks/reservation and official judge | authenticated encounter, fresh family, safe DTO, server outcome, idempotent operation |
| Evidence and mastery | existing canonical learning attempt/evidence/mutation owner, mastery engine and BKT | atomic verified evidence, skill state and policy snapshot; independent vs formative |
| Diagnostics/repair/retest | existing cognitive_diagnosis/tutoring/evidence, repair routes/current protocol | hypothesis/probe, repair mission, fresh retest and closure only with verified evidence |
| SRS and planning | ReviewCardRepository/SRS owner and daily planner/schedule | due cards, eligible owned plan, forecast and review/replan |
| Company & interviews | company_lens / company prep/mock/interview owners | source-labeled role blueprints, readiness projection and genuine graded/coach output |
| Compiler/judge | existing BountyForge runtime/adapter and isolated official evaluator | run/start/stop/output/error/trace/visible tests; distinct authenticated official grade |
| Rewards | binding AGENTS Gamification Law | canonical `record_practice` and ledger, server awards after legitimate evidence |
| Ops & product analytics | existing analytics/admin, billing, audit, feature flags and content owners | role-scoped observations, review queue, entitlements, usage and health |
| Experience system | central token, layout/slot/primitive recipes | shared light shell and motion, responsive variants; never controls assessment authority |

**Existing API anchors (source checked, not live certified):** `/api/v1/study/preferences` GET/PUT, `/today` GET, `/today/budget` PUT, `/week`, `/horizon`, `/evidence`, `/activity-summary`, `/evidence-coverage`; `/api/v1/lessons/journey?preparation_scope=true`, `/{lesson_id}`, `/{lesson_id}/learning-context`, formative-check/step/exercise; `/api/v1/questions/browse?order=curriculum`, subject/{domain}, practice start/get/answer/hint, assessment catalog/start/get/answer; `/api/v1/repair`, `/api/v1/srs`, /company-prep, /company-mocks, /interview, /compiler, /billing, /admin and /analytics/admin routers. All prefix references relative to /api/v1 where applicable. Inspect exact methods/contracts before integration; do not invent endpoint success. Standard user-owned server DTO version/ID and request/correlation ID; typed error codes (auth/permission, unavailable/release gap, prerequisite/entitlement, stale revision, capacity/rate, infrastructure). Use operation IDs for state-changing handoffs; repeated/parallel same operation returns accepted result without double credit. Read-only GET routes must not award mastery. Validate same user across all joins, role guards, server clock and content revision. Do not use browser endpoints as grading authority or accept client-generated scores.

## 9. PostgreSQL data and student state tracking — DB contract

Supabase/PostgreSQL, Alembic/migration ownership and authenticated user mapping. Source inspection at pre-PRD main found **56 ORM table declarations across eight model files**; this is not a deployed schema count or proof tables are populated. Retain existing canonical tables and reconcile migrations/schema in staging; do not blindly create duplicate tables because legacy models exist. Use UUID user/skill/session foreign keys and namespaced canonical content IDs/versions, row ownership, constraints, transactions and scoped indexes. Question body, source and approved private key/test payloads remain protected versioned content sources, not duplicated per user/company or stored in public DB blobs. Track learning state in DB, not localStorage authority.

| Domain / model file | Existing ORM table declarations | Required relationship/meaning |
|---|---|---|
| identity.py | users, user_profiles, user_sessions, refresh_tokens, user_identity_map | Map Supabase identity to one app user; profile + plan, preferences JSONB revision, owner session/expiry; never expose password hashes or tokens. |
| learning.py | skills, skill_prerequisites, learner_skill_state, learning_attempts, learning_evidence, mastery_snapshots, review_cards, repair_missions, remediation_attempts, daily_challenges_users, learning_modules, user_learning_progress, question_encounters, bkt_observations, diagnostic_sessions, retest_attempts, learning_sessions | One skill graph. User→owned versioned session→encounter→graded attempt→evidence; user+skill state; diagnostic/repair/retest and due review; durable resume/simulation snapshots. Legacy tables must be reconciled, not multiple writers. |
| content.py | content_packages, content_versions, question_metadata, trust_records, assessment_definitions, assessment_variants | Version/hash-bound metadata and release/approval audit; assessment definition vs user attempt; no public hidden answers. |
| assessments.py | assessment_attempts, assessment_sections, responses, coding_submissions, execution_results, oa_sessions, interview_sessions, company_assessment_metadata, interview_bookings, solved_problems, question_answers | User-owned official records, response unique per attempt/item, coding result authority, reviewed company/role definitions, server deadlines and score versions. |
| career.py | career_profiles, portfolio_projects, resume_metadata, uploaded_files | Private learner career artifacts, authorized storage access/consent, never unrelated public index. |
| gamification.py | gamification_profiles, xp_event_ledger, badges, user_badges, streak_records | Canonical event ledger, profile derived/reconciled; no duplicate reward state or frontend curve. |
| enterprise.py | cohorts, skill_graphs, gamification | Review legacy overlap; campus cohort/lens scope and no duplicate graph/reward authority. |
| operations.py | analytics_events, analytics_rollups, audit_logs, billing_records, revenue_events | Minimal event telemetry, rollups, admin action audit, payment idempotency and entitlements. |

**State and integrity requirements:** `User.onboarding.preparation_preferences_v1` is existing revisioned storage; preserve unrelated fields. `skills.name` unique canonical identity mapped to internal UUID; directed `skill_prerequisites` acyclic, missing graph entry disclosed. Unique user+skill canonical learner state, versioned snapshots, non-null owned evidence where required. `learning_sessions` holds version, current step, step results, submissions/hint history and simulation state; use exact content version and revision, bounded payload; no giant unbounded frame histories. `question_encounters` has user/session/question uniqueness, BKT observation user+encounter uniqueness, review card user+problem uniqueness in model; verify migrations and strengthen only reviewed constraints. Persist independently graded result and canonical evidence atomically under lock/transaction or existing idempotent outbox/transaction boundary; do not invent a second SQL writer. For grade retries, never increment twice. Preserve evidence policy version and exposure family. Mastery/repair state should recompute/read current accepted version; never rewrite historical grades with a new algorithm. Review/repair owner and fresh retest independence are scoped. Keep private operation receipts/minimal evidence; avoid unnecessary raw PII, code, IP/device fingerprint collection; role/purpose retention policy and data deletion/export flow subject to validated privacy requirements. Audit admin and release events immutably with reason and actor.

**Index/scale plan:** measure actual explain plans first. Index exact user ownership and latest/sorted access patterns (user+skill, user+status+due, user+session/content version, user+event timestamp, question canonical skill/trust/publication/difficulty, accepted operation identity). Use composite unique idempotency and FK restrictions, date-range paginated queries, bounded result sizes, transactional locks only on necessary rows, connection pool limits, no N+1 planner or analytics. Never expose DB service-role key to browser; RLS/least privilege for direct Supabase paths, backend role RBAC plus ownership for service-backed sessions. Database backups/PITR as supported, staged restore test, reversible migration or explicit backup/data-safe rollback, never destructive production schema change without authorized reviewed plan. Migrations and actual DB count must be audited before deploy; no live DB mutation performed in creating this PRD.

## 10. Founder dashboard, institutional access and complete telemetry

Founder is a separate authorized role, not student menu. Real server-owned dashboard with date range, time zone, cohort, acquisition/source, goal, language, subject, plan and release filters, paginated drill-down. Unsupported/unmeasured metrics show N/A, not fabricated zero or growth. Data minimization; aggregate metrics preferred; limited PII only for legitimate support/admin role with audited access. Campus trial cohort and faculty account invites (initial planning 10 faculty accounts); no password sharing, no self-promote, restricted cohort-scoped read models; faculty view aggregate/authorized student progress, attendance-like activity definitions visible, no answer keys or arbitrary cross-campus data. Site admin and billing roles scoped separately. Founder Design Studio is controlled preview and later release tool, not production arbitrary CSS/JS editor; versioned recipes, affected dependencies, before/after, test accessibility and effects, explicit publish and rollback, no mid-assessment mutation.

| Founder dashboard panel | Required metrics / actions |
|---|---|
| Product overview | DAU/WAU/MAU defined unique signed-in actor (separate anonymous visitors), new/returning, signup conversion, active study time with idle exclusion (estimate labeled), lesson starts/formative passes/independent attempts, first independent success, retention cohorts D1/D7/D30, churn/inactivity definitions. Reconcile with Cloudflare traffic; visitors ≠ users. |
| Student journey funnel | login success → onboarding completed → plan viewed → learning started → formative passed → independent attempted/passed → repair/retest → return/review → placement mock; count unique cohort/denominator, conversion and time between stages, failure categories. |
| Learning intelligence | coverage by skill/domain/stage (released vs required); unknown vs measured, accuracy by independent families, hint assistance, time/withdrawal, misconception/probe rates, repair open/verified, retest freshness and delayed retention, transfer success, planner no-action and content gap. |
| Content quality/ops | module ledger draft/valid/reviewed/approved/released/e2e, question raw/unique/family/verified/published/private/unknown/difficulty/provenance gaps, hash/skill family mapping, release flags and quarantine, explicit reviewer decision with reason; no automated bulk promotion. |
| Compiler/infra | language/runtime version, cold/warm load, compile/run p50/p95, failures/cancellations/timeouts, actual trace support, cache hit/miss, device/network class, CPU/memory and object delivery/cache egress where measured, official judge queues and stale run errors. |
| Reliability | route/API p50/p95/p99, HTTP error classes, exception fingerprint/redacted trace ID, frontend crash/error boundaries, auth failures, DB health/pool/slow queries, cache/stale, CI/deploy version/status, synthetic smoke, quotas/429 and provider budget, incident and rollback. |
| Billing/growth | paying active, trial/free/pro conversion, verified MRR/revenue, refunds/failed payments/renewals/churn, feature usage/credit consumption, cost by provider and contribution estimate from actual verified events, validation and license usage; no projections presented as facts. |
| People/admin | invite/revoke, role/tenant membership, account support, audit log, exports and deletion request, feature flags/entitlements, versioned review authorization. No unaudited score or reward editing; remediation via reviewed correction events. |

Event vocabulary propose/version with existing analytics service: auth_success/failure, onboarding_started/completed, preference_saved, plan_view/action_launched, lesson_started/step/passed, practice_attempt/hint/solution_exposed, independent_started/answered/graded, evidence_committed (server), probe_started/resolved, repair_started/finished, retest_graded/verified, review_due/completed, compiler_load/run/result/cancel, mock_start/finish, interview_coach/session, entitlement_check, checkout_created/payment_confirmed/refund, content_review/release/revoke, API_error/client_crash, performance_summary. Include event ID, event schema version, occurred/received time, pseudonymous owner or anonymous session when necessary, session/route/content/skill/feature IDs as allowed, event source, outcome category, duration estimate and trace ID. No raw private questions, answer keys, tokens, full IPs, student secrets, keystrokes, unconsented interview voice/recordings or raw code in analytics. Server events authoritative for grade/payments/release, client telemetry is descriptive. Dedup and rate-limit, aggregate daily/cohort with documented timezone/window/denominator, per-role queries, data retention. Validate sample funnels using synthetic accounts and ledger counts before marketing metrics.

## 11. Free / Pro, payment flow and quota/rate limiting

Pricing direction (founder idea, not active commercial promise): affordable **₹99/month Pro** with a meaningful free learning tier; exact pricing, quota, trial, tax/refund/subscription terms need founder review and payment configuration before enabling checkout. No guaranteed employment. Free provides core onboarding/pathway, basic released learning and practice/compiler (fair use), access to foundational independent checks/repair so learning is not blocked by coercive paywall. Pro may unlock expanded practice/model collections, advanced labs, richer visual walkthroughs/analytics, company packs and mocks, deeper revision/AI advisory quota, career/mock interview/coaching and saved convenience subject to actual feature availability. Don't sell missing/unreviewed features. Don't remove correctness, essential repair, accessibility or safety from free. Entitlement check server-side, lesson access plus release gate, never solely UI flag. Offline only eligible public/free released content; protected paid/private access cannot be inferred from cache. Clearly state limits and reset periods, remaining usage, graceful downgrade/no deletion of earned evidence. Campus cohort plans later based on verified usage rather than invented commitments.

Razorpay integration: reuse existing authorized merchant/account tools and billing service; server creates order/subscription, frontend checkout, verify signature and actual payment/status via server, dedup provider event/provider ID, reconcile signed webhooks + receipts, atomic entitlement update, handle pending/failed/refunded/cancelled/expired with truthful UI, retry/reconcile, no client “paid” claim. Historical PayPal model fields are migration evidence not a new provider requirement. Resend for actual transactional communication when configured, no unsolicited marketing. Rate limit checkout/resend and webhook abuse with signature/idempotency. 
**Rate limit policy (proposed initial tunables, not current deployed quotas or provider limits):** distributed/atomic gateway or existing middleware + canonical usage ledger, use authenticated user key + endpoint class/IP risk before auth with normalized trusted proxy addresses, tenant/provider ceilings, per-runtime concurrency and bounded queue. Return HTTP 429 + Retry-After and friendly backoff; don't treat quota/infrastructure failure as academic wrong answer. Valid grade retry/operation replay must not consume quota twice. Auth/admin higher protections and separate service credentials; do not store raw tokens/IP in analytics. Adjust thresholds via load/cost and abuse test, explicit change audit.

| Class | Initial design ceiling to validate |
|---|---|
| Public anonymous read/auth | 60 reads/min per IP burst; auth-sensitive attempts 5/min per identity/IP and escalating cooldown; OAuth callbacks handled by provider and idempotent session, no lockout of legitimate refresh. |
| Authenticated reads / plan | 120 general reads/min per user, plan regenerate 6/min + cached snapshot and dedup; pages use batching; subject/search 20/min, bounded pagination. |
| Formative/assessment operations | 30 writes/min per user burst, one active independent session/reservation per governed skill/context per owner; same accepted operation replay free, attempt state checked, no unlimited independent family exposure. |
| Browser compiler | one active run per workspace; cancel previous run/limit output/time/memory, local warm practice doesn't need remote paid execution; prewarm/data budget; no remote server abuse disguised as browser. |
| Official judge | 1 concurrent active job/user initial, 5 new submissions/min/user initial, bounded global queue per language and tenant; fair backpressure, timeouts. |
| AI coaching | Free proposed 5 grounded interactions/day, Pro proposed 50/day; 5/min burst and max one concurrent request, token/context/output limits, fallback authored hint; provider daily spend cap and circuit breaker; no AI authority. |
| Paid/unlimited labels | Avoid “unlimited” claims if actual quota applies. UI reads server entitlement/usage and plan limits. |
| Analytics/admin/billing | Batch client events e.g. ≤60/min/session; high-cost admin export 2/min/operator, audited; checkout 5/min/user; signed webhooks idempotent, body size and dedicated ingress; don't drop valid provider retries. |

Ceilings are configurable starting hypotheses, not contractual promise, no production changes without testing and approval. Sensitive admin, expensive routes and paid usage must have explicit limits, tests for spoofing/concurrency/burst/reset, rate-budget monitoring and user clear messaging.

## 12. Fast architecture, offline, security and infrastructure

Frontend-first authenticated shell; first route only loads needed bundle, route-level lazy split, dynamic heavy visual/runtime libraries, avoid all lessons/questions/runtimes at boot. Versioned reviewed public formative content in sharded CDN immutable objects (existing exporter/loader/validator), manifest refresh and exact hash checks, cache generated safe projections (no source/private keys/paid restricted or reserved content). Do not replace the two compatible visual loader paths with divergent copies; reconcile question multi-frame and coding adapters in shared loader. IndexedDB bounded quotas/LRU, memory dedup, request abort on route/account change, prefetch by likely next activity respecting Save-Data. Cached public lesson/reference or scoped plan snapshot may display immediately with last sync and expiry; private grade untouched, offline low-risk practice pending sync only after explicit validation/versioning; logout clears owned cached data; device/session account isolation. Secure non-public responses private/no-store or user-scoped according to ownership/cache design; CDN must not mix accounts. No official grading abroad/offline claims. Retry with backoff/jitter; outage shell still works with eligible local content, shows “not verified” feedback and doesn't pretend database accepted; cloud copy verification before local disk cleanup.

**Performance goals (measure and list hardware/network):** warm shell/first cached safe content visible <100 ms target under measured conditions, aspirational cached Today response ~50 ms on eligible warm cache not network guarantee; initial LCP ≤2.5s, INP ≤200ms and CLS ≤0.1 as design review budgets, target warm read APIs p95 <300 ms when infrastructure supports, cold boot separately; compiler goals in section 7. Load test staging managed budget ramp (e.g. 50 → 200 → 500 → target campus 2,000, later 5,000 concurrent *if proven capacity*, not promises/free-tier assumptions). Check error%, queue, p95, DB connections, memory, cost and rate limit. Failure-safe concurrency and backpressure. Don't advertise 5,000 simultaneous compiles from a mock test.

Use existing CI/test/deploy pipelines (GitHub Actions/CircleCI current config verify, do not run redundant pipelines only by assumption), explicit version pin frontend/backend/compiler/content manifests and DB migration sequence. Separate staging/prod credentials/config; health /live and /ready dependency state; synthetic login/lesson/assessment/DB smoke after deploy; monitoring before enabling feature, rollback previous compatible release/manifest and data-safe migration. Cloudflare Pages/CDN/routing, R2/object asset store and signed delivery where appropriate; verify bucket inventory, public delivery custom domain/CORS and manifest version policies rather than claim upload complete. Render/FastAPI deployment current target verify; do not create another service without cost/need approval; use Supabase PostgreSQL auth/authorized DB and isolated official code execution. No secrets in Git or preview; least privilege rotation, dependency security, CSRF/CORS/CSP/auth checks, session revocation, TLS, validate inputs, rate/size limits, SQL parameterization, no arbitrary content JS, protected upload scan and user file scope. Backup and restore drill, emergency revoke content, private grading key leak regression. External compliance, tax and privacy statements need review before public deployment. No destructive local cleanup or production mutation by agent without explicit approval.
 
## 13. Company and career readiness

20 company lenses: TCS, Infosys, Wipro, Accenture, Cognizant, Capgemini, HCLTech, Tech Mahindra, LTIMindtree, IBM, Deloitte, CGI, Mphasis, Hexaware, Persistent, Virtusa, NTT DATA, DXC, Coforge, Genpact. Unified model preparation first and selectable company/role lens with verified sources and date, broad skills, actual released item availability, objective/topic priority, resume/project/interview support, optional targeted mock. Not twenty duplicate lessons/banks or unsupported claims “most asked by X”. For unsourced exact patterns/cutoffs mark pattern-relevant or general simulation. Readiness dashboard distinguishes evidence coverage, independent mastery, retained and time-practice observations; no guessed scores or hiring probability; cannot claim official employer assessment unless verified and authorized. Resume truthful content only, no invented accomplishments, accessible career artifact control. Coaching and voice via review/consent; subjective independent certification deferred until evaluator validated. Projects: independent coding, tests, requirements, design, deployment, explanation; system design appropriate for role, advanced optional. B2B campus/faculty SSO and advanced founder design studio staged after learner core + security; record all scope but don't block core with unnecessary expansion. No unrelated BountyOps.

## 14. Engineering ownership, launch gates and coordination

Current main before this PRD: `caa927e6`. Direct source inspection: SRS route returns empty cards and no next-review placeholder; student experience adapter explicitly unavailable for adaptive interview/coach and some commands; Kinetic approvals 0. These are concrete release gaps, not reasons to add duplicate engines. Prior targeted curriculum/planner tests (reported 38/38 in isolated source checkout), TS transpilation, branch progress and smoke reports are evidence for their exact scope only, not full app or live integration. Main not certified release-ready. Check actual live deployment, database migration revision, metadata row counts, eligible family coverage and performance separately. No live DB/deployment changes in this document.

### Observed branch heads (read-only, before PRD pin)

| Branch | Head | Head message (not certification) |
|---|---|---|
| `feature/final-sprint-jayesh` | `1d900cdc` | docs: simplify final sprint to three active lanes and coordinator checkpoints |
| `feature/final-sprint-questions` | `1d900cdc` | docs: simplify final sprint to three active lanes and coordinator checkpoints |
| `feature/final-sprint-teja` | `f5379f8a` | Upgrade four aptitude lessons with verified formative traces |
| `integration/final-sprint-20261228` | `7c52109e` | docs: define adaptive curriculum, learner journey and sprint acceptance tracker |
| `integration/bountycode-p0e` | `48b057b0` | Add verified aptitude teaching traces and repair skill mappings |
| `codex/question-intelligence-production` | `a9dc606e` | feat(question-intelligence): harden production learning flow |

Worktree per lane on isolated branch; no more overwriting entire files, no simultaneous edits to shared contract. Reuse existing three lanes and split agent sessions into bounded sub-lanes if more resources: 
- **L / Bhanu Teja lessons and experience:** `feature/final-sprint-teja`. Java preview/renderer, 2,000 source crosswalk and golden pilot, all 36 units, motion, subjects, shell, compiler UI and actual typed interfaces; module content only distinct fixes, not new engine.
- **Q / Bhanu Teja Codex question intelligence:** `feature/final-sprint-questions`; reconcile unique verified material from `codex/question-intelligence-production`, source provenance/family/difficulty, reference correctness and visual data/hints/optimal trace, reserve ledger and actual coverage. Review per-item, coordinate question store contract.
- **E / Jagadeesh backend intelligence and coordinator integration:** `feature/final-sprint-jayesh` (legacy spelling). Canonical DB/evidence/grade/replay/repair/SRS/planner, safe official judge, release/auth/billing/RBAC/API, telemetry pipeline, current migration and staging validation; integrate L and Q after review; resolve unique P0E and other branch features by diff/merge, preserve main PRD pin.
- Optional worker lanes 4/5: separate review branch/worktree from assigned lane (not independent design): compiler artifact/parity/performance owner, and QA/admin analytics/infra verification. Mutually agree path ownership; no concurrent writes to same code files, only PRs into owning lane. Coordinator manages final integration, not additional competing engine. BountyOps branches untouched.

Fresh work begins by fetching main and reading this PRD + pinned notebook; reconcile latest changes selectively, do not blindly replace branch code or blindly merge unrelated history. PR review and integration: common tested base → bounded file diffs → owner+coordinator review → integration candidate → mandatory regression/E2E against staging DB → recorded evidence → both founder approvals for production main/deploy. Use git worktree local per branch; never clean/delete untracked work or remote branches without audit. Commit checkpoints, pin exact SHAs, keep tests and history, no force push or branch deletion. Report owner/task/branch/base/head, files/results, exact pass/fail/skip command, evidence artifacts, counts by quality/release, unresolved/blocked dependencies, next action/rollback. If token limit approaches, stop after committed checkpoint. Avoid one massive “completed” report or bulk file overwrite. No agent claims verification from compile/screenshots or test fixture only.

### Priority release plan (three-day engineering triage, not guaranteed completion)
P0 first audit and freeze contracts; exact manifest/unique module/question/skill ledger, graph prerequisite gaps, identify real release and author approvals. One reference vertical slice (Java control flow or nested loops + quant percentage + reasoning + verbal + SQL + DSA) end-to-end actual UI, released lesson, browser run, independent server grade, DB, repair/probe/fresh retest and retention/replan. Verify app startup/build/auth/health, routes, DB migration chain. SRS stub and any fake mapper fixed using existing branch/canonical owner. P1 rapidly expand shared primitives and 100-lesson pilot, eligible question families with reviewed correctness/difficulty/visuals, subject studios/pathway, navigation/resume, compiler cold/warm parity, mock/AI capability honest, founder telemetry, pro entitlements and quotas. P2 full reviewed cohorts and 2k/10k coverage including advanced breadth, company lenses, performance and campus concurrency, safe deployment/backup/rollback and richer founder studio/career integrations; anything not verified remains blocked/feature-gated. Avoid cosmetic work that delays real learning gates.

### Non-negotiable release evidence

| Gate | Acceptance (all required for claimed scope) |
|---|---|
| Content inventory | 2,000 unique planned references checked against real source hashes, exact primary skill and all 504 IDs with coverage/review status (no forced duplicate), prerequisites valid and explicit gaps; actual eligible counts; approval manifest per reviewed item. |
| Module pedagogical depth | objective + beats + meaningful visual interaction + authored/actual trace accuracy + formative exercise + hint/explanation + repair/retest references; D1–D5 coverage across appropriate models. Test responsive, keyboard/reduced motion and exact replay; no generic template filler. |
| Question bank | canonical identity/family dedup, reviewed correct key/reference and constraints, validated tests, no ambiguous answers, difficulty/provenance, hint/solution/visual data tied to source, private independent pool sufficient and keys never leak; company source labels honest. |
| Grading / intelligence | real owned attempt → official independent result → atomic idempotent evidence/skill/rewards → next planner; fresh distinct-family diagnosis/retest and SRS, unauthorized/stale/replayed/failure paths verified, no assistance credit. |
| BountyForge | exact deployed version C/C++/Python/Java supported smoke, stdin/output/runtimes parity, cold/warm metrics, timeout/cancel/isolation/no credential/private keys, output/trace fidelity and no fallback deception, trusted official grading separated. |
| DB/security/reliability | staged migrations verified against Postgres, ownership/RLS/RBAC, session/role, quota/idempotency, backup+restore, private caching boundaries and provider/webhook signatures, load/performance/observability with actual measurements. |
| Learner experience | signup/OAuth → onboarding → plan → journey → lesson → guided practice → independent → evidence/repair/retest/review → progress/company mock setup → profile/billing/logout/resume; real state, no fake stub, mobile and accessibility. |
| Founder/admin/pro | date-scoped real analytics funnel and release counts, role/cohort scope, paid entitlement/payment callbacks and quota behavior, no fabricated traffic/revenue, audit actions and error traces, redaction/retention. |
| Deployment | backend relevant unit/integration + PostgreSQL tests, frontend lint/typecheck/build/test, authenticated staging E2E and device smoke, exact versioned assets/manifest, staging synthetic health, rollback drill and both founder approvals; production deploy separately authorized. |

## 15. Technical reference map and retired documents

This PRD is the sole **product scope and target** authority and includes the unit/advanced/topic index below. Prior documents are engineering supplements, evidence/checklists or historical references only; they cannot independently invent curriculum counts, themes, release targets or launch dates. Preserve compatible technical specifics in [founder contract](FOUNDER_VISION_IMPLEMENTATION_CONTRACT.md), [unified blueprint](BOUNTYCODE_UNIFIED_LEARNING_BLUEPRINT_V1.md), [placement integration](PLACEMENT_MASTERY_INTEGRATION_V1.md), [visual engine](MODULAR_MONOLITH_VISUAL_ENGINE_V1.md), [experience architecture](EXPERIENCE_ARCHITECTURE_V1.md), [learning constitution](LEARNING_ENGINE_CONSTITUTION.md), [canonical sequence implementation](final-sprint/CANONICAL_CURRICULUM_SEQUENCE.md), and [detailed student syllabus](final-sprint/PLACEMENT_CURRICULUM_AND_ASSESSMENTS.md) / [depth freeze](final-sprint/CURRICULUM_DEPTH_AND_ASSESSMENT_FREEZE.md). Old Vision Lock, fixed-world Service Company Curriculum, A–Z Roadmap and initial backlog are superseded. Keep compatibility pointers only where referenced by retained documents; unreferenced retired pointers and obsolete presentation material may be removed after dependency checks, with historical text recoverable in Git. The 2026-12-31 cleanup retains referenced pointers, source workbooks, audits, runbooks, and pinned references. See [Codex execution and repository hygiene](CODEX_EXECUTION.md). Old phase documents/audits/ADRs retained as evidence, not active instruction; do not delete dependencies, migrations, historical test evidence or other branches. Update AGENTS, README and existing Kilo agent standing orders to pin this PRD and notebook. No duplicate product authority or obsolete missing PRD references.

# Appendix A — Complete 36-unit teaching and assessment syllabus

The unit IDs are editorial groupings, not skill IDs or proof of actual coverage. Each row denotes teaching topics, a lab and what independently assessed success should demonstrate. Actual source ID/version/graph/eligible question must be resolved at runtime.

| Unit | Subject | Topics and problem models | Interactive teaching lab | Independent assessment objective |
|---|---|---|---|---|
| CT01 | Computational thinking | Problem → inputs/outputs → constraints; decomposition; abstraction; algorithm; flowchart; state; expressions; test cases | Trace a vending-machine calculation, construct edge cases | Given unfamiliar story, identify state, constraints, and expected output |
| CT02 | Control & tracing | Booleans, comparisons, short circuit, branching, loop boundaries, counters, accumulators, nested iteration, functions, dry runs | State table + flowchart synchronized with code | Predict output and isolate an off-by-one in unseen pseudocode |
| CT03 | Reasoning about algorithms | Invariants, correctness, complexity, alternative solutions, debug strategy, transfer | Compare two scans by operation count; construct counterexample | Explain invariant and complexity, choose correct algorithm under constraints |
| P01 | Shared programming | Variables, input/output, types, expressions, operators, conditions, loops, functions, parameters, scope, return, strings, arrays, collections, exceptions, file I/O | Console and memory trace; tiny program labs | Fresh output prediction, code construction and edge cases |
| P02 | C track | Compilation, primitive types, scanf/printf, operators, control, functions, arrays, strings, pointers, memory addresses, stack/heap, structs, allocation, files, macros, bitwise, undefined behavior | Pointer/memory lab with address trace; safe string input | Explain pointer/array behavior, fix out-of-bounds bug and write tested C |
| P03 | C++ track | I/O, C-compatible basics, references, lifetime, classes, encapsulation, constructors/destructors, inheritance, polymorphism, overloads, templates, STL containers/algorithms, smart pointers, exceptions | Object lifetime and STL algorithm lab | Choose container; trace constructor/destructor; solve with correct complexity |
| P04 | Python track | Objects/references, dynamic typing, I/O, operators, conditions, loops, strings, lists, tuples, dict/set, functions, scope, mutability, comprehensions, exceptions, files, iterators/generators, classes, imports | Reference aliasing and collection transformation lab | Predict alias behavior; handle input and write tested solution |
| P05 | Java track | JDK/JRE/JVM, boilerplate, main, Scanner, input pitfalls, types/casting, expressions, branching, loops, arrays/strings, methods, classes, access, static/final, inheritance, overloading/overriding, interfaces/abstract, exceptions, Collections, streams/lambdas, threads/packages | Existing Java notebook: synchronized code, variables, stdout and break/repair lab | Trace Scanner boundary, control-flow variants, object dispatch and implement tested code |
| D01 | Complexity and linear structures | Big-O/space, arrays/matrices, strings, linear search, frequency counting/hash maps/sets, sorting basics, bounds | Array/index and hash buckets | Select representation and solve fresh frequency or scan model |
| D02 | Core array models | Prefix/suffix sums, difference arrays, two pointers, fixed/variable sliding window, Kadane, subarray/subsequence, intervals where appropriate | Synchronized pointer/window motion and operation counts | Distinguish window vs prefix vs hash; solve unseen variant |
| D03 | Searching and sorting | Binary search exact/lower/upper bound, answer search, comparison sorting, merge/quick/heap sort, stable sort, partition, custom comparators | Boundary search timeline and sorting race | Choose monotone predicate, debug boundary, compare complexity |
| D04 | Linked structures | Linked lists, slow/fast pointers, reversal, merge, stack, queue, deque, monotonic stack/queue, heaps & priority queues | Node references, call/stack and heap transitions | Find loop, reverse, bracket repair, next-greater or top-k transfer |
| D05 | Recursion & trees | Recursion, base case, stack, backtracking, permutations/subsets, trees, BST, traversals, height/path, trie | Recursion call tree and backtracking board | Construct base case and choose traversal; novel search tree problem |
| D06 | Graphs | Representation, BFS/DFS, components, cycles, shortest paths, topological order, union-find, connectivity, MST where present | Queue/frontier and graph edge trace | Choose traversal vs shortest path; justify cycle/topology output |
| D07 | Optimization | Greedy, intervals, dynamic programming state/transition/base, memo/table, knapsack, subsequence, grid, bit/matrix/range models; remaining canonical advanced topics | DP table and choice dependency trace | Identify when greedy fails; derive state and solve unfamiliar variation |
| Q01 | Quant number foundations | Number system, divisibility, factors, HCF/LCM, fractions, decimals, simplification, approximation, unit conversion | Number-line & factor visualization | Unseen numerical calculations and divisibility reasoning |
| Q02 | Proportion models | Percentages, successive change, ratio/proportion, averages/weighted average, profit/loss, discount, simple/compound interest, mixtures/alligation, ages | Base-change, ratio bars and weighted mixture lab | Find correct denominator, derive equation, solve mixed commercial model |
| Q03 | Rate models | Time/work, combined work, efficiency, pipes/cisterns, speed/distance/time, relative speed, trains, boats/streams | Work-rate tanks and moving distance/time traces | Choose rate representation, solve work/travel variant with new units |
| Q04 | Advanced quant | Algebra, geometry/mensuration, counting, permutations/combinations, probability, data interpretation, charts/tables, remaining canonical quant skills | Area and probability sample-space visualization | Multi-step chart analysis and counting/probability transfer |
| R01 | Reasoning basics | Classification, analogy, number/letter series, coding-decoding, direction, order/rank, blood relations | Sequence analyzer, coordinate walk, family graph | Unseen series, relationship and coding-rule items |
| R02 | Deductive reasoning | Syllogism, assumptions/conclusions, logical deductions, necessary/sufficient, data sufficiency, input-output | Set diagrams, constraint elimination, statement sufficiency | Find valid conclusion and reject unsupported inference |
| R03 | Constraint models | Linear/circular seating, puzzles, ordering, calendar/clocks, arrangements, analytical reasoning, remaining canonical topics | Interactive seating/constraint grid | Unique solution if supported; explain ambiguity rather than guessing |
| V01 | Grammar & vocabulary | Parts of speech, sentence structure, agreement, articles, prepositions, tenses, modifiers, parallelism, error spotting, sentence correction, vocabulary/context | Annotated sentence and correction comparison | Correct unfamiliar sentence with rule; vocabulary in context |
| V02 | Reading & ordering | Reading comprehension, main idea, detail, inference, tone, summary, para jumbles, sentence completion, verbal reasoning | Highlight evidence and reorder argument | Answer inference with supported evidence, reconstruct paragraph |
| V03 | Communication | Business/email writing, listening/presentation/group discussion, concise communication, remaining canonical communication topics | Rewrite unclear message and explain technical concept | Rubric-scored written/oral task only with reviewed grader; otherwise formative |
| S01 | SQL foundations | Tables, types, keys, SELECT/WHERE, operators, NULL, DISTINCT, ORDER/LIMIT, aggregate, GROUP BY/HAVING | Relational row transformation lab | Predict result set and query a new fixture |
| S02 | SQL models | Inner/left/right/full/self join, cardinality, subqueries, correlated, EXISTS, set operations, nested reporting, constraints | Join row trace and duplicate/null counterexamples | Produce exact correct output on unseen data, explain multiplicity |
| S03 | DBMS & advanced SQL | ER modeling, functional dependencies, normalization, ACID, isolation, indexes, query plans, transactions, remaining registry skills | Schema decomposition, transaction interleaving and index lab | Normalize schema, reason about isolation, verify result and constraints |
| C01 | OOP & CS basics | Abstraction, encapsulation, inheritance, polymorphism, composition, data representation, architecture, caching, complexity, databases and networking foundations | Object dispatch and CPU/register/memory trace | Distinguish concepts in concrete unfamiliar example and explain tradeoffs |
| C02 | OS & architecture | Process/thread, scheduling, CPU timelines, synchronization, mutex/semaphore, deadlocks, paging/virtual memory, files, interrupts, hierarchy, remaining OS/architecture | Scheduler timeline, wait-for graph and page replacement | Compute scheduling, detect deadlock and predict page events |
| C03 | Networking & internet | OSI/TCP-IP, IP/subnets, DNS, HTTP/S, TCP/UDP, client-server, routing, switching, DHCP, TLS, sockets, security, CDN/load balancing | Packet journey and request trace | Diagnose network scenario, subnet reasoning and choose protocol |
| E01 | Software engineering & SDLC | Git commits/branches/merge/rebase, requirements, agile, testing, APIs, code review, CI/CD, Docker/deployment, maintenance | Branch merge with test failure and CI pipeline | Diagnose failed build; choose tests, review changes and explain version control |
| E02 | Projects & system design | Requirements, API/data modeling, tests, architecture, deployment/docs, scalability, caching, load balancing, queues, tradeoffs, design depth | One small project: requirements → implementation → tests → deployment plan | Defend project decisions and reason about design alternatives; reviewed rubric only |
| I01 | Resume and technical interview | Role-tailored resume, impact, ATS, code explanation, edge cases, debugging, complexity, tradeoffs, live reasoning | Explain own project and solution; resume review | Unseen code reasoning and structured technical interview rubric |
| I02 | Behavioral interview | STAR, teamwork, conflict, ownership, leadership, adaptability, failures, communication, customer focus, time management | Practice genuine STAR stories and feedback | Independent rubric-based response, not AI-generated score |
| I03 | Placement simulation | OA sectional time, mixed aptitude/reasoning/verbal, pseudocode, language coding, CS/SQL, interview and company lenses | Timed mixed sectional practice, analysis of mistakes, mock interview | Fresh reserved mixed checks and trusted judge only; reviewed role blueprint or simulation label |

# Appendix B — Complex model and independent verification matrix (all 36 units)

The CT grouped row covers CT01–CT03. Subtopics that lack a reviewed exact canonical mapping are candidate extensions under appropriate existing skill, or a proposal for graph change; never invent shadow skill IDs or answer keys.

| Unit | Subject | Core → full model inventory | Advanced / mixed challenge specification | Verification / assessment criteria |
|---|---|---|---|---|
| CT01–03 | Computation and pseudocode | State/IO, truth and precedence, loops, nested counters, call stack, scope, arrays/string, recursive tracing, bitwise, invariants, test design, complexity | Multi-variable nested trace with mutation and a boundary bug; derive invariant and counterexample; compare two algorithms with same output | Predict, trace, explain, repair, transfer; no language execution requirement for pseudocode |
| P01 | Language-independent core | Type conversion, integer vs floating arithmetic, short circuit, sentinel input, loops, functions, argument scope, arrays/string, collection operations, exceptions, files/modules/testing | Read multiple test cases, parse malformed input, fix wrong loop and choose safe numeric representation; explain behavior changes across languages | Fresh output prediction plus server-judged code when available; compile is not correctness |
| P02 | C | Pointers and arrays, pointer arithmetic bounds, strings and null terminator, structs/unions where reviewed, malloc/free/realloc, recursion and lifetime, files, preprocessor, bit masks, undefined behavior | Repair memory ownership/leak on dynamic list and implement safe token parser; distinguish unspecified/undefined vs deterministic behavior | No exact outputs for undefined behavior; use pinned runtime and verified valid cases |
| P03 | C++ | References and const, RAII, constructors/destructors, copy/move, inheritance, virtual dispatch, templates, STL iterators/containers, custom comparator, smart pointers, exceptions | Choose map/unordered_map/vector/priority_queue, fix iterator invalidation and use safe ownership in transfer task | Verify runtime/lifetime and complexity; language-specific constraints |
| P04 | Python | Mutability and aliasing, list/tuple/dict/set, comprehensions, slicing, iterators/generators, scopes, exceptions/context managers, decorators, imports/env, OOP/MRO, GIL awareness | Stream large input without materializing all records; avoid mutable default and aliasing; choose generator vs list | Test behavior under Python pinned version; check memory and errors |
| P05 | Java | Scanner vs buffered IO, parsing test cases, primitive/reference types, arrays/strings/StringBuilder, static/final, constructors, dispatch, interfaces, overloads, generics, Collections, comparator, exceptions, streams, thread safety/GC awareness | Parse mixed input and group records using map and custom comparator; debug equality vs identity and dispatch; edge cases | Pinned Java compiler supports task; verify actual runtime, don't fake AST |
| D01 | Arrays/strings/hash | Single scan, frequency, anagrams, set membership/index maps, dedup, matrices, missing/repeated values, palindrome, rotation, subarray vs subsequence, brute force→linear | Longest unique segment or complement counting; duplicates, negatives, overflow, empty inputs as valid constraints | Test expected complexity, not just sample output |
| D02 | Range/window models | Prefix/suffix, range count, running min/max, difference range update, two pointers sorted/unsorted, fixed/variable window, Kadane, circular variants, intervals | Shortest qualifying segment with negatives: distinguish why ordinary positive-only window fails; pair/triple sums with duplicate handling; interval overlap | Fresh method-selection case without model name; edge families including all-negative and repeated values |
| D03 | Search and sort | Lower/upper bound, first/last, rotated duplicates, monotonic answer feasibility, merge/quick/heap, stability, comparator, inversion count, counting/radix when appropriate | Minimum feasible capacity with partition predicate; count inversions; find boundary when all/no values feasible | Prove monotonicity, reason about ties and overflow; verify complexity against constraints |
| D04 | Linked/stack/queue/heap | Slow/fast, cycle entry, reversal, merge, intersection, parentheses, expression evaluation, monotonic next greater/span, histogram, deque window, heap top-k/k-way merge | Largest histogram rectangle, sliding-window maximum, merge sorted streams; test repeated heights or empty structures | Trace invariants; compare deque vs heap; server tests include large sizes |
| D05 | Recursion/tree | Backtracking pruning, subset/combination/permutation, recursion stack, traversal, LCA/path, diameter/balance/height, BST boundary, trie prefixes | Find path with constraints, reconstruct tree using valid assumptions, enumerate combinations with duplicates; choose DFS/stack | Test base cases, repeated values where allowed, pathological tree depth |
| D06 | Graphs | Representations, BFS/DFS, components, bipartite, grid/multi-source BFS, cycles, topo, DSU, weighted shortest path, DAG path, MST | Dependency scheduler with cycle, minimum cost networks, multi-source distance; distinguish negative edges and nonnegative Dijkstra applicability | Verify directed/undirected, disconnected graphs, tie cases; no false algorithm guarantees |
| D07 | Optimization and advanced | Greedy exchange/interval schedule, DP state/base/transition, 1D/grid, knapsack, coin change, LCS/LIS, edit distance, path/split, bitwise XOR/masks, math GCD/sieve, segment/Fenwick, string hashing | Weighted interval scheduling vs greedy; minimum edit distance; range queries with updates; multi-constraint DP; compare memory optimization | Core advanced transfer essential; segment/Fenwick/string hashing extensions use verified constraints, compare naive reference |
| Q01 | Quant arithmetic | Integers/signs, divisibility, remainders, HCF/LCM, digits, fractions, decimals, powers/roots, approximation, units, order of operations | Mixed remainder/factor constraints; derive smallest feasible value and check denominator/rounding | Exact answer, unit and rounding policy; distractor valid for stated error only |
| Q02 | Proportion and money | Base change, reverse/successive percent, ratio shares, average/weighted average, profit/loss including marked price/discount, simple and compound interest, ages, mixture replacement/alligation | Successive discount and profit on mixed cost, weighted average under replacement, mixture dilution multi-step | Unseen contexts; verify all answer keys independently and avoid ambiguous rate convention |
| Q03 | Rates | Work/efficiency, partial work/alternate days, combined pipes with leaks, speed units, relative speed, trains crossing, boats/current, equal-distance average | Variable worker schedules and leakage; multi-stage journey with stops and relative motion | Model assumptions, signs and units clear; no combined average shortcut with invalid conditions |
| Q04 | Math and charts | Linear/quadratic equations, inequalities, geometry, area/volume, counting, with/without repetition, conditional probability, complement, charts/tables, ratio-based DI | Mixed chart denominator/percentage, probability without replacement with constraints, piecewise area | Exact fractions or declared tolerance; use reviewed diagrams and chart labels |
| R01 | Pattern/ordering | Number/letter/alternating series, analogies, classification, coding-decoding, rank, directions, family relationships, nonverbal/visual reasoning | Two interleaved sequences, ambiguous coding rule, relative direction with multiple turns, multigeneration family graph | Each item must have sufficient constraints and determinate key (or explicit insufficiency) |
| R02 | Deductive logic | Syllogism, quantifiers, assumptions/conclusions, strengthen/weaken, statement sufficiency, conditional implication, input-output | Combine quantified premises, find supported inference under two statements, identify inconsistent assumptions | Verify no illicit converse/existential assumption; distinguish necessary/sufficient |
| R03 | Constraint puzzles | Linear/circular/multi-row seating, facing directions, ordering, schedules, selection/assignment, clocks/calendars, visual/spatial patterns | Mixed seating with facing/schedules and explicit uniqueness; determine possible rather than assumed configuration | Solver or independent manual enumeration with stated assumptions; if multiple valid answers, declare them |
| V01 | Language mechanics | Agreement, tenses, articles, prepositions, pronouns, modifiers, parallelism, comparisons, punctuation, contextual vocabulary, synonyms/antonyms | Revise a passage with conflicting agreement/tense and meaning constraints; choose context-specific meaning | Reviewed modern usage, dialect neutral; avoid multiple equally valid answers |
| V02 | Reading and argument | Main idea, explicit detail, inference, tone, purpose, summary, contextual vocabulary, para jumbles, sentence insertion, argument/assumption | Multi-paragraph passage, contrast evidence vs inference, reorder with anaphora/connectors | Use original/licensed passages; answer supported by text; no outside knowledge required |
| V03 | Communication | Concise email, business tone, audience/intent, presentation, group discussion, technical explanation | Rewrite unclear request and communicate technical tradeoff to nontechnical audience | Rubric dimensions: relevance, accuracy, clarity, structure and tone; reviewed evaluator or formative only |
| S01 | SQL primitives | Selection/projection, filters, ordering, DISTINCT, null three-valued logic, aggregate/count variants, group/having, keys | Generate grouped report with missing values, duplicates and ties | Fresh fixtures, stable ordering only when requested, compare result multiset/schema |
| S02 | SQL relational patterns | All join types, self join, anti/semi patterns, correlated subqueries, EXISTS, union/intersect/except as dialect permits, CTEs, window functions as extensions | Top-N per group with ties, deduplicated join, customers with no orders, running totals | Dialect explicit; validate cardinality, duplicate and NULL semantics, hidden fixtures |
| S03 | DBMS and performance | ER, keys, functional dependencies, 1NF–3NF/BCNF extension, transactions/ACID, isolation anomalies, locking/indexes, views/procedures, plans | Normalize dependencies; reproduce transaction anomalies in safe lab; choose indexed vs scan access plan with constraints | Not just numeric MCQ; reviewed relational reasoning and controlled DB fixtures |
| C01 | OOP/architecture basics | Encapsulation, abstraction, inheritance vs composition, polymorphism, cohesion/coupling, CPU/control/memory hierarchy, representation/caching | Design a small interface for interchangeable behavior; trace object state/dispatch and cache accesses | Explain why alternative implementation violates objective; no language-unspecific claims |
| C02 | OS & architecture | Processes/threads, scheduling FCFS/SJF/RR/priority, context switch, sync, semaphore, deadlock, memory/paging, page replacement, segmentation, storage/disk, IPC, interrupts, pipelines, virtualization | Compute waiting/turnaround with arrivals; identify resource deadlock; page replacement comparison; race condition counterexample | Document scheduling tie policy, preemption and timing; exact trace checked |
| C03 | Networks/Internet | OSI/TCP/IP, addressing/CIDR/subnet, DNS, HTTP/cache/TLS, routing/switching/DHCP, TCP/UDP, firewalls, CDN, WebSocket, sockets, load balancing, REST/API | Trace browser-to-service request with DNS/cache/TLS; subnet capacity; diagnose loss/timeout from given evidence | Avoid invented absolute network guarantees; verify subnet boundaries and protocols |
| E01 | Engineering/SW lifecycle | Git commit graph, merge vs rebase/conflict, tests/unit/integration/E2E, APIs/error contracts, requirements/agile, CI/CD, containers, monitoring and deployment | Resolve a branch conflict without losing work; choose regression tests for failure; read logs and propose safe rollback | Use isolated fixture repo, code review rubric, exact state checks |
| E02 | Projects/system design | Requirements, constraints, modeling, API/DB, test strategy, scalability, cache consistency, load balance, queues, failure and monitoring, modular monolith and service tradeoffs | Design a small student submission workflow: idempotency, schema, error recovery and scale constraints; explain tradeoffs | Concrete project artifact and reviewer rubric, no hiring score inferred |
| I01 | Resume/technical interviews | Truthful accomplishments, role tailoring, complexity explanations, test design, debugging, technical interview, project walkthrough | Explain unseen solution and alternatives under questions, identify flaws in own implementation, discuss design constraints | Fresh task, structured verified feedback; subjective grader not authoritative until validated |
| I02 | HR/behavioral | STAR, conflict, leadership, failure, ownership, priorities, teamwork, ethics, customer focus, communication | Respond to unfamiliar situation using truthful own evidence; address follow-up and alternatives | Human-reviewed rubric and learner consent; no generated fictional personal claims |
| I03 | Placement synthesis | Mixed OA with aptitude, verbal, reasoning, pseudocode, coding, CS/SQL; sectional timing; company lens; interview readiness | Choose unlabeled model under mixed constraints, review missed causes, then new family retest; timed after accuracy | Reviewed company-specific format/role/date only; otherwise label as simulation; independent aggregate only from real scored sessions |

# Appendix C — Canonical 504-skill snapshot (27 namespaces)

Authoring index in editorial sequence, from the current canonical curriculum document. The authoritative runtime skill taxonomy, explicit prerequisite graph and sequence_for_inventory determine real ordering and scope; live reference associations affect rank. All IDs are retained exactly; this readable appendix must not become a new runtime registry.

### Coding

- **Foundations**: Variables & Assignment (`coding.variables`); Type System (`coding.types`); Input/Output (`coding.input_output`); Expressions (`coding.expressions`); Booleans (`coding.booleans`); Comparisons (`coding.comparisons`); Conditions (`coding.conditions`); Branching (`coding.branching`); Loops & Iteration (`coding.loops`); While Loops (`coding.while`); For Loops (`coding.for_loops`); Nested Loops (`coding.nested_loops`); Functions & Scope (`coding.functions`); Parameters (`coding.parameters`); Return Values (`coding.return`); Variable Scope (`coding.scope`); String Methods (`coding.strings`); Debugging (`coding.debugging`); Lists / Arrays (lang) (`coding.lists`); Arrays (`coding.arrays`); Sets (`coding.sets`); Classes (`coding.classes`); Inheritance (`coding.inheritance`); Polymorphism (`coding.polymorphism`); Encapsulation (`coding.encapsulation`); Memory Model (`coding.memory_model`); Boolean Logic (`coding.boolean`); Dictionaries (`coding.dictionaries`).
- **Priority models**: Loop Control (`coding.loop_control`); Recursion (`coding.recursion`); Dictionaries / Hash Maps (`coding.dicts`); Collections (`coding.collections`); Error Handling (`coding.error_handling`); Exceptions (`coding.exceptions`); File I/O (`coding.files`); Testing (`coding.testing`); OOP Concepts (`coding.oop`).
- **A–Z coverage**: Type Checking (`coding.type_checking`); Data Structures (lang) (`coding.data_structures`); JSON Parsing (`coding.json`); Modules & Imports (`coding.modules`); Version Control (`coding.git`); HTTP (`coding.http`); API Consumption (`coding.apis`); Naming (`coding.naming`); Conditionals (`coding.conditionals`); Return Values (`coding.return_values`); Composition (`coding.composition`); Data Organization (`coding.data_organization`).

### System Design

- **Foundations**: Requirements Gathering (`system_design.requirements_gathering`); High-Level Design (`system_design.high_level_design`); Database Design (`system_design.databases`).
- **Priority models**: Caching (`system_design.caching`); Scalability (`system_design.scalability`); Load Balancing (`system_design.load_balancing`); Trade-off Analysis (`system_design.trade_offs`); Detailed Design (`system_design.detailed_design`).
- **A–Z coverage**: Message Queues (`system_design.message_queues`); Microservices (`system_design.microservices`); SQL Design (`system_design.sql`); NoSQL Design (`system_design.nosql`).

### Behavioral

- **Foundations**: Communication (`behavioral.communication`); Teamwork (`behavioral.teamwork`); Ownership (`behavioral.ownership`).
- **Priority models**: Problem Solving (behavioral) (`behavioral.problem_solving`); Leadership (`behavioral.leadership`); Conflict Resolution (`behavioral.conflict_resolution`); Adaptability (`behavioral.adaptability`); Time Management (`behavioral.time_management`).
- **A–Z coverage**: Customer Focus (`behavioral.customer_focus`); Innovation (`behavioral.innovation`); Bias for Action (`behavioral.bias_for_action`).

### Interview

- **Foundations**: Technical Accuracy (`interview.technical`); Communication & Delivery (`interview.communication`); Problem Solving Approach (`interview.problem_solving`); Explanation Clarity (`interview.explanation`).
- **Priority models**: Answer Depth (`interview.depth`); Trade-off Reasoning (`interview.tradeoff_reasoning`).
- **A–Z coverage**: System Design Reasoning (`interview.system_design`).

### Resume

- **Foundations**: Content Quality (`resume.content_quality`); Formatting (`resume.formatting`); Impact Statements (`resume.impact_statements`).
- **Priority models**: Role Tailoring (`resume.tailoring`); ATS Optimization (`resume.ats_optimization`); Keyword Usage (`resume.keyword_usage`).

### Projects

- **Foundations**: System Design (`projects.design`); Testing (`projects.testing`); Documentation (`projects.documentation`).
- **Priority models**: Architecture (`projects.architecture`); Deployment (`projects.deployment`).

### Cs Fundamentals

- **Foundations**: Object-Oriented Programming (`cs_fundamentals.oops`); Databases (`cs_fundamentals.databases`); SQL (`cs_fundamentals.sql`); Operating Systems (`cs_fundamentals.operating_systems`); Networking (`cs_fundamentals.networking`); Complexity Analysis (`cs_fundamentals.complexity`).
- **Priority models**: Computer Architecture (`cs_fundamentals.computer_architecture`); Virtual Memory (`cs_fundamentals.virtual_memory`); Concurrency (`cs_fundamentals.concurrency`); Caching (`cs_fundamentals.caching`).
- **A–Z coverage**: CPU & Memory Hierarchy (`cs_fundamentals.cpu_memory_hierarchy`); Distributed Systems Basics (`cs_fundamentals.distributed_systems_basics`).

### Computational Thinking

- **Foundations**: Understanding Problems (`computational_thinking.understanding_problems`); Identifying Inputs and Outputs (`computational_thinking.inputs_outputs`); Problem Decomposition (`computational_thinking.problem_decomposition`); Pattern Recognition (`computational_thinking.pattern_recognition`); Abstraction (`computational_thinking.abstraction`); Algorithmic Thinking (`computational_thinking.algorithmic_thinking`); Sequential Execution (`computational_thinking.sequential_execution`); Values, Variables and State (`computational_thinking.variables_state`); Arithmetic Expressions (`computational_thinking.arithmetic_expressions`); Boolean Logic (`computational_thinking.boolean_logic`); Comparisons and Conditions (`computational_thinking.comparisons_conditions`); Logical Operators (`computational_thinking.logical_operators`); Short-Circuit Evaluation (`computational_thinking.short_circuit`); Decision-Making (`computational_thinking.decision_making`); Iteration and Repetition (`computational_thinking.iteration`); Loop Boundaries (`computational_thinking.loop_boundaries`); Counters and Accumulators (`computational_thinking.counters_accumulators`); Nested Iteration (`computational_thinking.nested_iteration`); Functions and Decomposition (`computational_thinking.functions_decomposition`); Parameters and Return Values (`computational_thinking.parameters_return`); Scope and State Changes (`computational_thinking.scope_state`); Pseudocode (`computational_thinking.pseudocode`); Flowcharts (`computational_thinking.flowcharts`); Dry Running and Tracing (`computational_thinking.dry_running`).
- **Priority models**: Debugging (`computational_thinking.debugging`); Test-Case Construction (`computational_thinking.test_case_construction`); Boundary Conditions (`computational_thinking.boundary_conditions`); Algorithm Correctness (`computational_thinking.algorithm_correctness`); Invariants (`computational_thinking.invariants`); Introductory Time and Space Complexity (`computational_thinking.time_space_complexity`); Comparing Alternative Solutions (`computational_thinking.comparing_alternatives`); Applying Computational Thinking to Unfamiliar Problems (`computational_thinking.applying_to_unfamiliar`).
- **A–Z coverage**: Debugging Approach (`computational_thinking.debugging_approach`); Complexity Awareness (`computational_thinking.complexity_awareness`).

### Os

- **Foundations**: Process Management (`os.process_management`); Process Scheduling (`os.process_scheduling`); Memory Management (`os.memory_management`); File Systems (`os.file_systems`).
- **Priority models**: CPU Scheduling Algorithms (`os.cpu_scheduling_algorithms`); Deadlocks (`os.deadlocks`); Virtual Memory & Paging (`os.virtual_memory_paging`); Concurrency & Synchronization (`os.concurrency_synchronization`); Semaphores & Mutex (`os.semaphores_mutex`); Inter-Process Communication (`os.inter_process_communication`).
- **A–Z coverage**: Segmentation (`os.segmentation`); Disk Scheduling (`os.disk_scheduling`); Virtualization (`os.virtualization`); Containerization Basics (`os.containerization_basics`).

### Networking

- **Foundations**: OSI Model (`networking.osi_model`); TCP/IP Stack (`networking.tcp_ip_stack`); IP Addressing (`networking.ip_addressing`); DNS (`networking.dns`); HTTP & HTTPS (`networking.http_https`).
- **Priority models**: Subnetting (`networking.subnetting`); Routing (`networking.routing`); Switching (`networking.switching`); DHCP (`networking.dhcp`); SSL/TLS (`networking.ssl_tls`); Firewalls (`networking.firewalls`); Load Balancing (`networking.load_balancing`).
- **A–Z coverage**: WebSockets (`networking.web_sockets`); GraphQL (`networking.graphql`); CDN (`networking.cdn`).

### Architecture

- **Foundations**: Von Neumann Architecture (`architecture.von_neumann_architecture`); CPU Components (`architecture.cpu_components`); Registers (`architecture.registers`); Instruction Cycle (`architecture.instruction_cycle`); Memory Hierarchy (`architecture.memory_hierarchy`).
- **Priority models**: Cache Memory (`architecture.cache_memory`); Pipelining (`architecture.pipelining`); Parallelism (`architecture.parallelism`); Interrupts (`architecture.interrupts`).
- **A–Z coverage**: ALU & Control Unit (`architecture.alu_control_unit`); SIMD & MISD (`architecture.simd_misd`); Storage Devices (`architecture.storage_devices`); I/O Devices (`architecture.io_devices`); Assembly Basics (`architecture.assembly_basics`).

### Software Engineering

- **Foundations**: Git Version Control (`software_engineering.git_version_control`); Branching Strategies (`software_engineering.branching_strategies`); Unit Testing (`software_engineering.testing_unit`); API Design (`software_engineering.api_design`).
- **Priority models**: Merge & Rebase (`software_engineering.merge_rebase`); Integration Testing (`software_engineering.testing_integration`); End-to-End Testing (`software_engineering.testing_e2e`); CI/CD Pipelines (`software_engineering.ci_cd_pipelines`); Docker Basics (`software_engineering.docker_basics`); Code Review (`software_engineering.code_review`); Database Design (`software_engineering.database_design`).
- **A–Z coverage**: Test-Driven Development (`software_engineering.test_driven_development`); Cloud Fundamentals (`software_engineering.cloud_fundamentals`); Deployment Strategies (`software_engineering.deployment_strategies`); Monitoring & Logging (`software_engineering.monitoring_logging`); System Design Basics (`software_engineering.system_design_basics`); Scalability Patterns (`software_engineering.scalability_patterns`); Documentation (`software_engineering.documentation`).

### Communication

- **Foundations**: Grammar Fundamentals (`communication.grammar_fundamentals`); Vocabulary Building (`communication.vocabulary_building`); Reading Comprehension (`communication.reading_comprehension`).
- **Priority models**: Sentence Correction (`communication.sentence_correction`); Para Jumbles (`communication.para_jumbles`); Verbal Reasoning (`communication.verbal_reasoning`); Presentation Skills (`communication.presentation_skills`); Group Discussion (`communication.group_discussion`); Business Communication (`communication.business_communication`).
- **A–Z coverage**: Email Etiquette (`communication.email_etiquette`); Resume Writing (`communication.resume_writing`); Cover Letter (`communication.cover_letter`).

### Technical Interview

- **Foundations**: Problem-Solving Approach (`technical_interview.problem_solving_approach`); Communication During Interview (`technical_interview.communication_during_interview`); Code Walkthrough (`technical_interview.code_walkthrough`); Complexity Explanation (`technical_interview.complexity_explanation`).
- **Priority models**: Edge Case Handling (`technical_interview.edge_case_handling`); Coding Interview Patterns (`technical_interview.coding_interview_patterns`); Debugging Interview (`technical_interview.debugging_interview`); Whiteboard Coding (`technical_interview.whiteboard_coding`).
- **A–Z coverage**: System Design Interview (`technical_interview.system_design_interview`); Pair Programming Interview (`technical_interview.pair_programming_interview`).

### Behavioral Interview

- **Foundations**: STAR Method (`behavioral_interview.star_method`); Teamwork Stories (`behavioral_interview.teamwork_stories`); Failure Stories (`behavioral_interview.failure_stories`).
- **Priority models**: Leadership Examples (`behavioral_interview.leadership_examples`); Conflict Resolution (`behavioral_interview.conflict_resolution`); Adaptability (`behavioral_interview.adaptability`); Ownership (`behavioral_interview.ownership`); Customer Focus (`behavioral_interview.customer_focus`).
- **A–Z coverage**: Stress Management (`behavioral_interview.stress_management`); Time Management (`behavioral_interview.time_management`).

### Sdlc

- **Foundations**: SDLC Phases (`sdlc.sdlc_phases`); Requirements Engineering (`sdlc.requirements`); Agile (`sdlc.agile`); Software Testing (`sdlc.testing`).
- **Priority models**: Scrum (`sdlc.scrum`); Deployment & CI/CD (`sdlc.deployment`); Maintenance & Support (`sdlc.maintenance`).
- **A–Z coverage**: Waterfall (`sdlc.waterfall`).

### Reasoning

- **Foundations**: Logical Reasoning (`reasoning.logical`); Series Recognition (`reasoning.series`); Number Series (`reasoning.number_series`); Direction Sense (`reasoning.direction_sense`); Classification (`reasoning.classification`); Analogies (`reasoning.analogies`); Ordering & Ranking (`reasoning.ordering_ranking`).
- **Priority models**: Coding-Decoding (`reasoning.coding_decoding`); Blood Relations (`reasoning.blood_relations`); Seating Arrangements (`reasoning.seating_arrangements`); Syllogisms (`reasoning.syllogisms`); Deductive Elimination (`reasoning.deductive_elimination`); Constraint Satisfaction (`reasoning.constraint_satisfaction`); Analytical Reasoning (`reasoning.analytical_reasoning`); Data Sufficiency (`reasoning.data_sufficiency`); Clocks & Calendars (`reasoning.clocks_calendars`); Puzzles (`reasoning.puzzles`); Logical Deductions (`reasoning.logical_deductions`); Input-Output Reasoning (`reasoning.input_output`).
- **A–Z coverage**: Visual Reasoning (`reasoning.visual_reasoning`); Logical Puzzles (`reasoning.logical_puzzles`); Nonverbal Reasoning (`reasoning.nonverbal_reasoning`).

### Verbal

- **Foundations**: Grammar and Sentence Construction (`verbal.grammar`); Vocabulary (`verbal.vocabulary`); Reading Comprehension (`verbal.reading_comprehension`).
- **Priority models**: Sentence Correction (`verbal.sentence_correction`); Para Jumbles (`verbal.para_jumbles`); Verbal Reasoning (`verbal.verbal_reasoning`); Business Communication (`verbal.business_communication`); Email Etiquette (`verbal.email_etiquette`).

### Sql

- **Foundations**: SQL Queries (`sql.queries`); SELECT & Projection (`sql.select_projection`); WHERE Filtering (`sql.where_filtering`); ORDER BY & Sorting (`sql.order_by_sorting`); LIMIT & Pagination (`sql.limit_pagination`).
- **Priority models**: GROUP BY & Aggregation (`sql.group_by_aggregation`); HAVING Filter (`sql.having_filter`); INNER JOIN (`sql.inner_join`); LEFT JOIN (`sql.left_join`); RIGHT JOIN (`sql.right_join`); FULL OUTER JOIN (`sql.full_outer_join`); Self JOIN (`sql.self_join`); Subqueries (`sql.subqueries`); Correlated Subqueries (`sql.correlated_subqueries`); EXISTS Clause (`sql.exists_clause`); UNION Operations (`sql.union_operations`); Constraints (Primary/Foreign) (`sql.constraints`); Normalization (1NF/2NF/3NF) (`sql.normalization`); ACID Transactions (`sql.acid_transactions`); Indexes (`sql.indexes`).
- **A–Z coverage**: Cross JOIN (`sql.cross_join`); Views (`sql.views`); Stored Procedures (`sql.stored_procedures`).

### Internet

- **Foundations**: Client-Server Interaction (`internet.client_server`); HTTP & HTTPS (`internet.http_https`); DNS (`internet.dns`); TCP/IP Stack (`internet.tcp_ip`).
- **Priority models**: REST API (`internet.rest_api`); Sockets (`internet.sockets`); SSL/TLS (`internet.ssl_tls`); Network Security Basics (`internet.network_security_basics`); CDN (`internet.cdn`).
- **A–Z coverage**: Load Balancing (`internet.load_balancing`).

### C

- **Foundations**: C variables and types (`c.variables`); C operators (`c.operators`); C conditionals (`c.conditionals`); C loops (`c.loops`); C Arrays (`c.arrays_c`); C functions (`c.functions`); Pointers & Addresses (`c.pointers`); C Strings (`c.strings_c`); Memory Addresses (`c.memory_addresses`).
- **Priority models**: Dynamic Memory Management (`c.dynamic_memory`); Structs (`c.structs`); C Preprocessor (`c.preprocessor`); C File I/O (`c.file_io_c`); C Bitwise Operations (`c.bitwise_operations_c`); C undefined behavior (`c.undefined_behavior`).
- **A–Z coverage**: C Type Casting (`c.type_casting_c`).

### Python

- **Foundations**: Python variables (`python.variables`); Python expressions (`python.expressions`); Python conditionals (`python.conditionals`); Python loops (`python.loops`); Python functions (`python.functions`); Python scope (`python.scope`); Python strings (`python.strings`); Python lists (`python.lists`); Python sets (`python.sets`); Python dictionaries (`python.dictionaries`).
- **Priority models**: Mutable vs Immutable (`python.mutable_immutable`); Object References (`python.object_references`); List Comprehensions (`python.list_comprehensions`); Python iterators (`python.iterators`); Generators (`python.generators`); Python OOP classes (`python.oop_classes`); Python inheritance (`python.inheritance`); Python OOP concepts (`python.oop`).
- **A–Z coverage**: Decorators (`python.decorators`); Context Managers (`python.context_managers`); Dunder Methods (`python.dunder_methods`); Multiple Inheritance (`python.multiple_inheritance`); Python Garbage Collection (`python.garbage_collection`); GIL (`python.gil`); Pip Modules (`python.pip_modules`); Virtual Environments (`python.virtual_environments`); Python comparisons (`python.comparisons`); Python boolean logic (`python.boolean`); Python branching (`python.branching`); Python while loops (`python.while`); Python for loops (`python.for_loops`); Python nested loops (`python.nested_loops`); Python loop control (`python.loop_control`); Python arrays (`python.arrays`); Python return values (`python.return_values`); Python composition (`python.composition`); Python data organization (`python.data_organization`); Python collections (`python.collections`); Python recursion (`python.recursion`); Python debugging (`python.debugging`).

### Aptitude

- **Foundations**: Divisibility Rules (`aptitude.divisibility_rules`); Prime Factorization (`aptitude.prime_factorization`); Number Systems (`aptitude.number_systems`); HCF & LCM (`aptitude.hcf_lcm`); Fractions & Decimals (`aptitude.fractions_decimals`); Simplification (`aptitude.simplification`); Percentage Fundamentals (`aptitude.percentage_fundamentals`); Ratio and Proportion (`aptitude.ratio_proportion`); Averages (`aptitude.averages`).
- **Priority models**: Successive Percentage (`aptitude.successive_percentage`); Profit & Loss (`aptitude.profit_loss`); Marked Price & Discounts (`aptitude.marked_price_discounts`); Simple Interest (`aptitude.simple_interest`); Compound Interest (`aptitude.compound_interest`); Work-Rate Relationships (`aptitude.work_rate`); Combined Work (`aptitude.combined_work`); Time and Work (`aptitude.time_work`); Pipes & Cisterns (`aptitude.pipes_cisterns`); Speed, Time and Distance (`aptitude.speed_time_distance`); Relative Speed (`aptitude.relative_speed`); Trains, Boats & Streams (`aptitude.trains_boats_streams`); Problems on Ages (`aptitude.ages`); Mixtures & Alligation (`aptitude.mixtures_alligation`); Data Interpretation (`aptitude.data_interpretation`); Permutations & Combinations (`aptitude.permutations_combinations`); Probability (`aptitude.probability`); Algebra (`aptitude.algebra`); Geometry & Mensuration (`aptitude.geometry_mensuration`).
- **A–Z coverage**: Quantitative Ability (`aptitude.quantitative`); Geometry (`aptitude.geometry`); Mensuration (`aptitude.mensuration`).

### Pseudocode

- **Foundations**: Pseudocode Arithmetic Expressions (`pseudocode.arithmetic_expressions`); Pseudocode Comparisons and Conditions (`pseudocode.comparisons_conditions`); Pseudocode Iteration (`pseudocode.iteration`); Execution Tracing (`pseudocode.tracing`); Pseudocode Functions (`pseudocode.functions`); Pseudocode Strings (`pseudocode.strings`); Pseudocode Arrays (`pseudocode.arrays`); Pseudocode Boolean Logic (`pseudocode.boolean_logic`); Conditional Execution (`pseudocode.conditional_execution`); Pseudocode Nested Conditions (`pseudocode.nested_conditions`); Pseudocode Variables and State (`pseudocode.variables_state`); Pseudocode Dry Running (`pseudocode.dry_running`).
- **Priority models**: State Tracing (`pseudocode.state_tracing`); Accumulator Patterns (`pseudocode.accumulator_patterns`); Counter Patterns (`pseudocode.counter_patterns`); Nested Iteration (`pseudocode.nested_iteration`); Recursive Execution (`pseudocode.recursive_execution`); Scope & Parameter Behavior (`pseudocode.scope_parameter_behavior`); Boundary & Termination Analysis (`pseudocode.boundary_termination`); Off-by-One Detection (`pseudocode.off_by_one_detection`); Pseudocode Output Prediction (`pseudocode.output_prediction`); Pseudocode Bug Identification (`pseudocode.bug_identification`).
- **A–Z coverage**: Operator Precedence (`pseudocode.operator_precedence`); Invariant Identification (`pseudocode.invariant_identification`); Dry Run Techniques (`pseudocode.dry_run_techniques`); Pseudocode Nested Loops (`pseudocode.nested_loops`); Pseudocode Recursion (`pseudocode.recursion`); Pseudocode Bitwise Operations (`pseudocode.bitwise`); Pseudocode Algorithm Correctness (`pseudocode.algorithm_correctness`); Pseudocode Complexity Analysis (`pseudocode.complexity`).

### Dsa

- **Foundations**: Hashing (`dsa.hashing`); Time and Space Complexity (`dsa.complexity`); Big O Notation (`dsa.big_o`); Recursion (`dsa.recursion`); Strings (`dsa.strings`); Arrays (`dsa.arrays`); Linear Search (`dsa.linear_search`); Basic Sorting (Bubble, Selection, Insertion) (`dsa.sorting_basic`).
- **Priority models**: Frequency Counting (`dsa.frequency_counting`); Prefix Sum (`dsa.prefix_sum`); Difference Array (`dsa.difference_array`); Two Pointers (`dsa.two_pointers`); Sliding Window (`dsa.sliding_window`); Fixed Sliding Window (`dsa.fixed_sliding_window`); Variable Sliding Window (`dsa.variable_sliding_window`); Binary Search (`dsa.binary_search`); Boundary Search (`dsa.boundary_search`); Efficient Sorting (Merge, Quick) (`dsa.sorting_efficient`); Linked List (`dsa.linked_list`); Monotonic Stack (`dsa.monotonic_stack`); Trees (`dsa.trees`); Heaps / Priority Queue (`dsa.heap`); Union-Find (`dsa.union_find`); Greedy (`dsa.greedy`); Backtracking (`dsa.backtracking`); Graphs (`dsa.graph`); Breadth-First Search (`dsa.bfs`); Depth-First Search (`dsa.dfs`); Singly Linked List (`dsa.linked_list_singly`); Stack / Monotonic Stack (`dsa.stack`); Queue (`dsa.queue`); Deque (`dsa.deque`); Binary Tree (`dsa.binary_tree`); Binary Search Trees (`dsa.bst`); Graph Traversal (BFS/DFS) (`dsa.graph_traversal`); Shortest Path Algorithms (`dsa.shortest_path`); Topological Sort (`dsa.topological_sort`); Loop Invariants (`dsa.invariants`); Dynamic Programming (`dsa.dp`).
- **A–Z coverage**: Tries (`dsa.tries`); Math & Geometry (`dsa.math_geometry`); Bit Manipulation (`dsa.bit_manipulation`); Sorting (`dsa.sorting`); Searching (`dsa.searching`); Heap-Based Selection (`dsa.heap_selection`); Segment Tree (`dsa.segment_tree`); Fenwick Tree (`dsa.fenwick_tree`); String Hashing (`dsa.string_hashing`); Doubly Linked List (`dsa.linked_list_doubly`); Circular Linked List (`dsa.linked_list_circular`); Binary Heap (`dsa.binary_heap`); Mathematical Algorithms (`dsa.mathematical`); Mixed and Unfamiliar Problems (`dsa.mixed_problems`).

### Java

- **Foundations**: Java strings (`java.strings`); Java arrays (`java.arrays`); Java Classes & Objects (`java.classes_objects_java`); static Keyword (`java.static_keyword`); Access Modifiers (`java.access_modifiers`); Java Inheritance (`java.inheritance_java`); JVM Architecture (`java.jvm_architecture`); JRE vs JDK (`java.jre_jdk`); Bytecode (`java.bytecode`).
- **Priority models**: Java Interfaces (`java.interfaces`); Abstract Classes (`java.abstract_classes`); Method Overloading (`java.method_overloading`); Method Overriding (`java.method_overriding`); Java Exception Handling (`java.exception_handling_java`); Java Collections Framework (`java.collections_framework`); Streams & Lambda (`java.streams_lambda`); Multithreading (`java.multithreading`); Java packages (`java.packages`); final Keyword (`java.final_keyword`).
- **A–Z coverage**: Java Garbage Collection (`java.garbage_collection_java`).

### Cpp

- **Foundations**: Classes & Objects (`cpp.classes_objects`); Encapsulation (`cpp.encapsulation`); Constructors & Destructors (`cpp.constructors_destructors`); Inheritance (`cpp.inheritance`); Polymorphism (`cpp.polymorphism`).
- **Priority models**: STL Containers (`cpp.stl_containers`); STL Algorithms (`cpp.stl_algorithms`); Templates (`cpp.templates`); Operator Overloading (`cpp.operator_overloading`); C++ Exception Handling (`cpp.exception_handling_cpp`); Object Lifetime (`cpp.object_lifetime`); Move Semantics (`cpp.move_semantics`); Smart Pointers (`cpp.smart_pointers`).
- **A–Z coverage**: Namespaces (`cpp.namespaces`).


# Appendix D — Mandatory per-module linked learning contract and deterministic intelligence (development gate)

**Status:** mandatory design/acceptance requirements; not evidence that the current module renderer or backend implements every contract. Added after the read-only source audit at main `c8195375657343b0759244d07ab9d80568bd06ef`. Preserve existing source format and use canonical adapters, sidecars and service owners. Do not add another runtime, grading store, curriculum graph or schema solely to satisfy a text checklist.

## D1. Evidence: what the actual 2,000 references cover

Read-only inspection of all **83 registered Kinetic intake JSON files** under `backend/app/data/intake/experience_v1/consolidated/` and the five rollout manifests. All 83 files parsed; all 2,000 selected references resolved to actual source IDs; 2,386 unique source IDs in the complete intake, 386 outside selected rollout. Scope excludes other authored registries, legacy drafts, branch-only files, question bank, external sidecars, DB release resolver and graph-derived aliases beyond the exact primary skill field. This is a structural source audit, not human review, hash validation of each manifest source, runtime test, or production publication audit. Source evidence: [per-module crosswalk CSV (all 2,386)](final-sprint/KINETIC_MODULE_CROSSWALK_AUDIT.csv); [83 file blob hashes and counts](final-sprint/KINETIC_MODULE_AUDIT_SOURCES.csv). CSV reports observed structure and direct top-level field heuristics only. It is not the runtime registry, assessment assignment or publication ledger. No answer text/keys are copied into it.

| Audit metric | Selected rollout | All Kinetic intake |
|---|---:|---:|
| Unique module IDs | 2,000 | 2,386 |
| Distinct exact primary canonical skills | 291 / 504 | 314 / 504 |
| Canonical skills not represented by an exact primary skill in this scope | 213 | 190 |
| Noncanonical primary IDs observed | 0 | 0 |
| Modules with objective, worked example, formative practice, embedded check, transfer and provenance fields present | 2,000 | 2,386 |
| Modules with hints and answer fields in embedded check | 2,000 | 2,386 |
| UNVERIFIED + UNPUBLISHED source status | 2,000 | 2,386 |

All embedded checks must remain **formative**; a check containing hints/keys is not independent evidence. The structural scan found no top-level prerequisite/next/diagnosis/retest/repair/independent/link keys matching its name heuristic. It found 150 activity_design fields across the full intake. Do not mistake the absence of literal top-level fields for proof that external canonical graph or visual/diagnostic sidecars are absent; resolve those independently. Do not infer visual quality from activity_design presence. Existing module fields must not be rewritten wholesale.

| Canonical namespace | Skills | Rollout skills | Rollout modules | Intake skills | Intake modules | No exact primary mapping in intake |
|---|---:|---:|---:|---:|---:|---:|
| coding | 49 | 38 | 228 | 42 | 379 | 7 |
| system_design | 12 | 0 | 0 | 0 | 0 | 12 |
| behavioral | 11 | 1 | 1 | 1 | 1 | 10 |
| interview | 7 | 3 | 7 | 3 | 7 | 4 |
| resume | 6 | 1 | 1 | 1 | 1 | 5 |
| projects | 5 | 0 | 0 | 0 | 0 | 5 |
| cs_fundamentals | 12 | 6 | 47 | 8 | 65 | 4 |
| computational_thinking | 34 | 18 | 169 | 18 | 172 | 16 |
| os | 14 | 10 | 59 | 13 | 90 | 1 |
| networking | 15 | 11 | 60 | 13 | 75 | 2 |
| architecture | 14 | 0 | 0 | 7 | 10 | 7 |
| software_engineering | 18 | 14 | 61 | 15 | 65 | 3 |
| communication | 12 | 0 | 0 | 0 | 0 | 12 |
| technical_interview | 10 | 6 | 28 | 6 | 29 | 4 |
| behavioral_interview | 10 | 9 | 50 | 9 | 50 | 1 |
| sdlc | 8 | 0 | 0 | 0 | 0 | 8 |
| reasoning | 22 | 18 | 140 | 18 | 140 | 4 |
| verbal | 8 | 8 | 90 | 8 | 92 | 0 |
| sql | 23 | 18 | 104 | 20 | 151 | 3 |
| internet | 10 | 0 | 0 | 1 | 4 | 9 |
| c | 16 | 10 | 60 | 10 | 60 | 6 |
| python | 40 | 10 | 28 | 10 | 28 | 30 |
| aptitude | 31 | 24 | 180 | 24 | 180 | 7 |
| pseudocode | 30 | 22 | 120 | 22 | 123 | 8 |
| dsa | 53 | 34 | 374 | 35 | 471 | 18 |
| java | 20 | 16 | 76 | 16 | 76 | 4 |
| cpp | 14 | 14 | 117 | 14 | 117 | 0 |
| **Total** | **504** | **291** | **2,000** | **314** | **2,386** | **190** |

**Decision:** 2,000 is a reasonable initial teaching budget but the selected 2,000 are **not sufficient as currently distributed** to cover the full exact-primary-skill syllabus; don't multiply the bank blindly. The 386 additional drafts extend exact primary skill coverage by 23 beyond selected rollout (some also overlap); review those first and reuse applicable rich existing material from canonical non-Kinetic registries/branches. For the remaining 190 exact-primary gaps, inspect other existing lessons and reviewed component/skill mappings before creating new source. If necessary reallocate the 2,000-slot rollout and/or extend it with genuinely missing modules. Distinct supplementary labs and transfer variants are valuable; do not delete based on same skill alone. A single complex skill can require multiple modules; one skill mapping does not certify all objectives. Every 504 must receive an explicit coverage disposition (eligible, exists but unreleased, recover/repair, reviewed cross-skill mapping, required new content, or goal-specific optional/extension). Evaluate prerequisites and independent supply separately. No automatic approval or claim that 190 new items alone solves depth.

## D2. Universal module definition: the smallest complete educational vertical slice

Each released module resolves the following **logical contract**, through actual existing source and compatible adapters/approved sidecar records and shared engines. Fields below name responsibilities, not instructions to invent a second schema or fill every source JSON with duplicate data. Link via exact IDs/version/hash and reviewed graph/component mappings. Where link not present, report explicit missing/blocked; no fabricated IDs, auto-generated semantic matches, LLM inference from titles, or false completion.

| Contract area | Required content and linkage | Student behavior / acceptance |
|---|---|---|
| Identity and lineage | lesson ID/slug, version, source blob/hash, author/reviewer, provenance/license, trust/publication; exact canonical primary skill, optional reviewed secondary, stable concept component and learning objective; scope language(s)/subject/unit/stage | One identity per authored objective/version, no duplicate credit for mirrors; hash or incompatible version change invalidates old approval, pinned history remains. |
| Graph position | reviewed entry prerequisite and alternative prior foundation; canonical graph edge(s), dependency evidence threshold from existing policy; foundation/model/breadth and D1–D5 depth context; successors identified through same graph and eligible module inventory | Learner arrives via prerequisite-aware route; previous mastered skill stays measured; missing prereq → eligible foundation/repair or explicit release gap; manual exploration allowed under existing gates, not automatic unlock. Next module is a dynamic eligible choice, not hard-coded linear URL. |
| Intent | concise why, outcome (“I can…”), prior knowledge, input/constraints, concept boundary, interview language, common misuse, duration and challenge | Clear learner purpose before code/formula; diagnostic optional at entry, no gate based on self-report alone. |
| Concept and reference | correct definition and intuition, example/nonexample, pattern recognition cue, counterexample and conditions under which rule fails, concise notes/mind map/formula link | Student can articulate mechanism and choose applicable model, not memorize answer. |
| Visual/runtime state | existing supported primitive/scene, declarative parameters and semantic anchors; input/state/output schema, ordered frame or event transitions, snapshot/reset/resume, source/line mapping when real supported compiler data, deterministic authored trace explicitly labeled otherwise; accessibility fallback | Manipulation changes actual model; code/variables/flow/output agree; pause/next/back/replay/reset, speed 1.5× default, keyboard/reduced-motion and mobile. No fabricated AST or animation-only credit. |
| Seven-beat progression | Feel purpose; Discover manipulate; Predict commit before reveal; Build construct/experiment; Break perturb genuine failure; Transfer unseen practice context; Return concise recap/mind map and reference | Meaningful inputs and feedback at appropriate beats; not forced identical scene layout for every topic; exact resumed state/step/version; one scene can cover small objectives with appropriate depth. |
| Formative exercise | reviewed practice family, graded/meaningful expectation, explicit constraints, distractor rationale, attempts, hint ladder, explain after suitable attempt, worked solution and complexity/edge cases where relevant | Feedback teaches, not shames; assisted practice and exposed answer marked; no independent credit/XP from formative check alone. |
| Diagnostic model | target component, distinct misconception hypotheses plus unknown/careless/infrastructure alternatives, error/response evidence signals tied to reviewed mappings; eligible discriminating probe references with distinct family and exposure prerequisites | Not all wrong answers are same misconception; ask targeted low-cost probe only if useful and available, not compulsory diagnostic after every lesson. If uncertain, show contrast/worked example, retain uncertainty. |
| Targeted repair | misconception-specific repair recipe or existing related lesson, relevant contrast/visual broken example, prerequisite branch, what correction must demonstrate, fresh formative reapplication | Repair explains why failure happened and allows reattempt; cannot silently replace whole curriculum or claim repair complete on viewing. |
| Independent assessment | one or more eligible exact released private assessment item/family references resolved by server against skill/component/context, acquisition/transfer/retention eligibility, version and reviewed key/official judge contract, attempt ownership and no-hint policy | Separate server-owned session after appropriate learning or voluntary readiness; fresh family not seen in lesson/practice/probe; graded server side; no key/hints/solution before assessment, don't reuse embedded checks. If no eligible item, show assessment supply gap. |
| Independent retest | reviewed repair mission/discriminator identity, fresh unseen family different from formative/failed/exposed items, unassisted verified result, exact operation/session/version | Repair closure only from existing canonical verified policy; proposed two-family proof where applicable until integrated/calibrated, not a new universal threshold. Failure keeps repair open or prompts new evidence, no pretend completion. |
| Retention and progressive transfer | scheduled due retrieval through canonical review/SRS and cognitive checks, delayed milestones when actual anchors/supply qualify; new context/family for transfer, mixed challenge, increasing help reduction or one difficulty axis | No cram-induced “mastered”; missed days replan, elapsed time real, no three delayed checks same session. Reuse reference/revision notes but independent retrieval is fresh. |
| Durable learner state | module/version, owned session/encounter, current beat/scene/step, revision/parameters, attempted/hint/feedback/exposure state, state snapshot ID, actual independent evidence references, due review/repair and next decision | Cross-device resume exact legitimate step; stale revision rejected; reset local experiment doesn't reset server mastery; authorized logout/private cache cleanup. |
| Next action and progress | graph prerequisites and validated content availability, current independent skill evidence, repair/review, transfer eligibility, budget and selected goal/language; decision reason + safe route/ID/version | Return one real eligible next action (or explicit no eligible content/budget) with human-readable reason, candidate alternatives user can explore; no random topic or external AI decision. Tracker distinguishes learning vs independently measured vs mastered vs due review vs blocked. |
| Quality and release | schema/execution/visual/answer proof, accessibility/performance, exact source hash reviewer approval, private key/DTO safety, tests and release evidence, rollback/version | Module remains draft until qualified review; passing code compilation or generated scene not enough. No hidden test keys in public content. |

Minimum per-module **connectedness is contractual**, not merely presence of an assessment array. A lesson may reuse shared skill-level diagnostic/repair/check/review families, rather than 2,000 custom engines, but mappings must be explicit and source/version validated, and evidence flows must actually work for the lesson. Related modules may build an objective progressively: intuition → construction → failure/repair → transfer. Every new variant must teach a different skill component, complexity or context; avoid duplicate same-model examples with only numbers changed.

### D2a. Authored interaction and problem quality by subject (shared recipes, not per-module JSX)
- Programming/DSA/pseudocode: code, stdin, declarative trace/actual supported instrumented steps, variables/stack/heap/array state, source span, branch/loop flow, stdout/stderr, validated test input/output and inference, debugging/optimal complexity, compiler cancellation/fallback; authored vs actual run clearly distinguished. No exact output for undefined C behavior.
- Quant: units, named variables, base/ratio/time/work graph, step math and counterexample when shortcut invalid; reviewed exact/fraction/tolerance policies and explicit denominator/rounding.
- Reasoning: constraints and their provenance, family/seat/order/graph or visual pattern, elimination trace, verify uniqueness or explicitly possible/multiple/insufficient solutions; no fabricated diagram support.
- Verbal: original/licensed passage, selectable evidence spans/annotations, alternatives/rationale, grammar context/dialect, inference vs claim; human-reviewed or validated rubric for open text, not AI self-grade.
- SQL/DBMS: pinned dialect and bounded isolated fixture, result rows/multisets/ties/NULL and join multiplicity, normalization/transaction trace; official evaluator separate from live platform DB. 
- OS/CN/architecture/system design: queues, CPU scheduling/time/memory/page/packet/resource and dependency traces with declared assumptions; hands-on labs and verified trace semantics, reviewer-evaluated design when authoritative rubric exists.
- Git/engineering: disposable fixture repo or declarative branch/merge trace, tests, error/log feedback, no execute arbitrary commands on student host or real production. Project/interview/communication exercises use real work/rubrics, coach feedback remains advisory without validated grade.

## D3. Deterministic decision policy — core learning works with external AI APIs disabled

**Hard dependency line:** BountyCode's **own authenticated application APIs, PostgreSQL/Supabase auth/state and authorized hosted/static content delivery** are necessary for cross-device trusted learning. “No external APIs” means no mandatory third-party LLM, AI grading, remote compiler-as-default, external question fetch, automated answer generator or cloud recommendation API in core lesson/practice, evidence, diagnosis, repair, retest, SRS and planning. Authentication, storage/CDN, optional payments/transactional mail are infrastructure integrations, not decision intelligence. Browser can teach released cached formative content and run supported compiler locally when offline; official assessment and state synchronization require authorized services, never fabricate acceptance. No secret API keys or hidden grading data in browser. Cresnel optionally calls quota-limited grounded coaching provider; disabled key, quota failure or outage gets reviewed deterministic authored narration/hints; same plan, grading and learning flow. Do not substitute external generator or use LLM as a required path.

**One next-action owner:** existing daily_planner, candidate_catalog, preparation_schedule and cognitive context services, not frontend, chatbot, separate per-subject planners or one hard-coded successor for every lesson. Candidate set derived from actual released scope/language, predecessor evidence, content version, ability, learner preferences, due obligations, plan/accounted budget, genuine fresh independent supply. Respect current scheduling policy and conflict resolution; following is acceptance precedence/design, not new deployed policy:
1. Security, role/entitlement, release/trust, version, language, own session, budget and availability are hard constraints.
2. Resume valid unfinished owned work (especially official attempt); stale/revoked/ineligible returns reason and available alternative. No force-complete.
3. Due independent retention or verified repair/retest obligation prioritized when eligible and within time; otherwise show outstanding due and candidate available foundation/appropriate review. Never generate fake assessment.
4. If prerequisites unproven, select eligible support/previous concept (no upfront mandatory diagnostic). If learner hasn't learned, show intuition/trace; if guided success only, fade help then schedule independent check.
5. Wrong unassisted evidence → competing hypotheses, not auto diagnosis. Use authored misconception-discriminating probes and `cognitive_diagnosis` advisory information-gain ranking with known uncertainty. If no calibrated candidate / unavailable probe, use reviewed contrast/example or prerequisite support; never claim certain label. Prefer fresh discriminators, exclude exposed family, stay in budget.
6. Current skill acquisition/transfer/check/review eligibility uses canonical evidence and existing cognitive_check reservation. In inspected `cognitive_checks.py` acquisition and follow-ups are not equivalent: two correct distinct source-context acquisition families since last failed context required before transfer/retention on same component; retention milestones 7/21/45 real elapsed days separated, previous milestone verified where required. Preserve actual policy, not arbitrary “six correct means mastered.” Track canonical mastery rule separately. `cognitive_diagnosis.py` research candidate logic requires at least two distinct families by default, uncertainty threshold and margin with unknown hypothesis; don't promote an uncalibrated candidate as authoritative diagnosis. `cognitive_tutoring.next_intervention` is advisory and chooses only available actions; `evaluate_repair` returns non-authoritative candidate proof, not actual closure writer. Integrate reviewed proof with existing authoritative repair path only when tested.
7. If successful independent evidence and prerequisites permit, choose new eligible transfer, combination, more difficult variant or next canonical skill; if learner already demonstrates competence, skip redundant teaching (not evidence). No forced all-language paths; alternate between parallel goal lanes based on time and eligible subjects. Score existing bounded curriculum and company relevance; role tags are not actual frequency. Rank deterministically for equal inputs with stable ID tie-break; preserve actual policy weights unless calibrated/approved.
8. Account mission/attempt exactly once, commit persisted evidence/repair/review/reward through canonical writer and idempotent transaction, replan from fresh snapshot; return action ID, content ID/version, skill, kind, route, reason, due status, minutes and plan revision or explicit gap/no eligible action. No unauthenticated grades or XP, no AI estimate altering official state. Learner sees actionable reason (“practice loop boundaries first”, “retention due”, “fresh assessment unavailable”), not internal probability or hidden keys.

**State transitions:** eligible/unmeasured → formative session active → guided/formative passed or needs support → eligible independent → independently answered/graded (record attempt even if incorrect) → measured state according to existing evidence threshold → transfer or revision OR uncertainty/probe → targeted repair → fresh retest → verified closure only on authoritative proof → delayed retention/transfer. Orthogonal flags: release gap, prerequisite blocked, budget exhausted, unavailable grade adapter, due review, repair open, session conflict, infrastructure error. Do not collapse into a single progress percent. An error/outage does not decrease measured competence. No shortcut via client completion or award. Review scheduling independent of lesson viewing; keep old version evidence and content changes auditable. 

## D4. A complete connected reference example (design, not fabricated source IDs/approval)
**Java nested-loop boundary model:** after existing independently evidenced variables, decisions and simple loops, student manipulates outer/inner counters and predicts number of pairs. CodeSync highlights nested condition and actual authored states; build a pair enumeration, break with wrong final bound (e.g. exclude final index), compare missing pairs and state table, transfer to a different pair-based problem, return to recap. If wrong prediction, guide contrast; after unassisted check failure distinguish inner start, outer bound, off-by-one and accumulator mistakes with reviewed probes, not assume all errors are same. Targeted repair visualizes missing boundary pair, followed by separate fresh independent family with unseen representation. If evidence shows success, planner chooses eligible next loop/array model or subsequent DSA prerequisite; if no safe independent supply, show gap, not fake mastery. If actual compiler trace unsupported, label authored trace. On reload preserve scene snapshot/current counters and question exposure; never replay an already exposed family as independent. 
**Quant percentage base:** change original vs new bar denominator, weighted/successive change practice, diagnostic contrast base vs arithmetic, repair reverse-base understanding, fresh independent applied scenario and delayed retrieval.
**SQL join:** preview source rows, NULL and duplicates, predict cardinality, build query against local fixture, break by wrong inner/outer join, transfer to unseen schema. Probe multiplicity vs join filter, repair with row animation, official grade from isolated verified DB fixtures if supported; otherwise formative only.
**Reasoning/verbal:** condition graph or textual evidence; deliberately contrast plausible invalid inference, probe premise interpretation vs careless omission, reapply in new context, reviewed independent key; subjective/free text feedback not authoritative without validated rubric. 

## D5. Exact implementation artifacts and validation gates for every module
For each source row in CSV, reconcile existing source/sidecar/graph/assessment owners and produce actual disposition: KEEP (already fit), REPAIR (specific gaps and tests), RECOVER (better branch source), MERGE PEDAGOGICAL DUPLICATE (preserve history and distinct variants), ADD DISTINCT MISSING OBJECTIVE (only after audit), or BLOCK (reason). Record no fabricated skill or approval. The *ledger* must include actual resolved predecessor(s), canonical component, child/next candidate route resolved by planner, scene adapter/primitive and sample execution, practice family/assistance trace, reviewed misconception hypotheses/probe, repair reference, independent reserved item-family eligibility, retest and retention availability, difficulty, version/hash, review result and evidence link. Existing per-domain 291/314 source mappings are baseline not target. Review 2,000 selection after recovering supplemental/legacy material. Do not add new source files to hit a quota while missing a shared module dependency.

Golden reference acceptance: real authenticated student starts upstream lesson, can manipulate + resume + reveal formative hint, commits an unassisted fresh independent check against actual eligible released content, server score and durable DB observation visible, next recommended action changes as expected, diagnosed/uncertain path chooses actual eligible probe or contrast, targeted repair completed formative only, fresh independently graded retest/closure, due retrieval scheduling and reload honored. Test passing and failed independent checks, assisted attempt, duplicate/replay/concurrent request, unavailable item/family, stale content/version, unauthorized owner, missing predecessor, no available minutes, canceled compiler, external AI credentials absent/provider failure, offline then sync, reduced motion/mobile and route changes. On external AI disabled, all deterministic routes and grades still work when own backend/runtime/content available. Verify same input snapshot yields same decision; deliberate change (independent result, preference, deadlines, repaired evidence or due review) changes only appropriate ranking for valid eligible candidates. Confirm no client grades, fabricated labels, keys, hidden tests or private family IDs exported. Integration test must involve actual DB/evidence/assessment, not just mock adapter. Repeat across code, quant, reasoning, verbal, SQL/CS and advanced transfer before scaling.

Publish per-item reviewed scope ONLY through existing source hash approval and trusted question release. Report verified counts separately: source, structurally valid, educationally reviewed, contract linked, independent supply verified, diagnostic/repair/retest linked, approved, launchable, e2e verified. Missing link is explicitly not release-ready. Do not replace the student experience with static notes, bypass diagnosis because optional external AI isn't available, or count static textual hints as adaptive intelligence. Preserve previous lessons and branch work. No BountyOps, no production data changes in this audit.

## Appendix E — Concrete problem-model curriculum and production authoring specification (2026-12-30 IST)

**Normative curriculum refinement.** The six domain tables contain 174 instructional coverage rows (33 quant, 25 reasoning, 23 verbal, 23 common programming + 4 language-specific coverage rows, 39 DSA, 27 SQL/CS/engineering/interview). Each row contains multiple concrete teaching submodels; these are not 174 new canonical skill IDs or a count of implemented modules. Appendix E is the teaching-level expansion of the 36 units in this PRD, not a second curriculum, another skill-ID inventory or an assertion that every listed model is implemented. Internal skill keys remain necessary for joins and mastery; students see named concepts, problems, worked reasoning, and evidence. The unit and model tables together determine content sufficiency; the actual inventory/approval ledger determines publication. Do not equate a model row, an exercise, a skill key, a scene, or a draft with a complete module. Existing content must be reused first; no blanket regeneration of 2,000 source files.

### E1. Research scope, provenance and coverage decisions

Checked public scope references on 2026-12-30. These establish subject coverage and instructional/engineering principles, **not private past-paper frequency, exact company question probabilities, endorsement, or actual placement outcomes**. Author all examples, question variants, artwork, rubrics and tests independently. Reference only the categories and pedagogical principles; no scraping protected assessments, copying test stems, private OA questions or claims of official company affiliation.

| Public reference | Product implication |
|---|---|
| [TCS iON NQT Cognitive](https://www.tcsion.com/hub/national-qualifier-test/cognitive-ability/) | Cover numerical, language and reasoning preparation as genuinely distinct streams, including interpretation and timed applied reasoning, not coding alone. Verify current exam configurations against official sources before making company claims. |
| [AMCAT module information](https://www.myamcat.com/help/solution/which-module-should-i-attempt-in-the-amcat/35888) and [exam structure](https://ingvysyabank.myamcat.com/help/solution/what-is-the-exam-pattern-of-amcat-what-is-the-marking-scheme/35884) | Separate quantitative, logical and English ability from role-dependent programming. Personality practice is reflective, not a right-answer aptitude or employment prediction. |
| [SHL numerical ability fact sheet](https://service.shl.com/docs/Verify_Numerical_Ability_Fact_Sheet.pdf) | Include realistic chart/table interpretation, proportional calculations and data-driven conclusions. Scope differs across assessments; advanced geometry/sequences are broader coverage, not claims about this particular test. |
| [MIT 6.006 syllabus](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-fall-2011/pages/syllabus/) and [calendar](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-fall-2011/pages/calendar/) | Require data structures, analysis, sorting, hashing, graphs and DP; teach modeling, correctness and cost, not memorizing code templates. |
| [ACM CS2023 computer science foundations](https://csed.acm.org/computer-science-foundations/) | Cover programming, abstraction, problem solving, maintainability, computer systems, operating systems, databases and networks in addition to algorithms. |
| [IES practice guide: organizing instruction and study](https://ies.ed.gov/ncee/wwc/Docs/PracticeGuide/20072004.pdf) | Alternate worked examples with attempts, combine meaningful visuals and explanations, use retrieval and delayed review. The suggested BountyCode scheduling/thresholds are product defaults, not claims of scientifically proven universal cutoffs. |
| [Web Vitals methodology](https://web.dev/articles/defining-core-web-vitals-thresholds/), [W3C focus visible](https://www.w3.org/WAI/WCAG22/Understanding/focus-visible), [W3C animation from interactions](https://www.w3.org/WAI/WCAG22/Understanding/animation-from-interactions) | Measure actual responsiveness/stability; give accessible focus and optional motion controls. |
| [React memo](https://react.dev/reference/react/memo), [PostgreSQL multicolumn indexes](https://www.postgresql.org/docs/current/indexes-multicolumn.html) | Profile before memoizing; design indexes for actual access paths and verify on the deployed PostgreSQL version. |

**Priority definition:** Core = foundational/high-transfer for a relevant learner pathway; Applied = broader placement or cross-domain transfer; Extension = selected advanced target. These priorities are curriculum judgments, **not empirically ranked “most asked” claims**. Each company pack uses the same canonical models with versioned scope evidence, priority/rationale and role-specific coverage; pattern inference without source evidence is labeled practice recommendation, not official frequency. If valid anonymized first-party attempt/outcome data eventually supports frequency, show sample size, cohort, period and limitations; do not infer hiring probability. No mandatory diagnostic wall in onboarding. Start teaching, use small probes, then offer targeted checks; respect already demonstrated proficiency and available study time.

### E2. How to read the following tables

Each row is a concrete family of tasks; comma/semicolon-delimited submodels must actually be taught or deliberately marked unserved. **The model and its independent checks are more important than the number of IDs.** A model can span several modules when its misconceptions, mechanisms or prerequisites differ. Conversely, a simple family may share a coherent module. Each family is a coverage anchor mapped to existing canonical objectives by content review, not generated IDs replacing existing identifiers. Rows are ordered broadly from foundations to transfer, not a mandatory linear path. Every table names the actual operation/variation, a proposed visual and a discriminating check; the independent item author must still generate fresh reviewed tasks and keys with distinct family separation from practice. Use the chart/table/diagram only where it teaches; accessible controls and a textual equivalent are mandatory. Formula sheets include conditions, units, counterexamples and derivations, not merely memorization shortcuts. For numerical tasks let the learner choose a valid alternative method; no penalty for a different correct approach.

### E3. Quantitative aptitude — numerical reasoning from foundations to transfer

| Family and concrete submodels | Visual reasoning and misconception | Independent diagnostic/transfer checkpoint |
|---|---|---|
| Number representation: signed values, place value, decimals, rounding, powers of ten, scientific notation | Number line and place-value blocks; negative ordering and decimal digit alignment | Compare close negatives/decimals and estimate a result before exact computation. |
| Factors and multiples: primes, factorization, divisors, GCD/HCF, LCM, common cycles | Factor trees and overlap/timeline; confusing shared factor with first common multiple | Select GCD for equal groups versus LCM for synchronized events; justify. |
| Divisibility and remainders: divisibility 2/3/4/5/6/8/9/10/11, modular remainder, unit digits, cyclic powers | Residue wheel; illegal division of residues, period offset | Determine a large-power last digit and a remainder using a fresh cycle; verify boundary. |
| Arithmetic simplification: brackets, operation order, mixed fractions, signs, approximations, surds basics | Expression-tree evaluation with exact fraction option; left-associative operations and premature rounding | Evaluate unseen expression, then choose a defensible magnitude estimate. |
| Fractions and decimals: part-whole, equivalent fractions, reciprocal, comparison, compound fraction, recurring decimal | Fraction strips with common denominators; adding denominators, swapping part and whole | Compare close fractions without relying on guessed decimals; solve a part-whole inverse. |
| Ratio and proportion: part-part vs part-whole, scale, direct/inverse variation, compound ratio, proportional splitting | Linked ratio bars or unit-rate sliders; fixed-sum vs fixed-ratio confusion | Split budget with three unequal shares, then identify inverse scaling. |
| Percentages: percent of base, base recovery, percent change, percentage points, successive change, population/salary/marks/election share | Before-after bars with changing denominators; assuming +20% then −20% cancels | Recover an original value from decrease; distinguish relative change from percentage point difference, then apply in a new context. |
| Profit and loss: cost/selling/marked price, margin vs markup, successive discounts, tax order, break-even, equal selling price variants | Transaction waterfall for CP/MP/SP and explicit divisor; combining discounts or using wrong base | Find required markup after discount under a stated margin; independently reconcile cash amounts. |
| Simple and compound interest: principal/rate/time, growth factor, yearly/half-yearly compounding, changing rate, installments/basic depreciation | Timed balance ledger; percentage rate period mismatch and linear-vs-compounded growth | Compare two offers with different periods under explicit assumptions; solve for unknown principal or rate at feasible difficulty. |
| Averages: arithmetic mean, combined mean, weighted scores, unknown/missing value, adding/removing/replacing, average rate | Balance beam or sum/count tiles; averaging averages without group counts | Infer missing group mean from total and group sizes; find weighted rather than unweighted mean. |
| Alligation and mixtures: weighted blend, target composition, repeated replacement, concentration, dilution | Two reservoirs and conservation display; treating repeated replacement as fixed removed amount | Solve blend ratio and changed concentration after a different sequence; prove mass balance. |
| Ages and changing quantities: current/future/past ages, relative difference, age ratios, combined ages | Timeline sliders and simultaneous equations; inconsistent years or negative ages | Translate narrative to equations and reject impossible solution. |
| Partnership: capital-time weighting, joining/leaving dates, profit share, unequal duration | Capital exposure timeline; equal division despite unequal duration | Calculate shares when investments change halfway through; reconcile total. |
| Time and work: individual/combined work rates, efficiency ratios, alternate work, work remaining, days and wages | Work-unit fill timeline; adding times instead of rates, ignoring schedule changes | Solve a staged workforce change and recompute using rate conservation. |
| Pipes and cisterns: inlet/outlet, leaks, delayed start, alternating periods, fraction filled | Tank net-flow animation with bounds; treating leak as positive or extrapolating past capacity | Determine fill time and whether tank can fill when drain exceeds inlet. |
| Speed-distance-time: unit conversions, average speed equal time/distance, relative velocity, catch-up, meeting, delayed start | Moving timeline with distance and velocity graph; arithmetic averaging for equal distances | Find meeting time after head start and compare with full-trip average. |
| Trains and platforms: train length, crossing pole/platform/other train, same/opposite directions | Moving intervals; omitting platform length or relative speed units | Solve unseen crossing geometry with m/s and km/h conversion. |
| Boats, currents and circular motion: upstream/downstream, still-water speed, current, laps, racers and return trip | Vector arrows plus circular timeline; adding speeds in same direction or wrong lap condition | Infer current and still-water speed, then solve a lap meeting independently. |
| Linear algebraic reasoning: one variable, simultaneous linear equations, word problems, inequality, interval endpoints | Balance scales and number line; reversing inequality under negative multiplier | Solve unknown quantities, choose admissible integer solutions and verify constraints. |
| Quadratic and other algebra: factoring, roots/discriminant, identities, exponents/log basics, direct substitution | Graph/area model and root markers; extraneous roots, domain restrictions | Identify physically valid root and evaluate original equation. |
| Progressions and series: AP/GP nth term, finite sum, inserted means, telescoping intro, pattern recognition | Stepped term table; confusing index origin or ratio with difference | Determine missing term from conditions and independently sum transformed sequence. |
| Geometry foundations: angles, parallel lines, triangles, similarity/congruence, polygons, Pythagoras | Constructible diagram with labeled given relations, not scale guessing | Compute unknown lengths/angles using a stated property; recognize insufficient data. |
| Circles and mensuration: circumference, arc, sector, area, perimeter, combined shapes, surface area, volume and capacity | Decompose shapes and scale dimension controls; area-vs-linear scaling or radius vs diameter | Compare changed dimensions and material/capacity; handle units squared/cubed. |
| Coordinate geometry: distance, midpoint, slope, intercept, areas, lines and intersections | Coordinate plane with movable points; vertical line undefined slope, sign errors | Find intersection/length and identify collinearity without relying on drawing. |
| Counting principles: product/sum rule, arrangements, repetitions, identical objects, circular permutations, selections and restrictions | Tree/grid choices; order vs selection, overcounting | Count restricted selections versus arrangements; cross-check small case enumeration. |
| Probability: sample spaces, complement, independent/dependent draws, without replacement, conditional, mutually exclusive, basic Bayes extension | Frequency grid / branching tree with mass totals; adding overlapping outcomes or wrong denominator | Solve new two-stage event and separate conditional from marginal probability. |
| Descriptive statistics: mean, median, mode, range, quartiles, outliers, dispersion, basic variance/std deviation extension | Sorted dots, balance beam, box plot; center sensitivity and count weighting | Compare summaries for changed data; select measure that fits scenario. |
| Tabular data interpretation: row/column normalization, missing cells, rankings, totals, ratios, weighted summaries | Highlight numerator/denominator with row/column filters; double counting totals | Answer from different table with explicit unit, base and relevant row/column. |
| Bar/line chart interpretation: stacked/grouped bars, trends, rates, index/base-year series, interpolating within stated assumptions | Trace chart values and axis scale; treating slopes as levels, truncated axis | Choose supported claim and compute relative change using fresh chart. |
| Pie and proportional charts: share, sector angle, cross-pie comparisons, change in absolute total vs share | Angle-to-fraction and linked total bars; comparing percentages across different totals | Infer actual count from two periods and reconcile total 100%. |
| Caselet/multi-source data interpretation: prose + tables, missing information, constraints, operations/financial context | Build data table from narrative; unit normalization and provenance | Integrate two data sources and state unresolved data rather than inventing it. |
| Approximation and estimation: rounding bounds, significant digits, options elimination, error checking, dimensional sanity | Error interval scale; rounding before aggregation and closeness ambiguity | Select robust answer under permitted precision, estimate order of magnitude before exact. |
| Numerical sufficiency and mixed transfer: unknowns vs equations, rate+percentage, mixture+ratio, budget+data charts | Dependency graph and switchable models; assuming unstated conditions | Decide which information suffices; solve novel scenario without model label or hints. |

**Sequence and depth:** core numerical literacy, ratio/percentage, rate and data reading first; practical money/work/speed and algebra follow; geometry/counting/probability/statistics applied; combined charts, unfamiliar caselets, sufficiency and more advanced math when prerequisites established. Mental math means valid speed methods with accuracy checks, never forced tricks. Provide learner-specific formula sheet assembled from covered models and misconception-linked notes with independent recall; not all formulas visible during closed assessments.

### E4. Logical reasoning — patterns, constraints, inference and visual reasoning

| Family and concrete submodels | Visual reasoning and misconception | Independent diagnostic/transfer checkpoint |
|---|---|---|
| Numerical patterns: arithmetic/difference, ratios, alternating, interleaved, squares/cubes, recurrence, missing/wrong term | Layered difference tracks and candidate rule; fitting few terms with multiple possible rules | Choose a uniquely constrained rule or flag ambiguous stem; predict unseen term with explanation. |
| Alphabet and alphanumeric patterns: alphabet positions, skips, wrap, reverse, mixed letter-number series | Letter wheel indices; off-by-one/wrap and invented mapping | Apply a rule to new string and detect distractor-specific index error. |
| Analogy and classification: semantic relation, number relation, shape attribute, odd one out, hierarchical category | Relation labels, feature comparison; superficial similarity instead of same relation | Select same relationship and reject plausible unrelated options. |
| Coding and decoding: substitution, positions, shifting, reverse, alternating rule, symbol-word constraints | Mapping table with incremental decode; unjustified rule or non-invertible assignment | Decode new phrase with sufficient examples; verify unique encoding. |
| Directions and distance: turns, facing, displacement, shortest path, bearings, grid routes | Movable compass and coordinate path; mixing turn-relative and absolute direction, path length vs displacement | Reconstruct end/facing and distance in novel route. |
| Family relationships: kinship links, generational relations, gender only when given, indirect relationships | Explicit graph; unsupported assumption on gender or relation | Trace new family graph and say when relation is underdetermined. |
| Ranking and ordering: left/right positions, above/below, total persons, ties, comparisons | Ordered slots with constraints; double counting person and ambiguous tie rules | Infer possible position range and identify uniqueness. |
| Linear seating: single/multiple rows, opposite facing, left/right, adjacency, gaps, end constraints | Reversible row viewpoint and slot elimination; observer vs participant orientation | Solve unfamiliar arrangement with validated unique asked answer. |
| Circular seating: facing inward/outward, clockwise, opposite, neighboring, mixed orientation | Rotatable circle with orientation arrows; rotational equivalence and relative left/right | Answer invariant query under rotation with exactly stated facing. |
| Floor/building/box puzzles: vertical order, offsets, colors/objects, comparative constraints | Grid constraint propagation; one-to-one domain assumptions | Solve small novel multi-attribute puzzle and test contradictory clue. |
| Scheduling and grouping: days/slots, assignments, inclusion/exclusion, teams, resources and precedence | Candidate grid with propagation; treating “not both” like “neither” | Determine feasible schedule, forced assignment, or impossible option via solver. |
| Selection and distribution: quotas, if-then membership, exactly/at least/at most, pairing, partition | Constraint cards and count bounds; implication reversal, prematurely fixing value | Select all feasible groups or a uniquely forced membership. |
| Input-output transformations: stable sort/reordering, alternating transformations, intermediate stages | State-machine trace; applying rule twice or using wrong prior state | Infer next/earlier stage from enough evidence; validate algorithm with new sequence. |
| Categorical syllogisms: all/some/no, inclusion/exclusion, existential assumptions, possibility vs necessity | Set regions with explicit existence markers; converse, existential import | Select logically valid conclusion using countermodel for invalid one. |
| Propositional logic: AND/OR/NOT, if/only if, necessary/sufficient, implication/contrapositive, truth tables | Truth-value switches and implication arrows; inverse/converse confusion | Evaluate unfamiliar condition and produce a counterexample to tempting conclusion. |
| Statement and conclusion: factual inference, what must/may/cannot follow, quantifiers | Premise-to-claim trace; outside knowledge instead of given evidence | Choose only entailed claim; supply minimal contradictory scenario for rejected claim. |
| Assumption and argument: implicit premise, strengthen/weaken, relevance, cause/effect, alternative explanation | Evidence/claim links; confusing correlation with causation or necessary with sufficient | Identify assumption whose removal breaks argument, then choose best supporting evidence. |
| Data sufficiency: individual vs combined statements, definite answer vs unknown, redundant info | Two-pane evidence toggles; solving both when one enough, counting unknowns without independence | Classify by sufficiency for new question; prove insufficiency via two valid worlds. |
| Decision making: rules/eligibility, exceptions, ordered priorities, fact checking, situational trade-offs | Rule tree with evidence and exception branch; skipping conditions or subjective judgment as objective | Apply rule to new candidate; ambiguous cases deliberately labeled, not falsely scored. |
| Visual sequences: rotation, reflection, translation, count, position, shading, composite attributes | Step animation with toggled attributes; conflating reflection and rotation | Choose next figure from an original pattern; identify independent changing attributes. |
| Matrix figures and analogies: row/column rule, overlay, XOR/intersection, missing cell | Layer overlay and explicit row/column comparisons; spurious single-axis rule | Complete novel matrix with uniqueness verified by rule constraints and review. |
| Mirror/water image and folding: reflection axes, orientation, paper fold/cut/hole and successive reflection | Foldable grid with visible axes; reversing wrong axis or missing layers | Predict unfolded holes and explain symmetry; provide equivalent text/accessible coordinates. |
| Cubes/dice and spatial visualization: nets, opposite faces, rotations, painted cubes, sliced volumes | Rotatable net/solid with face labels; confusing opposite vs adjacent, corner/edge counts | Select legal cube orientation or classify painted small cubes; verify with geometric model. |
| Calendars/clocks: modular day offsets, leap rules, dates, angle/time, relative rates | Calendar cycle and moving hands; leap boundary, minute-hand motion during hour | Determine day or smaller angle with explicit convention; check year boundary. |
| Factual verification and attention: compare codes, tables, rule exceptions, sequence auditing | Side-by-side comparisons without reveal until attempt; speed-induced omission | Identify exact mismatch in fresh records under accuracy-first conditions. |
| Multi-constraint mixed reasoning: blended ordering, scheduling, allocation, conditional conclusions | Shared constraint board, progress per established fact not solver auto-reveal | Solve unseen puzzle with ambiguity test and independently check a different forced conclusion. |

**Uniqueness law:** a tiny exhaustive enumerator with proven constraints (or independently reviewed logical proof) verifies that the intended answer is uniquely valid, even if multiple complete arrangements are possible. Do not grade alternate valid arrangements as wrong. The author declares orientation rules, interpretations, and domain assumptions; no guessing based on diagram proportions. Non-verbal items need accessible equivalent when measuring reasoning rather than specifically visual ability; disclose limitations instead of claiming equivalence. No involuntary speed-only failure during learning.

### E5. Verbal ability — language, comprehension, argument, communication

| Family and concrete submodels | Visual reasoning and misconception | Independent diagnostic/transfer checkpoint |
|---|---|---|
| Sentence structure: subject/predicate, phrase/clause, independent/dependent, fragments/run-ons, punctuation | Clickable clause spans and role highlighting; treating length as completeness | Repair a novel fragment or run-on while retaining meaning. |
| Subject-verb agreement: singular/plural, intervening phrases, coordinated subjects, collective/indefinite nouns, either/neither | Align head noun to finite verb; nearest-noun distractor | Select agreement in fresh sentence and explain head noun, handle documented dialect choices. |
| Tense and aspect: simple/progressive/perfect, sequence, time markers, consistency, future forms | Timeline of events and reference time; equating tense with superficial keyword | Choose tense from new timeline and preserve stated meaning in correction. |
| Modals and conditionals: possibility/obligation, real/unreal condition, hypothetical past, polite request | Scenario branches and modal strength; mixing condition and consequence tense | Select best form given intent, compare counterfactual vs prediction. |
| Articles, determiners and quantifiers: a/an/the/zero, count/mass, few/little, each/every, some/any | Noun referent and countability markers; letter rather than sound, generic vs specific | Complete new context with justified reference and quantity. |
| Pronouns and reference: case, agreement, reflexive/relative, antecedent clarity, who/whom when relevant | Link each pronoun to potential antecedent; ambiguous reference | Rewrite to disambiguate, or choose grammatically justified variant. |
| Prepositions and conjunctions: time/place/relation, dependent prepositions, coordination/subordination, connective meaning | Relationship links and timeline; collocation vs literal spatial meaning | Select preposition or conjunction according to context; distinguish contrast/cause. |
| Modifiers and word order: adjective/adverb, misplaced/dangling modifier, scope, positions, comparison | Move highlighted modifier to its true referent; ambiguity or unequal comparison | Correct unintended meaning without altering the core message. |
| Parallelism and comparison: coordinated structures, correlative pairs, comparative/superlative, like-for-like comparison | Aligned grammatical roles; comparing unlike entities or mixing forms | Revise fresh sentence with parallel semantic and grammatical structure. |
| Voice and reported speech: active/passive, object focus, reported questions, pronouns/time shifts, reporting verbs | Role transformation and event reference; mechanically changing tense when not warranted | Transform new sentence under a specified reporting context and retain facts. |
| Word formation and usage: roots/affixes, parts of speech, confusing word pairs, spelling, agreement with syntax | Morpheme blocks and sentence slots; selecting same-root word with wrong role | Choose word form from new context; avoid dialect/spelling ambiguity. |
| Vocabulary in context: synonyms/antonyms, connotation, polysemy, precise word, contextual inference | Evidence highlights around word; choosing dictionary meaning unrelated to context | Infer sense in new paragraph, distinguish near synonyms by nuance. |
| Collocations, idioms and phrasal verbs: usual pairings, literal vs figurative, register, business phrases | Phrase links and situational examples; literal interpretation and unnatural pairing | Choose natural usage in novel context and explain intended meaning. |
| Sentence completion and cloze: grammar clues, semantics, discourse connectors, multi-blank consistency | Tokens with local/global evidence; fitting one blank while violating another | Complete fresh passage and justify word using surrounding evidence. |
| Error spotting and sentence improvement: agreement, tense, modifiers, usage, punctuation, no-error, concise precision | Contrast candidate versions with meaning preserved; overcorrection or accepting fluent error | Choose correct sentence; include genuinely no-error cases and avoid subjective key. |
| Para-jumbles and coherence: topic sentence, pronoun/antecedent, transitions, chronology, cause/effect, sentence insertion, odd sentence | Reorder cards with discourse links; treating connector as absolute clue despite context | Order new paragraph with defensible unique coherence or allow validated alternatives. |
| Reading facts and detail: locate named facts, paraphrase, relations, compare two stated quantities | Claim-to-sentence evidence navigation; confusing stated vs plausible outside facts | Answer unseen original passage and select supporting evidence. |
| Main idea, title and summary: scope, topic vs claim, paragraph role, synthesis, over/under-generalization | Paragraph hierarchy and claim map; selecting vivid detail rather than central point | Pick summary of whole unseen passage, explain scope mismatch of distractor. |
| Inference, purpose and tone: implication, author's intent, attitude, function, context-specific tone | Evidence span and qualifier markers; speculative author intention beyond text | Infer warranted claim and identify textual support, not personal opinion. |
| Critical reading and argument: assumptions, claim/evidence, strengthen/weaken, contradictory data, causal reasoning, source reliability | Argument map; repetition as evidence, authority without support | Compare two short original arguments and identify missing evidence or valid counterexample. |
| Multi-passage and data literacy: contrast viewpoints, reconcile details, integrate chart/text, ambiguity, abstract text | Side-by-side evidence cards with provenance; wrongly mixing sources | Identify supported synthesis and conflict while preserving source distinctions. |
| Workplace communication: concise email, instructions, status update, escalation, grammar/register, interview explanation | Before/after meaning and audience; verbosity, missing action, tone mismatch | Draft response with reviewed rubric for clarity, facts and tone; objective MCQ only when uniquely keyed. |
| Spoken/HR communication: introduce self, STAR examples, clarify questions, explain trade-offs, listen and summarize | Optional text/script with rubric and feedback; no fabricated speech/emotion inference | Self/reflection or human-reviewed exercise; never claim automated authoritative employer score from unsupported free text. |

**Depth and fairness:** start with sentence and passage comprehension; combine vocabulary, grammatical repair and reasoning throughout. Avoid long lists of obscure words as primary instruction. Use original diverse passages with comparable lengths, explicit dialect standard for contested cases, readable typography and optional text-to-speech when not an assessment construct. Independent timed verbal checks disable hints and evidence reveal; do not remove accommodations needed for accessible assessment. Written and spoken open-ended tasks use transparent rubric, not invented automated interview certification.


### E6. Programming and computational thinking — common concepts, four language implementations, pseudocode and actual debugging

**Cross-language policy:** teach transferable model once, then implement language-specific semantics, examples, pitfalls and independent checks for C/C++/Java/Python when supported. A Java lesson is not a C lesson with syntax substituted. Shared objectives can be evidenced once when truly transferable; language runtime semantics and implementation checks stay language-specific. Both selected languages receive distinct implementation practice; don't force all four languages. No lesson that promises arbitrary-code compilation is published unless the actual runtime supports it and the server grader independently verifies it. Use Java Notebook as visual reference; semantic code spans, branch/loop flow and variable/output trace synchronized. Every language track includes clean code, tests and explanation of complexity; no copy-only solutions.

| Family and concrete submodels | Interactive code model and common trap | Independent coding/trace check |
|---|---|---|
| Problem decomposition: inputs/outputs, examples, constraints, edge cases, brute force, invariants | Input-contract cards → examples → pseudocode; solving one example instead of general case | Write function contract and tests for unseen problem including empty/min/max allowed. |
| Program entry and I/O: C/C++ main, Java class/main, Python script, standard streams, multiple testcases, prompt vs judge output | Notebook-style parser/output panes; printing labels, whitespace or forgetting outer testcase loop | Produce exact output for multiple hidden cases, no extraneous prompts. |
| Variables, assignment and expressions: types, initialization, precedence, compound assignment, values and scope | Memory slots, expression tree, and variable history; assignment vs equality, unintended overwrite | Predict actual state and repair a fresh short program. |
| Numeric types and conversions: signed/unsigned, integer division, remainder, cast order, overflow, floating precision | Bit/value and expression trace; truncating before converting, overflow and platform assumptions | Test min/max signed boundaries, division and tolerance with actual language. |
| Boolean and comparison: relational operators, equality, short-circuit, truthiness, De Morgan, chained logic | Branch condition panel and evaluation order; bitwise vs logical, side effects | Build guard for unsafe indexing/division and prove skipped evaluation using tests. |
| Branch control: simple if, else-if ordering, nested conditions, switch/match, fallthrough, conditional expression | Branch-by-branch flowchart; overlapping intervals, unsupported semantics or default omitted | Classify cases across interval boundaries and invalid values; hidden branch coverage. |
| Loops: for/while/do-while where supported, range, sentinels, break/continue, termination | Step/pause line pointer with counter, condition, update and output; off-by-one and missed update | Implement unseen bounded iteration with empty/single/last and sentinel behavior. |
| Nested loops: grid traversal, triangle, pairs i<j, dependent bounds, nested break, output patterns | Frozen outer row and inner path; show missing final pair for j<n−1 and compare correct j<n, counts | Predict and generate distinct pair/grid scenario, compare actual enumerated set and iteration count. |
| Functions and modular design: arguments, return, decomposition, pure vs side effect, scope, recursion intro | Call stack and argument/return links; print vs return, state leak, incorrect signature | Refactor code into testable helper and test it through authoritative runner. |
| Arrays and indexing: fixed/dynamic length, traversal, mutation, search, reverse, insert/delete cost, bounds | Index and value strip; length vs last index, skipping after delete | Implement scan and mutate/copy under explicit contract; test empty/duplicate/boundary. |
| Matrices and grid data: row-major conceptual order, nested collections, diagonal, transpose, rotation, rectangular grids | Row/column cursor, shape metadata; treating n×m as square or aliasing rows | Solve rectangular transform, single row/column and empty per contract. |
| Strings and characters: indexing, traversal, parsing, whitespace, immutable/mutable representations, substring, Unicode assumptions | Character offsets vs language representation; string reference comparison and token/line input | Tokenize or transform unseen string with explicitly stated character model and spaces. |
| References, value and aliasing: copying vs sharing, function parameter semantics, mutable objects, shallow/deep copy | Object/variable graph; confusing reference passing with rebind, shallow nested copy | Predict mutations and implement non-mutating or in-place function as required. |
| Recursion: base cases, shrinking problem, return composition, call depth, iterative equivalent | Stack frames with suspended computations; missing base case or recomputing exponential states | Trace independent recursion then implement bounded recursive/iterative solution and prove termination. |
| Exceptions/errors: parse failure, invalid input, exceptions/return codes as language allows, controlled recovery | Exact compile/runtime diagnostic and state boundary; swallowing error or conflating exception with compile error | Fix distinct exception or error path and test valid/invalid inputs under stated contract. |
| Collections and interfaces: list/vector, maps/dicts, sets, queues/stacks, ordered vs unordered, comparator/key | State/operation/cost cards, actual iteration semantics; relying on unspecified order or mutable keys | Select collection for requirements, execute operations with duplicates/ties and complexity reasoning. |
| Object-oriented modeling: classes, instances, constructors, state, methods, visibility/encapsulation, composition | Object lifelines and memory view; class vs instance state, hidden invariants | Implement small modeled domain with invariant test; no forced inheritance. |
| Abstraction and polymorphism: interfaces/protocol, inheritance, overrides, dynamic dispatch, overload semantics, abstract class | Method resolution and dynamic type labels; overloading vs overriding, subtype substitution | Predict behavior and test substitutable implementation; compare composition. |
| Files/data and resource lifetime: streams, records, bounded parsing, close/RAII/context managers where supported | Resource states; leaking handles, reading whole unbounded file, unsupported sandbox paths | Process provided bounded fixture with malformed record; use runtime-supported interfaces only. |
| Testing and debugging: unit/boundary/property checks, assertion, compile/runtime/wrong answer/TLE, reproducible input, logging | Expected vs actual, first differing checkpoint, explicit error category; changing multiple guesses without evidence | Diagnose new failing program, fix minimal cause and add regression reproducer. |
| Complexity fundamentals: input size, operation count, asymptotic bounds, best/worst, auxiliary memory, nested dependent loops | Actual count vs symbolic growth; assuming every nested loop n² or hashmap worst case O(1) | Derive bound of unseen snippet and validate tiny counts, compare alternatives. |
| Pseudocode and code reading: assignment/update, operators, branching, nested loops, arrays, functions, stack, integer semantics declared | Trace line state and output; implicit undefined division/index rules | Predict output and identify faulty statement; independently implement same objective without copying. |
| Code efficiency and maintainability: choose algorithm from constraints, avoid redundant scans/allocation, stable contracts, descriptive code, testability | Compare naive/improved with operation/memory measurements, not decorative stopwatch | Write function passing adversarial scale + correctness tests, explain trade-offs and prove behavior unchanged. |

**Required implementation-specific model coverage (never generic syntax replacement):**

| Language | Named problem families and failure modes to explicitly cover | Check |
|---|---|---|
| C | Headers/main and scanf/printf formatting, address argument and return status; char arrays/NUL/size, arrays decaying to pointers, pointer arithmetic within bounds, const, structs, stack/heap malloc/calloc/realloc/free with lifetime/ownership, double free/dangling/use-after-free concept, signed overflow undefined, bounds, pass pointer/value, recursion, compilation/linking fundamentals. | Actual C runner on defined-behavior samples; safe instrumented educational examples; predict only defined results, never claim deterministic output of undefined behavior. Test allocation failure when environment allows; don't expose unsafe sandbox access. |
| C++ | Streams/extraction/getline trap, std::string/vector/array, value/reference/const ref, copy/move foundations, iterators and invalidation, STL find/sort/lower_bound, map/unordered_map set, stack/queue/priority_queue/deque, lambdas and comparator strict weak ordering, RAII/smart-pointer concepts, class/constructor/virtual dispatch, templates basics. | Hidden tests on duplicate values, iterator boundary and custom ordering; use actual compiler dialect; avoid nonstandard headers/features unless explicitly supported. |
| Java | Boilerplate/class/main, Scanner(System.in), nextInt-nextLine consumption, primitive/reference/casts, integer overflow, null, String immutability and equals vs ==, arrays, ArrayList, HashMap/HashSet, ArrayDeque/PriorityQueue, generics boxing, constructors/access modifiers, static vs instance, interface/abstract/override, exception handling, collections comparator, StringBuilder, judge input alternatives supported by runtime. | Original Java notebook behavior and stable input/testcase flow; Java-only code compile/runtime and official judge parity; don't claim JVM behavior outside supported subset. |
| Python | Input splitting, int conversion, whitespace/indentation, print formatting, floor division and modulo, dynamic typing, truthiness, range and slicing, list/tuple/dict/set, list alias and repeated-row trap, mutability, comprehension, iterators/generators basics, functions/default mutable args, scope, recursion limits, exceptions, class/dunder foundations, sorting key, collections/deque/Counter/heapq when allowed. | Validate against actual runtime version; repeated calls, empty input, negative division and aliasing cases; no network or prohibited imports. |

Language variants of a family share conceptual teaching model and visual primitives; independent implementation tasks use the selected language's real types, I/O, runner and grader. Cross-language transfer is optional and never counted as proven from reading another language's solution.

### E7. DSA — named algorithmic models, selection conditions, proof, repair and applied problems

Every algorithm lesson must articulate input constraints, invariants, proof intuition, time and auxiliary space (including stack), compare naive and improved solution, and expose the counterexample that breaks the wrong pattern. Not all tasks admit a faster solution or unique optimal algorithm. Time and memory are measured/validated separately from claims about asymptotic complexity. Independent solutions run on authoritative tests and cannot rely on visualization state.

| Family and concrete submodels | Visual invariant and common trap | Independent transfer checkpoint |
|---|---|---|
| Arrays and sequential scan: min/max, second distinct maximum, counts, running sum, equilibrium, missing value, move zeros, rotate | Prefix state and indices; duplicate maxima, in-place vs copied | Return required result for singleton/all-equal/negative/duplicates and constrained large input. |
| Prefix and suffix aggregates: range sums, prefix/suffix min/max, product except self, difference array, range updates, 2D prefix | Accumulation bars and inclusive bounds; off-by-one query and overflow | New batched range query/update with boundary and zero/negative tests. |
| Hashing and frequency: membership, counts, duplicates, group anagrams, two sum, prefix hash for subarray sums, longest consecutive | Hash/key map, cumulative counts; duplicate index, zero prefix, collision/iteration assumptions | New frequency/complement task plus negative-prefix case, compare brute reference. |
| Two pointers: sorted pairs, dedup, partition, reverse, merge, 3Sum/4Sum, container area, pair counts | Pointer movement justified by invariant; unsorted assumption or skipped duplicates | Choose movement rule on unseen sorted or partition task; test all equal and duplicates. |
| Fixed sliding window: sum/average/extrema variants, counts, distinct anagram windows, rolling updates | Enter/leave deltas and fixed length; missing first/last or k>n | New fixed-width frequency/count task with k=1,n and invalid contract. |
| Variable sliding window: longest/shortest valid, at-most counts, minimum covering window, nonnegative sum limitations | Expand/shrink invariant, invalid versus valid; using monotone sum window on negative data | Distinguish whether sliding window works; solve unseen valid window and reject negative counterexample. |
| Kadane and subarray extrema: max sum, all-negative, start/end recovery, circular variant, max product with negative swaps | Ending-here vs global state; reset-to-zero incorrect nonempty requirement | Return max nonempty result and indices under explicit tie rule; circular/all-negative. |
| Binary search: exact, first/last, lower/upper_bound, insertion, rotated arrays, peaks, matrix search, monotonic answer | Invariant interval and midpoint; duplicates, wrong bound/update, nonmonotone predicate | Implement first-feasible answer or boundary search with empty/absent and duplicate cases. |
| Elementary sorting: selection, insertion, bubble, stable equal keys, adaptive behavior | Compare/swap/shift and stable identity; mixing pass invariant and cost | Sort structured keys while preserving stability when required; trace cost on reverse/sorted. |
| Divide/conquer sorting: merge, quick partition, pivot policies, heap sort, counting/radix when constraints allow | Merge runs, partition boundary and recursive tree; worst-case pivot and range cost | Select algorithm from workload, implement one, test duplicate keys and large case. |
| Intervals and sweep: merge overlapping, insert, intersection, meeting rooms, events, minimum rooms, inclusive endpoints | Timeline with tie/event ordering; touching intervals semantics | Solve unseen scheduling/count overlap with explicit open/closed semantics. |
| Bit reasoning: AND/OR/XOR, masks, bit count, power of two, single number, subsets, shift semantics | Bits and fixed-width interpretation; signed shift, assuming XOR handles arbitrary multiplicities | Solve novel mask property with documented integer width; overflow/sign test. |
| Mathematical algorithms: Euclidean GCD, modular arithmetic, prime testing/sieve, exponentiation by squaring, combinatorial counting | Iteration/number grid and modular state; overflow, primality below 2 | Efficient range or modular computation, cross-check small against naive and limits. |
| Linked lists: insert/delete, reverse, merge sorted, middle, kth from end, Floyd cycle, intersection, partition | Node identity and link animation; lost next pointer, values vs identity | Implement on empty/single/cycle-under-contract and preserve nodes as required. |
| Stack and expression processing: valid brackets, postfix evaluation, infix precedence, min stack, undo, monotonic stack | Push/pop and operand sequence; operand order, tie/equality policy | Evaluate unseen expression or validate mixed delimiters; adversarial nesting. |
| Monotonic stack/deque: next greater/smaller, stock span, histogram area, daily temperatures, sliding-window max | Why dominated indices exit, sentinel, equality; wrong comparator and widths | Solve new next-boundary problem or max sliding case with repeated heights/values. |
| Queues and deques: FIFO, circular buffer, queue using stacks, BFS frontier, bounded queues | Head/tail/count and wrap; full vs empty collision, stale state | Implement queue operations with wraparound or translate to BFS, test amortized sequence. |
| Heaps and selection: top-k, kth largest, running median, k-way merge, scheduling, priority tie | Heap invariant, min/max distinction, stale entries; sorting entire list unnecessarily | Solve top-k stream or merge lists with duplicates; check bounded memory. |
| Trees: binary traversal preorder/inorder/postorder/level, reconstruction when unique, depth/height, diameter, balanced | Stack/queue and subtree return states; leaf/null base and edges vs nodes | Return traversal or subtree summary on skewed/empty trees and compare variants. |
| Binary search trees: search/insert/delete, validation range, predecessor/successor, kth order, balanced concept | Subtree permitted range; validating only immediate children, duplicate policy | Find or repair violation and implement operation; check consistency and defined duplicates. |
| Tree paths and ancestry: root-leaf sum, LCA, path sum, distance, subtree counts, serialization | Path stack and parent links; mixing arbitrary paths with root-leaf, identity | New query on skewed/disconnected-by-contract cases; verify against small brute. |
| Tries and string search: prefix lookup, insert/search, wildcard extension, rolling hash, KMP prefix function, collision checks | Prefix states/trie edge and fallback; missing end marker and assuming hashes collision-free | Find pattern occurrences including overlaps; validate against naive on random strings. |
| Recursion and backtracking: subsets, permutations, combinations, duplicate pruning, constraint grids, N-queens concept | Choice tree and undo, pruning conditions; shared mutable results, skipping valid branches | Generate all valid unique results for bounded input; verify against exhaustive reference. |
| Greedy algorithms: activity selection, non-overlap, resource matching, fractional knapsack, interval cover, exchange argument | Chosen frontier and comparison; applying local choice to 0/1 knapsack | Pick greedy only with justified condition; construct failure case and correct alternate pattern. |
| Graph representation and traversal: adjacency list/matrix, directed/undirected, connected components, BFS/DFS, marking policy | Frontier/visited state; leaking across components or revisiting nodes | Return reachability/components on disconnected and cyclic graphs, test isolated vertex. |
| Grid traversal: flood fill, island counts, shortest unweighted paths, multi-source BFS, boundary reachability, state dimensions | Spatial frontier with 4/8 neighbor policy; marking late and wrong bounds | New multi-source or obstacle grid, rectangular and unreachable paths. |
| Topological order and cycle detection: Kahn/DFS states, dependencies, prerequisite planning, directed vs undirected cycle | In-degree and ready queue; wrong cycle criteria and assuming order unique | Produce any valid order or report cycle, verify by edge relation rather than exact sequence. |
| Union-find and connectivity: parent/rank/size, compression, redundant edge, component queries, Kruskal | Parent forest and union states; comparing raw parent without find, duplicate union | Solve dynamic additions with repeated edges; cross-check tiny graph traversal. |
| Shortest paths: BFS unit weight, Dijkstra nonnegative, Bellman-Ford negative edges, negative cycle, DAG relaxation, Floyd-Warshall extension | Relaxation and finalized distances; invalid Dijkstra assumption, infinity overflow | Choose algorithm for cost model, return unreachable and negative cycle as contract requires. |
| Minimum spanning trees: Kruskal, Prim, cut property, disconnected forest, ties | Component cut/candidate edge; confusing spanning tree with shortest path | Construct valid min-weight forest for novel graph; compare brute tiny and edge ties. |
| Graph structure extension: bipartite coloring, SCC, bridges/articulation, Euler path basics, flow/matching only selected track | Color/lowlink/components/capacity and proof conditions; parent edge vs repeated edge | Check bipartite odd cycle or SCC decomposition; advanced exercises only after prerequisites. |
| DP foundations: overlapping subproblems, optimal substructure, recurrence, memoization/tabulation, state definition, base cases | Dependency table/tree, cache hits; memoizing insufficient state, wrong initialization | Derive recurrence before coding; compare exhaustive tiny and bottom-up with same states. |
| One-dimensional DP: climbing variants, house robber, max nonadjacent, LIS basic/optimized extension, partition costs | Dependency arrows and predecessor choices; confused index/value and choice eligibility | New sequence optimization, reconstruct chosen sequence when required and test negatives. |
| Knapsack and subset DP: 0/1, unbounded, bounded, subset sum, partition, count ways, coin change minimum vs ways | Direction of state update and feasibility; counting permutations vs combinations, reusing item | Solve unseen variant, justify loop ordering and validate tiny brute. |
| Grid and string DP: unique paths, obstacles, min path sum, LCS, longest common substring, edit distance, palindrome DP | Cells meaning and predecessor, match/mismatch; substring vs subsequence, wrong boundaries | New constrained sequence/grid task and actual reconstruction/edit cost. |
| Advanced DP: interval split/matrix-chain, tree DP, DAG DP, state masks, digit DP, space optimization selectively | State boundaries and dependency order; overwriting necessary previous states, exponential blowup | Derive state with explicit bound; test small enumeration; label extension not compulsory placement default. |
| Range data structures: Fenwick, segment tree, point/range updates, lazy propagation, sparse table extension | Tree coverage and update propagation; incompatible operator, wrong neutral element | Support specified queries/updates and verify random sequences against brute array. |
| Advanced sequence/graph patterns: meet-in-the-middle, binary lifting, offline queries, monotone predicates, advanced string matching where justified | State decomposition and memory/time trade-off; algorithm chosen by name not constraints | Select and justify one suitable method from constraints; compare baseline, publish only reviewed extension. |
| Mixed coding/OA transfer: parse multiple cases, choose pattern from constraints, combine prefix/hash or sort/greedy/graph/DP, stress testing, explain complexity | No solution-pattern label before attempt; after-grade compare approaches and first failing case | New original timed problem set with disjoint families, hidden boundaries/scale, independent grade and later retry. |

**Progression:** language basics + problem contracts → arrays/strings and complexity → search/sort/hashing/prefix → two-pointer/window → linked structures, stacks, heaps, recursion → trees/graphs → DP/greedy and mixed → advanced tracks. Cross-links allow valid alternate sequencing; backtracking and graph BFS prerequisites differ. Core placement path should prioritize solid foundational problem-solving and representative medium transfer; advanced models unlock for learner readiness and target role, not force all students through 2,000 lessons. For “complex problems” require at least one unfamiliar multi-concept scenario per major unit when available, and test pattern selection, constraints and reasoning rather than bigger numbers or hidden tricks.


### E8. SQL, DBMS, CS foundations, engineering and interview transfer

| Family and concrete submodels | Interactive model and common misconception | Independent transfer checkpoint |
|---|---|---|
| Relational modeling: entities, relationships, cardinality, keys, foreign keys, optionality, junction tables | Editable entity/row relationships; natural vs surrogate key, one-to-many direction | Model new domain with constraints, reject invalid orphan and duplicate row. |
| SQL selection: SELECT/projection, WHERE, boolean/filter, aliases, ORDER BY, LIMIT, DISTINCT, NULL/three-valued logic | Rows filtered in logical stages; NULL equality and unordered output | Query fresh fixture with duplicate/null rows and exact ordering only when required. |
| SQL aggregation: COUNT(*), COUNT(column), SUM/AVG/MIN/MAX, GROUP BY, HAVING, conditional aggregate | Rows grouped into partitions; WHERE vs HAVING, count after NULL | Produce new grouped report with empty group semantics stated and NULLs. |
| SQL joins: inner/left/right/full where dialect supports, self/cross, multi-table, semi/anti via EXISTS, duplicate multiplicity | Pair links and row-count animation; outer join filtered out in WHERE, fan-out | Query unknown schema fixture with unmatched and many-to-many rows, check cardinality. |
| SQL subqueries and sets: scalar/correlated subquery, IN/EXISTS, NOT IN NULL trap, UNION/ALL, INTERSECT/EXCEPT, CTE | Nested evaluation and set vs bag effects; implicit duplication or scalar cardinality | Produce equivalent query meeting null/duplicates contract; check semantic equivalence. |
| Window functions: partition/order/frame, ROW_NUMBER/RANK/DENSE_RANK, running totals, LAG/LEAD, rolling aggregates | Per-partition ordered frames; conflating group collapse, peer ties and frames | Compute ranked or running report with duplicate timestamps, explicit tiebreak and frame. |
| SQL write integrity: INSERT/UPDATE/DELETE, upsert dialect, defaults/check constraints, transactions, rollback | Transactional before/after rows; partial write, destructive broad predicate | Mutate isolated fixture, prove expected untouched rows and rollback path. |
| Normalization: anomalies, functional dependencies, candidate keys, 1NF/2NF/3NF/BCNF basics, decomposition | Table duplication and dependency graph; treating all dependencies as keys | Decompose sample schema and verify lossless/join reasoning, compare deliberate denorm. |
| Transactions and concurrency: ACID, isolation, dirty/nonrepeatable/phantom reads, lost update, optimistic locking, locks/deadlock | Two session timelines; assuming every transaction prevents lost updates | Reason about interleaving; test on actual isolated configured PostgreSQL where available. |
| Indexes and query planning: B-tree, composite index order, selectivity, EXPLAIN, sequential vs index scan, join cost | Search tree and plan rows; indexing every column or claiming forced speedup | Compare explain plans on seeded distribution and infer trade-offs; no invented timing. |
| Databases applied: migrations, constraints, backup/restore, replication basics, query pagination, access policy/RLS | Schema version path, request actor and data access; destructive migration or client-trusted access | Design backward-compatible change and validate role isolation; restore exercise in nonprod. |
| OS processes and threads: address space, scheduling, context switching, process vs thread, fork concept, synchronization | CPU timeline and memory sharing; thinking threads have separate whole process space | Select mechanism for scenario and trace round robin/FCFS/SJF with declared policy. |
| OS memory: stack/heap, virtual memory, pages, page faults, FIFO/LRU/optimal, fragmentation, allocation | Frame/page table animation; confusing page fault with segmentation fault | Simulate fresh reference string and count faults under specified replacement. |
| OS concurrency and deadlocks: critical section, mutex/semaphore, race, producer-consumer, deadlock conditions, wait graph, prevention | Interleaved reads/writes and lock graph; confusing atomic access and lock order | Identify failing interleaving, propose repair and check invariants. |
| OS files and I/O: file descriptors, buffering, filesystem paths, permissions, cache, interrupts, system calls | Resource lifecycle and request path; buffer vs persistent state, permissions mismatch | Explain output ordering or resource leak; use simulated scenario if runtime unsupported. |
| Computer organization: binary/hex, bit representation, CPU instructions concept, registers, cache locality, memory hierarchy, input/output | Register/memory model and locality access pattern; bit width/sign and cache assumptions | Convert and trace finite-width operations; analyze locality in row/column traversal. |
| Networking fundamentals: OSI/TCP-IP roles, addressing, subnet basics, switching/routing, DNS, ports, packet boundaries | Packet journey and layer-specific fields; IP vs MAC/port, subnet mistakes | Route new example and calculate subnet under supplied notation. |
| Transport, application and web: TCP/UDP, reliability/ordering, handshake concept, HTTP method/status/headers, DNS/TLS, browser request/cache | Request timeline and caching state; assuming TCP equals encryption, HTTP idempotency oversimplification | Choose transport and explain retry/cache behavior for fresh scenario. |
| Security fundamentals: authn/authz, session/token lifecycle, password hashing vs encryption, injection, least privilege, CSRF/XSS conceptual prevention | Trust boundaries and sanitized example; trusting client role or raw user input | Review safe miniature app and identify boundary violations; no live exploitation tasks. |
| Git/source control: commits/branches, merge/rebase concepts, conflict resolution, worktrees, PR, revert vs reset, history and diff | Commit DAG linked to working tree/index; destructive history changes | Resolve sample conflict locally and choose safe undo without destroying teammate changes. |
| Software engineering and testing: modularity, cohesion/coupling, interfaces, contracts, unit/integration/e2e/property, CI gates, code review | Dependency graph and failing test isolation; only testing happy path | Design test plan and refactor small module while preserving contract. |
| Practical web/backend: API request/response, status/errors, validation, pagination, auth, retry/idempotency, frontend state and accessibility | Client/server request and durable-state diagram; treating optimistic UI as saved | Build bounded API fixture with invalid/auth/retry behavior, accessible UI where appropriate. |
| System design fundamentals: requirements, workload estimates, latency vs throughput, caching, index, queues, rate limiting, consistency, observability, failure tradeoffs | Workload/request flow and queue/cache boundaries; scaling by adding unnecessary service | Explain bounded design under supplied constraints, tradeoffs and failure path using rubric. |
| Domain project transfer: build CLI or API/data model, validate edge cases, tests, README, performance/refactor, deployment concept | Project dependency/checkpoint timeline; claiming completion without actual execution | Deliver original small project with reproducible run, tests and review. |
| Technical interview: language/OOP/DSA/SQL/OS/CN questions, explain code, dry run, compare solutions, debugging walkthrough | Concept links and concise answer structure; reciting vs explaining invariant | Answer unfamiliar follow-up and test code; factual keys reviewed, free-form rubric formative unless validated. |
| HR and situational interview: introduction, teamwork/conflict, ownership, learning, failure, ambiguity, STAR, questions to interviewer | Experience story and evidence map; coached invented accomplishment or simulated hiring probability | Prepare genuine examples and reflect using explicit rubric; no personality stereotyping or unsupported pass/fail. |
| Company-specific integrated OA and interview simulation: section order, time budgets, question mix, coding judge, allowed resources, retry policies | Versioned format lens over canonical bank; fake exact questions, changing format during session | Independent mock with declared policy and fresh pools, per-section evidence and uncertainty, not a hiring guarantee. |

### E9. Curriculum completeness, module assembly and independent question supply

The concrete tables are **coverage requirements**, not a new quota. Source selection process:
1. Inventory all active registries, archived branch drafts, notebook proofs, DSA/SQL/compiler labs and candidate banks. Do not silently delete unique content; identify actual playable/approved/verified state separately. Record source path/blob/commit, semantic family, real outcomes, assumptions and versions.
2. Map each existing module to named family/submodel and primary objective(s) with reviewer evidence; distinguish meaningful new transfer from duplicates that only change constants/renaming. Different languages or assumptions are meaningful only if they introduce a real semantic/implementation objective. Keep original source history, reuse shared engine/labs, retire redundant entry routes/adapters after reference and tests.
3. Construct a coverage matrix by domain → concrete family → named submodel → prerequisite(s) → existing candidate(s) → actual released lesson/independent item availability. Review gaps in CORE first; don't create new skill keys just to fit every explanatory phrase. Empty coverage stays explicit. Tabulate canonical-model coverage, overlapping goals, submodel coverage, diagnostic/repair/retest/retention supply and learner-path availability—not bulk file count.
4. Each module targets one coherent demonstrable outcome (or tightly coupled operations where separating harms comprehension). At minimum declare prerequisite(s), model condition(s), misconception(s), source references, semantic visual with manipulation, examples, prediction, build/solve, contrast/break, novel formative transfer, retrieval note, independently reserved check mapping, repair/probe mapping and versioned release/review evidence. Across a family require **intro/basic → variations → choose model from unlabeled problem → mixed case → delayed independent transfer**. For simple outcomes this can be one or two modules with multiple encounters; for complex families several distinct modules are justified. No padding with nearly identical modules; no reducing substantive models to a single definition card.
5. The original 2,000 module reference target was an **initial capacity planning constraint**, not a completeness proof. Appendix G expands the planned quantitative allocation to 338 slots (2,158 overall planning envelope), subject to actual reuse, review and further coverage gaps. Existing audit numbers in Appendix C/D are draft inventory, not live release health. If meaningful missing objectives remain after dedupe, add them even if this changes the final count; if duplicates shrink count without reducing genuine coverage, do not recreate surplus. Change quota transparently with founder approval. Count bundled module vs actual lesson/objective consistently. Launch only proved subset if deadline misses broader content, visibly label unserved areas.
6. Initial 10,000+ question-bank target is likewise inventory, not automatic sufficiency; the quantitative expansion previously raised the planning envelope to 11,214; Appendix I2 supersedes this historical value with 15,000. Practice, independent assessment, diagnostic, repair, retest, spaced retention and mock purposes are role-bound. Reserve family-disjoint unseen independent/retest pools and prevent leakage across numerical variants with identical structure/solution, copied code patterns, near-identical passages, clue sets or same source. Independent checks have no hints, answer reveal, solution trace, guided scaffolding or live external LLM feedback. Post-submit formative analysis may explain errors but that family is then ineligible for new independent proof under policy. A separate authored family may be generated offline deterministically only if reviewed, versioned and complexity/ambiguity tested; no on-request answer generation. If no eligible fresh family exists, show insufficient evidence; do not recycle to fake mastery.
7. Minimum target for each **released assessable objective**: one reviewed worked example and at least two distinct formative attempts with contrast; eligible independent families for initial check and fresh retest, and future retention evidence (all disjoint where role exposure rules require), plus discriminating diagnostic probe like denominator/base confusion vs arithmetic error and targeted repair scenario. Multiple relevant outcomes may share a valid mixed item with explicit rubric attribution; never double count an item as two independent observations. Review supply against actual ability and family overlap, not a fabricated minimum paper count. For factual/exact keys independently verify solution (different derivation, constraint solver, reference program or other reviewer), case validity and distractors; for subjective tasks human-reviewed rubric/formative only unless authoritative scorer validated.
8. Coverage sequencing: parallel tracks for placement (selected language+DSA, quant, logical, verbal, SQL/CS according to target, revision/short independent checks); coding fundamentals focuses on programming+DSA while other areas remain optional. No fixed all-subject prerequisite chain. Every day is a bounded plan with learned prerequisites, scheduled practice, fresh assessment when eligible and due retrieval; missing prerequisites cause prerequisite micro-mission not infinite waiting. An optional first small diagnostic may shorten unknown pathways; never require all onboarding learners to sit a long test. 3-day learner target is triage with tradeoffs and known omissions, not “A–Z guaranteed mastery in three days.”
9. Formula sheets, mental model cards, interview lines and revision mind-map derive from actual reviewed outcomes and learner observed gaps. Render no answer key or hidden testcase. Group same method in study sheet, include valid conditions, unit, counterexample and link to lesson/independent practice. Formula retrieval can be separately assessed. Mark “method known”, “applied independently”, “retained”, or “needs refresh” from observed evidence only, not visited count or color. Prioritization of most useful models may use source supported scope, prerequisite centrality and learner goal; never invent employer frequency.

**Worked authoring specifications (examples are newly authored, not employer questions):**
- Percentages: teach “base controls meaning” using a 500-to-600 increase and 600-to-500 decrease. Manipulate baseline/relative difference and display proportions; predict reversal; build from cost or marks; break with wrong denominator; transfer to an unlabeled budget scenario. After exposure, independent check uses a different relationship and context requiring reasoning (e.g. recover original quantity from stated percentage decrease; a separate unseen percentage-point vs relative-growth item if that objective is assessed). Identify denominator error only if response + targeted probe support it, otherwise uncertain. Repair contrasting fixed-base vs changed-base, grade genuinely unseen retest independently, revisit later. No reveal of answers during test.
- Seating/logic: teach viewer vs seated-person orientation with clear rule. Use constraint board, let learner place and eliminate before any solve; break with facing reversed, replay constraint contradiction; independent item is a separately solved constraint puzzle, not same positions renamed. Two plausible complete solutions may still yield a unique queried answer; validator checks the question not merely full arrangement.
- Verbal: an original workplace mini-passage gives stated fact and qualifier. Highlight evidence during teaching; student distinguishes unsupported extrapolation; show contrast between “some” and “all”. New passage in independent check has no premarked evidence. Grade only warranted inference; diagnosis asks whether missed qualifier or misunderstood scope, not “low English intelligence.”
- Java loop to DSA: notebook flow and real execution compare j=i+1; j<n with incorrect j<n−1, using n=4 (last-index pairs omitted in broken example). Learner predicts, manipulates, edits, runs and sees trace; corrected logic used in formative pair generation. Later independent task of distinct family/implementation stresses boundary and invariants; hidden judge validates all results. Repair can reuse learned contrast but retest requires fresh disjoint family under policy. Later connect pair enumeration complexity to hashing when assumptions permit; do not claim learned two-sum from seeing a loop animation.
- SQL joins: show source rows with one customer, multiple orders and unmatched customer; animate candidate matches and actual output. Learner predicts row count; contrast WHERE filter after LEFT JOIN with condition in ON. Independent fresh relational schema includes duplicates/null; server runs graded query against bounded protected fixture; if no real authoritative SQL evaluator supports it, mark as formative only. Link to aggregation and normalization.

### E10. Student UI and model-driven motion — exact cross-domain layouts

Apply the pinned Java preview's **interaction quality and clarity**, not its specific code panel to every subject. Retain mature light-theme paper/ink system, coherent typography and spacing. Assign accessible topic-color accents (coding indigo/blue, quant amber, reasoning teal, verbal plum, SQL terracotta, revision slate as proposed design tokens; contrast check actual palette), no generic purple gradients, repeated hero cards, particles, noisy animations or faux worlds. Progress map is a focused skill/dependency view with clear topic names and concrete evidence states, not a giant mandatory neural web. Home Today shows next action, why, time and progress; Curriculum separates streams and prerequisites; Practice supports model/topic/difficulty filters; Revision groups due tasks and formula/mind-map; Placement exposes verified company lenses, mixed mocks and sectional readiness; Progress reveals strengths, weak spots, evidence age and coverage. Each screen keeps accessible search, navigation, resume, loading/empty/offline/error and restricted states; no data-tracking UI for its own sake.

| Studio | Desktop composition and mobile fallback | Semantic visual motion (never decoration) |
|---|---|---|
| Coding/labs | Problem+beat panel; editor, code/flow state, values/memory, output in resizable panes; mobile task/trace/editor/output segmented, same execution snapshot | Line focus, branch edge traversal, variable update, indexed pointer motion, stack frame and output reveal synchronized by one timeline step; 1.5× default where appropriate, pause/back/step/seek/replay and reduced-motion discrete states. |
| Quant | Given values and model/formula derivation, manipulation surface, worked steps and answer pane; mobile stacked with sticky controls | Bars rescale with base, rate timeline updates in units, tank/mixture levels conserve quantities, chart numerator/denominator link; state changes and step labels always readable. |
| Reasoning | Clues on left, editable grid/graph/drawing and candidate list, reason/constraint trace; mobile board with zoom and keyboard/list equivalent | Candidate slot elimination, constraint links, orientation arrows, rotate/fold discrete states; never reveal unattempted independent answer through animation. |
| Verbal | Readable passage/sentence, question, semantic evidence panel and explanation; on mobile preserve passage scroll position and question focus | Clause/antecedent and claim highlighting, movable ordered sentence cards with keyboard alternate, accessible evidence markers; no distracting animated text or motion on every key. |
| SQL/CS | Query/code or system prompt, input table/process model, trace/output, explanation; mobile segmented no state loss | Rows join/filter and groups aggregate, pages/requests/locks lifeline with actual or explicitly simulated state, not mislabeled server trace. |
| Repair/retest/revision | Wrong-answer evidence, concise explanation, one contrast, repair exercise, separate fresh assessment; progress map updates after authoritative result | Show exactly changed concept/state, not celebratory fake progress; move focus to appropriate control after stage change; independent test visually distinct, no teacher overlay revealing answer. |

Motion primitives are shared but meaningful and model-configured. Each has initial/final state, deterministic discrete steps, reverse/seek semantics, reduced-motion equivalent, screen-reader text/keyboard, cancellation and cleanup. GSAP coordinates transitions only; it does not own authoritative values, answer keys, mastery or business rules. Cresnel is contextual, dismissible and advisory, never a grader/planner, never reveals answers on independent assessments. Use no infinite attention-seeking animation on reading/testing. Preserve UI state when changing view/speed/route as specified; exact simulation resume includes real inputs, program/version and step; when stale version cannot replay, explain and safely resume from supported checkpoint without presenting fabricated state. Do not show simulated teaching traces as real arbitrary code execution or judge output.


## Appendix F — Efficient implementation, state tracing, and hard acceptance contract (2026-12-30 IST)

**Normative refinement for Codex and all contributors.** Do not start another application, write thousands of independent React/TSX lesson files, create a parallel question bank, make an unbounded LLM request for each event, or invent new database tables because a name in this PRD looks convenient. Inspect the actual current owners, release registries, DTOs, DB migrations, renderer/player, judge and compiler interfaces; adapt in place and preserve behavior. Respect AGENTS.md: no LLM in canonical bank authoring, tagging, answer keys, company attribution or promotion; creator-generated candidate drafts remain quarantined until the established approval process. Any new deterministic candidate generator must meet source/provenance and review policy, not auto-approve.

### F1. Vertical architecture and contracts

One versioned content registry and release resolver; one shared renderer/scene adapter; one lesson state machine; one canonical question encounter/session and grading boundary; one evidence writer and mastery/diagnostic/SRS pipeline; one planner; one user progress projection and one reward writer under Gamification Law. The browser runtime is untrusted execution, no client claim becomes authoritative. Respective domain graders/adapters may exist behind these interfaces, not parallel owners. Implement as a modular monolith with existing isolated execution services; do not extract microservices unless measured need and explicit design decision. Reconcile equivalent modules already in branches, not wholesale replacements.

| Layer | Required responsibility / data boundary | Efficiency rule |
|---|---|---|
| Content build/release | Resolve normalized lessons, model/family mapping, variants, prerequisites, primitive recipes, approved immutable versioned references and private assessment eligibility indexes. Schema validation, graph cycles, dedup and provenance checked at release build/review time. | Compute hashes and graph indexes once per release build, not every request; atomic manifest switch or existing safe resolver; never serve unapproved drafts or partial manifests. |
| Learner read model | Student-facing released lesson, current beat/scene, public item DTO, plan summary, progress/evidence category and reason labels. | Page only required data; CDN immutable public content by content version/hash, never cache private answer material or personalized response under shared key. Route/bundle split content and runtime. |
| Scene and frontend | Typed scene recipe with primitive, initial state, action/step semantics, timeline events, visible explanation, accessible equivalent. Shared reducer and selectors; renderer is pure presentation. | Load active primitive and current lesson/beat, prefetch bounded likely next when idle/network permits; no eager import of full bank, no repeated source parsing in frame loop. |
| Assessment | Authenticated server-owned encounter, purpose, release/item version, server timing policy, exposure/assistance and answer/submit idempotency. Domain evaluation with protected answer and tests. | Select eligible family from indexed bounded candidate pool; no per-request scanning of all questions, no exposed solutions, no evaluating arbitrary input on API thread. |
| Evidence | Exactly-once semantic result write per authoritative completed encounter; server verifies eligibility, purpose, duplicate and exposure, transactions or durable outbox under existing architecture. | Atomic evidence plus state/version/projection; retry safe, avoid per-keystroke writes, batch nonauthoritative analytics. |
| Diagnosis | Reviewed competing hypotheses, evidence signals, probe applicability, uncertainty, repair eligibility, independent retest availability. | Pre-index per objective/model and evaluate affected candidates only; no LLM guessing, no diagnosis for one ambiguous wrong answer. |
| Planner/SRS | Active goal and time budget, prerequisites, mastery confidence/evidence freshness, due cards, diagnostics, target coverage, current action. | Retrieve only learner's active scoped candidates/due items, incrementally update affected graph neighborhood, deterministic tie-break; reuse canonical SRS and planning owner. |
| Dashboard/progress | Durable projections of attempts, learning stage, independent mastery, retention, due state, coverage and readiness, not UI-created score. | Fetch summary + lazy drill-down concurrently where sensible; no N+1 per skill/module; bounded paginated query, versioned response and patch deltas. |
| Founder analytics | Aggregate cohorts, activation/learning funnel, actual availability/quality, diagnostics, latency/error, conversion and cost; role-scoped. | Materialize/aggregate by warranted time window; paginated limited drilldown; never query full raw student history on dashboard load or expose student inputs unnecessarily. |
| Runtime & judge | Selected tongue runtime manifest and package integrity, cancellation/status, isolated execution results, separate official grading; syntax/AST diagnostics with provenance. | Cache versioned packages; warm active selected language only, then bounded prefetch with consent/network; no download of all runtimes; pool/limits, abort stale results, tests against real backend. |

### F2. Efficient content/scene implementation contract

- Keep content declarative: data, model applicability, steps, primitive parameters and expected formative constraints; use typed discriminated unions or existing schema, no arbitrary executable JS/HTML from content. Safe markdown/rendering and sanitized inputs; no evaluating strings as code through host UI. Actual user code is passed only to isolated runner. Preserve existing CDN loader formats through one validated compatible adapter and test both original visual models and code previews. If compatibility requires migration, prove roundtrip on old fixtures; no wholesale data churn.
- A renderer registry maps supported primitives to existing canonical component(s). Extend one primitive with reusable parameters rather than new copy for each lesson; add genuinely new primitive only after proving need across models or unique interaction not expressible; document fallback. Domain operations remain pure functions (quant rational arithmetic with unit policy, logic solver, language trace, SQL row operations, DSA model); renderer does not compute grades. Use explicit exact/tolerance rules, don't compare formatted floating text.
- Canonical scene state is semantic input + current discrete trace index + model state. Store deterministic seed/input/program hash, artifact/engine/content versions, action and checkpoint; for longer traces store bounded snapshots + deltas, seek from nearest checkpoint, cap trace size/time and paginate/stream if supported. Avoid full matrix copies per frame; use compact IDs, structural sharing, bounded buffer and worker computation for expensive trace generation. State transitions deterministic and testable without DOM; animation maps state transition. GSAP cleanup on unmount, route change, cancel, reduced-motion and speed change; no stale async output applied after new run. No hidden timers driving grades.
- For simulated algorithm lessons, clearly label model trace. For genuine arbitrary code, authoritative execution output from actual runtime; trace only if supported instrumentation matches language/version, mapping source spans and documented boundaries. Compile error → actual diagnostic source location/type; syntax parser only when supported; runtime failure → captured stdout/stderr and exception metadata; wrong answer → actual visible test expected/result or safe redacted comparison; hidden test details stay private; timeout/cancel/resource-limit separate. Do not call a heuristic AST guess an actual runtime state. For unsupported AST or instrumented semantics, show honest error/output with source context, no invented frames. Preserve stdin, stdout, trailing spaces and newline contract and actual judge policy. Compiler status accessible; cancel/warm states distinguish downloading, initializing, executing, completed, failed.
- Keep near viewport DOM size bounded: list pagination/virtualization if actual size warrants, graph layout clustered to active unit/neighborhood and accessible list alternative; don't render 2,000 hidden cards or 10,000 animations mounted. Use optimized layout and compositor-friendly transforms for active motion; stop background animation/tab visibility. Profile before manual memoization, stable props and focused selectors; avoid merging all active state into one rerendering root context. No speculative library, second state store or animation framework unless measured/proven.
- Code quality: small cohesion-driven modules with typed public interfaces and no duplicate contracts, lint new code (do not expand baseline), use existing language tooling, dependency direction tests, explicit errors and cancellation, common validation once at boundary, avoid premature abstraction and giant switches in per-content source. No blanket rewriting modules with LLM-generated JSX; fix shared behavior first, run validator against full inventory, then repair individual content gaps. Keep unrelated branch changes untouched.

### F3. Deterministic linked learning intelligence without external AI APIs

**Inputs:** current active plan version, authenticated learner's goal, available minutes/timezone, selected language/track, prerequisite graph and approved release, latest canonical evidence per objective, exposure/family eligibility, diagnosis confidence/probe outcome, repair status and due retrieval records. No raw keystrokes or inferred personality needed. Inputs must be versioned and scoped; student preferences alone aren't proof. Output is bounded ordered eligible actions with signed/server-owned identifiers, visible human-readable reason and required minutes, plus honest unavailable/blocked alternatives.

**Decision order (illustrative canonical policy refinement; align existing scoring/rules in earlier sections, reuse owner, do not invent second planner):**
1. Resolve active goal, route/entitlement/availability and candidate scope from manifest; exclude unpublished/missing objectives, unsupported runtime or unavailable independent pool when action requires it. A missing dependency is a block reason, never a phantom completed step. If no time or release coverage, return lightweight review if eligible or a useful empty state.
2. Continue interrupted valid action when learner chooses resume; obey immutable active assessment policy and attempt deadline. Never migrate an active official encounter midstream to changed bank or rubric.
3. If durable attempt indicates likely misconception, retrieve candidates consistent with observed error, not simply all wrong-answer tags. Choose a reviewed probe separating plausible hypotheses with small burden; uncertain or equally plausible hypotheses get neutral contrast/general check rather than named diagnosis. Assisted probe does not prove mastery. If confirmed, choose the mapped repair with known prerequisite and availability; if probe/repair missing, show unresolved/offer supporting practice, log content gap.
4. After formative repair, choose eligible fresh independent family. No matching item, no retest state claim. On pass update independent evidence and close resolved misconception only under established closure rules; on fail route to bounded next probe/repair or supporting prerequisite, not infinite loop. Previous independent evidence may weaken/expire but history never erased.
5. Due retrieval and high-value prerequisite gaps compete with next eligible new learning based on current goal, schedule and evidence freshness. Spread streams with explicit allocation and urgency. Select only budget-fitting actions, respecting optional confidence checks; reprioritize after independent outcomes, goal changes, deadline or due review, not every mouse event.
6. Use canonical mastery/readiness algorithms with versioned, calibrated defaults, distinct from visit/streak. Deterministic stable tie-break (priority tuple, content key) after hard eligibility. Record reason code, input state version, candidate/release policy version and timestamp. With same inputs, stable ordering and reasons. No random LLM explanations; derive short reasons from structured data. External optional tutor failure or disabled credentials cannot block deterministic grading/planning/tracing when own service/content available.
7. Precompute graph topological order and reverse adjacency for content release. Validate cycles/unresolved prerequisite edges; complexity O(V+E) at build, not per click. Store per-goal/stream candidate sets and per-objective family/probe/repair index in existing content/release owner. Update affected state/graph dependents via bounded traversal; avoid recomputing all skills on unrelated action. A scoped learner snapshot plus bounded due/action candidate queries and cached read-only manifest should serve plan; avoid global scan and hashing entire repository. Cache private plan by owner+goal+release+learner state version+policy+day/timezone as needed; invalidate only appropriate key. Stale route response cannot overwrite new state. Never let cache become grade/evidence source. Document actual time/space and test larger fixture (2k lessons/10k+ questions) plus concurrency.
8. User can choose alternate eligible practice or defer an action; persist durable preference with reason and don't silently falsify mastery. Three days left means present realistic high-transfer priorities, time estimates and known omitted scope; don't promise mastery or placement success.

### F4. Every learner event has an explicit meaning, durable evidence and efficient read

**Use actual existing schema/ORM/migrations in PRD. The following is a logical contract, not an instruction to create duplicate tables.** Map every field to current canonical owner. If unavailable, submit an additive migration and integration/rollback evidence; do not fabricate table or migrate live DB in sprint. Keep content in versioned registry, not duplicate database question bank.

| Logical record | Minimum state and privacy boundary |
|---|---|
| Learner scope & plan | authenticated internal user reference, chosen tracks/languages/target/company lens, active plan version and dates, minute budget, timezone, reason/priority policy version. Owner-only access, update atomically. |
| Lesson session/checkpoint | learner, module/content/scene/engine version, session & beat/action, bounded resume inputs/checkpoint, server updated time, client sync revision with conflict handling; no secrets, arbitrary raw code history or unnecessary typed text by default. Draft code only in appropriate owner-scoped draft storage with retention/size policy. |
| Assessment encounter | learner, item and source release/version, family privately resolved, purpose, assessment policy/timing, assigned/started/submitted state, assistance/exposure, authoritative attempt status and idempotency token. Public DTO excludes private family/answer/test details. |
| Graded result/evidence | stable encounter/result identity, server grade with grader/rubric version, source/version, correctness/score/partial criteria as verified, allowed duration data, official vs formative vs invalid/assisted, attributable outcomes and evidence weight; immutable source evidence + projection revision. |
| Diagnostic hypothesis | affected outcome, observation IDs, reviewed hypothesis/ref, competing/unknown state, probe encounter, confidence/evidence type, next actionable repair status; no unsupported psychological inference. |
| Repair and retest | repair/module/version, formative completion, linked fresh independent encounter/result, resolution flag and evidence refs, closure rule version. Do not close without valid evidence. |
| Retention/review | objective/card, due schedule, last authoritative review/grade, interval policy/version and state; distinguish scheduling review from independently demonstrated retained mastery. |
| Skill/coverage projection | existing canonical objective key and named topics/model links, evidence count/type/last time, independent status/confidence/retention as canonical policy, aggregate domain coverage and freshness. Internal identifier not primary UI; preserve cross-device durable revision. |
| Reward ledger | only existing authorized writer under Gamification Law, one idempotent effect per eligible evidence and policy version, reconcile immutable ledger. No direct client XP/progress modifications. |
| Product telemetry | minimal pseudonymous actor/session correlation where justified, event name + schema version, route/action category, client/server timestamps as appropriate, app/release, outcome bucket, latency/error code. Separate observational analytics from authority. No answer text, protected tests, PII, access tokens or arbitrary user program in general logs. |

**Event semantics and funnels:** lesson_opened → beat_started/committed → formative_attempt_completed/assistance_used → module_learning_completed (meaning only studied) → independent_encounter_started/submitted/graded → independent_evidence_committed → misconception_probe/resolved/repair_completed → fresh_retest_graded → review_due/completed → progress_projection_updated/plan_recommended. Use established event names/contracts if already implemented; map equivalents instead of introducing competing streams. Separate lifecycle, grade and telemetry events; server owns official time, actor, score, version and encounter ownership. Client motion ticks, repeated scrolls, raw keystrokes and every frame are **not mastery events** and should not hit DB. Sample coarse UX metrics; batch telemetry bounded with backoff, dedupe and privacy filters; on unreliable network queue only permitted nonauthoritative state with stable sequence and explicit sync badge. Score/reward remains pending until server verifies. Do not allow client local timestamp to backdate official timed assessment or fake streak. Offline independent assessment only if established secure policy explicitly supports it; otherwise formative and no credit until actual valid grading. Cross-device conflicts use server-owned authoritative outcomes and monotonic checkpoint revision, never last-writer-wins for grades.

**Database correctness / latency:** enforce authorization/RLS and authenticated backend actor for every write/read, student cannot read another learner or protected keys/hidden tests. Unique idempotency on canonical encounter result and evidence semantic key; atomic transaction for authoritative writes and durable projection/outbox contract, not duplicate update from UI. Add only necessary indexes proven by current queries and existing constraints: illustrative keys in logical terms learner+updated-time/revision for resume, learner+due-time/status for active reviews, learner+objective for mastery, learner+submitted-time+stable tie for history, encounter identity/idempotency and approved-item version lookup. Verify against actual schema/types and existing indexes. Cursor paginate with stable tie-break and scoped filter; no unbounded offset full table when scale warrants. EXPLAIN (ANALYZE, BUFFERS) only in isolated representative DB with safe test data and version appropriate commands; confirm index/row counts, no N+1 and p95. Avoid per-frame DB calls and duplicate aggregate queries. Use aggregate/read model where it measurably improves hot routes. Avoid long locks, destructive migration, unbounded write amplification and secrets in traces. Ensure transaction retry doesn't double-grade, double-reward or advance planner twice; load test concurrency and duplicate/reorder events.

### F5. Student/founder tracking: evidence, not vanity metrics

Student view shows “learned/reviewed content” separately from “independently demonstrated”, “needs practice”, “retention due”, “not assessed”, “unavailable”. Overall readiness is coverage-aware weighted evidence for declared goal/company lens with version/rationale and uncertainty; denominator excludes neither unseen required objectives to artificially inflate readiness nor adds irrelevant electives. Expose required coverage count, assessed count, independently demonstrated count, evidence age, last calibration and unavailable required scope; no hiring prediction. Time studied derives from valid bounded active intervals (idle caps/overlap dedupe), not tabs open. Show actual next recommendation, why and time, not fake neural score. Topic drill-down names concrete model/submodels, key evidence categories and repair/review links. Recompute only when relevant authoritative state changes, update visible progress after confirmed response; smooth transition from prior saved state, never animate fake mastery.

Founder view (RBAC, least privilege, aggregate-first): registered/activated (first meaningful learning action), active learners by defined time window, start→formative→independent→repair→retest→retention funnels with distinct learners/encounters and time/censoring windows, lesson/model drop-off, median time-to-independent evidence, independent attempt/score distributions and unserved objective supply, repeated error hypotheses with minimum sample threshold, repair/retest effectiveness among learners with actual retest (show nonreturners separately), due-review fulfillment, goal/stream progress cohorts and unknown coverage, mock completion, runtime cold/warm latency/errors by language/version/device tier, content rendering and API errors, availability/health, entitlement/rate-limit outcomes and actual revenue via existing verified payment provider, cost per active learner/run where measured. Track consent, retention, opt-out and purpose separation. Never claim causality from simple observational cohort comparisons; show counts/denominators/periods and data freshness, hide low-sample segments and sensitive student details, access audit admin drilldown. No raw code, answers, email or secrets in general founder metrics. Don't expose founder analytics to student roles. Data deletion/retention follows existing policy with verified audit/ledger legal requirements and anonymization as appropriate; test access boundaries and user-data export/delete workflows under established policy.

### F6. Measurable performance requirements and acceptance

Targets below are **proposed engineering acceptance budgets**, not reported benchmarks or guarantees. Preserve stricter earlier proven targets where compatible; if hardware/version/network misses target, report measurement and bottleneck and stage rollout rather than hiding failures. Separate cold/warm, cache hit/miss, local render vs backend/judge, and device/network; never present package downloading as millisecond compiler. Secure runtime packages must remain versioned with hashes; Cloudflare distribution verified end-to-end before any local package deletion; no live deployment or deletion under doc work.

| Area | Proposed goal and evidence |
|---|---|
| Initial/interaction web UX | Use field p75 Core Web Vitals good thresholds: LCP ≤2.5s, INP ≤200ms, CLS ≤0.1 for real release; lab device/network profile + field telemetry, separately measure authenticated route. Accessibility WCAG 2.2 AA target plus reduced motion and optional disabling nonessential interaction animation. |
| Warm lesson/Today from validated local cache | Interaction/selection response within 50ms target for simple cached UI state, not promised network completion; immediately render last valid scoped data with visible freshness and refresh asynchronously. Measure on representative low-memory Android/desktop. |
| API | Hot scoped read p95 ≤300ms target under separately stated deployed test conditions; plan p95 ≤500ms target with existing snapshot and bounded pool; grade scheduling acknowledgement separate from judge duration; show p50/p95/p99, error rate and throughput. Reconcile earlier runtime capacity targets with measured staging environment before launch. |
| Frontend build | No full-bank import into initial login/dashboard bundle; record per-route compressed bytes and parse/execute time; no unexplained increase, lazy-load editor/labs/runtime, only supported dependency versions. Inspect build analyzer and test route transitions on constrained mobile. |
| Trace | Bounded event/step storage, animation responsive, no unbounded timers, seek/reset reproducible and reduced motion; test repeated 100 route/timeline transitions, large input cap and rapid run/cancel. Measure memory/CPU and frame long tasks, no retained worker leak. |
| Compiler | Report selected-runtime cold asset bytes/download/init, warm compile+execute p50/p95 across language and supported test corpus, first local result vs official submission latency, stdout/error/parity, cancellation/watchdog. Millisecond warm target only if measured for runtime/input; don't fake speed with hardcoded snippet results or substitute simulation. |
| DB and concurrency | Representative fixture with intended 2k lesson references/10k+ questions plus actual scalable learner rows; profile actual queries, prevent N+1, inspect plan. Load ramp and report throughput, p95/p99, failures, queue depth and resource usage; test 100+ duplicate/concurrent/reordered attempt writes on isolated DB and reconcile exactly one effect as policy. Campus-scale traffic claim requires actual staging load evidence. |
| Rate limits/Pro | Reuse canonical enforcement at trusted boundary for auth/plan/content/run/submit/hints/mocks/subscription etc. Existing rate policy defaults in PRD remain; verify user/endpoint/abuse scopes, IP fallback where policy allows, Retry-After, race/multiple devices, provider webhook signature/idempotency; fail closed for protected operation without fabricated payment/entitlement. Public cached assets separate from expensive runtime. Show remaining quota only when authorized reliable, no hidden charges or per-refresh double deduction. |

### F7. Required launch and batch gates — no “all done” from file counts

1. Before writing: read pinned notebook/PRD and current AGENTS, inspect current branch status/history + owners, applicable tests and migrations; pick a single bounded vertical slice, state candidate existing paths, source hashes, expected outcomes, known gaps. Don't overwrite another person's work or regenerate existing content. One owner for shared modules; parallel branches can work on disjoint areas based on agreed typed boundary, coordinator merges with actual conflict resolution and test gates. Keep BountyOps untouched. Main is not a sandbox; follow approved branch/merge policy.
2. **Content gate:** model/submodel coverage audit actual primary evidence; every candidate schema valid; source provenance/rights and original reviewed question/key; independently checked correctness, alternate valid solutions/exact/tolerance, ambiguity, hidden cases and difficulty. Approved source hash matches release. No LLM-made approval. Structural validation on all sources does not mean educational review. Report per-family and per-domain remaining gaps, not raw module count. Tests include actual model variations listed in E3–E8 and at least one mixed/complex transfer per major unit; no permission to generate superficial placeholders.
3. **Vertical learner gate:** real authenticated user completes reference behavior in coding, quant, logical constraints, verbal comprehension, SQL/CS where supported. For each demonstrate start/resume, manipulate/predict/build/break/transfer, genuine independent wrong result, uncertain diagnosis or discriminating probe, targeted repair, fresh independent retest, durable projection + next recommendation, due review + reload across two sessions. Include successful first check, no evidence pool, stale release, offline, cancel, no AI provider, access violation, retry/idempotency, rate limit, mobile keyboard/reduced motion, actual DB integration and content version. For unsupported feature mark blocked rather than silently substituting mock.
4. **Shared engine gate:** replay same inputs yields same discrete state, output matches actual runtime or labeled simulation, old previews and CDN formats still parse; boundary/trap cases (Java nested loop/scanner, arithmetic percent/base, reasoning uniqueness, verbal evidence, SQL multiplicity/null, DSA invariants), no private keys in network/dev assets, family leakage/replay prevented. Surface state transitions traceable from server event/result to mastery/revision/plan/analytics; no extra gamification writer. Test protected data access with different users, injected client scores and concurrent attempts on actual isolated DB.
5. **Engineering gate:** typecheck, lint new/changed code, tests/build, content/release validator, actual critical browser journeys, DB integration/security and compiler parity, performance and bundle baseline. Measure and compare; do not report production ready when CI or independent review is missing. Record exact command, environment, sample, result, commit and screenshot/trace where useful; preserve failures. Confirm no unrelated files deleted, no hardcoded credentials, no destructive DB change, no BountyOps changes, no unauthorized live mutation. Rollback via known releases/migrations/code path with retained content provenance; no force push/overwrite.
6. **Release dashboard:** each family/stream reports actual covered vs planned concrete submodels, reviewed lesson counts, independent/retest/retention supply and e2e support, not just IDs. States: UNINVENTORIED / SOURCE_FOUND / RECONCILED / LINKED / VERIFIED_CONTENT / APPROVED_RELEASE / E2E_VERIFIED / BLOCKED with reason and real evidence; adapt existing canonical lifecycle rather than adding another truth. Product scope remains full, initial launch scope is only verified releasable subset. No date overrides correctness. Gate launch on exact applicable earlier PRD requirements, explicit known unavailable features and real deploy authorization.

**Founder direction:** original 2,000 references are a starting inventory, not a fixed ceiling or proof of coverage. Appendix G makes the quantitative expansion explicit (2,158 proposed teaching slots overall after expanding quant). Model-level coverage above, effective independent evidence, durable tracking, accessible UI and measured runtime/code quality determine adequacy. This appendix does not create new objective IDs, approve content, deploy code, change live learner state or claim verified performance. All agents must use the actual named models and variants to guide reuse and repair, then report evidence of real functionality. Preserve the pinned original Java preview and one PRD as design authority.

# Appendix G — Quantitative aptitude depth, drive evidence and importance-ordered authoring plan (2026-12-30 IST)

**Binding expansion of E3 (the 33 family-level rows were a taxonomy, never three lessons or 33 complete teaching modules).** The concrete plan below contains **338 separately identifiable quantitative teaching outcomes across 24 topic groups: 126 Core, 193 Applied, 19 Extension**. Each row requires actual teaching, model applicability, an independently checked fresh problem and a repair path. The rows are human-facing named content, not new canonical skill IDs. Prefer one coherent micro-module per independent objective, combine only when the reviewer proves both outcomes have distinct meaningful interactions/evidence, and split if needed. Never count a navigation heading, flashcard, formula line or renamed exercise as a module.

**Capacity decision:** preserve the historical 2,000 source-reference inventory and its 180 quant reference allocation as a baseline, not proof of completeness. Plan **338 quantitative teaching slots**, an expansion of 158 over 180; keep the other 1,820 subject allocations intact for an expanded planning envelope of **2,158 lesson slots** (subject to dedup and actual inventory coverage, not 158 blindly generated new files). Reuse existing Kinetic, aptitude drafts, questions, labs and reviewed engines first. Do not reduce other subject coverage to artificially remain within 2,000. The existing 1,186 quantitative item allocation (800 formative, 386 independent) is insufficient as a reliable target for 338 outcomes with disjoint checks/retests/retention: revised planning target **2,400 unique quantitative items (1,200 formative + 1,200 private independent)**, expanding the platform planned bank from 10,000 to **11,214** before further gap-driven additions. Retain other domain allocations. These totals are proposed capacity targets from founder demand, never existing supply; one genuinely distinct mixed item can cover more than one outcome only with reviewed attribution, never count it twice as independent evidence. Count independently eligible families rather than superficial parameter variations. Prioritize initial release by verified CORE coverage and practical transfer, not by hitting a number.

## G1. Evidence review: actual scope and candidate experiences

Research review date: 2026-12-30 IST. Public candidate narratives describe reported experiences, not independently authenticated question papers; some articles were updated after their test dates, and repetitive/cross-posted narratives are not independent observations. Company role, campus, batch, hiring stage, vendor and format matter. No leaked/private assessment questions, no copies of sample question stems/answers or provider UI. Scope below is paraphrased, and all new tasks must be original or licensed, independently reviewed and hash-bound before publication. No claim of statistically established company frequencies. General product priorities come from cross-source convergence + prerequisite leverage + realistic transfer burden, not guessed percentages. Maintain this evidence register under existing content provenance rather than invent another DB bank.

| Source class | Checked public evidence | Implication / limitation |
|---|---|---|
| Official employer hiring page | [TCS 2026 All India NQT hiring](https://www.tcs.com/careers/india/tcs-all-india-nqt-hiring) | Confirms actual hiring cohort and assessment context. Distinguish hiring drive from standalone score product; do not infer precise topic distribution or use stale exam settings. |
| Official assessment scope | [TCS iON NQT Cognitive](https://www.tcsion.com/hub/national-qualifier-test/cognitive-ability/) | Broad numerical scope: numbers, arithmetic, elementary statistics, data interpretation. No model-level frequency information. |
| Official assessment provider and public samples | [AMCAT quantitative module](https://www.myamcat.com/aspiration/featured_module/Featured_Module_Quantitative_Ability.php), [tech syllabus discussion](https://www.myamcat.com/blog/cracking-the-amcat-revisiting-quantitative-ability-module-for-tech-students/), [public sample](https://www.myamcat.com/samplePapers/Quant.pdf), [technical sample](https://www.myamcat.com/samplePapers/SP_Quantitative%20Ability_Tech.pdf) | Basic numerical operations, factors, algebra and applied/engineering maths; powers/logs, counting/probability, quantitative word problems and compound rate/geometry interpretation. Public sample demonstrates types, not actual employer frequency. Never reproduce protected stems. |
| Official provider | [Mercer Mettl quantitative assessment](https://mettl.com/test/quantitative-aptitude-assessment/), [cognitive skills scope](https://support.mettl.com/portal/en/kb/articles/know-how-of-cognitive-skills) | Basic arithmetic, speed/accuracy, averaging, percentages, data and deeper counting/sets/probability; useful for scope and transfer, not a particular employer's confirmed format. |
| Official provider | [SHL numerical ability fact sheet](https://service.shl.com/docs/Verify_Numerical_Ability_Fact_Sheet.pdf) | Practical numerical interpretation and quantitative data, fractions, percentages, proportions and basic probability; certain advanced math is outside this specific product. Use targeted lenses, not a universal exam. |
| College training context | [Pavai TCS readiness training, Aug 2026](https://pas.paavai.edu.in/tcs-placement-readiness-training-programme/), [BBSBEC placement notice board](https://bbsbec.edu.in/training-placement/tp-notice-board/), [Saraswati engineering college TCS drive prep PDF](https://engineering.saraswatikharghar.edu.in/wp-content/uploads/2023/05/Aptitude_Test_TCS_Drives.pdf), [AGPIT TPO company preparation](https://www.agpit.edu.in/TPO/download/13.5%20Company%20Specific%20Preparation.pdf) | Repeated fundamentals and applied models, including work, ratios, number system, mensuration, series and probability. Training recommendations are not exam logs; historical notices are not current exam policies. |
| Candidate narrative, specific TCS campus drive | [On-campus experience (updated July 2025)](https://www.geeksforgeeks.org/interview-experiences/tcs-interview-experience-on-campus-2/), [Ninja priority 2025 experience, Nov 2024 assessment](https://www.geeksforgeeks.org/interview-experiences/tcs-nqt-complete-interview-experience-2025-batch-ninja-3-3lpa-full-time/) | One report describes simplification, percentage/interest/statistics/number-factor/mensuration models; another reports work and profit-loss. Separate breadth from any claimed question count. |
| Candidate narrative, TCS | [NQT 2025 experience](https://www.geeksforgeeks.org/interview-experiences/tcs-interview-experience-tcs-nqt-2025/), [Digital profile experience](https://www.geeksforgeeks.org/interview-experiences/tcs-interview-experience-for-digital-profile-1/), [2026 NQT user discussion](https://www.reddit.com/r/PlacementsPrep/comments/1sy1u3g), [2026 campus user report](https://www.reddit.com/r/PlacementsPrep/comments/1v79f34/need_help_regarding_tcs_nqt_selection/) | Foundational/advanced sections and variable reported challenge; time management, difficult calculations and choosing when to move on. Self-reported difficulty/selection is not a verified score or cutoff. |
| Candidate narrative, Wipro Elite/Project Engineer | [On-campus report (updated 2025)](https://www.geeksforgeeks.org/interview-experiences/wipro-elite-interview-experience-on-campus/), [similar Elite report](https://www.geeksforgeeks.org/interview-experiences/wipro-elite-interview-experience/) | Ratio, percent, factors, speed and profit/loss matter for this reported format. Similar descriptions may be recycled: treat as a single corroboration cluster, not two independent votes. |
| Candidate narrative, Cognizant | [GenC Next 2025–26, Nov 2025 drive](https://www.geeksforgeeks.org/interview-experiences/cognizant-genc-next-hiring-experience-2025-26-batch-on-campus/), [GenC Pro report](https://www.geeksforgeeks.org/interview-experiences/cognizant-interview-experience-for-gen-c-pro-cybersecurity-1/) | Arithmetic rate, percentage and pricing in reported GenC Next; reported logic/gamified tasks in addition. A role-specific snapshot, not all Cognizant hiring. |
| Candidate narrative, Infosys | [System Engineer 2026 batch, Oct 2025 drive](https://www.geeksforgeeks.org/interview-experiences/infosys-interview-experience-for-system-engineer-10/), [historical on-campus mathematics report](https://www.geeksforgeeks.org/interview-experiences/infosys-interview-experience-on-campus/), [Specialist Programmer OA report](https://www.geeksforgeeks.org/interview-experiences/infosys-interview-experience-for-specialist-programmer-6/) | Role variation: arithmetic/logic in System Engineer report; older mathematical topics include counting, probability, motion; specialist route emphasizes coding. Do not impose historical numerical blueprint on specialist coding. |
| Candidate narrative, Capgemini and Accenture | [Capgemini Exceller 2025 on-campus](https://www.geeksforgeeks.org/interview-experiences/capgemini-interview-experience-2025-on-campus/), [Capgemini engineer report](https://www.geeksforgeeks.org/interview-experiences/capegemini-interview-experience-software-engineer/), [Accenture AASE 2026 batch](https://www.geeksforgeeks.org/interview-experiences/accenture-interview-experience-for-aase-advanced-associate-software-engineer-2026-batch-on-campus/) | Reported mixed technical/language/cognitive or game-based formats. Train quantitative reasoning where useful; do not claim classic arithmetic-only format. Original adaptive cognitive drills, not reproductions of games or provider UI. |
| Candidate narrative, LTIMindtree | [Pool campus Feb 2025 report](https://www.naukri.com/code360/interview-experiences/ltimindtree/interview-experience-by-om-dhyawarneniwar-on-campus-feb-2025), [GET 2025 batch assessment](https://www.geeksforgeeks.org/interview-experiences/lti-mindtree-on-campus-interview-experience-2025-batch/) | Basic quantitative / interest and technical mix in these reports. Verify current format independently. |
| Candidate narrative, Deloitte | [FAS campus report](https://www.geeksforgeeks.org/interview-experiences/interview-experience-with-deloitte-ttl-us-india-fas-hyderabad-set-1-on-campus/), [ADMM analyst report](https://www.geeksforgeeks.org/interview-experiences/deloitte-india-interview-experience-admm-analyst-full-time/) | Numerical fundamentals, factors, work/motion and multi-section aptitude in reported roles; FAS report date is uncertain despite an update, no current blueprint. |
| User pain-point evidence | [March 2026 student discussion on placement aptitude](https://www.reddit.com/r/PlacementsPrep/comments/1s1c96o), [2026 NQT discussion](https://www.reddit.com/r/PlacementsPrep/comments/1sy1u3g) | Anecdotes of long questions, difficulty translating wording, time pressure, basic resources not matching transfer challenge, and guessing; build realistic varied wording, model selection, accuracy-first timing, skip/revisit and mixed transfer. Not a representative survey. |

### G2. Priority and company mapping policy

**C (Core/P0):** teach first when missing prerequisite; foundational calculation or broad high-transfer operations supported by public scope and/or repeated drive themes. **A (Applied/P1):** significant variants, deeper arithmetic, geometry/statistics, combined and applied models, supported by scope or educational value; use once prerequisites are met or target lens warrants. **E (Extension/P2):** less universal specialist or advanced material; preserve as optional for specific objectives, explicitly not a low-frequency claim. Core can be diagnostic-skipped after real evidence; optional extension can become priority for an appropriate role. Priority is a pedagogical recommendation, not a measured probability of a topic appearing.

For each topic family maintain flags (1) official numerical scope evidence, (2) reported direct model occurrence or broader drive domain, (3) prerequisite/transfer rationale, and (4) date/role/confidence. Direct model evidence applies only where a source names it; do not inherit frequency across all submodels. When actual campus outcomes are collected with consent, deduplicate by drive cohort/source, label unknown configuration, and distinguish reported exposure from actual attempted items/answers. Recompute priority with reviewed data using transparent rules; missing data never equals zero demand. Company lenses share one model bank and use only reviewed references. Use first-party anonymous post-mock feedback on ambiguity, unexpected difficulty, transfer and pacing to improve curriculum; not solicitation of live/protected exam questions. Review source quality/recency periodically. No external scraping/personalized API required for learner runtime.

| Topic group | Evidence and priority rationale (not rankings) |
|---|---|
| Numerical fluency, integers/HCF/LCM, ratios, percentages | TCS official broad number/arithmetic scope, AMCAT math, Mettl scope, TCS/Wipro narrative themes and Pavai training. Most important prerequisite for multiple other domains; begin early. |
| Powers, roots, surds, logs | AMCAT technical and sample scope, college syllabus; fundamental exponents before specialized logs or radicals. Some parts optional by role. |
| Profit/loss, work, motion, rates | TCS/Wipro/Cognizant reported arithmetic models; applied word-problem scope of AMCAT; Deloitte reported fundamentals. Prioritize practical rate/denominator reasoning and mixed transfer. |
| Interest, averages/statistics, age, mixtures, partnership | Interest/statistics source signal from TCS reports and LTIMindtree account; broad arithmetic/word-problem scope supports age/mixture/share. Do not claim reports specifically confirm every age or partnership variant. |
| Pipes, trains, boats and other applications | AMCAT public rate/flow example category, speed/work portfolio from reports. Teach primitive rates first; applications after transfer. |
| Sequences, algebra, geometry and mensuration | AMCAT public sample/math and TCS report/multi-domain training signal. Fundamentals/core geometry first; specialized coordinate/trig/function models optional. |
| Counting and probability | Official AMCAT/Mettl scope, historical Infosys candidate report and college training reference; core counting foundation, applied combinatorics/probability afterward. |
| Data interpretation | Official TCS, SHL and Mettl scope; real workplace tables/charts and mixed caselets essential; advanced plot inference optional. |
| Mixed and timed model selection | User time-pressure and unfamiliar wording reports plus timed assessment scope. Begin only after basic accuracy is established and independent fresh supply exists; teach tactics without claiming employer cutoffs. |

**Company lenses:** TCS: number simplification/ratios/percentages, pricing, interest, work, basic statistics, data and geometry as recommended breadth; official source confirms broad scope not exact frequency. Wipro: core number/ratio/price/speed; add broader AMCAT scope if confirmed for that specific drive. Cognizant GenC: core arithmetic/percent/rate + reasoning/cognitive variants reported; verify current role. Infosys System Engineer: arithmetic and logical preparation, progress to counting/probability/motion where historical evidence supports general breadth; specialist coding lane differs. LTIMindtree GET: broad foundational quant and reported interest model; Deloitte Analyst/FAS: basic arithmetic, work, rate and data interpretation as general-role practice; Capgemini/Accenture: targeted cognitive and technical preparations where reported, classic quant only as recommended general practice unless current drive establishes it. Remaining company lenses (HCLTech, Tech Mahindra, IBM, CGI, Mphasis, Hexaware, Persistent, Virtusa, NTT DATA, DXC, Coforge, Genpact): shared quant preparation available; no topic-frequency or exact-format authority established by this focused review. Complete these with dated verified public employer/provider/college evidence and independent candidate corroboration before any “most asked for X” label. Distinguish actual drive format from recommended preparation and permit company configurations to change without new content copies.

## G3. Full model sequence and formula-by-formula coverage

Use the tables as a required coverage ledger: every model has priority, explicit formula/condition or exact solving mechanism and discriminating unseen check. Group order is not mandatory for every learner; use actual prerequisite gates and existing planner. Formulas are educational mathematical models; establish their assumptions, units and derivation, and state if a task has no closed form. Independent assessments disable the formula sheet while measuring recall/model selection unless the blueprint explicitly permits a reference sheet; accessibility accommodations do not count as answer assistance. Store full reviewed keys privately. For each model use at least one fresh unseen check, distinct retest and later retrieval family under existing policy; supply may be shared across objectives only if independently valid and purpose/family separation is preserved. No official claim until actual evidence and eligible family supply exist.

| Quantitative topic group | Core | Applied | Extension | Total |
|---|---:|---:|---:|---:|
| Numerical fluency, calculation and estimation | 17 | 1 | 0 | 18 |
| Integers, divisibility, factors and remainders | 9 | 14 | 2 | 25 |
| Powers, roots, surds and logarithms | 4 | 10 | 1 | 15 |
| Ratio, proportion and variation | 8 | 5 | 0 | 13 |
| Percentages and changing bases | 11 | 9 | 0 | 20 |
| Profit, loss, pricing, discount and money arithmetic | 7 | 9 | 0 | 16 |
| Interest, growth and installments | 4 | 6 | 1 | 11 |
| Averages, weighted means and statistics foundations | 8 | 7 | 3 | 18 |
| Age, number word problems and linear equations | 7 | 8 | 0 | 15 |
| Mixtures, alligation and replacement | 3 | 7 | 0 | 10 |
| Partnership, sharing and allocations | 2 | 4 | 0 | 6 |
| Time and work, efficiency, wages | 6 | 9 | 0 | 15 |
| Pipes, tanks and flow | 3 | 6 | 0 | 9 |
| Speed, time, distance and races | 8 | 7 | 0 | 15 |
| Trains, boats, escalators and motion applications | 3 | 6 | 0 | 9 |
| Sequences, progressions and numeric patterns | 3 | 6 | 2 | 11 |
| Algebra, inequalities, functions and sets | 2 | 11 | 1 | 14 |
| Plane geometry | 4 | 9 | 0 | 13 |
| Circle, perimeter, area and mensuration | 2 | 14 | 0 | 16 |
| Coordinate geometry and optional trig | 0 | 5 | 3 | 8 |
| Permutations, combinations and counting | 1 | 11 | 2 | 14 |
| Probability and applied uncertainty | 2 | 10 | 3 | 15 |
| Data interpretation and workplace numeracy | 8 | 11 | 1 | 20 |
| Quantitative exam transfer and strategic calculation | 4 | 8 | 0 | 12 |
| **Total** | **126** | **193** | **19** | **338** |

### G3.1 Numerical fluency, calculation and estimation — 18 models

| Priority | Named teaching model | Formula / solving condition | Independent check / discriminating trap |
|---|---|---|---|
| C | Place value and signed number comparison | Read digit × 10^position, use ordered number line | Compare decimals with different precision and negative values, not digit count. |
| C | Integer addition and subtraction | Decompose signed changes and regroup | Compute a net change across zero. |
| C | Integer multiplication and division | Distributivity | Divide with remainder and check dividend = divisor × quotient + remainder. |
| C | BODMAS and nested brackets | Evaluate grouped expressions, exponents, multiplicative then additive left-to-right | Contrast two expressions with same tokens but different grouping. |
| C | Fraction addition and subtraction | Common denominator, equivalent numerator | Combine unlike fractions without adding denominators. |
| C | Fraction multiplication and cancellation | Multiply numerators and denominators, cancel common nonzero factors | Work with nested products and verify result magnitude. |
| C | Fraction division and reciprocal | Divide by nonzero fraction = multiply reciprocal | Choose reciprocal of divisor, not dividend. |
| C | Mixed numbers and improper fractions | Whole × denominator + numerator | Translate between representations and compute remaining amount. |
| C | Decimal operations and unit scaling | Align place values, multiply/divide powers of ten | Find decimal arithmetic error and check decimal placement. |
| C | Fractions to decimals and recurring fractions | Long division and place-value equation for repeating block | Distinguish terminating and repeating, recover rational fraction. |
| C | Fraction-decimal-percentage equivalence | Fraction × 100% | Recognition and exact conversion of benchmark fractions without rounding. |
| C | Fast multiplication using distributivity | Near-base product (a+b)(a−b)=a²−b² | Choose decomposition only if easier, verify exact answer. |
| C | Mental addition/subtraction compensation | Add and subtract same offset | Correct compensation direction on price totals. |
| C | Mental squares and square roots | Square identity, integer bounding | Estimate root between consecutive squares, no unjustified shortcut. |
| C | Division estimation and approximation | Bound quotient by rounded values | Choose safe option when nearby values risk ambiguity. |
| C | Rounding, significant digits and error | Round at final step unless asked | Use nearest unit and quantify error, don't round intermediate values blindly. |
| C | Order of magnitude and dimensional check | Compare powers of ten and units | Reject implausible large result, derive bound. |
| A | Compound rational expressions | Simplify numerator/denominator respecting order/nonzero | Identify zero denominator and valid simplification. |

### G3.2 Integers, divisibility, factors and remainders — 25 models

| Priority | Named teaching model | Formula / solving condition | Independent check / discriminating trap |
|---|---|---|---|
| C | Odd/even and sign rules | Parity under addition and multiplication | Determine parity without computing large values. |
| C | Prime/composite and prime factorization | Factor into primes | Reject treating 1 as prime. |
| C | Divisibility by 2, 5, 10 | Inspect last digit | Infer permissible missing digits. |
| C | Divisibility by 3 and 9 | Digit sum modulo 3/9 | Find digit satisfying both stated conditions. |
| C | Divisibility by 4 and 8 | Check last two/three digits | Use correct positions not whole digit sum. |
| A | Divisibility by 6, 12, 15 | Combine coprime divisibility rules | Avoid testing only one factor. |
| A | Divisibility by 11 | Alternating digit sum divisible by 11 | Recover missing digit. |
| A | Divisibility with unknown digit or constraints | Combine residues and candidate enumeration | Report all valid digits if multiple. |
| C | HCF via prime exponents or Euclidean algorithm | Minimum shared exponent, gcd(a,b) | Choose largest equal grouping. |
| C | LCM via prime exponents | Maximum exponent, least common multiple | Synchronize cycles at first common time. |
| C | HCF-LCM relationship | gcd(a,b) × lcm(a,b) = absolute product for positive integers | Find missing value with consistency check. |
| A | HCF/LCM of fractions | For reduced positive rationals under integer-quotient divisibility: HCF=gcd(numerators)/lcm(denominators), LCM=lcm(numerators)/gcd(denominators) | Do not apply to unreduced terms or a different divisibility convention. |
| A | Number of divisors | If n=product p^e then product(e+1) | Count positive factors, distinguish odd/even factors. |
| A | Sum of divisors | Product of geometric sums for factorization | Exclude or include n according to stem. |
| A | Perfect squares and cubes from factors | All prime exponents multiples of 2 or 3 | Find smallest multiply/divide factor. |
| A | Trailing zero count in factorials | Sum floor(n/5^k) for base ten | Avoid counting only multiples of five. |
| A | Highest power of prime in factorial | Sum floor(n/p^k) | Compute valuation and compare requested factors. |
| C | Remainder after arithmetic | Reduce modulo m > 0 | Combine addition/multiplication with nonnegative remainder. |
| A | Unit digits of powers | Residue cycle mod 10 | Handle exponent multiple of period and zero exponent. |
| A | Last two digits and periodicity | Work modulo 100, verify cycle | Avoid using unit-digit cycle for two digits. |
| A | Remainder when divisor changes | Express n=dq+r | Recognize missing quotient information. |
| A | Same remainder / different remainder constraints | Use gcd of differences or shifted integers | Reject candidates violating remainder < divisor. |
| A | Consecutive numbers and divisibility | Express n,n+1,... | Show divisibility by product-factor pattern where justified. |
| E | Chinese remainder style small systems | Enumerate or combine congruences using compatible moduli | Check solution existence, not assumed coprime. |
| E | Number base conversions | Positional expansion and repeated division | Convert and check digit validity. |

### G3.3 Powers, roots, surds and logarithms — 15 models

| Priority | Named teaching model | Formula / solving condition | Independent check / discriminating trap |
|---|---|---|---|
| C | Exponent basics and repeated multiplication | For integer powers, a^m means repeated product | Distinguish a^2 from 2a. |
| C | Product and quotient of like bases | a^m × a^n = a^(m+n);  a^m/a^n = a^(m−n) for a≠0 | Reject applying to addition or different bases. |
| C | Power of a power and products | (a^m)^n=a^(mn), (ab)^n=a^n b^n where defined | Distinguish nested power and multiplication. |
| C | Zero and negative exponents | a^0=1 and a^−n=1/a^n for nonzero a | Handle sign, zero base restrictions. |
| A | Fractional exponents and radical conversion | a^(1/n)=nth root on valid real domain | Respect nonnegative base for even root. |
| A | Compare exponentials | For base >1 increasing, 0<base<1 decreasing | Compare without gigantic computation. |
| A | Scientific notation products and ratios | (a×10^m)(b×10^n)=(ab)×10^(m+n) | Normalize coefficient and exponent. |
| A | Square root and cube root simplification | Extract perfect square/cube factors from valid radicals | Distinguish √(a+b) from √a+√b. |
| A | Surd arithmetic and conjugate | Like radicals combine, (a+b√c)(a−b√c)=a²−b² | Simplify safely, handle denominator nonzero. |
| A | Rationalizing denominators | Multiply valid conjugate factor / itself | Recover equivalent expression without rounding. |
| A | Logarithm meaning and domain | log_b x=y iff b^y=x, x>0,b>0,b≠1 | Identify invalid argument/base. |
| A | Log product, quotient and power | log_b(xy)=log_b x+log_b y, log_b(x/y)=difference, log_b(x^k)=k log_b x valid individually | Reject log(x+y) splitting. |
| A | Log change of base | log_b x=log_c x/log_c b with valid bases | Choose easier equivalent expression. |
| A | Simple exponential and log equations | Match bases or apply valid log/inverse | Check original domain and candidate roots. |
| E | Exponential growth versus linear growth | a×r^t versus a+dt; Identify trend and model limits |  not all growth is exponential. |

### G3.4 Ratio, proportion and variation — 13 models

| Priority | Named teaching model | Formula / solving condition | Independent check / discriminating trap |
|---|---|---|---|
| C | Simplest ratio and common units | Divide both terms by shared factor | Convert different units before ratio. |
| C | Equivalent ratios and missing term | a/b=c/d with nonzero denominators | Find missing value with cross-product. |
| C | Part-to-part versus part-to-whole | a:b means a/(a+b) share of first of two | Choose correct denominator. |
| C | Divide a total in ratio | Share = total × part weight/sum weights | Reconcile whole and shares. |
| C | Three-part ratio with common term | Scale to same shared component | Merge two ratios without adding ratio terms. |
| C | Direct proportion | y=kx | Predict scaling while fixed factor held. |
| C | Inverse proportion | y=k/x for x nonzero | Distinguish inverse from direct. |
| C | Unitary method and unit rates | Total/unit count, then desired count×unit rate | Do not invert units. |
| A | Compound ratios | Multiply individual comparable ratios | State which quantities remain constant. |
| A | Joint variation | y=kxz or kx/z | Find missing output with dimensions and calibration. |
| A | Changing ratio after additions/removals | Translate original shares to k weights then update | Avoid ratio addition. |
| A | Ratio from differences or totals | k=known difference/(weight difference) or total/sum | Check feasible positivity. |
| A | Proportional distribution with constraints | Use weights plus upper/lower restrictions | Do not allocate fractional persons unless permitted. |

### G3.5 Percentages and changing bases — 20 models

| Priority | Named teaching model | Formula / solving condition | Independent check / discriminating trap |
|---|---|---|---|
| C | Percentage of quantity | Part=(p/100)base | Calculate amount and distinguish percent from absolute value. |
| C | What percent one quantity is of another | p=100 part/base with positive base | Use referenced comparison base, not larger value. |
| C | Recover original from percentage | Base=part/(p/100) for nonzero rate | Reject multiplying when inverse required. |
| C | Percentage increase and decrease | Change=100(new−old)/old for old>0 | Identify sign and original base. |
| C | Reverse a percent increase | Old=new/(1+r) | Avoid subtracting r% of final. |
| C | Reverse a percent decrease | Old=new/(1−r), r<1 | Avoid adding r% to final. |
| C | Successive percentage changes | Final=old product(1+signed rates) | Reject direct addition. |
| C | Equal increase and decrease | r then −r gives factor 1−r² | Explain loss: two different bases. |
| C | Percentage points versus relative change | Subtract percentage values for points, divide by original for relative | Contrast two reported proportions. |
| C | Fractions and percentage comparisons | Convert or cross-multiply positive denominators | Rank different bases fairly. |
| C | Percent equivalence x% of a=y% of b | a/b=y/x for nonzero proper quantities | Translate relation and apply to fresh comparison. |
| A | More-than/less-than reciprocal comparison | If A=(1+r)B then B/A=1/(1+r) | Derive reverse percent relative to A. |
| A | Fixed expenditure price/consumption | Quantity ratio = inverse price ratio when budget fixed | Use consumption change with correct base. |
| A | Population with constant or varying growth | P_t=P_0 product factors | Distinguish annual rate and multi-year total. |
| A | Salary and allowances/deductions | Apply each explicitly stated base | Avoid treating all allowances as same base. |
| A | Marks: aggregate, pass threshold, percentage gap | Marks = fraction × maximum | Use different subject weights and threshold. |
| A | Election vote share and margin | Valid votes × share, margin difference between candidates | Include invalid/nonvoters only with stated base. |
| A | Category shares after total changes | New share=new count/new total | Share may rise while count falls, or vice versa. |
| A | Product of changing factors | Area/revenue etc. = product of constituent factors | Compute exact total effect under simultaneous changes. |
| A | Multi-stage expenditure and balance | Remaining = initial product(1−r_i) for successive shares of remainder | Distinguish original-base spending from remainder-base. |

### G3.6 Profit, loss, pricing, discount and money arithmetic — 16 models

| Priority | Named teaching model | Formula / solving condition | Independent check / discriminating trap |
|---|---|---|---|
| C | Cost, sale price and profit/loss | Profit=SP−CP, loss=CP−SP | Identify true cost including stated expenses. |
| C | Profit/loss percentage on cost | 100(SP−CP)/CP | Never use SP unless margin asked. |
| C | Selling price from profit or loss | SP=CP(1+r) | Use signed r. |
| C | Cost price from target selling price | CP=SP/(1+r) | Recover cost, not subtract percent. |
| C | Marked price and single discount | SP=MP(1−d) | Differentiate marked and cost prices. |
| C | Marked price from discount and final price | MP=SP/(1−d) | Check discount below 100%. |
| C | Successive discounts | SP=MP(1−d1)(1−d2) | Calculate equivalent discount not sum. |
| A | Markup vs margin | Markup=profit/CP, margin=profit/SP | Translate target margin to required markup. |
| A | Discount and desired profit combined | MP=CP(1+r)/(1−d) | Recover label price under a profit target. |
| A | Tax/service charges after or before discount | Apply each explicitly specified taxable base | Distinguish tax on listed vs reduced price (abstract problem, not tax law). |
| A | Two sales with equal cost | Combined profit% = mean of equal-cost rates | Show when simple average valid. |
| A | Two sales with equal selling price | Total profit via recovered respective costs | Reject averaging percentages on unequal costs. |
| A | Mixed purchases/sale rates | Sum costs and revenue across batches | Compute weighted profit, account unsold stock only if specified. |
| A | False weight/quantity and unit price | Compare stated and delivered amount via actual unit cost in an abstract exam scenario | Solve discrepancy and identify denominator. |
| A | Break-even and contribution | Units= fixed cost/(price−variable cost) if positive | Round up for minimum integer units, detect impossible. |
| A | Multi-item package/deal comparison | Effective price/unit and eligibility conditions | Compare actual quantity rather than advertising percentage. |

### G3.7 Interest, growth and installments — 11 models

| Priority | Named teaching model | Formula / solving condition | Independent check / discriminating trap |
|---|---|---|---|
| C | Simple interest amount | SI=Prt with r per time period | Convert percent and years/months. |
| C | Recover principal/rate/time in SI | Rearrange SI=Prt | Check zero rate/time and given amount vs interest. |
| C | Compound interest annual | A=P(1+r)^n, CI=A−P | Separate interest from total. |
| C | Compound interest with fractional periodic rates | A=P(1+r/m)^(mt) when nominal r and m periods/year | State compounding assumptions, convert periods. |
| A | Find original principal from future amount | P=A/(1+r)^n | Discount using inverse growth. |
| A | Changing interest rates | A=P product(1+r_i) | Don't average rates as substitute. |
| A | Difference SI and CI for two periods | CI−SI=Pr² for equal r and two full periods | Derive, not apply blindly to other durations. |
| A | Depreciation or decaying balance | A=P(1−d)^n | Use decreasing base and valid rates. |
| A | Compare two offers on common horizon | Normalize compounding and terms | Compare amounts, not nominal rates alone. |
| A | Installments and cash-flow timeline | Sum discounted payments under stated equal periods | Avoid treating repayment as compound growth with no cash-out. |
| E | Effective annual rate and inverse horizon | Effective=(1+r/m)^m−1; Solve n=log(A/P)/log(1+r) with domain | Validate feasibility. |

### G3.8 Averages, weighted means and statistics foundations — 18 models

| Priority | Named teaching model | Formula / solving condition | Independent check / discriminating trap |
|---|---|---|---|
| C | Simple mean and total | Mean=sum/n | Infer total when count given. |
| C | Find missing value from average | Unknown=n mean−known sum | Check count includes unknown. |
| C | Combine groups | Mean=(n1m1+n2m2)/(n1+n2) | Reject averaging group means with unequal sizes. |
| C | Add an item and updated mean | New sum=old sum+x | Update denominator. |
| C | Remove an item and updated mean | New sum=old sum−x | Avoid retaining old count. |
| C | Replace an item | Change in mean=(new−old)/n | Find replaced value. |
| A | Weighted mean for scores/prices | Sum(w x)/sum w | Use actual weights not equal subjects. |
| A | Consecutive values average | Arithmetic progression midpoint | Check equal spacing before using. |
| A | Average of rates | Total quantity/total time or cost/quantity | Distinguish from average of rates. |
| A | Group mean constraints and ratios | Translate totals before comparing | Identify insufficient information. |
| C | Median in ordered data | Middle or average two central values | Sort first. |
| C | Mode and range | Most frequent, max−min | Handle multiple/no unique mode. |
| A | Median and mean under outlier change | Recompute from data | Choose measure appropriate to scenario. |
| A | Frequency distribution and mean | Sum(f×x)/sum f | Handle grouped midpoint as approximation only. |
| A | Weighted group statistics and missing frequency | Solve sum and count equations | Use nonnegative integer feasibility. |
| E | Quartiles, IQR and boxplots | Declare quartile convention, IQR=Q3−Q1 | Interpret dispersion without assuming exact individual values. |
| E | Variance and standard deviation | Population average squared deviation, sample n−1 where intended | Use correct denominator and units. |
| E | Linear transform of mean and spread | Mean(aX+b)=a mean+b, SD scales abs(a) | Show shifting vs scaling. |

### G3.9 Age, number word problems and linear equations — 15 models

| Priority | Named teaching model | Formula / solving condition | Independent check / discriminating trap |
|---|---|---|---|
| C | Present and future ages | Age at t years from now = current+t | Both people age equally. |
| C | Past age and differences | Difference constant through time | Avoid applying current ratio to past. |
| C | Present ages in ratio | q_i=k×weight | Use totals/differences to find k. |
| C | Age ratio at a past or future date | Write equations with same time offset | Check no negative ages. |
| A | Two time conditions on two ages | Solve simultaneous linear system | Check every stated condition. |
| A | Family combined age and new member | Sum ages with explicit membership counts | Distinguish time passage from membership change. |
| A | Age after/before repeated interval | Timeline translation, solve offset | Avoid reversing "years ago" condition. |
| A | Age feasibility/underdetermination | Check ages nonnegative and equations independent | Give range/insufficient info rather than guessed age. |
| C | Consecutive number word problems | Represent n,n+1,... or even/odd step 2 | Verify integer and parity. |
| C | Convert word relationships to equation | Define unknown with unit, equation from condition | Check answer refers to requested quantity. |
| C | Linear equation one variable | Equivalent operations both sides | Avoid dropping sign when transposing. |
| A | Two unknowns via substitution/elimination | Reconcile independent equations | Detect impossible or multiple solutions. |
| A | Digits and reversed number | Two-digit number=10a+b with valid digits | Solve sum/difference constraints and no leading zero. |
| A | Coin and denomination totals | Count and value equations | Enforce nonnegative integer counts. |
| A | Ticket/pricing/count mixed word problems | Revenue=sum price×count | Separate quantity and currency units. |

### G3.10 Mixtures, alligation and replacement — 10 models

| Priority | Named teaching model | Formula / solving condition | Independent check / discriminating trap |
|---|---|---|---|
| C | Weighted blend with two quantities | Concentration=(q1c1+q2c2)/(q1+q2) | Conserve amount of solute/ingredient. |
| C | Target concentration/alligation ratio | q1:q2=(c2−target):(target−c1) for c1≤target≤c2 | Check feasibility and ordering. |
| C | Dilution by pure solvent | Solute unchanged, total increases | Find required addition. |
| A | Concentration by adding pure material | Increase numerator and total together | Use mass balance not simple percentage change. |
| A | Replace a portion once | Remaining original=q(1−removed/total) after perfect mixing | Use constant total only when justified. |
| A | Repeated equal replacement | Original fraction left=(1−d/V)^n | Account changed concentration each step. |
| A | Repeated unequal replacement | Multiply remaining factors for each step | Handle volume changes explicitly. |
| A | Evaporation or loss of solvent | Solute unchanged if specified | Check what evaporates and concentration bounds. |
| A | Mixture with three components | Weighted totals plus constraints | Recognize underdetermined blend. |
| A | Mixing prices and profit | Weighted cost per unit then SP relation | No average of rates with different amounts. |

### G3.11 Partnership, sharing and allocations — 6 models

| Priority | Named teaching model | Formula / solving condition | Independent check / discriminating trap |
|---|---|---|---|
| C | Equal duration unequal capital | Share proportional to invested capital | Reconcile total profit. |
| C | Equal capital unequal duration | Weight capital×time | Use consistent units. |
| A | Capital changes mid-period | Exposure=sum capital×duration segments | Do not use only final capital. |
| A | Late entry/early exit | Weight active period only | Interpret dates with specified convention. |
| A | Fixed management fee plus profit share | Deduct/allocate fee as specified then divide | Don't split total twice. |
| A | Work-based wage sharing | Share proportional to completed work under agreed condition | Distinguish people counts and actual contribution. |

### G3.12 Time and work, efficiency, wages — 15 models

| Priority | Named teaching model | Formula / solving condition | Independent check / discriminating trap |
|---|---|---|---|
| C | One worker rate and time | Rate=1/T full jobs per time | Find fraction done in partial time. |
| C | Two workers together | Rates add, T=1/(1/T1+1/T2) | Do not average times. |
| C | Recover unknown worker time | Subtract known rate from combined | Check positive feasible rate. |
| C | Efficiency ratio and time ratio | For equal fixed task, times inverse to rates | Compare more efficient worker. |
| C | Work completed and remaining | Remaining=1−sum rate×time | Handle incomplete job and stop condition. |
| C | Workers-day-hours scaling | Work proportional to workers×hours×days×equal productivity | State equal independent productivity assumption. |
| A | Different worker groups/productivity | Total rate=sum count×individual rate | Don't swap people categories. |
| A | Joining or leaving partway | Piecewise work then remaining/rate | Change rate at actual event. |
| A | Alternate day work | Cycle work and leftover partial day | Don't assume final cycle complete. |
| A | Work schedules and shifts | Sum active intervals, overlapping rates | Avoid double count and capacity exceeding job. |
| A | Efficiency changes after learning/breakdown | Piecewise rates | Calculate time with altered rate and remaining work. |
| A | Complete by deadline with added workers | Required rate=remaining/time | Ceiling for integer workers and feasibility. |
| A | Wages based on contribution | Worker share=total wage×work fraction under agreed terms | Do not use attendance alone. |
| A | Work with reverse/undo process | Net progress=positive rate−negative rate | Detect nonpositive rate and impossibility. |
| A | Constrained productivity or setup time | Remove setup/idle time before rate product | Find minimum feasible completion. |

### G3.13 Pipes, tanks and flow — 9 models

| Priority | Named teaching model | Formula / solving condition | Independent check / discriminating trap |
|---|---|---|---|
| C | Single filling/draining rate | Rate=capacity/time | Use same volume units. |
| C | Multiple inlet pipes | Net inflow=sum positive rates | Find time capacity/net rate. |
| C | Inlet and outlet | Net rate=sum inlet−sum outlet | Detect no fill for nonpositive net rate. |
| A | Leak inferred from filling time | Leak=ideal inlet rate−actual net fill | Check compatible capacities. |
| A | Delayed pipe start or stop | Piecewise volume with bounds | Finish before scheduled change if valid. |
| A | Tank partial fill or drain | Remaining capacity/current volume divided by rate | Don't fill full capacity twice. |
| A | Alternating pipe schedules | Cycle volume then leftover | Check intermediate tank level. |
| A | Different capacities and rates | Use actual volume, not equal fractions of different tanks | Convert capacity and time consistently. |
| A | Area-based flow-rate assumptions | Flow rate=area×speed or given per-area rate | Do not infer flow from circumference linearly unless stated. |

### G3.14 Speed, time, distance and races — 15 models

| Priority | Named teaching model | Formula / solving condition | Independent check / discriminating trap |
|---|---|---|---|
| C | Distance-speed-time relationship | d=vt for constant speed | Choose correct unknown and units. |
| C | Convert km/h and m/s | 1 km/h=5/18 m/s | Use reciprocal conversion correctly. |
| C | Travel time with stops | Elapsed total=movement durations+stops | Distinguish moving vs overall average. |
| C | Average speed equal time | (u+v)/2 for equal positive durations | Verify equal-time condition. |
| C | Average speed equal distance | 2uv/(u+v) for equal distances, positive speeds | Reject ordinary average. |
| C | Unequal segments and average speed | Total distance/total elapsed time | Include stated halts. |
| C | Relative speed opposite direction | Sum speeds for approaching along line | Use separation and start positions. |
| C | Relative speed same direction | Difference of speeds under alignment | Check catch-up requires faster rear object. |
| A | Delayed departure and head start | Compute head-start distance then relative motion | No negative meeting time. |
| A | Meet then continue/onward travel | Segment timeline and remaining distances | Use time/distance conservation. |
| A | Trip with speed needed to meet deadline | Required speed=remaining distance/remaining time | Detect no feasible time. |
| A | Speed change and time saved | For fixed d, time reciprocal of speed | Compare bases, not direct %. |
| A | Race head starts or lead lengths | Compare finish times/winner gap with common distance | Distinguish time advantage from distance. |
| A | Circular track same/opposite direction | Meet when relative distance=integer track length | First meeting depends initial gap. |
| A | Multi-lap/round trip | Track total laps, direction changes and elapsed time | Avoid assuming all legs equal distance. |

### G3.15 Trains, boats, escalators and motion applications — 9 models

| Priority | Named teaching model | Formula / solving condition | Independent check / discriminating trap |
|---|---|---|---|
| C | Train passing stationary pole/person | Time=train length/speed | Use distance in correct units. |
| C | Train crossing platform/bridge | Distance=train length+platform length | Do not omit train length. |
| A | Two trains opposite direction | Total lengths/sum speeds | Check signs. |
| A | Two trains same direction | Total lengths/relative speed | Confirm overtaking condition. |
| A | Train lengths from different crossing times | Use equations with consistent speed | Recover both unknowns if sufficient. |
| C | Downstream/upstream speed | v_down=b+c, v_up=b−c, b>c for upstream progress | Distinguish water vs bank reference. |
| A | Find still-water and current speed | b=(down+up)/2, c=(down−up)/2 | Check units and nonnegative current. |
| A | Boat round trip | Add downstream/upstream travel times | Don't average speeds for equal distances. |
| A | Moving walkway/escalator steps | Net speed relative ground from component rates and step count assumptions | Avoid mixing physical steps with elapsed walking steps. |

### G3.16 Sequences, progressions and numeric patterns — 11 models

| Priority | Named teaching model | Formula / solving condition | Independent check / discriminating trap |
|---|---|---|---|
| C | Arithmetic progression nth term | a_n=a+(n−1)d | Handle n indexing and negative difference. |
| C | Arithmetic progression sum | S_n=n(a+l)/2 | Use correct number of terms. |
| C | Sum first natural/even/odd numbers | n(n+1)/2, n(n+1), n² respectively | Check whether n counts terms or endpoint. |
| A | Sum of squares and cubes | n(n+1)(2n+1)/6 and [n(n+1)/2]² | Set correct range. |
| A | Geometric progression nth term | a_n=a r^(n−1) | Distinguish difference and ratio. |
| A | Finite GP sum | S_n=a(1−r^n)/(1−r) for r≠1 | Use n a when r=1. |
| E | Infinite GP sum | a/(1−r) for abs(r)<1 | Reject divergent series. |
| A | Insert arithmetic/geometric means | Use equal differences/ratios on allowed domain | Check signs and zero cases. |
| A | Missing term or wrong term with explicit unique rule | Test arithmetic, alternating, powers, difference layers | Avoid ambiguous sequence questions. |
| A | Interleaved numeric sequences | Separate odd/even positions | Verify enough evidence. |
| E | Telescoping summation | Rewrite terms as differences and cancel adjacent terms | Verify endpoints. |

### G3.17 Algebra, inequalities, functions and sets — 14 models

| Priority | Named teaching model | Formula / solving condition | Independent check / discriminating trap |
|---|---|---|---|
| C | Simplify expressions by like terms | Apply distributivity and combine comparable terms | Do not combine x and x². |
| C | Algebraic identities and expansions | (a±b)²=a²±2ab+b² | Distinguish square of sum from sum of squares. |
| A | Difference of squares and factorization | a²−b²=(a−b)(a+b) | Apply to efficient evaluation, retain sign. |
| A | Factor quadratic and solve | ab=0 implies factor zero | Check all roots. |
| A | Quadratic formula and discriminant | x=(−b±√(b²−4ac))/(2a), a≠0 | Interpret number of real roots and feasibility. |
| A | Sum/product of roots | For ax²+bx+c, sum=−b/a, product=c/a | Use equation coefficients with correct signs. |
| A | Inequality one variable | Reverse sign when multiplying/dividing by negative | Represent endpoints/open interval. |
| A | Absolute value and distance | abs(x−a) represents nonnegative distance | Solve two branches with bounds. |
| A | Rational equation and domain | Clear denominators after excluding zero | Check extraneous roots. |
| A | Function evaluation and composition | f(g(x)) evaluate inner first | Distinguish f(g(x)) vs g(f(x)). |
| E | Inverse function basics | Swap input/output only if one-to-one on chosen domain | Check domain/range. |
| A | Set union/intersection and inclusion-exclusion | For two sets n(A∪B)=n(A)+n(B)−n(A∩B) | Avoid double count. |
| A | Three-set inclusion-exclusion | Sum singles−sum pairs+triple | Distinguish exactly one, at least one, neither. |
| A | Numerical data sufficiency for equations | Compare solutions consistent with each statement | Two counterexamples prove insufficiency. |

### G3.18 Plane geometry — 13 models

| Priority | Named teaching model | Formula / solving condition | Independent check / discriminating trap |
|---|---|---|---|
| C | Angle pairs and line relationships | Straight line=180°, around point=360°, vertical angles equal | Don't infer parallelism from picture. |
| C | Transversal parallel lines | Alternate/corresponding angles under parallel condition | Use given relations only. |
| C | Triangle angles and external angle | Sum interior=180°, external equals sum remote interior | Check geometric feasibility. |
| C | Pythagorean theorem and triples | a²+b²=c² for right triangle | Identify hypotenuse opposite right angle. |
| A | Triangle inequality | Sum of any two sides greater than third | Reject degenerate triangles unless specified. |
| A | Similar triangles and scale | Corresponding sides proportional, areas scale k² | Use matched sides not any pair. |
| A | Congruence and properties | SSS/SAS/ASA etc. under appropriate conditions | Distinguish similarity and congruence. |
| A | Isosceles/equilateral properties | Equal sides imply equal opposite angles | Use symmetry conditions. |
| A | Area of triangle | A=bh/2 | Height perpendicular to base, not sloping side. |
| A | Heron formula | s=(a+b+c)/2, A=sqrt[s(s−a)(s−b)(s−c)] | Check valid triangle. |
| A | Triangle area ratio and medians | Same height areas proportional bases; Median splits area equally | Verify shared height. |
| A | Polygon interior/exterior angles | Sum interior=(n−2)180°, exterior total 360° convex | Divide by n only regular. |
| A | Quadrilateral properties | Rectangle/parallelogram/trapezoid/rhombus definitions | Apply correct diagonal, parallel and angle constraints. |

### G3.19 Circle, perimeter, area and mensuration — 16 models

| Priority | Named teaching model | Formula / solving condition | Independent check / discriminating trap |
|---|---|---|---|
| C | Rectangle and square perimeter/area | P=2(l+w), A=lw; Square A=s² | Separate linear and square units. |
| C | Circle circumference and area | C=2πr, A=πr² | Diameter=2r. |
| A | Parallelogram, trapezoid, rhombus areas | bh, (a+b)h/2, d1d2/2 for rhombus | Use correct perpendicular height or diagonals. |
| A | Arc and sector area | Fraction θ/360 of circumference/area for degrees | For radians use rθ and r²θ/2. |
| A | Chord, tangent and inscribed angle | Radius perpendicular to tangent at point of contact, inscribed angle half central angle subtending the same arc, perpendicular center-to-chord bisects chord | Check endpoints/arc. |
| A | Semicircle and composite perimeter | Sum exposed boundaries including diameter where applicable | Do not count shared/internal edges. |
| A | Composite area and shaded regions | Add/remove nonoverlapping pieces | Track overlap and exact units. |
| A | Scale area and percentage changes | Length scale k gives area k² | Distinguish length vs area change. |
| A | Cost of flooring, fencing and tiling | Rate×measured area or length | Use ceilings/waste only if requested. |
| A | Cube and cuboid surface/volume | Cube 6a²,a³;  cuboid 2(lw+lh+wh),lwh | Select area vs capacity. |
| A | Cylinder curved/total surface and volume | 2πrh,2πr(r+h),πr²h | Include end caps only if specified. |
| A | Cone and frustum basics | Cone V=πr²h/3, lateral πrl, l²=r²+h² for right cone; Right circular frustum extension V=πh(R²+Rr+r²)/3, lateral area π(R+r)s, s²=h²+(R−r)² | Distinguish slant and vertical height. |
| A | Sphere and hemisphere | Sphere 4πr²,4πr³/3; Hemisphere curved 2πr², total 3πr², half volume | Choose open vs closed. |
| A | Scale volumes and surface area | k³ and k² for similar solids | Not percentage changes directly. |
| A | Displacement, density, capacity and conversion | Mass=density×volume, 1 L=1000 cm³ | Apply conservation only when stated. |
| A | Painting/wrapping/cutting and material use | Compute exposed area and pieces | Account hidden faces and loss only as given. |

### G3.20 Coordinate geometry and optional trig — 8 models

| Priority | Named teaching model | Formula / solving condition | Independent check / discriminating trap |
|---|---|---|---|
| A | Cartesian points and quadrants | Use signed x,y and axes | Identify boundary points. |
| A | Distance and midpoint | sqrt[(x2−x1)²+(y2−y1)²], coordinate average | Avoid Manhattan unless requested. |
| A | Slope and line equation | m=Δy/Δx;  y−y1=m(x−x1) | Vertical slope undefined. |
| A | Parallel/perpendicular lines | Equal finite slopes for parallel, product −1 for nonvertical/nonhorizontal perpendicular | Handle axis lines separately. |
| A | Intersection and collinearity | Solve line equations or determinants | Check coincident/parallel cases. |
| E | Triangle area from coordinates | Half absolute determinant | Check collinear zero. |
| E | Right triangle trig and heights/distances | sin=opposite/hypotenuse, cos=adjacent/hypotenuse, tan=opposite/adjacent | Declare angle and right triangle. |
| E | Basic trigonometric identities and standard angles | sin²θ+cos²θ=1, tan=sin/cos where defined | Avoid memorizing unsupported inverse signs. |

### G3.21 Permutations, combinations and counting — 14 models

| Priority | Named teaching model | Formula / solving condition | Independent check / discriminating trap |
|---|---|---|---|
| C | Fundamental counting product/sum rule | Multiply independent sequential choice counts, add disjoint alternatives | Check overlap. |
| A | Factorial and arrangement of distinct objects | n! | Handle 0!=1 and allowed count. |
| A | Permutations nPr | n!/(n−r)! for distinct items and order matters | Check valid 0≤r≤n. |
| A | Combinations nCr | n!/[r!(n−r)!]; Order irrelevance |  test against permutation count. |
| A | Combination symmetry and simple identities | nCr=nC(n−r) | Use for complementary selection. |
| A | Arrangements with repeated identical objects | n!/(n1!n2!...) | Avoid treating identical labels as distinct. |
| A | Digit numbers with repetition allowed/not allowed | Position count with leading zero exclusion | Respect length and repetition conditions. |
| A | Restrictions: objects together/block method | Treat required consecutive group as block and internal arrangements | Do not assume specified exact order unless given. |
| A | Restrictions: objects not together/complement | Total−forbidden, with overlap if multiple constraints | Verify complement. |
| A | Circular permutations | (n−1)! for distinct rotation-equivalent positions, reflections distinct unless stated | Do not confuse labeled seats with free rotations. |
| A | Selections with minimum/maximum category counts | Sum disjoint valid combinations | Avoid double count for at least. |
| A | Distribute distinct objects to labeled groups | Multinomial counts or product choices | State capacities and identities. |
| E | Distribute identical objects to labeled groups | Stars-bars with appropriate nonnegative/positive constraints | Subtract lower bounds, check capacity conditions. |
| E | Inclusion-exclusion in counting | Alternating overlap corrections | Check small exhaustive case. |

### G3.22 Probability and applied uncertainty — 15 models

| Priority | Named teaching model | Formula / solving condition | Independent check / discriminating trap |
|---|---|---|---|
| C | Sample space and equally likely outcomes | P=favorable/total only if equal likelihood | Define outcomes and weights. |
| C | Complement | P(not A)=1−P(A) | Choose useful complement. |
| A | Union/intersection | P(A∪B)=P(A)+P(B)−P(A∩B) | Avoid adding overlaps. |
| A | Mutually exclusive vs independent | Disjoint intersection zero;  independence product | Distinguish concepts. |
| A | Independent trials | P(A∩B)=P(A)P(B) when independent | Check assumptions. |
| A | Dependent draws without replacement | Conditional product and changing denominator | Do not reuse same probability. |
| A | With replacement | Restore composition each draw | Distinguish ordered event and count. |
| A | At least/at most/exactly | Enumerate disjoint counts or complement | Avoid off-by-one bounds. |
| A | Conditional probability | P(A given B)=P(A∩B)/P(B) if P(B)>0 | Select new conditioned denominator. |
| A | Coins/dice and events | Enumerate ordered outcomes with declared equal fairness | Avoid treating sums equally probable. |
| A | Card/urn events | Count valid combinations/ordered draws under contract | Use stated deck/composition not hidden facts. |
| A | Probability with counting restrictions | Suitable nCr or permutation | Cross-check sample space matches favorable method. |
| E | Binomial distribution basics | nCk p^k(1−p)^(n−k) for iid Bernoulli trials | Reject when probability varies. |
| E | Total probability and Bayes | Partition weighted likelihood; posterior=prior×likelihood/evidence | Avoid inverse-probability confusion. |
| E | Expected value | Sum value×probability | Distinguish expected value from guaranteed outcome using finite reviewed scenarios. |

### G3.23 Data interpretation and workplace numeracy — 20 models

| Priority | Named teaching model | Formula / solving condition | Independent check / discriminating trap |
|---|---|---|---|
| C | Read tabular values and units | Match row, column, unit | Check header multipliers and missing values. |
| C | Find totals, subtotals and missing cells | Add valid disjoint categories | Avoid totals double-counted with components. |
| C | Row vs column percentages | Cell divided by stated row/column total | Use correct comparison population. |
| C | Compare ranks and differences | Sort values with tie policy, difference vs ratio | Handle ties without arbitrary key. |
| C | Grouped bar chart | Read category/year and axis values | Avoid swapping series and truncated axis bias. |
| C | Stacked bars | Read segment thickness/differences, not cumulative top alone | Separate share and overall total. |
| C | Line graph change and slope | Change in level vs time rate | Compare time units and intervals. |
| C | Pie chart angles/shares | Share=angle/360, count=total×share | Do not compare proportions without totals. |
| A | Two pies different totals | Calculate absolute share amounts separately | Detect rising share/falling amount. |
| A | Index/base-year data | Index=value/base×100, recover actual with base | Distinguish index points and percent change. |
| A | Data across multiple tables | Join on stated common key and unit | Handle missing or duplicated categories. |
| A | Caselet: convert prose to data table | Define variables, units, missing observations | No assumptions not in passage. |
| A | Caselet: weighted aggregate | Sum weighted quantities, divide valid total | Check population weights. |
| A | Missing data and inferability | Solve known constraints, test multiple feasible tables | Reject invented values. |
| A | Trend comparison and evidence-supported claims | Compute changes and denominators, state uncertainty | Avoid extrapolation without assumptions. |
| A | Charts with fractions and ratio cross-model | Choose model from read data | Test exact answer and meaningful estimation. |
| A | Business capacity/productivity data | Rate×time/capacity with stated constraints | Avoid mixing count and rate. |
| A | Budget and revenue caselet | Reconcile money components, margins and changes | Use correct tax/discount assumptions. |
| A | Ratio/percentage/statistics mixed DI | Normalize units, use weights, explicit base | Select method in unfamiliar multi-source dataset. |
| E | Scatter plot and correlation interpretation | Association not causation | Interpret pattern/outlier without unjustified model. |

### G3.24 Quantitative exam transfer and strategic calculation — 12 models

| Priority | Named teaching model | Formula / solving condition | Independent check / discriminating trap |
|---|---|---|---|
| C | Translate wordy question to given/unknown | Identify quantities, unit and constraints before choosing method | Independent check with indirect wording and distractor facts. |
| C | Identify solvable vs missing information | Two possible outcomes under same givens demonstrate insufficiency | Do not fill gaps with typical assumptions. |
| C | Estimate before exact solving | Use bounds and unit checks | Reject mutually ambiguous options due to rounding. |
| C | Choose between alternative methods | Compare unitary, ratio bar, equation, exact arithmetic on same structure | Grade answer and justified applicability, no mandated trick. |
| A | Multi-concept percentage + ratio + averages | Use base and weighted totals | Novel scenario, no model hint. |
| A | Rate + time + percentage change | Piecewise timeline and correct relative change | Fresh case with multiple conditions. |
| A | Power/geometry + percentage scaling | Scale square/cube appropriately | Detect wrong linear approximation. |
| A | Probability + restrictions + set counting | Define sample space and inclusion rules | Cross-check by small enumeration. |
| A | Financial + chart interpretation | Compute amounts and weighted comparison | Novel tables and realistic wording, no real financial recommendation. |
| A | Mixed timed model-selection set | Paper-equivalent declared rules and fresh eligible items; Track accuracy, time and skips |  never invent employer cutoff. |
| A | Timed multi-stage reading and calculations | Read scope, choose attempt/skip, solve within declared session | Compare independent accuracy before optimizing speed. |
| A | Post-assessment error triage | Separate reading, model, setup, arithmetic, units and time | Use related discriminating probe before diagnosis. |


## G4. Pedagogical depth, student experience and role of formula sheets

Use existing shared lesson renderer/primitive adapters. Every row becomes a demonstrable outcome with a primary representation, derivation/example, manipulation/prediction, intentional misconception contrast, guided attempt, unlabeled transfer, concise formula/rule recap, independent encounter, diagnosis/repair and fresh retest. An individual short formula lesson does not require seven giant screens; combine closely related beats without omitting pedagogical purpose. All learning assets accessible on mobile, clear mature light colors, focus state and motion-reduced equal information. Formula reference is a *learning artifact*, not independent evidence.

| Topic clusters | Shared semantic visual / controls | Diagnosis and focused repair |
|---|---|---|
| Number fluency, factors, powers and logs | Place-value grid, number line, factor/exponent tree, residue wheel, expression tree with exact values, graph of base/exponent | Separately probe order of operations, cancellation/domain, sign, quotient direction, precision and residue cycle; show only relevant contrast, then require fresh example. |
| Ratio, percentages, profit and pricing | Linked ratio bars with labeled denominator, before/after bars, transaction waterfall and percentage slider, base toggle | First ask learner to select reference quantity; probe calculation separately; if base wrong isolate changed-base contrast, if arithmetic wrong repair prerequisite; do not identify misconception from distractor alone. |
| SI/CI, population, growth | Balance timeline and factors with explicit periods and units; show start/end balances, growth comparison | Test rate-period conversion vs simple/compound mechanism, trace changes and derive inverse. |
| Averages, age, mixture and partnership | Sum/count ledger, adjustable weighted balance, ages timeline, conserved solute and capital exposure graph | Probe averaging ratios vs weighted totals, consistent dates, conservation, changing membership. |
| Work, pipes and speed | Fill/empty progress constrained to capacity, active-worker timeline, segment velocity/relative-motion and route representation; controls for time, rate, overlap, start delay | Distinguish reciprocal rate, units, delayed interval and changed remaining work. Test nonpositive rate/unreachable. |
| Trains/boats/races | Train interval animation, velocity vector arrows, track timeline, consistent speed units | Use new geometry to contrast path length and moving distance; identify relative velocity sign with independent probe. |
| Algebra/series, geometry | Equation balance, term sequence state, derived relationship, manipulable dimension and geometry diagram with given labels | Probe constraints/domain, index vs count, area/volume versus length, insufficient information. Do not infer from scale drawing. |
| Counting/probability | Choice tree, small exhaustive set/arrangement counters, frequency grids and changing denominators | Probe ordered vs unordered, duplicate handling, replacement, overlap and conditional sample space. Validate small cases using deterministic enumeration. |
| DI, mixed models | Readable data table/plot with accessible data grid, toggle source units, optional model selector after attempt, worksheet with given/asked, estimate and exact result | Probe wrong row/base, unit, unsupported claim or model selection separately; no highlighting the answer during independent checks. |

**Formula book architecture:** curated source-bound formula cards per named model: formula, symbols, units, derivation/explanation, validity conditions, limiting/edge case, common mistaken rule, worked original example, a related eligible independent retrieval exercise, and last-seen / independent-evidence state. Organized by group and importance; search by natural language such as "price increased consumption reduced", show related models and small contrast. Use versioned tags under existing skill/family mapping; not a parallel database or copied content page per employer. Student can pin/revisit; mark seen, can recall independently, can select and apply independently, retention due distinctly. No private keys in static assets. Revision planner chooses due formulas by independent evidence decay and current goals, never by scroll counts. Use exact arithmetic/rational where appropriate, specify precision/tolerance and accept legitimate equivalent solutions. Separate correct estimation from exact answer and evaluate only according to declared task.

## G5. Operational progression and pacing

- Phase **Start**: optional short, low-stakes diagnostic and interactive learning, not a compulsory long pretest. Choose first CORE outcome from learner needs and priority. Core model foundation (calculation and number representation, ratios/percent, basic rates, mean/DI, algebra) can overlap other streams. A learner proving a model independently may skip redundant teaching, retain due retrieval. Never award mastery for viewing a formula.
- Phase **Apply**: use 193 applied outcomes according to company/goal/prerequisites. Learn common real-world variations and compound models, progressively remove worked-example scaffolding. Mix unknown types across days (not all percent questions in a block) after building understanding.
- Phase **Transfer**: fresh, longer word problems with irrelevant facts, constraints, multi-step quantities and mixed graphs/tables; do not use deliberately ambiguous wording. Require learner identify requested quantity, inputs, applicable method and assumptions. Include wrong-model counterexample and compare multiple valid methods. After answer, show reviewed short solution plus full derivation and alternate valid method if meaningful. No memorized shortcut without derivation/validity.
- Phase **Pace**: practice untimed first with accurate interpretation, then sectional timer under clearly stated rules; gradually coach item triage, option elimination when valid, skip/revisit where permitted, estimation vs exact, and error checks. Do not punish slow learners before reliable accuracy. Record active solving duration, skipped/abandoned vs submitted, independent accuracy and exposure separately; no artificial time-derived mastery or employer cutoff. Actual/mock company configuration versioned, role/cohort evidence; generic test openly labeled BountyCode practice. Timed task uses server-owned policy/clock, no hints or answer reveal.
- Phase **Extend/Retain**: 19 extension models for appropriate goals and foundational prerequisites; keep coverage available but not force all students through them. Schedule fresh cumulative evidence and review using canonical SRS; if few days left, triage CORE then highest-value applied gaps with honest remaining-scope projection. A deadline never turns unassessed topics green.
- Short readiness tests: use independent, previously unexposed eligible pool with reviewed model distribution, no predetermined employer cutoffs; separate domain accuracy, reasoning/method selection and pacing. Include multi-topic caselets and difficult transfer at comparable reading difficulty. Practice and mock question variants cannot be rebranded fresh after hints or solution exposure.

## G6. Content/engineering delivery and quality gates

The 338 named models define coverage, not new production assets yet. Reconcile existing 180 target references and all other branch sources with these models; map many-to-one or one-to-many **only after inspecting actual lesson/assessment evidence**. Record coverage state, released module path/hash, real model outcome, assumptions, actual prerequisite objective, primitive adapter, question family, misconception probes and independently eligible supply. Existing assessment/diagnostic services and explicit formula precision policy must drive results; no new per-lesson intelligence scripts. No duplicate skill registry, no hundreds of TSX files, no duplicate engine or hardcoded client grades. Use declarative recipes and bounded deterministic numeric/constraint engines; reviewed exact answer/tolerance/distractors, no LLM canonical key/tag/promotion. Test model formulas with independently derived examples, boundary values, dimension checks, counterexamples and randomized bounded reference checks where appropriate. Ambiguity and rounding checks apply to each item. Do not fabricate assessment answers or review approvals.

Quant question planning allocation: 1,200 formative and 1,200 private independent for 338 outcomes. Baseline target for a released model is multiple meaningful formative encounters and distinct independently eligible initial check, retest and delayed retrieval families; 338×3=1,014 nominal independent slots and 186 additional reserve/mixed slots before collision/coverage audit. 1,200 formative allows at least three nominal slots per model with 186 for contrast/mixed variants; these are budgeting assumptions, not guaranteed independent family supply, and uneven depth must be adjusted based on error evidence/complexity. Mixed question coverage shared with other objectives is allowed only with actual rubric evidence and no duplicate attempt credit. If overlap, repeated exposure, unsupported evaluator or poor quality reduces independent supply, author/verify more unique families and block mastery action until available. Do not generate a single seed template with different digits and count 100 independent families. Audit real servable supply separately; no auto-release. Build and test one representative fully working module from number calculation, changed-base percentage, age algebra, work cycle, powers/logs, probability and chart caselet before bulk linking. Verify independent grade on actual learner account and DB, diagnostic ambiguity behavior, repair, fresh retest, delayed review and planner next action, mobile state persistence, accessible formula sheet, and no public answer leakage. Use all Appendix D/F gates and actual browser/runtime/DB tests when implementing. 
**Coverage gate:** report counts by each of the 24 groups and named model: inventory, mapped content, educational review, independent question-family supply, diagnostic/repair/retest link, released, end-to-end verified, unavailable. Expose named coverage gaps to learner. Founder gets group-level aggregate errors (reading/setup/model selection/arithmetic/unit/precision/time), valid attempt counts and time distribution with sample size and version, no raw private responses or fabricated labels. Re-evaluation of importance must be based on declared evidence, code, reviews, anonymized actual assessment outcomes, not anecdotes alone. No BountyOps, no live deploy, no DB mutation as part of specification update.

# Appendix H — Placement-round curriculum, granular model/question blueprint and shared learning intelligence (2026-12-30 IST)

**Normative continuation of Appendix G.** E4–E8 describe broad families; this appendix defines 512 separately named teaching/assessment outcomes across programming/CT/pseudocode + language semantics, DSA, logical reasoning, verbal and workplace communication, SQL/DBMS, CS/OOP/software/projects/technical and HR interviews. Combined with G's 338 quant outcomes, the **850 named coverage outcomes** (some deliberately cross-linked across modalities) define the granularity of the syllabus, not new skill IDs, 850 proof-of-completion modules or a requirement to learn every model sequentially. Retain 2,158 provisional teaching slots; Appendix I2 supersedes G's historical 11,214 question planning envelope with 15,000, not an implementation count or hard ceiling; preserve existing actual 2,000 reference audit and canonical 504 taxonomy. Review and reuse existing registries, question bank, 10k visual models and labs before filling gaps. Common foundations plus four optional language tracks share an objective where valid and separately prove language-specific behavior. Course depth depends on the learner's target: foundational screening, standard technical placement, specialist coding, or additional role-specific preparation. Do not inflate quotas with superficial variants. Priorities here are evidence-informed recommendations and prerequisite judgments, not measured employer question frequencies. G quant models remain intact.

## H1. Research evidence and placement-round mapping

Public scope reviewed 2026-12-30. Candidate narratives are self-reported, sometimes updated after the actual drive, not authenticated official papers or representative statistics. Similar reports may recycle descriptions; deduplicate by actual event/cohort if independently known. Use high-level question families and create original problem statements and scenarios, do not copy protected assessment items, leaked/active test details, commercial UI or answer keys. Neither historical difficulty nor reported eligibility thresholds are official cutoff or promise. Do not conflate role-specific exams, year, vendors, interview phases or current employer pattern. Verify current employer/college/provider configuration before marking a mock as actual-format. Maintain source URL, publication/event date when known, role, domain, type of source, exact scope of supported claim, reviewed confidence and recheck state in the existing provenance metadata, not a parallel question bank.

| Evidence | Role/round/model signals (paraphrased) |
|---|---|
| [TCS official 2026 hiring](https://www.tcs.com/careers/india/tcs-all-india-nqt-hiring), [TCS iON cognitive scope](https://www.tcsion.com/hub/national-qualifier-test/cognitive-ability/) | Official integrated hiring pattern for the specified cohort: foundation numerical/verbal/reasoning (75 minutes), advanced quantitative/reasoning and coding (115 minutes). Standalone cognitive product is distinct; the 2026 snapshot is not automatically the next drive pattern. |
| [TCS Software Engineer report](https://www.geeksforgeeks.org/interview-experiences/tcs-interview-experience-for-software-engineer-role/), [TCS Digital report](https://www.geeksforgeeks.org/interview-experiences/tcs-nqt-off-campus-interview-experience-digital-full-time/) | Reported arrays/string manipulation, basic number programs, language/OOP, DB keys and project discussion; independent execution and technical explanation matter. Narrative evidence, not official distribution. |
| [Cognizant GenC Sep 2025 Python cluster](https://www.geeksforgeeks.org/interview-experiences/cognizant-hiring-experience-for-genc-role/), [GenC Next Dec 2025 Java cluster](https://www.geeksforgeeks.org/interview-experiences/cognizant-genc-next-hiring-experience-2025-26-batch-on-campus/), [GenC Pro report](https://www.geeksforgeeks.org/interview-experiences/cognizant-interview-experience-for-genc-pro-cybersecurity-2025-on-campus-1/) | Reported communication + aptitude/cognitive, chosen language code tasks (arrays/string/frequency), SQL functions/joins, language MCQs, OOP, exceptions, threading, static/main, collections. Cluster-dependent web/cloud topics. |
| [Infosys System Engineer Oct 2025](https://www.geeksforgeeks.org/interview-experiences/infosys-interview-experience-for-system-engineer-10/), [System Engineer off-campus](https://www.geeksforgeeks.org/interview-experiences/infosys-interview-experience-for-system-engineer-off-campus-1/), [trainee report](https://www.geeksforgeeks.org/interview-experiences/infosys-interview-experience-for-systems-engineer-trainee/) | Reported arithmetic/logic/puzzles/nonverbal, grammar/essay and code-reading/pseudocode; technical/OOP/projects and behavioral. Distinct from specialist route. |
| [Infosys official HackWithInfy](https://www.infosys.com/careers/hackwithinfy.html), [SP 2025 report](https://www.geeksforgeeks.org/interview-experiences/infosys-interview-experience-for-sp-role-1/), [SP off-campus report](https://www.geeksforgeeks.org/interview-experiences/company-name-interview-experience-for-job-title-31/) | Official coding competition scope; user narratives mention window, graphs, DP, segment trees, timed coding and an additional coding/live interview. Two similar narratives are corroboration signals, not counts or guaranteed criteria. Advanced problems belong in specialist lane rather than mandatory first-year foundations. |
| [Capgemini Exceller 2026 cohort report](https://www.geeksforgeeks.org/interview-experiences/capgemini-interview-experience-for-software-engineer-2026-on-campus/) | Candidate describes pseudocode on core IT (DB/net/cloud), arrays/strings, cognitive tasks, grammar/business communication and spoken activities; prepare formats with original tasks rather than copying games. |
| [Accenture AASE 2026 cohort report](https://www.geeksforgeeks.org/interview-experiences/accenture-interview-experience-for-aase-advanced-associate-software-engineer-2026-batch-on-campus/), [advanced application engineering analyst report](https://www.geeksforgeeks.org/interview-experiences/accenture-interview-experience-for-advanced-application-engineering-analyst-fte/) | Reported game/cognitive tasks, behavioral, technical MCQs (OS/DB/net/cloud/DevOps) and role-specific code/SQL/web tasks plus communication. No universal company format. |
| [Wipro Elite on-campus report](https://www.geeksforgeeks.org/interview-experiences/wipro-elite-interview-experience-on-campus/) | Reported English comprehension/grammar/word meanings, logical coding/directions/family/series/calendar, quant, writing and coding. |
| [LTIMindtree GET report](https://www.geeksforgeeks.org/interview-experiences/ltimindtree-interview-experience-graduate-engineer-trainee-2025-recruitment/), [LTIMindtree 2025 assessment](https://www.geeksforgeeks.org/interview-experiences/lti-mindtree-on-campus-interview-experience-2025-batch/) | Reported technical/programming and communication; interview SQL join/index/data mutation/ranking, language/OOP, strings/recursion/projects. |
| [Deloitte USI Analyst report](https://www.geeksforgeeks.org/interview-experiences/deloitte-usi-interview-experience-analyst-role/), [Business Technology Analyst report](https://www.geeksforgeeks.org/interview-experiences/deloitte-usi-interview-experience-business-technology-analyst-on-campus/), [Deloitte 2024 role report](https://www.geeksforgeeks.org/interview-experiences/deloitte-india-interview-experience-on-campus-2024/) | Programming/reasoning, DSA and SQL in certain roles, database types/OOP, project defense and behavior; another role reported technical/CS MCQs and case study without code. Role variation is significant. |
| [HCL GET 2025 Noida report](https://www.jointaro.com/interviews/companies/hcl/experiences/graduate-engineer-trainee-get-noida-uttar-pradesh-november-1-2025-declined-offer-positive-26c80780/), [HCL GET Vijayawada Jan 2026 report](https://www.jointaro.com/interviews/companies/hcl/experiences/graduate-engineer-trainee-vijayawada-andhra-pradesh-january-5-2026-accepted-offer-positive-299038f5/) | Reported code/aptitude, Java interfaces/threads/collections/exceptions, SQL and simple code/web/project discussion. One report mentions JDBC; only optional when runtime and role support. |
| [IBM India pooled software developer drive 2025 report](https://www.geeksforgeeks.org/campus-experiences/ibm-india-on-campus-interview-experience-2025/) | Reported coding rounds, pattern task explanation, SQL joins and database scenarios. Particular drive/eligibility, not universal IBM pattern. |
| [AMCAT Logical Ability](https://www.myamcat.com/aspiration/featured_module/featured_module_logical.php), [AMCAT English](https://www.myamcat.com/aspiration/articles/featured_module_english.php), [AMCAT BTech sample report programming scope](https://www.myamcat.com/samplePapers/Sample_Report1_BTech.pdf) | Provider scope supports deductive/inductive/argument reasoning, syntax/vocabulary/reading and programming fundamentals/data structures/OOP/complexity; no private question counts. |
| [MIT 6.006 algorithm curriculum](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/pages/syllabus/), [ACM CS2023 foundations](https://csed.acm.org/computer-science-foundations/), [knowledge areas](https://csed.acm.org/knowledge-areas/) | Breadth and prerequisite models for algorithmic correctness, analysis, data structures, DB/OS/net/abstraction and engineering. Educational scope, not employer frequency. |

### H2. Company role lenses and ultimate learning goals

All lenses reference same eligible question/module families, not duplicate content. Source-derived topic associations are supported only at the level actually named; additional submodels are recommended prerequisites/transfer practice. Reconcile current source evidence in existing company mapping resolver. Grade foundation, independent coding, SQL, technical theory, mock/interview readiness separately; no one fake placement probability.

| Lens and scope signal | Foundation and model priorities | Assessed work and outcome |
|---|---|---|
| TCS integrated hiring specified 2026 cohort | G numerical CORE + logic/English + selected-language I/O/condition/numeric/array/string, chosen advanced DSA tier | Separate foundation and advanced quantitative/reasoning/coding mock; compile/submit; technical OOP/DB and project drills; report scores by section, not offer prediction. |
| Infosys System Engineer | Quant/logic/puzzles, verbal/grammar, pseudocode, OOP/CS and project fundamentals | Independent mixed screening, code-trace section, short factual interview and honest project defense. |
| Infosys SP/DSE/HackWithInfy preparation | Strong selected-language implementation, arrays/hash/windows, trees/graphs, DP, advanced range queries where proven prerequisite | Unlabeled timed multicode set, efficient constraints and hidden scale checks, live explanation and fresh code follow-up; general competition practice not claiming exact exam. |
| Cognizant GenC/Next/Pro role/cluster | Quant/cognitive/communication, selected Python or Java semantics, strings/arrays, SQL/functions/joins, OOP/error/collection; optional cloud/web where role evidence applies | Code+SQL execution, language MCQ with real semantics, independent assessment separate from business communication. |
| Wipro Elite | Quant core, reasoning series/family/directions, comprehension/grammar/writing, selected-language program correctness | Mixed screening, original writing rubric, coding independent and technical/project interview check. |
| Capgemini Exceller | Pseudocode (stack/queue/arrays, expressions), DB/network/cloud, language and original visual cognitive practice; coding foundations | Technical/pseudocode traces, code execution, cognitive section and spoken/communication study with checked rubric. |
| Accenture ASE/AASE/AAEA | Cognitive, OS/DB/net/cloud, programming and SQL/web where supported | Role-specific optional SQL+coding+web tasks, original cognitive drills and communication; no authority on behavior/personality prediction. |
| LTIMindtree GET | Quant/logic, programming fundamentals, OOP and SQL joins/ranking/indexes, project communication | Sectional screen then live code and SQL/technical/project explanations. |
| Deloitte Analyst/ADMM/technology | Role-specific quant/logic/technical MCQs, selected code/DSA, DB/SQL, CS and business case communication | Technical and mixed case study, factual checks vs subjective assessed by reviewed rubric only. |
| HCLTech GET | General aptitude, language fundamentals/collections/error handling/OOP, SQL and basic code, role-dependent web/JDBC | Independent language/SQL/code and technical interview simulation; no unsupported JDBC runtime. |
| IBM software developer reported pooled drive | Coding/arrays/patterns, SQL joins and database scenario, clear approach explanation | Fresh executable code and SQL fixture, follow-up explanation and project/behavioral checks. |
| Tech Mahindra, CGI, Mphasis, Hexaware, Persistent, Virtusa, NTT DATA, DXC, Coforge, Genpact | General service/engineering coverage over shared bank; no independently verified model-level company evidence in this focused review | Generic role practice only, marked unconfirmed; add fresh public employer/provider/college and candidate evidence before specific company claims. |

UI shows verified format-specific date/cohort and source confidence, probable preparation gaps by actual learner evidence, recommended high-transfer models, eligible practice and independent mock availability. If no authorized source, no exact labels or fabricated “top questions.” Real candidate feedback from post-mock/voluntary anonymized post-drive category survey may improve priorities without collecting actual protected exam text. Promote recurring families only with deduplicated evidence, sample size and period.

### H3. Concrete non-quant model ledger

C (Core/P0) foundational or high placement transfer; A (Applied/P1) standard/intermediate/role-specific or mixed application; E (Extension/P2) specialist (optional unless learner's declared role requires it). Each row is distinct **teachable outcome plus original question/task blueprint**, not a validated bank item. Detailed original statements, checked reference solution, tests, variants, review, provenance and release gates still required. Reuse existing items after checking actual semantics and family role; don't create new questions if valid equivalent already exists. Each row must link to concept, prerequisite, actual scene, formative examples, diagnostic hypotheses/probe, repair, fresh independent initial/retest/delayed check before release. All user-facing names concrete; internal IDs resolved through existing registry. No external AI required.

| Curriculum domain | Core | Applied | Extension | Total |
|---|---:|---:|---:|---:|
| Coding fundamentals and computational thinking | 103 | 23 | 0 | 126 |
| Data structures and algorithms | 38 | 84 | 15 | 137 |
| Logical reasoning and cognitive ability | 23 | 44 | 0 | 67 |
| Verbal ability and communication | 26 | 37 | 0 | 63 |
| SQL and database management | 21 | 27 | 0 | 48 |
| CS core, OOP, software and project rounds | 29 | 42 | 0 | 71 |
| **Non-quant total** | **240** | **257** | **15** | **512** |
| Quant aptitude Appendix G | 126 | 193 | 19 | 338 |
| **Combined coverage outcomes** | **366** | **450** | **34** | **850** |

### H3.1 Coding fundamentals and computational thinking

#### Program translation, input/output, data and expressions (20 model outcomes)

| Priority | Named model | Original question/task blueprint and skill discrimination |
|---|---|---|
| C | Problem contract | From a parcel-cost statement, write input, output, limits and three boundary examples before coding. |
| C | Algorithm decomposition | Split a score report into parsing, validating, calculating and displaying; identify pure helper. |
| C | Pseudocode assignment | Trace two assignments and a swap; distinguish mutation from equality. |
| C | Program entry | Implement a minimal selected-language program reading and returning the stated result without prompts. |
| C | Standard input tokens | Read three space-separated values across arbitrary line breaks; preserve specified type. |
| C | Line input and whitespace | Read a full label containing spaces then count permitted characters. |
| C | Multiple test cases | Read T independent records and reset local state on each iteration. |
| C | Exact output | Print one result per record; compare whitespace and precision against contract. |
| C | Integer and floating types | Choose a type to safely calculate a large quantity product and decimal average. |
| C | Integer division | Compute quotient and remainder, including stated negative semantics for selected language. |
| C | Casting before calculation | Compute a decimal average without truncation or overflow before conversion. |
| C | Arithmetic precedence | Predict evaluation of a grouped expression and fix incorrect grouping. |
| C | Relational operators | Classify given value against inclusive bounds, test exact endpoints. |
| C | Boolean short circuit | Protect a division or index by correct check order. |
| C | Logical conditions | Implement eligibility with AND/OR/NOT and reject a counterexample to wrong grouping. |
| C | Bitwise basics | Extract/check/toggle a flag in a documented nonnegative fixed-width mask. |
| C | Increment and update | Trace pre/post-increment only where defined; replace unsequenced side effects with explicit operations. |
| C | Variables and scope | Trace block/function local state and prevent accidental shadowing. |
| C | Constants and numeric limits | Replace magic limits and detect overflow in sum/product with declared constraints. |
| C | Precision and rounding | Format rounded decimal output to defined precision; test tie convention. |

#### Control flow, loops and number programs (26 model outcomes)

| Priority | Named model | Original question/task blueprint and skill discrimination |
|---|---|---|
| C | Single conditional | Apply one threshold inclusive at boundary. |
| C | If/else | Classify sign or parity including zero. |
| C | Else-if ordering | Implement tiered fee with nonoverlapping ranges. |
| C | Nested decisions | Validate two related conditions and reason which path executes. |
| C | Switch or equivalent branching | Dispatch allowed command and handle invalid default. |
| C | For loop | Sum a finite sequence with correct starting and ending indexes. |
| C | While loop | Process digits until exhausted, handle zero explicitly. |
| C | Do-while or equivalent | Model a menu requiring one first iteration; terminate safely. |
| C | Break and continue | Find first match while skipping invalid entries; verify termination. |
| C | Counter and accumulator | Count qualifying values versus sum of qualifying values. |
| C | Sentinel processing | Stop at specified end marker; don't count marker. |
| C | Nested loops and rectangular grids | Generate coordinates for all cells of a rectangular board. |
| C | Nested pair loops | Enumerate each unordered pair once; include last-index pairs. |
| C | Patterns and row lengths | Print a triangular shape with exact row/whitespace rules. |
| C | Digit sum and product | Implement nonnegative numeric digit operation including zero. |
| C | Reverse digits | Reverse integer digits under stated leading-zero/overflow policy. |
| C | Palindrome number | Compare decimal representation under explicit sign policy. |
| C | Prime check | Test divisors only through safe bound, cases 0,1,2 and square. |
| C | Prime range and sieve intro | Find primes in bounded interval, distinguish sieve and individual check. |
| C | GCD and LCM | Use Euclidean algorithm; handle zero and overflow in LCM product. |
| C | Factorial bounds | Compute factorial with defined output bounds and 0!. |
| C | Fibonacci iteration | Return term or prefix with declared indexing, safe limits. |
| C | Armstrong-like digit powers | Compare digit-power sum with original under explicit exponent convention. |
| A | Perfect number/divisor totals | Sum proper divisors without duplicate square-root factor. |
| A | Base conversion | Convert allowed base using division/remainders or positional evaluation. |
| A | Frequency of digits | Count decimal digit occurrences including zero. |

#### Arrays, strings, functions, debugging (33 model outcomes)

| Priority | Named model | Original question/task blueprint and skill discrimination |
|---|---|---|
| C | Array indexing | Read and update specified index safely; zero/last element. |
| C | Traverse array | Compute sum and count without modifying input. |
| C | Minimum and maximum | Track extrema in signed nonempty array. |
| C | Second distinct maximum | Return distinct runner-up or defined absent result. |
| C | Reverse array | Swap symmetrical positions in-place, including odd center. |
| C | Search first/last match | Find requested index, absent and duplicate cases. |
| C | Insert and remove | Shift elements with declared capacity and resulting length. |
| C | Duplicate detection | Detect repetition without counting same index twice. |
| C | Merge two lists | Combine under stated sortedness or order requirement. |
| C | Matrix row/column | Compute separate row/column totals on nonsquare matrix. |
| C | Matrix diagonal and transpose | Use shape constraints, verify rectangular transpose. |
| A | Matrix rotation | Apply coordinate transformation and correct resulting dimensions. |
| C | String length and indexing | Calculate length according to declared character representation. |
| C | Character count | Count letters/digits/spaces according to specification. |
| C | String reverse and palindrome | Normalize only explicitly allowed characters before check. |
| C | Character frequency | Produce counts in explicit output order; preserve distinctions if case sensitive. |
| C | Anagram comparison | Check exact multiset after stated normalization, not set equality. |
| C | Substring versus subsequence | Detect contiguous or ordered occurrence under separate contract. |
| C | Word/token parsing | Count and transform tokens with defined delimiter handling. |
| C | String concatenation and builders | Assemble many fragments without repeated quadratic copying where relevant. |
| C | Function parameters and returns | Write reusable helper; distinguish printing from returning. |
| C | Value vs reference/alias | Predict which caller state mutates and repair unintended modification. |
| C | Pure helper and unit test | Separate transformation from I/O, test deterministic repeated calls. |
| C | Recursion base and progress | Implement bounded recursive digit sum with terminating smaller argument. |
| C | Recursive call stack | Predict return values and stack depth, compare iterative version. |
| C | Compile-time error | Repair invalid syntax using actual compiler line/diagnostic. |
| C | Runtime error | Repair index/zero division/null error with correct guard; preserve other behavior. |
| C | Wrong answer diagnosis | Use first differing visible input/output to identify invariant violation. |
| C | Time limit diagnosis | Replace repeated nested scan with indexed lookup when justified. |
| C | Space and resource use | Avoid unnecessary copy in loop, distinguish auxiliary memory. |
| C | Complexity and constraints | Estimate loop count for dependent bounds; select appropriate implementation. |
| A | Property and edge tests | Write tests for empty/single/duplicates/extremes and invariant; no undefined input. |
| A | Refactoring and readability | Split a working program into functions without changing behavior. |

#### C language-specific models (9 model outcomes)

| Priority | Named model | Original question/task blueprint and skill discrimination |
|---|---|---|
| C | C scanf and printf | Read typed numbers and strings with safe declared width, check return count. |
| C | C pointers and addresses | Explain address, dereference, null; update via valid pointer only. |
| C | C array decay and length | Pass explicit size to function, explain sizeof distinction. |
| C | C strings and NUL | Copy/compare safe terminated strings within buffer capacity. |
| C | C structs | Model records, access fields and pass value/pointer. |
| A | C allocation and lifetime | Allocate bounded array safely, free once; do not predict undefined behavior. |
| A | C pointer arithmetic | Access within object bounds, never dereference one-past end. |
| A | C signed overflow and UB | Identify undefined code and fix; no deterministic-output quiz for UB. |
| A | C files and return status | Read bounded permitted fixture, handle open/read failure. |

#### C++ language-specific models (10 model outcomes)

| Priority | Named model | Original question/task blueprint and skill discrimination |
|---|---|---|
| C | C++ streams and getline | Consume pending newline safely when mixing formatted and line input. |
| C | std::string and vector | Use size, push_back, element access without invalid indices. |
| C | C++ reference and const reference | Compare copy and alias; avoid mutating const inputs. |
| C | STL sort and comparator | Sort records by two keys using strict weak ordering. |
| C | STL map/set and unordered forms | Select ordered vs hash collection; do not assume unspecified iteration order. |
| C | Stack queue priority_queue | Use top/front/pop correctly and test empty state. |
| A | Iterator validity | Identify invalid iterator after vector reallocation/erase and repair. |
| A | RAII and ownership | Explain scope cleanup and smart pointers with safe lifetime example. |
| A | Templates and lambdas | Write generic bounded helper and correct comparator capture. |
| A | Virtual dispatch and destructor | Explain base pointer dispatch and ownership cleanup. |

#### Java language-specific models (16 model outcomes)

| Priority | Named model | Original question/task blueprint and skill discrimination |
|---|---|---|
| C | Java boilerplate and main | Explain class, public/static/void/main and execute actual program. |
| C | Scanner token and line | Handle nextInt/nextLine trap with intentional example and fresh input. |
| C | Java primitives and casting | Distinguish int/long/double and cast before multiplication or divide. |
| C | Java String equals vs reference | Compare content correctly; show distinct equal objects. |
| C | String immutability and StringBuilder | Trace immutable concatenation, use builder for loop. |
| C | Arrays and ArrayList | Use length vs size, get/add/remove without boundary mistakes. |
| C | HashMap and HashSet | Count keys, handle duplicate/absence and output ordering explicitly. |
| C | Java ArrayDeque and priority queue | Model queue/stack and min vs max comparator. |
| C | Java constructor and static state | Differentiate per-instance fields and class-wide field. |
| C | Java overload vs override | Predict resolution and dynamic dispatch with valid signatures. |
| C | Java interface vs abstract class | Choose an abstraction and implement two substitutable objects. |
| C | Java exceptions | Handle specific checked/unchecked failure under contract, avoid catch-all misuse. |
| A | Java generics and boxing | Use typed collections and compare boxed values safely. |
| A | Java threads and synchronization | Explain race on shared counter, test supported deterministic scenario. |
| A | Java final and access controls | Distinguish immutable reference, overridable methods and visibility. |
| A | Java buffered input | Read judge-scale inputs using supported runtime and compare correctness. |

#### Python language-specific models (12 model outcomes)

| Priority | Named model | Original question/task blueprint and skill discrimination |
|---|---|---|
| C | Python parsing and indentation | Parse tokens safely, repair wrong indentation and branch. |
| C | Python range/slice | Select exact inclusive/exclusive indices, negative indexing when permitted. |
| C | Python floor division and modulo | Contrast negative division semantics with truncation language. |
| C | Python list/dict/set/tuple | Select collection by ordering, mutability, membership and duplicate handling. |
| C | Python aliases and repeated rows | Fix shared nested lists and shallow copy mutation. |
| C | Python string methods | Parse/transform without mutating immutable string. |
| C | Python functions and return | Differentiate return and print and implicit None. |
| A | Python mutable default arguments | Show repeated calls and fix state leakage. |
| A | Python sort key and stability | Sort records with stable key and deterministic tie convention. |
| A | Python comprehension and iterators | Transform a sequence without needless materializing if stream use. |
| A | Python class and methods | Explain self and instance/class attributes. |
| A | Python exception/resources | Use specific exception and context manager if permitted. |

### H3.2 Data structures and algorithms

#### Arrays and matrices, hashing, search, sorting (38 model outcomes)

| Priority | Named model | Original question/task blueprint and skill discrimination |
|---|---|---|
| C | Running sum and extrema | Return a prefix/running summary under defined output. |
| C | Move zeros stably | Move designated values to end preserving order. |
| C | Rotate array by k | Normalize k and handle empty case under policy. |
| C | Missing value in known distinct range | Recover absent value without unsafe sum overflow. |
| C | Duplicate and distinct counts | Find duplicates under explicit repeated-value rules. |
| C | Frequency map | Return counts and deterministic tie ordering. |
| C | Two-value target pair | Find valid distinct indices, duplicates and absent case. |
| A | Three-value target | Return unique triples with sorting/dedup under constraints. |
| A | Four-value target | Return unique quadruples without integer overflow. |
| C | Prefix sum queries | Answer inclusive ranges and first-index queries. |
| A | Product except self | Use prefix/suffix with zero counts, no division if forbidden. |
| A | Difference array updates | Apply inclusive updates and reconstruct, last index boundary. |
| A | Subarray sum equals target | Use prefix frequency including zero, signed inputs. |
| A | Longest consecutive values | Find sequence using set and handle duplicates. |
| A | Equilibrium index | Compare left/right totals, multiple solutions policy. |
| A | Maximum subarray | Best nonempty sum including all-negative case. |
| A | Maximum product subarray | Track min/max ending product under signed inputs. |
| A | Circular max subarray | Compare wrapped vs regular, avoid empty complement. |
| C | Sorted two pointers | Find pair on sorted data; justify movement. |
| C | Sorted unique compaction | Return logical length and modified prefix correctly. |
| A | Container area | Use limiting height and pointer invariant, compare brute. |
| A | Partition by predicate | Group values with specified stability requirement. |
| C | Matrix search basic | Find target under explicitly sorted row/whole matrix conditions. |
| A | Spiral traversal | Return every cell once on narrow/rectangular grids. |
| A | Matrix rotate in place | Rotate square matrix and test orientation. |
| A | 2D prefix rectangles | Answer rectangle sum queries with boundaries. |
| C | Binary search membership | Return found/absent, empty and singleton. |
| C | First and last occurrence | Find boundary with duplicate values. |
| C | Lower/upper bound | Return insertion index and distinguish strictness. |
| A | Rotated sorted search | Handle declared duplicate policy, sorted half invariant. |
| A | Peak finding | Return any qualifying index under stated boundary rule. |
| A | Binary search on answer | Find smallest feasible capacity for bounded partition constraint. |
| C | Insertion sort | Maintain sorted prefix and preserve equal-key order. |
| C | Selection/bubble sort | Compare passes and cost, validate state. |
| A | Merge sort | Merge ordered halves, stable equal keys. |
| A | Quick sort partition | Choose pivot and compare worst-case scenarios, duplicates. |
| A | Counting sort | Use only bounded value range, offset signed keys. |
| A | Radix sorting extension | Use stable digit pass under explicit key model. |

#### Strings, windows and intervals (19 model outcomes)

| Priority | Named model | Original question/task blueprint and skill discrimination |
|---|---|---|
| C | Fixed-size window sum | Update incoming/outgoing values, cover last window. |
| C | Fixed-window frequency | Count matching multiset windows without recalculating. |
| A | Longest distinct substring | Track last positions or counts, no stale duplicate. |
| A | At-most-k distinct substring | Maintain count invariant and shrink condition. |
| A | Minimum covering window | Use required counts, not only set membership. |
| A | Shortest nonnegative threshold window | Only use monotonic reasoning with valid nonnegative input. |
| A | Signed shortest/sum windows | Explain negative-value counterexample; choose appropriate algorithm. |
| C | Anagram groups | Canonical frequency/key and output order. |
| A | Longest common prefix | Compare shortest boundary and empty list contract. |
| A | String compression | Produce run-length groups, multi-digit counts. |
| A | Palindrome expand center | Handle odd/even centers and tie rule. |
| A | Pattern matching with overlaps | Return all matching positions, naive compared to optimized. |
| E | KMP prefix function | Fallback with prefix lengths; verify overlapping matches. |
| E | Rolling hash search | Validate candidate matches, avoid collision claim. |
| C | Merge intervals | Sort by start and join under explicit endpoint convention. |
| A | Insert interval | Update sorted nonoverlapping list preserving unaffected intervals. |
| A | Interval intersection | Two sorted lists with open/closed boundaries. |
| A | Minimum meeting resources | Sweep events with defined ties. |
| A | Activity selection | Choose compatible tasks with exchange reasoning. |

#### Linked lists, stacks, queues and heaps (22 model outcomes)

| Priority | Named model | Original question/task blueprint and skill discrimination |
|---|---|---|
| C | Linked list traversal and insert | Preserve links and update head/tail under contract. |
| C | Delete node | Handle head, tail and absent elements. |
| C | Reverse linked list | Save next pointer before rewire; test singleton. |
| C | Middle and kth from end | Use two pointers with explicit even/k policy. |
| A | Cycle detection and entry | Use identity, prove meeting, handle self-loop. |
| A | Merge sorted linked lists | Preserve node identity and sorted sequence. |
| A | Intersection by identity | Do not conflate equal values with shared node. |
| A | Reorder or partition list | Keep specified stability and avoid accidental cycle. |
| C | Balanced delimiter stack | Match nested pairs and reject premature closure. |
| C | Postfix evaluation | Use correct operand order, valid token contract. |
| A | Infix precedence and conversion | Use specified associativity and parentheses. |
| A | Minimum stack | Support duplicate minima after pop. |
| A | Next greater/smaller | Monotonic stack, strict/non-strict comparison declared. |
| A | Stock span/daily wait | Store indices and handle equal values. |
| A | Largest histogram rectangle | Compute correct width and flush stack. |
| C | Queue FIFO and circular buffer | Wrap indices, distinguish full/empty. |
| A | Queue using stacks | Preserve amortized ordering, empty cases. |
| A | Sliding maximum deque | Expire by index and maintain decreasing values. |
| C | Heap top-k and kth selection | Maintain bounded heap and valid k. |
| A | Merge k sorted streams | Heap entries tagged with source, empty streams. |
| A | Running median | Rebalance heaps, handle even count safely. |
| A | Task priority scheduling | Process priorities/ties with stable declared behavior. |

#### Trees and graphs (28 model outcomes)

| Priority | Named model | Original question/task blueprint and skill discrimination |
|---|---|---|
| C | Binary tree traversals | Pre/in/post-order, null and skewed shapes. |
| C | Level order | Queue by depth and empty root. |
| C | Tree height and depth | Use declared edge/node convention. |
| A | Diameter | Combine two subtree heights and track global max. |
| A | Balanced tree check | Compute height and balance once per node. |
| C | BST search and insert | Respect left/right range and duplicate policy. |
| A | BST validation | Use full ancestor bounds, not only children. |
| A | BST kth order and successor | Use inorder and correct k. |
| A | BST deletion | Handle leaf/one/two children with invariant. |
| A | Lowest common ancestor | Respect node identity/existence contract. |
| A | Root-leaf and arbitrary path sums | Distinguish different path definitions. |
| A | Serialize and deserialize | Preserve null markers and roundtrip structure. |
| E | Trie prefix and end marker | Distinguish whole word and prefix; delete safely. |
| C | Graph representations | Build adjacency list from declared direction/weights. |
| C | BFS and DFS traversal | Visit components, mark consistently, allow valid order. |
| C | Connected components | Include isolated vertices and disjoint components. |
| C | Grid flood fill and islands | Use 4/8-neighbor contract, rectangular rows. |
| A | Unweighted shortest path | Use BFS and reconstruct path when needed. |
| A | Multi-source BFS | Initialize all sources and track unreachable cells. |
| A | Cycle directed vs undirected | Use recursion state or parent rules appropriate to graph. |
| A | Topological order | Kahn/DFS, verify any order satisfies every edge. |
| A | Bipartite coloring | Check all components and odd cycle. |
| A | Disjoint set union | Find representative with compression and safe repeated union. |
| A | Dijkstra | Nonnegative weights; skip stale entries and define unreachable. |
| E | Bellman-Ford | Relax and detect reachable negative cycle, avoid infinity overflow. |
| E | Floyd-Warshall | Compute all-pairs under allowed bounds and cycle policy. |
| E | Minimum spanning tree | Kruskal/Prim, forest on disconnected graph when required. |
| E | SCC, bridges and articulation | Select actual connectivity model, test multiedges if allowed. |

#### Recursion, greedy, dynamic programming, advanced and mixed (30 model outcomes)

| Priority | Named model | Original question/task blueprint and skill discrimination |
|---|---|---|
| C | Subsets | Generate unique allowed subsets including empty. |
| A | Permutations | Backtrack and handle repeated values via choice rules. |
| A | Combinations with constraints | Prune only if no valid completion. |
| A | Combination sum | Clarify reuse/positive conditions and output uniqueness. |
| A | Grid backtracking | Maintain visited/undo, bounded board. |
| E | N-queens / constrained assignment | Maintain row/column/diagonal conditions and verify solutions. |
| A | Greedy interval/resource selection | Prove exchange or show counterexample. |
| A | Fractional vs zero-one choice | Recognize divisible versus indivisible resources. |
| C | DP memo vs tabulation | Define state and base, compare recursion count. |
| A | Climb steps | Count under permitted increments and bounds. |
| A | Nonadjacent optimal sum | Include negative/empty selection convention. |
| A | Coin minimum | Handle unreachable sum and allowed reuse. |
| A | Coin combinations | Distinguish permutations by loop order. |
| A | 0/1 knapsack | Do not reuse item; capacity and value bounds. |
| A | Subset sum and equal partition | Verify allowed nonnegative state range. |
| A | Longest increasing subsequence | Strict vs nondecreasing, optional reconstruction. |
| A | Grid unique paths/blocked cells | Correct start/end obstacles and overflow policy. |
| A | Minimum cost path | Use movement and cost conditions to define recurrence. |
| A | LCS vs common substring | Separate state meanings and output contract. |
| A | Edit distance | Define insertion/deletion/substitution costs. |
| A | Palindrome DP | Use interval length dependencies. |
| E | Interval DP / matrix chain | Define split and base; cost overflow. |
| E | Tree/DAG DP | Process children/dependencies safely. |
| E | Bitmask state DP | Bound exponential state by constraints. |
| E | Fenwick tree | Point update/prefix range sum indexed correctly. |
| E | Segment tree | Point/range queries with identity and updates. |
| E | Lazy propagation | Push pending updates only as required and test overlapping ranges. |
| E | Binary lifting / advanced queries | Precompute ancestor table and validate depth limits. |
| A | Mixed OA model selection | Unlabeled problem requiring evidence-based algorithm choice and constraints. |
| A | Live coding explanation | State invariant, code, test boundary and compare alternative complexity without solution reveal. |

### H3.3 Logical reasoning and cognitive ability

#### Patterns, coding, analogy and attention (17 model outcomes)

| Priority | Named model | Original question/task blueprint and skill discrimination |
|---|---|---|
| C | Arithmetic number series | Find next term using justified constant difference; distractor changes one sign. |
| C | Multiplicative series | Complete sequence with consistent ratio under sufficient clues. |
| C | Alternating number series | Separate odd/even tracks and check both. |
| A | Difference of differences | Infer second-level pattern with enough terms. |
| A | Powers and mixed series | Select square/cube or composite rule uniquely among options. |
| C | Missing or wrong term | Identify one term violating explicit narrow rule. |
| C | Alphabet positions | Map letter to index and back including wrap. |
| C | Alphabet skip and reversal | Trace increasing/decreasing step, avoid off-by-one. |
| A | Alphanumeric interleaving | Track simultaneous letter and numeric rules. |
| C | Semantic analogy | Choose matching relationship, not superficial association. |
| C | Numeric analogy | Apply relation consistently to new pair. |
| C | Odd one out | Use uniquely stated classification attribute; reject ambiguity. |
| C | Symbol substitution | Decode mapping from sufficient examples. |
| A | Shift/reversal coding | Invert defined transformation and verify both directions. |
| A | Word-code matching | Derive mapping from overlapping evidence and detect nonunique code. |
| C | Record matching | Find discrepancy in grouped reference codes, preserve position. |
| A | Input/output transformation | Predict stage of constrained reordering and verify transformation. |

#### Directions, relationships, ordering and arrangements (18 model outcomes)

| Priority | Named model | Original question/task blueprint and skill discrimination |
|---|---|---|
| C | Direction after turns | Use facing-relative left/right from starting direction. |
| C | Displacement versus total distance | Plot route and shortest straight-line distance. |
| A | Grid movement and constrained paths | Determine feasible route respecting blockages. |
| C | Family relation direct | Trace stated parent/sibling relation without invented gender. |
| A | Multigeneration family relation | Resolve relation across branches with unknown flag. |
| C | Rank from two ends | Compute total or position without double counting. |
| A | Ordering with ties and gaps | Determine forced relative order or possible range. |
| C | Linear seating facing same way | Place candidates from adjacency and offset evidence. |
| A | Linear seating opposite facing | Resolve left/right from person's viewpoint. |
| A | Two rows facing | Match seats across rows with declared direction. |
| A | Circular seating inward | Use rotational equivalence and adjacency. |
| A | Circular seating outward | Reverse orientation where appropriate. |
| A | Floor and stack arrangement | Place items ordered by floors with distance constraints. |
| A | Multi-attribute grid | Resolve color/role/person assignments with one-to-one constraints. |
| A | Days and schedule puzzle | Allocate shifts honoring precedences and capacity. |
| A | Group selection rules | Choose team meeting minimum/maximum and exclusions. |
| A | Conditional allocation | Test if-then implications over candidate selections. |
| A | Combined arrangement transfer | Solve independently authored mixed puzzle; verify query uniqueness even if full solution not unique. |

#### Deduction, arguments, sufficiency, decisions (16 model outcomes)

| Priority | Named model | Original question/task blueprint and skill discrimination |
|---|---|---|
| C | All/some/no syllogism | Draw set countermodel; no unsupported existence assumptions. |
| A | Multiple categorical premises | Combine relations and select must-follow versus possible. |
| C | AND OR NOT statements | Evaluate truth under provided facts. |
| C | If/only if | Distinguish necessary and sufficient conditions. |
| A | Contrapositive and converse | Find logically equivalent statement; counterexample to converse. |
| A | Quantifier negation | Negate all/some/none without shifting scope incorrectly. |
| C | Statement and conclusion | Choose supported inference, not outside knowledge. |
| A | Statement and assumption | Identify premise needed for argument. |
| A | Strengthen and weaken | Choose evidence affecting inference, not restatement. |
| A | Cause and effect | Distinguish causal claim from association and alternative explanation. |
| A | Course of action | Evaluate explicit rule/objective, not subjective preference pretending unique key. |
| A | Assertion and reason | Separate truth of statements and whether reason explains assertion. |
| A | Data sufficiency individual statements | Test statement A/B separately, construct countermodels. |
| A | Data sufficiency combined | Decide whether together determine requested answer. |
| A | Eligibility and exception rules | Apply ordered predicates and exceptions. |
| A | Truth/falsehood constraints | Check consistency using exhaustive tiny assignment, avoid ambiguous language. |

#### Visual/spatial and time reasoning (16 model outcomes)

| Priority | Named model | Original question/task blueprint and skill discrimination |
|---|---|---|
| C | Shape rotation sequence | Track rotation angle without confusing reflection. |
| C | Shape count/position sequence | Identify independent attribute change. |
| A | Mirror and water reflection | Reflect on specified axis with labeled orientation. |
| A | Figure matrix rule | Validate row/column operations and unique target. |
| A | Overlay/intersection/XOR figure | Count or combine shape layers under explicit rule. |
| A | Paper folding and hole punching | Reflect hole coordinates across folds in reverse order. |
| A | Paper cutting | Compute kept shape after unfolding with stated cuts. |
| A | Cube net and opposite faces | Fold virtual net, reject incompatible edges. |
| A | Dice rotations | Match face adjacency and orientation, don't assume standard numbering. |
| A | Painted cubes | Count interior/edge/corner cells under explicit dimensions. |
| A | Spatial orientation and paths | Rotate labeled solid or traverse grid with accessible text alternate. |
| C | Calendar day offset | Use modular seven day steps from stated date. |
| A | Leap year and calendar repetitions | Apply stated Gregorian rules and boundary dates. |
| A | Clock hand angle | Compute both moving hands and smaller angle. |
| A | Clock rates | Compare gain/loss and elapsed time with stated assumptions. |
| A | Timed mixed cognitive set | Choose among distinct pattern/logic tasks under declared rules; no copied vendor game. |

### H3.4 Verbal ability and communication

#### Grammar, usage and sentence correction (30 model outcomes)

| Priority | Named model | Original question/task blueprint and skill discrimination |
|---|---|---|
| C | Subject and predicate | Identify main subject despite modifying phrase. |
| C | Sentence fragment and run-on | Choose complete correction preserving meaning. |
| C | Subject-verb agreement simple | Match singular/plural head to verb. |
| C | Agreement with intervening clause | Ignore distractor noun near verb. |
| A | Agreement coordinated/either-neither | Apply explicit conventional grammar with dialect cases handled. |
| C | Simple tense | Choose past/present/future based on stated timeline. |
| C | Progressive vs simple | Distinguish ongoing and habitual action. |
| A | Perfect aspect and sequencing | Choose prior event relation from new narrative. |
| A | Tense consistency | Repair timeline shift preserving meaning. |
| C | Articles a/an/the | Use sound and specificity under context. |
| C | Countable and mass nouns | Choose much/many/fewer/less where appropriate. |
| A | Determiners and quantifiers | Distinguish each/every/some/any and scope. |
| C | Prepositions time/place | Choose context-appropriate relation. |
| A | Dependent prepositions and collocations | Choose natural phrase in new context. |
| C | Pronoun case and agreement | Select subject/object form and antecedent. |
| A | Ambiguous pronoun reference | Rewrite to clarify referent. |
| A | Relative clauses | Select relative pronoun/commas under meaning. |
| C | Adjective vs adverb | Modify correct word and preserve meaning. |
| A | Misplaced/dangling modifiers | Repair unintended subject/referral. |
| A | Parallelism | Align coordinated items by grammatical function. |
| A | Comparison and degree | Compare like entities, remove double comparison. |
| C | Conjunctions and transitions | Choose cause, contrast, sequence or addition. |
| A | Conditional sentences | Match real, hypothetical or past counterfactual. |
| A | Modals and obligation | Distinguish permission, possibility and required action. |
| A | Active/passive voice | Transform preserving agent and object meaning. |
| A | Reported speech | Change reference according to stated time/position, not blindly. |
| C | Punctuation and sentence boundaries | Fix comma splice or ambiguity. |
| C | Word form and inflection | Choose noun/verb/adjective form from syntax. |
| C | Error detection/no error | Correct uniquely flawed sentence; include no-error cases. |
| A | Sentence improvement and concision | Choose clearer correct wording retaining all material facts. |

#### Vocabulary, discourse and reading (23 model outcomes)

| Priority | Named model | Original question/task blueprint and skill discrimination |
|---|---|---|
| C | Synonyms in context | Select matching sense in original sentence. |
| C | Antonyms in context | Choose opposite sense specific to meaning. |
| C | Common confusing words | Select affect/effect-type usage in new context, avoid ambiguous dialect. |
| A | Roots and word formation | Infer meaning/role from prefix/suffix plus text. |
| A | Idioms and phrasal verbs | Match meaning and register without literal misread. |
| A | Collocations | Select natural phrase based on context. |
| C | Single blank completion | Use grammar and semantic clues together. |
| A | Multiple blanks and cloze | Maintain local and global coherence. |
| C | Sentence arrangement | Order original sentences by logical links and antecedents. |
| A | Paragraph insertion | Locate sentence position from discourse cues. |
| A | Odd sentence and topic consistency | Choose sentence outside central theme with reviewed unique key. |
| C | Reading direct detail | Locate explicitly stated fact in unseen passage. |
| C | Paraphrase recognition | Match meaning despite different surface wording. |
| C | Main idea and title | Choose whole-passage scope rather than vivid detail. |
| A | Summary and synthesis | Separate central claim from example or extra claim. |
| C | Reading inference | Choose warranted unstated conclusion, evidence-backed. |
| A | Author purpose and tone | Infer textual function without guessing psychology. |
| A | Vocabulary from passage | Infer word sense using context. |
| A | Paragraph function | Identify example, contrast, claim, explanation in whole argument. |
| A | Critical verbal reasoning | Differentiate claim, support, assumption and counterevidence. |
| A | Two passages comparisons | Compare stated viewpoints without mixing evidence. |
| A | Chart plus passage | Select supported interpretation across two sources. |
| A | Timed reading and editing | Unseen passage and grammar items with accuracy-first pacing. |

#### Workplace communication and interview English (10 model outcomes)

| Priority | Named model | Original question/task blueprint and skill discrimination |
|---|---|---|
| C | Professional email purpose | Write original concise request with subject, context and action; rubric. |
| C | Status update and escalation | State issue, impact, evidence and next step. |
| A | Business communication editing | Select polite, precise wording for stated audience. |
| A | Written response / short essay | Structured claim and evidence; reviewed rubric not automatic authoritative score. |
| A | Listening comprehension | Answer factual question from original accessible audio/transcript according to construct. |
| A | Reading aloud and pronunciation | Practice original text with feedback only unless validated scorer; no accent discrimination. |
| A | Spoken explanation and clarification | Explain a familiar procedure and ask for missing constraint; rubric. |
| A | Conversation comprehension | Identify requested action and follow-up in original dialogue. |
| A | Self introduction | Explain truthful skills/project/goal succinctly. |
| A | Technical explanation | Explain chosen algorithm or bug to nonexpert then technical listener. |

### H3.5 SQL and database management

#### SQL query construction and outputs (32 model outcomes)

| Priority | Named model | Original question/task blueprint and skill discrimination |
|---|---|---|
| C | Select and aliases | Return specified projections with explicit column names. |
| C | Where and logical filtering | Filter by range and combined conditions; exact endpoints. |
| C | Distinct versus duplicates | Return distinct values only if asked. |
| C | Order by and tie-break | Produce stable required order; no assumed physical order. |
| C | Limit/top and offset | Select bounded results with explicit order and dialect. |
| C | NULL versus empty | Use IS NULL and three-valued logic, not equality. |
| C | LIKE and pattern filtering | Match declared case/dialect and escaping. |
| C | Arithmetic and string expressions | Compute column with explicit null and precision rules. |
| C | Count rows versus count column | Use fixture containing null/duplicates. |
| C | Sum average min max | Calculate aggregate including explicit empty set policy. |
| C | Group by | Return one row per key; weighted aggregation correct. |
| C | HAVING vs WHERE | Distinguish row filter and group filter. |
| C | Conditional aggregate | Count or sum by predicate with empty/null semantics. |
| C | Inner join | Return matching records across schema, duplicates expected. |
| C | Left join | Preserve unmatched left rows and null right fields. |
| A | Right/full outer joins | Use supported dialect; test unmatched on both sides. |
| C | Join multiplicity | Predict many-to-many duplicate cardinality; fix unwanted fanout. |
| A | ON vs WHERE after outer join | Keep optional rows under correct filter placement. |
| A | Self join | Relate parent/employee record with null manager. |
| A | Multiple joins | Compute report across three related tables without double count. |
| A | Existence and anti-join | Use EXISTS/NOT EXISTS; handle null trap with NOT IN. |
| A | Scalar and correlated subqueries | Return correct result cardinality and duplicate constraints. |
| A | Second distinct highest value | Define tie and missing result; test duplicate top salary. |
| A | Nth ranked value | Separate distinct rank vs row number. |
| A | Union/all/intersect/except | Correct bag/set semantics and column compatibility. |
| A | CTE and decomposition | Break aggregate query into checked logical stages. |
| A | Row number, rank, dense rank | Predict ties and partition ordering. |
| A | Running sum/window frame | Specify frame/ordering and peer ties. |
| A | LAG/LEAD | Compare prior row in partition with missing boundary. |
| A | Date/time and grouping | Use explicit timezone/dialect and period boundaries. |
| A | Insert/update/delete | Modify isolated fixture, check unintended untouched rows. |
| A | Upsert and constraints | Handle existing keys atomically in supported dialect. |

#### DBMS interview and systems reasoning (16 model outcomes)

| Priority | Named model | Original question/task blueprint and skill discrimination |
|---|---|---|
| C | Primary candidate and foreign keys | Identify valid keys and enforce referential integrity in new schema. |
| C | Unique, null and check constraints | Predict accepted/rejected row using dialect rules. |
| C | One-to-many and many-to-many | Create junction table and cardinality constraints. |
| C | Normalization and anomalies | Identify duplicate facts and update/delete anomaly. |
| A | Functional dependencies and 1NF/2NF/3NF | Decompose concrete schema and explain preserved dependencies. |
| A | BCNF and lossless decomposition | Check key condition with focused examples. |
| C | ACID | Match transaction guarantees to observed failure. |
| A | Transaction commit/rollback | Predict rows after rollback and commit. |
| A | Isolation anomalies | Trace two transactions and differentiate dirty/lost/nonrepeatable/phantom. |
| A | Deadlock/locking concept | Construct wait-for cycle and discuss safe handling. |
| A | Index basics | Compare query workload and write overhead, not always faster. |
| A | Composite index and query plan | Explain leading-column filter/selectivity from actual plan where possible. |
| A | Delete/truncate/drop distinction | Compare structure/data behavior and transaction semantics by DB version. |
| A | SQL vs NoSQL | Choose model based on concrete access/integrity needs, no universal winner. |
| A | Views and stored procedure concepts | Explain query abstraction, permissions and tradeoffs. |
| A | Migration and backup basics | Explain reversible schema change and restore validation. |

### H3.6 CS core, OOP, software and project rounds

#### OOP and language-neutral concepts (15 model outcomes)

| Priority | Named model | Original question/task blueprint and skill discrimination |
|---|---|---|
| C | Class vs object | Model two instances with different state and class behavior. |
| C | Encapsulation | Enforce invariant via methods rather than public mutation. |
| C | Abstraction | Expose interface and hide implementation details. |
| C | Inheritance | Explain valid is-a relation versus unsuitable reuse. |
| C | Polymorphism | Choose behavior through interface or base reference. |
| C | Composition vs inheritance | Design owned relationship with substitutable components. |
| C | Constructor and initialization | Predict initial state and validate invalid values. |
| C | Static vs instance | Trace shared and individual state. |
| C | Overload vs override | Explain compile-time selection and runtime dynamic dispatch where supported. |
| A | Access modifiers | Choose visibility based on contract and language. |
| A | Abstract class versus interface | Choose based on state/default behavior and language. |
| A | Immutability and equality | Model value comparison and mutable object references. |
| A | Exception design | Choose recoverable handling vs propagate with safe context. |
| A | SOLID basics and cohesion | Refactor small responsibility split without unnecessary patterns. |
| A | Dependency injection and testability | Replace dependency with a test double through interface. |

#### Operating systems and computer architecture (16 model outcomes)

| Priority | Named model | Original question/task blueprint and skill discrimination |
|---|---|---|
| C | Process vs thread | Compare address space and shared state. |
| C | Scheduling terminology | Calculate turnaround and waiting under specified arrival/burst. |
| A | FCFS and SJF | Trace Gantt chart with tie and preemption policy. |
| A | Round robin | Trace queue, quantum and arriving tasks. |
| A | Priority scheduling and starvation | Compare priorities and aging policy. |
| C | Stack vs heap conceptual memory | Trace function frames and object lifetime, avoid language-independent guarantees. |
| C | Virtual memory and paging | Translate page/offset and detect page fault. |
| A | FIFO/LRU page replacement | Count faults for new reference sequence. |
| A | Fragmentation and allocation | Compare internal/external under defined model. |
| C | Race condition and critical section | Trace interleaved read-modify-write. |
| A | Mutex vs semaphore | Choose synchronization for exclusive access or capacity. |
| A | Deadlock conditions | Identify resource cycle and prevention. |
| A | Producer-consumer | Reason bounded buffer safety and progress. |
| A | Files/descriptors and buffering | Explain lifecycle and flush/durability distinction. |
| C | Binary/hex and representation | Convert finite width and signed values under stated encoding. |
| A | CPU registers and memory hierarchy | Explain locality and cache misses at concept level. |

#### Computer networks, web, cloud and security (18 model outcomes)

| Priority | Named model | Original question/task blueprint and skill discrimination |
|---|---|---|
| C | OSI/TCP-IP layers | Map request components to networking responsibilities. |
| C | IP vs MAC vs port | Explain addressing at host/link/application endpoint. |
| C | TCP vs UDP | Select transport for requirements, reliability/ordering distinction. |
| C | DNS resolution concept | Trace domain lookup before connection. |
| C | HTTP methods and status codes | Choose appropriate method/status for simple API scenario. |
| C | HTTP vs HTTPS | Distinguish protected transport from app authorization. |
| A | Subnet basics | Calculate usable range with explicitly stated IPv4 convention. |
| A | TCP connection and reliability | Explain retransmission and order conceptually. |
| A | Client-server request lifecycle | Trace DNS/connect/request/response/cache. |
| A | REST, JSON and API validation | Use bounded request schema, errors and pagination. |
| A | Caching and invalidation | Identify stale data and owner-scoped response. |
| A | Authentication vs authorization | Reject unauthorized actor with valid login. |
| A | Hashing, encryption and salting | Different purposes, no insecure password handling. |
| A | Injection and XSS prevention | Review safe local toy code; parameterize/escape according to boundary. |
| A | Cloud service models | Distinguish IaaS/PaaS/SaaS and deployment responsibilities. |
| A | Containers vs VMs | Explain isolation and reproducibility without unsupported guarantee. |
| A | Availability, queues and retries | Design bounded retry with idempotency and backpressure. |
| A | System design tradeoffs | Estimate workload, select storage/cache and discuss failure modes. |

#### Software engineering, Git, projects and professional interview (22 model outcomes)

| Priority | Named model | Original question/task blueprint and skill discrimination |
|---|---|---|
| C | SDLC stages | Describe requirements through maintenance with example. |
| C | Agile and iteration | Explain backlog, feedback and incremental delivery. |
| C | Unit vs integration vs E2E tests | Choose appropriate test at boundary and provide example. |
| C | Git working tree commit branch | Interpret change/commit/branch state. |
| A | Merge conflict and revert | Resolve sample conflict, revert safely rather than rewriting shared history. |
| A | CI and regression gates | Explain why build success not feature correctness. |
| A | Debugging and logs | Reproduce bug, isolate cause, verify minimal fix with test. |
| A | Code review and complexity | Review bounded function for correctness/readability/resource use. |
| A | API/database project defense | Explain actual project data flow, schema and error path. |
| A | Testing and deployment project defense | Explain actual checks and deployment limitations; no fabricated metrics. |
| A | System diagram project defense | Trace request to database, justify design choice. |
| A | Project extension task | Implement original bounded change under test, articulate tradeoffs. |
| C | Resume verification and introduction | Summarize real evidence and claimed skills with follow-up. |
| C | Strengths and growth areas | Give specific honest examples without canned claims. |
| C | Teamwork and conflict | Explain own actions and outcome from genuine experience. |
| C | Failure and learning | Use STAR-like structure with actual evidence and lessons. |
| A | Behavioral ownership and deadlines | Prioritize commitments and explain tradeoff without inventing success. |
| A | Situational judgment | Choose best response according to explicit criteria, subjective rubric when needed. |
| A | Role motivation and company research | Use verified role information, ask thoughtful question. |
| A | Interview problem-solving communication | Clarify requirements, narrate approach, test, accept correction. |
| A | Technical cross-question follow-up | Respond to unfamiliar variant after initial concept answer. |
| A | Mock interview with human/rubric review | Separate factual checks, coding evidence, communication and unvalidated self-assessment. |


## H4. Original question-design examples and 1 visible / 2 hidden contract

The H3 ledger is a question blueprint for every named outcome. Below are concrete original draft examples (not actual company questions, not canonical bank entries, not independent assessment supply because disclosed in this PRD). Candidate authors must write genuinely different fresh tasks for independent encounters; only release after independent reference verification and review under AGENTS. Do not publish hidden input or expected output in docs, build bundles, visual model, browser runtime packages, logs, or student-facing endpoints. Example answers shown here are illustrative, not leaked private keys.

| Target model / placement relevance | Original task prompt (formative draft) | Single public example, if executable | Private validation scenario categories (not actual hidden test values) |
|---|---|---|---|
| Input parsing and integer types (all standard coding screens) | Read n nonnegative shipment weights (n≥1), return total in integer type able to represent 10^14; accept arbitrary token whitespace. n≤100000, each weight≤10^9. | 3 followed by 4 11 8 → 23 | irregular whitespace/single weight; upper-bound sum/large input. |
| Branch and percentage integration (core) | Given integer package mass and upper accepted limit, return ACCEPT if mass≤limit, REJECT otherwise; nonnegative. | 7 7 → ACCEPT | exact adjacent below/above conditions; zero/large value. |
| Loop/nested pair model (entry→DSA) | Input n and n integers, report count of index pairs i<j with distinct values; n≤1000. | 4; 2 3 2 7 → 5 | last-index pair omissions and all equal; negative/single edge per contract. |
| Character frequency (reported array/string screen family) | Input a nonempty lowercase ASCII label, return most frequent character, ties choose alphabetically earliest. Length ≤100000. | cabbcaac → a | ties and single-character set; long repeated/mixed string. |
| Stable array compaction (entry coding) | Read n values, move zeros to end retaining nonzero order, output sequence; n≥1. | 6; 0 4 0 −3 2 0 → 4 −3 2 0 0 0 | all zeros/no zeros; signed and repeated values at scale. |
| Prefix sums (DSA standard) | Read n signed hourly changes and q inclusive 0-based ranges, return each inclusive sum; n,q≤100000, abs(value)≤10^9. | values [2,−1,5,3], query [1,3] → 7 | first/last/single ranges and negatives; high-volume/overflow. |
| Sliding windows (standard→specialist) | Given nonnegative ticket counts and positive k≤n, find earliest k-day interval with greatest total, return 0-based start and sum. n≤100000. | [1,4,2,5], k=2 → 2 7 | ties and k=1/n; large count values and performance. |
| Graph traversal (specialist) | Given rectangular passable/blocked grid and two passable coordinates, return minimum orthogonal moves or −1 if impossible; max 500×500. | grid rows "..." and ".#.", start (0,0), end (1,2) → 3 | unreachable/identical start; narrow or large grid with frontier stress. |
| DP state (specialist) | Given positive task rewards in sequence, choose nonadjacent tasks to maximize sum; zero tasks allowed, n≤100000. | [5,1,6,2] → 11 | short/boundary and nonuniform reward; large repeated/overflow case. |
| SQL join and grouping (cluster/analyst) | Given Customers(id,name) and Orders(id,customer_id,amount), output every customer ID and count of matching orders, sorted ID; zero for no orders. IDs unique, customer_id nullable. | customers 1,2; two orders of customer 1 → (1,2),(2,0) | unmatched/null foreign relation fixture; repeated customer orders and count-vs-null trap. |
| SQL distinct ranking (technical interview) | In Scores(person_id,points), output second highest distinct non-null score or NULL if absent. | values 9,9,4,2 → 4 | fewer than two distinct values; ties/nulls and signed scores. |
| Logic (cognitive) | Four labeled tasks occupy distinct slots. Give sufficient original clues for an exact query, then ask which slot must host a specified task. | Not executable student code; one interactive worked example whose clues are separately reviewed. | Exhaustive model check of answer uniqueness and independent fresh arrangement with different clues; preserve private answers. |
| Verbal (screening) | Draft original short workplace passage with a qualified claim (e.g. limited pilot evidence); ask which inference is warranted without extrapolation. | One unrelated worked passage for explanation; independent passage unannotated. | Independently reviewed key with evidence spans and plausible invalid inference; fresh parallel passage and explicit ambiguity checks. |
| OOP/OS/network/DB technical follow-up | Given toy order model with shared state, ask whether two instances share field state; trace an interleaving or SQL relation if relevant. | Reviewed visible conceptual trace, supported runnable snippet if coding. | New scenario requiring distinct causal reasoning, independent rubric/key; verify actual language and runtime if executable. |
| Interview coding defense | After an independently solved fresh problem ask student to explain contract, invariant, runtime complexity and one edge-case test. | Public generic example of explanation only, not answer to live task. | Follow-up fresh condition and tradeoff, separately reviewed rubric; not an invented authoritative LLM interview score. |

**Executable question policy (applies to coding fundamentals, pseudocode execution when deterministic, DSA, SQL tasks, executable compiler/repair/debug and authorized web functional exercises):** minimum **3 distinct checked test cases** per released executable item: exactly one designated visible sample case available to learner, and at least two distinct protected hidden tests at the authoritative judge. Hidden A targets a discriminating edge/boundary/known misconception, hidden B targets meaningful generalization, alternate structure or adversarial scale. Both are separately reviewed, not the sample with trivial value rename. Output, comparator (exact/order-independent only when specified, reviewed tolerance), language/dialect/runtime, constraints, seeds if generated offline, reference versions and checksums kept under existing protected grading contract. If legitimate correctness requires more than two hidden cases (many DSA/SQL/edge/scale tasks do), add protected checks or deterministic property/differential regressions; learner still sees only one designated sample and a transparent aggregate verdict. Three passing cases by themselves never prove unrestricted correctness. No hardcoded sample answer, client-side award, or exposing actual hidden input via error/trace. Browser Run uses public example or custom input for formative work; Submit uses authoritative independent judge. Honest statuses compile error, runtime error, wrong answer, timeout, resource/policy refusal, infrastructure fault, pass. Private tests not shipped to browser: no official grading solely via downloaded local tests. Server stores versioned score and evidence after valid authenticated encounter; rate/quota/cancel rules as PRD. Per supported language actual reference execution and parity, and independent tests for wrong variants, required before release; if unsupported mark blocked, not simulate pass. SQL use isolated per-case fixtures and semantic result comparator; never execute dangerous live DB writes. Pseudocode static MCQ is not executable unless semantics explicitly defined (undefined C/C++ behavior not output question).

**Non-executable questions:** don't force fake compiler cases onto grammar, logical, factual interview or HR. Each model uses one worked visible example, at least two separately reviewed unseen question families (independent and retest), plus later retrieval family under G/F rules. Each standalone objective item has trusted private key, rationale, distractor/ambiguity validation; logical unique queried answer via reviewed proof or bounded enumeration; reading passage evidence; numeric exact/tolerance definition. For open-ended communication/project/interview, transparent human-review or validated scoring rubric with at least three explicit criteria; formative self/rubric feedback only when authoritative scorer unavailable. No independent authoritative mastery claim for subjective answer based on unvalidated AI, personality or fluency inference. Independence is about no coaching/exposure and real grading, not three arbitrary test-case labels. A module always reserves actual eligible independent assessment; missing supply blocks release/mastery path.

## H5. Per-module independent behavior, one implementation per engine

User asks each module to have its own learning/assessment/diagnosis/repair capability. **Independent module contract, shared canonical engines:** every released module is independently loadable, resumable, teachable, assessable, diagnosable, repairable and retestable by explicit data/profile and routes owned by common engines; no per-module forked assessment or intelligence implementations, no bespoke TSX for each question. Domain plugins supply typed behavior only where modality differs; common canonical state/evidence API stays authoritative. Orchestrator uses deterministic rules, no external model calls needed. Each module binds a meaningful actionable outcome, an input/constraint contract, prerequisite and transferable objective, semantic scene/playback, exercise variants and review/independent question pool. Connect upstream/downstream across models, e.g. input parse → arrays → frequency → hashing → window; OOP → language dispatch → code trace → interview; SQL null → outer join → group cardinality → report query; reading qualifier → argument scope → logic conclusion. If multiple outcomes in a module, assess each explicitly and do not confer unearned credit.

| Engine contract | Required per-module specification, actual runtime evidence |
|---|---|
| Independent learning | Module version, outcomes, prerequisites, model conditions, seven-beat plan and revision/mind-map, visual primitive with semantic inputs, manipulation, prediction, build, break/counterexample, transfer. Learner can start or resume exact valid state from anywhere eligible. A worked example and multiple meaningful practice cases; no forced lengthy prose or cosmetic animations. |
| Independent assessment | Server-issued eligible encounter after learning or valid opt-in prior-knowledge check, protected family exposure, fresh task without hints/solution trace, actual grader result or reviewed human rubric where supported, attributable objective evidence with version/idempotency. Independent from formative player; user can navigate without losing state. |
| Diagnostic | Reviewed error hypotheses per objective and discriminating additional probe, based on actual input/result/compile/run trace or observed reasoning response. Examples: wrong loop boundary vs wrong accumulator; null handling vs multiplicity; rather than grammar "bad English", identify antecedent or tense if probe supports. Unknown stays unknown. Infrastructure fault never diagnosed as cognitive deficiency. |
| Repair | Select targeted local contrast from canonical repair catalog, scaffold only minimum missing prerequisite and reapply in novel formative scenario. Provide choice and explicit reason; not forced long replay of same lesson. |
| Retest/retention | Fresh independent item family, no revealed answer/hidden criteria leakage; after valid evidence update mastery/retention and due retrieval through existing authority. If absent or failed, mark uncertain/open and offer next valid action. |
| Universal learning orchestrator | One versioned planner consumes accepted evidence, goal/time, active track, prerequisite graph, due cards and eligibility. Next recommendation includes actionable reason, concrete model name, time estimate and alternate path, never raw skill IDs. Read/plan/reward projection only after authoritative writes, offline formative state clearly pending. No duplicated DB writer or engine. |
| Student analytics and founder | Maintain viewer-specific summary learned/independent/retained/unassessed/needs repair/unavailable. Group by named model, report actual learning transitions/errors, correction, code latency and verified readiness by round; privacy-minimized aggregate cohort with actual denominators, not simulated readiness/“hire probability.” |

**Pedagogical example:** nested loops (pairs) shows why i<j reaches all combinations; learner toggles n, predicts count, manipulates inner/outer index, runs actual code, breaks j<n−1, sees missing last-index pairs via supported trace, fixes, transfers to novel pair predicate. Independent grading sees sample + protected tests, actual mismatch/unknown; probe whether condition vs counter update, repair just missing pair edge, fresh independent task family, schedule due retrieval and recommend hashing after verified prerequisites. Do not equate seeing an animation with ability to implement. Similar patterns in every domain: separate explicit uncertainty from known misconception. UI feedback shows facts, not invented thoughts; learning sticks through retrieval and varied practice, not more clicks.

## H6. Whole student experience: manageable, animated, purposeful

**Entrance:** after onboarding goal and selected language(s)/time/company targets, present a simple two-level path: placement preparation versus coding fundamentals, then current mission (one next action) plus optional alternate. No massive 850-node diagram or forcing all languages. Placement tracks run in parallel according to availability and readiness: quant/logic/verbal short slots + chosen language/practice, DSA after prerequisites, SQL/CS and communication as needed. Coding fundamentals track limits default plan to CT/language/DSA and offers optional others. Specialist DSA unlocked by independent evidence, not XP. Deadline triage chooses highest-value missing models and explains unserved areas; don't conceal progress deficits.

**Standard lesson session:** preferred small learning blocks (e.g. 5–15 minutes depending on actual model), one active learning task with purpose and visual interaction, explicit prediction and manipulation, short independently graded check when eligible, optional focused repair and fresh retest; if larger exercise needs longer, schedule bound with resumable checkpoint. Pause/skip/defer rather than overwhelm; independent evidence still required for mastery. On Today show one next action and at most a few plan tiles; expandable subject map and optional full catalog/questions, purpose/estimated time/current stage/why. Use objective and progress names not raw IDs or meaningless levels. Show learning completed separate from independently mastered and retained. Group reviews into due/priority with formula and model cards, never a forced wall of tests.

| Section | Unique interaction motif and motion | Purpose |
|---|---|---|
| Placement overview | Progressive lane/ribbon timeline with role-specific stage transitions; active band of 2–5 relevant upcoming model clusters; browseable full map by choice | Understand current step and next round; actual evidence changes progress, no false neural score. |
| Coding fundamentals | Notebook code line trace, variables, stdin/stdout, expression tree, loop flowchart/pointer; GSAP semantic transitions, step/pause/back/replay and 1.5× default | See exact execution model with original Java preview quality; actual runtime vs simulation honest; mobile segmented views preserve state. |
| DSA studio | Editable array/window/stack/graph/table canvases, constraint/complexity overlay; compare naive and improved through event/state counts, not fake benchmark | Recognize pattern from constraints, select invariant and implement; start with short examples and fade explanation. |
| Logical reasoning lab | Constraint matrix, candidate slots, compass/family relation path, shape transformation or set/claim board; keyboard alternative | Move/inspect clue effects and contradictions, avoid auto-solving before learner attempt. |
| Verbal reading studio | Calm passage and sentence editor, evidence spans, draggable/reorder cards with keyboard support; restrained highlight transitions | Learn grammar repair and claim/evidence; timing only in independent stage, no highlight revealing answers. |
| SQL and CS labs | Row relationship/join and output, process timeline, page frames, lock graph, packet/request trace, object lifetime | Predict actual behavior, compare verified result. Model or actual runtime labeled. |
| Independent assessment | Focused full-width neutral question workspace, one visible sample if executable, clear Run vs Submit, timer only when appropriate, no Cresnel hints | Capture real independent evidence. Show results and permitted feedback after final commit. |
| Repair studio | Focused side-by-side contrast, targeted probe, minimal repair and fresh retest transition | Distinguish specific mistake and prove correction without repeating revealed item. |
| Interview and OA rehearsal | Stage selector with original timed mocks and role-specific evidence summary; technical prompt/code/rubric in separate accessible panels | Practice actual modality, explain solution and project truthfully, not hiring prediction. |
| Revision and progress | Actual learned vs independent vs retained chips, evidence age, topic list and optional dependency graph; formula/model sheet and review card | Build confidence from achieved evidence and meaningful milestones. |

Use one coherent mature light design system with accessible accents, e.g. sapphire coding, amber quant, turquoise reasoning, violet verbal, brick SQL, slate core/interview; not one green-and-white skin or generic gradient. Only semantic animation on active state/route, shared renderer and event timeline, bounded workers; keyboard/focus/contrast, reduced motion, mobile low-memory performance and accessible equivalent. No giant game worlds, decorative motion, false progress or cloned assessment provider interfaces. Cresnel is context-aware advisory guide, optional/dismissible, never grader or answer revealer. Compiler remains real browser-first execution for eligible Run + authoritative isolated Submit, selected language warm cache; Appendix F performance budgets/actual measurement unchanged.

## H7. Round-specific practice and release conditions

Placement readiness is a set of **independent stage results**, not a generic course percentage. Supply timed role/lens mocks only from reviewed versioned scope configuration or clearly label BountyCode generic practice. No copying original vendor tests, no exact employer cutoff/hiring guarantee. Every timed session owns policy, server encounter/timestamps, immutable version and allowable tools; accessibility policy and interrupt handling explicit.

- Foundation cognitive and language: independent numerical/logic/verbal sections, actual score and unanswered/skipped, accuracy first and pace separately. Review personalized error categories then fresh disjoint family retest; no hint in live round.
- Technical MCQ/pseudocode/code reading: original language-valid snippets, defined evaluation order and input values, actual reference where executable; OOP/DB/OS/CN/network/cloud concepts and scenario questions; independently reviewed keys. No undefined behavior as output question. Include separate code-debug/error diagnostic exercises.
- Code execution/OA: supported chosen languages, contract/constraints, one visible sample and at least two hidden independent test cases (see H4), compiler/runtime errors, official judge, grader and performance evidence. Basic program then pattern selection/medium mixed case; advanced only for role/goal and demonstrated prerequisites.
- SQL round: isolated relational fixtures and output comparator with one sample and two hidden fixtures minimum; preserve duplicates, order, NULL and dialect assumptions; authoritative server execution only. If unsupported, mark unavailable/formative.
- Web/project scenario: original task with bounded local fixture/test harness for applicable role. Not duplicate proprietary assessment UI; if server grading not real mark formative. Explain architecture, request path, tests and deployment from actual project experience.
- Technical live interview: generated-from-reviewed-pool fresh conceptual prompt, code trace or unseen programming task, ask constraints/invariant/complexity, follow-up, review factual and rubric criteria. No fabricated automatic interview certification. HR/writing/listening/communication: original material, transparent rubric and human/validated scorer where possible; formative otherwise. No enforced mock voice or accent scoring.
- Combine role mocks only on actual eligible families. Distinct model/family mapping, independent error and successful evidence trace, reviewed scope per role. Keep private keys/tests out of docs and bundles. Every individual module must pass its own independent release gate **and** stage integration verifies that grade affects next action, repair, retest, retention and dashboard; no shortcut with click completion.
- Production authoring sequence: inventory existing models, map named outcomes and round relevance to exact canonical source/module/question families; preserve approved content, quarantine gaps; verify golden representative for each modality/language, then bounded batches, real DB and browser flows through all stages. Audit actual independent item families versus the final Appendix I2 planning envelope: if insufficient expand bank only with genuine unique reviewed originals. Report tested/reviewed/released/verified counts separately; no fabricated approvals and no claim if blocker. A doc change does not alter frozen live allocation/code, migrations, backend, assessment assets, or deployment. Reconcile new PRD planning targets with existing implementation after review and avoid deleting other agents' work. BountyOps excluded.

**H8. Acceptance gate:** for each model row and G quant row, record actual learner-facing name, primary canonical outcome and dependencies, role/round evidence class, teach/practice assets, independent question supply and tests, diagnostic probe, repair, retest/retention, UI primitive, version, provenance/review approval and actual e2e test path. Check a real authenticated learner through grading/repair/next recommendation with external AI disabled; old content remains compatible; verify compiler hidden privacy, no answer in CDN, idempotent evidence and Gamification Law, mobile and reduced motion. Explicitly flag uncovered company role/format, missing language runtime and unvalidated subjective grading. Student goal is transferable competence and realistic placement preparedness; this curriculum does not claim to cover every possible employer question or assure a job.

# Appendix I — FINAL placement-first coverage freeze, practical transfer catalog and production acceptance (2026-12-30 IST)

**Historical v1.4 scope decision, not release certification.** Appendix J is the current implementation playbook and supersedes the numerical planning envelopes in I; preserve all named outcomes below. Founder requests one ultimate curriculum pass, then implementation and verification rather than repeated redesign. Keep G's 338 quantitative models, H's 512 non-quantitative named outcomes and the 461 practical model variations in this appendix. **1,311 named curriculum and transfer targets** in the design, not 1,311 distinct skill IDs or newly released modules. Some are intentionally variants and cross-domain applications of existing objectives; a reviewer may consolidate equivalent teaching without losing distinct tests or use shared assessment evidence only where truly attributable. This last expansion emphasizes interview questions/problems, actual input/code execution, realistic model selection, language-specific pitfalls, scenario-based reasoning and communication. No new architecture, skill registry, engine, app or arbitrary file generation. Do not reopen scope simply to add another quota: add a necessary missing objective only when demonstrated by current reviewed role scope, independent assessment failure, curriculum gap audit or release blocker, with owner approval. Freeze product breadth while allowing correctness, accessibility, quality, security and reliability fixes. No guarantee that any curriculum covers every private question or future hiring process.

**Targets:** 2,158 planned teaching slots (the original 2,000 source references + 158 quantitative planning increase, not actual published count). New final bank design budget of **15,000 unique question/task items** across all domains (estimated allocation below; families and questions are not interchangeable count metrics—report both, and do not call variants separate independent families). The earlier 10,000/11,214 numbers remain historical planning or actual source inventory as stated; no code/database/release allocation changed by this doc. Prioritize content reuse and validation of actual owned questions over producing new quantities; if review reveals inadequate independent supply or genuine gaps, disclose blocked scope and repair after founder review. Do not sacrifice verified content quality to hit a target. Author original tasks from model blueprints under AGENTS, not copied live placement statements or invented source claims. Subjective interview practice may have reviewed rubrics but is not a trusted automatic grade without evidence.

## I1. Final evidence enrichment and remaining company coverage

Appendix G/H contain official and candidate sources for broad cognitive and technical roles. This focused final review extends the remaining company lenses. **All candidate experiences are self-reported, role-/campus-/vendor-/year-specific, not official question frequencies or verified question papers.** Avoid repeated cross-posts as separate corroboration. College notices support advertised stages, not actual private questions. Confirm currently applicable exam configuration against employer/provider/college before publishing exact-format mock. Use source-supported family associations; recommended prerequisite/transfer models can be broader but must be labeled general preparation. Preserve prior evidence rather than overwrite; the following rows supersede H2's "unconfirmed" status only for reported scopes, never turn reports into official patterns.

| Company / role evidence | Observed/report-supported categories and suggested path |
|---|---|
| Tech Mahindra campus reports ([updated July 2025](https://www.geeksforgeeks.org/interview-experiences/tech-mahindra-interview-experience-on-campus-3/), [2024–25 account](https://www.geeksforgeeks.org/interview-experiences/tech-mahindra-interview-experience-on-campus-2024-25/), [2024 account](https://www.geeksforgeeks.org/interview-experiences/tech-mahindra-interview-experience-full-time-2024/)) | Reported aptitude/grammar/writing, programming/pseudocode, foundational DB/OOP/OS, simple number/base-conversion and code tasks, conversation and project interview. Prepare these with original prompts; non-scored personality practice only. |
| Hexaware GET/PGET/SPGET ([2025 GET account](https://www.geeksforgeeks.org/interview-experiences/hexaware-interview-experience-get-intern-full-time-2025/), [2025 PGET account](https://www.geeksforgeeks.org/interview-experiences/hexaware-technologies-interview-experience-for-pget-on-campus-2025/), [historical SPGET account](https://www.geeksforgeeks.org/interview-experiences/hexaware-interview-experience-on-campus-spget2023-2024/)) | Aptitude/logic, pseudocode/computer fundamentals, language and group/interview; role-specific coding/SQL/DSA follow-on in certain accounts. Practice code-trace and bit operations with defined semantics, selected-language implementation and communication. |
| Persistent Systems ([updated 2025 on-campus report](https://www.geeksforgeeks.org/interview-experiences/persistent-systems-interview-experience-on-campus-drive/), [separate 2025-updated technical interview](https://www.geeksforgeeks.org/interview-experiences/persistent-systems-interview-experience-on-campus-5/)) | Reported logical/CS/English, array selection/sort/frequency tasks, stacks and role-dependent advanced coding, OS/DB/OOP/SQL/project explanations. Core plus experienced DSA path. |
| Mphasis ([trainee Dec 2025 account](https://www.jointaro.com/interviews/companies/mphasis/experiences/associate-software-trainee-bengaluru-karnataka-december-1-2025-accepted-offer-neutral-af47723a/), [software engineer Jan 2025](https://www.jointaro.com/interviews/companies/mphasis/experiences/software-engineer-bengaluru-karnataka-january-1-2025-accepted-offer-neutral-f5e5d4ff/), [2025 campus report](https://www.naukri.com/code360/interview-experiences/mphasis-pvt-limited/mphasis-interview-experience-on-campus-jun-2025)) | General aptitude/logic, DSA from simple to some sequence optimization, Java/DB/OOP, practical queries and schema design, project/API/SDLC/web discussion and HR. Keep role-specific depth separate. |
| Virtusa ([2025-updated campus account](https://www.geeksforgeeks.org/interview-experiences/virtusa-interview-experience-on-campus-4/), [Jul 2025 software engineer account](https://www.jointaro.com/interviews/companies/virtusa/experiences/software-developer-india-july-7-2025-accepted-offer-positive-20e89acd/), [Sep 2025 fresher reviews](https://www.glassdoor.co.in/Interview/Virtusa-Fresher-Software-Engineer-Interview-Questions-EI_IE29396.0%2C7_KO8%2C33.htm)) | Reported aptitude, technical/web/communication, standard and power coding, strings and parsing, Java OOP/comparators, SQL and project defense. Distinguish standard from advanced route. |
| Coforge GET ([college July 2025 notice for batch 2026](https://gnindia.dronacharya.info/Downloads/Placements/On-Campus-Notice-Coforge-20-July-2025.pdf), [Jun 2025 candidate narrative](https://www.interviewquery.com/guides/coforge-tech-software-engineer/experiences/16180), [public campus account](https://www.linkedin.com/posts/vivekraj0916_my-coforge-limited-on-campus-placement-experience-activity-7369191585793601537-XtXC)) | College notice evidences advertised aptitude/technical stages; candidate accounts add quantitative/spatial/CS, array/string code, ranked SQL and projects/communication. Use reviewed scope not precise unverified questions. |
| DXC Associate Software Engineer ([2025 account](https://www.jointaro.com/interviews/companies/dxc-technology/experiences/software-engineer-hyderabad-telangana-may-11-2025-declined-offer-neutral-d7cde140/), [2022 drive account updated 2025](https://www.geeksforgeeks.org/interview-experiences/dxc-technology-interview-experience-for-associate-software-developer/)) | Reported cognitive/programming MCQs, OOP/DB/projects/debugging; one account describes string/window code, older account no separate coding. Do not assume one universal exam. |
| NTT DATA GET ([Mumbai Dec 2025 brief account](https://www.jointaro.com/interviews/companies/ntt-data/experiences/graduate-engineer-trainee-mumbai-maharashtra-december-20-2025-accepted-offer-neutral-ae092e37/)) | Single brief report of aptitude, networking and code, résumé/OS/net/storage discussion. Low-confidence model granularity; general preparation recommended. |
| CGI Associate Software Engineer ([Bengaluru Sept 2024 review](https://static-pc.glassdoor.fr/Interview/CGi-Associate-Software-Engineer-Interview-Questions-EI_IE1748137.0%2C3_KO4%2C31.htm)) | Sparse reported simple coding and project/technical/personal discussion. Do not infer exact cognitive sections or technical topic frequency; verify entity/employer and current role before exact label. |
| Genpact data-oriented intern ([Oct 2025 candidate account](https://www.naukri.com/code360/interview-experiences/genpact-india-private-limited/interview-experience-on-campus-oct-2025)) | Reported aptitude and data-science fundamentals for a specific data-oriented software role, Python/cloud project and technical/HR. Optional data-oriented extension and role-verified project practice, not a generic Genpact format. |

All 20 intended-company lenses have at least a reported or official scope signal in G/H/I, but role-specific evidence sufficiency varies, especially CGI/NTT DATA/Genpact. Do not expose a 'verified actual company paper' badge from a blog or anecdote. Exact role/current format still requires verified evidence. No future cohort question predictions; company preparation means prioritized skills and original practice by reported categories, not copying protected questions.

## I2. v1.4 named coverage and question budget (historical allocation; J1 supersedes totals)

The following totals are planning targets, not release counts or guaranteed family distinctness. A separate coverage row is a useful outcome or transfer check; merge redundant teaching components after content review, retain meaningful variants and verified tests. Compare question budget to real source, actual independent family eligibility and adjudication cost; no duplication. Conserve 2,158 planned slots; Appendix F performance targets and gates remain. The additional 461 outcomes below are C=96 (Core), A=353 (Applied), E=12 (role-specific Extension). With G/H, final priorities are 462 Core, 803 Applied, 46 Extension; not a sequence of 1,311 mandatory lessons.

| Domain | G/H outcome baseline | I added variations | Final named targets | Formative task budget | Independent reserved task budget | Total item budget |
|---|---:|---:|---:|---:|---:|---:|
| Quantitative aptitude | 338 | 0 | 338 | 1200 | 1200 | 2400 |
| Coding fundamentals/CT/pseudocode/selected language | 126 | 89 | 215 | 1800 | 1700 | 3500 |
| DSA | 137 | 95 | 232 | 1600 | 1500 | 3100 |
| Logical reasoning/cognitive | 67 | 64 | 131 | 750 | 650 | 1400 |
| Verbal/communication | 63 | 60 | 123 | 700 | 600 | 1300 |
| SQL/DBMS | 48 | 44 | 92 | 600 | 600 | 1200 |
| CS/OOP/SE/project/interview | 71 | 109 | 180 | 1050 | 1050 | 2100 |
| **Total** | **850** | **461** | **1311** | **7700** | **7300** | **15000** |

Budget includes original reviewed assessment items; open-ended project/interview may remain formative if authoritative scoring not supported, do not count as independently trustworthy merely to fill budget. Numbers are design allocation, not a change to existing code's inventory/allocations or a mandate to produce every question anew. Each released assessable model requires meaningful formative examples + distinct initial, retest, and delayed retention families under H4 and F, even if aggregate budget reached. Treat genuinely mixed problems with objective-specific rubric/evidence, never count one attempt multiple times as independent proof. Similar tasks can share a primitive/model but must not reuse exposed independent family. Real supply audit decides if 15k is adequate; don't endlessly add arbitrary inventory. For actual learner experience, goal and role choose eligible subsets; specialist tracks do not block ordinary placement.

## I3. Final practical transfer supplement

These model rows complement G/H. Some intentionally exercise a variant or different language/round of an existing family, not automatically new canonical skill IDs. Each prompt describes an original question blueprint/solving condition to implement as an independently reviewed task, not a copied proprietary question or an approved key. Apply H4: exactly one designated visible test sample plus at least two protected hidden cases for executable released tasks, additional protected regressions when required. Non-executable questions use independently verified key/rubric and fresh parallel families, not fake compiler case labels. Every row requires its own coverage/evidence binding and ability to remediate through shared engines. C/A/E use H3 priority definition. Actual new question authors/reviewers must complete the constraints, inputs, outputs, test references, private keys, ambiguity check and source hash before release; this document is not a release manifest.

### I3.1 Coding fundamentals and language execution

#### Input, output and executable problem patterns (50 transfer targets)

| Priority | Named model variation | Original question/task blueprint and skill discrimination |
|---|---|---|
| C | Read until EOF | Process independent records until actual stream exhaustion, not an invented sentinel; distinguish blank line policy. |
| C | Validate record count | Given count and tokens, handle malformed/short input exactly as specified; no silent fabrication. |
| C | Parse signed integer text | Accept stated sign and digit rules, reject invalid tokens and overflow under declared bounds. |
| C | Leading zero identifier | Retain a numeric-looking code as text, distinguish count and identifier. |
| C | Mixed record fields | Read ID, amount, then full description; correctly consume token/line boundary. |
| C | Delimited data | Parse simple comma-separated fields under explicitly no-escaping or defined escape policy. |
| C | Output sequence delimiters | Join values with exact spacing without extra separators, test singleton. |
| C | Multi-line output grid | Render required row lengths and newlines including last row. |
| C | Function-only judge | Return function result with no I/O; distinguish runner-owned input from program-owned input. |
| C | Repeated invocation | Call helper twice with different values; reset local accumulators and avoid global leakage. |
| C | Exact decimal rounding | Compute scaled money units with stated rounding rule, compare boundary values. |
| C | Safe multiplication order | Choose wider type before multiplying bounded dimensions, not cast overflowed result. |
| A | Compute modular result without overflowing | Use declared modulus/width and safe arithmetic, compare exact small cases. |
| C | Conditional bounds validation | Accept if lower≤x≤upper and specified status, check endpoints and empty interval. |
| C | Three-way classification | Return unique category based on ordered thresholds and equality policy. |
| C | Multiple tariff tiers | Compute amount across piecewise bands, not apply highest rate to entire total unless stated. |
| C | Count overlapping predicates | Count items satisfying both/exactly one/at least one of two conditions. |
| C | Boolean guard inversion | Use negation to reject any invalid required condition; demonstrate De Morgan correctness. |
| C | Nested loop dependent bound | Compute number of triangular iterations, trace first and last pair. |
| C | Nested loop early exit | Find first matching cell in scan order; escape both loops correctly. |
| C | Skip vs terminate | Distinguish skipping corrupt record from terminating whole batch. |
| C | Track longest run | Count consecutive repeated symbol and reset on change; flush final run. |
| C | Running streak reset | Track consecutive valid measurements; reset at rejected boundary and count max. |
| C | Periodic rule | Apply action every kth event using correct one/zero-based index. |
| A | Simulated state machine | Update balance/state across operations; reject invalid transition without mutating. |
| C | Count digits satisfying predicate | Count even digits, zero case depends specified representation. |
| C | Sum digits in given base | Decompose nonnegative value in base b, validate b. |
| C | Repeated digit reduction | Iterate digit sum until one digit; test zero and termination. |
| C | Reverse words in place order | Reverse characters of each token while preserving token order under delimiter policy. |
| C | Swap using temporary variable | Prove value preservation; avoid undefined/overflow arithmetic tricks. |
| C | Leap-year/calendar calculation | Implement Gregorian predicate and validate century boundaries. |
| C | Compute elapsed time | Normalize hours/minutes crossing midnight using declared same/next-day condition. |
| C | Count divisors efficiently | Enumerate factors through sqrt without duplicate square root. |
| A | Prime-factor decomposition | Return ordered prime multiplicities and handle n=1. |
| A | Primes under repeated queries | Precompute within bounded maximum; distinguish per-query repeated sqrt work. |
| C | Decimal to binary string | Output zero and leading-zero policy correctly without assuming fixed width. |
| A | Binary string to integer | Validate digits and convert with overflow policy; test long input. |
| C | Check power of two | Handle positive integers only; treat zero separately. |
| A | Fast integer exponent | Repeated squaring with stated overflow/modulus bounds; verify n=0 semantics. |
| C | Read and compute matrix border | Count perimeter cells once in single row/column. |
| C | Check matrix symmetry | Require square shape, compare mirrored entries. |
| A | Matrix multiplication | Validate compatible dimensions and accumulated type; rectangular result. |
| C | Count vowels/consonants | Use stated ASCII classification, case and other-char policy. |
| C | First unique character | Return first occurrence with count one, explicit absent value. |
| C | Remove repeated characters | Preserve first occurrence and order, distinguish case. |
| A | Run-length decode | Parse counts and symbols, reject malformed input and cap expansion. |
| A | Bracket count with nonbracket text | Ignore or reject specified characters, detect wrong nested order. |
| A | Text normalization | Define case and whitespace transformations, compare exact normalized output. |
| A | Compare version-like codes | Compare numeric segments with defined missing-segment and leading-zero rules. |
| A | Sequential command parser | Handle add/remove/search requests under declared invalid-command behavior. |

#### C, C++, Java and Python useful interview variations (39 transfer targets)

| Priority | Named model variation | Original question/task blueprint and skill discrimination |
|---|---|---|
| C | C character input after numeric input | Handle whitespace deliberately; don't accidentally consume newline as choice. |
| C | C pointer-to-pointer or output parameter | Set result through valid output pointer, validate ownership contract. |
| A | C allocation resize | Use temporary realloc result, retain old allocation on failure. |
| C | C function prototypes and return type | Diagnose mismatched declaration instead of assuming implicit type. |
| A | C string buffer length | Distinguish allocated size, termination and strlen; repair safe bounded copy. |
| A | C const placement | Differentiate pointer-to-const and const pointer using compile-valid example. |
| A | C integer promotions and shifts | Predict only defined operations with explicit width; identify unsafe shift. |
| C | C struct array record sort | Order by key with safe comparator; preserve required ties. |
| C | C++ pass-by-value versus reference | Compare caller's state after helper and explain cost. |
| A | C++ move and copy concepts | Trace valid moved-from state and lifetime without assuming its content. |
| A | C++ object slicing | Compare base by-value and reference dynamic dispatch. |
| C | C++ lower_bound/upper_bound | Use correct sorted comparator and return absent/end handling. |
| A | C++ map operator[] side effects | Avoid inserting when checking existence. |
| A | C++ vector erase loop | Update iterator correctly after removal. |
| A | C++ unordered hashing and worst case | Compare expected vs worst-case complexity and order contract. |
| C | Java constructor chaining | Predict initialization order and constraints on this/super. |
| C | Java equals/hashCode contract | Correct equality protocol for keys; avoid mutating hashed fields. |
| C | Java primitive and boxed equality | Compare values safely, never rely on caching ranges. |
| C | Java final, finally, finalize discussion | Interpret actual final/finally behavior; legacy finalization not recommended workflow. |
| A | Java checked exception propagation | Write supported method handling declared failures with correct return. |
| A | Java collections sorting records | Implement comparator with deterministic secondary field, no subtract-overflow. |
| A | Java inheritance visibility and static hiding | Differentiate compile-time static lookup from virtual method dispatch. |
| A | Java List remove overload | Remove intended index versus value using typed calls. |
| A | Java thread runnable lifecycle | Explain start vs run and test no deterministic race output. |
| A | Java synchronized and atomicity | Repair shared increment model; distinguish visibility and atomicity. |
| A | Java generics invariance | Choose compatible generic argument and read/write constraints. |
| A | Java resource handling | Use try-with-resources for allowed bounded fixture; confirm close path. |
| C | Python unpacking and token parsing | Handle exact cardinality; explain unpack mismatch and clean validation. |
| C | Python equality vs identity | Use equality on values, identity for None, no implementation intern tricks. |
| A | Python dictionary missing-key handling | Use get/default with clear mutation semantics. |
| A | Python args and kwargs | Bind positional and keyword arguments to specified signature. |
| A | Python lambda and closures | Trace captured values accurately; fix late-binding loop example. |
| A | Python decorator basics | Wrap a function preserving behavior; distinguish definition vs invocation. |
| A | Python generator exhaustion | Observe one-pass iteration and create fresh iterator for second pass. |
| A | Python exception raising and chaining | Raise meaningful custom exception for invalid domain and handle appropriately. |
| A | Python class inheritance and super | Explain method resolution in simple single inheritance and test override. |
| A | Python context manager and finally | Verify resource cleanup on normal and exceptional path. |
| A | Python comprehensions versus loop | Compare semantics and choose readable bounded solution. |
| A | Cross-language parity | Solve same defined I/O task in selected two languages and contrast negative division/equality/overflow without awarding cross-language proof automatically. |

### I3.2 Data structures and algorithms

#### Array, hashing and sequence transfer (25 transfer targets)

| Priority | Named model variation | Original question/task blueprint and skill discrimination |
|---|---|---|
| C | Frequency sort with tie rule | Sort values by count then declared secondary order; compare key sort and repeated counting. |
| C | Find majority under existence contract | Use candidate cancellation then verify if not guaranteed. |
| A | All values above n/k frequency | Track bounded candidates and validate true counts. |
| C | Count target pairs | Return pair count rather than one pair; duplicates and distinct indices matter. |
| A | Two-sum with index tie policy | Return lexicographically earliest pair under contract; prove scan and lookup behavior. |
| A | Count zero-sum subarrays | Use prefix multiplicity and initial zero; test repeated prefix. |
| A | Equal number of binary classes | Translate counts to signed balance and find longest valid segment. |
| A | Subarray divisible by k | Normalize remainders for signed values and count matching prefixes. |
| A | Longest subarray with target sum | Keep earliest matching prefix, distinguish negative values. |
| A | Range min/max with preprocessing | Choose static sparse/range structure or brute by workload; verify identical bounds. |
| A | Prefix XOR queries | Use XOR cancellation and inclusive endpoints. |
| A | Count inversions | Merge-based counting, verify duplicate ordering and large result type. |
| A | Merge sorted arrays in place | Merge from back if extra capacity, preserve contract. |
| A | Next permutation | Find pivot/successor/reverse suffix; wrap at final arrangement. |
| A | Sort three categories | Three-way partition, verify invariant and unknown value rejection. |
| A | Partition around pivot | Convert arbitrary boundaries into three-way partition; no misclassified equal values. |
| A | Minimum swaps for distinct values | Track cycle decomposition; don't assume distinct if duplicates allowed. |
| A | Find duplicate under constrained mapping | Use cycle reasoning only for valid index mapping, not arbitrary input. |
| A | Missing and repeated value | Use counted or algebraic approach with safe overflow and exact domain. |
| A | Median of two sorted sequences | Partition or merge by size; handle empty one/odd-even and limits. |
| A | Kth smallest unsorted | Use bounded heap or selection; duplicate and k validity. |
| A | Top-k frequent values | Frequency map and heap/bucket with specified tie policy. |
| A | Partial sort and stable grouping | Sort two separate ranges under different comparator and validate boundary. |
| A | Reorder by constraints | Maintain relative order for designated group, specify stable vs arbitrary. |
| A | Weighted interval coverage | Use sweep with weights and endpoint semantics. |

#### Window and strings (19 transfer targets)

| Priority | Named model variation | Original question/task blueprint and skill discrimination |
|---|---|---|
| C | Maximum average fixed window | Compare sums instead of repeated floating rounding. |
| A | Subarray count with at most k distinct | Count valid endings and handle k=0. |
| A | Exactly k distinct subarrays | Difference of at-most counts where correct. |
| A | Longest window with bounded difference | Use monotonic min/max deques, expire indices. |
| A | Longest repeated-character replacement | Maintain counts and justify condition when shrinking. |
| A | Smallest window subsequence | Differentiate ordered subsequence vs frequency cover. |
| A | Find all anagram starts | Maintain incoming/outgoing frequency, report overlaps. |
| A | Minimum swaps grouping binary labels | Fixed-size window; circular extension only when specified. |
| A | Longest harmonious subsequence | Use counts of adjacent values, not contiguous window. |
| A | Valid palindrome after one deletion | Check either conflicting endpoint once, not arbitrary deletions. |
| A | Longest palindromic subsequence | DP objective differs from substring; verify small brute. |
| A | Count palindromic substrings | Expand centers and handle repeated chars. |
| A | Group shifted strings | Canonical difference key under stated alphabet/wrap rules. |
| A | Decode nested repetition | Use stack/recursion, validate multi-digit counts and output bound. |
| A | String multiplication digits | Compute exact product under bounded length, strip leading zero. |
| A | Compare backspace-edited text | Use stack or backward scan with empty handling. |
| A | Roman-like numeral parsing | Use precisely specified symbol grammar; reject invalid representation. |
| E | Z-function pattern search | Compute longest prefix match, compare naive and overlaps. |
| E | Trie wildcard search | Backtrack per-character match without conflating end-of-word. |

#### Stack, linked structures, tree and heap (21 transfer targets)

| Priority | Named model variation | Original question/task blueprint and skill discrimination |
|---|---|---|
| A | Stack with maximum | Maintain auxiliary extrema with duplicate-safe pop. |
| A | Remove adjacent duplicate groups | Use stack counts and cascading removal; define k=1. |
| A | Asteroid-like signed collision | Resolve opposing events with ordered rule and equal magnitude case. |
| A | Water trapped among heights | Two pointers or stack based on side maxima; test monotonic/no water. |
| A | Car fleet or merging moving groups | Sort positions and compare arrival times, exact rational comparator. |
| A | Reorder linked list alternate ends | Find middle/reverse second half/merge avoiding cycles. |
| A | Reverse linked list in k groups | Preserve final partial group according to contract. |
| A | Add represented integers as nodes | Process carries with declared list order; zero and overflow-safe. |
| A | Copy linked list with cross links | Preserve relative identity and null links, no alias to original. |
| A | LRU cache | Combine map and doubly-linked recency, capacity zero and repeated access. |
| A | Heap replace and streaming top-k | Use bounded space, repeated insert/remove and tie comparator. |
| A | Minimum merge cost | Greedy min-heap, prove pair-selection property in valid model. |
| A | Schedule with cooldown | Count repeated task spacing and idle slots under explicit timing. |
| A | Tree right-side view | Select last relevant node per level under defined traversal. |
| A | Zigzag tree traversal | Alternate level direction without reversing unrelated state. |
| A | Construct tree from traversals | Require unique labels or declared ambiguity resolution. |
| A | Flatten tree order | In-place link preservation and preorder result. |
| A | Maximum width of sparse tree | Use conceptual position indexing with overflow-safe normalization. |
| A | Tree distance between nodes | Use ancestor and depth, handle missing node contract. |
| A | Kth common tree relation query | Use preprocessing optional; compare direct search and identity. |
| E | Balanced BST rotations | Show AVL local rotation preserves sorted order and height. |

#### Graph, DP and exact selection advanced transfer (30 transfer targets)

| Priority | Named model variation | Original question/task blueprint and skill discrimination |
|---|---|---|
| A | Grid distance with obstacle budget | State includes residual budget, not location alone. |
| A | Shortest path with state constraints | BFS on node+state, avoid incorrect visited collapse. |
| A | Count shortest path ways | Combine distance and count with declared modulus and graph condition. |
| A | Detect course prerequisite cycle | Use topological feasibility and isolate cycle evidence. |
| A | Lexicographic topological order | Use priority frontier and define tie order. |
| A | Shortest weighted grid path | Use Dijkstra for nonnegative cost, clarify starting cost. |
| A | Cheapest path with limited hops | Track hop dimension, don't finalize by distance only. |
| E | 0-1 BFS | Deque relaxation for only 0/1 weights, not all weighted graphs. |
| A | Union islands after additions | Update components incrementally with repeated additions. |
| E | Minimize network connection cost | Choose MST/forest and prove connectivity vs shortest path distinction. |
| A | Bipartite grouping conflict | Verify partition or exhibit odd cycle. |
| E | Euler trail condition | Check degree/connectivity and directed distinction under specified graph. |
| A | Word break feasibility | DP over prefixes, define dictionary and empty string. |
| A | Decode count of symbolic digits | Handle zero and valid pair range explicitly. |
| A | Min jumps | Choose greedy/DP under nonnegative reach model, detect unreachable. |
| A | Longest arithmetic subsequence | State by ending difference; avoid contiguous assumption. |
| A | Max profit with bounded operations | Define day/holding/transaction state, fee/cooldown as separate variants. |
| A | Two-constraint knapsack | State includes both capacities, avoid reuse in update. |
| A | Count partitions with target difference | Derive transformed sum under validated nonnegative constraints. |
| A | Minimum partition difference | Compute reachable sums and nearest midpoint. |
| A | Reconstruct LIS | Recover actual valid subsequence, not length alone. |
| A | Weighted job scheduling | Use predecessor binary search + DP; compare greedy failure. |
| A | Burst/merge interval cost | State interval endpoints, split, safe arithmetic. |
| E | Digit DP counting constrained numbers | Track tight/start/state, compare brute small bounds. |
| E | Subset-mask assignment optimization | Choose bounded n with defined assignment costs, validate state. |
| E | Segment tree range min with updates | Define identity, inclusive bounds and update; stress. |
| E | Fenwick inversion/count rank | Coordinate compress values and preserve rank ties. |
| E | Offline query processing | Sort events under stated monotonic condition and validate response order. |
| E | Binary search on real answer | Use convergence/tolerance and monotonic feasibility, not integer termination. |
| A | Mixed unfamiliar OA case | Select applicable pattern and implementation from constraints without model label, hidden edge/scale checks. |

### I3.3 Logical reasoning and cognitive ability

#### Pattern interpretation and deductive variants (19 transfer targets)

| Priority | Named model variation | Original question/task blueprint and skill discrimination |
|---|---|---|
| C | Mixed arithmetic operations series | Infer alternating operations from sufficient evidence; reject alternate plausible rules. |
| C | Digit-based number analogy | Explain mapping by digits not surface value; unique stated rule. |
| A | Row/column numerical matrix | Derive row or column operation and verify all complete examples. |
| A | Missing pair in paired pattern | Check relation across all pairs and identify unique answer. |
| C | Letter-pair symmetry | Map complementary alphabet positions and test wrap convention. |
| A | Position/value letter pattern | Infer independent positions and letter mapping; don't invent unstated rule. |
| A | Symbolic arithmetic substitution | Use one-to-one operator mapping, standard precedence specified. |
| A | Codes with variable assignments | Solve mapping constrained by multiple encoded phrases. |
| A | Code encoding by pattern position | Derive stable transformation and verify unseen token. |
| C | Classify relation type | Choose part-whole, function, category, sequence or opposite with unique criterion. |
| A | Syllogism possibility | Construct valid model satisfying possible conclusion without claiming necessity. |
| A | Syllogism negative premise | Track exclusions and quantified existence carefully. |
| A | Only and only-if language | Map direction of implication in natural statement. |
| A | Unless and exception interpretation | Translate into logically equivalent condition with explicit inclusive meaning. |
| A | Necessary not sufficient | Identify evidence required versus evidence that guarantees outcome. |
| A | Must/could/cannot be true | Evaluate possible worlds with exact question type. |
| A | Counterexample to general statement | Find one valid case negating universal claim. |
| A | Truth-teller/liar simple | Enumerate assignments and reject self-inconsistent clues. |
| A | Conditional chained deduction | Apply valid transitive implications, avoid reversing implication. |

#### Seating, ordering and constraint reasoning (16 transfer targets)

| Priority | Named model variation | Original question/task blueprint and skill discrimination |
|---|---|---|
| C | Position from rank and overlap | Determine shared person's rank and total, account one shared member. |
| A | Relative ranking with uncertainty | Find min/max possible positions from partial order. |
| A | Two attributes linear arrangement | Place people and items jointly under adjacency and order. |
| A | Alternating seat categories | Apply restrictions on neighbors with valid capacity. |
| A | Circular arrangement with opposite seats | Use even number of seats and orientation constraints. |
| A | Circular mixed inward/outward | Reason relative left/right for each person separately. |
| A | Rectangular seating sides and corners | Use explicit seat geometry and facing direction. |
| A | Building floors and multiple attributes | Eliminate candidate slots by exact distance and categories. |
| A | Box stacking constraints | Infer above/below and exact intervening counts. |
| A | Day-time scheduling multi-slot | Allocate events with nonoverlap and precedence. |
| A | Project ordering dependency | Find feasible or forced sequence, detect cycle. |
| A | Grouping at-least/at-most | Translate exact capacities and bounds. |
| A | Selection with either/or policy | Distinguish inclusive and exclusive rule, verify alternatives. |
| A | Team composition conditional | Test if a member chosen then another required or prohibited. |
| A | Multi-attribute allocation with missing clue | Determine query answer or mark underdetermined using exhaustive fixture. |
| A | Constraint change repair | Identify which clue makes prior arrangement invalid, repair with new evidence. |

#### Spatial, visual and worklike cognitive models (20 transfer targets)

| Priority | Named model variation | Original question/task blueprint and skill discrimination |
|---|---|---|
| C | Left/right relative direction in narrative | Track position and facing separately. |
| A | Map route shortest distance | Use grid displacement vs allowed path restrictions. |
| A | Compass and bearings | Interpret degrees from declared north convention; actual turn sign correct. |
| A | Family coded relations | Decode symbols into graph without assuming gender not stated. |
| A | Generation counting | Count relation links with explicit sibling/partner/parent semantics. |
| A | Calendar repeating date patterns | Compare years with leap rule; no mistaken universal cycles. |
| A | Calendar odd-day arithmetic | Remainder after stated intervals; inclusivity convention explicit. |
| A | Clock coincidence/opposition | Use relative hand speeds and time interval. |
| A | Clock mirror interpretation | Map reflected time under analog face model, validate 12 boundary. |
| A | Figure group classification | Select unique shape attribute changing across group. |
| A | Composite rotation/reflection order | Apply transforms sequentially; generally noncommutative. |
| A | Overlaid figure subtraction | Compute visible region/set under declared overlay rule. |
| A | Paper fold multiple axes | Undo folds sequentially and count valid holes. |
| A | 3D net adjacency inference | Check whether rotation can align labeled faces, not mirror. |
| A | Painted rectangular solids | Count faces/edges/corners under cuboid dimensions including thin cases. |
| A | Block arrangement missing cube | Compute hidden/exposed counts with specified projection. |
| A | Attention and table comparison | Identify mismatched field in realistic records on independent speed test. |
| A | Resource navigation puzzle | Plan shortest legal move sequence on original board; validate small BFS. |
| A | Memory/cognitive practice | Recall only disclosed original short sequence under permitted accessibility conditions; no employer scoring inference. |
| A | Rule-switch cognitive practice | Follow changing explicitly stated sorting rule, capture accuracy/speed separately; original interaction only. |

#### Argument and decision transfer (9 transfer targets)

| Priority | Named model variation | Original question/task blueprint and skill discrimination |
|---|---|---|
| A | Identify unsupported extrapolation | Compare conclusion with small-sample qualifier. |
| A | Evaluate causal confounder | Choose alternate explanation that weakens causal claim. |
| A | Best supported explanation | Select hypothesis using given evidence and explicit criteria; uncertain if multiple. |
| A | Evidence reliability | Compare source relevance/facts under disclosed conditions, no invented authority. |
| A | Numeric statement sufficiency | Construct two valid quantity assignments when not determined. |
| A | Logical statement sufficiency | Test each clue alone and combined against requested binary/unique answer. |
| A | Rule eligibility appeal | Apply correction to given record, show which decision rule changes. |
| A | Priority decision under constraints | Select feasible option under explicit scoring objective and tie policy. |
| A | Mixed timed reasoning set | Interleave number, arrangement, argument and spatial models; track independent skips and error classes. |

### I3.4 Verbal ability, reading and workplace communication

#### High-transfer grammatical errors and corrections (30 transfer targets)

| Priority | Named model variation | Original question/task blueprint and skill discrimination |
|---|---|---|
| C | Singular subject after of phrase | Find actual head noun and agreement; distract with nearer plural noun. |
| C | Indefinite pronoun agreement | Use explicit standard for each/every/everyone; avoid disputed variants. |
| A | There is/are and inverted sentence | Identify real postverbal subject under declared convention. |
| A | Agreement with collective noun | Specify dialect and intended individual/group meaning; avoid ambiguous key. |
| C | Do/does/did auxiliary | Select base form after auxiliary in context. |
| C | Regular and irregular past tense | Choose correct form in original sentence and timeline. |
| A | Present perfect versus simple past | Determine finished time vs current relevance from clear context. |
| A | Past perfect ordering | Identify earlier event relative to past reference, no unnecessary past perfect. |
| A | Future in time clause | Use appropriate tense after time conjunction with unambiguous sentence. |
| C | Gerund versus infinitive | Select complement form for provided verb usage. |
| A | Infinitive/gerund meaning shift | Differentiate stop/remember/try type meanings using context. |
| C | a/an before sound | Choose based on initial sound including vowel-letter exceptions. |
| A | Definite and zero article | Distinguish general category and specific known referent. |
| C | Much/many and little/few | Match countability and positive/negative quantity nuance. |
| C | Since and for | Distinguish starting point and period. |
| C | During versus while | Select phrase/clause with correct structure. |
| C | Between and among | Use contextual relationship and conventional usage, not simplistic absolute rule. |
| A | Verb-preposition selection | Choose natural collocation from sentence context. |
| C | Adjective order and adverb placement | Identify natural unambiguous phrasing without subjective distractors. |
| A | Modifier scope with only | Place scope marker according to stated intended meaning. |
| A | Pronoun reference across sentences | Identify antecedent or ambiguity across passage. |
| A | Relative restrictive vs nonrestrictive | Use punctuation and preserve difference in group scope. |
| A | Comparative construction | Correct parallel comparison and avoid redundant more/er. |
| A | Correlative conjunction pairs | Align either-or, neither-nor, not only-but also correctly. |
| C | Cause/contrast sentence linker | Identify relationship from evidence rather than memorized word. |
| A | Mixed conditional interpretation | Choose temporal relation across cause and consequence. |
| A | Reported questions and speech | Maintain reference and indirect question order. |
| A | Passives and object focus | Choose appropriate voice without losing tense or meaning. |
| A | Punctuation colon/semicolon | Connect complete ideas under convention and meaning. |
| A | Apostrophe for possessive or contraction | Distinguish plural, possessive and omitted letters. |

#### Vocabulary, comprehension and placement communication (30 transfer targets)

| Priority | Named model variation | Original question/task blueprint and skill discrimination |
|---|---|---|
| C | Context clue definition | Infer precise word sense from surrounding explanation. |
| C | Context clue contrast | Use contrast marker to infer opposite meaning. |
| A | Near-synonym connotation | Choose term fitting stated professional tone. |
| C | Homophone choice | Select meaning-correct spelling in contextual sentence. |
| A | Prefix and suffix semantic shift | Recognize negation, person, process or quality from word formation. |
| A | Formal and informal register | Rewrite message for audience without changing facts. |
| A | Common multiword expressions | Explain contextual phrase rather than rote definition. |
| A | Sentence completion with contrast | Fill gap using whole sentence reasoning. |
| A | Sentence completion with causal clue | Choose logically coherent cause/effect connector. |
| A | Cloze with referent chain | Select blank based on prior pronoun/argument scope. |
| A | Para-jumble opening and conclusion | Determine independent topic sentence and final claim. |
| A | Para-jumble antecedent and transitions | Reorder via pronoun references and discourse links. |
| A | Paragraph summary with qualifiers | Preserve scope and uncertainty, reject overgeneralization. |
| C | Fact versus opinion in passage | Choose direct textual fact vs evaluative view. |
| A | Distinguish inference from speculation | Select claim logically supported but not verbatim. |
| A | Identify tone from evidence | Use stated wording, avoid guessing author's private mental state. |
| A | Argument evidence relevance | Choose evidence addressing actual claim and not merely topic. |
| A | Compare two accounts with conflict | Identify agreement/difference and unknowns without mixing attribution. |
| A | Read technical instructions | Extract exact action sequence and constraints from original document. |
| A | Read a workplace chart and memo | Combine directly supported quantities and prose. |
| A | Short email correction | Fix grammar, recipient purpose, request and deadline; rubric. |
| A | Information request reply | Answer stated questions, acknowledge missing information, propose action. |
| A | Summarize a meeting | Extract decisions/owners/next steps from original notes; reviewed rubric. |
| A | Picture description | Describe observable original scene, not invented intent; optional practice. |
| A | Extempore prompt | Plan claim/example/conclusion for original topic; formative or human rubric. |
| A | Listen for specific information | Identify numbers/action from original recording under accommodations. |
| A | Listen for gist and paraphrase | Choose accurate summary, avoid verbatim repetition requirement unless target. |
| A | Read-and-repeat practice | Optional speech scaffold, no unvalidated accent or hiring score. |
| A | Group discussion contribution | Practice concise evidence-based point, respectful response and summary. |
| A | Mixed communication rehearsal | Grammar/comprehension/writing/speaking on one topic with independent modality scores. |

### I3.5 SQL and database management

#### Practical query variants with isolated fixtures (32 transfer targets)

| Priority | Named model variation | Original question/task blueprint and skill discrimination |
|---|---|---|
| C | Between inclusive and date interval | Filter date/time with explicit closed or half-open bounds. |
| C | IN list and exclusion | Select categories and handle NULL in predicates. |
| C | CASE mapped labels | Derive category under ordered conditions and default. |
| C | COALESCE/default value | Fallback on null only, preserve valid zero and empty string. |
| C | Null-safe arithmetic | Compute invoice aggregate with explicit absent amount policy. |
| A | String split and cleanup | Normalize values using supported dialect; retain original identifier case where required. |
| A | Date truncation and extraction | Group by month/year with specified timezone and dialect. |
| A | Compute elapsed interval | Compare timestamps/dates with actual unit and boundary. |
| A | Find duplicate groups | Aggregate by composite key and HAVING count threshold. |
| A | Remove duplicate rows safely | In isolated fixture identify canonical row by explicit tie rule, no live mutation. |
| A | Top row per department | Use window rank with explicit tie semantics. |
| A | Nth highest distinct by group | Handle missing nth value and null. |
| A | Rank percentile concepts | Use supported ranking function and explain ties/denominator. |
| A | Latest record per entity | Order by timestamp plus unique tie breaker. |
| A | First/last event per user | Extract correct associated row, not arbitrary MIN on independent fields. |
| A | Running balance | Use ordered ROWS frame and signed changes. |
| A | Moving average window | Specify window size/partition and initial partial window. |
| A | Cumulative count of categories | Use conditional aggregate/window, test ties. |
| A | Join lookup missing value | Preserve all left entities and count only actual matches. |
| A | Anti-join with NULL trap | Compare NOT EXISTS and NOT IN on new fixture. |
| A | Find entities fulfilling all categories | Use counts/distinct or NOT EXISTS formulation, clarify empty required set. |
| A | Many-to-many preaggregation | Preaggregate before join to avoid multiplication. |
| A | Multi-level grouped report | Aggregate per entity then department; weighted measures correct. |
| A | Percentage of total using window | Prevent zero division and choose precision. |
| A | Union disjoint and overlapping datasets | Distinguish UNION ALL and dedup with identical schema. |
| A | Compare snapshots | Find added/removed/changed rows by explicit key and null semantics. |
| A | Gap detection in ordered data | Use lag/difference under explicit contiguous dates or indices. |
| A | Consecutive streak groups | Find islands using row sequence, handle ties and missing days. |
| A | Cohort retention toy table | Group by first event and later periods; distinguish repeated users from events. |
| A | Relational division style query | All required options satisfied, no arbitrary assumptions. |
| A | Transaction integrity fixture | Apply bounded updates, prove rollback on violated constraint. |
| A | Unique conflict upsert | Compare do-nothing and update behavior under actual supported dialect. |

#### DBMS implementation and interview transfer (12 transfer targets)

| Priority | Named model variation | Original question/task blueprint and skill discrimination |
|---|---|---|
| C | Composite versus single key | Choose key for enrollment and test duplicate combination. |
| C | Foreign key delete rules | Predict restrict/cascade/set-null only under declared schema. |
| A | Natural versus surrogate key | Explain update risk and uniqueness in concrete records. |
| A | Partial dependency example | Identify violation using candidate key and nonprime attribute. |
| A | Transitive dependency example | Decompose office contact data and show join reconstruction. |
| A | Index selection for filter+order | Choose leading columns based on real query patterns and verify plan. |
| A | Index versus write overhead | Compare read improvement and update cost under workload. |
| A | Transaction lost update repair | Compare atomic update, appropriate lock/optimistic version. |
| A | Serializable conflict and retry | Explain rollback/retry without duplicate side effect. |
| A | Optimistic vs pessimistic concurrency | Select strategy for expected conflict rate and workload. |
| A | View permissions vs base table | Grant only intended data access; no assumption view always secures underlying access. |
| A | Backup and restore scenario | Design nonprod recovery verification and explain RPO/RTO as goals. |

### I3.6 CS fundamentals, system engineering and interviews

#### OS and architecture scenario practice (29 transfer targets)

| Priority | Named model variation | Original question/task blueprint and skill discrimination |
|---|---|---|
| C | System call vs library routine | Trace app request to OS; distinguish user/kernel mode. |
| C | Program vs process lifecycle | Explain running instance, states and resource ownership. |
| C | Thread context and process isolation | Predict private vs shared variables and output uncertainty. |
| A | Context switch overhead | Compare CPU-bound and I/O-bound workloads with actual assumptions. |
| A | Preemptive vs nonpreemptive scheduler | Trace arrival before running process ends, compute metrics. |
| A | SRTF scheduling | Update remaining burst on arrivals and preserve tie policy. |
| A | Multilevel queue concepts | Explain distinct queues and starvation mitigation under policy. |
| A | CPU scheduling throughput/utilization | Calculate from supplied timeline; distinguish responsiveness. |
| C | Virtual vs physical address | Map page number and offset based on given page size. |
| A | TLB hit and miss | Compute effective lookup under stated access costs and hit probability. |
| A | Page table and multi-level concept | Explain address bits and memory overhead under supplied structure. |
| A | Optimal page replacement | Compare theoretical lookahead against practical LRU/FIFO. |
| A | Belady anomaly scenario | Trace FIFO counts for two frame sizes. |
| A | Thrashing and working set | Reason high faults and limited memory without magical fix. |
| A | Paging vs segmentation | Compare units, fragmentation and allocation in scenario. |
| A | Semaphore counting capacity | Trace acquire/release with bounded resource and waiting queue. |
| A | Lock ordering | Analyze two-thread deadlock and safe order. |
| A | Starvation vs deadlock vs livelock | Classify observed progress pattern and propose appropriate change. |
| A | Read-write lock choice | Compare concurrency and writer starvation policy. |
| A | Atomic operations vs compound state | Identify race across multiple individually safe operations. |
| A | File permissions toy | Determine read/write/execute outcomes under explicitly stated identity/mode. |
| A | Buffered I/O and flush | Trace observable output and crash persistence caveat. |
| A | Interrupt vs polling | Choose mechanism based on event rate and latency budget. |
| A | Process IPC options | Compare shared memory/message pipe under isolation and ownership. |
| C | Binary signed representation | Decode two's complement with stated width. |
| A | Bit overflow and carry | Explain modular wrap vs undefined signed overflow by language. |
| A | Endian representation | Decode bytes in given byte order, independent of host assumption. |
| A | Cache locality | Compare row-major traversal under stated layout. |
| A | Memory alignment/padding | Explain conceptual layout; exact size only with stated ABI or actual compiler. |

#### Networks, HTTP, cloud and security practical scenarios (36 transfer targets)

| Priority | Named model variation | Original question/task blueprint and skill discrimination |
|---|---|---|
| C | LAN, WAN and switching/routing | Trace local versus routed packet using scenario. |
| C | IPv4 addressing and masks | Calculate network/broadcast under stated subnet policy. |
| A | Subnet host count and CIDR | Calculate with explicit /31,/32 exclusion or convention. |
| A | IPv6 basics | Recognize version/address format, no inaccurate broadcast analogy. |
| C | DNS records A/AAAA/CNAME | Identify record role and caching behavior. |
| A | DNS cache TTL and propagation | Explain stale record versus immediate authoritative update. |
| A | DHCP lease concepts | Explain automatic configuration and lease expiry. |
| A | ARP and neighbor resolution | Describe local link address resolution, avoid remote address confusion. |
| C | Port/protocol selection | Identify server service endpoint versus ephemeral client port. |
| A | TCP handshake and reliable transfer conceptual | Trace setup/ack/retry and application-level success distinction. |
| A | TCP flow vs congestion control | Explain receiver capacity versus network congestion. |
| A | UDP application reliability | Select suitable use and explain app-level retry where needed. |
| A | HTTP GET/POST/PUT/PATCH/DELETE | Choose method and idempotency based on actual operation contract. |
| A | HTTP 2xx/4xx/5xx error handling | Choose status for success/validation/auth/not found/temporary failure. |
| A | Headers, body and content type | Read example request and identify content format/auth metadata boundaries. |
| A | Cookies/session/token distinctions | Trace session identity and expiration/revocation. |
| A | CORS and same-origin policy | Explain browser access policy without equating it with authentication. |
| A | CSRF protection concept | Identify state-changing session risk and correct boundary. |
| A | XSS escaped output | Select safe rendering for user string; no active exploitation practice. |
| A | SQL parameterization | Bind data instead of composing query text; test safe toy fixture. |
| A | Password hash and salting | Explain one-way verification and why fast general hash not password scheme. |
| A | TLS trust validation concept | Explain encrypted channel and wrong certificate rejection. |
| A | Least-privilege service role | Choose scoped access to endpoint and database. |
| A | API pagination | Design cursor with stable ordering and no duplicate page results. |
| A | API idempotency | Replay request and ensure single effect using operation identity. |
| A | REST vs SOAP concepts | Compare contract/message style in role-specific discussion without claiming one always better. |
| A | Client retry/backoff | Interpret Retry-After and avoid duplicate non-idempotent write. |
| A | CDN cache keys and privacy | Separate immutable public assets from personalized responses. |
| A | Reverse proxy and load balancer | Trace request routing and upstream failure. |
| A | Queues and background tasks | Choose asynchronous processing and document retry/duplicate handling. |
| A | Container image vs running container | Explain build/run and immutable package versus mutable state. |
| A | Cloud public/private service boundaries | Choose deployment path with least exposure. |
| A | Serverless cold/warm behavior | Compare actual measured latency and resource constraints. |
| A | Object storage versus DB | Select based on transactional lookup vs immutable asset access. |
| A | Data-science screening basics | Interpret train/test separation, leakage and basic accuracy without claiming unsupported ML expertise. |
| A | Basic data cleaning in code | Handle null/category/duplicate CSV records under declared rules; role-specific. |

#### OOP, software engineering, Git and product interview scenarios (44 transfer targets)

| Priority | Named model variation | Original question/task blueprint and skill discrimination |
|---|---|---|
| C | Object state isolation | Create two objects and alter one without unexpected shared field. |
| C | Constructor overload | Choose legal overload and initialize invariants under language rules. |
| A | Interface segregation | Avoid requiring unrelated methods in toy interface. |
| A | Substitution contract | Test subtype preserving pre/postconditions, not just syntax inheritance. |
| A | Open-closed concept | Add new supported strategy without changing unrelated client logic. |
| A | Dependency direction | Choose dependency on interface vs concrete service for tests. |
| A | Singleton tradeoff | Describe state/initialization and why hidden globals impede tests; no forced pattern. |
| A | Factory strategy selection | Choose implementation from validated config and reject unsupported choice. |
| A | Observer event ordering | Explain subscribe/unsubscribe, duplicate delivery and cleanup. |
| A | Exception vs return result design | Choose explicit failure contract and preserve meaningful context. |
| C | Requirement acceptance criteria | Convert a vague feature into observable behavior and edge cases. |
| A | Functional vs nonfunctional requirement | Separate operation correctness from latency/security/capacity. |
| A | Test equivalence partition | Choose valid/invalid partitions for bounded input. |
| A | Boundary-value test design | Select min/max and just-outside values; distinguish contract and invalid. |
| A | Mock versus real integration | Explain which failure a mocked test cannot detect. |
| A | Property-based testing | Describe invariant and independent oracle for small inputs. |
| A | Regression bug report | Give reproduction, expected/actual and isolated regression proof. |
| A | Git staging and partial commit | Inspect diff and stage only intended changes. |
| A | Branch and worktree isolation | Explain safe parallel development with clear ownership. |
| A | Git merge vs rebase | Choose appropriate shared-history policy and conflict handling. |
| A | Restore vs revert | Recover change without deleting teammates' commits. |
| A | CI deployment failure rollback | Identify failed gate, stop rollout, restore known artifact and preserve evidence. |
| A | Schema migration and backfill | Design additive change with rollback/compatibility and isolated tests. |
| A | Logging and metrics | Correlate request/error without exposing secrets or private code. |
| A | Latency budget reasoning | Separate network, backend, DB and runtime, use observed measurements. |
| A | System design requirement sizing | Estimate request and data rates from stated assumptions, communicate uncertainty. |
| A | Database model project interview | Show schema constraints and one query from actual project. |
| A | API contract project interview | Explain endpoints, token scopes, validation and rollback. |
| A | Frontend state project interview | Explain loading/error/retry/durable progress with demo from actual project. |
| A | Security project interview | Explain actual auth boundary and known limitations, not unsupported certification. |
| A | Performance project interview | Present real benchmark sample and environment; compare before/after or state unknown. |
| A | Trade-off follow-up | Respond to new requirement that changes architectural choice and justify. |
| A | Project debugging live task | Reproduce failing toy feature, isolate root cause and fix under tests. |
| A | Code review live task | Explain potential failure and propose minimal reproducible test, no need to rewrite all. |
| A | Project résumé cross-question | Clarify individual responsibility and avoid attributing team work as personal. |
| C | Introduce yourself for technical role | Short truthful profile, specific skill and project evidence. |
| A | Explain why this role | Link genuine interest/skills to verified role requirements. |
| A | Explain academic or project setback | State real situation, actions and learning without fabricating. |
| A | Conflict under deadline | Explain prioritization, communication and tradeoff from genuine example. |
| A | Relocation or working-condition preference | Give honest preference and ask clarification rather than memorized agreeable answer. |
| A | Salary and service-agreement discussion | Ask factual terms and clarify expectations, no unsupported legal advice or scripted promises. |
| A | Group discussion disagreement | Make constructive evidence-based response and summarize common ground. |
| A | Case-study business reasoning | Identify constraints, feasible options, risks and validation metric with human rubric. |
| A | Mock technical panel follow-up | Respond to new scenario after first answer; distinguish unknown, attempt and verified result. |


## I4. Final student experience, curriculum-to-round linkage and operational readiness

**North star:** independently solve an unfamiliar role-relevant problem, explain why solution works, demonstrate retained competence later, and know what to learn next. Not a completion percentage, decorative XP, scraped past-question memorization, or hiring probability. Keep user-facing language concrete. 1,311 curriculum targets and 15,000 planned items stay behind the catalog, not a dashboard wall. Progressive disclosure: home shows single next action with reason and expected time, a few meaningful alternatives, actual stage progress, and due revisions. Explore shows optional groups, model families, labs, formula book and problem search. Company prep shows date/role/round, evidence source and confidence, verified format where available, required/recommended topic gaps and eligible mocks. General coding track has just CT/selected language/DSA by default; selected second language shares concepts but proves language implementations separately. Placement plan balances short quant/reasoning/verbal practice with longer selected-language/DSA, CS/SQL and communication sessions according to constraints. Clear adaptive triage for 3-day or 7-day learner timelines: honest remaining coverage, non-guaranteed readiness, no impossible forced breadth. Avoid showing unavailable modules as completed, or unresolved route as blank/loop.

**Shared implementation invariant:** every independently assessable teaching module has validated source, named outcomes, meaningful seven-beat (or compact equivalent) learning, deterministic visual state, visible worked example and independently solved formative practice, original fresh independent item, observed error/uncertainty, discriminating diagnostic probe, targeted repair, fresh independent retest, retrieval/retention and next plan action after authoritative evidence. H5 governs independent behavior through shared learning, grading, diagnostic, repair and orchestration interfaces—not independently rewritten engines. For oral/written/behavioral performance, provide actual independent human/validated rubric review where supported or label formative only and do not silently inflate readiness. No mandatory long diagnostic before learning. Downstream links derived from existing actual prerequisites/graph, not every model connected to all others. Mappings in coverage ledger must be versioned, testable and actual. Formula/concept sheet states conditions, units, common error and valid shortcut derivation; during closed assessment disable answer assistance.

**Visual identity and workflow:** reference notebook remains immutable, light mature identity with distinct semantic accent palettes. Code/trace/output/variables synchronized with actual computation or explicitly labeled simulation; quant formula derives with changing denominator/rate timelines; reasoning constraint board and orientation, visual elimination and probe; verbal evidence/clauses and natural readable passage; SQL rows and multiplicity, OS/locks/resource/request timelines; interview and mock neutral workspace. Purposeful GSAP transition, seekable/reversible steps, reduced motion, keyboard, mobile, accessible alternatives and pause/cancel; no full-bank import, no hundreds of components, no raw animated frame writes. Actual runtime selected language warm/cold paths, no silent simulation masquerading as compilation. H/F compiler gate and one visible/two hidden min cases plus private correctness/scale regressions. Assets published/versioned only after verified manifest and exact runtime compatibility.

**Seven student stage rehearsals across company lenses:** (1) cognitive and verbal screening, (2) pseudocode/programming MCQs, (3) basic coding execution, (4) standard/advanced DSA according to actual target, (5) SQL and technical CS/OOP, (6) communication/case study/project discussion, (7) mock technical and HR follow-up. This is a platform coverage design, not every company's stage sequence. Each role version selects supported rounds, declared settings and eligible item pools; time, scoring/attempt policy and allowed resources are explicit, with actual source evidence. Assess section accuracy, independent application, retention and pace separately. Independent test rounds do not offer live hints or answer reveal. Report facts and uncertainty after submission, no assessed hiring odds. Use real grader for code and supported SQL, no protected answers or private tests in browser. User feedback from preparation/mock and optional anonymized real experience categories informs future gap corrections, not collection of confidential exam contents.

## I5. Freeze execution plan — reuse first and prove real production readiness

**Do not authorize launch from this PRD, a demo, screenshot, bulk schema passing, payment interest, 10k waiting-list claim, or successful build.** Owner says approximately 10k users are waiting; that is a founder-reported opportunity, not independently verified concurrent usage, confirmed revenue, or tested capacity. Launch workload and revenue forecasts must use measured registrations/activation/usage and actual verified paid entitlements/payment reconciliations; don't substitute projected sales. Full curriculum is target; gate public availability to real verified coverage with honest missing/coming-soon labels, and avoid selling functionality not supported. Founder has final go/no-go decision based on current evidence.

**Required execution order (timebox and parallelize disjoint owners without rewriting):**

1. **Freeze / reconcile day 0:** inspect actual main and active worktrees before modifying; map existing 2,000 reference manifests, source drafts, branch content, existing DSA/SQL/compiler labs and canonical bank to named G/H/I models. Preserve unique work, retire duplicates only after exact references/tests, track missing, source found, mapped, content reviewed, approved, E2E verified, blocked separately. No deletion of BountyOps or live runtime packages without verified separate procedure. Build source-bound gap ledger with actual module and question roles, release version, provenance, family and owner; no mass rewrite, no invented approvals. Current code may have frozen allocation different from new design plan; map accepted rollout target intentionally, do not mutate allocation constants or live data behind teammates.
2. **Golden vertical slices, first priority:** use one representative actual released learner path each for code/Java, C/C++/Python where claimed, DSA, quant, constraint reasoning, verbal, SQL, CS and mock/interview support. Validate recorded outcome, direct independent pass/fail, cause uncertain/probe, formative repair, fresh retest, delayed due review and updated recommendation, real authenticated DB, cross-device resume and privacy boundary. Include runtime failure and missing family, no AI provider, network outage, unsupported item, reduced motion and mobile. If broken, fix canonical engine/adapter once and regress all shared consumers; verify no duplicate router, bank, renderer, grade/evidence/orchestrator. Don't bulk author 500+ before golden proof.
3. **Content path:** run deterministic source/schema/manifest validation at full inventory, actual answer/key/hidden case verification, independent family separation and human/content review; preserve provenance and quarantine. Prioritize C outcomes and company-role-required applied variations. Only original reviewed/authorized tasks; no LLM canonical key/approval. Every coding/SQL claimed language/dialect case verified on actual authoritative version and representative reference/wrong candidate; sample-visible output parity. Independent grading and family exposure gates, exact source hash. Record content counts separately for physical files, unique lesson references, named outcomes, actual reviewed and approved release, verified e2e and distinct initial/retest/retention supply. Missing model doesn't become magically completed. Work in small bounded batches, stable source manifests, coordinator verifies and merges reviewed PRs.
4. **Integration and scalability:** validate real login/logout/authorization, onboarding, planning, dashboard, lessons/practice, assessment, repair/retention, company mock, subscription/payment events, quotas, founder access. Actual PostgreSQL integration migration, RLS/role tests, idempotent authoritative grade/evidence/reward, no race duplicates or hidden keys. Benchmark actual frontend device/network, API, DB, compiler package delivery, queue and judge under target load. Use H/F gates, stable API/DTO and preserve cache policy. No production mutation authorized by document.
5. **Staged rollout / release:** capture exact tested commit, content release and runtime hashes; staging with representative users and actual flows; explicit go/no-go. Start controlled pilot with reviewed available content, monitor errors, queue, DB pool, latency, signup/grade and paid entitlement reconciliation, pause capacity if measured thresholds violated. Expand only after representative load/soak and real metrics under bounded cohorts (e.g. 100 → 500 → 2,000 → broader up to declared demand; illustrative cohorts not actual enrollment or a promise). Record rollback/change migration and payment incident plan; allow feedback and transparently mark unavailable topics. No fake "complete A–Z" marketing when missing.
6. **Scope change control:** curriculum v1.4 now frozen as design. Fix real correctness/education/availability defects; new model only with documented reason/placement role and explicit owner approval. Prioritize launch-blocking defects over cosmetic enhancements. Each reporting agent sends exact branch/commit, paths intentionally changed, tests executed including real results, what is verified, blockers, revert path and cross-owner contract changes. No broad redesign, no rewriting shared files or competing PRDs. No claim of completed work from agent summary alone; verify actual artifacts, tests and live/staging state. Security/privacy, accessibility, assessment integrity and protected tests are non-negotiable.

### I6. Final measurable go/no-go gates

Use existing repo gates and F6 budgets with actual environment and observed evidence. The following are required decision groups, not outputs of this doc. If a target fails, explain and block affected feature/rollout, or scope down safely with explicit founder review; no bypass of grade/security/payment correctness. Current actual status must be gathered from repo, CI, staging, content manifests and deployed service, not historical reports.

| Gate | What must be demonstrated before declaring readiness |
|---|---|
| Content and curriculum | G/H/I named coverage audit, real canonical module/question mapping, independently reviewed items and source-hash approval, published eligible counts and exact available scope. For any released model, initial independent/retest/retention supply distinct from exposed families, reviewed precision/ambiguity, correct tests; no release from unapproved drafts, no empty stub or fabricated model. |
| Student journey | Actual authenticated browser journeys on representative constrained mobile and desktop for all enabled streams; resume across sessions, current plan/ribbons, compiler visual clarity, real correct/incorrect outcomes, missing pool/blocked state, repair/retest and due review, access controls, reduced motion, no keyboard dead ends. |
| Judge and compiler | All claimed language/runtime versions independently executed for selected reference corpus and counterexamples, visible sample + at least two distinct private tests and scale coverage, private tests never transmitted, stdout/error/cancel/parity, unsupported cases blocked, immutable package hash/CDN integrity, measured cold/warm latency/bytes. No local cleanup on unverified delivery or active worktree path. |
| Database and evidence | Real PostgreSQL integration tests with test accounts and least privilege, reversible migrations, atomic write/retry/version semantics, duplicate/out-of-order grade attempts, canonical evidence/plan/retention projection and one reward effect. Cross-device progress, owner boundaries and no secret material in logs/analytics. Appropriate query plans and pool/lock behavior under workload. |
| Auth, payments and Pro | Auth ownership and session behavior, test-mode or approved safe payment flow + verified signature/replay/idempotency, retry/refund/failed/pending handling under actual provider policy, no client privilege escalation, verified entitlement expiry/quota/rate limit and accurate user feedback. Finance/founder view uses reconciled actual provider data only; no claim of paid revenue without evidence. |
| Capacity / operational readiness | Use actual staged load ramp with synthetic non-sensitive test accounts and realistic task mix. Separate 10k registered/waiting users from simultaneous sessions/requests per second; model cohort sizes, burst logins, lesson/CDN reads, API/DB traffic, compiler downloads/run versus judge submissions. Record users, request rates, p50/p95/p99, error %, queue age/depth, saturation, DB/CPU/memory/connections, cold/warm and cache behavior. Set safe rollout ceiling from measured system, backpressure, rate limit and rollback results. No claim of 10k concurrent capacity without an actual matching test. |
| Error and privacy operations | Actionable sanitized error and performance telemetry, incident owner/on-call/rollback steps, backups with restore verification, admin RBAC and audit, minimal collection, no raw private answer/question/code logs, consent/retention policy and deletion/export boundary. No hidden provider/model dependence for deterministic core. |
| UX / content clarity | Real visual walkthroughs of lesson, independent assessment, repair and dashboard, clear semantic motion and task focus, accessibility and responsive constraints; original Java example behavior intact. Test loading/error/offline/empty/slow/limit settings and prevent layout shift; no decorative fake progress, generic duplicate screens or overwhelming syllabus. |
| Revenue and user trust | Clearly define paid versus free features that actually work, correct access/payment receipt/entitlement and failure messaging, no unavailable advertised feature accepted as complete, real analytics with denominators and freshness. Acquisition/waitlist interest and stated expected revenue not booked revenue or guaranteed payment. |

**Final coordinator report:** one short canonical status per batch with tested commit/content/runtime versions, model-level coverage + independent supply per domain, real E2E flows (pass/fail/blocked), load/performance evidence, risk/owner/next action, exact release scope and explicit deployment decision. No agent may promote unverified content, fabricate test evidence, claim the curriculum/runtime is fully ready or deploy because time is short. Preserve current branch work and BountyOps. The user requested the ultimate placement product—not unlimited scope churn. This final PRD version is the implementation contract for subsequent work; additions require documented evidence and founder approval.

---

# Appendix J — FINAL implementation playbook: screen behavior, module recipes, intelligence algorithms and acceptance fixtures (2026-12-30 IST)

**Binding v1.5 design refinement requested by founder.** Appendix I froze broad scope; this refinement answers the remaining implementation ambiguity rather than introducing another platform architecture. J is the actionable implementation specification. Preserve all G/H/I topic names, source evidence, 504 canonical skill registry, original Java notebook, source approval boundary, existing modular monolith and Gamification Law. Read actual code, current policies and AGENTS before changing owner modules. These requirements describe intended behavior, not existing implementation. Where an illustrative type, route name, event name, threshold or UI token differs from a verified existing contract, map it through the existing owner rather than create a duplicate or silently weaken the existing policy. Any policy change must be reviewed and versioned. Do not use LLMs for canonical bank authoring, tagging, answer keys or approval. BountyOps excluded. No live deployment authorized here.

**Small coverage increase, not endless scope change:** retain 1,311 named teaching/transfer targets, add 48 placement-relevant composition/checkpoint blueprints in J1 (1,359 named targets, not distinct skill IDs). Expand planned teaching slots modestly from 2,158 to **2,200**; expand question design budget from 15,000 to **15,500** (7,950 formative and 7,550 reserved independent). These are provisional planning quantities, not proof of actual inventory, reviewed supply, released content or independent family distinctness. Reuse and reconcile existing 2,000 references plus all other sources first. Never make files/IDs to satisfy a number. G/H/I original allocations remain historical, J1 is authoritative current design envelope. Stop broad redesign after J; new requirements only for demonstrable placement/educational/production defects with owner approval.

## J1. Small final increment of concrete integration tasks

Each row below describes an actual task archetype with a discriminating check and an original question authoring brief. It intentionally connects existing outcomes in a different problem context, not a claim of 48 new canonical concepts. Independent items are authored/reviewed separately, source-hash verified, not the exact teaching example. Use the same one visible + at least two private cases contract for executable items (additional adversarial tests when needed). Roles and priority follow G/H/I evidence; no fabricated frequency. All 48 are Applied transfer unless pre-existing policy says otherwise.

| Domain | Prior named targets | New | Final | Formative | Reserved independent | Total items |
|---|---:|---:|---:|---:|---:|---:|
| Quantitative aptitude | 338 | 0 | 338 | 1200 | 1200 | 2400 |
| Programming/CT/pseudocode | 215 | 8 | 223 | 1840 | 1740 | 3580 |
| DSA | 232 | 8 | 240 | 1650 | 1550 | 3200 |
| Logical reasoning | 131 | 8 | 139 | 785 | 685 | 1470 |
| Verbal/communication | 123 | 8 | 131 | 735 | 635 | 1370 |
| SQL and DBMS | 92 | 8 | 100 | 640 | 640 | 1280 |
| CS/OOP/SE/interviews | 180 | 8 | 188 | 1100 | 1100 | 2200 |
| **Total** | **1311** | **48** | **1359** | **7950** | **7550** | **15500** |

42 added provisional teaching slots by existing cohort (not new file mandate): CT +2, pseudocode +2, C +1, C++ +1, Python +1, Java +1, DSA +8, reasoning +6, verbal +6, SQL +4, DBMS +2, OS +2, networking +2, OOP +1, Git/SE +1, interview +2. Quant remains 338. Allocation by source review may be consolidated when complete independently demonstrable outcomes remain covered; not a reason to reduce coverage. Update existing frozen code allocation only in a separately approved/tested implementation change.

| Stream / model variation | Original task archetype and discriminating check |
|---|---|
| Code — mixed token and line invoice parser | Read count, record ID as text (leading zeros), amount as integer and description with spaces; compute matching total. Test empty permitted description, whitespace and large sum. |
| Code — repeated function judge contract | Given operation batches, return independent results without retaining old state across two invocations. Test global accumulator and empty valid batch. |
| Code — trace side-effect safe rewrite | Compare explicit sequential updates with ambiguous language expression; fix to match specified operations and test actual selected language. |
| Code — overflow-safe threshold classification | Classify large quantity×price with a valid wide representation; compare cast-before vs cast-after multiplication. |
| Code — Java text+integer state transition | Parse menu commands and raw labels with Scanner; distinguish newline consumption versus missing record. |
| Code — C/C++ bounded buffer and result output | Copy allowed input with terminator/capacity, count processed bytes; test exact capacity and rejected input. Do not execute unsafe examples uncontained. |
| Code — Python nested records / alias transfer | Construct independent rows, update exactly one record, verify others unchanged; contrast shared-list multiplication. |
| Code — failure isolation and regression | Fix a program that correctly handles sample but fails second batch; require regression and unchanged valid behavior. |
| DSA — frequency and interval combined report | Find a best group inside a bounded window with deterministic ties; check incoming/outgoing counts and last window. |
| DSA — prefix map versus two pointers decision | Signed entry sequence and exact target count; demonstrate counterexample to unjustified monotonic movement, select viable approach. |
| DSA — heap/top-k and stable ranking | Choose k records by score and stable ID tie policy under large stream; verify memory bound and duplicate keys. |
| DSA — graph state dimension | Reach target with limited special transitions; distinguish visited vertex from visited (vertex,state), test unreachable and revisits. |
| DSA — DP recurrence and reconstruction | Select nonadjacent tasks with reward under explicit tie policy; return optimal value and valid selected sequence. |
| DSA — interval scheduling with weight | Compare greedy by finish time vs optimal weighted schedule; test counterexample and endpoints. |
| DSA — trace-model to code without pattern label | Unlabeled original scenario needs a structure/invariant chosen from constraints; test true wrong-model failure and scale. |
| DSA — memory/time budget tradeoff | Select among brute/linear/logarithmic approaches under actual constraints; independently verify both correctness and cost assumptions. |
| Logic — schedule + exception | Allocate three events per stated time/precedence and exception; independently verify unique query, not only a full arrangement. |
| Logic — ranking + capacity | Find minimum possible rank under joint order and quota clues, enumerate small valid solutions. |
| Logic — family + direction | Combine relation graph with movement only if all stated roles unambiguous; distinguish relationship vs position evidence. |
| Logic — statement inference with qualifier | Identify claim that must follow even when a plausible alternative could hold; countermodel check. |
| Logic — data sufficiency with separate statements | Check one statement, then both; construct two feasible worlds if insufficient. |
| Logic — visual rule switch | Original two-rule figure transformation; verify rule order and accessible textual representation. |
| Logic — record checking under time | Compare bounded records and select mismatches; track accuracy vs elapsed time separately. |
| Logic — mixed choice of model | Unlabeled sequence, arrangement, propositional and spatial tasks; independent skip/review and no vendor test imitation. |
| Verbal — agreement in contextual email | Repair head-noun agreement and preserve business intent; independent unseen sentence, no dialect ambiguity. |
| Verbal — timeline and pronoun repair | Correct tense and referent jointly in short message; require meaning preserved. |
| Verbal — cloze with subtle contrast | Choose connector and word sense from paragraph evidence; independently reviewed unique choices. |
| Verbal — paraphrase with quantitative qualifier | Distinguish all/some/only and reported percentage point wording; do not add causal claim. |
| Verbal — paragraph coherence with exception | Reorder sentences with clear antecedent and exception, validate alternative sequences. |
| Verbal — multi-source workplace memo | Infer action from short original table and memo with missing facts; distinguish evidence from assumption. |
| Verbal — spoken clarification and response | Hear/read request and ask one missing requirement, give concise response; reviewed rubric and accommodation. |
| Verbal — technical explanation for different audiences | Explain same actual algorithm to nontechnical and technical listener, no invented interview score. |
| SQL — latest per entity then group | Select latest record with explicit unique timestamp tie, then aggregate; test multiple records and missing entities. |
| SQL — optional matches and conditional totals | Preserve zero-order entities with a left join, apply correct filtering and null behavior; detect fan-out. |
| SQL — compare grouped ranks | Return top distinct score per group and tied rows under contract; verify rank distinction. |
| SQL — invoice reconciliation | Combine detail lines, discounts and adjustments; preaggregate before join; exact precision. |
| SQL — empty and missing set cases | Find entities meeting every stated requirement, explicitly handle empty requirements and null lookup. |
| SQL — transactional two-step operation | In isolated fixture apply updates, force constraint failure and verify rollback of both effects. |
| DBMS — schema change without data loss | Add a field/constraint safely across old/new clients; explain backfill, validation and tested rollback. |
| DBMS — concurrent counter update | Demonstrate lost update in controlled two-session fixture, repair with canonical atomic/optimistic approach; no live DB changes. |
| CS — scheduling with late arrival and idle gap | Calculate wait/turnaround under declared policy; correct chart starts at actual arrivals. |
| CS — page fault vs cache miss | Trace given address and memory states, classify fault correctly (no incorrect equivalence). |
| CS — resource order and bounded retries | Analyze lock wait and retry example, distinguish deadlock/timeout and duplicate side effects. |
| CN — request fails at different layer | Follow DNS→connection→TLS→HTTP→app; identify observed failure only, not infer unsupported cause. |
| CN — authenticated cached resource | Decide safe public/private cache keys for example request; test two users never share private data. |
| OOP/SE — refactor tested policy change | Separate strategy from UI and add one new case without changing existing behavior, show regression. |
| Interview — cross-question on actual project | Explain one feature, schema, correctness/security and known limitation with evidence, then respond to new requirement. |
| Interview — live debugging and explanation | Reproduce bounded failure, state competing causes, isolate test, repair minimally, explain tradeoff and actual result. |

## J2. Universal application shell and visual interaction system — implementable layout contract

The product is mature, light and engineering-student focused. The original Java notebook is the reference for density, typography, semantic motion and hands-on learning, not a second app. Use existing UI token definitions; if absent implement proposed palette once as semantic tokens with contrast verification: paper warm ivory #F7F8F5, panels #FFFFFF, ink #172528, secondary #526467, edge #D8E0DC; accents cobalt #345DA7 (programming), amber #945C16 (quant), teal #176C70 (reasoning), aubergine #74468A (verbal), terracotta #9C492D (SQL), slate #4B5C74 (CS), forest #246B48 (verified success), ochre #8A5A13 (needs work), muted red #A53B38 (error). These are proposed design defaults, change through accessibility and actual prototype review; do not hardcode locally or recolor every view independently. Status uses icon + explicit word as well as color. Content uses calm readable spacing; no fake AI badges, decorative labels, fantasy worlds, gradients/particles, autoplay celebration or loud motion. Navigation is a durable tab selection with aria-current, user preference and URL; no state lost on route switch.

**Layout defaults, adapt to current components:** desktop at ≥1024px has left rail (expanded roughly 220px, collapsed 64px), top bar search/profile/action, main region max width appropriate to workspace (reading ~72 characters per line, technical lab full width), optional right context inspector only when needed (280–340px). Tablet uses compressed rail or drawer; mobile uses accessible bottom navigation for Home/Learn/Practice/Revision/More and other destinations in drawer; safe area, sticky primary action when useful, vertically scrollable content; editor/visual/output tabs rather than tiny side-by-side panes. At narrow viewport, no horizontal overflow except intentionally scrollable code/table with accessible navigation. Profile and search never block practice; active independent assessment uses distraction-limited chrome but accessible exit/confirm/resume rules. One primary action per surface, no redundant panels. Use semantic landmarks and visible focus, screen reader announcements for result/status not every animation frame.

**Motion contract:** proposed 120–180ms state microfeedback, 180–260ms tab/route transition, 280–450ms semantic scene transitions where useful; use GSAP on existing animation owner, transform/opacity for layout, only animate current step/active viewport. No compulsory scenic intro; allow skip, instant reduced-motion equivalent with same state/result. Use FLIP/reflow transition when actual layout changes (e.g., expansion of current path node), synchronized line/variable/output timeline driven by discrete reducer events not visual timing. Play/pause/step back/step forward/seek/replay/reset/speed (default 1.5×) on genuinely step-based scenes, controls hidden if not applicable. Speed changes playback only, never logical state, and seek uses nearest deterministic checkpoint; cancel pending animations and callbacks on session/route change. Animation must not hide information or fake mastery. Maintain state/version and focus across tab/mobile switch. Keyboard alternatives for drag, controls and diagram; visible text label/readout for every important state. No per-model new animation engine or imported whole syllabus in startup.

## J3. Screen-by-screen functional specifications

All screens have explicit loading, empty, blocked/unavailable, stale/offline, retry/error and permission states. Render last valid owner-scoped snapshot only with freshness/sync state; never persist private answer/hidden tests, unauthorized data or official grades in browser cache. Use existing routers and components (logical screen names below, not instructions to invent new route paths). User actions define state transitions; success means actual response/result, not animation. Each row is a minimum end-to-end feature contract; tests must assert actual visible behavior + durable canonical state when applicable.

| Screen and main layout | User actions and precise behavior | Data boundary, error state and acceptance |
|---|---|---|
| Landing | Show product promise through one real accessible working mini interaction, clear CTA, plan scope and truthful preview; optional skip intro. | Public immutable preview only, no protected grades or fake traction. CTA leads to real login. Test no intro trap, no motion, mobile. |
| Login/session | Google sign-in through existing Supabase owner, clear OAuth redirect, restored intended allowed route, logout action. | Actual auth callback/user, expired session and retry; no fake login/local role, no open redirect. Verify two users isolation and logout clears scoped cache. |
| Onboarding stepper | Year→goal→language (only supported for chosen track)→experience→minutes/days/deadline→optional role/company→preview. Back/edit/skip optional fields; short unobtrusive optional probe, first Today action. | Save versioned preferences through canonical owner, preview deterministic; self-report is not mastery. Resume interrupted form; invalid minutes/date explicit, unsupported language disabled with reason. Test changed language/goal retains previous learning evidence. |
| Today | One next action prominent with model name, estimated minutes, why, progress evidence label; resume exact open action; compact due/repair and alternate list, expandable week; time edit. | Load real plan and freshness; launch server eligible action, resume valid encounter, defer with reason/replan; stale response cannot override revision. Zero time/empty pool suggests eligible reference or rest, not fake task. Test after real grade and due review. |
| Journey / curriculum | Top segmented goal/selected language, scrollable parallel lane ribbons (small neighborhoods). Show named unit/topic, prerequisites, current action, completed learning vs proof; optional full list + search. Select node opens detail then open eligible module or prerequisite. | Actual graph/availability/evidence and version. Locked reason from graph, missing source explicit; no arbitrary XP gates. Test path from beginner to independently completed downstream and branch when selected language changes. |
| Subject studio | All streams have same shell and distinct accent. Sticky section nav (Learn, Practice, Reference, Progress; company filters optional). Topic groups, current suggested module, useful variants, evidence/importance and counts only if trusted. | Query scoped published supply, pagination, selected filters URL state; no uncertain company claims. Topic opens shared Lesson or filtered Practice. Scroll-activated indicator animates only active section. |
| Lesson | Header topic/goal + beat navigator, main scene and concise text, optional notebook context/variables/equation; primary action advances only after required response, learner can back/pause/reset, dismiss Cresnel. Separate recap and independent assessment entry. | Session version and exact scene/action checkpoint; reducer replay, save meaningful actions, not animation frames. Exit/resume changes no mastery. Test prediction incorrect→contrast→correct formative→assessment still unknown. |
| Practice catalog | Search/filter by domain, topic, pattern (hidden in mixed challenge), difficulty, language and supported role. Select question; mode distinction Guided practice vs Independent challenge; pagination and degraded offline reference. | Public released DTO only; question family exposure and mode server authorized, no private keys cached. Search results show real counts/empty/loading; switching filters doesn't submit work. |
| Question workspace | Problem statement with constraints, input/expected output when applicable, scratchpad, optional formative hints, editor or interactive response, Run (public), Submit (independent when mode), after-grade explanation + alternate method and complexity if meaningful. | Run output never grade; submit creates immutable encounter binding. Prevent double click effect, show pending/cancel policy, stale version/limit/infra error separately; never show private test input. Test correct, wrong, assisted, duplicate and reloaded result. |
| Compiler/lab | Language selector only supported, per-language draft, sample/custom input, Run/Stop, output/diagnostics pane, optional real supported trace or clearly labeled teaching simulation; full-screen toggle. | Selected runtime manifest integrity and cancellation; changed language/run ignores old messages, preserves other drafts, one visible sample plus authoritative protected checks when official. Test stdout/newlines, timeout, actual compiler error and no network/secret access. |
| Independent assessment | Distraction-limited shell, explicit purpose/no hint, question count and actual timer if applicable, one sample for executable question, navigator according to policy, confirm final submit. | Server encounter owns time/grade/family/reservation, reload resumes immutable question/version; no hint/solution/semantic answer highlight. Offline cannot fake grade. Test submit/retry/concurrent devices, deadline, canceled or failed judge remains pending/invalid not academic failure. |
| Results | Score with evidence type, per-model outcome, verified status, permitted public feedback, next action. Wrong result shows what is known (e.g. boundary failed) and suggested probe, not guessed diagnosis. | Actual server result + projection revision. Private cases redacted. If awaiting evidence write, show pending/retry, not mastery. Test duplicate refresh produces 1 record; only appropriate skill changes. |
| Repair studio | Compact contrast based on supported hypothesis, one discriminating probe if unresolved, one focused model exercise with scaffolding, fresh retest CTA; optional step back to prerequisite. | Review hypothesis and available repair recipe, closure only fresh accepted evidence under actual policy. If unknown choose neutral contrast, if no retest show real blocked state. Test repeated failures do not trap student or erase unrelated mastery. |
| Revision | Due today/overdue, formula/model cards and memory status, short retrieval card action, reference mode explicitly assisted; choose review or defer. | Canonical SRS owner, due schedule, genuine elapsed-time eligibility, no browser-clock grade trick; review scheduling distinct from retention proof. Test stale/duplicate return and cross-device state. |
| Progress | Named subject/levels/learning vs independent vs retained, coverage and age, drill-down actual attempts/repair/due reviews; selected goal and date. | Server projection, explicit unassessed and unavailable denominators, no hiring probability. Test observed evidence, compare goal change, reveal no other account/private answer. |
| Placement | Target list role/date/source confidence, shared pathway gap list, readiness per round, company-relevant patterns and mocks; switch role without duplicating learned state. | Dated verified scope or clearly generic practice. No fabricated exact test config, question frequency or cutoffs. Select eligible mock and compare actual section result. |
| Mock assessment | Declared section rules/time/allowed resources, locked start rules, real timers/section progress, code/SQL as applicable; review and compare after final commit. | Snapshot versioned blueprint and eligible family pool, no silent item replacement mid-attempt. Partial result on policy/time expiry, actual grades and evidence only. |
| Interview/career | Choose technical, live code, project, HR/communication; original prompts and follow-up, response area/editor, rubric view after attempt, optional recorded voice with consent. | Factual/executable supported grade authoritative; subjective rubric human/validated else formative only. No fabricated CV, emotion/personality/hiring score. Test optional features disabled when unsupported. |
| Profile/settings/support | Edit goals/schedule/languages/playback/accommodation/preferences, privacy/export/deletion flow as policy, billing history/free/pro and logout, error reference support. | Versioned server preferences and actual entitlement state, privacy role boundary and audit. No direct override of scores/role. Test update conflict, signout cache, subscription changes. |
| Paywall/checkout | Show only verified available features, actual limits and pricing, explicit checkout and pending success/failure/retry; no deceptive countdown. | Use existing provider and server signature/event idempotency, don't grant Pro from callback client or optimistic UI. Test fake webhook, duplicate, failed/pending/refund/expiry and user-visible status. |
| Founder/operator (separate RBAC) | KPI/date/cohort filters, release coverage/drill-down, actual funnel/repair efficacy and runtime performance, content risk queue, entitlement/payments reconciliation, feature health and error references. | Existing protected admin routes, aggregates and minimal role-authorized drill; no raw code, answers or PII in general analytics. Missing data N/A. Verify learner cannot access; filters/pagination/denominators correct; source/version real. |





## J4. Module-level implementation recipe and data contract (all 2,200 planned slots)

**Do not generate 2,200 separate UI pages or independent copies of engines.** Each module is its own content object/profile, loadable by stable existing canonical ID and immutable published version. Actual existing schemas/DTOs are authoritative; reconcile fields below by adapter, add only missing necessary fields after review. Conceptual shape (not new database schema, not executable source, no client answer keys):

- identity: existing module_id, source_path/hash/revision, title, subject, named model/variant, primary canonical learning outcome and reviewed secondary objectives, role relevance/source confidence, difficulty, estimated minutes, prerequisites, next/mixed transfer references, supported language/dialect/primitive/versions, availability and review state.
- teaching: short goal and motivating scenario; definition/interview line; conditions/invariant; sequence of semantic beats with stable IDs, required response type, initial deterministic scene inputs, allowed action types, pure reduction rule and accessible text; worked example reference, prediction/distractors with reviewed feedback, practice variants, hint ladder, bad example/break contrast, guided repair references, novel formative transfer, recap/mind-map and formula/concept card.
- evidence binding (server-side/never packaged in public DTO): assessment policy/eligible independent families and outcome attribution, answer/reference/test/rubric version, exposure restriction, misconception hypotheses and probe-family references, repair route map, fresh retest/retention eligibility, known limitations and confidence rules. Separate public teaching assets and private reservation/keys.
- scene state: version + semantic initial inputs + discrete step cursor/actions + bounded checkpoint; actual supported runtime result/trace provenance and completeness when needed, authored model explicitly labeled. User draft separately scoped. No untrusted executable JS or HTML in content, no state container per lesson.
- release evidence: schema validation, exact source hash, actual reviewed educational correctness, accessibility and interaction tests, verified assessment supply, judge parity as applicable, real connected learner path and owner/reviewer confirmation.

**Common module layout:** header shows title, one intended outcome and time, stage indicator named Feel/Discover/Predict/Build/Break/Transfer/Return. Body uses concise context and one dominant student interaction; optional inspector contains model values/variables/steps; action bar shows Back/Next/Check/Run as stage requires. Desktop technical notebook uses left code/trace area and right concept/output area; narrow mobile tabs maintain same session. Non-code uses scenario/model/answer panes, not unnecessary editor. Clear explanation between interactions, definition/interview line and conditions highlighted only when useful. Cresnel appears at semantic anchors, offers nudge or brief clarification, dismissible with no modal trap. Never show all answers during prediction; after commit show explanation conditional on choice. Lesson retains exact progress and partial answers where allowed, explicit retry and reset, no auto-advance because animation ended. End shows learning-complete (not mastered), 3 short recap statements, related previous and next concepts, optional revision pin, and separate fresh independent assessment CTA. If independent supply absent, label no official check and route to eligible formative practice; do not count module as fully releasable.

| Beat | Exact required behavior | Gate / failure flow |
|---|---|---|
| Feel | Present concrete small scenario, one intuitive question or sample story; student can interact with a value before formal definition. | No gate on guess unless intended, no mastery. |
| Discover | Explain named rule with editable parameters and synchronized labeled trace; show relationship / invariant, assumptions and correct terminology. | Learner can step, reverse, reset; validate parameters before mutation, do not destroy progress on invalid entry. |
| Predict | Offer specific prediction before reveal (output/next step/result/constraint/conclusion). Commit response then replay and explain, show why misconception option fails. | Save formative answer/assistance/exposure; no change to independent evidence. |
| Build | Learner constructs model/solves equation/edits code/places objects/changes query. Validate input state, public Run where appropriate, give graduated hints only on request. | Real compiler or model outcome, precise feedback. Wrong does not end session; bounded retry/optional contrast. |
| Break | Introduce one deliberate contrasted bad assumption or faulty snippet; invite prediction, then show actual or labeled model consequence. | Mark formative exposure, isolate failure. Avoid intentionally unsafe execution; no false arbitrary AST. |
| Transfer | Different context/constraints without same answer structure; learner attempts before help. If help used, explicitly formative. | Can defer or review. Record attempted/no answer/success separately, not mastery. |
| Return | Concise recap, conditions/definition/interview answer, mind-map of actual links and one recall question. | Commit learning-complete; next action based on planner evidence, not badge. |
| Independent | Server-issued fresh family and separate assessment UI; no teaching panels/pre-highlight, no hints. | Accepted grade→evidence; wrong or uncertain→candidate probe, missing pool→blocked; real result only. |
| Repair/retest | Targeted contrast and probe if needed, then fresh independent item from eligible family. | Repair completion formative; close misconception only after valid closure policy. Retention due later. |

## J5. Golden teaching recipes — exact interactions by domain

Each example below is public formative (not actual hidden assessment family or authorized content release). Reuse original reference when available; examples illustrate the minimum UI and semantic interaction contract, not an order to replace pinned notebook. Each contains distinct input/action/state/output, known misconception, repair and independently assessed transfer intent. A Codex implementation must connect actual existing source and test the entire lesson→assessment→repair→retest→revision path, not create standalone demos.

**1. Coding foundations (Java input).** Feel: learner enters a name with spaces after an integer count, asks why reading seems surprising. Discover: notebook shows source spans, separate input cursor strip and variable cells; step through Scanner token read, cursor remains before newline, nextLine consumes remainder. Predict: input "3" then "Ada Rao"; what will first nextLine return? Commit before trace. Build: modify read sequence, Run actual Java runtime (not hardcoded output), show stdout/newline and diagnostics. Break: remove deliberate newline handling, replay actual known example; contrast wrong read method vs invalid input. Transfer: form with a count and full label in different context, output one record per line. Return: rule says token read and line read have different boundaries; state convention. Independent fresh source/task checks parsing and exact output with one visible and ≥2 protected cases. If wrong, probe choose between incorrect token/line cursor and wrong number of records; repair only supported mistake; retest new family. If arbitrary instrumentation unsupported, real output and labeled authored cursor model, not invented live trace. Tests: actual multiline inputs, empty allowed label, multiple cases, cancel stale output, mobile editor tab, resume exact step.

**2. Programming loop bounds (all supported languages).** Feel: select 4 labeled cards, want each unordered pair. Discover: i and j flowchart plus index table, dynamic n, visited pairs grid (diagonal forbidden, upper triangle). Step i, j, condition, body, update and output in order. Predict how many pairs with n=4; formula n(n−1)/2 under distinct indices. Build: complete condition j<n, execute actual code for chosen language. Break deliberately j<n−1; visualize omissions with correct model: (0,3),(1,3),(2,3) missing. Transfer: use different predicate or rectangular matrix traversal. Return: last legal index n−1, loop test excludes n not n−1. Independent fresh variant verifies bounds and predicate; probe distinguishing inner termination vs reset j vs counter. Repair contrast on small grid, retest fresh family. Acceptance: n=1/4 and defined empty contract, exact visited pairs, backwards/seek/resume same state, no fabricated trace.

**3. DSA fixed sliding window.** Feel: compare 3 consecutive daily reading totals; visual array cells and bounded window. Discover: input [3,1,5,2,4], k=3; sums 9,8,11. Step remove outgoing/add incoming, current sum and best independently. Predict next sum, not answer already displayed. Build implement or manipulate window, compare brute counts vs rolling operations (symbolic not fake wall-clock). Break update order/index forgetting last window; show why invariant fails. Transfer changed constraint/ties, choose earliest maximum if specified. Return: maintain exactly k elements, fixed-size works with signs; variable-size monotone condition requires appropriate constraints. Independent fresh task include boundaries and scale; wrong result probe initial window vs update vs strict bound/tie; repair targeted; retest. Test k=1,n, invalid per contract, negative values and no stale state.

**4. Advanced DSA graph + DP labs.** Graph scene uses labeled node, directed/weighted edges, queue/stack frontier and visited markers, distances, parent and state dimension, exact step selector; BFS model marks visited at chosen policy, compare DFS for reachability, not shortest path claim. Example a small graph with two routes; predict next frontier item/tie-defined. Build choose BFS vs Dijkstra according to edge constraints, actual code with input/visible output. Break using DFS for minimum number of edges or nonnegative Dijkstra assumption with invalid negative edge; reject unsupported condition, don't teach fake output. DP separate scene small recurrence table and dependency arrows; learner predicts one cell before reveal, alters state, tests 0/1 vs unbounded order with small counterexample. Independent fresh problems and private boundaries/scale; diagnosis state vs base case vs dependency order, repair small contrast, retest different task. Specialist only when ready, not mandatory beginner.

**5. Aptitude changed percentage base.** Feel: price 100→120→96, ask whether return to original. Discover bars with explicit baseline and percent slider; exact integer/rational arithmetic when possible, compare absolute changes and base. Predict result before reveal. Build manually select base and calculate; formula current×(1±r). Break treat both changes on original base, show 20 then 24, not 20 twice. Transfer different scenario (quantity given discount or reverse percentage) with no formula prefilled. Return formula conditions, percentage points distinction and formula sheet. Independent fresh family with different base relationship, reviewed private key/tolerance; error probe base-selection separately from arithmetic. Repair compare two labeled baselines and use neutral calculation practice if cause uncertain. Verify precision, accessible numeric input/slider, reset and no answer in independent payload.

**6. Quant work/rate and DI.** Work uses job units timeline and tanks with bounded fill, rate/time controls, worker join/leave schedule, signed inflow/outflow, update actual work state. For one fills in 4h and another in 6h under constant rates, display unit rates and sum, ask learner before solving. Break adding times or ignoring later participation. Transfer phase change and independent fresh problem, probe unit reciprocal vs schedule. DI scene readable chart and actual accessible table, click chosen row/column and denominator, compute comparison and show supported claim; break percent/share comparison across unequal totals; independent new dataset without evidence highlight. Validate exact units/precision and unknown cases. Both use same shared arithmetic/plot primitives, no new per-problem graphics renderer.

**7. Logical reasoning arrangement.** Feel: allocate three named jobs to distinct slots, give sufficient original clues. Discover board of slots, candidate choices, orientation arrow or graph relationships; select and drag/keyboard, undo, constraint violation highlights only formative. Predict forced relationship with enough clues. Build manually eliminate candidates, display explanation of directly violated constraint, do not auto-solve. Break change one clue/orientation, compare countermodel. Transfer new combined arrangement or statement sufficiency; Return "possible" vs "must" distinction. Independent fresh reviewed puzzle only show clue set and response board, no solution highlights; solver/verifier checks unique queried answer even if multiple full valid arrangements. Probe orientation vs implication vs omitted clue; repair targeted. Test ambiguous puzzle blocked, valid alternate accepted, keyboard placement, exact state resume and no hidden constraint key leak.

**8. Verbal and comprehension.** Feel original short workplace note: “Only the two pilot teams reported faster processing.” Ask what can be concluded. Discover sentence spans, quantifier and referent markers, learner selects evidence; show why broad claim not entailed. Predict one warranted statement before highlight. Build repair a sentence or order original clauses; keyboard ordering preserves meaning. Break overgeneralize to all teams; contrast scope. Transfer new passage with same inference skill but different content and no prehighlight. Return compact rule and linked grammar objective. Independent new original passage and privately reviewed answer/evidence; diagnosis probe reading qualifier vs unsupported causal inference vs vocabulary (not subjective intelligence inference). Repair appropriate contrast; retest unseen passage family. For writing/oral, rubric shows clarity/facts/structure and evidence, formative unless human/validated scorer. Test reading state preserved, text only accessibility and no hidden answers.

**9. SQL join and group count.** Feel: three customers, two orders for customer A, one for B, none C. Discover source rows with stable IDs, animated pair edges and result rows, choose join type, trace multiplicity. Predict row count before reveal. Build actual query against isolated fixture; output columns, null and order semantics, editor Run and compare public sample. Break COUNT(*) after left join vs COUNT(order_id), then filter in wrong clause; show row loss. Transfer unseen schema/report with different multiplicity. Return left joins preserve left entities only under correct conditions; aggregation semantics. Independent server SQL fixtures one visible + ≥2 private, actual dialect, duplicates/unmatched/NULL/adversarial. Diagnose multiplicity vs count-null vs filter placement via separate probe; repair one contrast and fresh retest. No production database execution; if unsupported, honest formative-only and no released authoritative assessment claim.

**10. CS/OOP/OS/networking.** OOP scene object identity/state and method call arrows, learner toggles class-vs-instance values, predicts dynamic dispatch then runs valid code; break static shared mistaken state. OS scene scheduling timeline, process arrival/burst/queue/current remaining fields, step time in declared policy, predict next event, calculate wait/turnaround; break neglect arriving process or idle interval. Networking scene request phases and data fields (DNS lookup, connection, TLS, HTTP, app) with explicitly simulated state; learner chooses observed failure from facts, not unsupported cause. Independent fresh scenario/rubric or executable when supported; probe object alias vs static, scheduler arrival vs quantum, network phase vs application error, repair small illustration. Validate actual program semantics, process tie policy and distinct simulated vs measured request.

**11. Interview and project rehearsal.** Start role-specific prompt grounded in reported model and chosen skill; actual task may be explain own project, articulate algorithm/invariant or write fresh code. Visible generic sample explanation unrelated to live answer, no scripted false résumé. User chooses text/code, optional voice with consent; ask follow-up only from reviewed prompt family and answer facts, no external model required for core factual checks. For code use authoritative judge and private tests; technical rubric (correctness, invariants, constraints/complexity, test reasoning, communication), subjective review only human/validated or formative. Repair recommends relevant model, then new prompt or fresh executable task. Founder sees aggregate outcomes, no hiring prediction. Test privacy, skip voice, no auto pass from time/fluency.

**12. Independent assessment and recovery UX reference.** Learner starts from mastered-looking lesson progress but evidence unknown; explicit fresh question allocated server-side. Submit wrong answer; response includes only safe feedback, not hidden case. Results shows "Not yet demonstrated" and factual reason. If hypotheses ambiguous select one neutral probe, if confirmed select small repair scene (not repeat whole lesson), mark repaired practice complete, then start new eligible family retest. If no fresh family show unavailable with eligible general practice, no XP/mastery. Accepted pass updates evidence, due review and plan; earlier failed history preserved. Test duplicate submissions, race, offline, session expiry and return across device. No hint assistance once independent encounter issued; any policy-invalid attempt not official evidence.





## J6. Intelligence implementation — actual decisions and state machines

**Canonical authority:** use existing planner/graph/evidence/cognitive checks/diagnosis/repair/SRS/official grader and release owners cited in §6, Appendix D/F. Algorithm below is a binding behavior contract, not a second implementation or permission to change validated statistical policy. Existing tracker six distinct observations = measured-level minimum, not always mastery; acquisition/follow-ups in inspected cognitive_checks require two distinct correct acquisition source-context families since last failed context before transfer/retention for that component; retention milestones 7/21/45 real elapsed days, earlier milestone where required. Existing diagnosis requires distinct-family evidence by policy (default two), confidence/margin and unknown hypothesis. Reconcile actual code/version and preserve stricter gates. If implementation has unsupported actions, return typed BLOCKED instead of fabricating data. No external AI required for these decisions.

### J6.1 Input state, derived output and independent stages

Maintain one learner read snapshot from canonical evidence and current release, not a client-created score. Separate:
- **Exposure/learning:** visited, attempted, formative assisted/unassisted; completed instructional beats; definitions and context; never proof of mastery.
- **Evidence:** accepted independently graded encounters with purpose, model/outcome, family and source version, correction/score/rubric, authoritative source, exposure status, timestamp/time policy, observation ID. A mixed item attributes specific outcomes only where rubric verifies separate behavior; one attempt never two independent observations for the same outcome.
- **Mastery/readiness:** canonical policy estimate, minimum eligible evidence count, measured/unknown state, qualification for component acquisition/transfer/retention, actual independent score, freshness and prior evidence history. No arbitrary weighted client progress, no mastery from one answer. For a user-facing progress bar use actual covered/required count, distinct evidence categories; denominator includes unassessed required outcomes and flags unavailable coverage (never inflate by removing it). Expose measured vs unknown separately.
- **Misconception:** hypothesis candidates, version/reviewer, evidence signals, alternate hypothesis, probe and actual result, confidence/policy, open/confirmed/uncertain/resolved; no uncalibrated model authority. Use existing canonical uncertainty and closure rules. A correct result can close only matching repair with valid fresh evidence; not unrelated weakness.
- **Plan and retention:** current goal/revision/timezone/day/time budget/track/language/role, active sessions/attempts, due obligations/eligibility, prereqs, active manifest and version, action list/reasons estimated time, deferred item; immutable past observations. Recompute affected state after accepted canonical mutation, not animation.

Conceptual stage state (map to current enum; not introduce parallel persisted states):

| Current state / event | Required effects | Next state / student displays |
|---|---|---|
| New eligible objective and Start | Open scoped session on exact released content version, persist session identity/initial checkpoint. | LEARNING; no evidence yet. |
| Commit formative beat | Validate action, version, revision, calculate semantic reducer state and record meaningful checkpoint; hints recorded exposure. | LEARNING or LEARNED, independent proof unchanged. |
| Complete module | Persist instructional completion only; planner or learner can choose eligible independent check. | LEARNED / ready for check; if no pool, BLOCKED with reference/practice. |
| Start independent check | Resolve server purpose, assignment/family eligibility, reserve item atomically with encounter and immutable policy; mark exposure under actual policy; return public DTO. | CHECK_ACTIVE, no coach/hints. |
| Submit independent answer/code | Idempotent submission, validate ownership/version/purpose/allowed deadline and input; put official grade/isolated judge into actual state. | GRADE_PENDING; reload same operation. No mastery from client. |
| Grade succeeds validly | Commit one canonical evidence observation/result and projections/obligations via owner transaction/durable outbox, reward law; record reason/version. | Evidence updated, learner sees individual result and appropriate next action; unknown if minimum not met. |
| Grade incorrect validly | Store actual wrong observation; evaluate reviewed hypotheses supported by evidence, choose probe or safe contrast; preserve unrelated state. | NEEDS_CHECK/PROBE or REPAIR_ELIGIBLE; not automatic diagnosis. |
| Grade infra/error/canceled/invalid | Preserve safe status and policy-appropriate retry; no academic observation or penalty, no duplicated reward. | PENDING/RETRY/BLOCKED/INVALID, not academic wrong unless valid grade. |
| Probe commit | Verify exact declared purpose, observed result and reviewed distinguishing condition, confidence per policy. | CONFIRMED → repair; UNCERTAIN → neutral contrast/other prerequisite/general support. |
| Repair completed | Save actual formative exercise progress/exposure and linked repair status; do not close diagnosis or award official proof. | RETEST_ELIGIBLE only if fresh eligible family exists; otherwise unavailable. |
| Retest accepted | Apply independent evidence only once; evaluate actual closure rule; update relevant obligation/outcome; if failed use bounded alternate help. | RESOLVED or OPEN/UNCERTAIN. Next action from planner. |
| Review due & completed | Schedule via canonical SRS; actual elapsed milestones, purpose/eligibility distinguish practice from delayed retention. | DUE / REVIEWED / RETENTION_VERIFIED only when evidence qualifies. |
| Goal/language/time changed | Rebuild action scope, retain evidence and valid active encounters under original policy. | New plan version, clear why; no false loss/reset of progress. |
| Content retired/version changed | Keep historical evidence/encounter integrity, prevent new assignments from retired content. Active attempt follows established immutable policy; unsupported version explicit. | Offer current approved replacement/reference without giving credit or swapping live exam question. |

### J6.2 Assessment selection and exposure control

Implement in existing official encounter/resolver/assignment path, not distributed frontend. Inputs: authenticated learner, requested purpose/outcome, release snapshot, target role/count/level, source/version and family mapping, all relevant exposure history and active reservations. Do not trust requested difficulty or client purpose for authoritative grade. Candidate selection gates:
1. Released trusted source hash and correct supported language/dialect/rubric/judge; explicit eligibility for requested purpose. Required graph/assessment prerequisites and learner requested role satisfied; role association scoped to actual evidence.
2. Exclude practice/seen solution/hint assisted/similar context family according to reviewed independence policy; no selecting same source-context with numbers renamed or multiple languages of the same exposed solution. Exclude past incompatible reservations, expired/unavailable content and missing key/test references.
3. Pick from bounded indexed candidate pool by requested objective and difficulty/transfer/retention policy. Tie-break stable on reviewed priority and eligible family, use server-owned selection seed if policy requires randomization. Reserve atomically and check family/idempotency uniqueness. Repeat Start returns same active attempt or explicit allowed alternative, never leaks multiple fresh items. Session snapshot public fields only. Track exposure on reveal even if abandoned according to policy; do not reset by switching browsers.
4. Grade via trusted owner, one visible sample and ≥2 independently verified protected tests per executable, extra tests required for complex correctness. Retain actual case coverage/rubric/versions private. SQL use isolated authorized data fixtures. Objective item key or reviewed comparator exact/tolerance/alternate valid solutions as defined. Wrong item due to source defect goes quarantine/invalid through reviewer workflow, reconcile affected evidence via current rules; do not keep wrong grade pretending valid. No exposure category upgrade by client.
5. If no candidate, return NO_ELIGIBLE_FAMILY / UNSUPPORTED_RUNTIME / NOT_RELEASED / PREREQUISITE_REQUIRED / POLICY_BLOCKED according to actual underlying reason. Show "No independent check available yet" and valid formative alternative; no fallback to practiced questions for official proof, no generic error or infinite retry.

**Independent grade result DTO (conceptual fields, map existing):** encounter identifier, submission id/version, status (pending/pass/partial/fail/infrastructure/invalid/canceled), permitted aggregate score and visible test feedback, safe error category, grader/version, source release, evidence commitment status/ID only to owner, next action or pending projection, correlation ID. Do not return hidden inputs/expected outputs, private families or protected rubrics during active attempt. Results after final grade may show reviewed public explanation that marks exposure, not reuse for new assessment. Relative speed shown only if actual measured and comparable context. Client retry uses same operation ID and idempotency owner; if already graded return same authoritative result and no duplicate mutation.

### J6.3 Adaptive learning orchestrator — deterministic allocation

Use existing daily_planner/preparation_schedule/adaptive_action_planner/candidate_catalog/curriculum_sequence. Proposed implementation refinement of current rank rules, no shadow planner: calculate eligible action candidates from owner state and release once per accepted projection revision/time bucket, index graph and candidate lists per release. One active prioritized action and short ordered alternatives. Concrete policy:
- Hard gates: actual entitlement, availability, expected time, role/track appropriateness, prerequisite policy, encounter state, purpose and independent supply. Explicit user-selected reference mode can view released concepts without proof; not same as unlocked independent task. Continue valid in-progress encounter under immutable timing policy. If no study minutes, return no new plan and due list.
- Prioritize immediate interrupted legitimate action when Resume chosen; released confirmed repair/fresh retest with evidence pending; due/overdue retrieval under actual scheduling policy; prerequisite blocker needed for selected goal; next high-value CORE model and independent check appropriate to current stage; applied/mixed role-specific action; optional extension. Within existing ranking logic, use stable tuple of current policy tier, due urgency, role relevance confidence, prerequisite impact, recent unresolved evidence need, time fit, learner preferences and canonical stable key. Do not allow arbitrary numerical score to override hard gates. Preserve existing bounded curriculum preference (18% where current eligible policy uses it) and actual balancing rules. If no current canonical priority implementation exists, propose review-versioned tuple (tier desc, overdue descending, role match desc, missing prerequisite impact desc, duration fit, stable content key) only after verifying tests; no runtime LLM ranking or pseudo-random explanation.
- Allocate bounded minutes across tracks rather than force every day all domains. Example 60-min placement day suggestion when eligible: 20 min language/DSA, 15 quant, 10 reasoning/verbal alternating, 10 due/check/repair, 5 flexible buffer; actual prior/due/deadline can override. 15-min day: one small action + review if fits; no plan of 6 tasks. For 3-day target, rank high-transfer relevant ready models and forecast explicitly uncovered scope. Unknown or unsupported content remains listed as gap, not auto-completed.
- If action fails due to a missing pool, prefer eligible alternate outcome or prerequisite, record skip reason. If failed check repeatedly, maximum two consecutive automatic same-objective targeted repair/retest cycles as proposed anti-loop default, then offer neutral foundational review, alternate eligible model, optional human support and user decision; no forced loop and no mastery. Confirm against existing stricter policy before enabling. If defer, preserve due/relevant evidence and replan within remaining minutes. If user selects optional track, recalc only relevant actions.
- Plan response includes plan revision, release revision, learner projection revision, day/timezone, available/budgeted minutes, next action ID/public label, purpose, time, why (from reason enum), prerequisites/coverage gap flags, next alternatives and stale/offline indicator. Reasons not free-generated: RESUME, RETEST_AFTER_REPAIR, DUE_REVIEW, PREREQUISITE_GAP, NEXT_CORE_MODEL, TARGET_ROLE_TRANSFER, PRACTICE_MORE, NO_ELIGIBLE_ITEM, BUDGET_LIMIT. Human-readable reasons based on actual facts, not "AI thinks you are weak." Stable input snapshot produces same ranking/order/reasons under same policy. Use operation+revision to suppress stale requests; no full corpus scan per click.

**Mastery/readiness calculation:** use canonical BKT/evidence/skill state and established minimum observation/cognitive thresholds; don't create new numbers merely because UI needs progress. Expose precise separate counters: required models (for declared goal/lens), eligible released models, learned models, independently assessed, independently demonstrated under canonical policy, retention demonstrated, due reviews, unavailable/not measured. Role coverage = number of required outcomes with valid evidence / required reviewed scope, label exact denominator and scope unknown; independent question accuracy = correct/eligible completed attempts under selected purpose, do not mix assisted; no hiring probability or hidden percentile. If no score or release scope unknown, show "Not measured" and explain. Changes affect only mapped outcomes and relevant dependents. No auto-credit from time, page visits, animation, hints, compiler local run or user self-report. Track pacing with meaningful active intervals and separate elapsed timed rule only, not speed-only gate. Model calibration/analytics advisory until held-out verified; no pseudo-probability diagnoses.

### J6.4 Diagnostic engine — discrimination, not generic wrong answer feedback

Use reviewed error patterns, actual signals and existing cognitive diagnosis threshold/margin and unknown hypothesis. For each model define at least two plausible confusions or state unknown, a differentiating probe, criterion to confirm/reject, evidence requirements, repair reference and eligible retest/closure. Do not infer from one wrong answer, MCQ distractor, stderr or time alone. Compiler syntax/line knows compile failure, not student's mental cause; AST if real supported parser/instrumentation with source mapping, no invented execution. For official hidden fail, use permitted failure category only, never leak cases. Use neutral feedback if no distinguishing signal. Select probe by reviewed expected responses for competing hypotheses and low burden (e.g. one simple contrast with different outcomes). If probe doesn't distinguish or evidence insufficient, remain unknown. After actual evidence policy confirms hypothesis, choose the smallest repair demonstrating correct condition, then new independently graded task. Store open/confirmed/resolved and supporting IDs, never overwrite earlier attempts. Example matrices below are explicit authoring requirements; actual candidate must be validated and threshold checked.

| Domain / observed error | Competing hypotheses | Differentiating probe | Targeted repair if confirmed | Fresh retest behavior |
|---|---|---|---|---|
| Code sample works, multiline record fails | token/line parsing vs count/reset | trace provided short stdin cursor, then predict count for two batches; separate questions | scanner boundary contrast or reset scope exercise | different mixed input family, private whitespace and repeat checks |
| Code missing final pair | wrong loop bound vs inner initialization vs predicate | show small n and ask which pairs appear before next row, then condition evaluation | upper-triangle last-index or j-reset contrast | novel enumeration predicate, private boundary |
| Code compile fails | syntax/type error vs unsupported runtime/harness | actual compiler span and supported minimal diagnostic example; if infra don't grade | correct language/contract rule, actual rerun | distinct valid task; never infer deeper misconception from compile status alone |
| DSA signed target problem wrong | wrong monotonic-window assumption vs prefix offset | ask if a given negative value can improve/shrink sum; then prefix of first element | contrast signed vs nonnegative window or prefix initial zero | new signed sequence problem, reference brute and scale |
| DSA DP wrong | state meaning vs base vs update order | ask small state definition/first transition, independent counterexample to reuse | animate exact dependency/base or 0/1 update direction | novel recurrence and hidden boundaries |
| Quant percent incorrect | wrong base vs arithmetic/sign | ask choose denominator without calculation, then simple calculation with explicit base | labeled baseline contrast or arithmetic prerequisite | original changed-base problem, fresh family |
| Quant rate/work wrong | adding durations vs reciprocal rate vs schedule | choose unit of rate, then compute partial interval before join | work-unit timeline or interval change | different work case with piecewise schedule |
| Logic invalid conclusion | implication reversal vs missing clue vs ambiguous problem | pick valid countermodel and inspect exact clue | implication diagram or clue propagation; if ambiguous quarantine item | different reviewed inference, unique asked answer |
| Verbal overgeneralization | qualifier scope vs vocabulary vs unsupported inference | identify “some/only” evidence then meaning in a short unrelated sentence | semantic highlighting contrast or vocabulary context | fresh passage without highlights |
| SQL wrong row count | join fan-out vs count(NULL) vs filter placement | predict raw join result then aggregate count separately | pair/row-count animation or ON vs WHERE contrast | new schema with unmatched/duplicate/null fixtures |
| OS scheduling wrong metric | waiting vs turnaround or arrival/idle gap | trace first idle/arrival event then calculate two labels independently | labeled timing strip and metric derivation | fresh event sequence with different tie rule |
| Communication rubric incomplete | missing fact vs organization vs unverified subjective criterion | ask user to identify required fact or propose clear structure | concise evidence-linked rewrite, human/validated rubric if supported | original prompt; formative if no authoritative scorer |

### J6.5 Retention, transfer and progression

Integrate current canonical review_cards/SRS owner and cognitive follow-up policy, not a new scheduler. When actual grade qualifies, enqueue due review/retention obligations with actual policy version and timestamp. Keep concept reference review (assisted) distinct from retrieval check (unassisted), transfer (different context), retest (post-repair fresh family) and delayed retention (elapsed milestone). No user clock or page visit can satisfy retention. If due but family unavailable, record blocked and offer reference/practice with no proof; do not consume official review obligation as successful. Choose fresh eligible questions by family/purpose; if a user revisits solution card, update exposure and exclude that family for fresh proof. Recalculate the next action after accepted evidence, retain historical scores when new attempt fails. Review schedule interval and next due from actual policy (SM-2 and existing 7/21/45 constraints as applicable); no universal one-day threshold. On missed due date carry forward and show overdue without punitive false mastery removal; policy decides evidence freshness. Test real time progression in isolated test clock, timezone and DST boundaries, duplicate review and missed deadline; no production clock adjustment.

### J6.6 Cresnel, hint ladder and assistant boundary

Cresnel's guidance is pedagogical and contextual, optional, lightweight and grounded in released module/step. Render actual short reviewed hints: (1) nudge question, (2) applicable rule/condition, (3) partial formative step with semantic highlight, (4) reviewed solution only when permitted, mark exposure. Never send private assessment items/keys, student credentials or hidden code tests to any model. In independent assessment Cresnel hidden or neutral navigation help only, no solution/diagnosis coaching until valid evaluation. If optional external AI unavailable, reviewed hint library, question explanations, deterministic tutor anchor/repair and planner still work. User can dismiss, prefer text/audio as supported, reduce motion; never block progress or award XP. Validate answers and references, no fabrication of image/audio speech assets or psychometric estimates. Track hint use and solution exposure as formative metadata; no repeated hints counted as mastery. Optional voice must honor consent and existing privacy boundary.




## J7. Integration contracts, persistence and performance

**Implementation rule:** these are logical operations and payload requirements, not mandatory new routes/tables. First resolve every operation to the existing route, service, repository, schema migration and frontend query owner; extend existing contracts compatibly. Document the resolved code paths and actual schemas in the change report. Use typed DTOs, bounded pagination, transactions, deterministic selectors and the current auth middleware. Never introduce a second student state, duplicate grading or planner. All server-owned decisions use authenticated learner identity and policy/content versions, never client-supplied ownership or mastery.

| Logical operation | Required input and authoritative response | Failure and replay behavior |
|---|---|---|
| Save onboarding | goal, year, selected languages, available local dates/minutes/timezone, role preferences; return preference revision and next plan | validate allowed IDs/time budget; replan without deleting prior skills or drafts; replay same mutation ID returns prior result |
| Read Today | local date/timezone, known plan revision; return ordered actions, duration, reason codes, due/blocked obligations and continue anchor | stale cached plan read-only snapshot with timestamp; retry on reconnect; do not show old plan as current |
| Open lesson | module ID, released version; return public manifest, scene/chunk refs, eligible actions, server resume version | no private bank content; if version withdrawn use migration anchor or clearly restart affected activity, preserve historical evidence |
| Save checkpoint | activity ID, module version, semantic anchor, valid scene inputs, bounded cursor, draft reference, expected revision, mutation ID | conflict returns latest server state; duplicate event no duplicate completion; do not overwrite newer draft silently |
| Request practice | target, mode, difficulty/round choice; return released prompt, constraints, public cases, reviewed hint availability | empty eligible pool explicitly blocked, never leak answer or route into official evidence pool |
| Issue independent attempt | obligation ID, mode, module/version; return server attempt ID, public prompt, expiry and allowed actions | eligibility/exposure checked atomically; repeated request returns same active attempt or explicit expired state; no key, private cases or hint content |
| Submit independent answer | attempt ID, response or code reference, mutation ID, server-stamped receipt | grade only once; pending status while judge runs; lock first accepted response; duplicates same grade, timeout/system error no evidence |
| Read feedback | attempt/result ID; return permitted outcome, evidence status, recommended next action, reviewed explanation only after allowed exposure boundary | ownership enforced; private case internals withheld; reveal recorded in exposure log |
| Start repair / probe | authorized diagnostic obligation, selected released repair/probe contract | return unique activity, material and reason; if ambiguous, choose next probe; no guess promoted as diagnosis |
| Request retest | repair completion/obligation ID; return distinct eligible family and attempt | a repaired lesson or hint cannot fulfill retest; no eligible family = blocked, preserve obligation |
| Review due | review card or cognitive obligation ID and requested retrieval mode; return distinct released item or reference | reference visit is not retrieval evidence; due time validated server-side; duplicate scheduling prevented |
| Company mock | reviewed blueprint version, role, allowed accommodation; return attempt, sections, server deadline, public prompts page-wise | resume server clock; expiry and submit idempotent; enforce timer and section transition; no false format claim |
| Run code | language, runtime version, source, public stdin/test ID, client request ID | local public run where eligible; fallback only documented/authorized; independent submit always trusted judge |
| Cancel / poll judge | owned attempt/job ID and idempotency key | explicit cancellation vs terminal result arbitration; no duplicate evidence if retry; heartbeat/expiry distinguish timeout and system failure |
| Progress/readiness | authenticated learner, goal/lens, version cursor | return actual coverage/evidence denominators, stale flags and missing families; not fabricated score or job probability |
| Entitlement | authenticated account; return server-verified entitlement and usage/reset windows | failed provider or pending payment stays pending; never unlock based on client callback; no loss of academic evidence due to upgrade/downgrade |

### J7.1 State shape and transaction boundaries

Use current Supabase PostgreSQL migrations and canonical state repositories. The following represents the minimum information that must be recoverable, not a proposal to create one table per field:

- **Content:** canonical skill ID, module version/hash, objective/scene anchors, prerequisite links, approved source/version, question family, exposure role, revision lineage, reviewer/approval state. Public CDN only released formative assets, immutable by content hash. Private questions/keys/test cases server-side; never a downloadable mixed bank.
- **Learner:** preference revision, plan revision, lesson checkpoint and server version, per-language draft reference, module linked obligations, attempts, judge result, evidence observations, skill state, misconception/probe/repair attempts, retention card/due/last review, plan and readiness projection, entitlements. Record current state plus immutable provenance; never overwrite past attempt.
- **Event:** event ID and type, schema version, authenticated subject (privacy-preserving identifier for analytics), source activity/attempt ID, content/policy/runtime version where applicable, server timestamp, mutation/request ID, outcome/status, correlation ID. Keep payloads minimal; exclude auth tokens, hidden test cases, full student code, private prompts, free-form chat and sensitive raw profile from general analytics. Authorized execution/learning records may retain required content under access/deletion policy.
- Authoritative submission transaction: enforce ownership, deadline, attempt status, one accepted submission; persist deterministic grade or trusted judge result reference, unique qualifying evidence observation, transition associated obligation, update canonical skill projection and append durable event in one atomic unit or existing transactional outbox. Repeated callback/worker delivery must not count twice. Asynchronous jobs use bounded retries, dead-letter/operational recovery and reconciliation; retry cannot change judge key or result version. No client assertion of success.
- Projection consumers use monotonic revision and event dedupe; duplicate/out-of-order messages do not regress state. A failed analytics/readiness projection never discards durable attempt or corrupts the grade. On reconnect fetch authoritative revision before replaying allowed formative offline mutations. Assessments cannot accept stale offline time or untrusted grade. Use conflict UI with recoverable draft, not destructive last-write-wins on every entity.
- Migrations are additive/backward-compatible first, versioned and tested against isolated PostgreSQL with actual constraints/RLS. Verify missing references, uniqueness, ownership, foreign keys, RLS/privileged service-role isolation, migration rollback or forward-fix. Do not execute live migrations, use production student data in fixtures or publish private pools as static files.
- Indexed reads by learner/status/due date, attempt uniqueness, content version and family eligibility; batch evidence joins, avoid N+1 queries and full bank loads. Do not persist individual animation frames; stable anchor/input/cursor reconstructs deterministic scene and resume. Trace and telemetry are separate budgets. Limit student-facing event retention and support legitimate export/deletion; do not turn tracking into surveillance.

### J7.2 Runtime and compiler: interaction design to production contract

Use existing compiler worker/runtime registry, versioned package inventory and authoritative grader. Never ship a second interpreter merely to support one module. Public practice and trusted assessment run are intentionally separate surfaces.
1. Opening a coding lesson renders prompt, editor, language, stdin and first public case immediately. Restore draft per language and task; switch language preserves separate draft and cancels incompatible trace, not student progress. Warm only selected runtime when idle, single flight per version; lazy-download verified content-addressed chunks, report progress if slow. Cached assets require correct hash/version; invalidate only affected version.
2. Run state machine: idle → loading-runtime (if necessary) → queued/compiling → running → succeeded / compile-error / runtime-error / timed-out / cancelled / infrastructure-error. Distinguish wrong output from compile/run failure. Disable repeat Run or cancel old request explicitly; ignore stale result by job ID and source revision; output capped, time/memory/output constrained. Show actionable message with raw diagnostic expandable, line and column when compiler actually provides them.
3. Map compiler spans to source bytes/line positions safely, including Unicode, tabs and generated wrapper offsets. AST visualization is semantic explanation only for supported constructs and actual parser/compiler facts; not invented line highlight. Unsupported features display real error/output with transparent trace unavailability. Execution trace generated from supported instrumentation or deterministic pre-authored scene; label the mode, never assert a simulated trace is actual runtime behavior. Code edit invalidates old trace. Provide step, scrub, pause, reset, speed and accessible state table; source/flow/variables/output update from same frame index. Bound events and handle recursion/loops/large inputs without freezing the page.
4. Official Submit goes to authoritative isolated judge with immutable attempt, source revision, language/toolchain, approved suite, constraints, expected output semantics. One visible case and at least two non-visible cases for each executable question; add boundary, overflow, complexity, state reuse and language parity cases where needed. An approved function or stdin contract defines input parsing, output comparison, limits, repeat invocation behavior and valid domain. Hidden case values/expected output never leave judge. Public success is not proof of private acceptance. Infrastructure errors do not count as incorrect answers. Do not execute untrusted source in app server, privileged environment, or browser main thread; sandbox resource/network/filesystem limits and runtime isolation, test abuse and timeout cases in safe staging.
5. Grade returns accepted/wrong-answer/compile-error/runtime-error/time-limit/memory-limit/system-error with allowed high-level failure category. Show next step after accepted grade only; diagnosis uses reviewed error signatures plus probe evidence, not opaque model prediction from stderr. Store source securely only as needed for resume/evaluation; do not send to telemetry or optional external assistant.
6. Benchmark actual target devices and package versions: cold/warm, first Run, repeated Run, selected-language switch, slow connection, offline formative, concurrent active users and isolated judge queue. Target F6 budgets and record p50/p95/p99, cache-hit rate, peak memory, queue age, timeout rate and actual measured workload. Warm fast-path target is not a blanket promise of millisecond Java/C++ compilation on cold devices. If benchmark misses budget, keep feature limited/staged, provide honest status and optimize real bottleneck; do not simulate success. Verified runtime deployment/storage cleanup is separate evidence-gated work.

### J7.3 Founder and student tracking, entitlement and protection

Founder operations view is a permitted aggregate read model over existing event owners, not a second grading engine or unrestricted student surveillance. Show actual scope, timestamp, denominator, source and missing-event/data quality. Metrics below are reporting definitions; confirm event availability and existing policy windows before release.

| Metric / view | Derivation and action |
|---|---|
| Activation | count distinct eligible new authenticated accounts completing onboarding and first genuine learning action / eligible new authenticated accounts in selected signup cohort; separately show each step and abandonment |
| Independent competence | count students with qualifying evidence in selected skill/domain / students assigned that scope with eligible released measurement; separately show unmeasured and blocked, never treat no attempt as failure |
| First-attempt grade | accepted first valid independent submissions / first valid graded submissions, stratified by version, difficulty and fresh family; exclude infrastructure errors, show counts |
| Repair effectiveness | qualifying fresh retests passed / qualifying repair obligations with valid fresh retests; separately show open, family-blocked and abandoned obligations, no causal claim |
| Retention | valid milestone checks passed / valid milestone checks graded, show due/overdue/unavailable separately and policy milestone |
| Content health | released verified versions / planned unique slots, reviewed and quarantined counts, unresolved objective mappings, broken routes, eligible family shortfalls, no rounding up |
| Assessment integrity | duplicate/replayed submissions suppressed, private exposure incidents, attempted authorization violations, judge errors, invalidated results; operational alerts only with reviewed threshold |
| Runtime/UX health | per language/runtime/device cohort, real cold/warm latency, error rates and queue age; page interaction latency and failures; separate unavailable telemetry; no fake p95 |
| Engagement | distinct students with meaningful learning/assessment actions per period; not page visits as academic productivity; cohort retention defined by selected day/week |
| Commercial | real entitlement activations and renewals from verified payment state, cancellations and permitted usage aggregates; distinguish pending, trial, refund and active; no invented revenue projection |
| Customer support | issue category, owner, status, correlation ID, affected released version, redacted user-authorized evidence; role-based access + audit for restricted learner lookup |

Student progress always emphasizes demonstrated outcomes, due reviews, next action and explicit gaps; compare self to own prior evidence, no public ranking of named students without approved consent and policy. Keep route filtering (goal, lane, model, company, date) consistent across Today, Journey, study sessions and progress. Progress animation never fills beyond actual measurement. Founder filters include cohort/device/domain/content version/time; minimal aggregate access by default, privileged drill-down separately authorized and audited. Track data freshness and ingestion failure.

Pro entitlement is enforced through canonical backend policy for paid capabilities, quotas and limits; reconcile existing product tiers before choosing feature flags. Core integrity (accurate marks, ability to resume, accessibility, handling wrong answers) never weakened by paid status. Paywall shows actual capability, usage and reset time, preserves work; no fake “payment successful.” Payment fulfillment via verified provider webhook with signature, replay/idempotency and event ordering, never browser unlock. Rate-limit by authenticated subject, operation and abuse risk with IP/device only as bounded signals; protect judge queue, auth endpoints, export/search, assessment issue/submit and optional tutor separately. Return explicit 429 with retry/reset metadata and no state change, preserve pending draft. Capacity admission control/backpressure, bounded retries with jitter, per-user concurrency and safe status polling. Rate values must come from reviewed workload and cost measurements, not arbitrary constants presented as production capacity. Keep BountyOps separate.

## J8. How Codex implements and proves this contract

### J8.1 Authoring and reuse checklist

For each source-bound module (existing or new), produce a manifest mapping in the current registry/schema. Example logical manifest (illustrative names, not a new file format and not a released item):
    
    module: existing-approved-canonical-module-id
    version: actual-version-and-hash
    objective: "Trace a Java Scanner token read followed by a line read"
    canonical_primary_skill: resolved_from_existing_registry
    linked_prerequisite: reviewed_input_foundation
    scene_recipe: existing_code_state_scene
    anchors: [feel, discover, predict, build, break, transfer, return]
    public_example: reviewed_source_reference
    prediction: distinct_reviewed_prompt_and_rationale
    formative_practice: reviewed_released_family_refs
    assessment_blueprint: independent_objective_and_eligible_private_family_refs
    diagnostic: reviewed_hypotheses_probe_refs_or_unknown_path
    repair: approved_semantic_anchor_and_different_formative_example
    retest: fresh_private_family_eligibility_rule
    revision: reviewed_rule_recap_and_due_policy
    transfer: reviewed_related_model_or_combination_target
    provenance: existing_licensed_or_original_reviewed_source
    approval: current_authoritative_review_record
    accessibility: keyboard_text_state_reduced_motion
    resume: module_version_anchor_inputs_cursor

Every item must map to real source IDs and approved references, not these placeholders. A module fails authoring acceptance if there is no meaningful prediction/build/contrast, no independent assessment path, no supported diagnostic (including honest unknown/probe path), no repair and independent retest supply or no state restoration. A reference-only page is not a full released lesson. Verify math/grammar/logic, code and all cases independently; prove family separation, no content copying, no hidden payload, no misleading source claim. Older drafts remain quarantined when not eligible. Reuse shared renderers, scenes and engines; avoid 2,200 duplicated React components or engines. Each area owner creates a representative Golden vertical slice through real database/route/UI first, gets peer review against notebook and tests, then uses bounded source-reconciliation batches. Do not replace all data, delete other branches or fork global infrastructure.

### J8.2 Required acceptance fixtures (isolated synthetic learners and independently reviewed originals)

These are product-level test scenarios in addition to existing regression, type/lint, unit, integration, security and load gates. IDs are test descriptions, not new skill IDs. Each fixture report includes actual commit, reproducible command, input fixture/version, observed output, expected outcome, pass/fail/blocked, and failure evidence. No mocked backend success presented as end-to-end proof.

| Case | Given / action | Required observed outcome |
|---|---|---|
| A01 | New placement learner selects Java, 60 min, company/date | plan is within budget, opens first released action, reason matches prerequisites/goal |
| A02 | Fundamentals learner changes goal and adds C | existing Java proof/drafts survive; separate C language semantics, no unnecessary aptitude imposed |
| A03 | User skips self-report/optional check | valid learn-first path, unknown mastery not zero or measured |
| A04 | Mid nested-loop trace, reload and resume | same version, inputs, i/j, highlighted node and output; no phantom extra iteration |
| A05 | Java Scanner token/line trap prediction incorrect | correct reviewed trace explains newline, fresh repair, no verified indicator |
| A06 | Sliding window applied incorrectly to negatives | probe distinguishes invalid monotonic assumption vs loop boundary; ambiguous evidence remains unknown |
| A07 | Percent successive change uses simple sum | independent probe distinguishes base confusion from arithmetic, repair changes base, fresh test required |
| A08 | Reasoning arrangement clues create two valid orders | authoring validator flags ambiguity; no fabricated unique answer |
| A09 | Verbal answer overstates passage qualifier | reviewed rationale identifies evidence span; new passage required for proof |
| A10 | SQL LEFT JOIN filter placed in WHERE | trace loses unmatched row, correct repair demonstrates ON contrast; fresh schema retest |
| A11 | OS timeline has idle gap | exact state strip, waiting/turnaround evaluated separately and reviewed |
| A12 | Learner completes every animation and reveals solution | only formative completion/exposure; no independent evidence or reward |
| A13 | Learner seeks hint during official attempt | no hint/key endpoint or client payload, direct unauthorized calls rejected |
| A14 | Repeat submit with same mutation, worker duplicate callback | same receipt/result; one observation, one qualifying reward if allowed |
| A15 | Two tabs save conflicting checkpoint | revision conflict preserves newer state, offers recoverable draft |
| A16 | Same family with renamed variables offered for fresh evidence | ineligible, no repeated evidence credit; missing family visibly blocked |
| A17 | Two errors from one context only | no confident diagnosis; probe or unknown as existing policy requires |
| A18 | Correct guided repair then wrong independent retest | no promotion; diagnostic/planner addresses unresolved obligation |
| A19 | Proper independent milestone then review early/late | real policy due timestamps; early/assisted action not false retention |
| A20 | Browser runtime cached, rapid edit/run/cancel | stale results ignored; no old trace, output or grade attached to current source |
| A21 | Visible test passes, hidden boundary fails | official grade wrong with permitted feedback; public sample not proof |
| A22 | Judge times out due infrastructure/error or callback retry | no false misconception or incorrect grade; recovery path and single terminal decision |
| A23 | Cross-account attempt/checkpoint/readiness ID guessed | denied; no private payload in response/cache/log |
| A24 | Withdrawal of a lesson version with saved anchor | reviewed migration or safe explicit restart, historical evidence remains |
| A25 | Offline Today cache and formative draft, then reconnect | stale flag, reconcile valid mutations and actual revision, no offline grade |
| A26 | No eligible fresh question family | clear blocked reason, alternatives and founder content gap; no silent recycle |
| A27 | 15-min learner with overdue repair/review | prioritizes feasible units, no impossible tasks or false promise |
| A28 | Company lens lacks verified current round format | labelled unknown, shared practice still accessible, no hiring guarantee |
| A29 | Verified payment replay / failed callback / incorrect plan | exactly correct entitlement, no student state disturbance |
| A30 | Rate limit or judge overload | bounded queue, retry time, responsive UI, drafts survive; no fabricated capacity |
| A31 | Mobile keyboard, reduced motion, keyboard-only activity | clear focus, readable state text, controls and resume without motion dependency |
| A32 | Database write succeeds but analytics projection fails | evidence persists, retry reconciles, founder dashboard shows freshness |
| A33 | Subjective HR response not objectively scorable | clear rubric feedback/formative status; no fabricated automatic hiring score |
| A34 | Student cannot solve unfamiliar mixed model | discover prerequisite gaps and eligible transfer action; no blanket progress reset |
| A35 | Unrelated branch or approved asset imported | exact original pinned notebook, canonical approval boundaries and existing API/run contracts intact |

### J8.3 Work sequencing and definition of done

1. **Inventory first.** Pull latest main in isolated worktree; record baseline and locate actual source files/owners for each screen/service. Map G/H/I/J outcomes to existing draft/released modules and question families. Use existing validators; report duplicate, missing, invalid, quarantined and reviewed separately. Avoid rebuilding features that already satisfy requirement. Never delete source references until canonical replacements and callers verified, and preserve Git history. No BountyOps changes.
2. **Shared vertical slice first.** Coordinator owns common APIs/schema/renderer and approves compatibility. Implement a real end-to-end Golden flow for each modality/language with authenticated isolated PostgreSQL, existing adapter and compiler, versioned assets, visible UI, independent assessment + repair + fresh retest, durable state and next action. No parallel engine, fake responses or fake question source. Assign UI/module authoring, question/evidence quality, engine/runtime integration to disjoint path scopes; shared changes via coordinator review. Use clean Git worktrees and separate feature branches, pull current contracts before each batch, small auditable commits.
3. **Expand by coverage gaps, not quotas.** Work in bounded cohorts mapped to lowest proven coverage / highest priority; first CORE/high-value placement, then applied depth and transfer, then extensions. Each cohort must have actual family eligibility, verified keys, private supply and live integration in isolated preview. A review-only candidate never counts as released. Use validation and CI to prevent regressions; no hoisting bad examples into shared templates. If existing gate requires human independent review, agent cannot self-approve.
4. **Connect every surface.** Audit real navigation, onboarding, Today, Journey, lesson, practice, assessment, diagnostic/repair, review, labs, placement, progress, founder and entitlements with screen contracts J2–J3. Verify responsive UI against original notebook and interaction recipe. No dead buttons, fake placeholders, fully stubbed success flows, hidden unavailable route or incorrect progress arithmetic.
5. **Release evidence.** Run current actual build, typecheck, lint on changed code plus disclosed baseline, unit/regression/DB/RLS/security tests, browser accessibility and performance measurements, fixture matrix with honest coverage. Test eligible content version in staging; report untested device/runtime, blocked migration, review shortage and missing source. No unconditional claim of support for 10k concurrent learners; stage load for expected 10k registered-user cohort and verified peak concurrency, measure capacity and failure behavior. Verify rollback/roll-forward plan and explicit owner release approval before deploy. Production changes are separate authorized task; do not clear laptop or alter cloud assets on this PRD change.
6. **Agent report embedded in actual PR/review record.** Baseline SHA, final SHA, affected paths, scope ownership, reused components, resolved contract mapping, module and family IDs/counts with denominator, approval status, tests/commands and results, screenshots or browser trace for UI, actual database/runtime environment, defects/blocked flows, migration impact, private payload security and release decision. State "not tested" when appropriate. Coordinator integrates only independently verified changes and resolves conflicts semantically, not wholesale ours/theirs.

**Final intent:** the target is a student who can understand, independently solve, recover from a mistake, transfer a model and return later with retained knowledge. No screen or learned quantity can claim success without corresponding evidence. The 2,200 slots, 1,359 named targets and 15,500 planned items are the final planning baseline, not launch proof. Preserve one product contract, one design reference and one canonical implementation per responsibility. Do not restart a design cycle merely to change counts.
