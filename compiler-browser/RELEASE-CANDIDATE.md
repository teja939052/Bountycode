# Release candidate after d0fc3551

Keep the reported split-worker gzip parallel runtime as the baseline. The changes in 723f1ea9 and bff96350 are frontend-only; do not rebuild Clang, Java or Python to test them. A new frontend staging deployment is required for workspace verification.

## Why these changes
C/C++ function samples previously generated different programs per input; the exact-source cache could not help. A bounded stdin encoding makes C/C++ harness source invariant, like Java. Workspace identity changes now remount the draft session; cancellation invalidates pending results and old run cleanup cannot clear a newer controller. Progress is displayed per sample. Explicitly marked hidden results are filtered from the UI (server must still never send them). Unsupported signatures fail closed with browser practice enabled rather than quietly calling a remote practice runner. Legacy disabled-feature behavior is unchanged.

## Verification
Run on the local builder (Node with stripTypeScriptTypes, cc, c++ and frontend dependencies):
- node compiler-browser/verify-cc-functions.mjs (14 cases across C/C++; uses actual TypeScript harness)
- frontend full typecheck, build and Vitest suite
- node --test compiler-browser/cc-program-cache.test.mjs compiler-browser/sysroot-reader.test.mjs
- against same candidate inventory and app/runtime origins: cc-warm and cc-function on Chromium, Firefox, WebKit, BOUNTYFORGE_EXPECT_CC_SPLIT=true, BOUNTYFORGE_LANGUAGES=c,cpp, BOUNTYFORGE_REPETITIONS=1
- existing correctness (all four languages), Java parity (250/browser), stress (100/browser), security (5/browser), browser policy
- run check-browser-evidence.mjs with verified package directory, native oracle and clean report directory

Physical devices: Android Chrome and iPhone Safari, cold and warm, no dev flags, constrained network, changing source/stdin, compile failures, cancellation, infinite loop recovery, tab suspend/resume, switching languages and leaving workspace. Record OS/browser, RAM where known, inventory hash, real observed timings, failures and memory pressure. WebKit desktop is not mobile Safari evidence.

Full workspace: test challenge and workshop adapters, visible function samples, custom stdin, language switching during run, cancel then immediate run, user/question navigation, per-language drafts, hints without resets, server-only official submission, no hidden test payload in the frontend, no browser verdict accepted by server, mobile layout. Confirm production env enables browser practice and points to the separate verified HTTPS runtime. Audit other practice routes for fallback behavior.

The desktop evidence gate is necessary, not sufficient. Final production approval also requires independent security/licensing review, actual physical device results, workspace integration and latency acceptance. Cold 90–97s remains a launch risk; do not mislabel it as a <15s pass. Research next: native compileStreaming needs a genuine cacheable application/wasm response for V8 HTTP code cache; synthetic reassembled chunk responses are not proof of cache hits. Compare verified streaming vs baseline only in an independent experiment; avoid altering certified package until evidence supports it.
