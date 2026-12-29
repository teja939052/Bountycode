# BountyCode — complete student curriculum and assessment design

Status: founder design specification / implementation contract, not an approval or claim that all modules, assessors or mocks work in production. Extends [canonical curriculum](CANONICAL_CURRICULUM_SEQUENCE.md), [placement mastery](../PLACEMENT_MASTERY_INTEGRATION_V1.md) and [founder contract](../FOUNDER_VISION_IMPLEMENTATION_CONTRACT.md). One curriculum; no shadow skill registry, content bank, rules engine or evidence writer. Existing content is reused and corrected in place.

## Student outcome and pathway

A learner should be able to recognize a model, explain why it works, solve unfamiliar problems without help, debug failures, and retain the skill. Onboarding chooses goal, primary language, optional second language, current experience, weekly time, deadline and optional companies. No compulsory entry exam; first meaningful lesson and optional low-stakes check. Self-report is a preference, not evidence of mastery.

- Coding foundations: CT → P (selected language) → D, with optional pseudocode and applicable projects; no imposed placement subjects. Internships: same core plus SQL, CS, engineering, projects and technical interviews per existing goal scope. Placement: all relevant lanes interleaved from day one, company lens near the target.
- No calendar-based fake unlock. Existing prerequisite graph and canonical evidence eligibility win. In parallel, start a feasible foundation from each selected lane: language/CT, quant, logical, verbal; introduce SQL/CS once prerequisite evidence permits. Follow up on failed and due concepts before new work. No need to finish every lesson in a language to begin quant/reasoning.
- Second language reuses shared concepts; teach only language-specific syntax, runtime, semantic and idiomatic differences plus appropriate independent checks. Do not duplicate DSA or inflate mastery.
- Within each subject: foundations → recurring models → combinations/transfer → A–Z breadth. Use existing curriculum_sequence source-company associations and distinct authorized reference records for ranking; these are not independently verified employer frequencies. Retain every canonical skill, even with no released lessons. An editorial unit may mention a topic not represented by a standalone skill: map to reviewed existing identity or propose a graph change; never create an unofficial ID.
- A student follows the goal-defined subset, not all 2,000 lessons. High-evidence learners move to transfer; beginner learners use intuition and progressive practice. Deadlines change scheduling, not standards.

## Actual 2,000-module authoring inventory

Five existing 400-module rollout manifests contain 2,000 unique lesson references grouped in 400 checkpoint cohorts of five. At inspection all five were DRAFT_REVIEW_ONLY, release approval count 0. These are reference identities; not 2,000 certified lessons. The original source/intake and versioned manifests are authoritative. Reconcile actual lesson/skill mappings from source, never infer from normalized title.

| Existing strand | Module references |
|---|---:|
| Computational thinking | 150 |
| Pseudocode | 120 |
| C | 100 |
| C++ | 120 |
| Python | 110 |
| Java | 130 |
| DSA | 400 |
| Quant | 180 |
| Logical reasoning | 140 |
| Verbal | 90 |
| SQL | 75 |
| DBMS | 55 |
| OS | 60 |
| Computer networks | 60 |
| OOP | 60 |
| Git/software engineering | 60 |
| Interviews | 90 |
| **Total** | **2,000** |

Shared coding/CT/OOP skills, architecture, Internet, communication, technical/behavioral interviewing, projects, resume and system design span these cohorts. Where exact coverage is absent, it is an explicit content gap, not a new invented module or a claim of coverage. Keep the full 504-skill index in the canonical curriculum, 27 domains. The following 36 presentation units are editorial groupings, not canonical IDs or new content containers.

## Complete teaching plan — ordered within each lane

Each row specifies instruction, active lab, and the independent unit evidence objective. Most-accessible/high-value models are first; coverage completes later. Use the existing per-skill rank and eligibility when sequencing actual eligible module IDs inside units. Company target weighting does not change skill IDs.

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

### Canonical coverage

The [complete index](CANONICAL_CURRICULUM_SEQUENCE.md#complete-authoring-index-editorial-fallback) has all 504 individual topics, including the A–Z breadth skills. Units above group their topics for learners; per-lesson source `skill_id` is the binding. All 27 namespaces must be accounted for in the ledger: `coding`, `system_design`, `behavioral`, `interview`, `resume`, `projects`, `cs_fundamentals`, `computational_thinking`, `os`, `networking`, `architecture`, `software_engineering`, `communication`, `technical_interview`, `behavioral_interview`, `sdlc`, `reasoning`, `verbal`, `sql`, `internet`, `c`, `python`, `aptitude`, `pseudocode`, `dsa`, `java`, `cpp`. No publish status can be inferred from this syllabus.

## Student experience inside every model

1. Feel: concrete scenario with one observable variable to manipulate.
2. Discover: reveal the principle and a labeled definition/interview line; use the existing Java notebook design and Cresnel semantic anchors.
3. Predict: learner commits prediction before trace playback; explain why differently plausible distractors fail.
4. Build: manipulate data or implement from scratch; synchronized variables, code, flowchart, output. Supported compiler traces only; mock traces labeled authored. Replay/step/back/pause/1.5× preference, reduced motion.
5. Break: intentionally change a boundary, type, operator or assumption. Distinguish actual diagnostics from authored error examples.
6. Transfer: variation changes one feature (input, constraint, representation or context); progressive hints if requested, not automatic solution.
7. Return: mind map, interview line, rules/formulas and key counterexamples; link to future revision.
8. Independent check: separate server-owned route, no hints, no exposed solution/answer key; fresh reviewed family; scores only through existing evidence writer. Not part of seven formative beats.

Every model has canonical skill, prerequisite IDs (if verified), distinct objective, source and version, visual primitive, interaction/trace state, prediction, exercises, hint ladder, solution with reasoning, misconceptions, independent item references, repair/retest links and review references. Reuse existing shared renderer, not JSX copies per model.

## Assessment system (five scales, no parallel grading engine)

| Level | When | Assessment design | Effect |
|---|---|---|---|
| A0 formative | Each lesson beat | 1–2 meaningful predictions and a manipulation or construction; hint ladder allowed | Record learning/exposure only; not mastery or reward |
| A1 independent concept | After relevant learning/practice or voluntary readiness | Fresh reserved single-choice concept/output/diagnostic checks; coding/SQL only after trusted judge supported; no hints | Record independent server-graded evidence on exact skill; existing mastery rule applies |
| A2 checkpoint | Existing five-module cohort; actual eligibility and scope govern | Blueprint: 2 retrieval, 2 application, 1 unseen transfer/diagnostic objective; sample available distinct-family items, preferably different concepts where cohort has them. Five is a proposed session size, not a release or mastery threshold | Display per-skill evidence, missing items and obligations; do not mark all five mastered |
| A3 unit assessment | On completion of relevant unit learning or opt-in | Proposed 8–12 fresh questions covering recognition, application, trace/debug, unfamiliar transfer; ability-based, accuracy before timing; coding/SQL practical only when judge ready | Per-skill evidence + coverage profile; no invented unit-level score that writes mastery |
| A4 track / placement simulation | After enough unit evidence; company goal or general practice | Mixed section blueprint, fresh pool, timed pacing as voluntary simulation; reviewed company-role exam rules only if sourced; independent interview/work-sample with reviewed rubric | Gap and pacing report, skill-specific plan; no hiring probability or false readiness |

A1 is the currently verified API contract for independent single-choice sessions. A2–A4 are curriculum blueprints: use existing checkpoint, assessment and mock owners; do not claim aggregate exam delivery, coding/SQL grading, rubric grading, timing or scoring implemented until verified. An unfinished session can resume; fresh retest must exclude exposed family. Missing released independent items are an explicit “assessment supply gap”; do not replace them with formative questions or fabricated evidence. Keep keys, hidden tests, solutions and reserved items private, out of public CDN.

### Independent evidence and question pool

- The existing tracker requires at least six distinct independent observations before recognizing a mastery level. Preserve actual mastery engine rules; six attempts alone do not prove mastery. Distinct families and version/exposure are material. No universal pass percentage or automatic skill unlock from unit scores.
- A planning minimum to supply six distinct primary-skill items for all 504 skills is 3,024 independent items, **assuming one skill per item and no overlap between families within each skill**. Existing 3,000 initial reserve target is therefore insufficient for that conservative full-coverage design; increase reserve as needed for repair, delay, transfer and retries, rather than declaring all 504 covered. The 10,000 target remains unique questions, not duplicated per language/company. Report real release/family coverage.
- Question structure: skill, primary objective, family, difficulty, prerequisites, reviewed key or judge contract, version, provenance/license, assistance policy. Every formative question has progressive hints and visual explanation. For independent items, disclose explanations only through governed policy; if exposed, never reuse as a fresh item or transfer proof.
- Practice complexity progresses by recognition → guided manipulation → independent acquisition → mixed application → unfamiliar transfer → optional time pressure. Evidence, not clock, determines advancement; if failure, choose support, don't punish. 
- Example D02 sliding window: teach distinguishing fixed vs variable, manipulate window sums, predict left/right updates, build, break on boundary, transfer to another context. Independent check uses a different family, not a renumbered example. If evidence suggests wrong invariant, first discriminate boundary vs accumulator vs invariant, then repair, then fresh retest. Delayed check tests method choice without a “sliding window” cue.
- Example Q02 percentage: distinguish original and new base. Teach with bar animation. Guided practice compares reverse and successive percentages. Independent check asks unseen baseline-change scenario. If incorrect, probe base identification vs arithmetic before repair; retest different context. Keep formula sheet accessible outside independent check.

## Intelligence and revision cadence

Observe owned encounter (version, family, attempt, assistance, code hash, supported diagnostic, output) → classify syntax/runtime/logic/edge/complexity/conceptual/infrastructure/unknown → competing misconception hypotheses → fresh discriminating probe → targeted visual repair → fresh independent retest → retention/transfer due. Wrong answer alone is not a confirmed diagnosis; infrastructure failure is not learner failure. Only existing canonical evidence, diagnosis, repair and SRS owners write state. Cresnel narrates and hints but may neither grade nor plan.

Use reviewed cognitive-check retention targets 7/21/45 days when applicable and existing SRS scheduling; missed schedules replan, not reset progress. Earlier retrieval after a failed or low-confidence check, then genuine fresh retrieval. Daily plan balances due repair/review, first independent learning checks, prerequisite-ready models, and scope/time. Weekly digest reports attempted/released/missing, independent mastery, retest verified, retention and remaining workload, not guaranteed competence.

## Example timetable (illustration, not a hard day allocation)

A student selects placement, Java and 120 minutes/day. On a normal day without critical review/repair debt: 40m programming/DSA; 25m quant; 20m reasoning; 15m verbal; 20m SQL/CS or independent retrieval. Early days start language + quant/reasoning/verbal in parallel; add DSA and SQL/CS as eligible. Later increase mixed problems, mocks, resume/interview. Actual planner chooses integer estimates based on eligible released content and available budget; critical obligations displace new learning. A three-day deadline yields a priority sprint: day 1 shared fundamentals and commonly represented models, day 2 mixed transfer + SQL/CS, day 3 available timed simulation/repair/retrieval. It is not A–Z mastery in three days. A longer plan exposes the whole path and gap.

## Learner-facing progress and navigation

Use existing goal-aware pathway, subject studios, tracker and Today planner. Subject units show concrete objective, prerequisites, eligible activity, current stage, actual released coverage, evidence status and next required action. Distinguish not measured / learning / developing / mastered; independent check pending, repair open, review due, missing release independently. Maintain in server DB canonical progress; no duplicate client master state. Company view filters and prioritizes same units, not duplicate courses. Distinguish proven evidence from practice coverage. A visible route from first lesson to interview and OA is a roadmap, not a promised outcome.

## Execution for module authors

1. Use canonical topic index and 36 units for content planning. Read actual registered source, five rollout cohorts and existing question release/assessment ownership. Generate a read-only crosswalk: module slug/version/hash → unit → exact skill → prerequisite → visual/source → formative items → eligible reserved families → repair/retest → review status. If multiple units fit, assign one primary presentation unit and secondary labels only. Disclose unmapped/overlapping/missing topics; do not infer skill from slug or fabricate reviewed mapping.
2. Reconcile 2,000 source modules without overwriting rich prior content or duplicating engine. A richer module wins only after source review; distinct transfer labs remain. Keep backups/historical branches, BountyOps untouched. Update shared visual primitives once, test replay; repair missing per-item fields using appropriate domain-specific visuals.
3. Human item review: factual correctness, inputs, expected outputs, hints, accessibility, trace fidelity, family/provenance, assessment independence, version/hash, repair and retention paths. Approve via existing hash-bound mechanism only after actual qualified review. Do not mass mark approved. 
4. Verify cohorts on staging: signed-in student launch → complete formative → fresh independent grade → canonical DB state → new planner → misconception repair → independent retest → retention/reload; negative gates for revoked, duplicate family, exposed key, unauthorized submit, stale version. Report launchable and end-to-end verified counts separately. 
5. Start from priority foundations and cross-subject vertical slices, then use 400 source cohorts as bounded review batches. No new curriculum service or duplicate lesson engine. This design document changes no runtime code, content approval, DB or deployment.
