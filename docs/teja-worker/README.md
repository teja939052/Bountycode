# Teja Worker v2 — five-split delivery program
**Single integration branch:** feature/final-teja-learning
**Product baseline:** 42949716036075058cdd0f8dd462b92b86c61ba2
**Coordinator:** Teja / central reviewing session. Jagadeesh owns authoritative backend intelligence, database, auth, grading, and orchestration. No worker has direct merge or deployment authority.

## Download and start (no GitHub account required)
This repository is public. Use the named ZIP in this directory and the full, pinned public repository snapshot:
https://github.com/teja939052/Bountycode/archive/42949716036075058cdd0f8dd462b92b86c61ba2.zip

If your authorized engineering session cannot open GitHub, download the two ZIPs on your own browser and upload them into the session. No connection, credentials, secret or write permission need be shared. The worker ZIP is a focused handoff pack, not a full runnable checkout. The pinned full repo archive supplies the dependencies and all product files present at the baseline. Historical branches require separate read-only downloads as needed; see RECONCILIATION.md. If any reference remains unavailable, mark BLOCKED rather than inventing source or tests.

The five packs include full PRD v1.5, original Java notebook, AGENTS, 41 hash-verified public-source references, exact work order, common gates, scoped manifest and delivery validator. The coordinator can receive ZIPs through the authorized collaboration workflow. Normal service access rules apply; no account rotation or automated bypass.

## Exact A–Z ownership
| ID | Role | Teaching slots | Named targets | Formative design | Reserved independent design |
|---|---|---:|---:|---:|---:|
| TW5-01 | Forge — Programming & CT | 738 | 223 | 1840 | 1740 |
| TW5-02 | Atlas — DSA, SQL & DBMS | 544 | 340 | 2290 | 2190 |
| TW5-03 | Prism — Quant, reasoning & verbal | 580 | 608 | 2720 | 2520 |
| TW5-04 | Nexus — CS, engineering & careers | 338 | 188 | 1100 | 1100 |
| TW5-05 | Cresnel — Student experience | 0 (shared across 2200) | 0 | 0 | 0 |
| Total | | 2200 | 1359 | 7950 | 7550 |

These are design allocations, not completion counts. Question totals: 15,500. Four curriculum workers own domain-specific source reconciliation, teaching and assessment bindings, reviewed question inventory, repair, revision, visual solution specs, and quality evidence; the fifth owns the cross-domain student UI and shared visual implementation. All shared schema/registry/release changes are coordinator-controlled. No LLM canonical bank authoring, keys, tagging, provenance, promotion or self-approval; respect PRD/AGENTS.

## Named packs
- [TW5-01_FORGE_Programming.zip](packs/TW5-01_FORGE_Programming.zip)
- [TW5-02_ATLAS_DSA_SQL_DBMS.zip](packs/TW5-02_ATLAS_DSA_SQL_DBMS.zip)
- [TW5-03_PRISM_Aptitude_Reasoning_Verbal.zip](packs/TW5-03_PRISM_Aptitude_Reasoning_Verbal.zip)
- [TW5-04_NEXUS_CS_Engineering_Careers.zip](packs/TW5-04_NEXUS_CS_Engineering_Careers.zip)
- [TW5-05_CRESNEL_Student_Experience.zip](packs/TW5-05_CRESNEL_Student_Experience.zip)

Select your assigned pack, read START.md, then the linked work order and common contract. Work sequentially in reviewed waves: first Golden modality, then verified source reconciliation, then bounded coverage increments. Do not rush thousands of generic templates. The Wave 01 exact writable paths are frozen in work-orders.json. Full A–Z scope is the roadmap; each next wave must receive its own exact path whitelist, pinned baseline and hashes. Prior four-work-order packs are superseded; prior proposals must be reviewed separately, never applied as v2 deliveries.

## Merge procedure
1. Worker verifies full baseline archive/repo and keeps clean local files; returns ZIP containing complete replacements only for assigned paths, manifest and reports.
2. Coordinator checks archive via the trusted validator, checks source identity, exact path/patch conflicts, reviews semantic contracts and rejects unsourced, untested or insecure claims.
3. Coordinator runs actual regression, product build, isolated PostgreSQL tests, browser interactions, compiler runtime and learner journeys. Requests missing owner contracts from Jagadeesh. Only verified eligible content is released after established human/source review. A candidate can be merged to a preview branch under governance, never promoted based on counts.
4. Commit only reviewed changes to the single Teja branch. Never force-push, modify main, deploy, touch BountyOps, grant production access or change the live DB without authorization. Reissue next wave baseline and ownership after each integration.

## Authority and proof
PRD v1.5 (source: docs/BOUNTYCODE_FINAL_PRD.md), all appendices; original notebook (source: docs/final-sprint/references/java-foundations-notebook.html); AGENTS.md. See COMMON_CONTRACT.md, work-orders, RECONCILIATION.md, source-lock.json, templates/RETURN_FORMAT.md and tools. Verify sources: python3 tools/verify_sources.py. Validate delivery: python3 tools/check_delivery.py RETURN.zip. The validator checks structural integrity only, not production quality.
