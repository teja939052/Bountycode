# C/C++ warm-session measurement

The reported gzip sysroot candidate reduced 28.62 MB to 5.83 MB (79.6%). C passed Chromium 89.7s, Firefox 88.0s and WebKit 68.1s; reported WASM preparation/compilation remains high. These are reported cold measurements, not evidence that cold latency or C++ is qualified.

The previous smoke harness creates a new iframe for every C/C++ request, unlike the actual app's per-language pooled frame. The cc-warm mode preserves the frame between normal results, checks distinct input/source and fresh guest state, checks compile failure and recovery, requires actual execution-phase timeout, discards the frame after timeout, and checks recovery in a replacement. Successful warm runs must show runtimePreparationMs and must not repeat sysroot fetch or compiler WASM compilation. No changes to the runtime package, cache policy, language support, security or deployment.

Run against the existing gzip staging runtime (no rebuild), using the actual frontend staging origin. Each browser process creates a fresh browser context. Run separately for each engine:

```bash
export BOUNTYFORGE_MODE=cc-warm
export BOUNTYFORGE_LANGUAGES=c,cpp
export BOUNTYFORGE_REPETITIONS=1
export BOUNTYFORGE_BROWSER=chromium # repeat firefox and webkit
export BOUNTYFORGE_REPORT=cc-warm-$BOUNTYFORGE_BROWSER.json
node compiler-browser/smoke.mjs "$APP_ORIGIN" "$GZIP_RUNTIME_ORIGIN"
```

Unset BOUNTYFORGE_CASE and BOUNTYFORGE_CASES. Keep TLS checks enabled. Report all 10 cases per language per engine, inventory hash, stages and timings. First C++ run in that context may benefit from origin-level persistent caches populated by C, but is a fresh language session; measure a separate C++-only context for genuinely cold C++ evidence. This is not a replacement for standard correctness, security, mobile or full release gates.

Do not change the runtime or increase timeouts to obtain a pass. If warm compilation is still too slow, use these data to decide whether to implement compiled-student-module caching or investigate repeated toolchain instance/sysroot extraction. If WASM compilation appears on a warm run, investigate the frame/worker lifecycle rather than guessing another toolchain.
