"""Native Seven Nights commands and weekly guest visit; actor-lock receipts."""
from uuid import UUID
from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.hut import Database, UserId, snapshot_for, load_character
from app.api.needs_170 import in_shared_scene
from app.domains.world import buffy_nights246, state223
from app.models.game import Character, Hut, Item
from app.domains.hut.service import publish_resident

router=APIRouter(prefix="/hut/buffy/night246",tags=["Семь ночей у печи"])

class Open(BaseModel):
    revision:int=Field(strict=True,ge=0)

class Choice(Open):
    night:int=Field(strict=True,ge=0,lt=7)
    choice:str=Field(pattern=r"^N[0-6]_[0-3]$")

async def locked(db,user_id):
    hut_id=await db.scalar(select(Character.hut_id).where(Character.user_id==user_id))
    if not hut_id:
        raise HTTPException(404,"Персонаж не найден")
    hut=await db.scalar(select(Hut).where(Hut.id==hut_id).with_for_update().execution_options(populate_existing=True))
    char=await load_character(db,user_id,lock=True)
    if not hut or char.hut_id!=hut.id:
        raise HTTPException(409,"Состав избы изменился")
    if not buffy_nights246.context_available(char) or await in_shared_scene(db,char):
        raise HTTPException(409,"Поговорить можно у очага")
    await state223.settle_home(db,char,house=hut)
    items=(await db.scalars(select(Item).where(Item.hut_id==hut.id,Item.owner_char_id==char.id,Item.quantity>0)
                           .order_by(Item.id).with_for_update().execution_options(populate_existing=True))).all()
    return hut,char,items

async def answer(db,char,response,result):
    response.headers["Cache-Control"]="private, no-store"
    await db.commit()
    if result.get("changes"):
        # Only the standard public resident vitals, never story or receipt.
        await publish_resident(db,char)
    return {"result":result,"snapshot":await snapshot_for(db,char)}

@router.post("/open")
async def open_night(body:Open,response:Response,user_id:UUID=UserId,db:AsyncSession=Database):
    hut,char,items=await locked(db,user_id)
    return await answer(db,char,response,buffy_nights246.open_scene(hut,char,body.revision,items))

@router.post("/choice")
async def choose(body:Choice,response:Response,user_id:UUID=UserId,db:AsyncSession=Database):
    hut,char,items=await locked(db,user_id)
    result=await buffy_nights246.choose(db,hut,char,body.revision,body.night,body.choice,items)
    return await answer(db,char,response,result)

@router.post("/visit")
async def visit(body:Open,response:Response,user_id:UUID=UserId,db:AsyncSession=Database):
    hut,char,items=await locked(db,user_id)
    result=await buffy_nights246.shadow(db,char,body.revision,items)
    return await answer(db,char,response,result)
