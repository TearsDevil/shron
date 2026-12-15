from __future__ import annotations
import uuid
from typing import Any
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.domains.auth.telegram import get_current_user_id
from app.domains.crafting.service import CraftingService
from app.domains.hut.service import HutService, serialize_character_public
from app.models.game import Character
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
class TranscribeRequest(BaseModel):
    recipe_code: str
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
    await ws_manager.broadcast_hut(
        hut_id=char.hut_id,
        event_type="PLAYER_STATE_CHANGED",
        payload=serialize_character_public(char, online_ids),
        exclude_char_id=char.id,
    )
    snapshot = await HutService.build_snapshot(db=db, user_id=user_id, online_ids=online_ids)
    return {"result": payload, "snapshot": snapshot}
@router.get("/book")
async def get_crafting_book(
    user_id: uuid.UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    return await CraftingService.get_crafting_book(db, user_id)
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
    res = await CraftingService.salvage_item(db, user_id, body.item_id)
    return await _with_hut_sync(db, user_id, res)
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


@router.post("/maintain")
async def maintain(body: WorkshopRequest, user_id: uuid.UUID = Depends(get_current_user_id),
                   db: AsyncSession = Depends(get_db)):
    from fastapi import HTTPException
    from app.core.game_data import game_data_manager
    from app.models.game import HutRoom, ItemCategory
    char,_=await CraftingService._load_char_with_rooms(db,user_id,lock=True)
    room=await db.scalar(select(HutRoom).where(HutRoom.hut_id==char.hut_id,
                         HutRoom.room_code=="cellar_1").with_for_update())
    if not room or not room.is_unlocked or char.onboarding_step<3 or (char.narrative or {}).get("edge"):
        raise HTTPException(409,"Мастерская недоступна")
    cfg=game_data_manager.current
    if body.item_id:
        item=next((i for i in char.items if i.id==body.item_id),None)
        rec=item and cfg.recipes_riddles.recipes.get(item.template_code)
        if not rec or not rec.repair_cost or item.durability>=item.max_durability:
            raise HTTPException(409,"Ремонт не требуется")
        cost=rec.repair_cost
        item.durability=item.max_durability
    else:
        level=(room.stations or {}).get("workbench",1)
        if level!=body.level or level>=3:
            raise HTTPException(409,"Уровень верстака изменился")
        cost={"dry_branch":level*2,"rusty_nails":level}
        room.stations={**room.stations,"workbench":level+1}
    for code,n in cost.items():
        mat=next((i for i in char.items if i.category==ItemCategory.RESOURCE and i.template_code==code),None)
        if not mat or mat.quantity<n:
            raise HTTPException(409,f"Не хватает материала «{cfg.get_material(code).name}» × {n}")
        mat.quantity-=n
        if not mat.quantity:
            await db.delete(mat)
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
    old = (char.hp, char.stamina, raw.get("poison"), raw.get("fever"))
    if item.template_code in ("field_wrap", "tonic"):
        char.hp = min(char.max_hp, char.hp + round(stats(item)["heal"]))
        if item.template_code == "tonic":
            raw.pop("fever", None)
    elif item.template_code == "antivenom" and raw.get("poison"):
        raw.pop("poison")
    elif item.template_code in ("trail_ration", "dried_catch"):
        char.stamina = min(char.max_stamina, char.stamina + round(stats(item)["energy"]))
    if old == (char.hp, char.stamina, raw.get("poison"), raw.get("fever")):
        raise HTTPException(409, "Сейчас это не поможет")
    raw["revision"] = raw.get("revision", 0) + 1
    char.narrative = raw
    await db.delete(item)
    await db.commit()
    return await _with_hut_sync(db, user_id, {"ok": True}, "heal" if item.template_code in ("field_wrap","tonic","antivenom") else "eat")
