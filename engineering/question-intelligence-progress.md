# Question Intelligence Production Tracker

Branch: `codex/question-intelligence-production`
Base: `c7646b9298b3dee47daffade1f12d205addcdf65`

This tracker records verified work for the question-to-mastery slice. It does not
authorize database writes to live systems or promotion of unverified content.

## Guardrails

- Question payloads remain versioned files under `backend/app/data/` or
  `backend/app/content/`; PostgreSQL stores release metadata and student state.
- Only the canonical question store/release path may serve trusted questions.
- Deterministic grading owns correctness, readiness, repair transitions, and
  rewards; AI assistance cannot replace those decisions.
- Changes must not overlap the curriculum/lesson ownership of the parallel
  learning session.

## Batch ledger

| Batch | Scope | Status | Evidence |
|---|---|---|---|
| 0 | Baseline inventory and branch isolation | COMPLETE | Branch created from the confirmed checkpoint; existing summary reported 6,389 legacy records |
| 1 | Question schema/deduplication audit | COMPLETE | 17,462 records / 46 batches; 8,648 schema-valid; 8,814 invalid; 3,699 duplicate-ID groups; 7,126 hidden-test contract violations; read-only |
| 2 | Visual trace provenance and playback contract | COMPLETE | Deterministic trace API; focused 9 tests plus adjacent visualization/practice tests |
| 3 | Compiler/function-contract grading | COMPLETE | Strict C/C++/Python/Java contracts; executor count and score are derived from per-case outcomes; 22 focused tests; timeout/cancellation persistence |
| 4 | Diagnostic → repair → retest intelligence | COMPLETE | Canonical persisted-attempt orchestration; 49 focused/adjacent tests; fresh independent retest gate |
| 5 | Founder/student analytics and offline event durability | COMPLETE | PostgreSQL projections with insufficient-data/privacy states; consented analytics retries are server-deduplicated by owner/event/key; focused idempotency tests pass |
| 6 | Grading integrity, persistence and offline isolation | COMPLETE | 19 compiler-contract tests pass; zero-of-zero, missing case evidence, invalid payloads, and durable 503 error state fail closed; 7 Vitest offline-queue tests pass with owner-scoped flushes |
| 7 | PostgreSQL/compiler E2E | PENDING | Local runtime availability check pending; no live database access |
| 8 | Question-bank reconciliation manifest | COMPLETE | 10 focused tests pass; real `verified_question_bank.json` scan processed 9,620 records in 20 batches of 500, emitted no payloads, performed no promotion, and quarantined all records lacking required provenance |
| 9 | Notebook/question intelligence integration | COMPLETE | Released-question-bound visualization requests, observed failure context, explicit unsupported states, and idempotency propagation; 8 focused notebook tests pass |
| 10 | Remaining deterministic visual adapters | COMPLETE | 59 visualization tests pass across 38 added registrations over existing pure engines; unsupported patterns remain explicit |
| 11 | Student/founder analytics UI | COMPLETE | Student and admin surfaces use PostgreSQL-backed projections with privacy, consent, loading, error, and insufficient-evidence states; 13 UI tests and the frontend TypeScript check pass |
| 12 | Controlled branch integration | PENDING | Requires integration testing with `integration/bountycode-p0e` |
| 13 | End-to-end release certification | PENDING | Requires real database/compiler/mobile evidence |
| 14 | Correctness and privacy closure | COMPLETE | 98 focused backend tests pass across compiler, analytics, intelligence, visualization and idempotency; 15 focused UI tests and TypeScript pass |
| 15 | Mistake Notebook event-instance idempotency | COMPLETE | Notebook delegates identity to the durable queue; 16 focused frontend tests prove a generated key survives a retry and is not reused as an owner/event constant |
| 16 | Opt-in question-source recovery inventory | COMPLETE | Real filesystem scan covered 1,603 JSON files and 164 conservative unregistered sources / 85,526 question-shaped records; hash/counts only, all quarantined, no payloads or promotion; 11 focused tests pass |
| 17 | Analytics query performance indexes | COMPLETE | Additive owner/time indexes for learning attempts, coding submissions and analytics events; 13 static PostgreSQL SQL/privacy tests pass; no live database used |
| 18 | Native compiler evidence harness | PARTIAL | 13 tests collected: 6 real Python/contract/process tests passed and 7 explicitly skipped because gcc, g++, javac and java are unavailable; this is not native-runtime certification |
| 19 | Per-record question recovery ledger | COMPLETE | Deterministic ledger reuses inventory, canonical normalization and fingerprints; a real batch processed 500 of 85,526 question-shaped records across 164 sources, emitted no payloads, and quarantined all 500; focused recovery tests pass |
| 20 | Founder company target reconciliation | COMPLETE | Existing company lens now exposes the ordered 20-company target, preserves Birlasoft/UST as legacy unconfigured labels, and adds safe spacing/hyphen aliases; focused lens tests pass (one unrelated fixture encoding test remains) |
| 21 | Infrastructure/content failure guard | COMPLETE | Persisted compiler/grader/content failure classifications return insufficient evidence, create no student repair, and never become misconceptions; 3 new behavioral tests pass |
| 22 | Full question payload recovery and versioned candidate banks | COMPLETE WITH TRUST GATE | Entire 85,526-record recoverable inventory scanned across 164 sources; 37,296 payloads recovered, 42,225 schema repairs applied, 43,966 duplicate records removed, 41,560 globally unique candidates retained, and 10,000 selected into 11 domain banks; 321 Python cases executed (270 pass, 51 fail), all candidates remain UNVERIFIED/QUARANTINED, release-eligible count is 0 |
| 23 | Full 10,000-question production gates and review queue | COMPLETE WITH TRUST GATE | All 10,000 selected candidates processed through structural, execution-shape, deterministic visualization and strict compiler-contract gates: 9,314 structural pass, 9,538 execution-shape pass, 1,962 visual adapters available, 3,195 compiler-applicable records classified (184 passed, 228 failed, 2,783 pending), 8,069 review-ready, 10,000 human-review required, and 0 release eligible. Versioned report and per-record review queue emitted; no payload mutation, database access, LLM, promotion or trust-gate bypass. |
| 24 | Production correction, question-bound visuals and student workspace | COMPLETE WITH TRUST GATE | Reprocessed all 10,000 selected candidates through deterministic content repair and visible-input visual binding: 2,509 candidates received safe schema/content corrections, 1,597 retain correction-gate reasons, 4,305 question-bound traces executed, 5,695 remain explicitly unavailable without safe inputs/patterns, and 3,195 compiler-applicable records remain pending after 184 prior passes and 228 prior failures were invalidated when repaired executable fields changed. Added the authenticated workspace route, formative hint/answer flow, Monaco/compiler handoff, deterministic playback and diagnosis/repair/retest surfaces. Structural gates remain 9,314 pass / 686 fail; release-eligible remains 0. Backend focused tests, frontend typecheck, production build/prerender and the full production pass passed; native compiler/PostgreSQL/browser E2E remains pending. |
| 25 | Corrected bank materialization, deterministic visual expansion and certification harness | COMPLETE WITH TRUST GATE | Materialized all 10,000 corrected payloads into `backend/app/data/candidates/question_corrections_v1/` with source evidence, SHA-256 digests and atomic manifest: 2,976 content/schema changes, 7,024 unchanged, 10,000 quarantined, 0 promoted/release-eligible. Final production scan: 4,865 question-bound visual traces available / 5,135 explicitly unavailable; 9,314 structural pass / 686 fail; 3,195 compiler-applicable pending. Certification harness processed all 3,195: 184 passed, 228 failed, 2,783 pending; evidence is not a trust transition. Added native C/C++/Java execution paths and a disposable PostgreSQL CI workflow, safe public question projection fields, and expanded deterministic bindings for aptitude, bitwise, search and number-theory concepts. Backend focused tests, frontend typecheck, build and prerender passed; local native toolchains/PostgreSQL/browser E2E remain pending. |
| 26 | Question-bound execution evidence and coding workspace controls | COMPLETE WITH TRUST GATE | Added a release-gated `/api/v1/questions/{id}/execution-trace` adapter that reuses the canonical compiler/source-analysis services and explicitly distinguishes runtime-verified, static, illustrative and unavailable evidence; recursively redacts output/answer/test channels and is registered in the canonical router registry. The coding workspace now supports custom stdin practice, explicit practice-vs-authoritative output, question-bound Trace & Debug, static source landmarks and bounded diagnostics without exposing private results. Added 12 focused backend trace tests, 3 editor integration tests, frontend question-intelligence tests (16 passed), typecheck, build and prerender passed. No content promotion: 10,000 remain quarantined/release-eligible 0; native compiler, PostgreSQL and browser E2E still require CI/runtime availability. |
| 27 | Full-bank concept-specific visual coverage and shared learning stage | COMPLETE WITH TRUST GATE | The real resolver was run across every materialized question in `question_corrections_v1`: 10,000/10,000 now return an available visual experience, 0 unavailable. Existing deterministic input-bound traces remain the first lane; 5,135 previously unavailable records now use 11 domain-specific conceptual models (with 42 total experience IDs across the bank), visible question/schema context preserved, and answer/private-test fields excluded. Added a full-bank regression test and a shared frontend stage for arrays/pointers, formulas, SQL relations, OS timelines, packet flow, graph/tree traversal and reasoning/verbal/STAR evidence maps. Focused backend visual tests and frontend stage/workspace tests pass; trust/release status remains unchanged. |
| 28 | A-to-Z question-solving experience integration | COMPLETE WITH TRUST GATE | Added the canonical PostgreSQL-backed question learning adapter: authoritative compiler submission validation with derived case counts/scores, account-owned attempt/evidence projection, deterministic diagnosis, safe guided repair, fresh independent retest and adaptive next-question recommendation. Mounted `/api/v1/question-learning` in the explicit router registry. Added one shared responsive workspace with Solve/Run, Visualize, AST, Debug and Submit states, source-linked diagnostics, runtime/static provenance, progressive hints, repair/retest gates and mastery/SRS/readiness projections. Focused backend and frontend tests pass; 10,000 remain quarantined/release-eligible 0; native runtime, disposable PostgreSQL and browser E2E remain pending. |
| 29 | Trusted student catalog and LeetCode-style browse | COMPLETE WITH TRUST GATE | Browse, random, detail and workspace now resolve only PostgreSQL `TRUSTED` + `PUBLISHED` rows through `question_store`; filters, pagination, solved exclusion, visual provenance and answer/private-test redaction are covered by 11 focused backend tests. Frontend Question Bank now uses real server search/filter/pagination, trust/release badges, visual availability and `/solve/:id` links; 4 focused UI tests pass. |
| 30 | Question-to-learning evidence bridge | COMPLETE WITH TRUST GATE | Released coding submissions now mark the server-created encounter binding before canonical learning persistence. Formative MCQ answers now persist server-graded attempts through `PostgresLearningService` with idempotency, hint-aware evidence and diagnosis/repair linkage. Backend bridge/catalog regression: 9 tests passed; frontend question-intelligence integration: 12 tests passed; production build/prerender passed. |
| 31 | Full-bank content production and strict visual correctness | COMPLETE WITH TRUST GATE | Processed 10,000 materialized candidates. Content normalization: 8,704 passed / 1,296 failed; all 10,000 remain human-review-required and 0 release-eligible. Question-bound visual verification: 4,421 runtime-verified, 3,303 concept-explanation review, 403 visible-input mismatches and 1,873 ungrounded patterns. No payload promotion or trust transition. |
| 32 | Full-bank compiler certification | COMPLETE WITH TRUST GATE | Classified 3,195 compiler-applicable records: 184 passed, 230 failed and 2,781 pending; 1,327 cases checked / 471 passed. Python was available for 3,170 records; 25 records lack a language contract. C/C++/Java native evidence remains pending where toolchains are unavailable. All evidence is digest-bound and release eligibility remains 0. |
| 33 | Unified publication review queue | COMPLETE WITH TRUST GATE | Joined content, visual and compiler evidence for exactly 10,000 candidates by identity. Emitted only source hashes, evidence statuses and blocker codes; no answers/private tests, no database access, no trust transition. All records remain non-servable pending independent correctness and human review. |
| 34 | Premium all-question visual stage | COMPLETE WITH TRUST GATE | Every existing visual binding now renders through the shared Question Experience Stage. The full-bank resolver returns 10,000/10,000 available bindings across 49 experience IDs with 0 unavailable; conceptual selection distinguishes two pointers, windows, search, sorting, lists, trees, graphs, DP, greedy, hashing, bits, strings, aptitude families, reasoning patterns, vocabulary/grammar/comprehension, pseudocode loops/branches, SQL joins/aggregates/windows, OS/DB/network state, and interview/verbal models. Runtime traces keep server-returned state; conceptual scenes stay explicitly conceptual and are anchored to visible question/context. Added reduced-motion support, clickable step timeline, replay, and animated transitions. Frontend focused tests: 12 passed; TypeScript check and production build/prerender passed. |
| 35 | Full-bank visual engine grounding and placement | COMPLETE WITH TRUST GATE | Re-ran the strict verifier after concept-specific inference and canonical engine expansion. Exactly 10,000/10,000 questions have visual bindings; 4,547 are question-bound runtime-verified and 5,453 are explicit conceptual explanation models awaiting review. The artifact contains 83 experience IDs and 35,967 visible visual steps, exceeding the 12,000 visual-state target without inventing extra questions. Final run recorded 0 visible-input mismatches and 0 ungrounded visual patterns. Added deterministic tree, DP, probability, SQL window, OS scheduling, networking, recursion and reasoning placements plus bounded real SQL window traces. No question was promoted and release eligibility remains 0. |
| 36 | Interactive visual learning contract | COMPLETE WITH TRUST GATE | Added safe visible-input replay for runtime traces (array, target, and window-size controls) through the existing server-owned visualization endpoint. Conceptual experiences now expose stable family-specific interaction metadata and prediction checkpoints while remaining explicitly non-executing and answer-safe. Added deterministic power-cycle, ratio/average/series, scheduler, transaction and packet-flow aliases over canonical engines. Backend visual tests: 49 focused and 24 coverage/placement checks passed; frontend visual workspace: 15 tests passed; production Vite/prerender build passed. Full-bank verifier remains exactly 10,000 processed, 4,547 runtime-verified, 5,453 conceptual-review, 0 input mismatches, 0 ungrounded patterns, and 0 release-eligible. |
| 37 | Grounded story aliases and private conceptual prediction | COMPLETE WITH TRUST GATE | Added 30 input-complete story aliases over existing deterministic DSA, aptitude, SQL, reasoning, DBMS and pseudocode engines. Story aliases fail closed when visible inputs are incomplete or malformed; verbal stories remain unsupported rather than receiving fabricated execution. Added private, non-grading prediction input with choice support and step reset to the shared conceptual visual stage. Alias tests: 36 passed; combined backend visual suites: 84 + 35 passed; frontend visual workspace: 17 passed. Full-bank verifier remains exactly 10,000 processed, 4,547 runtime-verified, 5,453 conceptual-review, 0 input mismatches, 0 ungrounded patterns, and 0 release-eligible because the selected records did not expose additional complete safe inputs. |
| 38 | Production persistence and question workspace hardening | COMPLETE WITH TRUST GATE | Added a repeatable Alembic baseline for clean and partially initialized databases, including idempotent index/table/column creation. Disposable PostgreSQL validation passed twice on both schemas. Strict learning lifecycle tests passed with real PostgreSQL: persisted attempt → evidence → diagnosis/repair → independent retest → recommendation, including derived compiler case counts/scores and server-submission idempotency. The student workspace now persists coding attempts before intelligence calls, never treats event IDs as attempt IDs, skips diagnosis for accepted attempts, and guards stale responses with retryable failure states. Focused backend: 13 tests passed; focused frontend workspace/intelligence suite: 21 tests passed. Content remains quarantined and release-eligible count remains 0. |
| 39 | Publication ordering and vision-aligned catalog work | COMPLETE WITH TRUST GATE | Added fail-closed canonical mapping resolution from the existing skill taxonomy, lesson registry, assessment-family policy and committed assessment definitions; conflicting/unknown mappings remain blocked. Publication queues now include mapping evidence and stable review priority ordering. The trusted student catalog now performs server-side search, skill filtering, and deterministic difficulty/time/title sorting with explicit trust, serving and visual states. Full-bank readiness re-evaluation processed 10,000 records: visual 10,000 pass, structural 0 pass, mapping 0 pass, execution 0 pass, compiler 6,407 not applicable / 3,593 blocked, automated checked 0, release eligible 0. Backend focused suites: 18 catalog/mapping/readiness tests plus recovery/production regression passed; frontend catalog/API tests: 7 passed; TypeScript passed. No unverified content was promoted. |

## Baseline observations

- Existing canonical release code requires PostgreSQL release metadata and a
  source-file hash before serving a question.
- Existing question records must be audited before any scale/content claim is
  made; no bulk generated content will be promoted by this branch.
- Runtime proof will be recorded as test output or pasted response bodies, not
  compilation alone.

## Current environment blocker

- A disposable local PostgreSQL instance is now available through Docker and was
  used for migration and learning-lifecycle verification. Native `gcc`, `g++`,
  `javac`, and `java` runtimes remain unavailable locally, so native compiler
  certification and browser E2E remain pending; no live database or BountyOps
  system was touched.

- The opt-in source inventory found 85,526 question-shaped records across 164
  unregistered files. These are recovery evidence only: every source remains
  quarantined until the independent correctness, provenance and contract gates
  are satisfied. This count is not a verified-question or publication count.

- The recovery ledger is metadata-only and per-record: source row, file hash,
  content fingerprint, normalization result, duplicate status, explicit tags,
  educational-contract presence, and quarantine decision. It never emits
  prompts, answers, hidden tests, solutions, or provenance claims.

- Batch 22 is the first payload-recovery pass rather than an audit-only ledger.
  It preserves normalized question payloads in `backend/app/data/candidates/question_recovery_v1/`,
  split by canonical domain, with source evidence and trust state attached to
  every row. It does not promote content: independent correctness review,
  native compiler evidence, PostgreSQL release metadata, and human review
  remain required.

- The frozen A-to-Z allocation is now represented by a deterministic alignment
  service: 5,500 formative and 4,500 private-independent targets across ten
  groups, D1–D5 depth labels, and six-family retest checks. A bounded
  non-compiler verifier produced content-bound evidence for 1,116 of the
  materialized records; 8,884 remain blocked. This evidence improves the
  execution gate only and does not promote or serve content.

## Batch 1 evidence

The governed-bank audit is intentionally an audit-only operation. It accessed no
database and mutated no content. It reports `records_missing_required_metadata`
for all 17,462 records because the current source corpus does not carry the
locked provenance fields consistently; those records remain quarantined until a
reviewed reconciliation supplies independent evidence.

## Batch 41 — strict answer evidence and genuine curriculum separation

Continues `7e48d4b9`: 3,752 current payload-bound, independently calculated
answer matches (2,637 new, one earlier ambiguous clock match withdrawn);
6,248 blocked. Only 1,117 distinct normalized prompts among checked rows,
not 3,752 unique questions. 902 rows share original source IDs; 4,287 rows
share normalized question wording. Private assessment family overlaps and
missing family IDs cannot count as independent allocation. The review gate
now consumes the complete curriculum alignment. See
`engineering/question-release-readiness.md` and
`backend/docs/research/question_independent_verification_v2_summary.json`
for exact evidence hash, reproduction commands, and quality blockers.
4 dependency-free unittest methods (26 subcases plus full bank and tamper
checks) and 14 directly executed curriculum assertion tests passed.
Full application regression is blocked by absent SQLAlchemy/pytest in this
workspace. No original bank content, trusted release, production or database
state was changed. Publication remains blocked.

## Batch 42 — safe bank repair, connected deduplication and compiler matrix

The conservative repair service was applied to the materialized versioned bank:
3,365 records changed mechanically, 10,000 source hashes were preserved, and
0 records were promoted. Duplicate resolution now selects 6,477 stable
representatives from 10,000 records and reports a 3,523-question unique deficit
without deleting source rows. Readiness now consumes this duplicate projection.
The current full run retains 3,752 independent deterministic answer passes,
10,000 visual passes, 0 structural passes, 0 curriculum allocations, and 0
release-eligible records. The compiler certification layer now supports
explicit four-language matrices while keeping missing implementations pending.
Focused backend regression: 76 tests passed; frontend catalog tests and
TypeScript remain passing. No trust state, production database, BountyOps or
main branch was modified.

## Batch 43 — human review handoff is now executable

Added the admin-only Question Quality Workbench at `/admin/question-review`.
It reads the exact versioned candidate bank and presents bounded, answer-safe
review previews with mappings, visual state, explanations, hints, test-case
counts and the current payload hash. Reviewers can explicitly approve or
reject a payload version; decisions are append-only, hash-bound, reviewer-
authenticated, rejection-note validated and idempotent. The API never writes
question content to MongoDB/PostgreSQL, changes trust, or publishes a record.

The review UI is linked from the founder console and uses the existing admin
guard, not a new navigation or question system. Six workbench tests, four
publication-contract tests, the release/readiness regression suite and
frontend TypeScript checking passed. The bank is still quarantined and the
release gate remains closed: review plumbing is complete, but no human review
has been fabricated and no content has been promoted.
