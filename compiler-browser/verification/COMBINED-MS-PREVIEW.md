# Combined runtime and module reuse (2026-12-23)

This is a local opt-in preview, not the default or an authorized deployment.
Combined version: `1ed587377da465cc0230b8ccbe5c0d91f1758f8d7d01cb7b1de925860b6c30f3`.

## Mechanism

- Compile and hash the immutable Python Wasm concurrently with pristine image
  decoding. Both its bounded byte length and SHA-256 must match before
  instantiation. A corrupted runtime fails closed.
- Stream-decode the snapshot while verifying its compressed and uncompressed
  hashes. Never pass an unverified image to Pyodide.
- Share only the verified Wasm module captured before any student program ran,
  through the trusted frame. Every execution still gets a fresh interpreter,
  memory, filesystem and input. No persistent user-writable module cache.
- Combine the previous native exact-source artifacts and Java class artifact
  preview with this Python path. Arbitrary native/Java edits use the compiler.
- Do not change assessments, default routing, CSP, or deployed infrastructure.

## Reproduce

Starting from verified a48c881d parent and the earlier checkpoint artifacts,
run `repack-python-bootstrap-preview.mjs` to create the 5acd30cc Python base,
then `repack-python-early-wasm-preview.mjs` on that base. Generate the
d0bc5db4 starter package with the previous starter instructions. Use
`repack-combined-ms-preview.mjs STARTER PYTHON OUTPUT` and `verify-package.mjs`.
Set `BOUNTYFORGE_REQUIRE_PYTHON_MODULE_HIT=true` in the local benchmark;
the first run must report zero and every subsequent run must report one.

For the Python gate: `BOUNTYFORGE_WARM_RUNS=10 BOUNTYFORGE_EDIT_MS=0 BOUNTYFORGE_FIRST_LEAD_MS=0 BOUNTYFORGE_EDIT_EACH_RUN=true BOUNTYFORGE_SEMANTIC_EDITS=true BOUNTYFORGE_REQUIRE_PYTHON_MODULE_HIT=true BOUNTYFORGE_WARM_P95_MS=1000 node compiler-browser/benchmark-local-runtime.mjs PACKAGE python`.
The state counter must be one on every execution; changing input and program
must change output. Repeat with `BOUNTYFORGE_TAMPER_PYTHON_WASM=true` separately;
the altered binary must be rejected before student execution.

## Decisions

- Ten consecutive semantically edited Python runs passed the 1,000 ms gate;
  local measured p95 478.8 ms. First cold Python still 1,615.5 ms. Prior
  pristine-image-only ten-run reference first 1,063.1 ms, p95 928.5 ms.
  Thus improved repeated edits, not improved first startup.
- Exact C/C++ starter was already subsecond; arbitrary fresh source not
  subsecond. The precomputed driver / asynchronous linker plan experiment
  removed the native driver round trip but regressed first-run measurements.
  Keep its reproducible scripts, not a runtime pin.
- Raw Python snapshot was 20.97 MB versus 5.32 MB compressed, and did not improve
  the cold sample. Do not pin it.
- Java cold JVM startup still seconds. TeaVM is an AOT Java bytecode compiler,
  not a direct replacement for Java source compilation or JVM parity. The
  alternative @yowasp/clang npm package reported 104.4 MB unpacked; its size
  makes it unsuitable for an unmeasured instant-start substitution.
- Browser results are local Chromium, fresh context per language, no outgoing
  requests or cacheable CDN responses. No mobile/cross-browser production
  qualification is implied. Do not change the production runtime.

Raw observations are retained in the JSON evidence file.
