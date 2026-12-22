"""Authenticated settlement routes. Never accept a hut ID from clients."""
from __future__ import annotations

import uuid
from datetime import datetime,timezone
from typing import Annotated

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.hut import Database, UserId, load_character, snapshot_for
from app.domains.hut import needs170 as needs
from app.domains.world import chronicle158
from app.models.game import Character,Hut,Item,ItemCategory

router=APIRouter(prefix="/hut/needs170",tags=["Потребности общины"])


class Contribution(BaseModel):
    event_id:uuid.UUID
    request_id:uuid.UUID
    code:Annotated[str,Field(min_length=1,max_length=64)]
    quantity:Annotated[int,Field(strict=True,ge=1,le=100)]


class Reward(BaseModel):
    event_id:uuid.UUID


async def locked(db,user_id,*,lock_character=True):
    hut_id=await db.scalar(select(Character.hut_id).where(Character.user_id==user_id))
    if not hut_id:
        raise HTTPException(404,"Персонаж не найден")
    hut=await db.scalar(select(Hut).where(Hut.id==hut_id).with_for_update().execution_options(populate_existing=True))
    char=await load_character(db,user_id,lock=lock_character)
    if not hut or char.hut_id!=hut.id:
        raise HTTPException(409,"Состав избы изменился")
    return hut,char


async def inventory(db,char,*,code=None,lock=False):
    q=select(Item).execution_options(populate_existing=True).where(Item.owner_char_id==char.id,Item.hut_id==char.hut_id,
                         Item.category==ItemCategory.RESOURCE,Item.quantity>0)
    if code:
        q=q.where(Item.template_code==code)
    if lock:
        q=q.order_by(Item.id).with_for_update().execution_options(populate_existing=True)
    return (await db.scalars(q)).all()

async def in_shared_scene(db,char):
    from app.domains.world import coop156
    from app.domains.combat import coop_battle157
    if coop156.stories():
        row=await coop156.actor_live(db,char.id)
        if row and row["status"]=="active" and row["expires_at"]>coop156.clock():
            return True
    return await coop_battle157.active(db,char.id)


async def projection(db,hut,char,stamp):
    result=needs.public(hut,char,await inventory(db,char),stamp)
    if result["canContribute"] and await in_shared_scene(db,char):
        result.update(canContribute=False,reason="Сначала заверши совместное приключение или бой.")
    return result


def guard(response):
    response.headers["Cache-Control"]="private, no-store"


def ensure_enabled():
    if not needs.enabled():
        raise HTTPException(409,"Потребности общины временно отключены")


@router.get("")
async def state(response:Response,user_id:uuid.UUID=UserId,db:AsyncSession=Database):
    guard(response)
    hut,char=await locked(db,user_id,lock_character=False)
    stamp=needs.now()
    changed=await needs.advance(db,hut,stamp,initiator=char)
    result=await projection(db,hut,char,stamp)
    await db.commit()
    if changed:
        await needs.broadcast(hut.id)
    return result


async def answer(db,hut,char,message,stamp,*,changed=True):
    await db.commit()
    if changed:
        await needs.broadcast(hut.id)
    await db.refresh(hut)
    await db.refresh(char)
    return {"state":await projection(db,hut,char,stamp),
            "snapshot":await snapshot_for(db,char),
            "result":{"message":message}}


async def rollover(db,hut,char,stamp):
    changed=await needs.advance(db,hut,stamp,initiator=char,allow_start=False)
    return changed,needs.saved(hut)


async def bad(db,hut,changed,message):
    if changed:
        # Keep authoritative expiry/result even when this contribution is late.
        await db.commit()
        await needs.broadcast(hut.id)
    raise HTTPException(409,message)


@router.post("/contribute")
async def contribute(body:Contribution,response:Response,user_id:uuid.UUID=UserId,db:AsyncSession=Database):
    guard(response)
    ensure_enabled()
    hut,char=await locked(db,user_id)
    stamp=needs.now()
    changed,saved=await rollover(db,hut,char,stamp)
    event=saved.get("event")
    if not event or event["id"]!=str(body.event_id):
        await bad(db,hut,changed,"Событие уже сменилось. Обнови общину.")
    key,request=str(char.id),str(body.request_id)
    prior=event["requests"].get(request)
    signature=[key,body.code,body.quantity]
    if prior:
        if prior!=signature:
            await bad(db,hut,changed,"Этот запрос уже использован для другого вклада.")
        return await answer(db,hut,char,"Вклад уже учтён.",stamp,changed=changed)
    if event["status"]!="active" or event["deadline"]<=stamp:
        await bad(db,hut,changed,"Сбор уже завершён.")
    if not needs.may_contribute(char):
        await bad(db,hut,changed,"Вклад возможен после обучения в общей избе, когда герой свободен.")
    if await in_shared_scene(db,char):
        await bad(db,hut,changed,"Сначала заверши совместное приключение или бой.")
    if body.code not in event["needs"]:
        await bad(db,hut,changed,"Этот материал сейчас не нужен.")
    rows=[row for row in await inventory(db,char,code=body.code,lock=True) if needs.usable(row)]
    owned=sum(row.quantity for row in rows)
    if not needs.amount(event,body.code,owned,body.quantity):
        await bad(db,hut,changed,"Количество изменилось. Проверь остаток и подтверди снова.")
    left=body.quantity
    for row in rows:
        take=min(row.quantity,left)
        row.quantity-=take
        left-=take
        if row.quantity==0:
            await db.delete(row)
        if not left:
            break
    event["collected"][body.code]=event["collected"].get(body.code,0)+body.quantity
    entry=event["contributors"].setdefault(key,{"name":chronicle158.actor(char)["name"],
                    "quantity":0,"materials":{}})
    entry["quantity"]+=body.quantity
    entry["materials"][body.code]=entry["materials"].get(body.code,0)+body.quantity
    event["requests"][request]=signature
    final=needs.outcome(event["needs"],event["collected"])
    if final=="success":
        await needs.finish(db,hut,saved,event,stamp)
    else:
        if final=="partial" and not event["half"]:
            event["half"]=True
            await needs.history(db,hut,event,"half")
        needs.store(hut,saved)
    return await answer(db,hut,char,f"Вклад принят · {body.quantity} шт.",stamp)


@router.post("/reward")
async def reward(body:Reward,response:Response,user_id:uuid.UUID=UserId,db:AsyncSession=Database):
    guard(response)
    ensure_enabled()
    hut,char=await locked(db,user_id)
    stamp=needs.now()
    changed,saved=await rollover(db,hut,char,stamp)
    event=saved.get("event")
    key,ident=str(char.id),str(body.event_id)
    marker=f"needs170:{ident}"
    already=any(row.get("needs170")==marker for row in (char.biography_log or []) if isinstance(row,dict))
    if already or (event and event["id"]==ident and key in event["claimed"]):
        return await answer(db,hut,char,"Личная запись уже получена.",stamp,changed=changed)
    pending=saved.get("pending",{}).get(key,{})
    entitlement=pending.get(ident)
    if not entitlement:
        await bad(db,hut,changed,"Личная запись доступна после события за вклад от 2 единиц.")
    # Existing personal biography: no minted materials, XP or trust inflation.
    char.biography_log=[*(char.biography_log or []),
            {"ts":datetime.fromtimestamp(entitlement["finished_at"],timezone.utc).isoformat(),
             "needs170":marker,"text":f"Общая беда: {entitlement['title']}. Помощь Схрону отмечена летописцем."}]
    del pending[ident]
    if not pending:
        del saved["pending"][key]
    if event and event["id"]==ident:
        event["claimed"].append(key)
    needs.store(hut,saved)
    return await answer(db,hut,char,"Памятная запись внесена в личную летопись.",stamp)
