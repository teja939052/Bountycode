# Browser-only C++ preparation experiment (2026-12-24)

Opt-in candidate inventory: `1314d93e39f7a86449007baf22cc2712f8c8ca6df0ea8e4de152b00bad7e6c0b`.
It inherits Python/Java preview `53136c1d5f9a83be544e61c09a7e2d829af5933a3d1da8ecbd08763316132ba3` and only changes the browser C/C++ driver. It enables the existing per-header precompiled-header cache and installs only linker library directories for the supported browser invocation. New header combinations still require PCH construction; macros or incompatible source structures can use the normal compile path. Guest execution remains a fresh WASI instance and the server judge remains authoritative. Cache entries are bounded; the additional memory may be unsuitable for constrained devices. This is a local experimental pin, not the published runtime or a mobile certification.

Local Chromium 158, verified local assets and no outgoing browser requests:

- Immediate cold C++ source: parent 17,210 ms; candidate 14,136 ms on one sample each. These are individual samples, not representative p95 measurements.
- Five immediately changed-source C++ runs: parent 2,362–5,004 ms; candidate 678–1,046 ms. On a separate ten-run candidate sequence: 633–1,756 ms, p95 1,756 ms. The subsecond goal is not met reliably.
- With a 15-second first editing window (including a changed draft after 1.5 seconds), the final draft completed preparation in 12.7 seconds and the ensuing first run took 258 ms. Three further edited drafts had a 2.5-second editing/preparation interval and runs of 41, 25 and 23 ms. These run-only numbers exclude preparation, are small-sample, and do not imply zero wait for students who click immediately.
- Eight independently asserted C++ fixture cases produced the same output, exit status and diagnostic for both versions, including input/state, STL containers, macros, conditional and repeated includes, syntax error and recovery. This is a smoke test, not complete language parity or a mobile test.
- A combined-candidate smoke also ran changed C, Python and Java successfully once each; these are not broad parity results.
- The Java worker-refill scheduling experiment was rejected: one five-edit p95 was 5,238 ms against 3,151 ms parent; the samples are limited and neither passes the target.

The profile validator previously rejected a valid `pchBytes` value above 3.6 million, causing the entire diagnostic profile to disappear. It now accepts that one metric up to the PCH cache's 64 MiB limit; the prior numerical limits stay unchanged for all other metrics.

To reproduce from a verified parent runtime:

```
node compiler-browser/repack-browser-fast-repeats-experiment.mjs PARENT CANDIDATE cpp-pch
node compiler-browser/verify-package.mjs CANDIDATE
node compiler-browser/benchmark-cpp-pch-parity.mjs PARENT CANDIDATE
BOUNTYFORGE_WARM_RUNS=10 BOUNTYFORGE_EDIT_MS=0 BOUNTYFORGE_FIRST_LEAD_MS=0 BOUNTYFORGE_EDIT_EACH_RUN=true BOUNTYFORGE_SEMANTIC_EDITS=true node compiler-browser/benchmark-local-runtime.mjs CANDIDATE cpp
BOUNTYFORGE_PREPARE_DRAFT=true BOUNTYFORGE_WARM_RUNS=3 BOUNTYFORGE_FIRST_LEAD_MS=15000 BOUNTYFORGE_FIRST_EDIT_MS=1500 BOUNTYFORGE_EDIT_MS=2500 BOUNTYFORGE_EDIT_EACH_RUN=true BOUNTYFORGE_SEMANTIC_EDITS=true node compiler-browser/benchmark-local-runtime.mjs CANDIDATE cpp
```

Before public use, verify broad C++ parity, freshness and cancellation, memory pressure on actual low-end devices, Firefox and WebKit behavior, production static delivery and real CDN limits. The browser downloads runtime assets; no new paid execution server is required, although static hosting and bandwidth are subject to the user's existing provider limits.
