"""Only disposable QA actors: copy completed history from a naturally completed
restored 192 test account, before any new actor enters F5. No production data."""
import asyncio, json, sys, copy, time
from uuid import UUID
from sqlalchemy import select,delete
from app.core.config import settings
from app.core.database import AsyncSessionLocal,engine
from app.models.game import Character,User,Item,CharacterGender,CharacterStatus
from app.domains.world import floor194,rune193

assert settings.app_env=="development" and settings.bot_token=="123456:LOCAL_TEST_BOT"
assert engine.url.host=="127.0.0.1" and engine.url.database=="shron_mire063_ridge067"
async def run():
    source_id=UUID(sys.argv[1])
    actors=json.loads(sys.argv[2])
    async with AsyncSessionLocal() as db:
        source=await db.get(Character,source_id)
        assert floor194.entitlement(source.narrative)
        p=[280,852]
        gear=(await db.scalars(select(Item).where(Item.owner_char_id==source.id,Item.equipped_slot.is_not(None)))).all()
        for a in actors:
            c=await db.scalar(select(Character).join(User,User.id==Character.user_id).where(Character.id==UUID(a["id"]),User.tg_id==a["tg"]))
            assert c and c.onboarding_step==0
            c.hut_id=source.hut_id
            c.onboarding_step=5
            c.customization_completed=True
            c.gender=CharacterGender.FEMALE if a["preset"].startswith("preset_f") else CharacterGender.MALE
            c.appearance={**copy.deepcopy(source.appearance),"customized":True,"preset":a["preset"]}
            c.avatar_variant=3
            c.name="QA-"+a["preset"].removeprefix("preset_")
            c.hp=c.max_hp;c.stamina=c.max_stamina;c.status=CharacterStatus.IDLE
            c.narrative={**copy.deepcopy(source.narrative),"room":"herbalist_4","position":p,"revision":0,"arrive_at":0,"rest":int(time.time())}
            credit=c.narrative["rune193"]["futureKeyCredit"]
            c.narrative["rune193"]["futureKeyCredit"]={**credit,"used":False}
            c.room_location="herbalist_4";c.pos_x=p[0]/540;c.pos_y=p[1]/960
            await db.execute(delete(Item).where(Item.owner_char_id==c.id))
            for g in gear:
                db.add(Item(hut_id=c.hut_id,owner_char_id=c.id,template_code=g.template_code,category=g.category,quantity=g.quantity,
                    durability=g.durability,max_durability=g.max_durability,quality_score=g.quality_score,rarity=g.rarity,genetics=copy.deepcopy(g.genetics),
                    equipped_slot=g.equipped_slot))
        await db.commit()
    await engine.dispose()
asyncio.run(run())
