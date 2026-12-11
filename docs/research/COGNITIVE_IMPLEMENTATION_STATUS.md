# Cognitive intelligence implementation status — 2026-12-10

## Implemented
- cognitive_models.py: deterministic BKT, PFA, empirical and half-life-style baselines; chronological replay, same-timestamp isolation, proper scores and learner-disjoint holdout.
- cognitive_diagnosis.py: DAG validation, hypothesis likelihoods, expected information gain, distinct-family probe selection and uncertain/model-conflict outputs.
- cognitive_tutoring.py: advisory evidence-sensitive intervention rules and discriminator-specific repair proof contract.
- cognitive_planning.py: bounded shadow beam search over the same initial canonical eligibility pool as schedule_day. The serving greedy policy remains unchanged in ranking.
- cognitive_evidence.py: reviewed mapping capture, family exposure projection and owned accepted-assessment coverage. Practice start serializes new exposure with independent reservation; previously unmapped history remains unknown. Family avoidance covers mapped reserved and formative practice sessions, not all historical teaching/code exposures.
- /api/v1/study/evidence-coverage: descriptive owned coverage; the Progress UI loads it on expansion. It does not show experimental probabilities.
- binary_search_cognitive_draft.json: seven micro-components, eight instructional stages, ten draft items. Not registered, published, or human reviewed. Family distinctness is proposed and requires independent semantic review.
- scripts/evaluate_cognitive_models.py: offline benchmark CLI, 36 candidate parameter sets. No production data export or model promotion.
- test_cognitive_research.py: authored integration and pure policy tests.

## Verification performed
The full Git checkout failed because github.com could not be resolved in the execution container. Three exact source copies were reconstructed locally and checked with git hash-object against GitHub blob SHAs:
- cognitive_models.py: 3550f44e52686e8509a967b92a7b89d184113a5d
- cognitive_diagnosis.py: 4ce26571e35199931d396754074de5253523e4be
- evaluate_cognitive_models.py: 4f963eda984b9b846d533499ac1464d673636019

Executed 14 targeted cognitive-model assertions and 7 diagnostic assertions against those exact modules. All passed. Executed the synthetic CLI with 144 train and 144 test observations from disjoint synthetic learners, 84 post-cutoff test predictions per model. Brier/log loss: BKT .2243/.6558, PFA .3234/.8612, HLR-style .2053/.6023, empirical .2606/.7153. These synthetic results establish execution only, not superiority or efficacy. Delayed subgroup lacks seven-day intervals in this fixture. Do not publish these as learner outcomes.

## Reproduce
From backend:
    python -m scripts.evaluate_cognitive_models --synthetic
    python -m pytest tests/test_cognitive_research.py -q

Full repository tests, scheduler regression suite, frontend compilation, concurrent Postgres transactions and browser smoke tests remain unexecuted. No PR opened, no production change, no paid CI explicitly triggered.

## Required before promotion
1. Audit family/KC metadata and preserve complete versioned exposure history, including teaching examples, alternate route access, code and SQL. Check view/resume exposure and concurrent reservation integration.
2. Human review the binary-search draft, construct server-owned diagnostic sessions and release through existing trust pipeline; add real per-step assessment/assistance evidence.
3. Integrate repair closure only through canonical writer after verified discriminating retest protocol; do not treat generic fresh checks as repair closure.
4. Run actual planner shadow comparison on owned snapshots in staging; compare against baseline and measure runtime. Beam search is not the production scheduler.
5. Collect consented or otherwise lawfully collected, minimized, pseudonymous data; add learner-level uncertainty, true held-out-family evaluation, delayed outcomes, calibration and controlled pilot.
6. Train/validate richer HLR or FSRS and item response/cognitive diagnosis models, only then consider neural KT, bandits or RL. Current fixed hypotheses are not calibrated. 
7. Expand reviewed interactive teaching across all skills and languages. Kestrel remains an authored teaching interface, not an autonomous graded tutoring policy.
