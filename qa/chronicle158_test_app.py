"""Isolated test application only: project one deterministic record in the socket process."""
from uuid import UUID

from app.api.hut import Database, UserId, load_character
from app.core.config import settings
from app.core.database import engine
from app.domains.world import chronicle158
from app.main import app
from app.models.game import Character
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

assert settings.app_env == "development" and settings.enable_chronicle158
assert settings.bot_token == "123456:LOCAL_TEST_BOT"
assert engine.url.host == "127.0.0.1" and engine.url.database == "shron_mire063_coop157" and not engine.url.query


@app.post("/qa-chronicle158/rescue/{partner_id}")
async def proof_rescue(partner_id: UUID, user_id: UUID = UserId, db: AsyncSession = Database):
    me = await load_character(db,user_id)
    other = await db.get(Character,partner_id)
    if not other or other.hut_id != me.hut_id or other.id == me.id:
        raise HTTPException(404)
    created = await chronicle158.record(db,"rescue",[me,other],"qa-rescue",landmark="rescue")
    await db.commit()
    return {"created":created}


@app.post("/qa-chronicle162/bellringer/{partner_id}")
async def proof_bellringer(partner_id: UUID, user_id: UUID = UserId, db: AsyncSession = Database):
    """Only on the isolated signed stand: project a confirmed-type fixture record."""
    me = await load_character(db,user_id)
    other = await db.get(Character,partner_id)
    if not other or other.hut_id != me.hut_id or other.id == me.id:
        raise HTTPException(404)
    created = await chronicle158.record(db,"boss",[me,other],"qa-bellringer162",landmark="boss:deaf_bellringer")
    await db.commit()
    return {"created":created}
