# Domain Visual Engine — pilot architecture

The curriculum scope remains frozen. This is a rendering upgrade, not a lesson registry, assessment writer or new progress system.

## Existing source of truth
Demo.trace → buildTrace → SimulationStage (exported as AnimationStage) → DomainPrimitiveScene. No private animation clock. GSAP advances the normalized time cursor; visible object movement is an analytically sampled spring (380 / 28 / 0.8) so forward/backward seeks are deterministic. A linear clock is intentional; it is not a linear visual movement. Existing prediction gate and evidence boundary remain unchanged.

## First three primitives
- MemoryCell: 2.5D layered storage, optional authored address/byte metadata, explicit selection/ghost, mutation pulse. Do not invent physical memory addresses for abstract variables.
- FlyingToken: quadratic path between measured layout anchors; source value remains in its slot, transfer/compute occurs only after a prediction.
- PointerCursor: magnetic badge with spring interpolation and bounded velocity tilt; only actual inspected indices.
- Responsive layout derives anchors from a ResizeObserver-measured stage width; array rows wrap on portrait. SVG redraw is not claimed to be entirely GPU-composited. All animated object motion uses translation/rotation/scale/opacity; dimensions are recalculated on resize, not tweened.

## Showcase
Use the existing local Vite fixture /tests/fixtures/simulation.html and choose Primitive showcase: running sum (quiz-loops-15). It combines all three primitives on a real accumulator trace with changed-input predictions. Memory and track pilots also use the shared primitives. The other semantic renderers remain intact. No new dependencies.

## Next primitives (not implemented yet)
ElasticContainer, SpotlightMask, PacketTracer, SchedulerTrack, RelationalGrid, MathCanvas, CodeSyncRibbon, plus explicitly authored address/pointer-tether models. Do not call the 2,000 lessons complete or production-ready from three primitives. No fabricated language-specific line number or byte address. Each new composition needs semantic, mobile, reduced-motion and browser validation.

## Validation
npm ci, npm run test:learning, npx vitest run src/components/visual-primitives, npm run typecheck, npm run build, npm run test:simulation:browser. Manual browser workflow remains the quality gate; no deployment in this change.

### Recorded verification
Executed an isolated Node 22 harness against geometry.ts, exact Git blob 57eb5a6b3690218609d77f5e4f3bdeb9b053a2b1: 12/12 tests passed (1,001 seek samples, arc/pointer endpoints, tilt, layout collision/bounds for 0–20 cells at five widths, authored width weighting, phase bounds). The React composition tests and real-browser showcase test are committed, not executed. Full Vitest, TypeScript and browser checks are blocked here by GitHub DNS; the branch remains preview-gated. The existing test:learning command now covers both learning and visual-primitives directories. Frozen snapshot copies prevent renderer mutation. No new lessons.

## Code and focus pilot + palette revision
Neutral white/slate surfaces, cobalt execution/selection, emerald correctness and amber incorrect-prediction outlines; violet high-bound pointer distinguishes roles. CodeSyncRibbon consumes exact authored source line metadata and sampled spring position. SpotlightMask is an SVG opacity wrapper driven by explicit focus sets (active ids override eliminated ids), not a CSS transition. Binary-search fixture uses the existing canonical player, fixed sorted values [2,5,8,12,16,23,38], adjustable target and exact Python code. Fixture only: no new published lesson or binding. Anchors derive from stage-local responsive layout rather than viewport coordinates. Tests authored for all targets 0–40, source lines, reverse seek and eliminated indices. Full browser/typecheck pending. Code badge panel is adjacent to the source, not inline. No new dependencies.

Follow-up: language-aware tokenization preserves Python floor division, found-state focus dims all nonmatching cells, and the browser gate includes binary-search source/spotlight reverse-seek assertions. Full browser execution remains pending.
