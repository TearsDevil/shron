"""Create ten disposable players in the CI loopback database only."""
import asyncio
import os
from urllib.parse import urlsplit
from secrets import randbelow

from sqlalchemy import select
from app.core.config import settings
from app.core.database import AsyncSessionLocal
from app.core.game_data import game_data_manager
from app.domains.hut.service import _allocate_hut_with_lock, HutService
from app.domains.hut.hearth import COST
from app.models.game import HutRoom, User


async def main():
    url = urlsplit(str(settings.database_url))
    if os.environ.get("GITHUB_ACTIONS") != "true" or url.hostname not in ("localhost","127.0.0.1"):
        raise SystemExit("Only disposable CI PostgreSQL")
    await game_data_manager.reload("peer QA")
    ids = [1000000000+randbelow(500000000), 1500000000+randbelow(500000000)]
    ids.extend(2000000000+i*10000000+randbelow(10000000) for i in range(8))
    async with AsyncSessionLocal() as db:
        assert not await db.scalar(select(User.id).where(User.tg_id.in_(ids)))
        chars = [(await HutService.get_or_create_player_session(db, uid, None, name))[1]
                 for uid,name in zip(ids,["Родан","Веста","Агафья","Степан","Иван","Марья","Егор","Дарья","Кузьма","Пётр"])]
        house = await _allocate_hut_with_lock(db,0)
        house.shared_storage = {"dry_branch":COST+2}
        room = await db.scalar(select(HutRoom).where(HutRoom.hut_id==house.id,HutRoom.room_code=="cellar_1"))
        room.is_unlocked = True
        for char, x in zip(chars,[185,415,210,230,250,270,290,310,330,350]):
            char.onboarding_step = 5
            char.customization_completed = True
            char.hut_id = house.id
            char.pos_x,char.pos_y = x/540,765/960
            char.narrative = {"resident":True,"position":[x,765],"revision":0}
        from app.domains.combat.service import grant_item_to_character
        from app.models.game import Item
        owner = chars[2].id
        for code in ("knotted_cudgel","spiked_club"):
            await grant_item_to_character(db, owner, house.id, code, "WEAPON", 1)
        players = [c.user_id for c in chars]
        await db.commit()

    from fastapi import HTTPException
    from app.api.hut import CommunityAction, community

    async def take(uid, rev, code="take_branch"):
        async with AsyncSessionLocal() as session:
            try:
                result = await community(CommunityAction(revision=rev, code=code), uid, session)
                return result["snapshot"]
            except HTTPException as error:
                assert error.status_code == 409, error
                return error.detail

    pair = await asyncio.gather(*(take(uid, 0) for uid in players[:2]))
    assert sum(isinstance(x, dict) for x in pair) == 1, pair
    i = next(i for i, x in enumerate(pair) if isinstance(x, dict))
    snap = pair[i]
    assert snap["hut"]["shared_storage"]["dry_branch"] == COST+1
    assert snap["hut"]["world_flags"]["ledger053"][0]["delta"] == {"dry_branch":-1}
    assert "issued053" not in snap["hut"]["world_flags"]
    assert "изменились" in await take(players[i], 0)
    assert "Сегодня" in await take(players[i], 1)
    assert "запас" in await take(players[1-i], 1)
    returned = await take(players[i], 1, "dry_branch")
    assert returned["hut"]["shared_storage"]["dry_branch"] == COST+2
    assert len(returned["hut"]["world_flags"]["ledger053"]) == 2
    assert "Сегодня" in await take(players[i], 2)
    fixed = await take(players[1-i], 2, "reinforce")
    assert fixed["hut"]["world_flags"]["repairs053"][fixed["me"]["id"]] == 15
    assert "изменились" in await take(players[1-i], 2, "reinforce")
    print("053: race, reserve, replay, daily limit, return and ledger passed", file=__import__("sys").stderr)
    assert "нет материала" in await take(players[2], 3, "bog_amber")
    from app.domains.crafting.service import CraftingService

    async def equipment():
        async with AsyncSessionLocal() as db:
            rows = await db.scalars(select(Item).where(Item.owner_char_id == owner))
            return {row.id:(row.template_code,row.quantity,row.equipped_slot) for row in rows}

    async def equip(uid, key, wear=True):
        async with AsyncSessionLocal() as db:
            try:
                result = await CraftingService.toggle_equip_item(db,uid,key,wear)
                return result["equipped_slot"]
            except HTTPException as error:
                return error.status_code

    before = await equipment()
    first,second = [next(k for k,v in before.items() if v[0]==code) for code in ("knotted_cudgel","spiked_club")]
    assert await equip(players[3],first)==404
    assert await equip(players[2],first)=="MAIN_HAND"
    assert await equip(players[2],first)=="MAIN_HAND"
    assert await equip(players[3],first,False)==404
    assert (await equipment())[first][2]=="MAIN_HAND"
    await asyncio.gather(equip(players[2],first),equip(players[2],second))
    after = await equipment()
    assert sum(v[2]=="MAIN_HAND" for v in after.values())==1
    assert {k:v[:2] for k,v in after.items()}=={k:v[:2] for k,v in before.items()}
    print("057: owner, shortage, concurrent equip, replay and quantities passed",file=__import__("sys").stderr)
    print(*ids)


asyncio.run(main())
