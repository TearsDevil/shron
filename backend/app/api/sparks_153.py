"""Authenticated Five Sparks actions. No client time, quantities or odds."""
from datetime import datetime, timezone
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.hut import Database, UserId, load_character, snapshot_for
from app.domains.hut.service import publish_resident, resident_location
from app.domains.world import chronicle158, life153, sparks153
from app.models.game import Item

router = APIRouter(prefix="/sparks153", tags=["Пять искр"])


class Action(BaseModel):
    revision: int = Field(strict=True, ge=0)
    action: Literal["hearth", "gather", "help", "prepare", "resurrect", "ritual4", "ritual5"]


async def charge_ritual(db, char, cost):
    rows = (await db.scalars(select(Item).where(
        Item.owner_char_id == char.id, Item.hut_id == char.hut_id,
        Item.template_code.in_(cost), Item.equipped_slot.is_(None), Item.quantity > 0,
    ).order_by(Item.id).with_for_update())).all()
    for code, needed in cost.items():
        if sum(item.quantity for item in rows if item.template_code == code) < needed:
            raise HTTPException(409, "Не хватает материалов для обряда")
    for item in rows:
        take = min(cost.get(item.template_code, 0), item.quantity)
        if take:
            cost[item.template_code] -= take
            item.quantity -= take
            if not item.quantity:
                await db.delete(item)


@router.post("/action")
async def action(body: Action, response: Response, user_id: UUID = UserId, db: AsyncSession = Database):
    response.headers["Cache-Control"] = "private, no-store"
    if not life153.enabled():
        raise HTTPException(409, "Пять искр временно недоступны")
    char = await load_character(db, user_id, lock=True,allow_sleep251=True)
    raw = char.narrative or {}
    # Legacy or external defeat cannot trap a spirit behind an obsolete bed
    # marker. A living sleeper still cannot transact a rite or spirit action.
    if not life153.spirit(raw):
        from app.domains.world import fate201
        fate201.require_awake251(char)
    room, at_home, _ = resident_location(char)
    if not at_home or room != "izba" or char.onboarding_step < 5:
        raise HTTPException(409, "Обряд доступен в общем срубе у очага")
    now = life153.now()
    if body.revision != sparks153.public(raw, now=now)["commandRev"]:
        return {"snapshot": await snapshot_for(db, char), "applied": False, "reason": "stale", "note": ""}
    if body.action == "resurrect":
        updated, result = sparks153.resurrect(raw, now=now)
        text = "Очаг вернул тебя к живым · одна искра."
    elif body.action.startswith("ritual"):
        target = int(body.action[-1])
        updated, result = sparks153.ritual(raw, now=now, target=target)
        if result["applied"]:
            await charge_ritual(db, char, sparks153.ritual_cost(target))
        text = f"Обряд возвращения · искр: {target}."
    else:
        updated, result = sparks153.spirit_action(raw, now=now, action=body.action)
        text = "Дух помог очагу. Время возвращения приблизилось."
    if result["applied"]:
        if body.action == "resurrect":
            updated.pop("recover_until", None)
            from app.domains.world import survival, state223
            state223.reset_anchor(updated, now)
            survival.interrupt_bed_sleep(updated)
            char.hp = max(char.hp, max(1, char.max_hp // 3))
            char.stamina = max(char.stamina, max(1, char.max_stamina // 3))
            # Command revisions increment only on genuinely accepted commands.
            await chronicle158.record(db, "return", [char], f"return:{char.id}:{body.revision}",
                                      landmark="return")
        if body.action == "resurrect" or body.action.startswith("ritual"):
            char.biography_log = [*(char.biography_log or ()),
                {"ts": datetime.fromtimestamp(now, timezone.utc).isoformat(), "text": text}]
        char.narrative = updated
        await db.commit()
        await publish_resident(db, char)
    return {"snapshot": await snapshot_for(db, char), "applied": result["applied"],
            "reason": result["reason"], "note": text if result["applied"] else ""}
