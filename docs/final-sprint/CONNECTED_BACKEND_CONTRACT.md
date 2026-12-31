# Connected backend contract — first integration slice

Branch: `codex/final-jagadeesh`; PRD v1.6. This is an additive implementation contract for Bhanu, not a new product specification or release approval. No migrations or new engine owners in this batch.

## Owners and authoritative paths

| Responsibility | Existing code owner | Persistence / boundary |
|---|---|---|
| Skill IDs and prerequisites | `skill_taxonomy.graph_skill_id`, `prerequisite_graph`, `curriculum_sequence` | `skills` and canonical skill seed migration; use exact known IDs, not display labels |
| Released content | `lesson_access`, `lesson_release`, `question_store`, `question_release` | Source-hash approvals and `question_metadata`; never use raw reserved questions in public DTOs |
| Formative lessons/practice | `formative_progress`, `released_practice` | Owned `learning_sessions`; no independent evidence |
| Independent assessment | `released_assessment`, `postgres_learning`, `evidence_aggregate` | Owned `learning_sessions`, `question_encounters`, `learning_attempts`, `learner_skill_state`; existing operation-ID replay contract |
| Diagnostic/repair/retest | `cognitive_diagnosis`, `cognitive_repair_runtime`, `cognitive_evidence`, `compiler_repair` | Owned repair mission, protocol session, actual evidence; no inference of mastery from repair completion |
| Retention | `learning_continuity`, `cognitive_checks`, `spaced_repetition` | Owned `review_cards` and accepted cognitive evidence; 7/21/45 policy where applicable |
| Today and Week | `routes/study.py` → `daily_planner` → `candidate_catalog` → `preparation_schedule` / `adaptive_action_planner` | Authenticated user, existing onboarding preferences, owned sessions/reviews/skills; no extra writes |
| Company lens | `routes/company_prep.py` → `company_lens` + same planner snapshot | Configured role scope, released supply and owned evidence; not a verified employer blueprint |
| Compiler | `code_executor`, `compiler_result`, `compiler_diagnostics`, `java_ast_adapter`, `c_family_ast`, isolated judge | Real runtime results; static vs observed distinctions; no private tests in browser |
| OA/interviews | `routes/oa.py`, `routes/company_mocks.py`, `interview_progression`, existing assessment models | Legacy storage/selection contract unresolved; do not claim official evidence |
| Auth/rewards/billing/analytics | `middleware/auth.py`, `postgres_auth`, `postgres_gamification`, `billing`, `founder_analytics` | Existing authenticated/privileged routes and ledger; unchanged this batch |

## Frontend contract

GET `/api/v1/study/today?budget_minutes=30` uses the current authenticated account; existing wrapper `{success,data,source}`, plan fields and mission navigation remain. New additive fields in `data`:

- `preference_revision: number`: persisted preference revision, **not** a universal evidence revision. Existing `revision` remains the daily budget revision and must be used for PUT `/api/v1/study/today/budget`.
- `resume: null | {session_id,skill_id,version,kind:"independent_assessment"}`: oldest resumable, currently released, server-owned check. Use the existing assessment route at the skill destination; GET `/api/v1/questions/assessment/{session_id}` retrieves the exact reservation. POST `/api/v1/questions/assessment/start` with the same skill returns the existing active reservation. On 409 refresh Today; never replace a missing reserved question with a different one.
- `missions[].session_id: string | null`: set for a scheduled resume. `id` is `resume:<session_id>`; `content_id` remains the skill-level assessment destination, not a private question ID. No extra credit or completed minutes for opening/resuming.
- `review_obligations: Array<{skill_id,due_at,status,overdue}>`: earliest owned skill review per canonical skill in the local calendar window. `scheduled_later` means timestamp has not elapsed; `retrieval_available` means the canonical independent catalog has an eligible retention check; `retrieval_unavailable` means it does not. This is a read-only scheduling projection, not proof that a review was fulfilled. Do not hide overdue blocked work or claim a regular check clears it.
- Rest day / insufficient remaining minutes: resume is still present as a voluntary option, but isn't scheduled outside the budget. Future Week days remain forecasts; no reservation or fabricated completion.

GET `/api/v1/company-prep/lens/{company}?role=...` (use existing directory/configured roles; unified needs no role):

- `additional_languages: string[]`: selected additional languages now included along with primary; incompatible language-specific skills excluded from this learner's lens scope.
- `readiness.status = "blueprint_unverified"`, `score = null` remain. New `readiness.coverage` is explicitly **preparation-pattern coverage**, not employer-confirmed readiness. Fields: `basis`, `required_skills`, `skills_with_released_supply`, `skills_without_released_supply`, `independently_observed_skills`, `unassessed_skills`, `demonstrated_skills`, `mastered_skills`, `demonstrated_coverage` (fraction or null when scope empty). Required denominator includes all selected-scope skills, even those without supply. Observed means canonical distinct independent questions >0; demonstrated requires the existing level >=3 gate, mastered level 5. No score from formative views, time, XP or company tags. No hiring probability.

Fixture: `backend/tests/fixtures_connected_today.json` is explicitly synthetic and asserted against the planner test, not released content or a real learner record. Re-fetch after accepted assessment/repair, preference save, or day rollover. Current day boundary still Asia/Kolkata; per-user timezone, universal projection revision, weekly mixed assessment launch and authoritative OA/interview are not delivered in this slice. Never cache authenticated response publicly.

## Integration sequence

1. Render Resume and due/blocked obligations independently of the ordinary planned mission list, preserving rest-day budget.
2. Reuse existing question assessment component; pass the session ID to resume or call the existing start-by-skill endpoint. Do not use client scoring or private question data.
3. Company screen renders independent observed/demonstrated and missing supply counts, without converting them into employer readiness scores.
4. On capability or release error, render blocker and offer already eligible actions; no automatic evidence award.
