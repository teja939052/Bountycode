# Static Java frontend + Ristretto disposable execution integration

Reported successful weak-reference candidate: 250/250 reference executions, fresh/reused lambda 18/18 each, smoke 16/16, no CSP violations, warm frontend p50 84 ms / p95 1.29 s. This is not end-to-end browser execution evidence.

The optional BOUNTYFORGE_TEAVM_CERT_DIR must point to the results directory containing candidate/, fresh-smoke.json, reuse-smoke.json, lambda-fresh.json, lambda-reuse.json and parity.json from run-static-js-candidate.sh. Supply BOUNTYFORGE_NATIVE_ORACLE and the previously verified BOUNTYFORGE_TEAVM_SDK_SHA256. The build validates all manifest asset hashes, exact original native reference outputs, fixture digests, reported smoke/lambda completeness and compiler inventory identity. These local reports are consistency checks, not signatures. Only this exact candidate is copied into a digest-named static asset folder on the runner origin. The compile-only worker receives no Ristretto assets and never runs student code. The split bridge converts bounded transferable class buffers to the existing Java 21 class-file protocol. All execution remains in a new Ristretto worker per run, including cache hits. The old compiler remains the default when no certificate directory is specified; there is no silent fallback in the static candidate.

Use BOUNTYFORGE_JAVA_SPLIT_WORKERS=true, BOUNTYFORGE_RISTRETTO_REF=bbdaa31e1c0761cb10c019d67e80d3484429f4e0, BOUNTYFORGE_JAVA_BATCH_POLLS=true, BOUNTYFORGE_TEAVM_CERT_DIR pointing to the qualified results directory, existing exact HTTPS parent, verified SDK hash and oracle. Disable fresh reactor, shared modules, file-manager and method-profiling experiments. Reuse existing Ristretto WASM only if the existing runtime stamp matches. Build into a new output directory. No production changes. Verify package, run four-language correctness and Java parity on real HTTPS staging, then stress, cancellation, resource bounds, cross-browser and mobile certification. Static compiler latency alone does not measure end-to-end JVM startup or execution.

### Staging test invocation

Set BOUNTYFORGE_EXPECT_STATIC_JAVA=true for smoke and certification reports when staging the new host. The handshake refuses the legacy compiler and successful uncached runs must include staticCompileMs. Class-cache hits must omit that timing. The evidence gate rejects mixing the two compiler modes. Start with the existing four-language correctness suite, then a small parity shard containing the lambda-dependent fixtures (offset 130 count 20). If these pass, run full parity and the remaining suites. The 84 ms reported figure is compile-only, not full run latency. No changes to main or production.

### Draft compilation and Run-to-output acceptance

The static Java split frame advertises `javaDraftCompile` separately from the
legacy split-worker capability. The public compiler and coding workspace can
compile an idle draft locally before Run: the compiler receives source only,
the bounded class cache is keyed to the exact source and runtime, and no
student JVM or stdin is started by draft preparation. A later Run claims
a disposable executor and uses the cached classes only on an exact match.
Older split runtimes fall back to runtime-only preparation. Python workspace
preparation is source-independent and still uses a disposable interpreter.

For the pinned Scanner-warmup preview, generate a **local sparse overlay** with:

```sh
node compiler-browser/repack-java-draft-preview.mjs \
  /path/to/pinned/runtime-inventory.json \
  /path/to/pinned/ristretto/assets/index-output-recovery.js \
  /path/to/new-overlay
```

The script verifies the parent inventory and bridge before building and emits
a new inventory SHA-256. Only the bridge and inventory are present in the
overlay; all other entries must be served from the authenticated parent.
Before staging, add an explicit immutable version mapping with no fallback
for changed assets, verify the assembled full package, pin the frontend to
that exact version, and run correctness and isolation suites. Do not deploy
the sparse overlay as an independent package or overwrite the original pin.

To measure all four languages against an exact HTTPS candidate, with at least
10 warm samples per language and a 500ms warm p95 acceptance target:

```sh
cd compiler-browser
BOUNTYFORGE_EXECUTOR_PREVIEW=true \
BOUNTYFORGE_PREVIEW_ORIGIN=https://YOUR-PAGES-PREVIEW \
BOUNTYFORGE_RUNTIME_ORIGIN=https://YOUR-RUNTIME-PREVIEW \
BOUNTYFORGE_RUNTIME_VERSION=YOUR-INVENTORY-SHA256 \
BOUNTYFORGE_WARM_RUNS=10 BOUNTYFORGE_WARM_P95_MS=500 \
node preview-latency.mjs c cpp python java
```

Repeat with `BOUNTYFORGE_EDIT_EACH_RUN=true` to cover edited drafts, and with
different edit pauses (including zero) to distinguish preparation from a
true immediate Run. Record cold/first-run separately. The harness verifies
output, runtime pin and absence of server execution fallback. Failure to
meet the latency gate must not change correctness or isolation requirements;
the target does not establish measured latency.
