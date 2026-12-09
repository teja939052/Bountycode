# BountyCode Cognitive Intelligence — research program
Status: proposed architecture and evaluation protocol, 2026-12-09. Not a claim of implementation or validated efficacy.

## Research question
For a learner preparing for IT placements with a limited daily budget, which eligible intervention maximizes delayed independent performance and transfer to unfamiliar tasks, while preserving equitable access, learner agency, privacy and interpretable feedback?

## Annotated literature
- Corbett & Anderson (1995), Knowledge tracing, https://doi.org/10.1007/BF01099821 — four-parameter BKT baseline; models procedural acquisition, not a complete student model.
- Pavlik, Cen & Koedinger (2009), Performance Factors Analysis, https://eric.ed.gov/?id=ED506305 — success/failure counts as alternative predictor.
- Abdelrahman, Wang & Nunes (2023), Knowledge Tracing: A Survey, https://doi.org/10.1145/3569576 — taxonomy and limitations of traditional and deep KT.
- Ghosh, Heffernan & Lan (2020), AKT, https://arxiv.org/abs/2007.12324 — contextual attention and item effects, candidate offline comparator.
- Liu et al. (2022), pyKT, https://arxiv.org/abs/2206.11460 — evaluation protocol, leakage and weak improvements.
- Liu et al. (2023), simpleKT, https://arxiv.org/abs/2302.06881 — strong simple neural baseline.
- de la Torre (2008), Q-matrix validation, https://doi.org/10.1111/j.1745-3984.2008.00069.x — expert tags require empirical validation.
- Eedi diagnostic datasets, https://www.eedi.com/data-and-competitions — misconception-labelled distractors as example of annotation; do not assume math-trained models transfer to programming.
- Koedinger et al. (2012), Knowledge-Learning-Instruction framework, https://doi.org/10.1111/j.1551-6709.2012.01245.x — align instruction to knowledge components.
- Koedinger & Aleven (2007), assistance dilemma, https://doi.org/10.1007/s10648-007-9049-0 — balance information giving and withholding.
- Roediger & Karpicke (2006), test-enhanced learning, https://doi.org/10.1111/j.1467-9280.2006.01693.x — delayed retention matters.
- Cepeda et al. (2006), distributed practice, https://escholarship.org/uc/item/3rr6q10c — spacing interval depends on retention horizon.
- Settles & Meeder (2016), HLR, https://aclanthology.org/P16-1174/ — trainable recall half-life in language learning.
- FSRS reference, https://github.com/open-spaced-repetition/free-spaced-repetition-scheduler — DSR model candidate, primarily flashcard evidence, validate transfer to skills.
- Sinha & Kapur (2021), productive failure, https://doi.org/10.3102/00346543211019105 — preparatory problem solving with subsequent instruction, not unguided struggle for all.
- Sentance, Waite & Kallia (2019), PRIMM, https://eric.ed.gov/?id=EJ1217966 — programming comprehension and construction.
- Ericson et al. (2022), Parsons problems review, https://doi.org/10.1145/3571785.3574127 — scaffold code construction.
- Stamper, Barnes & Croy (2011), Hint Factory, https://eric.ed.gov/?id=EJ954191 — graph-based hints with prior solution paths and expert seeding.
- Computerized adaptive testing selection, https://pmc.ncbi.nlm.nih.gov/articles/PMC5968224/ — information, content balance, exposure control.
- Doroudi, Aleven & Brunskill (2019), Where's the Reward?, https://doi.org/10.1007/s40593-019-00187-x — instructional sequencing needs credible reward and evaluation.
- Riedmann, Schaper & Lugrin (2025), RL systematic review, https://doi.org/10.1007/s40593-025-00494-6 — 89 papers, real-world evaluation limitations.
- Kulik & Fletcher (2016), ITS meta-analysis, https://eric.ed.gov/?id=EJ1090502 — median 0.66 SD across 50 evaluations, substantial dependence on tests and implementation; not a BountyCode effect estimate.
- EdNet, https://pmc.ncbi.nlm.nih.gov/articles/PMC7334672/ — public benchmark from language exam preparation; not local population evidence.
- Kong et al. (2026), LLM-based ITS survey, https://doi.org/10.24963/ijcai.2026/875 — domain, student, tutoring and interface modules; generative models optional, never authority.

## Architecture and contracts
Preserve existing canonical evidence writer, skill IDs, TRUSTED+PUBLISHED gate, prerequisite DAG, ownership, idempotency, grading and reward separation. New models initially run read-only in research/shadow mode. Avoid duplicate write paths. No external LLM required.

### Domain model
Canonical skills plus reviewed micro knowledge components (KCs). Versioned mapping question -> KCs, primary/secondary relations, prerequisite type (hard vs pedagogical), item family, solution strategy, alternate valid solutions, expected state transitions, misconception hypotheses with discriminating tests. Keep item/variant/family separate. Validate graph cycles, duplicate identities, orphan KCs, missing assessments, and language-specific semantics. Unknown metadata is not filled by guesses. Only reviewed mappings influence release eligibility. KCs do not replace canonical skill IDs.

### Event model
Append immutable, owned, server-validated evidence: pseudonymous learner key, event/encounter/session identity, item/version/family, KC mapping version, modality (predict/trace/construct/debug/transfer/retrieve), answer outcome, assistance actually delivered, attempts, timestamps, compiler verdict and test category, policy version, available candidate IDs and chosen action probability where applicable. Distinguish observed elapsed time from active-time estimates; missing features stay null. Never log unnecessary source code or personal data in analytics. Current DB schema requires audit before any migration; no production migration in this document.

### Student model
Maintain separate estimates: acquisition (BKT/PFA baselines), item difficulty (Rasch/2PL offline only with calibrated data), recall over time (HLR/FSRS comparator), misconception posterior (reviewed likelihoods), transfer evidence, independence, uncertainty. Persist observations, not unsupported claims. Report unknown when evidence sparse. Mastery certification remains separate, governed by canonical thresholds. Do not multiply acquisition and recall blindly; evaluate joint model calibration.
For BKT p: p_correct=(1-slip)p+guess(1-p); posterior p'=likelihood(correctness|known)p / marginal likelihood; learning transition p_next=p'+(1-p')T. Guess/slip/learn and priors must be fit or labelled heuristic. Distinct knowledge components may need multi-KC models. For HLR, R(delta)=2^(-delta/h), h>0; target interval=-h log2(R_target). Fit against delayed unassisted outcomes; do not assume flashcard half-life transfers to code.
For hypothesis diagnosis use posterior proportional to prior times reviewed likelihood of observed response. Include unknown/other; do not infer misconception solely from incorrect answer. Select probes using expected entropy reduction H(M)-sum_y P(y)H(M|y), normalized by estimated time. Report probabilities only after calibration.

### Tutoring policy
Instruction actions: worked example, predict, run/trace, self-explain, Parsons completion, modify, construct, contrast two patterns, debug, targeted hint, remediate, fresh independent assessment, delayed retrieval. Use PRIMM for programming, productive failure only where prerequisite evidence and structured follow-up support it. Feedback labels distinguish correct, incorrect, partial, unknown. Track assistance level; assisted completion is formative. Kestrel renders reviewed context-specific explanations and hints; cannot grade, award mastery, or schedule autonomously.

### Planner
Constrained receding-horizon decision process. Hard constraints: release, ownership, current version, prerequisite eligibility, time budget, item exposure and independent family separation, no fabricated future mastery. Include due review and repair obligations; report blocked/unavailable obligations. Optimize estimated gain in delayed independent success plus goal relevance and uncertainty reduction, minus context switching and excess repetition. These utility terms are hypotheses, not calibrated until data support them. Compare existing greedy policy with small deterministic beam search or bounded knapsack for eligible tasks; replan after observed outcome. Future weeks are capacity forecasts, not guaranteed mastery. Reserve time for review/repair and show infeasibility transparently. RL/bandit candidates only after logged propensities, sufficient safe data, offline evaluation and controlled trials; no production random experimentation by default.

### Assessment
Do not reuse taught example families for independent checks. Separate diagnostic, formative, independent, transfer and delayed pools. Use balanced blueprint and exposure limits; adaptive item information only when calibrated. Code requires trusted grading across hidden cases, not client compilation. One MCQ is not a reliable diagnosis or interview-readiness certificate. Repair loop closes only with linked verified discriminator-specific retest under canonical writer; repeated evidence and delayed transfer are separate goals.

## Example: binary search
Map sorted-order assumption, invariant, midpoint calculation, boundary update, termination, absence and monotonic predicate to reviewed KCs. A learner choosing lo=mid may be showing a termination misconception, but could be using a valid alternative convention; inspect full invariant and give two boundary probes before diagnosis. Use authored traces, a variant with two remaining candidates, then a fresh item with a different family, then a delayed retrieval task. Never certify transfer from changing constants alone.

## Evaluation and reproducibility
1. Audit released coverage, item families, KC mappings, event completeness and canonical writer consistency before adding model complexity.
2. Offline chronological replay; split by learner for population generalization, by time for future prediction, by item family for transfer. Avoid interaction-level random splits and future features. Compare majority/empirical-rate, BKT, PFA, HLR and simpleKT/AKT when justified. Public EdNet/ASSISTments are pipeline sanity checks; use only permitted datasets, no claim of BountyCode efficacy.
3. Metrics: log loss, Brier, calibration curves and uncertainty; held-out family performance, delayed recall at predefined intervals, valid repair closure, workload fit, coverage, latency, missing-data rate. AUC alone insufficient. Bootstrap by learner for uncertainty; small samples do not establish superiority. Audit by relevant subgroups with privacy protection and minimum counts.
4. Shadow policies emit decisions and reasons but do not change student assignments. Deterministic fixtures check leakage, budget, prerequisites, replay, unavailable content, repeat exposure and no LLM dependency.
5. Prospective opt-in study: preregister comparison against current policy, primary outcome delayed unaided novel-family performance, secondary study time, completion, frustration/self-report and immediate performance. Randomize at learner level where suitable, power analysis based on pilot variance and minimal worthwhile effect; report attrition, confidence intervals and adverse outcomes. No engagement or XP optimization as primary target. Stop if harm or excessive burden.
6. Promote only after correctness, calibration, efficacy and operational gates; version and rollback. Preserve event lineage. Keep API-compatible baseline for cold start and model failures.

## Implementation order
P0 canonical data and release audit; fix duplicate/invalid evidence and budget accounting; identify missing family/assistance fields.
P1 author one complete binary-search vertical slice with KC map, discriminators, interventions, repair and fresh/delayed pools; test canonical end-to-end.
P2 deterministic event replay and benchmark harness (BKT/PFA/HLR), calibration and reports; no learner-facing predictions until validated.
P3 integrate evidence-sensitive tutor policy and receding-horizon planner behind explicit policy version; compare on replay and fixtures.
P4 expand subject by subject with reviewed metadata and verified transfer; controlled pilot and iterate.
P5 consider neural KT and RL only if they materially improve independent learning and remain affordable.

## Current limitations
Previous branch work has scheduler heuristics, SRS, evidence persistence and selected interactive labs; it has not demonstrated calibrated item difficulty, memory model, misconception-specific retest closure, complete curriculum coverage or real-world learning gains. The research program is not an implementation or an exhaustive systematic literature review. No production changes or test execution in this research commit.
