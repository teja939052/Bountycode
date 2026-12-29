"""Add question_encounters and bkt_observations tables with uniqueness constraints.

Revision: 002_add_encounter_bkt_tables
Revises: 001_add_idempotency_constraints
Create Date: 2026-11-29

Adds:
- question_encounters table: one encounter per (user_id, assessment_session_id, question_id)
- bkt_observations table: one BKT observation per (user_id, encounter_id)
- assessment_session_id and encounter_id columns on learning_attempts
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = "002_add_encounter_bkt_tables"
down_revision = "001_add_idempotency_constraints"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    learning_attempt_columns = {
        column["name"] for column in inspector.get_columns("learning_attempts")
    }

    # Add assessment_session_id and encounter_id columns to learning_attempts
    if "assessment_session_id" not in learning_attempt_columns:
        op.add_column(
            "learning_attempts",
            sa.Column(
                "assessment_session_id",
                postgresql.UUID(as_uuid=True),
                nullable=True,
                index=True,
            ),
        )
    if "encounter_id" not in learning_attempt_columns:
        op.add_column(
            "learning_attempts",
            sa.Column(
                "encounter_id",
                postgresql.UUID(as_uuid=True),
                nullable=True,
                index=True,
            ),
        )

    # Create question_encounters table
    if not inspector.has_table("question_encounters"):
        op.create_table(
            "question_encounters",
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
                "assessment_session_id",
                postgresql.UUID(as_uuid=True),
                nullable=False,
                index=True,
            ),
            sa.Column(
                "question_id",
                sa.String(length=255),
                nullable=False,
                index=True,
            ),
            sa.Column(
                "created_at",
                sa.DateTime(timezone=True),
                server_default=sa.text("now()"),
                nullable=False,
            ),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint(
                "user_id",
                "assessment_session_id",
                "question_id",
                name="uq_question_encounter",
            ),
        )

    # Create bkt_observations table
    if not inspector.has_table("bkt_observations"):
        op.create_table(
            "bkt_observations",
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
                "encounter_id",
                postgresql.UUID(as_uuid=True),
                sa.ForeignKey("question_encounters.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column(
                "skill_id",
                postgresql.UUID(as_uuid=True),
                sa.ForeignKey("skills.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column(
                "score",
                sa.Integer(),
                nullable=False,
            ),
            sa.Column(
                "mastery_level",
                sa.String(length=50),
                nullable=False,
            ),
            sa.Column(
                "evidence_count",
                sa.Integer(),
                default=0,
                nullable=False,
            ),
            sa.Column(
                "score_at_snapshot",
                sa.Integer(),
                default=0,
                nullable=False,
            ),
            sa.Column(
                "created_at",
                sa.DateTime(timezone=True),
                server_default=sa.text("now()"),
                nullable=False,
            ),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint(
                "user_id",
                "encounter_id",
                name="uq_bkt_observation",
            ),
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if inspector.has_table("bkt_observations"):
        op.drop_table("bkt_observations")
    if inspector.has_table("question_encounters"):
        op.drop_table("question_encounters")
    columns = {column["name"] for column in inspector.get_columns("learning_attempts")}
    if "encounter_id" in columns:
        op.drop_column("learning_attempts", "encounter_id")
    if "assessment_session_id" in columns:
        op.drop_column("learning_attempts", "assessment_session_id")
