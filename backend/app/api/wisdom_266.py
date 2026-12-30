"""Authenticated rules, contextual teaching and version changelog. No game action."""
from copy import deepcopy
from typing import Literal
import uuid
from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.hut import Database, UserId, load_character
from app.domains.world import wisdom266
from app.models.game import Item

router=APIRouter(prefix="/v030/wisdom266",tags=["Мудрость выжившего"])

class Ack(BaseModel):
    id:str=Field(max_length=32)
    disposition:Literal["read","skipped"]

async def owned(db,char):
    return list((await db.scalars(select(Item).where(Item.owner_char_id==char.id,Item.hut_id==char.hut_id,Item.quantity>0))).all())

@router.get("")
async def state(response:Response,user_id:uuid.UUID=UserId,db:AsyncSession=Database):
    response.headers["Cache-Control"]="private, no-store"
    if not wisdom266.enabled():return {"enabled":False}
    char=await load_character(db,user_id)
    return wisdom266.project(char,await owned(db,char))

@router.post("")
async def acknowledge(body:Ack,response:Response,user_id:uuid.UUID=UserId,db:AsyncSession=Database):
    response.headers["Cache-Control"]="private, no-store"
    if not wisdom266.enabled():raise HTTPException(409,"Мудрость выжившего недоступна")
    # Same authoritative character lock as game commands. Reading an
    # explanation does not advance game revision, time or journey state.
    char=await load_character(db,user_id,lock=True,allow_fate201=True,allow_sleep251=True)
    items=await owned(db,char)
    projection=wisdom266.project(char,items)
    allowed={x["id"] for x in projection["rules"]}
    if projection["changes"]:allowed.add(projection["version"])
    if body.id not in allowed:raise HTTPException(404,"Неизвестная запись")
    raw=deepcopy(char.narrative or {})
    wisdom266.acknowledge(raw,body.id,body.disposition)
    if raw!=char.narrative:char.narrative=raw
    await db.commit()
    return wisdom266.project(char,items)
