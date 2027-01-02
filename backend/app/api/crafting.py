from __future__ import annotations

from app.domains.world import grave173
import uuid
from typing import Any, Literal
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.domains.auth.telegram import get_current_user_id
from app.core.game_data import game_data_manager
from app.domains.crafting import equipment160, workshop125, ridge_gear163, economy167, cudgel266
from app.domains.crafting.service import CraftingService, _add_resource_stack
from app.domains.hut.service import HutService, publish_resident, serialize_item
from app.models.game import Character, Item
from app.ws.manager import ws_manager
router = APIRouter(prefix="/crafting", tags=["crafting"])
class CraftRequest(BaseModel):
    version: str
    base_item_id: uuid.UUID
    binding_item_id: uuid.UUID | None = None
    working_part_item_id: uuid.UUID | None = None
    catalyst_item_id: uuid.UUID | None = None
class SalvageRequest(BaseModel):
    item_id: uuid.UUID
    component: bool = False
    version: str | None = None
    confirm_valuable: bool = False


class ProvisionRequest(BaseModel):
    recipe_id: str = Field(max_length=64)
    version: str = Field(max_length=64)
class TranscribeRequest(BaseModel):
    recipe_code: str
class Legacy266Request(BaseModel):
    action: Literal["donate","upgrade","repair"]
    itemId: uuid.UUID
    partIds: list[uuid.UUID] = Field(default_factory=list,max_length=2)
    version: str = Field(max_length=64)
    requestId: uuid.UUID
    confirm: bool = False
    traitId: Literal["voids","true_swing","long_service"]|None = None

class EquipRequest(BaseModel):
    item_id: uuid.UUID
    equip: bool = True
async def _with_hut_sync(
    db: AsyncSession,
    user_id: uuid.UUID,
    payload: dict[str, Any],
    activity: str | None = None,
) -> dict[str, Any]:
    char = (await db.execute(select(Character).where(Character.user_id == user_id))).scalar_one()
    online_ids = await ws_manager.get_online_char_ids(char.hut_id)
    if activity:
        await ws_manager.broadcast_hut(char.hut_id,"ACTIVITY",{"id":str(char.id),"action":activity},exclude_char_id=char.id)
    await publish_resident(db, char)
    snapshot = await HutService.build_snapshot(db=db, user_id=user_id, online_ids=online_ids)
    return {"result": payload, "snapshot": snapshot}
@router.get("/book")
async def get_crafting_book(
    user_id: uuid.UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    return await CraftingService.get_crafting_book(db, user_id)
@router.get("/item-passport/{item_id}")
async def item_passport702(item_id: uuid.UUID, response: Response, user_id: uuid.UUID=Depends(get_current_user_id), db: AsyncSession=Depends(get_db)):
    """A read-only projection for an exact, currently accessible owned inventory row.
    Stored/custody rows are excluded by the existing ORM guards; public showcases
    never route here. No rule counters or hidden unlock conditions are serialized.
    """
    from app.domains.hut.personal_storage612 import known_history
    response.headers["Cache-Control"] = "private, no-store"
    item = await db.scalar(select(Item).join(Character, Character.id == Item.owner_char_id).where(
        Character.user_id == user_id, Item.id == item_id, Item.hut_id == Character.hut_id, Item.quantity > 0))
    if item is None:
        raise HTTPException(404, "Вещь не найдена")
    history = known_history(item)
    notice = None
    raw = (item.genetics or {}).get(cudgel266.META)
    if history and isinstance(raw, dict) and isinstance(raw.get("trait"),str) and cudgel266.exact(item):
        known = cudgel266.trait_id(item)
        events = raw.get("history")
        event = next((r for r in reversed(events if isinstance(events,list) else [])
                      if isinstance(r, dict) and r.get("kind") == "Именование" and
                      r.get("propertyId") == known and r.get("noticeOwner") == str(item.owner_char_id) and isinstance(r.get("eventId"), str)), None)
        if event and known in cudgel266.TRAITS:
            try:
                event_id = str(uuid.UUID(event["eventId"]))
            except ValueError:
                pass
            else:
                name, description = cudgel266.TRAITS[known]
                notice = dict(eventId=event_id, name=name, text=description)
    return dict(itemId=str(item.id), history=history, propertyNotice=notice)

@router.get("/legacy266")
async def legacy266_get(user_id: uuid.UUID=Depends(get_current_user_id), db: AsyncSession=Depends(get_db)):
    char, rooms = await CraftingService._load_char_with_rooms(db,user_id)
    return cudgel266.projection(char,rooms)

@router.post("/legacy266")
async def legacy266_post(body: Legacy266Request,user_id: uuid.UUID=Depends(get_current_user_id),db: AsyncSession=Depends(get_db)):
    char,rooms=await CraftingService._load_char_with_rooms(db,user_id,lock=True,workshop_action=True)
    result=await cudgel266.operate(db,char,rooms,body)
    char,rooms=await CraftingService._load_char_with_rooms(db,user_id)
    return {**cudgel266.projection(char,rooms),**await _with_hut_sync(db,user_id,result)}

@router.post("/craft")
async def craft_on_workbench(
    body: CraftRequest,
    user_id: uuid.UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    res = await CraftingService.craft_item(
        db=db,
        user_id=user_id,
        version=body.version,
        base_item_id=body.base_item_id,
        binding_item_id=body.binding_item_id,
        working_part_item_id=body.working_part_item_id,
        catalyst_item_id=body.catalyst_item_id,
    )
    return await _with_hut_sync(db, user_id, res, "craft")
@router.post("/salvage")
async def salvage_item(
    body: SalvageRequest,
    user_id: uuid.UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    if body.component:
        char, rooms = await CraftingService._load_char_with_rooms(db, user_id, lock=True,workshop_action=True)
        workshop125.require_home(char, rooms, body.version)
        target = next((item for item in char.items if item.id == body.item_id), None)
        cfg = game_data_manager.current
        if target: cudgel266.guard_salvage(char,target)
        if target and economy167.salvage_policy(target) == "valuable" and not body.confirm_valuable:
            raise HTTPException(409, "Подтверди разбор ценной вещи")
        part = target and workshop125.recovered_component(target, cfg)
        if not part:
            raise HTTPException(409, "Из этой вещи нельзя снять целую деталь")
        await _add_resource_stack(db, char, cfg, part["code"], 1)
        await db.delete(target)
        from app.domains.world import wisdom266
        wisdom266.mark_char(char,"salvage")
        await db.commit()
        return await _with_hut_sync(db, user_id, {"recovered_component": part})
    res = await CraftingService.salvage_item(db, user_id, body.item_id, version=body.version, confirm_valuable=body.confirm_valuable)
    return await _with_hut_sync(db, user_id, res)
@router.post("/provisions")
async def prepare_provisions(body: ProvisionRequest,
                             user_id: uuid.UUID = Depends(get_current_user_id),
                             db: AsyncSession = Depends(get_db)):
    char, rooms = await CraftingService._load_char_with_rooms(db, user_id, lock=True,workshop_action=True)
    level = workshop125.require_home(char, rooms, body.version)
    floor = rooms.get("smeltery_3")
    if body.recipe_id in workshop125.FLOOR174_RECIPES:
        from app.domains.world import floor174
        floor = await floor174.load_room(db, char, lock=True)
    items = await workshop125.make(db, char, game_data_manager.current, level, body.recipe_id, rooms.get("butchery_2"), floor, rooms.get("herbalist_4"))
    await db.flush()
    result = {"items": [serialize_item(item) for item in items]}
    await db.commit()
    return await _with_hut_sync(db, user_id, result, "craft")


class Equipment160Request(BaseModel):
    recipe_id: str = Field(max_length=64, pattern=r"^160_[a-z_]+$")
    version: str = Field(max_length=64)
    upgrade_item_id: uuid.UUID | None = None
    confirm_reforge250a: bool = False


@router.post("/gear160")
async def forge_gear160(body: Equipment160Request,
                        user_id: uuid.UUID = Depends(get_current_user_id),
                        db: AsyncSession = Depends(get_db)):
    char, rooms = await CraftingService._load_char_with_rooms(db, user_id, lock=True,workshop_action=True)
    level = workshop125.require_home(char, rooms, body.version)
    if (char.narrative or {}).get("room",char.room_location)=="herbalist_4" or char.room_location=="herbalist_4":
        raise HTTPException(409,"Поднимись к обычному верстаку")
    item = await equipment160.make(db, char, game_data_manager.current, level, body.recipe_id, body.upgrade_item_id,
                                   confirm_reforge250a=body.confirm_reforge250a)
    await db.flush()
    result = {"items": [serialize_item(item)]}
    await db.commit()
    return await _with_hut_sync(db, user_id, result, "craft")


@router.post("/transcribe")
async def transcribe_riddle_scroll(
    body: TranscribeRequest,
    user_id: uuid.UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    res = await CraftingService.transcribe_riddle(db, user_id, body.recipe_code)
    return await _with_hut_sync(db, user_id, res)
@router.post("/equip")
async def equip_or_unequip_item(
    body: EquipRequest,
    user_id: uuid.UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    res = await CraftingService.toggle_equip_item(db, user_id, body.item_id, body.equip)
    return await _with_hut_sync(db, user_id, res)


class WorkshopRequest(BaseModel):
    item_id: uuid.UUID | None = None
    level: int = 0
    patch: bool = False
    buffy_needle: bool = False
    version: str | None = None


@router.post("/maintain")
async def maintain(body: WorkshopRequest, user_id: uuid.UUID = Depends(get_current_user_id),
                   db: AsyncSession = Depends(get_db)):
    from app.models.game import HutRoom
    from app.domains.world import hunt087
    char, rooms = await CraftingService._load_char_with_rooms(db, user_id, lock=True,workshop_action=True)
    room = await db.scalar(select(HutRoom).where(HutRoom.hut_id == char.hut_id,
                           HutRoom.room_code == "cellar_1").with_for_update())
    if not room or not room.is_unlocked or char.onboarding_step < 3 or hunt087.away(char.narrative or {}) or grave173.any_away(char.narrative or {}):
        raise HTTPException(409, "Мастерская недоступна")
    cfg = game_data_manager.current
    from app.models.game import CharacterStatus
    from app.domains.crafting.service import inventory_version
    if char.status != CharacterStatus.IDLE or char.expedition_ends_at is not None:
        raise HTTPException(409, "Сначала закончи вылазку")
    if body.version is not None and inventory_version(char) != body.version:
        raise HTTPException(409, "Сумка изменилась. Проверь стоимость починки")
    if (char.narrative or {}).get("room",char.room_location)=="herbalist_4" or char.room_location=="herbalist_4":
        raise HTTPException(409,"Для починки поднимись к мастерской или точильному кругу")
    at_smeltery = (char.narrative or {}).get("room",char.room_location) == "smeltery_3" or char.room_location == "smeltery_3"
    if at_smeltery:
        from app.domains.world import floor174
        if not floor174.can_use_station(char,rooms.get("smeltery_3"),"grind174") or body.patch or not body.item_id or body.version is None:
            raise HTTPException(409,"Подойди к точильному кругу и выбери полную починку")
    item = None
    prior_condition=0
    if body.item_id:
        item = next((i for i in char.items if i.id == body.item_id), None)
        prior_condition=item.durability if item else 0
        if item and cudgel266.enabled() and cudgel266.named(item):
            raise HTTPException(409,"Выбери две разные обоймы в истории дубины")
        rec = item and cfg.recipes_riddles.recipes.get(item.template_code)
        if at_smeltery:
            if (not rec or not any(mat and mat.group == "METAL" for mat in
                    [cfg.get_material(code) for code in (rec.slots.base, rec.slots.working_part) if code])):
                raise HTTPException(409, "На круге можно починить только металлическое снаряжение")

        if not item or (not (rec and rec.repair_cost) and item.template_code != ridge_gear163.CLOAK) or item.durability >= item.max_durability:
            raise HTTPException(409, "Ремонт не требуется")
        if body.buffy_needle:
            from app.domains.world import buffy245_rewards
            workshop125.require_home(char, rooms, body.version)
            if body.patch or at_smeltery or not buffy245_rewards.pending(char.narrative,"needle") or not buffy245_rewards.textile(item,cfg):
                raise HTTPException(409,"Игла Пелагеи подходит только для одной тканевой вещи")
            cost={"story_buffy_needle":1}
            raw=dict(char.narrative or {});buffy245_rewards.consume(raw,"needle");char.narrative=raw
            item.durability=item.max_durability
            item.genetics={k:v for k,v in (item.genetics or {}).items() if k!="workshop125Patched"}
        elif body.patch:
            workshop125.require_home(char, rooms, body.version)
            plan = workshop125.patch_plan(char, item, cfg)
            if not plan:
                raise HTTPException(409, "Этой вещи нужна полная починка")
            cost = {plan["code"]: plan["quantity"]}
            item.durability = plan["target"]
            item.genetics = {**(item.genetics or {}), "workshop125Patched": True}
        else:
            cost = economy167.repair_quote(item, cfg)
            if not cost:
                raise HTTPException(409, "Нет доступной починки для этой вещи")
            ridge_gear163.normalize_cloak(item)
            item.durability = item.max_durability
            if (item.genetics or {}).get("workshop125Patched"):
                item.genetics = {k:v for k,v in item.genetics.items() if k != "workshop125Patched"}
    else:
        if body.patch or body.buffy_needle:
            raise HTTPException(409, "Выбери вещь для починки")
        level = (room.stations or {}).get("workbench", 1)
        if level != body.level or level >= 3:
            raise HTTPException(409, "Уровень верстака изменился")
        cost = {"dry_branch": level * 2, "rusty_nails": level}
        room.stations = {**room.stations, "workbench": level + 1}
    await workshop125.spend(db, workshop125.floor172_ingredients(char.items) if at_smeltery else char.items, cost)
    if item: cudgel266.record_repair(item,prior_condition,source="Временная заплата" if body.patch else "Верстак")
    if at_smeltery:
        raw=char.narrative or {}
        char.narrative={**raw,"revision":raw.get("revision",0)+1}
    from app.domains.world import wisdom266
    if body.item_id:wisdom266.mark_char(char,"repair")
    await db.commit()
    return await _with_hut_sync(db,user_id,{"ok":True},"repair")


class UseRequest(BaseModel):
    item_id: uuid.UUID


@router.post("/use")
async def use_supply(body: UseRequest, user_id: uuid.UUID = Depends(get_current_user_id),
                     db: AsyncSession = Depends(get_db)):
    from fastapi import HTTPException
    from app.models.game import ItemCategory, CharacterStatus
    from app.domains.crafting.mastery import stats
    char, _ = await CraftingService._load_char_with_rooms(db, user_id, lock=True)
    item = next((i for i in char.items if i.id == body.item_id), None)
    raw = dict(char.narrative or {})
    if (raw.get("edge") or not item or item.category != ItemCategory.CONSUMABLE or item.quantity != 1
            or char.status != CharacterStatus.IDLE or char.onboarding_step < 5):
        raise HTTPException(409, "Припас недоступен")
    from app.domains.world import injuries261
    applied,note=injuries261.apply_home_supply(char,raw,item)
    if not applied:
        raise HTTPException(409,"Сейчас это не поможет")
    if note:raw["injuryNotice261"]=note
    raw["revision"] = raw.get("revision", 0) + 1
    from app.domains.world import wisdom266
    wisdom266.mark(raw,"consumables")
    char.narrative = raw
    await db.delete(item)
    await db.commit()
    return await _with_hut_sync(db, user_id, {"ok": True}, "heal" if item.template_code in ("field_wrap","tonic","antivenom") else "eat")
