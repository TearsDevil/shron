from __future__ import annotations

import enum
import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class HutPhase(str, enum.Enum):
    DAY = "DAY"
    NIGHT = "NIGHT"


class CharacterStatus(str, enum.Enum):
    IDLE = "IDLE"
    CRAFTING = "CRAFTING"
    EXPEDITION = "EXPEDITION"
    TUNNEL_NIGHT = "TUNNEL_NIGHT"
    RAID = "RAID"
    INFIRMARY = "INFIRMARY"


class NightDuty(str, enum.Enum):
    DOOR_TRAPS = "DOOR_TRAPS"
    WATCH_GUARD = "WATCH_GUARD"
    HEARTH_MEDIC = "HEARTH_MEDIC"
    SLEEP = "SLEEP"


class ItemCategory(str, enum.Enum):
    RESOURCE = "RESOURCE"
    WEAPON = "WEAPON"
    ARMOR = "ARMOR"
    TOOL = "TOOL"
    CONSUMABLE = "CONSUMABLE"
    RIDDLE = "RIDDLE"
    QUEST = "QUEST"


class ItemRarity(str, enum.Enum):
    TRASH = "TRASH"
    COMMON = "COMMON"
    FINE = "FINE"
    ENCHANTED = "ENCHANTED"
    MYTHIC = "MYTHIC"


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tg_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True, nullable=False)
    username: Mapped[str | None] = mapped_column(String(64), nullable=True)
    first_name: Mapped[str] = mapped_column(String(128), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    character: Mapped[Character | None] = relationship(back_populates="user", uselist=False)


class Hut(Base):
    __tablename__ = "huts"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    phase: Mapped[HutPhase] = mapped_column(Enum(HutPhase, name="hut_phase_enum"), default=HutPhase.DAY)
    day_number: Mapped[int] = mapped_column(Integer, default=1)
    season_chapter: Mapped[int] = mapped_column(Integer, default=1)
    door_hp: Mapped[int] = mapped_column(Integer, default=100)
    door_max_hp: Mapped[int] = mapped_column(Integer, default=250)
    tunnel_level: Mapped[int] = mapped_column(Integer, default=0)
    shared_storage: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    peddler_stock: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    world_flags: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    rooms: Mapped[list[HutRoom]] = relationship(back_populates="hut", cascade="all, delete-orphan")
    characters: Mapped[list[Character]] = relationship(back_populates="hut")
    items: Mapped[list[Item]] = relationship(back_populates="hut", cascade="all, delete-orphan")


class HutRoom(Base):
    __tablename__ = "hut_rooms"
    __table_args__ = (UniqueConstraint("hut_id", "room_code", name="uq_hut_room_code"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    hut_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("huts.id", ondelete="CASCADE"), index=True)
    room_code: Mapped[str] = mapped_column(String(32), nullable=False)
    is_unlocked: Mapped[bool] = mapped_column(Boolean, default=False)
    unlock_progress: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    stations: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)

    hut: Mapped[Hut] = relationship(back_populates="rooms")


class Character(Base):
    __tablename__ = "characters"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    hut_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("huts.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    avatar_variant: Mapped[int] = mapped_column(Integer, default=1)
    room_location: Mapped[str] = mapped_column(String(32), default="izba")
    pos_x: Mapped[float] = mapped_column(Float, default=0.42)
    pos_y: Mapped[float] = mapped_column(Float, default=0.34)
    hp: Mapped[int] = mapped_column(Integer, default=100)
    max_hp: Mapped[int] = mapped_column(Integer, default=100)
    stamina: Mapped[int] = mapped_column(Integer, default=100)
    max_stamina: Mapped[int] = mapped_column(Integer, default=100)
    has_chill: Mapped[bool] = mapped_column(Boolean, default=True)
    status: Mapped[CharacterStatus] = mapped_column(Enum(CharacterStatus, name="character_status_enum"), default=CharacterStatus.IDLE)
    night_duty: Mapped[NightDuty] = mapped_column(Enum(NightDuty, name="night_duty_enum"), default=NightDuty.SLEEP)
    skills: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    traits: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    unlocked_recipes: Mapped[list[Any]] = mapped_column(JSONB, default=list)
    onboarding_step: Mapped[int] = mapped_column(Integer, default=0)
    expedition_ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    biography_log: Mapped[list[Any]] = mapped_column(JSONB, default=list)

    user: Mapped[User] = relationship(back_populates="character")
    hut: Mapped[Hut] = relationship(back_populates="characters")
    items: Mapped[list[Item]] = relationship(back_populates="owner", cascade="all, delete-orphan")


class Item(Base):
    __tablename__ = "items"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    owner_char_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("characters.id", ondelete="CASCADE"), index=True, nullable=True)
    hut_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("huts.id", ondelete="CASCADE"), index=True)
    template_code: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    category: Mapped[ItemCategory] = mapped_column(Enum(ItemCategory, name="item_category_enum"), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, default=1)
    equipped_slot: Mapped[str | None] = mapped_column(String(32), nullable=True)
    durability: Mapped[int] = mapped_column(Integer, default=100)
    max_durability: Mapped[int] = mapped_column(Integer, default=100)
    quality_score: Mapped[int] = mapped_column(Integer, default=50)
    rarity: Mapped[ItemRarity] = mapped_column(Enum(ItemRarity, name="item_rarity_enum"), default=ItemRarity.COMMON)
    genetics: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)

    owner: Mapped[Character | None] = relationship(back_populates="items")
    hut: Mapped[Hut] = relationship(back_populates="items")
