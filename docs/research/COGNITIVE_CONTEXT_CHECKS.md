# Independent context checks — learning-first expansion

## Implemented on redesign/student-experience
No compiler merge, external AI dependency, PR, deployment, or production database mutation.

### Acquisition / transfer / retention
- Explicit hash-bound released content contract `cognitive-check-v1`, reviewed family and component mapping, reserved independent MCQ only. The current five-minute estimate is deliberately fixed to match the canonical assessment scheduler.
- Acquisition: two distinct correct reviewed source-context checks. Unused acquisition items are kept in reserve once the source basis is established.
- Transfer: reviewed new-context item must identify the same component and its source context. A context cannot be repeated for the same acquisition basis.
- Retention: sequential 7-, 21- and 45-day milestones from the latest acquisition anchor, requiring previous milestone success and actual elapsed time between milestones (at least 14 and 24 more days respectively). A late return cannot compress all milestones into one sitting.
- Failure in the source or a mapped application check invalidates the basis for subsequent advanced checks. Fresh acquisition is required; the existing failure-to-repair path remains intact. Insufficient released inventory means no eligible context check, not a fabricated question.
- The existing assessment catalog and start path share eligibility; due retrieval has higher selection priority than transfer and acquisition. Today consumes the same catalog. Open general repair follow-up does not reserve context checks.
- Public practice and ordinary grading access exclude the special items. The canonical writer verifies the owned session, bound encounter, current release, grading answer, saved reservation, linked independent history, and recorded other-family exposures before storing structured context proof. Client flags cannot create mastery.
- Existing mastery policy counts distinct transfer contexts and distinct delayed-retrieval milestones. Legacy boolean flags without structured provenance do not count. Recorded historical successes are not a guarantee of current knowledge.
- Student assessment page distinguishes acquisition, transfer and delayed retrieval; Progress shows accepted context-check counts.

### Content operations
New research bank: `backend/app/data/research/cognitive_context_checks_v1.json`, 24 original draft items for signed-array maximum reasoning and SQL outer join semantics. Each component has four acquisition candidates (two in reserve), five proposed transfer contexts and three delayed retrieval candidates.
Total across the four cognitive research banks: 135 items (30 diagnostic, 27 intervention, 54 repair retest, eight acquisition, ten transfer, six retention). All remain UNVERIFIED/UNPUBLISHED. Family labels are proposed; surface variants are not automatically genuine independent families or transfer. They remain outside the serving inventory.
Extended live inventory audit reports invalid context metadata, acquisition family counts, distinct proposed transfer contexts, retention milestones and cross-context family collisions. The read-only authoring preflight hashes exact draft source and prepares an item-level review queue; it neither reviews nor publishes.

Operator commands from backend:
    python -m scripts.cognitive_review_preflight --output cognitive_review.json
    python -m scripts.audit_cognitive_inventory --confirm-staging
    python -m pytest tests/test_cognitive_checks.py tests/test_evidence_aggregate.py tests/test_released_assessment.py tests/test_cognitive_protocol.py -q

## Executed verification
- Isolated pytest against exact committed cognitive_checks.py (git blob fb1db0eb5f302bd36874898abbeb9ab207ea64dc) and test_cognitive_checks.py (git blob 90effa8be9263b25623f031f80a7188fd5e2d8d8): 10 passed. The local isolated package contains the copied mapping_snapshot function rather than the full application.
- Connector structural checks of all four draft banks: 135 unique IDs, 135 unique proposed family labels, zero identical normalized prompts, valid answer indices, distinct option text, no correct option mapped as a diagnostic signal, appropriate draft flags. New context items checked for role and timing metadata. These checks are not semantic review or execution of the Python preflight.
- Full repo checkout attempted, failed DNS resolution of github.com. Full application pytest, PostgreSQL JSONB queries, concurrent transactions, release revocation and authorization tests, frontend compilation and browser rendering not executed. No CI run/PR initiated.

## Remaining release gates
Independently review and release content under existing bank/hash/metadata governance. Expand authored mappings and interactive content across the canonical curriculum; the current draft inventory is not complete coverage. Add full staging tests of reservation, family exposure across all routes, answer replay, rollback, revocation, late review, wrong follow-up and budget scheduling. Reconcile obsolete competition source/API dependencies before physical deletion. No general FSRS calibration, neural knowledge tracing, reinforcement learning or prospective learning-gain validation is established by this change. The intervals are conservative engineering policy, not empirically fitted forgetting curves.
