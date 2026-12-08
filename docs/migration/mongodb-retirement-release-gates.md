# MongoDB retirement and landing consolidation — release gates

Baseline: 9fbbc6434739518b03329ee8fa84d170b52fc042 (main, source audit). Supabase PostgreSQL remains the sole authoritative persistence database. MongoDB is the database being retired. This branch does not certify production readiness.

| Before | Canonical destination | Remaining proof |
|---|---|---|
| Public landing on alternate routes/catalog | LaunchLanding.tsx | Guest/authenticated entry, mobile nav, demo and legal links |
| Home.tsx | Existing authenticated /home and /hub | Preserve; not a duplicate public landing |
| Local MongoDB Compose service / old env | Local PostgreSQL 16, SUPABASE_DB_URL | Fresh isolated startup, writes after restart |
| Users, billing, career, community | Existing PostgreSQL repositories | Ownership, CRUD parity, payment idempotency |
| Aptitude, OA, interviews, bookings | Existing PostgreSQL assessment services | Start, answer, submit, history, scoring, ownership |
| Learning, SRS, repairs, rewards | Existing PostgreSQL learning/gamification services | Evidence and reward reconciliation, restart durability |
| Mongo compatibility symbols and tests | Isolated PostgreSQL fixtures | Migrate all callers without weakening assertions |
| Historical migration reader | Retain until cutover reconciled | Backups, dry-run, source-to-target counts |

Known legacy test/script references include test_auth.py, test_e2e_core_loop.py, test_e2e_learner_journey.py, test_student_evidence.py, test_oa_repair_loop_evidence.py, test_srs_schedule_integrity.py, scripts/verify_runtime_journey.py, scripts/student_simulation.py and Makefile. Search is not exhaustive. Landing.test.tsx and verify_world_governance.py still reference the old Landing.tsx; preserve until tests and governance checks are migrated and the redesigned flow verified. Do not silently reinterpret the governance script's 12-world check as a product decision.

## Verification gates (not run)

1. Confirm source database inventory, backup availability and restore rehearsal.
2. Use disposable PostgreSQL or dedicated staging Supabase; apply versioned schema. Never run old database-drop helpers against shared or production databases.
3. Run Mongo runtime absence tests; verify route registration, including skipped router imports. Migrate old test fixtures to PostgreSQL without bypassing failures.
4. Run frontend typecheck/build, route and browser tests, and Compose readiness checks.
5. Execute signup → onboarding → journey → lesson → failure → hint → repair → mastery → unlock → SRS → practice → mock OA → repair → retest → AI interview → readiness. Assert real responses and persisted rows after restart. Test billing in sandbox, including invalid signatures and duplicate delivery.
6. Reconcile identities, counts, ownership and reward ledgers against historical data if present. Require zero unaccounted data loss.
7. Remove legacy landing only when imports/tests/governance checks are resolved. Retire migration-only tooling only after data reconciliation and retention approval.

## Rollback

Revert branch commits if the frontend or local stack regresses. Changing Compose does not delete the former MongoDB volume; do not prune it. Keep verified backups and previous deployment commit, and account for writes made after cutover. No automatic rollback across divergent live databases. See mongodb-postgres-cutover.md and mongodb-postgres-rollback.md.

## Local usage

Use docker compose up --build for the local development stack. PostgreSQL is exposed on loopback port 5432; change the host port if occupied. Keep POSTGRES_PASSWORD URL-safe for the connection string. This is not a production deployment recipe.
