# Browser release evidence, 2026-12-17

## 2026-12-18 release branch 7f3d8118 — production blocked

Runtime `https://fd4c0920.bountyforge-runtime.pages.dev`, inventory
`ba878d33a6fb3f04f6a94e8c2cb3d35a7fb1c432ab8cded98d582a66bd9743fd`.
All 106 local inventory hashes and sizes passed and the remote inventory
digest matched. Repack the verified v4c package into a new directory with
`BOUNTYFORGE_JAVA_PREPARE_EMPTY`, `BOUNTYFORGE_BROWSERCC_LLD_LIB_ONLY`
and `BOUNTYFORGE_BROWSERCC_PCH` set to true. No binary rebuild required.
The empty-engine adapter requires the exact hashed Java loader and runner.
It does not support arbitrary new upstream output. The student worker is
always discarded after one use. To roll back, restore both the previous
frontend and its pinned runtime on the authorized alias, then verify the
entry and run public-run.mjs. This rollback remains untested.

| Status | Evidence from local dec18-*.json reports against that inventory |
| --- | --- |
| VERIFIED | Chromium awake 22/22, Edge 22/22, Firefox 22/22, warm 20/20, functions 14/14, Java resource limits 5/5 |
| FAILED | Initial Chromium run interrupted during standby. WebKit 19/22 with two Java execution timeouts and one expected cache hit lost after timeout. |
| PARTIALLY VERIFIED | WebKit isolation and compile-once sequence passed 4/4 alone. Under contention still unresolved. |
| BLOCKED | Preview auth/me returned 503 Backend origin is not configured. Official grading, reward persistence and real Android/iPhone journeys remain unverified. |
| NOT TESTED | Capacity under simultaneous assessments, production rollback and deployment |

Runtime warm suite, single observations in ms for C / C++ respectively:
cold session 6497 / 9115, changed stdin 78 / 95, edited source 520 / 1338,
after infinite loop 96 / 119. Distinct from navigation-to-ready and Run clicks.
Public harness on manual preview 6b9b64a1, actual authorized alias, three
back-to-back repeats per language, p50 / sample maximum in ms:
C 178 / 182, C++ 307 / 334, Python 5564 / 5571, Java 9652 / 9659.
With an explicit 10 s pause on automatic build 290956d7, one Python repeat
took 261 ms and one Java repeat took 8711 ms. These are not controlled
comparisons. Timings exclude the pause. The landing page made zero requests
to the pinned runtime through load. Injecting a stalled Clang request with
check-public-recovery.mjs reported failure after 30578 ms, then an explicit
Run returned 42 from retained input 41. The prior 245 s timeout cause remains
unproven. Physical device behavior cannot be inferred from these measurements.

## Historical baseline

Production remains blocked. The current integration frontend is commit 7f3d8118
on the authorized release-bountyforge-integrat.bountycode.pages.dev alias.
Its deployed immutable preview is 290956d7 and it uses
fd4c0920.bountyforge-runtime.pages.dev. Keep that pair together for rollback.
Restore the
previous preview branch deployment and rerun staging-handshake.mjs and
public-run.mjs before accepting rollback. Rollback has not been exercised.

| Gate | Evidence |
| --- | --- |
| VERIFIED package | 106 inventory entries matched length and SHA-256, all <=25 MiB. Inventory SHA-256 9faf107059c2b4cfcd2bf1d6cd983aca28f193065a85e4513d33435a76339c7c |
| VERIFIED baseline Chromium smoke | bountyforge-v2-final-chromium.json (local), 22/22 including EOF, diagnostics, loops, Java filesystem/static isolation, cache and function contracts. TLS verification enabled. |
| PARTIALLY VERIFIED performance | First standard-input samples in ms C 32751, C++ 31499, Python 17743, Java 53681. One sample each. Fresh frames shared browser caches. No percentile claim. |
| FAILED stretch targets | C streaming start to Clang ready 26807 ms overlapped sysroot loading. C++ hit sysroot cache but PCH construction took 21457 ms. Java function cache hit took 8064 ms including JVM execution. |
| NOT TESTED for new frontend | Firefox, WebKit, Edge, eviction/offline recovery, stress, strict CSP suite, authenticated assessment journey, rollback and judge capacity |
| BLOCKED | Physical Android and iPhone evidence requires connected devices |

Native packaged bytes for Clang chunks 15,155,674 and LLD 8,773,297 plus
5,829,680 for gzip sysroot total 29,758,651. A full download of these files
by 10,000 empty caches implies 297.59 GB before HTTP overhead and other
assets. The ideal transfer floor at 20 Mbps is 11.9 seconds. This model
excludes secondary headers, retries and edge/browser caching. It does not
establish concurrency, cost or backend capacity. Python WASM and stdlib
occupy 10,105,545 and 2,360,737 bytes. Java JDK zip and core WASM occupy
14,766,514 and 16,378,759 bytes in addition to TeaVM. File sizes are not
observed network traffic.

## 2026-12-18 staging follow-up

PARTIALLY VERIFIED frontend 688f52ef, preview e86daa66, entry
/assets/index-NFr33Pi2.js, same c4855715 runtime. An automatic deployment
changed the alias during the first test. Discarded the mismatched Python
sample and restored the preview. Use BOUNTYFORGE_EXPECT_ENTRY to fail closed.
Landing requested zero runtime assets through load. Chromium public starters,
two Run clicks per page, no observed compiler API requests. Times in ms.

| Starter | Navigation until test could run | First click to output | Second click to output |
| --- | ---: | ---: | ---: |
| C immediate | 3537 | 31372 | 311 |
| C++ immediate | 1915 | 36512 | 190 |
| Python immediate | 2857 | 12765 | 7664 |
| Java after preparation | 36293 | 10775 | 10969 |

C and Java produced 42 then 43. Both sorting starters sorted 1 through 4.
FAILED separate wait for C draft readiness after 245 seconds, cause unknown.
The immediate runs above do not clear that failure. No latency percentiles
from two clicks. Unknown cached body sizes are null. Vitest passed 473/473
with two workers after default concurrency timed out, native Node 250/250.

## Previous split-worker candidate after d0fc3551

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
