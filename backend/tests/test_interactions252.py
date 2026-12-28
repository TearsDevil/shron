"""Cross-feature native transaction: authored relic + legacy curse + Buffy + communal sleep.
Directed old-state fixtures on isolated PostgreSQL, never real players.
"""
import asyncio,time
from copy import deepcopy
import pytest
from app.core.config import settings
from app.core.game_data import game_data_manager
from app.models.game import Character,Hut,Item
from app.domains.world import relic252,fate201,buffy245_rewards,marineris234w,felix212,sparks153
from .test_orders252 import seed,send,get
from .test_mire060 import ok,command,game_view,items_by_code
from .test_package5_integration import test_client,fresh_hut_per_test
pytestmark=pytest.mark.usefixtures("fresh_hut_per_test")

@pytest.mark.asyncio
async def test_order_relic_buffy_curse_and_legacy_memory_on_one_sleep(test_client,monkeypatch):
    for k in ("enable_relic252","enable_stove222","five_sparks153_enabled","enable_buffy245"):
        monkeypatch.setattr(settings,k,True)
    c,dbs=test_client;cid,h=await seed(c,dbs)
    assert (await send(c,h,0,"dry_bed")).status_code==200
    now=int(time.time())
    from app.domains.world.navigation_030 import LIVING_IZBA_NAVMESH
    async with dbs() as db:
        ch=await db.get(Character,cid);house=await db.get(Hut,ch.hut_id)
        house.world_flags={"stove044":{"until":now+3000,"fires":1}}
        raw=deepcopy(ch.narrative)
        raw.update(position=list(LIVING_IZBA_NAVMESH.waypoints["wp_bed"]),rest=now)
        raw[buffy245_rewards.KEY]={"claims":["test-prior"],"pending":{"insomnia":True},"used":{}}
        raw[marineris234w.STATE]={"trust":3,"flags":["known"],"gifts":["brooch"]}
        raw[felix212.KEY]={"trust":1,"seen":["prior"]}
        raw[sparks153.KEY]={"sparks":3,"lastRestoreAt":now}
        raw[fate201.CONDITIONS]={"step":0,"curses":{"sleepless":{"until_step":100,"until_at":now+3000}},"cooldowns":{}}
        d=relic252.DATA["250_boots"]
        relic=relic252.new_item(ch,"250_boots",game_data_manager.current.recipes_riddles.recipes[d["base"]])
        relic.equipped_slot=d["slot"]
        for _ in range(3): relic252.trigger(ch,relic)
        relic252.mutable(raw)["claims"]["250_boots"]=str(relic.id)
        memories={key:deepcopy(raw[key]) for key in (marineris234w.STATE,felix212.KEY,sparks153.KEY,fate201.CONDITIONS)}
        ch.narrative=raw;ch.hp=70;ch.stamina=10;rid=relic.id;db.add(relic);await db.commit()
    stocks=await items_by_code(dbs,cid)
    v=await ok(c,h,await game_view(c,h),"bed_sleep")
    assert v["bedRest"]["duration"]==270
    assert (await command(c,h,v["revision"],"depart:road:0:0")).status_code==409
    # Controlled deadline only; no offline clock windfall.
    async with dbs() as db:
        ch=await db.get(Character,cid);raw=deepcopy(ch.narrative)
        raw["bed_sleep_until"]=int(time.time())-1;raw["rest"]=int(time.time());raw["rest_h"]=raw["rest_s"]=0
        ch.narrative=raw;ch.stamina=10;await db.commit()
    before=await game_view(c,h)
    async with dbs() as db:
        ch=await db.get(Character,cid);initial=ch.stamina;maximum=ch.max_stamina
    a,b=await asyncio.gather(command(c,h,before["revision"],"bed_collect"),command(c,h,before["revision"],"bed_collect"))
    assert a.status_code==b.status_code==200,(a.text,b.text)
    async with dbs() as db:
        ch=await db.get(Character,cid);row=await db.get(Item,rid)
        # One shared sleepless effect (not quarter); Buffy insomnia once after recovery.
        expected=initial+max(1,(maximum-initial)//2)-5
        assert expected<=ch.stamina<=expected+1,(expected,ch.stamina)
        assert relic252.state(row)["phase"]=="awake" and relic252.state(row)["uses"]==3
        assert ch.narrative[buffy245_rewards.KEY]["used"]["insomnia"] is True
        assert ch.narrative[marineris234w.STATE]==memories[marineris234w.STATE]
        assert ch.narrative[felix212.KEY]==memories[felix212.KEY]
        assert ch.narrative[sparks153.KEY]["sparks"]==3
        assert ch.narrative[fate201.CONDITIONS]["curses"]==memories[fate201.CONDITIONS]["curses"]
    assert (await get(c,h))["last"]["used"]
    assert (await items_by_code(dbs,cid))==stocks
