"""initial schema for skhron

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-08
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tg_id", sa.BigInteger(), nullable=False),
        sa.Column("username", sa.String(length=64), nullable=True),
        sa.Column("first_name", sa.String(length=128), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_users_tg_id", "users", ["tg_id"], unique=True)

    op.create_table(
        "huts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("phase", sa.Enum("DAY", "NIGHT", name="hut_phase_enum"), nullable=False),
        sa.Column("day_number", sa.Integer(), nullable=False),
        sa.Column("season_chapter", sa.Integer(), nullable=False),
        sa.Column("door_hp", sa.Integer(), nullable=False),
        sa.Column("door_max_hp", sa.Integer(), nullable=False),
        sa.Column("tunnel_level", sa.Integer(), nullable=False),
        sa.Column("shared_storage", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("peddler_stock", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("world_flags", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "hut_rooms",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("hut_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("huts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("room_code", sa.String(length=32), nullable=False),
        sa.Column("is_unlocked", sa.Boolean(), nullable=False),
        sa.Column("unlock_progress", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("stations", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.UniqueConstraint("hut_id", "room_code", name="uq_hut_room_code"),
    )
    op.create_index("ix_hut_rooms_hut_id", "hut_rooms", ["hut_id"])

    op.create_table(
        "characters",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("hut_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("huts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(length=64), nullable=False),
        sa.Column("avatar_variant", sa.Integer(), nullable=False),
        sa.Column("room_location", sa.String(length=32), nullable=False),
        sa.Column("pos_x", sa.Float(), nullable=False),
        sa.Column("pos_y", sa.Float(), nullable=False),
        sa.Column("hp", sa.Integer(), nullable=False),
        sa.Column("max_hp", sa.Integer(), nullable=False),
        sa.Column("stamina", sa.Integer(), nullable=False),
        sa.Column("max_stamina", sa.Integer(), nullable=False),
        sa.Column("has_chill", sa.Boolean(), nullable=False),
        sa.Column("status", sa.Enum("IDLE", "CRAFTING", "EXPEDITION", "TUNNEL_NIGHT", "RAID", "INFIRMARY", name="character_status_enum"), nullable=False),
        sa.Column("night_duty", sa.Enum("DOOR_TRAPS", "WATCH_GUARD", "HEARTH_MEDIC", "SLEEP", name="night_duty_enum"), nullable=False),
        sa.Column("skills", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("traits", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("unlocked_recipes", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("onboarding_step", sa.Integer(), nullable=False),
        sa.Column("expedition_ends_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("biography_log", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    )
    op.create_index("ix_characters_hut_id", "characters", ["hut_id"])

    op.create_table(
        "items",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("owner_char_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("characters.id", ondelete="CASCADE"), nullable=True),
        sa.Column("hut_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("huts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("template_code", sa.String(length=64), nullable=False),
        sa.Column("category", sa.Enum("RESOURCE", "WEAPON", "ARMOR", "TOOL", "CONSUMABLE", "RIDDLE", "QUEST", name="item_category_enum"), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("equipped_slot", sa.String(length=32), nullable=True),
        sa.Column("durability", sa.Integer(), nullable=False),
        sa.Column("max_durability", sa.Integer(), nullable=False),
        sa.Column("quality_score", sa.Integer(), nullable=False),
        sa.Column("rarity", sa.Enum("TRASH", "COMMON", "FINE", "ENCHANTED", "MYTHIC", name="item_rarity_enum"), nullable=False),
        sa.Column("genetics", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    )
    op.create_index("ix_items_owner_char_id", "items", ["owner_char_id"])
    op.create_index("ix_items_hut_id", "items", ["hut_id"])
    op.create_index("ix_items_template_code", "items", ["template_code"])


def downgrade() -> None:
    op.drop_table("items")
    op.drop_table("characters")
    op.drop_table("hut_rooms")
    op.drop_table("huts")
    op.drop_table("users")
