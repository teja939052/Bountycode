# Question visual correctness evidence

This verifier audits the committed materialized question bank at
`backend/app/data/candidates/question_corrections_v1`. The manifest is the
source of truth and must contain exactly 10,000 candidates. The verifier reads
those versioned files only; it does not read MongoDB/Postgres, call an LLM, or
change a question, trust status, publication status, or database row.

## What is verified

For every candidate, `question_visual_binding.bind_question_visualization`
selects the existing concept-specific binding. The verifier then applies two
separate lanes:

- `runtime_verified`: a binding with visible question input is replayed twice
  through the existing `build_visualization` deterministic engine. The replay
  must have the same canonical topic and engine as the binding, non-empty
  contiguous steps, `execution_verified=true`, `runtime_state_inferred=false`,
  and an `app.services.*` provenance source. Numeric, textual, and structured
  input values are independently checked against the visible payload source;
  bounded unit normalizations are accepted only when their stated relation is
  reproducible from the question text.
- `concept_explanation`: a static model from
  `question_visual_experience`. Its steps must be non-empty, ordered, and
  explicitly marked `state=conceptual_model`. It must have
  `execution_verified=false` and no runtime-state inference. This lane is
  emitted as `CONCEPT_EXPLANATION_REVIEW`, never as a runtime-verified trace.

The binding is replayed twice as well. Any changed binding or engine replay is
quarantined as non-deterministic. Empty or malformed steps, missing provenance,
pattern mismatch, input mismatch, and secret-channel markers are review
failures. No fallback trace or default input is manufactured.

## Artifact and queue contract

The service emits `question-visual-correctness-artifact.v2` with:

- `content`: bank version, manifest hash, file hashes/counts, and the exact
  materialized count;
- `summary`: processed count, exact-count check, per-status counts,
  runtime/conceptual trace counts, domain counts, and review-queue counts;
- `records`: one redacted evidence record per candidate, containing identifiers,
  hashes, status, engine/experience labels, step count, grounding summaries,
  and safe source provenance;
- `review_queue`: one redacted row for every non-`QUESTION_BOUND_VERIFIED`
  record.

Records and queue rows deliberately do not contain question payloads, answer
keys, expected outputs, solutions, visible/private test cases, or runtime trace
frames. `promotion_allowed` and `trust_transition_performed` are always false.
The artifact is evidence for human review, not a trust promotion.

## Run

From the repository root:

```powershell
$env:PYTHONPATH = "backend"
python -m app.scripts.run_question_visual_correctness `
  --backend-root backend `
  --output docs/research/question_visual_correctness_v2.json
```

The command writes the versioned JSON atomically and prints the output path,
artifact SHA-256, and exact summary counts. Use a separate output path for an
audit run; do not replace source question files with the artifact.

## Evidence from the full-bank run

The full-bank test exercised all 10,000 materialized candidates and produced:

| result | count |
|---|---:|
| runtime-verified question-bound traces | 4,421 |
| conceptual explanatory models in review | 3,279 |
| visual input mismatch | 403 |
| visual pattern ungrounded | 1,897 |
| question-bound verified | 4,421 |
| review queue | 5,579 |

These counts describe this audit artifact only. They do not promote any
question and do not imply that conceptual models have runtime evidence.

The binding layer itself returned an available visual experience for all
10,000 materialized questions, spanning 49 deterministic runtime/concept
experience IDs. The strict verifier still distinguishes 4,421 question-bound
runtime traces from conceptual teaching scenes and review blockers.

## Student-facing visual stage

The shared `QuestionExperienceStage` consumes both lanes without collapsing
their evidence boundary. Runtime frames use the existing domain renderer and
returned state. Conceptual models use a deterministic domain storyboard with
distinct station sequences for arrays, formulas, SQL, operating systems,
networking, graph traversal, and reasoning/verbal questions. Each storyboard
is anchored to the visible question statement and any released input/schema
context; it does not invent an execution state or an answer.

The workspace provides animated step transitions, a clickable trace timeline,
replay, speed controls, and reduced-motion behavior. The full bank remains
trust-gated: visual availability is not correctness or publication evidence.

## Batch 35 evidence

The verifier was re-run after the visual binding inference and deterministic
engine registry were expanded. This is the current artifact summary:

| result | count |
|---|---:|
| processed questions | 10,000 |
| exact-count check | true |
| question-bound runtime-verified traces | 4,547 |
| conceptual explanatory models in review | 5,453 |
| visual input mismatch | 0 |
| visual pattern ungrounded | 0 |
| visual experience IDs | 83 |
| visible visual steps | 35,967 |

The 35,967 steps exceed the requested 12,000 visual-state minimum across the
10,000-question bank. They are not 12,000 separate engines and do not imply
that conceptual models have runtime evidence. The runtime lane uses returned
deterministic state; the conceptual lane remains clearly labeled and requires
content review before publication. No question was promoted and release
eligibility remains 0.

## Batch 36 — interactive learning contract

The shared question workspace now sends only user-edited visible inputs back
through the existing question-visualization endpoint for a fresh deterministic
trace. Array, target, and window-size controls are bounded client-side and the
server remains authoritative; the controls never alter grading or expose hidden
tests. Conceptual storyboards carry family-specific safe controls and
prediction checkpoints, but retain `runtime_execution: false` and
`evidence_boundary: conceptual_only`.

The new engine aliases reuse canonical models for power cycles, ratio/weighted
average/series, scheduler timelines, transaction visibility, and packet
segmentation. This extends the served experience without creating a second
engine registry or a second question bank.

## Batch 37 — grounded story aliases and private prediction

The resolver now recognizes 30 additional placement-facing story IDs through
the existing deterministic engines for DSA, aptitude, SQL, reasoning, DBMS and
pseudocode. These aliases are not defaults: every declared input must be
present in the released visible payload or the request fails closed. Malformed
inputs are rejected, provenance remains tied to the canonical engine, and
verbal-story records remain unsupported rather than receiving a fabricated
runtime trace.

The conceptual visual stage now includes an optional local prediction note and
choice prompt at each conceptual checkpoint. It is explicitly private to the
current component, is not sent to the server, is not answer validation, and
cannot change mastery. Runtime evidence boundaries remain unchanged.

The full-bank verifier was rerun after the alias changes:

| result | count |
|---|---:|
| processed questions | 10,000 |
| exact-count check | true |
| question-bound runtime-verified traces | 4,547 |
| conceptual explanatory models in review | 5,453 |
| visual input mismatch | 0 |
| visual pattern ungrounded | 0 |
| visible visual steps | 35,967 |

The count did not increase because the selected story records did not provide
all required safe inputs for the new canonical engines. They remain useful
conceptual experiences and are not converted to runtime traces by guessing
inputs. Release eligibility remains 0.
