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

## Confirmed CompoundScope dispatch failure; no-dedupe rejected

The subsequent local experiment ruled out disabling javac lambda deduplication. The receiver was identified as com.sun.tools.javac.code.Scope$CompoundScope, missing generated JS slot SG. The corresponding Java method has not been supplied. Do not add a prototype alias or return a placeholder scope. The upstream Scope/Types classes rely on overloaded methods, virtual overrides, scope listeners, inherited member iteration and change marks; a guessed alias can corrupt overload resolution or silently accept invalid Java.

Use the existing candidate + inspect-teavm-exception.mjs first. If it does not resolve the slot, build the new readable profile (baseline optimization, no deduplication change, original strictness; only readable names and debug/source maps). Run just the 18-case lambda diagnostic on the result, not the entire 250-case suite yet. If readable reproduces, provide the complete named call stack and the Java method called on CompoundScope. If readable passes, the failure is sensitive to generated naming/debug configuration; verify original 250 cases and strict CSP before considering it as a candidate. If readable fails, the existing diagnostic profile provides a separate lower-optimization/strict experiment. This is not a confirmed source-level fix. No deployment.

    BOUNTYFORGE_TEAVM_JS_PROFILE=readable node compiler-browser/alternatives/build-teavm-js-probe.mjs PINNED_CHECKOUT VERIFIED_SDK NEW_OUTPUT_DIR

    BOUNTYFORGE_TEAVM_DIST=NEW_OUTPUT_DIR BOUNTYFORGE_TEAVM_BACKEND=js BOUNTYFORGE_TEAVM_LAMBDA_DIAGNOSTIC=true BOUNTYFORGE_TEAVM_REUSE=false BOUNTYFORGE_REPORT=/tmp/readable-lambda.json node compiler-browser/alternatives/teavm-probe.mjs

Preserve the original candidate and report; the SDK digest and Gradle memory prerequisites remain unchanged. Unset BOUNTYFORGE_NATIVE_ORACLE and BOUNTYFORGE_TEAVM_SDK before the focused run. Report the complete failing named stack and/or attach compiler.js plus probe-inventory.json and lambda report for offline inspection.

## ScopeListener weak-reference dispatch repair

Readable baseline build reported 7/18 in fresh and reused modes. Exact failure: Scope$ScopeListenerList_symbolAdded -> Scope$ScopeImpl_enter -> LambdaToMethod_visitClassDef; $sl.$symbolAdded is not a function. ScopeListenerList.walkReferences retrieves ScopeListener via WeakReference.get(), invokes symbolAdded/symbolRemoved, and retains live weak references. Registered listeners include CompoundScope and an anonymous import-scope listener. Preserve both callbacks and all actual registered concrete receiver types.

The new scope-listener-retention profile adds a build-time TeaVM dependency listener to the pinned existing Patches plugin: actual ScopeListenerList.add receiver types are propagated from its listener argument; both resolved concrete callback implementations are linked and marked used; notification argument types flow from walkReferences; the weak-reference get result receives the registered listener types as a conservative additional dependency edge. TeaVMHost.addVirtualMethods explicitly retains the two exact callback descriptors in the generated virtual table. This is a targeted reachability/dispatch hypothesis based on the OpenJDK and TeaVM source; not a proven root cause inside TeaVM dev-2. No change to javac source, weak-reference semantics, scope marks, or student code. Readable baseline settings are otherwise retained, and deduplication is enabled as before.

    BOUNTYFORGE_TEAVM_JS_PROFILE=scope-listener-retention BOUNTYFORGE_TEAVM_BUILD_HEAP_MIB=2048 bash compiler-browser/alternatives/run-static-js-candidate.sh PINNED_CHECKOUT VERIFIED_SDK NATIVE_ORACLE NEW_RESULTS_DIR

The existing SDK checksum environment variable remains mandatory. Look for BountyForge retain scope listener lines for CompoundScope.symbolAdded and symbolRemoved; no successful callbacks means the repair has not been established. Run the 18-case fresh/reuse gate before full parity (automated in the runner). If the build cannot compile against the pinned TeaVM dependency API or the original defect remains, preserve the exact log, readable stack, and candidate artifact. Do not skip notifications, add generated JS prototype aliases or use a source rewrite. The official 0.13.0 source exposes the dependency/virtual method APIs; pinned dev-2 compatibility and browser behavior require actual build verification.

## Replacement for the failed scope-listener plugin (supersedes the preceding experiment)

The first targeted plugin failed to compile on 0.13.0-dev-2 because DependencyType.getValueType and MethodReader.getModifiers are unavailable. The new repair removes the entire type-inspection, class-hierarchy resolution and explicit virtual method retention plugin, rather than substituting more version-sensitive APIs.

Upstream TeaVM commit https://github.com/konsoletyper/teavm/commit/ada75600db93719f4c29c1fd5db54d04bebefe43 explicitly fixes the old JavaScript WeakReference dependency analyzer: constructor variable 1 is the referent and variable 2 is the ReferenceQueue, not the reverse. The same commit adds a test calling interface methods on two concrete implementations retrieved from WeakReference objects. This directly matches the observed javac ScopeListener retrieval and missing virtual method. The exact installed dev-2 JAR is not available in the authoring environment; its old API family and the pre-fix source are consistent with the reported errors. The patch is a minimal supplemental edge, not the complete upstream queue fix or a replacement for TeaVM's runtime WeakReference implementation.

The replacement plugin uses only the APIs present in the earlier upstream WeakReferenceDependencyListener itself (pre-2025-08 dependency API revision 212cc2e0f1b2df2e65d72b7627522ecb7db63af7). It connects the real referent constructor argument to WeakReference.value and that field to get()'s result. It never references DependencyType.getValueType, MethodReader.getModifiers, or explicit virtual methods. The original compiler Scope and lambda source remain unchanged. Both weak-reference-dependency and the old scope-listener-retention profile name select this replacement; use the new name in new reports. Build logs must contain both BountyForge WeakReference dependency connection markers. The previous retention patch is not applied.

    BOUNTYFORGE_TEAVM_JS_PROFILE=weak-reference-dependency BOUNTYFORGE_TEAVM_BUILD_HEAP_MIB=2048 bash compiler-browser/alternatives/run-static-js-candidate.sh PINNED_CHECKOUT VERIFIED_SDK NATIVE_ORACLE NEW_RESULTS_DIR

Use the existing verified SDK SHA256 environment value. The workflow fails before full parity unless smoke and both lambda matrices pass. Check exact 250/250 parity and actual compile timing; then independently certify Ristretto execution. Do not claim this is built or production-approved based on the source patch alone. If the dependency markers are absent or the original bug remains, inspect the installed core JAR with javap and capture the complete readable stack before attempting another repair. Preserve the last working candidate and do not deploy incomplete Java.

## Stable backend alternative (no custom dependency plugin)

TeaVM 0.13.0, released 2025-11-03, includes upstream WeakReference fix ada75600db93719f4c29c1fd5db54d04bebefe43 (verified GitHub compare: 43 commits ahead, 0 behind). The new stable-0.13.0 profile replaces only the pinned TeaVM version in gradle/libs.versions.toml for the existing compile-only projection. It does not apply the supplemental dependency plugin or change OpenJDK's pinned Java 21 revision, compiler input, SDK, or accepted class-file major version. The later upstream javac project's Java 25 upgrade is not used. The original upstream project used a later Gradle wrapper when switching versions, so compatibility of stable 0.13.0 with this Java 21 project and Gradle 8.14 is unverified. The version catalog is restored on normal exit with the other patched files. The inventory records the selected TeaVM version and patch hashes.

If the existing weak-reference-dependency profile is not successful, try exactly one stable backend build in a new results directory:

    BOUNTYFORGE_TEAVM_JS_PROFILE=stable-0.13.0 BOUNTYFORGE_TEAVM_BUILD_HEAP_MIB=2048 bash compiler-browser/alternatives/run-static-js-candidate.sh PINNED_CHECKOUT VERIFIED_SDK NATIVE_ORACLE NEW_RESULTS_DIR

No automatic fallback, production rollout, or Java source rewrites. Require both lambda matrices, all 250 parity cases, strict CSP and measured timing; then Ristretto execution certification. If both candidates fail, retain evidence and do not initiate another speculative series of custom plugins. The build environment must supply actual execution evidence; the source patch alone cannot qualify production.
