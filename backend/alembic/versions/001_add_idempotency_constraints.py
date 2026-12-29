"""Add idempotency unique constraints to learning_attempts and xp_event_ledger.

Revision: 001_add_idempotency_constraints
Revises: 
Create Date: 2026-11-29

Adds partial unique indexes on (user_id, idempotency_key) where idempotency_key IS NOT NULL
for both learning_attempts and xp_event_ledger tables, enforcing database-level
idempotency for client retries and concurrent submissions.
"""

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "001_add_idempotency_constraints"
down_revision = "000_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # The ORM metadata already creates these indexes in fresh development
    # databases.  IF NOT EXISTS keeps an interrupted/bootstrap migration
    # recoverable when the index exists but alembic_version does not yet record
    # this revision.  The predicate is part of the idempotency contract.
    op.execute(sa.text(
        'CREATE UNIQUE INDEX IF NOT EXISTS "uq_learning_attempt_idempotency" '
        'ON "learning_attempts" ("user_id", "idempotency_key") '
        'WHERE idempotency_key IS NOT NULL'
    ))
    op.execute(sa.text(
        'CREATE UNIQUE INDEX IF NOT EXISTS "uq_xp_event_ledger_idempotency" '
        'ON "xp_event_ledger" ("user_id", "idempotency_key") '
        'WHERE idempotency_key IS NOT NULL'
    ))


def downgrade() -> None:
    op.execute(sa.text('DROP INDEX IF EXISTS "uq_learning_attempt_idempotency"'))
    op.execute(sa.text('DROP INDEX IF EXISTS "uq_xp_event_ledger_idempotency"'))
