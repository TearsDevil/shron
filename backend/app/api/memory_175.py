"""Last Hearth V, bound to the existing native investigation transaction."""
from fastapi import APIRouter
from app.api.grave_173 import Command,chapter_snapshot,chapter_command
from app.api.hut import Database,UserId
from app.domains.world import memory175
from sqlalchemy.ext.asyncio import AsyncSession
import uuid

router=APIRouter(prefix="/v175/memory",include_in_schema=False)

@router.get("")
async def snapshot(user_id:uuid.UUID=UserId,db:AsyncSession=Database):
    return await chapter_snapshot(user_id,db,chapter=memory175)

@router.post("/command")
async def command(body:Command,user_id:uuid.UUID=UserId,db:AsyncSession=Database):
    return await chapter_command(body,user_id,db,chapter=memory175)
