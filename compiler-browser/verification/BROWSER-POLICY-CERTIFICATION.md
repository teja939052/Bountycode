# Browser policy certification

Use Python Playwright with real Chromium, Firefox or WebKit and the actual isolated HTTPS runtime package. The app and runner must have distinct hostnames, and the runtime CSP must explicitly allow the app origin (no wildcard ancestors for this certification). The application page is intercepted and replaced by a synthetic page; no real credentials are loaded. Probe script and canary responses are intercepted in-browser; no external service receives requests. Runtime entrypoints, CSP headers, inventory and runtime scripts come from the actual staging host.

    python compiler-browser/browser-policy-probe.py "$APP_ORIGIN" "$RUNNER_ORIGIN" --browser chromium --report /tmp/browser-policy-chromium.json

Use --ignore-certificate-errors only with local development certificates. The suite tests strict header policy, authorized frame handshake, cross-origin DOM/storage denial, actual script evaluation restriction, WebAssembly availability, same-origin positive fetch controls and denied cross-origin fetches in both the frame and its blob module worker. It also requires positive evidence that an unauthorized parent cannot load each runtime frame, rather than just no handshake. A failed or unsupported browser probe is a failure, not a pass. This tests the browser policy boundary, not all guest native APIs, physical device behavior, or actual compilation.

Reports identify the runtime inventory by SHA-256. Do not treat a passing policy test as release approval. All four-language smoke tests, Java parity/stress/resource tests, performance targets, actual guest sandbox tests, physical Android and official server grading still require independent evidence. No main merge or production deployment.
