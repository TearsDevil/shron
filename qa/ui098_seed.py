"""Prepare synthetic chapter checkpoints for a short isolated hunt browser test."""
import asyncio
import os
import sys
import time
from uuid import UUID

from sqlalchemy import select

from app.core.config import settings
from app.core.database import AsyncSessionLocal, engine
from app.domains.world import mire063, ridge067
from app.models.game import Character, CharacterStatus, Item, ItemCategory, User

assert settings.bot_token == "123456:LOCAL_TEST_BOT" and ridge067.isolated(engine.url)
width = int(sys.argv[2])
assert width in {320, 390, 402}
mode = sys.argv[3]
assert mode in {'hunt','boss','gatekeeper','skirmish'}
actor = {'hunt':1700980000,'boss':1700981000,'gatekeeper':1700982000,'skirmish':1700983000}[mode] + width

async def main():
    async with AsyncSessionLocal() as db:
        char = await db.scalar(
            select(Character).join(User, User.id == Character.user_id)
            .where(Character.id == UUID(sys.argv[1]), User.tg_id == actor)
        )
        assert char and not char.bestiary084
        char.onboarding_step = 5
        now = int(time.time())
        ridge = ridge067.initial("restore")
        ridge.update(step="complete", choice="silent", bossDefeated=True, rewardGranted=True)
        char.narrative = {
            "version": "0.3.0", "resident": True, "room": "izba", "road_count": 8,
            "position": [185, 765], "revision": 0, "rest": now,
            "narrative": {"chapter_completed": True, "active_stage": 8, "completed_stages": list(range(1,9)),
                          "server_flags": ["first_night_survived"]},
            "mire060": {"state":"goal","attempt":1,"clue":True,"outcome":"A_FULL",
                        "receipt":{"mireOutcome":"A_FULL"}},
            mire063.KEY: {**mire063.initial(), "readyForNext": True, "atHut": True,
                          "status": "complete", "decision": "restore",
                          "defeated": [mire063.BOSS], "rewardStatus": "granted"},
            ridge067.KEY: ridge,
        }
        char.customization_completed = True
        char.appearance = {"preset":"preset_m_wanderer_0"}
        char.hp, char.stamina = (4 if width == 320 and mode=="hunt" else 85), 85
        char.pos_x, char.pos_y = 185/540, 765/960
        if mode == "boss":
            ridge = ridge067.initial("restore")
            ridge.update(step="tower_prep", away=True, battleApproach="shelter",
                         clues=list(ridge067.CLUES))
            char.narrative={**char.narrative,ridge067.KEY:ridge}
            char.status=CharacterStatus.EXPEDITION
            char.room_location="izba"
        if mode == "gatekeeper":
            state=mire063.initial()
            state.update(status="prepare", episode="sluice", atHut=False, activeEnemy=mire063.BOSS,
                         clues=sorted(mire063.REQUIRED), discovered=True, defeated=["bog_wraith"])
            if os.environ.get("SHRON_UI119") == "1" or os.environ.get("SHRON_UI121") == "1":
                state.update(status="investigation", episode="backwater", activeEnemy=None, discovered=False)
            raw={**char.narrative,mire063.KEY:state}
            raw.pop(ridge067.KEY,None)
            char.narrative=raw
            char.status=CharacterStatus.EXPEDITION
            char.hp,char.stamina=char.max_hp,char.max_stamina
        if mode == "skirmish":
            char.onboarding_step=4
            char.status=CharacterStatus.EXPEDITION
            char.hp,char.stamina=char.max_hp,char.max_stamina
            char.narrative={"version":"0.3.0","room":"izba","revision":0,"rest":now,
                            "edge":{"visited":["starosta_cart"],"bag":{},"key":False,
                                    "event":"overturned_cart_shishiga","enemy":45},
                            "narrative":{"chapter_completed":False,"active_stage":6,
                                         "completed_stages":list(range(1,6)),"server_flags":[]}}
        for item, name, category, qty, slot, cap in (
            ("hunter_spear","Копьё межи",ItemCategory.WEAPON,1,"MAIN_HAND",55),
            ("hide_coat","Куртка ходока",ItemCategory.ARMOR,1,"BODY",55),
            ("field_wrap","Лыковая повязка",ItemCategory.CONSUMABLE,3,None,0),
            ("dry_branch","Сухой сук",ItemCategory.RESOURCE,4,None,0),
            ("bast","Лыко",ItemCategory.RESOURCE,4,None,0),
        ):
            remaining = cap
            if mode=="hunt" and os.environ.get("SHRON_UI118") == "1":
                if item == "hunter_spear":
                    remaining = 1
                if item == "hide_coat":
                    item, name, slot = "bark_buckler", "Окованный щиток", "OFF_HAND"
            if mode=="hunt" and os.environ.get("SHRON_UI117") == "1":
                if item == "hide_coat":
                    continue
                if item == "hunter_spear":
                    item, name = "knotted_cudgel", "Узловатая дубина"
            db.add(Item(hut_id=char.hut_id, owner_char_id=char.id, template_code=item, category=category, quantity=qty,
                        genetics={"custom_name":name}, equipped_slot=slot, quality_score=55,
                        durability=remaining,max_durability=cap))
        await db.commit()
    await engine.dispose()

asyncio.run(main())
