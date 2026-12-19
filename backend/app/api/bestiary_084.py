"""Only authenticated players can read their own bestiary."""
from collections import Counter
from uuid import UUID

from fastapi import APIRouter, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.hut import Database, UserId, load_character
from app.domains.narrative import bestiary084
from app.domains.world import hunt_trophies088 as trophies
from app.models.game import Item, ItemCategory

router = APIRouter(prefix="/v084", tags=["Бестиарий"])


@router.get("/bestiary")
async def bestiary(response: Response, user_id: UUID = UserId, db: AsyncSession = Database):
    response.headers["Cache-Control"] = "private, no-store"
    char = await load_character(db, user_id)
    records = char.bestiary084 or {}
    trophy_codes = {
        profile.trophy["code"] for profile in bestiary084.PROFILE_LIST
        if profile.trophy and (records.get(profile.id) or {}).get("wins", 0) > 0
    }
    owned = set()
    if trophy_codes:
        rows = await db.scalars(select(Item.template_code).where(
            Item.owner_char_id == char.id, Item.quantity > 0, Item.template_code.in_(trophy_codes),
        ))
        owned.update(rows)
    result = bestiary084.view(records, owned)
    relevant = {row["id"]: trophies.TROPHIES[row["id"]].code for row in result["entries"]
                if row["known"] and row["id"] in trophies.TROPHIES}
    if relevant:
        collection = await db.execute(select(Item.template_code, Item.quantity).where(
            Item.owner_char_id == char.id, Item.quantity > 0, Item.category == ItemCategory.QUEST,
            Item.template_code.in_(relevant.values()),
        ))
        counts = Counter()
        for code, quantity in collection:
            counts[code] += quantity
        for row in result["entries"]:
            if row["id"] in relevant:
                row["huntTrophy"] = trophies.progress(char.narrative or {}, row["id"], counts[relevant[row["id"]]])
    return result
