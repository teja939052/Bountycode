# Learning activity verification and release boundary

## Observed source audit

On commit 594931ebc75f15c1b314bbb5319a61cf824288ae, the locked plan contains 2,050 lesson identities. Source inspection reconstructed 1,700 explicit formative binding keys with matching planning IDs and 350 simulation keys, matching the plan exactly with no duplicate or missing keys. Generated HTTP bindings were included. This was a static audit, not browser execution or an independent semantic check.

## Changes

Shared exact version/skill gate for contrast, transfer, reasoning and elimination; reasoning/elimination remount with changed lesson version or options. Exact locked-set regression and identity-boundary tests. The existing CI workflows now explicitly run the learning component suite and targeted intelligence/evidence contracts, without changing workflow triggers.

## Release gates (not passed in this session)

Run frontend `npm ci && npm run test:learning && npm run typecheck && npm run build`; run the targeted backend intelligence, misconception, evidence, mastery, assessment and readiness tests and isolated PostgreSQL roundtrip. Run actual browser journeys using a test account and staging, including draft denial, wrong answer, repair, independently graded unseen retest, mastery and readiness readback. Do not count local reflection as independent evidence. Do not promote drafts or enable feature flags based on binding coverage. Existing historical MongoDB end-to-end tests are not a substitute for PostgreSQL verification. No runtime tests or deployment were performed by this connector session.
