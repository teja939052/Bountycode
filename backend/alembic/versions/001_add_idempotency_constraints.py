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
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = "001_add_idempotency_constraints"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # learning_attempts: unique (user_id, idempotency_key) where idempotency_key IS NOT NULL
    op.create_index(
        "uq_learning_attempt_idempotency",
        "learning_attempts",
        ["user_id", "idempotency_key"],
        unique=True,
        postgresql_where=sa.text("idempotency_key IS NOT NULL"),
    )

    # xp_event_ledger: unique (user_id, idempotency_key) where idempotency_key IS NOT NULL
    op.create_index(
        "uq_xp_event_ledger_idempotency",
        "xp_event_ledger",
        ["user_id", "idempotency_key"],
        unique=True,
        postgresql_where=sa.text("idempotency_key IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_index("uq_learning_attempt_idempotency", table_name="learning_attempts")
    op.drop_index("uq_xp_event_ledger_idempotency", table_name="xp_event_ledger")
