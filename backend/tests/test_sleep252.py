"""Directed native admission and non-gameplay operations while occupying the bed.
All changes are to isolated synthetic heroes; no real campaigns or timers.
"""
import asyncio
import time
import uuid
from copy import deepcopy
import pytest
from sqlalchemy import select
from app.core.config import settings
from app.domains.world import fate201 as fate, life153
from app.domains.world.navigation_030 import LIVING_IZBA_NAVMESH
from app.domains.hut import siege226
from app.models.game import Character,Hut,HutPhase,Item,ItemCategory
from .test_package5_integration import test_client,fresh_hut_per_test
from .test_mire060 import make_hero,game_view,command,items_by_code

@pytest.mark.asyncio
async def test_sleep252_locked_actions_and_allowed_stats_equipment_chronicle(test_client,fresh_hut_per_test,monkeypatch):
    client,sessions=test_client
    for name in ("enable_fate201","enable_fate201_new_tales","enable_chronicle158","enable_decision_memory196",
                 "enable_buffy245","enable_buffy_nights246","enable_coop156","enable_coop157","enable_night230",
                 "enable_adventure164","enable_road_content232","five_sparks153_enabled"):
        monkeypatch.setattr(settings,name,True)
    monkeypatch.setattr(settings,"fate201_secret","isolated-sleep-test-secret-for-synthetic-characters")
    hero,headers=await make_hero(client,sessions,hp=34)
    peer,peer_headers=await make_hero(client,sessions,hp=100)
    bed=LIVING_IZBA_NAVMESH.waypoints["wp_bed"]
    async with sessions() as db:
        c=await db.get(Character,hero);c.stamina=17
        c.narrative={**c.narrative,"rest":int(time.time()),"position":list(bed)}
        c.room_location="izba";c.pos_x,c.pos_y=bed[0]/540,bed[1]/960
        profile=fate.profile(c);profile["xp"]=100;fate.set_profile(c,profile)
        h=await db.get(Hut,c.hut_id);hid=h.id;h.phase=HutPhase.NIGHT
        item=Item(owner_char_id=hero,hut_id=hid,category=ItemCategory.WEAPON,template_code="knotted_cudgel",
                  quantity=1,durability=22,max_durability=35,quality_score=47,genetics={"stats":{"dmg_max":8}})
        db.add(item);await db.flush();iid=str(item.id)
        await db.commit()
    start=await game_view(client,headers)
    sleep=await command(client,headers,start["revision"],"bed_sleep")
    assert sleep.status_code==200,sleep.text
    original=sleep.json()
    deadline=original["bedRest"]["sleepUntil"];rev=original["revision"]
    stock=await items_by_code(sessions,hero)
    current=await client.get("/v201/character",headers=headers)
    assert current.status_code==200,current.text
    f_rev=current.json()["revision"]
    body={"revision":f_rev,"operation":str(uuid.uuid4())}
    # Every active representative request denied by the locked server guard.
    endpoints=[
        ("/hut/community",{"code":"fuel","revision":0}),
        ("/hut/onboarding/contribute",{"target":"DOOR"}),
        ("/hut/peddler/trade",{"template_code":"dry_branch"}),
        ("/crafting/craft",{"version":"old","base_item_id":iid}),
        ("/crafting/maintain",{"item_id":iid}),
        ("/crafting/salvage",{"item_id":iid}),
        ("/crafting/use",{"item_id":iid}),
        ("/crafting/transcribe",{"recipe_code":"knotted_cudgel"}),
        ("/v201/tale/start",{**body,"story":fate.STORY}),
        ("/v201/character/cleanse",{**body,"curse":"ash_thirst","method":"rite"}),
        ("/v201/character/last_ferry",{**body,"action":"arm"}),
        ("/hut/buffy/action",{"action":"pet","revision":0}),
        ("/hut/buffy/night246/open",{"revision":0}),
        ("/night/event",{"eventId":"test","choiceId":"0"}),
        ("/night/raid-ready",{"ready":True}),
        ("/coop156/invite",{"targetId":str(peer),"regionId":"rotting_marsh"}),
        ("/coop157/invite",{"targetId":str(peer)}),
    ]
    for url,data in endpoints:
        denied=await client.post(url,headers=headers,json=data)
        assert denied.status_code==409 and "спит" in denied.text,(url,denied.status_code,denied.text)
    for path in ("depart","rest","bed_nap","bed_sleep","down","stove","chest","buffy245:open"):
        blocked=await command(client,headers,rev,path)
        assert blocked.status_code==409 and "спит" in blocked.text,(path,blocked.text)
    blocked=await client.post("/v030/command",headers=headers,json={"revision":rev,"action":"walk","goal":[300,700]})
    assert blocked.status_code==409 and "спит" in blocked.text
    blocked=await client.post("/coop156/invite",headers=peer_headers,json={"targetId":str(hero),"regionId":"rotting_marsh"})
    assert blocked.status_code==409 and "спит" in blocked.text,blocked.text
    # Reading, real equipment mutation, stat allocation and duplicate signed
    # operation continue to function while the whole bed timer is retained.
    for url in ("/hut/snapshot","/chronicle158","/chronicle158/memory","/crafting/book","/v201/character"):
        result=await client.get(url,headers=headers)
        assert result.status_code==200,(url,result.text)
    for equip in (True,False):
        response=await client.post("/crafting/equip",headers=headers,json={"item_id":iid,"equip":equip})
        assert response.status_code==200,response.text
        assert response.json()["snapshot"]["me"]["sleeping251"]
    draft={"revision":f_rev,"delta":{"dexterity":1}}
    preview=await client.post("/v201/character/preview",headers=headers,json=draft)
    assert preview.status_code==200,preview.text
    alloc={**draft,"operation":str(uuid.uuid4()),"quote":preview.json()["quote"]}
    paid=await client.post("/v201/character/allocate",headers=headers,json=alloc)
    assert paid.status_code==200,paid.text
    replay=await client.post("/v201/character/allocate",headers=headers,json=alloc)
    assert replay.status_code==200 and replay.json()==paid.json()
    opened=await command(client,headers,rev,"bed_open")
    assert opened.status_code==200 and opened.json()["revision"]==rev
    assert opened.json()["bedRest"]["sleepUntil"]==deadline
    assert await items_by_code(sessions,hero)==stock
    async with sessions() as db:
        c=await db.get(Character,hero)
        assert c.room_location=="izba" and tuple(c.narrative["position"])==tuple(bed)
        assert c.narrative["bed_sleep_until"]==deadline and not c.narrative.get("edge")
        assert not siege226.eligible(c)
        # Simulate the deadline only; normal server collect below owns reward.
        c.narrative={**c.narrative,"bed_sleep_until":int(time.time())-1}
        await db.commit()
    ready=await game_view(client,headers)
    assert ready["bedRest"]["sleepSeconds"]==0 and ready["bedRest"]["sleepUntil"]
    assert (await command(client,headers,ready["revision"],"depart")).status_code==409
    one,two=await asyncio.gather(*(command(client,headers,ready["revision"],"bed_collect") for _ in range(2)))
    assert one.status_code==two.status_code==200
    assert one.json()["revision"]==two.json()["revision"]
    assert not one.json()["bedRest"]["sleepUntil"]
    assert (await client.get("/hut/snapshot",headers=headers)).json()["me"]["sleeping251"] is False
    assert await items_by_code(sessions,hero)==stock

@pytest.mark.asyncio
async def test_sleep252_legacy_move_reconciles_exact_deadline_without_gain(test_client,fresh_hut_per_test):
    client,sessions=test_client
    hero,headers=await make_hero(client,sessions,hp=34)
    deadline=int(time.time())-1
    async with sessions() as db:
        c=await db.get(Character,hero)
        c.narrative={**c.narrative,"room":"cellar_1","position":[185,765],"bed_sleep_until":deadline,
                     "rest":int(time.time()),"arrive_at":int(time.time())+30}
        c.room_location="cellar_1";c.pos_x,c.pos_y=.4,.8;c.stamina=15
        await db.commit()
    seen=await game_view(client,headers)
    assert seen["room"]=="izba" and tuple(seen["position"])==tuple(LIVING_IZBA_NAVMESH.waypoints["wp_bed"])
    assert seen["bedRest"]["sleepUntil"]==deadline and seen["bedRest"]["sleepSeconds"]==0
    assert seen["selfVitals"]["hp"]==34 and seen["selfVitals"]["stamina"]==15
    wake=await command(client,headers,seen["revision"],"bed_collect")
    assert wake.status_code==200,wake.text
    assert wake.json()["bedRest"]["sleepUntil"]==0

@pytest.mark.asyncio
async def test_sleep252_legacy_conflict_preserves_accepted_road_without_sleep_reward(test_client,fresh_hut_per_test):
    client,sessions=test_client
    hero,headers=await make_hero(client,sessions,hp=34)
    # Native departure owns the route. An obsolete marker can remain in older
    # clients, but must never trap the actor or collect healing on the road.
    first=await game_view(client,headers)
    left=await command(client,headers,first["revision"],"depart")
    assert left.status_code==200,left.text
    async with sessions() as db:
        c=await db.get(Character,hero)
        before=(c.hp,c.stamina,c.narrative["edge"])
        c.narrative={**c.narrative,"bed_sleep_until":int(time.time())-5}
        await db.commit()
    observed=await game_view(client,headers)
    assert observed["edge"]
    async with sessions() as db:
        c=await db.get(Character,hero)
        assert (c.hp,c.stamina,c.narrative["edge"])==before
        assert not c.narrative.get("bed_sleep_until") and c.narrative.get("bed_interrupted")
    back=await command(client,headers,observed["revision"],"home")
    assert back.status_code==200 and not back.json()["edge"]
