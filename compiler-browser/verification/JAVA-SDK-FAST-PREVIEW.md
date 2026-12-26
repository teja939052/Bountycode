# Verified Java SDK ingestion — local preview (2026-12-24)

Candidate: `3e578b894f0f083f9f0f13bf4ca490047ea198c8a7673fb7f41f74f46cb468ee`.
Parent: `1ed587377da465cc0230b8ccbe5c0d91f1758f8d7d01cb7b1de925860b6c30f3`.

The static JS TeaVM compiler no longer inflates the SDK using generated Java
code. Browser-native gzip decoding overlaps compiler module loading. Both the
compressed and raw SHA-256 and exact bounded lengths are verified before any
class is passed to the compiler. The parser preserves all 7,556 Java 21 classes,
original names, exact contents, order and independent ownership, using the
original compiler's file insertion function. It does not remove SDK classes,
change compiler options, or bypass actual source compilation. Failures discard
the compiler session. The Java runtime remains the isolated single-use JVM.

## Local observations

- Direct compiler cold sessions (three different feature fixtures): old
  2,078 / 1,363 / 2,203 ms, new 1,113 / 732 / 1,316 ms. Same bytecode and
  diagnostics. All 250 Java fixture sources produced identical bytecode sets,
  with identical syntax-error diagnostics and successful recovery. Direct
  compile does not include the JVM.
- Full fresh arbitrary Java compile and execution: 6,796 -> 6,441 ms.
  Immediate semantically edited samples: 320, 222, 2,909 ms; the disposable
  VM pool ran out. The candidate does not pass the first-run or warm p95
  1,000 ms gate. Only opt-in preview routing is registered, no deployment.
- Waiting for the immutable JDK image and precompiled module set before
  starting the first VM regressed cold to 6,911 ms and repeat p95 to 3,519 ms;
  retain the independent experiment script, not a runtime pin.
- Independently tested @yowasp/clang 22.0.0-git20695-13 in real browser
  worker under strict CSP, with verified existing WASI guest. C first
  compile+run 7,216 ms and edited 104 ms; C++ 8,776 ms and edited 3,175 ms.
  All four actual outputs matched, including fresh state. Toolchain assets
  total 104.4 MB; no substitution or integration. Reject for cold latency.

## Reproduce

From the verified combined parent:

```sh
node compiler-browser/repack-java-sdk-preview.mjs PARENT CANDIDATE
node compiler-browser/verify-package.mjs CANDIDATE
node compiler-browser/benchmark-java-sdk.mjs PARENT CANDIDATE
BOUNTYFORGE_FULL_JAVA_PARITY=true node compiler-browser/benchmark-java-sdk.mjs PARENT CANDIDATE
BOUNTYFORGE_TAMPER_JAVA_SDK=true node compiler-browser/benchmark-java-sdk.mjs PARENT CANDIDATE
BOUNTYFORGE_WARM_RUNS=3 BOUNTYFORGE_EDIT_EACH_RUN=true BOUNTYFORGE_SEMANTIC_EDITS=true BOUNTYFORGE_EDIT_MS=0 BOUNTYFORGE_FIRST_LEAD_MS=0 node compiler-browser/benchmark-local-runtime.mjs CANDIDATE java
node compiler-browser/repack-java-cold-assets-preview.mjs CANDIDATE EXPERIMENT
npm install --prefix /tmp/alternative @yowasp/clang@22.0.0-git20695-13
node compiler-browser/benchmark-yowasp-alternative.mjs PARENT /tmp/alternative/node_modules/@yowasp/clang
```

Run all unit suites and verify the candidate inventory before any preview
deployment. Corrupted compressed SDK is rejected before class output. Browser
observations here use local Chromium 158, no real CDN, no mobile timing, no
cross-browser qualification of this candidate. Native DecompressionStream
  is required for this opt-in path; unsupported browsers are not certified. The sample counts are limited
and no production SLO is implied. Assessments and deployed defaults remain
untouched. The JSON evidence contains raw observations and class hashes.
