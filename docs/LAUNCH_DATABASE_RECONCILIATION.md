# Launch database reconciliation (2026-12-06)

The existing Supabase project contains legacy application data. Do not reset it or run all Alembic revisions blindly against it.

Verified live changes:
- Supabase history 20261206112821: launch_durable_learning_and_identity_guards (SQL retained in this directory; replay guards added for recovery).
- Supabase history 20261206112835: question_release_metadata_launch, equivalent to repository migration 20261203230000_question_release_metadata.sql. It was applied through the management connector under the later timestamp. Do not apply the original a second time to this database; its CHECK constraints already exist. Reconcile history explicitly before adopting a CLI db push workflow.
- Legacy public.supabase_migrations contains ten historical entries. Existing question_encounters and bkt_observations and idempotency indexes were already present. No alembic_version table was present. Do not stamp Alembic head until every revision has been independently reconciled.
- 27 users and 17 learning evidence rows preserved; no release promotion. Three new RLS-protected learning tables; public RPC permission removed from rls_auto_enable(); Google ID unique index added.

Deployment:
- Session pooler, port 5432, TLS; SUPABASE_DB_URL is server-only. Rotate any exposed database password.
- Keep native Supabase Auth and Edge Functions out of the current FastAPI-owned auth/evidence path.
- GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, GOOGLE_REDIRECT_URI on Render; first CORS_ORIGINS value must equal the Pages origin. The production redirect URI must be that origin followed by /api/v1/auth/google/callback. Register exactly the same URI with Google Cloud. Only enable VITE_GOOGLE_AUTH_ENABLED=true after configuration and live smoke testing.
- Existing password accounts cannot be silently linked by email. Use password login. An explicit authenticated linking flow is future work.
- Run live signup/login, cookie refresh, onboarding, lesson persistence, and Google callback tests before public deployment. CI failures remain launch blockers.
