# Cognitive runtime integration
Status: branch implementation, not production verification.

## Changes
- Owned, resumable diagnostic -> intervention -> independent retest protocol in existing LearningSession records.
- Dedicated hash-validated TRUSTED/PUBLISHED protocol inventory is excluded from ordinary student question and assessment routes.
- Two distinct reviewed diagnostic responses must support the same candidate discriminator. Inconclusive responses stay uncertain. This is an exact-signal heuristic, not calibrated Bayesian diagnosis.
- The intervention must be answered correctly. Two independently graded, distinct fresh retests after the most recent successful intervention are required; a wrong retest invalidates the prior success run.
- The canonical PostgresLearningService re-reads the complete owned protocol history, verifies the reviewed question releases and recorded responses, matches linked canonical LearningAttempt rows, and closes the owned repair using actual model fields. No direct completion endpoint or client retest flag grants closure.
- Protocol steps record family exposure and estimated minutes; retests feed canonical independent evidence, and saved steps are included in daily accounting and descriptive evidence coverage. Formative diagnostic/intervention steps do not award mastery or XP.
- Kestrel repair UI connected to existing repair mission page, with pending-submission replay handling.
- Opt-in staging planner comparison receives the same eligibility snapshot as the serving planner. It does not replace canonical assignments.
- Read-only inventory audit identifies missing reviewed mapping and minimum repair-family pools.
- Fifteen binary-search repair questions authored as research draft: three candidate pathways, each with two diagnostic, one intervention, and two retest items. These are not released, and proposed family distinctions must be independently reviewed. A failed intervention/retest may exhaust this minimum draft inventory. Other discriminators require additional content.

## Executed verification
Git checkout blocked by DNS: github.com could not be resolved. GitHub connector writes and fetches succeeded.
Exact local copies of protocol, evidence, inventory and test files verified by Git blob hash:
- cognitive_protocol.py e144e57b53bf005df8972ad52a9b15d20cbe9546
- cognitive_evidence.py 0af57533ab0d91cff32fb82c9ea3619910c681ec
- cognitive_inventory.py bb28e4f97fa0bd429de5adfff814a327bfdd4cb0
- test_cognitive_protocol.py ebd786f3946fc5dbb39971a15850a1eea3aca9e1
Executed nine pure pytest cases (one draft-file test deselected in the isolated checkout). Unused cognitive_models imports stubbed to raise if called; no database or API mocked as passing.
Separately parsed all 15 committed draft items through the connector, checked draft flags, answer indices, discriminator signal vs. correct answer, counts per role and distinct proposed family labels. One draft mapping error found and corrected; rerun passed. These checks do not establish semantic content quality.
Full application tests, SQL transaction/concurrency tests, full frontend compilation, browser rendering, migration/production verification, real planner comparison and live inventory audit not executed. No PR created.

## Operator commands (backend directory, intended staging environment)
    python -m pytest tests/test_cognitive_protocol.py tests/test_cognitive_research.py -q
    python -m scripts.audit_cognitive_inventory --confirm-staging
    python -m scripts.compare_cognitive_planner --user SYNTHETIC_USER_UUID --confirm-staging
    python -m scripts.evaluate_cognitive_models --synthetic

The staging confirmation flags are operator acknowledgements, not independent verification of database identity. Verify environment configuration before execution.

## Required remaining gates
Human-review and release protocol content through the canonical bank/hash/trust process; never change draft labels just to enable a demo. Complete exposure coverage across every teaching and assessment route, including older questions and lesson examples. Verify authorization and transaction rollback, concurrent replay, revoked releases, insufficient inventory, and UI recovery in staging. Add reviewed transfer and delayed-retention protocols rather than granting mastery flags from ordinary checks. Use lawful, minimized real learner evidence for model fitting, separate chronological learner/family holdouts and prospective learning-gain validation. Complete the rest of the curriculum's reviewed cognitive metadata, interventions and interactive lessons. Full FSRS/HLR parameter fitting, neural KT and RL are still research candidates, not serving features.
