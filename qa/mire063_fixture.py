"""Give only known local mobile synthetic heroes reproducible equipment/rest."""
import asyncio
import os
import re
import sys
import time
from urllib.parse import urlparse

from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.models.game import Character, CharacterStatus, Item, ItemCategory, User


async def main():
    mode, tg = sys.argv[1], int(sys.argv[2])
    target = os.environ["DATABASE_URL"]
    url = urlparse(target)
    assert os.environ.get("APP_ENV")=="development" and os.environ.get("MIRE063_MODE")=="on"
    assert url.hostname=="127.0.0.1" and re.fullmatch(r"/shron_mire063(?:_[a-z0-9_]+)?",url.path) and not url.query
    assert tg in {1700630320,1700630390,1700630402}
    engine = create_async_engine(target)
    try:
        async with async_sessionmaker(engine)() as db:
            char = await db.scalar(select(Character).join(User).where(User.tg_id == tg).with_for_update(of=Character))
            assert char is not None and char.onboarding_step == 5 and not (char.narrative or {}).get("edge")
            raw = dict(char.narrative or {})
            s = raw.get("mire_boss063") or {}
            assert s.get("atHut",True) and s.get("status") not in {"combat","return","decision"}
            if mode == "low":
                assert s.get("discovered")
                char.hp = 19
                char.stamina = char.max_stamina
                # Explicit defeat fixture starts now; do not heal the fixture
                # with the previous setup’s simulated elapsed rest.
                raw.update(rest=int(time.time()),rest_s=0,rest_h=0)
                char.narrative=raw
            else:
                # QA-only stabilization between encounters; never alters any
                # evidence, outcome, skills, story state, round, or winner.
                char.hp = char.max_hp
                char.stamina = char.max_stamina
                char.status = CharacterStatus.IDLE
                raw["rest"] = int(time.time())-3000
                if raw.get("recover_until"):
                    raw["recover_until"] = int(time.time())-1
                char.narrative = raw
                items = list((await db.scalars(select(Item).where(Item.owner_char_id==char.id).with_for_update())).all())
                for i in items:
                    if i.equipped_slot:
                        i.durability=i.max_durability
                if mode=="kit":
                    for i in items:
                        if i.equipped_slot=="MAIN_HAND":
                            i.equipped_slot=None
                    db.add(Item(owner_char_id=char.id,hut_id=char.hut_id,category=ItemCategory.WEAPON,
                                template_code="hunter_spear",equipped_slot="MAIN_HAND",durability=60,
                                max_durability=60,quality_score=60,genetics={"custom_name":"Копьё межи"}))
                    db.add(Item(owner_char_id=char.id,hut_id=char.hut_id,category=ItemCategory.ARMOR,
                                template_code="hide_coat",equipped_slot="BODY",durability=55,
                                max_durability=55,quality_score=55,genetics={"custom_name":"Куртка ходока"}))
                    db.add(Item(owner_char_id=char.id,hut_id=char.hut_id,category=ItemCategory.CONSUMABLE,
                                template_code="field_wrap",quantity=2,genetics={"custom_name":"Лыковая повязка"}))
            await db.commit()
    finally:
        await engine.dispose()


if __name__=="__main__":
    asyncio.run(main())
