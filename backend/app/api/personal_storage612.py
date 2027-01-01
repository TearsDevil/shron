"""Version-gated workshop storage; bridge and disabled admission remain safe."""
from uuid import UUID
from typing import Literal
from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, ConfigDict
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.domains.auth.telegram import get_current_user_id
from app.domains.hut import personal_storage612 as service

router=APIRouter(prefix="/hut/personal-storage612",tags=["Закрытые личные закрома"])
class Command(BaseModel):
    model_config=ConfigDict(extra="forbid")
    request_id:UUID
    action:Literal["claim","deposit","withdraw","show","hide","release"]
    item_id:UUID|None=None

@router.get("")
async def get(response:Response,user_id:UUID=Depends(get_current_user_id),db:AsyncSession=Depends(get_db)):
    response.headers["Cache-Control"]="private,no-store"
    return await service.projection(db,user_id)

@router.get("/scene")
async def scene(response:Response,user_id:UUID=Depends(get_current_user_id),db:AsyncSession=Depends(get_db)):
    response.headers["Cache-Control"]="private,no-store"
    return await service.scene(db,user_id)

@router.get("/receipt/{request_id}")
async def receipt(request_id:UUID,response:Response,user_id:UUID=Depends(get_current_user_id),db:AsyncSession=Depends(get_db)):
    response.headers["Cache-Control"]="private,no-store"
    return await service.receipt_status(db,user_id,request_id)

@router.post("/action")
async def action(body:Command,response:Response,user_id:UUID=Depends(get_current_user_id),db:AsyncSession=Depends(get_db)):
    response.headers["Cache-Control"]="private,no-store"
    receipt=await service.command(db,user_id,body)
    # Projection before commit: a release during drain has no remaining
    # entitlement, but the final successful receipt remains deliverable.
    char=await service.actors(db,user_id)
    own=await service.owner_chest(db,char)
    storage=await service.projection_for(db,char,own)
    if not service.admission() and own is None:
        storage=dict(enabled=False,admissionOpen=False,room=service.ROOM,capacity=service.CAPACITY,displayCapacity=service.DISPLAY_CAPACITY,slots=[],own=None,availableItems=[])
    await db.commit()
    return dict(receipt=receipt,storage=storage)
