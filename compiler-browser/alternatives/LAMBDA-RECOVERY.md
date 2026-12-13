# Lambda recovery: isolate optional javac optimization from TeaVM code generation

Reported f95e33fe: 230/250 reference tests, 7/18 lambda diagnostics; 11 explicit-lambda cases fail at compile with TypeError h.SG is not a function in CcL. Method references, anonymous classes and direct Stream/Optional APIs pass. The minified function name alone cannot identify the Java operation.

1. Preserve the successful existing candidate. Inspect the exact bundle and existing report without recompiling:
   node compiler-browser/alternatives/inspect-teavm-exception.mjs EXISTING_CANDIDATE EXISTING_LAMBDA_REPORT.json
   The script checks the inventory and bundle hash, extracts failing stack locations, and reports actual dispatch-slot references. Do not patch minified code by guessing.
2. Try BOUNTYFORGE_TEAVM_JS_PROFILE=no-dedupe with run-static-js-candidate.sh and a NEW results directory. This adds only Options.instance(context).put("deduplicateLambdas","false") to the pinned upstream compiler adapter before javac is constructed. OpenJDK 21 LambdaToMethod reads that setting; the ordinary method-reference path does not need the same body-deduplication pass. Native OpenJDK 21.0.12.1 verification produced identical stdout (42:42:42, 56, 12) with -g:none and -XDdeduplicateLambdas=false; javap showed 6 vs 7 generated lambda methods. This establishes option behavior, not the TeaVM root cause.
3. If no-dedupe still fails, use BOUNTYFORGE_TEAVM_JS_PROFILE=diagnostic in a new results directory. The TeaVM JS profile turns off higher optimizations and obfuscation, enables source maps and strict Java runtime checks. The exact 0.13.0 Gradle API declares NONE/BALANCED/AGGRESSIVE; the original dev-2 artifact must still be verified locally. This is a distinct compiler backend experiment, not a CSP change. Capture readable stack and do not automatically retry indefinitely. diagnostic-no-dedupe is available only if independently justified.
4. The runner now requires both 18-case lambda matrices before 250-case parity. Each build inventory/report records the profile. No promotion based on native-only parity, no fallback to external APIs, no rewriting student source, no main merge or production deployment. A passing frontend must still be connected to Ristretto browser execution and tested across all four languages.

The source patch and build profile are unverified in actual TeaVM until a local build runs. Do not conflate this with a completed fix.

Optional no-rebuild live receiver diagnostic (Chromium/CDP):

    node compiler-browser/alternatives/debug-teavm-lambda.mjs EXISTING_CANDIDATE /tmp/lambda-receiver.json

This imports the verified compiler into a synthetic localhost page with strict CSP, pauses at thrown TypeErrors, and records generated stack frames, bounded local variable descriptors, receiver constructor/TeaVM metadata and virtual dispatch slot presence. It uses one fixed fixture and does not execute student bytecode. The debug evaluation inspects state, not a patch. Main-frame diagnosis is not worker qualification; if the error does not reproduce here, retain the existing worker failure report and use the named diagnostic build instead. No external network or production changes.
