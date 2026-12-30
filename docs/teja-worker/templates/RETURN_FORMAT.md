# Delivery format (ZIP)

Return a ZIP with these root members only:

- `manifest.json` (see `manifest.example.json`). Copy assigned work order/baseline. Each changed file is a *complete* replacement of a specifically allowed existing path; use `changes/` + repository relative path. `base_blob_sha1` must match the pinned snapshot in `source-lock.json`; `sha256` hashes exact replacement bytes. All changed paths must be listed once, with no undeclared change files. Leave unchanged files out. No additions/deletions in this wave; request a reissued scope for those. Use `review_status: CANDIDATE_UNPUBLISHED` or `BLOCKED` — no self-approved release. A blocked report with zero changes is valid.
- `reports/REPORT.md`: objective, reused candidate IDs/paths (actual, not invented), design and source fit, precise changes, blocked contract or review gaps, no release claim.
- `reports/TESTS.md`: each executed command, environment, fixture, expected/actual, exit status and result; explicitly UNRUN or BLOCKED if not executed. Add applicable proposed tests under reports, without protected keys/fixtures. All reports textual UTF-8 and never contain secrets, private tests, real user data or official grading keys.
- `reports/CONTRACT_GAPS.md`: unresolved shared contract needs for coordinator/Jagadeesh; actual source file, required behavior and failure evidence.
- Work-order-specific reports as requested in the assigned file.

The coordinator verifies the manifest and compares actual current branch blobs before accepting changes; it never considers a ZIP itself evidence of production readiness. Tests must run in the real project checkout, not from the partial snapshot. No direct push, merge or production action by this delivery.
