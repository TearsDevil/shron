"""add gender, appearance and customization_completed to characters
Revision ID: 0002_character_gender_appearance
Revises: 0001_initial_schema
Create Date: 2026-12-11
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
revision: str = "0002_character_gender_appearance"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None
def upgrade() -> None:
    gender_enum = postgresql.ENUM("MALE", "FEMALE", name="character_gender_enum", create_type=False)
    gender_enum.create(op.get_bind(), checkfirst=True)
    op.add_column(
        "characters",
        sa.Column("gender", gender_enum, server_default="MALE", nullable=False),
    )
    op.add_column(
        "characters",
        sa.Column(
            "appearance",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text(
                "'{\"customized\": false, \"hairstyle\": \"cropped\", \"clothing\": \"peasant_linen\", \"headgear\": \"none\"}'::jsonb"
            ),
            nullable=False,
        ),
    )
    op.add_column(
        "characters",
        sa.Column(
            "customization_completed",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
    )
def downgrade() -> None:
    op.drop_column("characters", "customization_completed")
    op.drop_column("characters", "appearance")
    op.drop_column("characters", "gender")
    postgresql.ENUM("MALE", "FEMALE", name="character_gender_enum").drop(op.get_bind(), checkfirst=True)
