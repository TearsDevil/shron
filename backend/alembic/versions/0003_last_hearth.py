"""Keep the personal chapter on its owner, with no rewrite of existing saves."""
from alembic import op

revision = "0003_last_hearth"
down_revision = "0002_character_gender_appearance"


def upgrade():
    op.execute("ALTER TABLE characters ADD COLUMN IF NOT EXISTS narrative JSONB")


def downgrade():
    # Preserve saves on a downgrade. Re-upgrade reuses the column.
    pass
