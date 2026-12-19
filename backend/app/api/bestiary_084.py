"""Only authenticated players can read their own bestiary."""
from uuid import UUID

from fastapi import APIRouter, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.hut import Database, UserId, load_character
from app.domains.narrative import bestiary084
from app.models.game import Item

router = APIRouter(prefix="/v084", tags=["Бестиарий"])


@router.get("/bestiary")
async def bestiary(response: Response, user_id: UUID = UserId, db: AsyncSession = Database):
    response.headers["Cache-Control"] = "private, no-store"
    char = await load_character(db, user_id)
    records = char.bestiary084 or {}
    trophy_codes = {
        profile.trophy["code"] for profile in bestiary084.PROFILE_LIST
        if profile.trophy and (records.get(profile.id) or {}).get("victory") is True
    }
    owned = set()
    if trophy_codes:
        rows = await db.scalars(select(Item.template_code).where(
            Item.owner_char_id == char.id, Item.quantity > 0, Item.template_code.in_(trophy_codes),
        ))
        owned.update(rows)
    return bestiary084.view(records, owned)
