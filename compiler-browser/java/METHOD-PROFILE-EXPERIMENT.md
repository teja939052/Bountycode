# Ristretto method-entry diagnostic build

Use the same isolated configuration B build as before, with BOUNTYFORGE_JAVA_PROFILE_METHODS=true and BOUNTYFORGE_REUSE_JDK_IMAGE=true. Pin Ristretto to bbdaa31e1c0761cb10c019d67e80d3484429f4e0. This changes embedded Rust and requires a runtime rebuild. Do not enable BOUNTYFORGE_REUSE_RISTRETTO_RUNTIME for this build. Keep the noninstrumented baseline package.

The runner uses Ristretto's execution-profile checkpoint API across javac. Each completed compile emits a diagnostic-only record containing top 24 method instances by interpreter + intrinsic entry count, aggregate counts, and before/after GC collection/live-byte/freed-byte counters. Retained recorder records are limited to 8192, and reaching that cap marks the record possibly truncated. The cap is a count bound, not a heap size guarantee. Names in the emitted top list are truncated. No time attribution or instruction counts are implied. A timeout before the snapshot cannot produce a completed profile.

Use smoke.mjs with BOUNTYFORGE_LANGUAGES=java, BOUNTYFORGE_JAVA_SPLIT_WORKERS=true, BOUNTYFORGE_MODE=repeat, BOUNTYFORGE_REPETITIONS=5 and BOUNTYFORGE_REPORT=/tmp/java-method-profile.json. Use identical distinct-source fixtures for uninstrumented timing runs. Inspect evidence[].compilerProfile. Cache hits should have no method profile. Never compare diagnostic build timings as production qualification.

Start without file-manager reuse to establish method activity. Repeat with BOUNTYFORGE_JAVA_REUSE_FILE_MANAGER=true only after the baseline diagnostic build is verified. Compare method-entry and GC deltas, then benchmark the normal builds without instrumentation.

No production deployment or CSP changes. The profiling patch is experimental until actual Rust/WASM compilation and browser runs succeed.
