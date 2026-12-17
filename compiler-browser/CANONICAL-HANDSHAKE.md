# Canonical runtime URL and handshake isolation

Cloudflare Pages redirects directory index.html to the trailing-slash URL. The redirect alone is not the handshake root cause. The client, smoke harness, security probe and preflight now consistently use /bountyforge/ and /ristretto/bountyforge/. The local static server also accepts these exact directory routes in future packages; the existing Cloudflare package already serves them, so do not rebuild the runtime to run this diagnostic.

Preserve the uncommitted local frontend URL change (inspect git diff; save a patch or stash that file before pulling; compare with upstream after pull). Do not discard unrelated user changes.

Run from Windows with the same existing Playwright installation:
node compiler-browser/staging-handshake.mjs https://feature-browser-first-compil.bountycode-staging.pages.dev/ https://feature-browser-first-compil.bountyforge-runtime.pages.dev

The probe checks actual parent URL, canonical HTML status, CSP, native bridge config against host policy, and deployed bridge HTML/JS bytes against the runtime inventory. It compares real app handshakes with a synthetic minimal document at the SAME authorized parent origin (local Playwright intercept only, no server changes). This distinguishes runtime delivery/policy failures from application behavior without weakening policy. The control is diagnostic, not a substitute for actual frontend certification.

If hash/MIME verification fails, correct the specific staging deployment artifact. If both handshakes fail, inspect FRAME_HTTP, FRAME_NAVIGATED and console output. If only real app fails, inspect the frontend CSP, navigation, hydration and client scripts. If both pass, run cc-function and actual workspace tests. No new compiler build, no production merge. Future runtime packages should include the updated local static server and canonical no-store routes; do not regenerate the certified inventory merely for the preflight. Rebuild frontend only to exercise the client retry change.
