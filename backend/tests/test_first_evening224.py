"""Signed native first-evening acceptance, isolated PostgreSQL only."""
import asyncio
import uuid
import time
from collections import Counter
from sqlalchemy import select
import pytest
from app.core.config import settings
from app.domains.world import first_evening224, origin222
from app.models.game import Character, Hut, Item, ItemCategory
from .test_prologue217 import auth,getstate,execute,test_client,BOT

MODELS=[
 ("preset_m_hunter_0","hunter",100,105,1,"hunter"),
 ("preset_m_wanderer_0","wanderer",100,110,1,None),
 ("preset_m_guardsman_0","rogue_guardsman",105,100,1,None),
 ("preset_m_fisherman_0","fisherman",100,108,1,None),
 ("preset_f_herbalist_0","herbalist",104,100,1,"herbalist"),
 ("preset_f_craftsman_0","craftsman",100,100,2,None),
 ("preset_f_fisher_0","fisherman",100,108,1,None),
 ("preset_f_scout_0","hunter",100,105,1,"hunter"),
 ("preset_f_leatherworker_0","craftsman",100,100,2,None),
]


def flags(monkeypatch):
    monkeypatch.setattr(settings,"app_env","development")
    monkeypatch.setattr(settings,"bot_token",BOT)
    monkeypatch.setattr(settings,"enable_first_evening224",True)
    monkeypatch.setattr(settings,"enable_origin222",True)
    monkeypatch.setattr(settings,"five_sparks153_enabled",True)
    monkeypatch.setattr(settings,"enable_fate201",True)
    monkeypatch.setattr(settings,"fate201_secret","private-local-only-224-native-test-secret")


async def denied(client,h,state,action,**kw):
    r=await client.post("/v030/command",headers=h,json={"revision":state["revision"],"action":action,**kw})
    assert r.status_code==409,(action,r.text)
    assert (await getstate(client,h))["revision"]==state["revision"]


async def enter(client,monkeypatch,preset="preset_m_hunter_0",origin="hunter",*,warm=None,sessions=None):
    flags(monkeypatch)
    uid=uuid.uuid4().int%2**48
    h,me=await auth(client,uid,"Испытатель")
    if warm:
        async with sessions() as db:
            char=await db.get(Character,uuid.UUID(me["id"]))
            house=await db.get(Hut,char.hut_id)
            house.world_flags={"stove044":{"until":int(time.time())+3600,"fires":1}}
            await db.commit()
    initial=await getstate(client,h)
    assert initial["firstEvening224"] and not initial["intro224Seen"]
    assert [r["id"] for r in initial["intro224"]["pages"]]==["road","rescue","wake"]
    obsolete=await client.post("/hut/onboarding/stoke-stove",headers=h,json={"choice":"DARING"})
    assert obsolete.status_code==409
    await denied(client,h,initial,preset,name="Испытатель",origin=origin)
    opened=await execute(client,h,initial,"intro224_seen")
    assert opened["intro224Seen"] and opened["revision"]==initial["revision"]+1
    peer,me2=await auth(client,uid,"Испытатель")
    assert me2["id"]==me["id"]
    # A second old device sees the same generation, not a second player or grant.
    replay=await execute(client,peer,initial,"intro224_seen")
    assert replay["revision"]==opened["revision"]
    assert opened["personalStove224"]==("BURNING" if warm else "COLD") or not warm
    st=await execute(client,h,opened,preset,name="Испытатель",origin=origin)
    return uid,h,me,st


@pytest.mark.parametrize("preset,origin,hp,stamina,craft,job",MODELS)
async def test_nine_native_presets_origin_once(test_client,monkeypatch,preset,origin,hp,stamina,craft,job):
    client,_=test_client
    uid,h,me,st=await enter(client,monkeypatch,preset,origin)
    _,new=await auth(client,uid,"Испытатель")
    assert new["appearance"]["preset"]==preset and new["appearance"]["origin"]==origin
    assert new["appearance"][origin222.MARKER]==1
    assert (new["max_hp"],new["max_stamina"],new["skills"]["crafting"]["level"])==(hp,stamina,craft)
    if craft==2:assert new["skills"]["crafting"]["exp"]>=50
    if job:assert new["skills"]["profession_"+job]=={"exp":2,"level":1}
    assert st["heroMax217"]=={"hp":hp,"energy":stamina}
    replay=await execute(client,h,{**st,"revision":st["revision"]-1},preset,name="Испытатель",origin=origin)
    assert replay["revision"]==st["revision"]
    _,again=await auth(client,uid,"Испытатель")
    assert again["skills"]==new["skills"] and again["appearance"]==new["appearance"]


async def to_bench(client,monkeypatch,sessions,*,preset="preset_m_hunter_0",origin="hunter",warm=False):
    uid,h,me,st=await enter(client,monkeypatch,preset,origin,warm=warm,sessions=sessions)
    async def step(action):
        nonlocal st,h
        old=st
        st=await execute(client,h,st,action)
        # Actual new login after every confirmed step; stale retry does not repeat.
        h,_=await auth(client,uid,"Испытатель")
        again=await getstate(client,h)
        assert again["revision"]==st["revision"] and again.get("action")==st.get("action")
        replay=await execute(client,h,old,action)
        assert replay["revision"]==st["revision"]
        st=again
    for action in ("approach_stove142","where_am_i","go_stove","confirm_stove","stove_inspected",
                   "tinder_collected","firewood_collected"):
        await step(action)
    if warm:assert st["label"]=="Поддержать огонь"
    await step("stove_lit")
    assert "пять жизней" in st["dialogue"]["text"]
    assert "сухой сук и лыко" in st["dialogue"]["text"]
    await step("search_key")
    await step("depart")
    await step("boundary_stone")
    await step("trace_runes_quietly" if warm else "clear_moss_around_base")
    assert st["edge"]["key"]
    if warm:
        # Return with only the key, not the ingredients. Actual second visit
        # keeps the key and doesn't pretend that the tutorial craft is ready.
        await step("home")
        assert st["action"]=="depart"
        await denied(client,h,st,"cellar_key_found")
        await step("depart")
        assert st["edge"]["purpose224"]=="materials"
    await step("fallen_birch")
    await step("pry_bark_with_tool_or_hand")
    assert st["edge"]["bag"]["dry_branch"]["qty"]>=1 and st["edge"]["bag"]["bast"]["qty"]>=1
    for action in ("home","cellar_key_found","hatch_unlocked","descended_to_cellar_1","workbench_inspected"):
        await step(action)
    assert st["craft224"]["recipe"]=="knotted_cudgel"
    assert st["craft224"]["ready"] and st["action"]=="first_weapon_crafted"
    return uid,h,me,st


async def bag(sessions,me):
    async with sessions() as db:
        return (await db.scalars(select(Item).where(Item.owner_char_id==uuid.UUID(me["id"])))).all()


@pytest.mark.parametrize("preset,origin,warm,lose",[
 ("preset_m_hunter_0","hunter",False,False),
 ("preset_f_craftsman_0","craftsman",True,True)])
async def test_native_first_evening_actual_gather_craft_return_and_repeat(test_client,monkeypatch,preset,origin,warm,lose):
    client,sessions=test_client
    uid,h,me,st=await to_bench(client,monkeypatch,sessions,preset=preset,origin=origin,warm=warm)
    if lose:
        # Deliberate synthetic empty inventory stress; no stage/event/loot injected.
        async with sessions() as db:
            for item in (await db.scalars(select(Item).where(Item.owner_char_id==uuid.UUID(me["id"])))).all():
                if item.category==ItemCategory.RESOURCE:await db.delete(item)
            await db.commit()
        st=await getstate(client,h)
        assert not st["craft224"]["ready"] and st["action"]=="gather_materials224"
        for action in ("gather_materials224","fallen_birch","pry_bark_with_tool_or_hand","home"):
            st=await execute(client,h,st,action)
        assert st["craft224"]["ready"]
    before=Counter({r.template_code:r.quantity for r in await bag(sessions,me) if r.category==ItemCategory.RESOURCE})
    # Direct old crafting endpoint cannot bypass the private bench revision.
    rows=await bag(sessions,me)
    mids={r.template_code:str(r.id) for r in rows if r.category==ItemCategory.RESOURCE}
    bypass=await client.post("/crafting/craft",headers=h,json={"version":"old","base_item_id":mids["dry_branch"],"binding_item_id":mids["bast"]})
    assert bypass.status_code==409
    same=st
    responses=await asyncio.gather(*(client.post("/v030/command",headers=h,json={"revision":same["revision"],"action":"first_weapon_crafted"}) for _ in range(2)))
    assert all(r.status_code==200 for r in responses),[r.text for r in responses]
    st=await getstate(client,h)
    assert st["revision"]==same["revision"]+1
    actual=st["craft224"]["craftedItem"]
    assert actual["id"] and actual["genetics"]["stats"]
    after=Counter({r.template_code:r.quantity for r in await bag(sessions,me) if r.category==ItemCategory.RESOURCE})
    assert before["dry_branch"]-after["dry_branch"]==1 and before["bast"]-after["bast"]==1
    assert sum(r.template_code=="knotted_cudgel" for r in await bag(sessions,me))==1
    st=await execute(client,h,st,"first_weapon_equipped")
    assert next(i for i in await bag(sessions,me) if str(i.id)==actual["id"]).equipped_slot=="MAIN_HAND"
    _,now=await auth(client,uid,"Испытатель")
    assert now["skills"]["profession_carpenter"]["exp"]>0
    from app.domains.world import fate201
    assert now["skills"][fate201.KEY]["xp"]>=12
    if origin=="craftsman":assert now["skills"]["crafting"]["level"]>=2
    for action in ("ready_night","upstairs","door_exited","depart","fallen_birch","pry_bark_with_tool_or_hand","home",
                   "first_expedition_resolved","door_entered","loot_deposited_to_chest"):
        st=await execute(client,h,st,action)
        h,_=await auth(client,uid,"Испытатель")
        assert (await getstate(client,h))["revision"]==st["revision"]
    while not st["done"]:
        action=st["dialogue"]["choices"][0]["id"] if st.get("dialogue") else st["action"]
        st=await execute(client,h,st,action)
    assert st["intro224Seen"] and st["initialRoute224"]
    assert [r["id"] for r in st["roads"]["regions"]]==["REG_045_BLACKWOODS"]
    assert st["roads"]["completed"]==0 and not st.get("mire")
    items=await bag(sessions,me)
    assert sum(r.template_code=="knotted_cudgel" for r in items)==1
    assert str(next(r.id for r in items if r.template_code=="knotted_cudgel"))==actual["id"]
    assert sum(r.quantity for r in items if r.template_code=="raw_firewood")>=2
    await denied(client,h,st,"depart:road:1:0")
    await denied(client,h,st,"depart:rotting_marsh")
    # Empty bag, broken gear stress after training; normal native short route.
    async with sessions() as db:
        for row in (await db.scalars(select(Item).where(Item.owner_char_id==uuid.UUID(me["id"])))).all():
            if row.category==ItemCategory.RESOURCE:await db.delete(row)
            elif row.template_code=="knotted_cudgel":row.durability=0
        await db.commit()
    st=await execute(client,h,st,"depart:overgrown_edge")
    st=await execute(client,h,st,"explore")
    assert st["edge"]["event"]["id"]=="PROP_042_EVT_OE_04"
    st=await execute(client,h,st,"c2")
    assert {k:v["qty"] for k,v in st["edge"]["bag"].items()}=={"dry_branch":1,"bast":1}
    st=await execute(client,h,st,"home")
    recovered=await bag(sessions,me)
    assert sum(i.quantity for i in recovered if i.template_code=="dry_branch")>=1
    assert sum(i.quantity for i in recovered if i.template_code=="bast")>=1
    repair=await client.post("/crafting/maintain",headers=h,json={"item_id":actual["id"]})
    assert repair.status_code==200,repair.text
    assert next(i for i in await bag(sessions,me) if str(i.id)==actual["id"]).durability>0
    initial=await getstate(client,h)
    assert initial["initialRoute224"]
    # A *credited*, complete three-decision native regional excursion must
    # still not unlock a second territory. No road_count or flag is seeded.
    from app.domains.world import expedition
    monkeypatch.setattr(expedition.random,"random",lambda:0.99)  # stable no ambush for the route-credit test, native event outcomes
    st=await execute(client,h,initial,"depart:road:0:0")
    for _ in range(3):
        st=await execute(client,h,st,"path:0")
        e=st["edge"]
        choice=next(c for c in e["event"]["choices"] if not c.get("supplies"))
        st=await execute(client,h,st,choice["id"])
    assert st["edge"]["complete"]
    st=await execute(client,h,st,"home")
    assert st["roads"]["completed"]==1
    assert st["initialRoute224"] and [r["id"] for r in st["roads"]["regions"]]==["REG_045_BLACKWOODS"]
    await denied(client,h,st,"depart:road:1:0")
    if warm:
        # First local large-story ending from a genuine second trip, no seeded
        # stage, choice, outcome or road counter. Pin only the ordinary offer
        # roll for reproducibility; stop early afterwards, so no extra region.
        from app.domains.world import adventure164
        from .test_adventure164 import get_story,possible_paths,follow
        monkeypatch.setattr(settings,"enable_adventure164",True)
        monkeypatch.setattr(adventure164,"encounter_roll",lambda *_:0)
        st=await execute(client,h,st,"depart:road:0:0")
        st=await execute(client,h,st,"path:0")
        choice=next(c for c in st["edge"]["event"]["choices"] if not c.get("supplies"))
        st=await execute(client,h,st,choice["id"])
        offer=st["edge"]["adventureOffer164"]
        assert offer["id"]=="side164:open:ADV_164_05_LAST_FIRE"
        story=get_story("ADV_164_05_LAST_FIRE")
        st=await execute(client,h,st,offer["id"])
        path=next(possible_paths(story,lambda _,c:c.get("ending_id")=="END_164_05_FREE"))
        st=await follow(client,h,st,story,path,concur_last=True)
        if st.get("edge"):st=await execute(client,h,st,"home")
        h,_=await auth(client,uid,"Испытатель")
        st=await getstate(client,h)
        assert st["initialRoute224"] and st["roads"]["completed"]==1
        assert [r["id"] for r in st["roads"]["regions"]]==["REG_045_BLACKWOODS"]
        async with sessions() as db:
            actor=await db.get(Character,uuid.UUID(me["id"]))
            assert actor.narrative["roadStories164"][story["id"]]["endings"]==["END_164_05_FREE"]


async def test_old_selected_hero_not_rewritten_when_new_intro_or_origins_enabled(test_client,monkeypatch):
    client,_=test_client
    flags(monkeypatch)
    monkeypatch.setattr(settings,"enable_first_evening224",False)
    monkeypatch.setattr(settings,"enable_origin222",False)
    uid=uuid.uuid4().int%2**48
    h,pre=await auth(client,uid,"Старое сохранение")
    st=await getstate(client,h)
    assert not st.get("firstEvening224")
    await execute(client,h,st,"preset_f_herbalist_0",name="Старое сохранение",origin="herbalist")
    _,old=await auth(client,uid,"Старое сохранение")
    monkeypatch.setattr(settings,"enable_first_evening224",True)
    monkeypatch.setattr(settings,"enable_origin222",True)
    h,new=await auth(client,uid,"Старое сохранение")
    assert not (await getstate(client,h)).get("firstEvening224")
    for k in ("id","appearance","skills","max_hp","max_stamina"):
        assert old[k]==new[k]


async def test_new_private_rest_is_authoritative_and_never_away(test_client,monkeypatch):
    client,sessions=test_client
    uid,h,me,st=await enter(client,monkeypatch)
    ident=uuid.UUID(me["id"])
    async with sessions() as db:
        char=await db.get(Character,ident)
        char.hp=75
        char.stamina=53
        char.narrative={**char.narrative,"rest":int(time.time())-60,"rest_h":0,"rest_s":0}
        await db.commit()
    responses=await asyncio.gather(*[client.get("/hut/snapshot" if i%2 else "/v030/snapshot",headers=h) for i in range(12)])
    # Server snapshots may arrive out of order, but no elapsed credit is
    # duplicated and both entry points project the same authoritative values.
    for r in responses:
        assert r.status_code==200,r.text
        data=r.json(); v=data.get("me") or data["selfVitals"]
        assert (v["hp"],v["stamina"])==(77,59),v
    _,returned=await auth(client,uid,"Испытатель")
    assert (returned["hp"],returned["stamina"])==(77,59)
    st=await getstate(client,h)
    for action in ("approach_stove142","where_am_i","go_stove","confirm_stove","stove_inspected",
                   "tinder_collected","firewood_collected","stove_lit","search_key","depart","fallen_birch"):
        st=await execute(client,h,st,action)
    before=st["selfVitals"]
    async with sessions() as db:
        char=await db.get(Character,ident)
        char.narrative={**char.narrative,"rest":int(time.time())-4000}
        await db.commit()
    h,again=await auth(client,uid,"Испытатель")
    assert (again["hp"],again["stamina"])==(before["hp"],before["stamina"])
    st=await getstate(client,h)
    assert (st["selfVitals"]["hp"],st["selfVitals"]["stamina"])==(before["hp"],before["stamina"])
    st=await execute(client,h,st,"retreat")
    st=await execute(client,h,st,"home")
    assert (st["selfVitals"]["hp"],st["selfVitals"]["stamina"])==(before["hp"],before["stamina"])

# Native auth keeps neighbors within this test but never reuses a prior test's hut.
from tests.test_package5_integration import fresh_hut_per_test
pytestmark = pytest.mark.usefixtures("fresh_hut_per_test")
