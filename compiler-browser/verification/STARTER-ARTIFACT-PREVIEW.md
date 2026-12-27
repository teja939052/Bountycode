# Exact public source artifact preview (2026-12-23)

Scope: browser practice only; official server assessments remain authoritative.
The parent is the exact verified a48c881d runtime. The opt-in preview
d0bc5db462d82922cb236719bd86dba4a7294ffc77b61c8e205a1459cd2f8316
contains compiled artifacts for the six exact C/C++/Java public editor starter
and example strings. The runtime verifies artifact SHA-256 and size; all other
sources, missing artifacts, failed integrity checks and fetch failures use the
ordinary compiler. No output is cached and changing stdin still executes the
guest. Java retains a fresh disposable execution VM.

## Reproduce

From a checkout with the frontend and compiler-browser dependencies installed:

1. Materialize and verify the a48c881d runtime package.
2. `node compiler-browser/build-starter-artifacts.mjs PARENT RAW` (Chromium required).
3. `node compiler-browser/strip-starter-artifacts.mjs RAW STRIPPED`.
4. `node compiler-browser/repack-starter-preview.mjs PARENT STRIPPED PREVIEW`.
5. `node compiler-browser/verify-package.mjs PREVIEW`.
6. `BOUNTYFORGE_PUBLIC_STARTERS=true BOUNTYFORGE_REQUIRE_STARTER_HIT=true BOUNTYFORGE_EDIT_MS=0 BOUNTYFORGE_FIRST_LEAD_MS=0 node compiler-browser/benchmark-local-runtime.mjs PREVIEW c cpp java`.
7. Repeat with `BOUNTYFORGE_STARTER_ID=example-0` and with
   `BOUNTYFORGE_EDIT_EACH_RUN=true BOUNTYFORGE_SEMANTIC_EDITS=true`
   (separate runs). Changing source must use the compiler and change stdout.

The packaged native outputs strip only DWARF custom sections. Native starter
sizes: C 200,031 -> 45,063 bytes; C++ 3,150,883 -> 349,774 bytes.
Retained metadata includes the name and target_features custom sections.
This is not an interpreter shortcut, source normalization or a fake output.
The pinned artifact directory is in the checkpoint archive, because compiler
builds may differ across environments.

## Decision

Keep this as an explicit experimental pin, not the default or an authorized
deployment. Exact native first-click latency reached sub-300 ms in local
Chromium; the Java artifact eliminates javac, but VM dependence still costs
seconds and samples were slower than baseline. Arbitrary edited C/C++/Java
code still invokes the real compiler and is not sub-second cold. Existing
Python bootstrap and startup experiments remain separate. No production
changes, real CDN benchmark, mobile benchmark or production p95 claim.

The independent cold-work experiment uses LLD --strip-debug and defers
speculative Java module/executor boot. It is not registered as a runtime
version: regressions in first-click latency outweigh repeat improvements.
See the recorded raw observations.
