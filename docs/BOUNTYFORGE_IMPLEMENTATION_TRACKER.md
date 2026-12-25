# BountyForge implementation tracker

Updated: 2026-12-25
Branch: `release/bc-fast-0172`

This tracker distinguishes implemented code from independently verified capability. Static analysis, authored walkthroughs and actual runtime evidence are never interchangeable.

## Capability matrix

| Capability | Status | Evidence | Notes |
| --- | --- | --- | --- |
| Independent worker | Implemented / verified | Production build emits `compilerVisualization.worker` | Cancellable, bounded reducer |
| Normal Run isolation | Implemented / verified | `PublicCompiler.test.tsx` | Visualize does not call the run function |
| Shared visual event protocol | Implemented / verified | `compilerVisualization.test.ts` | Allocation, loop-check, memory-read, diagnostic, complete |
| Execution Cinema | Partial / verified | Focused UI tests + four-language iframe round-trip + `full-python-trace-smoke.mjs` + `AlgorithmArena.test.tsx` + Quick C++ loop trace test | Static, bounded Quick and opt-in Full Python timelines have jump-to-step, scrubber, reverse replay and 1.5x playback; Quick C++ range loops now expose per-iteration evidence; Full C/C++/Java trace remains pending |
| Memory Theatre | Partial / verified | `RuntimeTheatre.test.tsx` + focused UI suite + Full Python browser smoke | Actual bounded Quick and Full Python events render variables, operations and output; array/loop and native/Java Full coverage remain pending |
| AST Explorer | Partial / verified | Syntax-map reducer tests | Bounded source map; not a complete parser |
| Causal Error Intelligence | Partial / verified | Boundary-chain tests + division/loop/null causal tests + `RuntimeTheatre.test.tsx` | Deterministic static risks and observed Quick/runtime diagnostic events are source-linked; full native runtime causal parity is still pending |
| Versioned artifact cache | Implemented / verified | `compilerVisualCache.test.ts` | IndexedDB with in-memory fallback, guest/account-scoped keys, and bounded eviction (32 memory / 64 IndexedDB records) |
| Actual runtime tracing | Partial / verified | `compiler.runtime-trace.test.mjs` + `runtime-trace.test.mjs` + `full-python-trace-smoke.mjs` + browser round-trips | Bounded Quick runtime emits real events with source lines for C/C++/Python/Java, including C++ range-loop iterations and source-linked Quick runtime diagnostics; Full Python emits bounded variable/operation/output evidence; Full C/C++/Java now preserve actual bounded terminal output, runtime diagnostics and completion events without inventing variables or source lines; language-level Full instrumentation remains pending |
| Rebuilt runtime artifact | Partial / verified | `.runtime-runtime-trace-preview` and `.runtime-python-full-trace-preview` + package verifiers + browser round-trips | Quick preview has 112 verified hashes; the Python-only Full-trace preview has 80 verified hashes and a live-origin browser smoke; neither artifact is deployed |
| Four-language AST parity | Pending | No parser parity suite | Capability adapters are not yet certified |
| Parallel Universe | Partial / verified | `ParallelUniverse.test.tsx` + focused UI suite | Synchronized incorrect-versus-suggested static replay is source-derived and explicitly labeled assisted correction; independent corrected runtime evidence remains pending |
| Algorithm Arena | Partial / verified | `AlgorithmArena.test.tsx` + focused UI suite | Lazy-loaded universal event stage recognizes source-derived families, renders evidenced arrays/values, and supports play, pause, reverse, jump and scrubbing; stack/heap/graph renderers remain explicit gaps |
| Learning intelligence bridge | Partial / verified | `LearningBridge.test.tsx` + focused UI suite + offline evidence queue tests | Signed-in visual sessions read existing repair missions and due SRS cards, link into the canonical independent-retest path, and explicitly distinguish server-issued retest availability; visual evidence is metrics-only, bounded, stable-keyed, queued offline and flushed on reconnect/visibility; no mission/mastery write is performed |
| Observability/BountyOps | Partial / verified | Sanitized `compiler_visual_evidence` event + analytics contract tests + engine attribution + event-key dedupe test + migration `004_add_visual_evidence_idempotency` | Cache/runtime/evidence metrics distinguish static, Quick and Full visual captures; reconnect retries are idempotent by `event_id` in the client and canonical PostgreSQL unique index; dashboards, alerting, migration execution against the deployed DB and live telemetry aggregation remain pending |
| Production integration | Blocked by release gate | Not deployed; visual layers are lazy-split from the compiler page; candidate HTML exposes `meta[name=bountycode-build]` | `bc-fast-0172` is paired with the immutable runtime that allows its preview origin; production remains unchanged |

## Verified commands

- `npx vitest run src/services/compilerVisualization.test.ts src/services/compilerVisualCache.test.ts src/pages/PublicCompiler.test.tsx --environment jsdom --pool=forks --maxWorkers=1`
- `npx vitest run src/services/compilerVisualization.test.ts src/services/bountyForgeEvidence.test.ts src/services/compilerVisualCache.test.ts src/pages/PublicCompiler.test.tsx --environment jsdom --pool=forks --maxWorkers=1`
- `npx vitest run src/components/bountyforge/RuntimeTheatre.test.tsx src/components/bountyforge/ParallelUniverse.test.tsx src/pages/PublicCompiler.test.tsx src/services/compilerVisualization.test.ts src/services/bountyForgeEvidence.test.ts src/services/compilerVisualCache.test.ts --environment jsdom --pool=forks --maxWorkers=1` (6 files, 22 tests)
- `npx vitest run src/components/bountyforge/LearningBridge.test.tsx src/components/bountyforge/ParallelUniverse.test.tsx src/components/bountyforge/RuntimeTheatre.test.tsx src/pages/PublicCompiler.test.tsx --environment jsdom --pool=forks --maxWorkers=1` (4 files, 14 tests)
- `npx vitest run src/components/bountyforge/AlgorithmArena.test.tsx src/components/bountyforge/LearningBridge.test.tsx src/components/bountyforge/ParallelUniverse.test.tsx src/components/bountyforge/RuntimeTheatre.test.tsx src/pages/PublicCompiler.test.tsx src/services/compilerVisualization.test.ts src/services/bountyForgeEvidence.test.ts src/services/compilerVisualCache.test.ts --environment jsdom --pool=forks --maxWorkers=1` (8 files, 25 tests)
- `npx vitest run src/components/bountyforge/AlgorithmArena.test.tsx src/components/bountyforge/LearningBridge.test.tsx src/components/bountyforge/ParallelUniverse.test.tsx src/components/bountyforge/RuntimeTheatre.test.tsx src/pages/PublicCompiler.test.tsx src/services/compilerVisualization.test.ts src/services/bountyForgeEvidence.test.ts src/services/compilerVisualCache.test.ts --environment jsdom --pool=forks --maxWorkers=1` (8 files, 26 tests)
- `node --test compiler-browser/quick.test.mjs compiler-browser/host/bountyforge/quick/compiler.runtime-trace.test.mjs` (21 tests)
- `node --test compiler-browser/quick-origin.test.mjs`
- `npx tsc --noEmit --pretty false`
- `python -m pytest tests/test_bountyforge_analytics_contract.py -q`
- `npm run build`
- `node compiler-browser/full-python-trace-smoke.mjs https://bountycode.pages.dev .runtime-python-full-trace-preview`

## Measurements

Host-side Quick reducer smoke benchmark, 30 traced executions per language, measured with Node `performance.now()`; this is not a browser-device benchmark and must not be used as the student latency claim.

| Language | Trace events | p95 reducer time | Largest serialized trace |
| --- | ---: | ---: | ---: |
| C | 14 | 0.532 ms | 1,881 bytes |
| C++ | 3 | 0.028 ms | 517 bytes |
| Python | 9 | 0.190 ms | 1,258 bytes |
| Java | 8 | 0.078 ms | 1,138 bytes |

Browser artifact round-trip against the rebuilt local package used the real isolated iframe and module worker, with runtime-origin requests intercepted to the rebuilt package; it was not a production deployment. Results: C `success=true`, stdout `42`, 14 events, output line 2; C++ `success=true`, stdout `9`, 3 events, output line 2; Python `success=true`, stdout `2\n`, 9 events, output line 2; Java `success=true`, stdout `9\n`, 5 events, output line 2. All traces reported `evidence=runtime-trace` and `complete=true`. Preview inventory SHA-256: `a59b788e3a11152b880fe4bb4191bd6a57df1f118257937b8bb6974ed73bacaa`.

Full Python opt-in browser smoke against the Python-only rebuilt package returned stdout `6\n`, 18 runtime events and `complete=true` with `evidence=runtime-trace`; the trace included variable writes at source line 2 and output at line 4. Headless Chromium reported approximately 2.57 seconds for this cold-ish Full round-trip. This is a functional evidence check, not a latency claim, and the package is not deployed.

Algorithm Arena is lazy-loaded with the other independent visual layers. Its focused suite verifies source-derived sorting/array recognition, evidence rendering, bounded playback controls and the explicit no-fabrication state when a structure-specific runtime event is absent. No new compiler latency claim is made by this UI slice.

## Release blockers

1. Add language-specific Full-runtime variable/stack/heap instrumentation and source mapping for the native C/C++ and Java engines, with execution-parity tests; terminal evidence is now available across all four languages, but this is not a four-language variable-trace parity claim.
2. Replace the bounded syntax map with independently tested parser adapters; unsupported constructs must remain explicit.
3. Apply and verify migration `004_add_visual_evidence_idempotency` against the deployed database, then add cache-hit, worker-failure and unsupported-construct aggregation.
4. Connect evidence to the canonical repair/mastery services without allowing visual completion or assisted correction to award mastery.
5. Run browser accessibility, low-end responsive and performance regression gates before production promotion.
