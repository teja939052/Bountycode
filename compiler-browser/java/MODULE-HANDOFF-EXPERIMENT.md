# Immutable WASM module handoff (optional)

Enable BOUNTYFORGE_JAVA_SHARE_MODULES=true alongside configuration B and the pinned Ristretto revision. This changes the browser worker/bridge only; BOUNTYFORGE_REUSE_RISTRETTO_RUNTIME=true may reuse a matching validated non-diagnostic WASM package. Keep the same other build flags. The default remains disabled.

The trusted compile-only worker sends compiled WebAssembly.Module objects to the iframe. New disposable execution workers receive those objects through structured clone. No WebAssembly.Instance, linear memory, filesystem, compiler state or student data is shared. If cloning fails or a module is missing, the existing content-addressed WASM cache/compile path remains available. The parent retains no more than 32 module entries; the cache is cleared with idle/pagehide teardown.

Run node compiler-browser/java/module-handoff.test.mjs for a portable helper test. Then run the normal smoke suite with BOUNTYFORGE_JAVA_SHARE_MODULES=true; it verifies the negotiated runtime mode and requires actual execution module hits. A successful cache-hit result must still execute in a fresh guest.

Compare cache-hit total and executionLoadingMs against the previous configuration B. Record actual module hit/miss counts, memory and isolation. Do not infer a speedup from helper tests. This does not accelerate interpreted javac; it targets fresh execution initialization. Reject the experiment if browser memory or compatibility regresses.

No production deployment, CSP changes, or native execution fallback.
