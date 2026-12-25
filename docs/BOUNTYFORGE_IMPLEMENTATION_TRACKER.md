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
| Execution Cinema | Partial / verified | Focused UI tests + four-language iframe round-trip | Static and actual bounded Quick timelines have jump-to-step, scrubber and 1.5x playback; Full trace still pending |
| Memory Theatre | Partial / verified | Causal reducer tests | Array/loop memory cells only |
| AST Explorer | Partial / verified | Syntax-map reducer tests | Bounded source map; not a complete parser |
| Causal Error Intelligence | Partial / verified | Boundary-chain tests + division/loop/null causal tests | Deterministic static risks are source-linked; runtime-aware causal parity is still pending |
| Versioned artifact cache | Implemented / verified | `compilerVisualCache.test.ts` | IndexedDB with in-memory fallback; guest scope in public compiler |
| Actual runtime tracing | Partial / verified | `compiler.runtime-trace.test.mjs` + local iframe round-trip | Bounded Quick runtime emits real events for C/C++/Python/Java; Full runtime and source-line mapping still pending |
| Rebuilt runtime artifact | Partial / verified | `.runtime-runtime-trace-preview` + package verifier + browser round-trip | Rebuilt Quick bridge/compiler into a verified local package; 112 hashes passed; not deployed |
| Four-language AST parity | Pending | No parser parity suite | Capability adapters are not yet certified |
| Parallel Universe | Pending | No synchronized trace contract | Requires actual or reviewed reference evidence |
| Learning intelligence bridge | Partial / verified | `bountyForgeEvidence.test.ts` + PublicCompiler integration | Metrics-only evidence queues offline and never awards mastery; canonical repair/mastery consumption remains pending |
| Observability/BountyOps | Partial / verified | Sanitized `compiler_visual_evidence` event + analytics contract tests | Cache/runtime/evidence metrics have a delivery path; dashboards, alerting and live DB verification remain pending |
| Production integration | Blocked by release gate | Not deployed | Main and production remain unchanged |

## Verified commands

- `npx vitest run src/services/compilerVisualization.test.ts src/services/compilerVisualCache.test.ts src/pages/PublicCompiler.test.tsx --environment jsdom --pool=forks --maxWorkers=1`
- `npx vitest run src/services/compilerVisualization.test.ts src/services/bountyForgeEvidence.test.ts src/services/compilerVisualCache.test.ts src/pages/PublicCompiler.test.tsx --environment jsdom --pool=forks --maxWorkers=1`
- `npx tsc --noEmit --pretty false`
- `python -m pytest tests/test_bountyforge_analytics_contract.py -q`
- `npm run build`

## Measurements

Host-side Quick reducer smoke benchmark, 30 traced executions per language, measured with Node `performance.now()`; this is not a browser-device benchmark and must not be used as the student latency claim.

| Language | Trace events | p95 reducer time | Largest serialized trace |
| --- | ---: | ---: | ---: |
| C | 14 | 0.282 ms | 1,755 bytes |
| C++ | 3 | 0.045 ms | 490 bytes |
| Python | 9 | 0.082 ms | 1,177 bytes |
| Java | 8 | 0.160 ms | 1,066 bytes |

Browser artifact round-trip against the rebuilt local package used the real isolated iframe and module worker, with runtime-origin requests intercepted to the rebuilt package; it was not a production deployment. Results: C `success=true`, stdout `42`, 14 events; C++ `success=true`, stdout `9`, 3 events; Python `success=true`, stdout `2\n`, 9 events; Java `success=true`, stdout `9\n`, 5 events. All traces reported `evidence=runtime-trace` and `complete=true`. Preview inventory SHA-256: `f9cb52cb68d8d0be3fc824794a7d581629f1f407779433a9f2dc3116e1f7a891`.

## Release blockers

1. Add language-specific Full-runtime instrumentation and source mapping with execution-parity tests before expanding `runtime-trace` beyond the bounded Quick subset.
2. Replace the bounded syntax map with independently tested parser adapters; unsupported constructs must remain explicit.
3. Verify the sanitized telemetry contract against the deployed database and add cache-hit, worker-failure and unsupported-construct aggregation.
4. Connect evidence to the canonical repair/mastery services without allowing visual completion or assisted correction to award mastery.
5. Run browser accessibility, low-end responsive and performance regression gates before production promotion.
