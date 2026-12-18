# Alternate Java frontend: bounded evaluation (not production)

## Why
Ristretto's browser build interprets javac inside a WASI JVM. Replace the compilation stage with an ahead-of-time compiled OpenJDK compiler, not the working C/C++/Python engines. Reuse BountyForge's existing class-bytes execution protocol only after parity and isolation are established. No source upload or paid compilation service.

## Source and license
- TeaVM javac: https://github.com/konsoletyper/teavm-javac/tree/87a3a42e47e593bf8f2e8dd5aea341df157a04df (Java 21 revision immediately before upstream's Java 25 upgrade).
- Apache-2.0 project, incorporates OpenJDK GPLv2 with Classpath Exception. Preserve required notices and source obligations before distributing binaries; the probe does not vendor upstream binaries.
- Current upstream Java 25 output is not interchangeable with the Java 21 runtime. Reject preview and non-65 classfile versions.
- SDK uses TeaVM's definitions; this is NOT guaranteed complete OpenJDK API parity. Validate imports, generics, collections, Scanner, exceptions, recursion, lambdas, IO and actual question-bank coverage.
- BrowserCode (https://github.com/leaningtech/browsercode) uses CheerpJ; its Apache UI license does not cover CheerpJ runtime. Commercial licensing and network/sandbox restrictions need separate approval. Do not copy proprietary artifacts.
- GraalVM Web Image javac (https://github.com/graalvm/graalvm-demos/tree/master/web-image/javac) is an alternate AOT route if TeaVM SDK parity fails. Investigate toolchain and runtime license before distributing.
- Doppio is MIT but Java 8; 199xVM GPL-2.0 and partial Java compatibility; java-web AGPL-3.0 and Java 25. Not first choices.

## Local proof
Build upstream in a separate directory using Java 21:
```sh
git clone https://github.com/konsoletyper/teavm-javac.git
cd teavm-javac
git checkout --detach 87a3a42e47e593bf8f2e8dd5aea341df157a04df
./gradlew :compiler:createDist
```
Extract compiler/build/distributions/dist.zip (or dist-*.zip) to a local directory. Do not use unversioned live playground assets. Record upstream revision and SHA-256 inventory of every runtime asset. Use no remote runtime URLs. Run from BountyCode:
```sh
export BOUNTYFORGE_TEAVM_DIST=/absolute/path/to/extracted-dist
export BOUNTYFORGE_JAVA21=/absolute/path/to/java21/bin/java
BOUNTYFORGE_BROWSER=chromium BOUNTYFORGE_REPETITIONS=3 node compiler-browser/alternatives/teavm-probe.mjs
```
Repeat on Firefox and WebKit. The probe compiles in disposable browser workers, checks actual class bytes and Java 21 version, then runs only fixed certification fixtures on native Java 21 to independently verify expected outputs. Invalid source must produce actual diagnostic. Native execution here is test-only, not a web execution service.

## Gates before integration
1. Confirm compile-only latency and reliability, compare against Ristretto interpreted javac with same source/device/network. No performance claims until measured.
2. Feed validated class bytes to the existing disposable Ristretto execution worker using classBytes; don't use TeaVM-generated executable output or allow Java-to-JS interop.
3. Keep source compilation and untrusted bytecode execution isolated. Verify strict CSP, no network during execution, cancellation, output cap, filesystem isolation, 100-run stress, mobile.
4. Confirm all artifact sizes obey Pages limits (split with verified hashes if needed). Include license notices and source distribution plan.
5. Keep current staging runtime as fallback baseline; no production rollout or automatic retry.

## Follow-up after first probe
The pinned compiler's setSdk reads gzip records (big-endian short UTF-8 path
length, path, int class length, class bytes); FileManagerImpl exposes one
platform module, java.base. Generate a complete real Java 21 java.base SDK
from the verified Corretto JMOD, rather than patching Scanner signatures.
This is a candidate, not a claim of API parity. Other modules are not supported
by this file manager. Full module metadata and internal classes may expose
additional compiler incompatibilities.

```sh
python3 compiler-browser/alternatives/build-java21-sdk.py "$JAVA_HOME" /tmp/bountyforge-java21-sdk.bin
export BOUNTYFORGE_TEAVM_SDK=/tmp/bountyforge-java21-sdk.bin
export BOUNTYFORGE_JAVA21="$JAVA_HOME/bin/java"
# Run Node/Playwright and native Java in the same OS filesystem namespace.
node compiler-browser/alternatives/teavm-probe.mjs
```

Use BOUNTYFORGE_TEAVM_COMPILE_ONLY=true only to isolate compilation when
native Java cannot launch. Reports explicitly mark nativeVerified=false.
Do not treat this as end-to-end certification.

CSP is a separate mandatory gate. Capture the generated runtime stack and
securitypolicyviolation diagnostics. Upstream TeaVM GC runtime constructs
JavaScript wrappers, including createFunctionN imports. Investigate static
build-time wrappers for the *pinned* generated loader, or GraalVM Web Image
javac if arbitrary JS generation cannot be removed. Do not add unsafe-eval
to BountyForge, do not disable browser CSP, and do not use user code to
generate or collect JavaScript wrappers. The SDK experiment does not fix CSP.

## Static JavaScript AOT backend as a separate CSP experiment

TeaVM also emits static JavaScript, which is not the same as evaluating
student Java as JavaScript. Use this backend only for the trusted javac
implementation. In the pinned TeaVM checkout configure the JS Gradle DSL
with moduleType ES2015 and targetFileName compiler.js, retaining CompilerLib
as mainClass. Run :compiler:generateJavaScript and copy the generated module
and any required static files to BOUNTYFORGE_TEAVM_DIST. Verify actual export
createCompiler. No eval or CSP relaxation is allowed.

```sh
BOUNTYFORGE_TEAVM_BACKEND=js node compiler-browser/alternatives/teavm-probe.mjs
```
Use the real SDK override above. Run the native preflight with Linux Node,
Playwright and Corretto on the same WSL filesystem. The probe now separates
backend/SDK/compile-only reports and checks native source launch before
browser certification. If the pinned JS backend cannot build or passes only
with relaxed CSP, stop this experiment and evaluate GraalVM instead.

### Repeatable static-JS build

Use the pinned clean upstream checkout, native Java 21, a verified real SDK, and a new output directory. The helper invokes the documented TeaVM JS Gradle properties, inventories generated files, and checks the exact SDK digest. It does not alter CSP or integrate the alternate frontend.

    BOUNTYFORGE_TEAVM_SDK_SHA256=<verified-digest> node compiler-browser/alternatives/build-teavm-js-probe.mjs /path/to/teavm /path/to/verified-sdk.bin /tmp/teavm-js-probe
    BOUNTYFORGE_TEAVM_DIST=/tmp/teavm-js-probe BOUNTYFORGE_TEAVM_BACKEND=js BOUNTYFORGE_REPETITIONS=1 node compiler-browser/alternatives/teavm-probe.mjs

This helper has not built the pinned Gradle backend in the current environment (no upstream checkout/dependency access). Stop if Gradle or strict CSP fails; do not relax policy. The Ristretto compiler remains the baseline, and any candidate must emit verified Java 21 class bytes and pass the existing native and browser gates before integration.

### Static JavaScript warm compiler and differential test

The probe can now retain a compile-only worker for up to 20 successful requests. The pinned upstream Compiler.clearSourceFiles, clearInputClassFiles and clearOutputFiles APIs are called before/after each compile; invalid source or infrastructure failure discards the session. The SDK is loaded once per session. Use BOUNTYFORGE_TEAVM_REUSE=true for the candidate and false for fresh-worker measurements. Compare elapsedMs (worker compilation including preparation), phases and wallMs (includes native verification), not wallMs as browser-only latency.

Static JS requires the generated probe-inventory.json with pinned revision and exact SDK hash. Optional BOUNTYFORGE_NATIVE_ORACLE points to the existing 250-case Java 21 oracle; BOUNTYFORGE_PARITY_OFFSET and BOUNTYFORGE_PARITY_COUNT select a shard. Reports include fixture and artifact hashes, exact native stdout verification, and an independent Node watchdog. Start with the four-case smoke before running parity. No actual static JS output or browser speedup is established by this implementation.
