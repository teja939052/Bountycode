# Desktop browser evidence consistency gate

Run verify-package.mjs and collect all reports against one exact HTTPS runtime inventory. Use Chromium, Firefox and WebKit. For each browser: full correctness (all four languages, split Java), 250 Java parity cases (shards allowed), 100 mixed stress runs, five Java resource checks and six browser-policy checks. Use bounded Java and no method-profile instrumentation. Use valid HTTPS certificates. Keep report JSON files outside the package. The smoke runner records the inventory hash before running.

    node compiler-browser/check-browser-evidence.mjs PACKAGE_DIR NATIVE_ORACLE REPORT_DIR

The gate rejects missing/failed/incomplete cases, duplicate parity coverage, stale fixture or inventory hashes, insecure TLS options, and mismatched origins/modes. It checks key result fields rather than accepting only summary counts. It does not cryptographically attest report provenance, re-run browser tests, verify every possible result field or prove absence of vulnerabilities. No production approval is emitted. Manual review, actual guest network sandbox and physical Android certification, performance qualification, server-graded submission invariants and redistribution review remain mandatory.
