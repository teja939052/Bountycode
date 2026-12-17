# Java 21 native differential certification

250 distinct positive fixtures across 25 feature families (10 variants per family). This is not 250 independent feature types. The separate smoke suite covers invalid syntax, cancellation, recovery and cache isolation; those checks remain mandatory. Native Java executes trusted generated fixtures only, never student code.

1. On a native Java 21 development machine, generate the reference:
   node compiler-browser/java/java-parity-native.mjs /tmp/java21-native-oracle.json

2. Against the existing isolated HTTPS staging runner set:
   BOUNTYFORGE_LANGUAGES=java
   BOUNTYFORGE_JAVA_SPLIT_WORKERS=true
   BOUNTYFORGE_MODE=java-parity
   BOUNTYFORGE_NATIVE_ORACLE=/tmp/java21-native-oracle.json
   BOUNTYFORGE_REPORT=/tmp/java21-parity-chromium.json

   node compiler-browser/smoke.mjs "$APP_ORIGIN" "$RUNNER_ORIGIN"

   Select BOUNTYFORGE_BROWSER=chromium, firefox or webkit. Set matching runtime feature flags. Each positive case must compile distinct source, return success/exit 0 and match exact native stdout (CRLF normalized only). Fixture identities bind source and stdin to the reference SHA-256. The report records the oracle file hash, selected fixture IDs/hashes and actual outcomes. Reports are not signed attestations.

3. Optionally use BOUNTYFORGE_PARITY_OFFSET=0 and BOUNTYFORGE_PARITY_COUNT=25 for shards. Each shard is a separate run; it does not count as a complete 250-case pass. Do not use focused-case selectors in parity mode. Watchdog aborts remain failures with partial evidence; do not fabricate or discard failed cases.

No production deployment, external compiler service, CSP relaxation or native practice fallback. This suite establishes positive fixture parity only; stress, security, cancellation, cross-device tests and all-language regressions are separate gates.
