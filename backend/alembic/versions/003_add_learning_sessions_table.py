"""Add learning_sessions table for durable session persistence.

Revision: 003_add_learning_sessions_table
Revises: 002_add_encounter_bkt_tables
Create Date: 2026-12-02

Adds:
- learning_sessions table: durable per-user-per-lesson session state
  - session_id (PK, UUID)
  - user_id (FK to users)
  - lesson_id (string)
  - content_version (string)
  - current_step_index (integer)
  - state (string - presenting/acting/submitting/feedback/transitioning/completed/error/offline)
  - step_results (JSONB)
  - submissions (JSONB array)
  - hints_used (JSONB)
  - simulation_states (JSONB)
  - max_retries_per_step (integer)
  - completed (boolean)
  - completed_at (timestamp)
  - created_at, updated_at (timestamps)
- Unique constraint on (user_id, lesson_id) for active sessions
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = "003_add_learning_sessions_table"
down_revision = "002_add_encounter_bkt_tables"
branch_labels = None
depends_on = None


def upgrade() -> None:
    if not sa.inspect(op.get_bind()).has_table("learning_sessions"):
        op.create_table(
            "learning_sessions",
            sa.Column(
                "id",
                postgresql.UUID(as_uuid=True),
                server_default=sa.text("gen_random_uuid()"),
                nullable=False,
            ),
            sa.Column(
                "user_id",
                postgresql.UUID(as_uuid=True),
                sa.ForeignKey("users.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column(
                "lesson_id",
                sa.String(length=255),
                nullable=False,
                index=True,
            ),
            sa.Column(
                "content_version",
                sa.String(length=100),
                nullable=False,
                server_default="1.0",
            ),
            sa.Column(
                "current_step_index",
                sa.Integer(),
                nullable=False,
                server_default="0",
            ),
            sa.Column(
                "state",
                sa.String(length=50),
                nullable=False,
                server_default="presenting",
            ),
            sa.Column(
                "step_results",
                postgresql.JSONB(astext_type=sa.Text()),
                nullable=False,
                server_default=sa.text("'{}'::jsonb"),
            ),
            sa.Column(
                "submissions",
                postgresql.JSONB(astext_type=sa.Text()),
                nullable=False,
                server_default=sa.text("'[]'::jsonb"),
            ),
            sa.Column(
                "hints_used",
                postgresql.JSONB(astext_type=sa.Text()),
                nullable=False,
                server_default=sa.text("'{}'::jsonb"),
            ),
            sa.Column(
                "simulation_states",
                postgresql.JSONB(astext_type=sa.Text()),
                nullable=False,
                server_default=sa.text("'{}'::jsonb"),
            ),
            sa.Column(
                "max_retries_per_step",
                sa.Integer(),
                nullable=False,
                server_default="3",
            ),
            sa.Column(
                "completed",
                sa.Boolean(),
                nullable=False,
                server_default=sa.text("false"),
            ),
            sa.Column(
                "completed_at",
                sa.DateTime(timezone=True),
                nullable=True,
            ),
            sa.Column(
                "created_at",
                sa.DateTime(timezone=True),
                server_default=sa.text("now()"),
                nullable=False,
            ),
            sa.Column(
                "updated_at",
                sa.DateTime(timezone=True),
                server_default=sa.text("now()"),
                nullable=False,
            ),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint(
                "user_id",
                "lesson_id",
                name="uq_learning_session_user_lesson",
            ),
        )


def downgrade() -> None:
    if sa.inspect(op.get_bind()).has_table("learning_sessions"):
        op.drop_table("learning_sessions")
