# BountyCode learning engine constitution

## Purpose
Help students acquire transferable, durable skills within their available time. Optimize for independent learning and delayed retention, not clicks, session duration, XP or dependence on a paid AI provider.

## Permanent architecture
- One canonical skill ID and acyclic prerequisite graph; presentation chapters and company lenses are projections, not new skill identities.
- Only TRUSTED + PUBLISHED, versioned, launchable content enters the planner.
- Authenticated server-owned attempts, encounters and idempotency keys feed the canonical evidence transaction.
- BKT is a provisional probabilistic estimate, not the persisted mastery level or a hiring probability. Missing evidence remains unknown.
- Only the canonical writer changes mastery, SRS, repair state and rewards. Kestrel, UI widgets and advisory policies cannot write these.
- Formative checks and guided practice are separate from independent evidence; assisted success does not prove mastery.
- General deadlines determine scope and capacity forecasts, not automatic prerequisite completion. Actual next activities are recomputed from current evidence. A shortfall is explicitly shown.
- Daily scheduling accounts for saved activities, including accepted independent checks, using reserved estimates rather than claiming measured study time. Multiple independent checks for the same skill on a day are grouped for budget accounting; duplicate session IDs are ignored.
- Due review and open repair signals raise the priority of eligible fresh independent questions. No unused released item means no fabricated assessment. A generic follow-up must not close a misconception-specific repair.
- Difficulty adaptation blends a cold-start preference with observed skill-specific evidence. Its thresholds and weights are heuristic and require calibration.
- XP and badge ownership never determine mastery or eligibility.

## Research rationale
- Dunlosky et al. (2013), Improving Students' Learning With Effective Learning Techniques: https://doi.org/10.1177/1529100612453266
- Weinstein et al. (2018), Teaching the science of learning: https://doi.org/10.1186/s41235-017-0087-y
- Knowledge Tracing: A Survey: https://doi.org/10.1145/3569576
These motivate retrieval, spacing, interleaving and evidence-sensitive instruction. They do not validate BountyCode's current thresholds or efficacy.

## Policy evolution
Keep eligibility rules separate from ranking. Version changes to scoring or mastery policies, keep original events, compare candidate policies on anonymized held-out chronological evidence, and roll back by policy version. Never tune on the same data used to report evaluation. Evaluate delayed correct answers and transfer to unseen item families, not just immediate success. Measure calibration (Brier score and calibration curves), coverage, retention, time budgets, repeated-item exposure, and subgroup performance where lawful and appropriate. Start simple; consider more complex models only when they outperform a documented baseline.

## Release gates
Run backend unit/integration tests and frontend typecheck/build/test. Verify real signup, preferences, canonical curriculum release, daily plans, lesson checks, practice, fresh assessments, replay and concurrency, repair follow-up, reward transaction and logout. Inspect mobile focus behavior and benchmark on low-end devices. Use a separate staging database and synthetic accounts; never test destructive migrations against production.

## Known open work
Full misconception-specific diagnosis/repair/retest closure; delayed and transfer evidence validation; coverage and item-family metadata audits; durable assistance logging; independent calibration; timed company mocks; complete authored interactive curriculum; performance and database verification. The current policy prioritizes fresh assessment for due reviews, not a separately verified retest protocol. The paid ChatGPT subscription is not a runtime prerequisite for these deterministic learning services. Hosting and optional external services still have their own costs and maintenance obligations.
