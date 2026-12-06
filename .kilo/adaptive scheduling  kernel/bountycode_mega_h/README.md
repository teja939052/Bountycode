# BountyCode Mega H — consolidated integration kit

Status: **not a complete production release**. This archive supersedes the small H candidate as a distribution kit, not as a verified application deployment. `source/` merges E, F, G and H source paths with no conflicting bytes; `upstream/` preserves all four original archives (including their scripts, previews, documentation and evidence). Do not extract all upstream archives over each other. The standalone G preview is preserved in its original archive; run it from that extracted archive as described in its README.

New work: `source/backend/app/services/learning_studio/host_h.py` exposes authenticated discovery list/start/view/action and canonical journey projection; `source/frontend/src/components/bc2/mega_h/api.mjs` supplies authenticated transport for the G studio. Host must inject real authenticated user ID, asyncpg connection and canonical plan callback. No draft publishing, no alternate mastery, reward or scheduler writers. Existing H SQL requires actual PostgreSQL verification, DB privilege review and an approved migration number. The adapter does not automatically register itself in your repo.

## Integration order
1. Run `python verify_overlay.py /path/to/BountyCode` to identify every differing/new file before merging. Review all differences; never blanket copy. Tests and private intake files remain server-only. Do not serve source/ or its archives as static assets.
2. Integrate discovery_g, discovery_h and host_h with your real authentication and connection dependencies; register router under your existing versioned API prefix. Provide real content authorization and canonical plan callbacks; fail closed if unavailable. Use the existing canonical skill mapping and approved publication workflow. Current missions are drafts.
3. Pass discoveryApi(base, token) to existing DiscoveryStudio React component, and feed canonical journey results from the existing scheduler. Mount in your actual application navigation only after build verification.
4. Apply approved migration in isolated staging, test unauthorized users, expiry, revocation, concurrency and RLS with actual database roles. No client database grants. Configure throttling and request limits at application/gateway boundaries.
5. Keep F payment and compiler guards as boundaries, not full implementations. Actual payment entitlement and judge execution must be implemented and tested in the existing owning services.
6. Run the full repo suite and browser student journeys. Release remains blocked until the gap register is closed with evidence.

## Tests reproduced here
69 Python unit/HTTP tests and 207 Node tests passed. Six Python HTTP tests use injected fake store/auth dependencies; three Node tests exercise transport. No real DB, live LLM, payment, judge or full application tested. Earlier browser reports are preserved in upstream G, not rerun. Existing counts are cumulative, not newly authored content. No GitHub changes.
