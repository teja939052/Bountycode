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
| Execution Cinema | Partial / verified | Focused UI tests + build | Replay controls, jump-to-frame, 1.5x; no live trace yet |
| Memory Theatre | Partial / verified | Causal reducer tests | Array/loop memory cells only |
| AST Explorer | Partial / verified | Syntax-map reducer tests | Bounded source map; not a complete parser |
| Causal Error Intelligence | Partial / verified | Three-step boundary chain test | Static evidence only; proven vs suspected still needs full model |
| Versioned artifact cache | Implemented / verified | `compilerVisualCache.test.ts` | IndexedDB with in-memory fallback; guest scope in public compiler |
| Actual runtime tracing | Pending | No parity gate passed | Existing Python/AI routes are not promoted by this layer |
| Four-language AST parity | Pending | No parser parity suite | Capability adapters are not yet certified |
| Parallel Universe | Pending | No synchronized trace contract | Requires actual or reviewed reference evidence |
| Learning intelligence bridge | Pending | No evidence contract integration | Watching/applying correction must not award mastery |
| Observability/BountyOps | Pending | No visual metrics route added | Needs sanitized worker/cache/unsupported metrics |
| Production integration | Blocked by release gate | Not deployed | Main and production remain unchanged |

## Verified commands

- `npx vitest run src/services/compilerVisualization.test.ts src/services/compilerVisualCache.test.ts src/pages/PublicCompiler.test.tsx --environment jsdom --pool=forks --maxWorkers=1`
- `npx tsc --noEmit --pretty false`
- `npm run build`

## Release blockers

1. Add language-specific runtime instrumentation with execution-parity tests before labeling any trace as `runtime-trace`.
2. Replace the bounded syntax map with independently tested parser adapters; unsupported constructs must remain explicit.
3. Add sanitized telemetry for analysis latency, cache hits, worker failures, truncation and unsupported constructs.
4. Connect evidence to the canonical repair/mastery services without allowing visual completion or assisted correction to award mastery.
5. Run browser accessibility, low-end responsive and performance regression gates before production promotion.
