"""Create the PostgreSQL baseline from the canonical SQLAlchemy models.

The repository previously contained only incremental migrations. A clean
database therefore failed at revision 001 because the learning tables did not
exist yet. This baseline is intentionally limited to schema creation; all
release metadata and student state still live in PostgreSQL, while question
payloads remain versioned files.
"""

from alembic import op

from app.models import Base


revision = "000_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    Base.metadata.create_all(bind=op.get_bind(), checkfirst=True)


def downgrade() -> None:
    Base.metadata.drop_all(bind=op.get_bind(), checkfirst=True)
