"""Add sparse per-character bestiary observations without save backfill."""

from alembic import op

revision = "0004_bestiary084"
down_revision = "0003_last_hearth"


def upgrade():
    op.execute("ALTER TABLE characters ADD COLUMN IF NOT EXISTS bestiary084 JSONB")


def downgrade():
    # Keep observations intact on rollback; prior binaries ignore the new column.
    pass
