# Rollout lab browser smoke

This local-only harness imports the real FoundationDemo, all 96 rollout models,
and all 32 connected existing algorithm lab identities with real CSS, guide and
voice capability detection. It is not a production route or a grading service.

1. Start `npm run dev -- --host 127.0.0.1` from frontend.
2. Install Playwright and a compatible Chromium in an isolated verification
   environment (not a production dependency).
3. Run `node scripts/browser-labs/verify.mjs` with optional absolute
   `PLAYWRIGHT_MODULE` and `CHROMIUM_EXECUTABLE` paths.

The runner checks all 128 identities at 1280×900 and 390×844, using reduced
motion at the smaller viewport. It uses browser input events, verifies
next/back/seek, the first experiment control, expected illustrative output and
feedback, page overflow and uncaught runtime errors. It is not exhaustive
control coverage, user-code compiler execution, speech, authenticated
lesson-player routing, visual-perception review, accessibility certification,
Firefox/WebKit, or physical-device acceptance.
