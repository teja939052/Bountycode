# Question content production v1

This pass is an offline, deterministic hand-off for the committed
`backend/app/data/candidates/question_corrections_v1` bank. It processes all
10,000 records and emits a versioned candidate bank plus a JSON review queue.

## Canonical systems used

The service composes existing systems; it does not create another question
store or trust path:

- `question_content_repair.repair_candidate` recovers only unambiguous aliases,
  shapes, and expected-output aliases already present in the candidate payload.
- `question_release.normalize_question` is the schema authority.
- `question_candidate_quality.validate_candidate` performs structural checks;
  its correctness result remains `NOT_EVALUATED`.
- `question_visual_binding.bind_question_visualization` binds only visible,
  deterministic inputs and reports unavailable bindings fail-closed.

No answer, explanation, expected output, provenance, company claim, or human
review is invented. No candidate code is executed by this pass. Existing
source evidence is copied byte-for-byte at the JSON-value level into the
output record and review queue.

## State contract

Every candidate-bank record and its matching review-queue row has a
`state`/`record_state`, exact `reason_codes`, detailed `reasons`, and review
actions:

- `BLOCKED`: a source, normalization, or structural quality gate blocks the
  candidate from review completion.
- `REVIEW_REQUIRED`: deterministic processing completed, but correctness and
  provenance still require review.

`QUARANTINED` is the separate serving state, not a production-state shortcut.
Unavailable visuals are recorded as a review reason; they do not become a
visual claim or a trust transition.

All states remain `trust_status=UNVERIFIED`, `serving_status=QUARANTINED`,
`promotion_allowed=false`, and `release_eligible=false`. In particular,
passing structural checks never becomes a promotion decision.

## Run

From `backend/`:

```text
py -m app.scripts.run_question_content_production \
  --output-dir app/data/candidates/question_content_production_v1
```

The output directory receives `manifest.json`, `candidate_bank.json`, and
`review_queue.json`. Both artifact packets contain one row per candidate; the
review queue is not a publication feed. The correction-bank source files are
never overwritten. Use a temporary output directory for an exploratory run.

## Verification evidence

The focused test suite loads the real correction bank and runs the real full
pass. It asserts the 11 domain counts sum to 10,000, every candidate identity
is unique, source evidence is present for all records, correctness evaluation
is zero, and no record can cross the trust boundary.
