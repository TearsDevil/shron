"""Authenticated, character generation-scoped escrow and choices."""
from __future__ import annotations
from copy import deepcopy
from typing import Literal
import uuid
from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, Field
from app.api.hut import Database, UserId, snapshot_for, load_character
from app.api.needs_170 import inventory, in_shared_scene
from app.domains.hut import needs170, orders252
from app.domains.world import fate201
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.game import Character, Hut, Item, ItemCategory
from app.core.game_data import game_data_manager

router=APIRouter(prefix="/hut/orders252",tags=["Заказы общины"])

class OrderRequest(BaseModel):
    request_id:uuid.UUID
    revision:int=Field(ge=0)
    action:Literal["reserve","cancel"]
    code:Literal["quiet_chest","dry_bed","spare_wrap"]|None=None

async def locked(db,user_id,*,lock_character=True):
    hut_id=await db.scalar(select(Character.hut_id).where(Character.user_id==user_id))
    if not hut_id:
        raise HTTPException(404,"Персонаж не найден")
    hut=await db.scalar(select(Hut).where(Hut.id==hut_id).with_for_update().execution_options(populate_existing=True))
    char=await load_character(db,user_id,lock=lock_character,allow_fate201=True,allow_sleep251=True)
    if not hut or char.hut_id!=hut.id:
        raise HTTPException(409,"Состав избы изменился")
    return hut,char

async def available(db,char):
    return (needs170.may_contribute(char) and not fate201.away(char.narrative)
            and not (char.narrative or {}).get("bed_sleep_until") and not await in_shared_scene(db,char))

async def projection(db,char):
    result=orders252.public(char.narrative,await inventory(db,char),can_order=bool(await available(db,char)))
    from app.domains.crafting.economy167 import repair_quote
    weapon=await db.scalar(select(Item).where(Item.owner_char_id==char.id,Item.hut_id==char.hut_id,
        Item.category==ItemCategory.WEAPON,Item.equipped_slot=="MAIN_HAND").limit(1))
    if weapon:
        result["weapon"]={"name":(weapon.genetics or {}).get("custom_name",weapon.template_code),
            "durability":weapon.durability,"maxDurability":weapon.max_durability,
            "repairCost":repair_quote(weapon,game_data_manager.current)}
    return result

@router.get("")
async def state(response:Response,user_id:uuid.UUID=UserId,db:AsyncSession=Database):
    response.headers["Cache-Control"]="private, no-store"
    _,char=await locked(db,user_id,lock_character=False)
    return await projection(db,char)

@router.post("")
async def mutate(body:OrderRequest,response:Response,user_id:uuid.UUID=UserId,db:AsyncSession=Database):
    response.headers["Cache-Control"]="private, no-store"
    # Same lock order as shared needs; old/current session generation is
    # enforced by the existing authenticated database write fence.
    _,char=await locked(db,user_id)
    raw=deepcopy(char.narrative or {})
    try:
        state,signature=orders252.lock_orders(raw,body.request_id,body.revision,body.code,body.action)
        if signature is not None:
            if not await available(db,char):
                raise ValueError("Заказы доступны после обучения, когда герой свободен в избе.")
            if body.action=="reserve" and body.code:
                await orders252.reserve(db,char,raw,state,signature,await inventory(db,char,lock=True),body.code)
            elif body.action=="cancel" and body.code is None:
                await orders252.cancel(db,char,raw,state,signature)
            else:
                raise ValueError("Неизвестный заказ.")
            raw["revision"]=raw.get("revision",0)+1
            char.narrative=raw
        await db.commit()
    except ValueError as exc:
        raise HTTPException(409,str(exc)) from exc
    return {"state":await projection(db,char),"snapshot":await snapshot_for(db,char)}
