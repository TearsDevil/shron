"""Explicitly gated test route; ordinary combat and quests stay untouched."""
from collections import Counter
import ipaddress
import re
from typing import Literal
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.hut import Database, UserId, load_character
from app.core.config import settings
from app.domains.combat.appearance_120 import combat_appearance
from app.domains.combat import gear_062, sandbox_061 as combat, supplies_062
from app.domains.combat.enemies_063 import EnemyProfile
from app.models.game import Item


def require_sandbox():
    if not settings.enable_combat_061 or settings.app_env.lower() not in {"development", "test"}:
        raise HTTPException(404, "Не найдено")


router = APIRouter(prefix="/v061/combat", tags=["Учебный тактический бой"],
                   dependencies=[Depends(require_sandbox)], include_in_schema=False)


class Command(BaseModel):
    model_config = ConfigDict(extra="forbid")
    revision: int = Field(ge=0, strict=True)
    action: Literal["start", "attack", "heavy", "guard", "dodge", "tonic", "retreat", "use"]
    enemyProfile: EnemyProfile | None = None
    itemIds: list[uuid.UUID] = Field(default_factory=list, max_length=3)
    itemId: uuid.UUID | None = None


def inventory_enabled(db):
    if not (settings.enable_combat_062_inventory and settings.enable_combat_061
            and settings.app_env.lower() in {"development", "test"}):
        return False
    # Check the actual session binding (including dependency overrides in tests).
    # No local port-forward to a normally named production database can opt in.
    url = db.get_bind().url
    if url.drivername != "postgresql+asyncpg" or not re.fullmatch(r"shron_combat062(?:_[a-z0-9_]+)?", url.database or ""):
        return False
    try:
        # Explicit loopback IPs: no DNS aliases, sockets, or wildcard hosts.
        return ipaddress.ip_address(url.host or "").is_loopback and not url.query
    except ValueError:
        return False


async def owned(db, char_id, *, ids=None, lock=False):
    query = select(Item).where(Item.owner_char_id == char_id).order_by(Item.id)
    if ids is not None:
        query = query.where(Item.id.in_(ids))
    if lock:
        query = query.with_for_update()
    return (await db.scalars(query)).all()


async def display(db, char, state, *, items=None):
    char_id = char.id
    result = combat.view(state)
    active = state["status"] == "active"
    enabled = inventory_enabled(db) and (not active or state.get("rules") == 62)
    result.update(inventoryEnabled=enabled, supplies=[], hero=combat_appearance(char))
    if not active:
        items = items if items is not None else await owned(db, char_id)
        planned = combat.initial(gear_062.build_loadout(items))
        result["preparedLoadout"] = gear_062.show(planned["loadout"], planned["condition"])
        result["loadout"] = result["preparedLoadout"]
    if not enabled:
        return result
    selected = state.get("selectedSupplies", {})
    # If selected stock was removed outside the arena, never offer a stale charge.
    choices = items if items is not None else await owned(db, char_id, ids=[uuid.UUID(i) for i in selected])
    for item in choices:
        selected_qty = min(item.quantity, selected.get(str(item.id), 0)) if active else 0
        if not supplies_062.candidate(item) or (active and selected_qty < 1):
            continue
        row = supplies_062.describe(item, selected_qty)
        if active and (reason := supplies_062.reason(state, item.template_code)):
            row.update(enabled=False, reason=reason)
        result["supplies"].append(row)
    return result


@router.get("")
async def snapshot(user_id: uuid.UUID = UserId, db: AsyncSession = Database):
    char = await load_character(db, user_id)
    state = (char.narrative or {}).get(combat.KEY)
    if not state:
        items = await owned(db, char.id)
        return await display(db, char, combat.initial(gear_062.build_loadout(items)), items=items)
    return await display(db, char, state)


@router.post("/command")
async def command(body: Command, user_id: uuid.UUID = UserId, db: AsyncSession = Database):
    # Same lock order as normal inventory actions: character, then owned items.
    # No writes to ordinary equipment durability, profile HP or quest state.
    char = await load_character(db, user_id, lock=True)
    raw = char.narrative or {}
    current = raw.get(combat.KEY) or combat.initial()
    if body.revision < current["revision"]:
        return {**(await display(db, char, current)), "commandApplied": False}
    if body.revision != current["revision"]:
        raise HTTPException(409, "Сверь состояние боя")
    if body.action != "start" and (body.enemyProfile is not None or body.itemIds):
        raise HTTPException(409, "Манеру боя и припасы выбирают до старта")
    if (body.action == "use") != (body.itemId is not None):
        raise HTTPException(409, "Укажи один выбранный припас")

    loadout = None
    selected = {}
    item = None
    if body.action == "start":
        from app.domains.world import life153
        life153.ensure_alive(raw)
    if body.action == "start" and combat.reason(current, "start") is None:
        startup_items = await owned(db, char.id)
        loadout = gear_062.build_loadout(startup_items)
        if body.itemIds:
            if not inventory_enabled(db):
                raise HTTPException(409, "Настоящие припасы доступны только в локальной тестовой базе")
            allowed = {i.id: i for i in startup_items if supplies_062.candidate(i)}
            for item_id, qty in Counter(body.itemIds).items():
                if item_id not in allowed or qty > allowed[item_id].quantity:
                    raise HTTPException(409, "Припаса нет в твоей сумке")
                selected[str(item_id)] = qty
    elif body.action == "use":
        if not inventory_enabled(db):
            raise HTTPException(409, "Настоящие припасы доступны только в локальной тестовой базе")
        if current.get("rules") != 62 or current["status"] != "active" or not current.get("selectedSupplies", {}).get(str(body.itemId)):
            raise HTTPException(409, "Этот припас не взят в бой")
        rows = await owned(db, char.id, ids=[body.itemId], lock=True)
        item = rows[0] if rows else None
        if not item or not supplies_062.candidate(item):
            raise HTTPException(409, "Припаса нет в твоей сумке")

    try:
        nxt = combat.advance(current, body.action, loadout, body.enemyProfile or "pressure",
                             consumable=item.template_code if item else None,
                             debit={"before": item.quantity, "after": item.quantity - 1} if item else None)
    except combat.InvalidAction as error:
        raise HTTPException(409, str(error)) from error
    if body.action == "start":
        nxt["selectedSupplies"] = selected
    if item is not None:
        nxt["selectedSupplies"][str(item.id)] -= 1
        item.quantity -= 1
        if item.quantity == 0:
            await db.delete(item)
    char.narrative = {**raw, combat.KEY: nxt}
    await db.commit()
    return {**(await display(db, char, nxt)), "commandApplied": True}
