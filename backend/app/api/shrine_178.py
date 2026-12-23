"""Last Hearth VII: native investigation API without new inventory or battle logic."""
import uuid
from fastapi import APIRouter
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.grave_173 import Command,chapter_snapshot,chapter_command
from app.api.hut import Database,UserId
from app.domains.world import shrine178

router=APIRouter(prefix="/v178/shrine",include_in_schema=False)

@router.get("")
async def snapshot(user_id:uuid.UUID=UserId,db:AsyncSession=Database):
    return await chapter_snapshot(user_id,db,chapter=shrine178)

@router.post("/command")
async def command(body:Command,user_id:uuid.UUID=UserId,db:AsyncSession=Database):
    return await chapter_command(body,user_id,db,chapter=shrine178)
