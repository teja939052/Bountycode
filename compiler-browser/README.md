# BountyForge browser practice host

Status: implementation candidate, not production-certified. Do not enable the frontend flag until the four-language browser matrix passes on a deployed host.

## Runtime choices
- C/C++: browsercc 0.1.1 (Clang/LLD) + browser_wasi_shim 0.4.2. Unlike Runno's SharedArrayBuffer-based headless stdin, this candidate accepts batch stdin without imposing COOP/COEP on the authenticated SPA. C++ exceptions, threads and nonstandard headers may be unsupported.
- Python: Pyodide 0.27.7, real CPython, byte-oriented stdin and stdout.
- Java: Ristretto pinned to upstream commit 82242635974da370ba18b7feda579d282ed573e5; Java 21 only, Main.java. The build uses a persistent checkout/Cargo target cache, patches the JVM input configuration for batch stdin, and filters the runtime package to Java 21 instead of downloading unrelated language/JDK assets.

## Deploy
On a networked Linux builder with Node 24, npm, git, tar, and the upstream Ristretto Rust/WASI toolchain installed (follow its rust-toolchain and web build instructions):
```sh
BOUNTYFORGE_PARENTS=https://bountycode.pages.dev node compiler-browser/build-host.mjs /tmp/bountyforge-dist
```
To build and verify the independent C/C++/Python lane while the Java toolchain is unavailable, set `BOUNTYFORGE_SKIP_JAVA=true`. This lane packages only BrowserCC, WASI and Pyodide; it does not broaden the supported language set or enable Java fallback behavior.
Host that directory at the root of a **separate HTTPS site**, preferably a separate registrable domain, not the application origin. No application cookies, credentials, authenticated endpoints, or private data on the runtime site. The build automatically chunks every asset above 16 MiB, emits `runtime-chunks.json`, removes the original oversized files, and reconstructs them in the isolated worker with per-chunk and whole-file SHA-256 verification. Serve correct JS/WASM MIME types. Set CSP frame-ancestors to exactly the approved app origins, restrict worker/script/connect to self (plus required blob/wasm permissions after verifying actual upstream requirements), disable form submissions, and prohibit other network destinations. Do not set X-Frame-Options DENY on runner frames. Keep public compiler assets immutable/versioned and review upstream notices and source redistribution obligations before launch. The build downloads upstream artifacts; this is not a completed supply-chain audit.

Frontend settings (off by default):
```
VITE_BROWSER_COMPILER_ENABLED=true
VITE_BROWSER_COMPILER_ORIGIN=https://your-separate-runner-origin
```
No automatic paid fallback for the four languages when enabled. Existing server Run remains the rollback path when flag is off. Official Submit, lesson grading, hidden tests and evidence stay server-side. The isolated frame validates parent origin, the app validates response origin/source/request id; local verdicts are untrusted. Each run uses a disposable worker/frame. Output and time are bounded; strict guest memory caps, full offline caching, warm runtime reuse, and function-signature adapters are not implemented yet.

## Required browser smoke tests
Use real Chromium/Firefox/Android with the actual deployed runner: C scanf/arrays/pointers; C++ vector/sort/iostream; Python input()/sys.stdin.read()/collections; Java Scanner/BufferedReader/HashMap/PriorityQueue. For each language test empty stdin EOF, Unicode, compile error, runtime error/nonzero exit, infinite loop, large output, multiple visible cases, and repeat runs. Check blocked third-party network, inability to access app tokens, cancellation and cold/warm performance. Verify official submissions are still server-graded; do not use local results for rewards. Run frontend npm ci, npm run check:ts, npm test and npm run build. Rollback by disabling the flag.

The browser path covers compiler Run and visible tests, playground, practice console, lesson exploration and Run, and complete-program practice workspaces. Function-only LeetCode templates and function-call grading retain the existing server path until real local language harnesses are implemented; graded Check/Submit remains server-side. SQL and other languages are outside this four-language migration.

Runtime preparation is optimized independently from student execution: oversized assets are reconstructed with at most two concurrent chunk downloads, each chunk and the complete asset are verified, and verified reconstructed assets are best-effort persisted in origin-scoped Cache Storage for later disposable workers. Cache operations have a one-second budget and never block execution; a stalled or unavailable cache falls back to the verified CDN chunks. Mutable compiler state is never reused between student runs.

For C++-heavy practice, the packaging helpers support an opt-in, toolchain-bound
precompiled-header cache with `BOUNTYFORGE_BROWSERCC_PCH=true`. It only applies
when a source file begins with a bounded, unconditional list of angle-bracket
headers; sources with macros, conditional includes, duplicate headers, or
unsupported preambles fall back to the normal compiler path. The cache is
worker-local, LRU-bounded to four entries/64 MiB, timestamp-independent, and
never crosses a compiler worker or student execution boundary. If a PCH-backed
compile fails or the PCH is invalid, the cached entry is discarded and compilation
is retried in a fresh compiler filesystem without the PCH. The first
distinct header set pays the PCH build cost; later edited-source compilations
can reuse it. C, Python, Java, assessment grading, and the default disabled
runtime are unchanged. Enable this only after running the cross-browser C/C++
warm and function-contract suites against the resulting inventory.

The pinned BrowserCC 0.1.1 build also caches immutable `WebAssembly.Module`
objects for Clang and LLD and the validated `sysroot.tar` bytes inside each
worker. Each compile still creates fresh Emscripten Clang/LLD instances and
fresh virtual filesystems. The build patch emits `runtimePreparationMs`,
`driverMs`, `clangSysrootMs`, `clangCompileMs`, `lldSysrootMs`, `lldLinkMs`,
and `outputWasmCompileMs` so the optimization can be measured rather than
inferred from a wrapper-level timer.

## Contract audit

The canonical question bank can be audited without editing or promoting content:

```sh
node compiler-browser/contract-audit.mjs backend/app/data/verified_question_bank.json compiler-browser/verification/question-contract-audit.json
python compiler-browser/validate-contracts.py
```

The extractor uses only explicit function names, reference code and existing test-case shapes. The validator runs Python reference solutions where the candidate shape is unambiguous and records failures plus negative comparator checks. Both reports remain UNVERIFIED sidecar evidence; human review and the normal trust pipeline are still required before a contract can serve students.

The audit report is a versioned sidecar registry (`bountycode-contract-registry/v1`). It classifies every bank entry as `function_contract`, `standard_io_candidate`, or `noncoding_grader`, records the four-language availability evidence present in the source, and keeps contract completeness separate from trust status. Validation runs reference code in short-lived isolated Python subprocesses with a two-second timeout, a 64 KiB output cap, a minimal environment, strict typed comparisons, and no promotion path. This is reference evidence only; it is not four-language browser certification and it does not execute deliberately wrong student programs.

## Automated deployed-host smoke
With Playwright and Chromium installed in the execution environment, run `node compiler-browser/smoke.mjs https://bountycode.pages.dev https://your-separate-runner-origin`. It exercises 16 real browser checks: stdin/library use, EOF, compile error, and loop termination in each language. It must be supplemented by the remaining manual security/device matrix. No deployed-host smoke run was completed in the initial authoring environment because networked runtime downloads were unavailable.

## Sysroot compression comparison

Run `node compiler-browser/sysroot-compression-report.mjs VERIFIED_SYSROOT_GZIP RAW_SHA256 [NEW_BROTLI_OUTPUT]` to compare gzip and Brotli compression on the exact verified sysroot. The tool validates the uncompressed SHA-256, confirms byte-identical roundtrips, reports sizes and local timings, and optionally writes an exclusive experimental Brotli file. It does not update runtime manifests or enable Brotli. Node timings are not browser or mobile performance evidence; browser support and a tested gzip fallback are required before changing delivery.

## Public compiler performance workloads

`public-run.mjs` measures the actual editor-to-output path against the specified staging app and runtime. Set `BOUNTYFORGE_PUBLIC_RUNS` to a meaningful sample count (for example, 20 or more). By default it repeats the same source with changing input. Set `BOUNTYFORGE_EDIT_SOURCE=true` to add a semantics-preserving source edit before each subsequent run, forcing a different source cache key. Set `BOUNTYFORGE_EDIT_PAUSE_MS` to measure either immediate Run after an edit (0) or a pause that allows background draft compilation. Set `BOUNTYFORGE_IMMEDIATE_RUN=true` to include cold preparation in the first run. Compare these separately; a warm cached result is not evidence of cold or changed-source latency. Verify the exact frontend and runtime revisions and review the recorded runtime profiles before interpreting results.

## Function contracts and runtime hosting
Function samples are supported when content provides explicit per-language public metadata, e.g. `browser_function.cpp = {name:"sum",parameters:["int[]"],returns:"int",receiver:"free"}`, with input `[[1,2]]` and expected `3`. Java uses a Solution class (receiver solution/static); C arrays expand to pointer,length and C returns scalar int/bool. C++ uses std::vector<int>; Python calls a free function with a JSON argument list. Supported values are int32, bool and int32 arrays; arbitrary signatures, strings, linked-list/tree objects and C array returns need further adapters. The branch does not invent or backfill curriculum metadata. Universal workspace configuration uses browserFunction, not problem prose. Native reference tests of generated sum wrappers passed in four languages; browser testing remains required.

Build output now includes a SHA-256 inventory, a static-only server and CSP policy. Start the staging host with `node /tmp/bountyforge-dist/serve-host.mjs` behind HTTPS or set TLS_KEY/TLS_CERT for local HTTPS. This portable host is for staging or managed container hosting, not a new code execution service. For managed static deployment reproduce its headers and MIME types, especially frame-ancestors and worker/script/connect policy. C/C++ guest linear memory is requested to be capped at 64 MiB by the linker; this must be verified with the actual browser toolchain and does not cap compiler process memory. Java/Python hard heap limits are still unverified. BrowserCC's clang++ driver is patched to select C mode for .c, with fail-closed build anchors. Do not bypass failed checks.

## Repeatable acceptance commands (manual, no GitHub Actions required)
```sh
node compiler-browser/verify-native.mjs
# On a networked builder, build into a new directory:
BOUNTYFORGE_PARENTS=https://bountycode.pages.dev node compiler-browser/build-host.mjs /tmp/bountyforge-release
node compiler-browser/verify-package.mjs /tmp/bountyforge-release
# After HTTPS staging deployment:
node compiler-browser/smoke.mjs https://bountycode.pages.dev https://your-runner-origin
```
Native verification requires tsc, gcc, g++, javac and python3. The package verifier checks generated bytes, not upstream authenticity. Only enable frontend environment flags after actual browser tests, deployment security review and curriculum integration checks. No CI workflow or deployment was triggered by these commits.
