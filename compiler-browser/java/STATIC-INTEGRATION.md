# Static Java frontend + Ristretto disposable execution integration

Reported successful weak-reference candidate: 250/250 reference executions, fresh/reused lambda 18/18 each, smoke 16/16, no CSP violations, warm frontend p50 84 ms / p95 1.29 s. This is not end-to-end browser execution evidence.

The optional BOUNTYFORGE_TEAVM_CERT_DIR must point to the results directory containing candidate/, fresh-smoke.json, reuse-smoke.json, lambda-fresh.json, lambda-reuse.json and parity.json from run-static-js-candidate.sh. Supply BOUNTYFORGE_NATIVE_ORACLE and the previously verified BOUNTYFORGE_TEAVM_SDK_SHA256. The build validates all manifest asset hashes, exact original native reference outputs, fixture digests, reported smoke/lambda completeness and compiler inventory identity. These local reports are consistency checks, not signatures. Only this exact candidate is copied into a digest-named static asset folder on the runner origin. The compile-only worker receives no Ristretto assets and never runs student code. The split bridge converts bounded transferable class buffers to the existing Java 21 class-file protocol. All execution remains in a new Ristretto worker per run, including cache hits. The old compiler remains the default when no certificate directory is specified; there is no silent fallback in the static candidate.

Use BOUNTYFORGE_JAVA_SPLIT_WORKERS=true, BOUNTYFORGE_RISTRETTO_REF=bbdaa31e1c0761cb10c019d67e80d3484429f4e0, BOUNTYFORGE_JAVA_BATCH_POLLS=true, BOUNTYFORGE_TEAVM_CERT_DIR pointing to the qualified results directory, existing exact HTTPS parent, verified SDK hash and oracle. Disable fresh reactor, shared modules, file-manager and method-profiling experiments. Reuse existing Ristretto WASM only if the existing runtime stamp matches. Build into a new output directory. No production changes. Verify package, run four-language correctness and Java parity on real HTTPS staging, then stress, cancellation, resource bounds, cross-browser and mobile certification. Static compiler latency alone does not measure end-to-end JVM startup or execution.

### Staging test invocation

Set BOUNTYFORGE_EXPECT_STATIC_JAVA=true for smoke and certification reports when staging the new host. The handshake refuses the legacy compiler and successful uncached runs must include staticCompileMs. Class-cache hits must omit that timing. The evidence gate rejects mixing the two compiler modes. Start with the existing four-language correctness suite, then a small parity shard containing the lambda-dependent fixtures (offset 130 count 20). If these pass, run full parity and the remaining suites. The 84 ms reported figure is compile-only, not full run latency. No changes to main or production.

### Cold adapter checkpoint (2027-01-02)

The worker now overlaps pinned SDK retrieval with compiler import, and requires both to succeed before creating a compiler session. The installed adapter URL includes its own SHA-256; vendor URLs retain the certified inventory digest. This avoids stale service-worker adapter hits without unnecessarily versioning unchanged vendor assets. No change to Java bytecode validation, guest execution, trace instrumentation or runtime asset verification.

A paired local Chromium test used the same earlier certified TeaVM/Ristretto asset package and the current split bridge, with a fresh browser process/context per run, no prewarm, no service worker, and no HTTP cache. Timings begin at the run message after the iframe handshake. The loader bridge was transpiled locally with a loopback parent; this is not a rebuilt or deployed package, WAN measurement or release qualification.

| Scanner metric (3 samples per variant) | Previous adapter | Concurrent adapter |
|---|---:|---:|
| Compiler preparation + compilation median | 4,061 ms | 3,135 ms |
| Run-to-result median | 11,198 ms | 11,930 ms |
| VM initialization median | 2,828 ms | 2,566 ms |

All six Scanner results were correct. End-to-end samples were 11,198 / 10,940 / 13,625 ms before and 11,930 / 9,425 / 14,088 ms after. The small sample establishes neither a total latency improvement nor a precise p95; the end-to-end median was slower. Separate traced runs each emitted six real events and correct stdout (11,055 / 9,789 ms). Do not advertise a subsecond cold start. The remaining JVM init/guest execution costs require a rebuilt, profiled runtime and full parity, cancellation, isolation and device qualification. Revert the adapter commit if representative end-to-end regressions are confirmed; do not weaken execution or trace semantics to meet latency.

A further four fresh Chromium sessions used the final hash-suffixed worker URL with the same vendor package: binary search (24 source lines) 8,177 ms; longest substring/sliding window (22 lines) 9,856 ms; edit distance/dynamic programming (32 lines) 9,828 ms; instrumented variable update 9,304 ms. Exact expected stdout passed for all four, and the traced case again emitted six real events. These are single-sample checks, not statistical latency claims.
