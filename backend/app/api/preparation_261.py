"""Authenticated opt-in home preparation. No independent bag or economy."""
from copy import deepcopy
from typing import Literal
import time,uuid

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.hut import Database,UserId,snapshot_for
from app.api.orders_252 import locked,available
from app.core.config import settings
from app.core.game_data import game_data_manager
from app.domains.hut import maintenance261
from app.domains.hut.service import resident_location
from app.domains.world import pack261
from app.models.game import Item,HutRoom

router=APIRouter(prefix="/hut/preparation261",tags=["Подготовка к походу"])
REV="preparationRevision261"
REQUEST="preparationRequest261"

class PreparationRequest(BaseModel):
    revision:int=Field(ge=0)
    request_id:uuid.UUID
    action:Literal["pack","maintain"]
    items:list[uuid.UUID]|None=Field(default=None,max_length=9)
    code:Literal["roof","door","stove","bench","roof_lath280","roof_daub280","bench_jig280","roof_visit349"]|None=None


def enabled():
    return pack261.selection_enabled() or settings.enable_maintenance261


async def inventory(db,char,*,lock=False):
    q=select(Item).where(Item.owner_char_id==char.id,Item.hut_id==char.hut_id,Item.quantity>0).order_by(Item.id)
    if lock:q=q.with_for_update().execution_options(populate_existing=True)
    return list((await db.scalars(q)).all())


async def can_prepare(db,char):
    raw=char.narrative or {}
    room,home,away=resident_location(char)
    return bool(home and not away and not raw.get("edge") and not raw.get("bed_sleep_until") and
                await available(db,char))


async def bench_open(db,char):
    return bool(await db.scalar(select(HutRoom.id).where(HutRoom.hut_id==char.hut_id,
                    HutRoom.room_code=="cellar_1",HutRoom.is_unlocked.is_(True))))


def item_label(i):
    if name:=(i.genetics or {}).get("custom_name"):
        return name
    row=game_data_manager.current.recipes_riddles.recipes.get(i.template_code)
    if row:return row.name
    from app.domains.world import injuries261
    return injuries261.EXTRA_SUPPLIES.get(i.template_code,"Дорожный припас")


async def projection(db,hut,char):
    raw=char.narrative or {}
    items=await inventory(db,char)
    can=await can_prepare(db,char)
    cap,max_load=pack261.capacities(items)
    return dict(enabled=True,packEnabled=pack261.selection_enabled(),cityOnly=bool(settings.enable_tikhovodie268 and not settings.enable_pack261),maintenanceEnabled=settings.enable_maintenance261,
                canPrepare=can,revision=raw.get(REV,0),capacity=cap,maxLoad=max_load,
                selected=pack261.selection(raw,items),items=[
                    dict(id=str(i.id),code=i.template_code,name=item_label(i))
                    for i in pack261.catalogue(items)],
                maintenance=maintenance261.public(hut,raw,items,int(time.time()),can_prepare=can and raw.get("room",char.room_location)=="izba",
                    bench_open=await bench_open(db,char)) if settings.enable_maintenance261 else [])


@router.get("")
async def state(response:Response,user_id:uuid.UUID=UserId,db:AsyncSession=Database):
    response.headers["Cache-Control"]="private, no-store"
    if not enabled():return {"enabled":False}
    hut,char=await locked(db,user_id,lock_character=False)
    return await projection(db,hut,char)


@router.post("")
async def mutate(body:PreparationRequest,response:Response,user_id:uuid.UUID=UserId,db:AsyncSession=Database):
    response.headers["Cache-Control"]="private, no-store"
    if not enabled():raise HTTPException(409,"Подготовка временно отключена")
    hut,char=await locked(db,user_id)
    raw=deepcopy(char.narrative or {})
    ids=None if body.items is None else [str(x) for x in body.items]
    signature=[str(body.request_id),body.revision,body.action,ids,body.code]
    prior=raw.get(REQUEST)
    try:
        if prior and signature[0]==prior[0]:
            if signature!=prior:raise ValueError("Этот запрос уже использован для другой подготовки.")
        else:
            if raw.get(REV,0)!=body.revision:
                raise ValueError("Подготовка изменилась. Обнови комплект.")
            if not await can_prepare(db,char):
                raise ValueError("Подготовка доступна только свободному герою в избе.")
            items=await inventory(db,char,lock=True)
            if body.action=="pack" and pack261.selection_enabled() and ids is not None and body.code is None:
                pack261.choose(raw,items,ids)
                from app.domains.world import wisdom266
                wisdom266.mark(raw,"preparation")
            elif body.action=="maintain" and settings.enable_maintenance261 and ids is None and body.code:
                if (char.narrative or {}).get("room",char.room_location)!="izba":
                    raise ValueError("Поднимись в избу для обслуживания.")
                await maintenance261.apply(db,hut,raw,items,body.code,int(time.time()),bench_open=await bench_open(db,char))
            else:raise ValueError("Неизвестная или отключённая подготовка.")
            raw.update({REV:body.revision+1,REQUEST:signature,"revision":raw.get("revision",0)+1})
            char.narrative=raw
        await db.commit()
    except ValueError as exc:raise HTTPException(409,str(exc)) from exc
    return {"state":await projection(db,hut,char),"snapshot":await snapshot_for(db,char)}
