# BountyForge browser practice host

Status: implementation candidate, not production-certified. Do not enable the frontend flag until the four-language browser matrix passes on a deployed host.

## Runtime choices
- C/C++: browsercc 0.1.1 (Clang/LLD) + browser_wasi_shim 0.4.2. Unlike Runno's SharedArrayBuffer-based headless stdin, this candidate accepts batch stdin without imposing COOP/COEP on the authenticated SPA. C++ exceptions, threads and nonstandard headers may be unsupported.
- Python: Pyodide 0.27.7, real CPython, byte-oriented stdin and stdout.
- Java: Ristretto pinned f60197c3aa5c4ff0c0d3001729c0adcc7f0934d1; Java 21, Main.java. The stock playground uses empty stdin; the build patches the JVM input configuration, not student source. This Rust patch and upstream build need verification.

## Deploy
On a networked Linux builder with Node 24, npm, git, tar, and the upstream Ristretto Rust/WASI toolchain installed (follow its rust-toolchain and web build instructions):
```sh
BOUNTYFORGE_PARENTS=https://bountycode.pages.dev node compiler-browser/build-host.mjs /tmp/bountyforge-dist
```
Host that directory at the root of a **separate HTTPS site**, preferably a separate registrable domain, not the application origin. No application cookies, credentials, authenticated endpoints, or private data on the runtime site. Files can exceed Cloudflare Pages' individual asset limit; choose a static object host supporting large files. Serve correct JS/WASM MIME types. Set CSP frame-ancestors to exactly the approved app origins, restrict worker/script/connect to self (plus required blob/wasm permissions after verifying actual upstream requirements), disable form submissions, and prohibit other network destinations. Do not set X-Frame-Options DENY on runner frames. Keep public compiler assets immutable/versioned and review upstream notices and source redistribution obligations before launch. The build downloads upstream artifacts; this is not a completed supply-chain audit.

Frontend settings (off by default):
```
VITE_BROWSER_COMPILER_ENABLED=true
VITE_BROWSER_COMPILER_ORIGIN=https://your-separate-runner-origin
```
No automatic paid fallback for the four languages when enabled. Existing server Run remains the rollback path when flag is off. Official Submit, lesson grading, hidden tests and evidence stay server-side. The isolated frame validates parent origin, the app validates response origin/source/request id; local verdicts are untrusted. Each run uses a disposable worker/frame. Output and time are bounded; strict guest memory caps, full offline caching, warm runtime reuse, and function-signature adapters are not implemented yet.

## Required browser smoke tests
Use real Chromium/Firefox/Android with the actual deployed runner: C scanf/arrays/pointers; C++ vector/sort/iostream; Python input()/sys.stdin.read()/collections; Java Scanner/BufferedReader/HashMap/PriorityQueue. For each language test empty stdin EOF, Unicode, compile error, runtime error/nonzero exit, infinite loop, large output, multiple visible cases, and repeat runs. Check blocked third-party network, inability to access app tokens, cancellation and cold/warm performance. Verify official submissions are still server-graded; do not use local results for rewards. Run frontend npm ci, npm run check:ts, npm test and npm run build. Rollback by disabling the flag.

The browser path covers compiler Run and visible tests, playground, practice console, lesson exploration and Run, and complete-program practice workspaces. Function-only LeetCode templates and function-call grading retain the existing server path until real local language harnesses are implemented; graded Check/Submit remains server-side. SQL and other languages are outside this four-language migration.

## Automated deployed-host smoke
With Playwright and Chromium installed in the execution environment, run `node compiler-browser/smoke.mjs https://bountycode.pages.dev https://your-separate-runner-origin`. It exercises 16 real browser checks: stdin/library use, EOF, compile error, and loop termination in each language. It must be supplemented by the remaining manual security/device matrix. No deployed-host smoke run was completed in the initial authoring environment because networked runtime downloads were unavailable.
