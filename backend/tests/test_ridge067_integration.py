"""No database other than explicit numeric-loopback shron_mire063_ridge067."""
import asyncio
import os
from urllib.parse import urlparse

import pytest
from sqlalchemy import select
from sqlalchemy.engine import make_url

from app.core.config import settings
from app.domains.world import mire063, ridge067
from app.models.game import Character, HutRoom, Item, ItemCategory
from .test_mire060 import make_hero, items_by_code
from .test_package5_integration import test_client

PATH = "/v067/ridge"
pytestmark = pytest.mark.asyncio


@pytest.fixture
def isolated(test_client,monkeypatch):
    url=urlparse(os.getenv("SHRON_TEST_DATABASE_URL",""))
    if url.hostname not in {"127.0.0.1","::1"} or url.path!="/shron_mire063_ridge067":
        pytest.skip("Only the named disposable Ridge DB")
    monkeypatch.setattr(settings,"app_env","development")
    monkeypatch.setattr(settings,"enable_ridge067",True)
    return test_client


async def prepare(client,sessions,decision,*,ready=True,pending=False):
    key,headers=await make_hero(client,sessions)
    async with sessions() as db:
        character=await db.get(Character,key)
        saved=mire063.initial()
        saved.update(status="pending" if pending else "complete", readyForNext=ready,
                     decision=decision,defeated=[mire063.BOSS],atHut=True)
        character.narrative={**character.narrative,mire063.KEY:saved,"old_preserved":1}
        character.stamina=character.max_stamina
        character.hp=character.max_hp
        await db.commit()
    return key,headers,saved


async def get(c,h):
    r=await c.get(PATH,headers=h)
    assert r.status_code==200,r.text
    return r.json()


async def post(c,h,v,action):
    return await c.post(PATH+"/command",headers=h,json={"revision":v["revision"],"action":action})


async def go(c,h,v,action):
    r=await post(c,h,v,action)
    assert r.status_code==200,(action,v,r.text)
    new=r.json()
    assert new["revision"]==v["revision"]+1 and new["applied"]
    return new


@pytest.mark.parametrize("branch,pending,route",[("restore",False,"ridge_high"),("burn",False,"ridge_low"),("secret",True,"ridge_low")])
async def test_old_saves_reach_ridge_once(isolated,branch,pending,route):
    c,ss=isolated
    id,h,old=await prepare(c,ss,branch,pending=pending)
    v=await get(c,h)
    assert v["step"]=="briefing" and v["title"]==ridge067.BRANCHES[branch][0]
    for action in ("talk","read_signal_track","depart",route):
        v=await go(c,h,v,action)
    if route=="ridge_low":
        v=await go(c,h,v,route)
    assert v["step"]=="markers"
    assert (await c.get("/v030/snapshot",headers=h)).json()["ridgeStory"]["mustResume"]
    assert (await c.post("/v030/command",headers=h,json={"revision":0,"action":"depart:overgrown_edge"})).status_code==409
    assert (await post(c,h,v,"prepare_boss")).status_code==409
    for action in ("avoid","take_slate","check_marks","avoid","take_felt","trace_tracks","avoid","take_bronze","read_ledger","avoid","inspect_tower"):
        if action=="take_felt":
            v=await go(c,h,v,"home")
            v=await go(c,h,v,"craft_marker")
            assert (await items_by_code(ss,id))["ridge_trail_marker"]==1
            v=await go(c,h,v,"resume")
        v=await go(c,h,v,action)
    async def encyclopedia():
        result = await c.get("/v084/bestiary", headers=h)
        assert result.status_code == 200
        return {entry["id"]: entry for entry in result.json()["entries"] if entry["known"]}
    # Avoided foes and fictional old-save victories remain undiscovered.
    assert await encyclopedia() == {}
    # First attempt safely retreats. The same saved clues remain on refresh and after resuming.
    v=await go(c,h,v,"prepare_boss")
    assert await get(c,h)=={**v,"applied":False}
    v=await go(c,h,v,"retreat")
    heard = (await encyclopedia())["deaf_bellringer"]
    assert heard["encounters"] == 1 and heard["wins"] == 0 and not heard["victory"] and not heard["studied"]
    assert v["outcome"]=={"kind":"retreat","enemyId":"deaf_bellringer"}
    assert (await get(c,h))["outcome"]==v["outcome"]
    assert not v["reward"]
    clues=v["clues"]
    v=await go(c,h,v,"home")
    assert v["step"]=="paused" and v["clues"]==clues
    v=await go(c,h,v,"craft_cloak")
    v=await go(c,h,v,"resume")
    v=await go(c,h,v,"prepare_boss")
    phases=set()
    for _ in range(30):
        if v["step"]!="battle":
            break
        combat=v["battle"]
        phases.add(combat["enemy"]["phase"]["number"])
        intent=combat["enemy"]["intent"]["id"]
        tactic={"listen":"flank","swing":"flank","bell":"cover","rampage":"cover","rest":"heavy"}.get(intent,"guard")
        state=await c.get(PATH,headers=h)
        assert state.json()["battle"]["enemy"]["intent"]==combat["enemy"]["intent"]
        if combat["opening"] and combat["player"]["stamina"]>=10:
            tactic="heavy"
        if intent=="rest" and combat["player"]["stamina"]<10:
            tactic="attack" if combat["player"]["stamina"]>=3 else "cover"
        v=await go(c,h,v,tactic)
    assert phases=={1,2,3} and v["step"]=="decision",v
    published = (await encyclopedia())["deaf_bellringer"]
    assert published["encounters"] == 2 and published["wins"] == 1 and published["studied"]
    assert published["trophy"]["owned"] is False and "lore" in published and "guide" in published
    assert v["outcome"]=={"kind":"victory","enemyId":"deaf_bellringer"}
    assert not v["reward"]
    v=await go(c,h,v,"silent")
    v=await go(c,h,v,"home")
    assert v["consequence"]==ridge067.CONSEQUENCES[branch]
    assert v["outcome"]=={"kind":"home"}
    assert not v["reward"]
    assert not (await items_by_code(ss,id))[ridge067.TROPHY["code"]]
    r=await asyncio.gather(post(c,h,v,"report"),post(c,h,v,"report"))
    assert [a.status_code for a in r]==[200,200]
    assert sum(a.json()["applied"] for a in r)==1
    assert all(a.json()["reward"]==ridge067.TROPHY["name"] and "outcome" not in a.json() for a in r)
    assert (await items_by_code(ss,id))[ridge067.TROPHY["code"]]==1
    assert (await encyclopedia())["deaf_bellringer"]["trophy"]["owned"] is True
    async with ss() as db:
        char=await db.get(Character,id)
        assert char.narrative[mire063.KEY]==old
        assert char.narrative["old_preserved"]==1
        assert len((await db.scalars(select(Item).where(Item.owner_char_id==id,Item.template_code==ridge067.TROPHY["code"]))).all())==1


async def test_flag_production_and_unreported_gate(isolated,monkeypatch):
    c,ss=isolated
    _,h,_=await prepare(c,ss,"restore",ready=False)
    assert (await c.get(PATH,headers=h)).status_code==404
    _,h,_=await prepare(c,ss,"restore")
    monkeypatch.setattr(settings,"enable_ridge067",False)
    assert (await c.get(PATH,headers=h)).status_code==404
    monkeypatch.setattr(settings,"enable_ridge067",True)
    monkeypatch.setattr(settings,"app_env","production")
    assert not ridge067.isolated(make_url(os.environ["SHRON_TEST_DATABASE_URL"]))
    assert (await c.get(PATH,headers=h)).status_code in {401,404}


async def test_supply_is_charged_once_for_same_revision(isolated):
    c,ss=isolated
    id,h,_=await prepare(c,ss,"restore")
    async with ss() as db:
        char=await db.get(Character,id)
        db.add(Item(owner_char_id=id,hut_id=char.hut_id,template_code="field_wrap",
                    quantity=2,category=ItemCategory.CONSUMABLE))
        await db.commit()
    v=await get(c,h)
    for act in ("talk","read_signal_track","depart","ridge_high","face"):
        v=await go(c,h,v,act)
    assert (await post(c,h,v,"field_wrap")).status_code==409
    assert (await items_by_code(ss,id))["field_wrap"]==2
    for _ in range(5):
        if v["battle"]["player"]["hp"]<v["battle"]["player"]["maxHp"]:
            break
        v=await go(c,h,v,"attack")
    assert v["battle"]["player"]["hp"]<v["battle"]["player"]["maxHp"]
    receipts=await asyncio.gather(post(c,h,v,"field_wrap"),post(c,h,v,"field_wrap"))
    assert [a.status_code for a in receipts]==[200,200]
    assert sum(a.json()["applied"] for a in receipts)==1
    assert (await items_by_code(ss,id))["field_wrap"]==1
    current=await get(c,h)
    assert current["battle"]["revision"]==v["battle"]["revision"]+1


async def test_weapon_break_debits_physical_row_once_and_leaves_combat_playable(isolated):
    c,ss=isolated
    id,h,_=await prepare(c,ss,"restore")
    async with ss() as db:
        character=await db.get(Character,id)
        for row in (await db.scalars(select(Item).where(Item.owner_char_id==id))).all():
            if row.category==ItemCategory.WEAPON:
                row.equipped_slot=None
        room=await db.scalar(select(HutRoom).where(HutRoom.hut_id==character.hut_id,HutRoom.room_code=="cellar_1"))
        room.is_unlocked=True
        for code in ("dry_branch","bast"):
            mat=await db.scalar(select(Item).where(Item.owner_char_id==id,Item.template_code==code))
            if mat:
                mat.quantity=2
            else:
                db.add(Item(owner_char_id=id,hut_id=character.hut_id,template_code=code,
                            category=ItemCategory.RESOURCE,quantity=2))
        weapon=Item(owner_char_id=id,hut_id=character.hut_id,template_code="knotted_cudgel",
                    quantity=1,category=ItemCategory.WEAPON,equipped_slot="MAIN_HAND",
                    durability=2,max_durability=20,quality_score=60)
        db.add(weapon)
        await db.flush()
        weapon_id=weapon.id
        await db.commit()
    v=await get(c,h)
    for act in ("talk","read_signal_track","depart","ridge_high","face"):
        v=await go(c,h,v,act)
    assert v["battle"]["player"]["weaponCondition"]==2
    responses=await asyncio.gather(post(c,h,v,"attack"),post(c,h,v,"attack"))
    assert [r.status_code for r in responses]==[200,200]
    assert sum(r.json()["applied"] for r in responses)==1
    v=await get(c,h)
    assert v["battle"]["player"]["weaponCondition"]==1
    async with ss() as db:
        assert (await db.get(Item,weapon_id)).durability==1
    v=await go(c,h,v,"attack")
    assert v["battle"]["player"]["weaponCondition"]==0
    before=await items_by_code(ss,id)
    blocked=await c.post("/crafting/maintain",headers=h,json={"item_id":str(weapon_id)})
    assert blocked.status_code==409
    assert await items_by_code(ss,id)==before
    v=await go(c,h,v,"guard")
    assert v["battle"]["player"]["weaponCondition"]==0
    v=await go(c,h,v,"retreat")
    v=await go(c,h,v,"home")
    assert v["step"]=="paused" and v["clues"]
    async with ss() as db:
        worn=await db.get(Item,weapon_id)
        assert worn and worn.durability==0 and worn.quantity==1


    replies=await asyncio.gather(*[c.post("/crafting/maintain",headers=h,json={"item_id":str(weapon_id)}) for _ in range(2)])
    assert sorted(r.status_code for r in replies)==[200,409]
    after=await items_by_code(ss,id)
    assert all(after[code]==before[code]-1 for code in ("dry_branch","bast"))
    async with ss() as db:
        fixed=await db.get(Item,weapon_id)
        assert fixed.durability==fixed.max_durability==20


async def test_real_boss_defeat_keeps_clues_and_requires_normal_recovery(isolated):
    c,ss=isolated
    id,h,old=await prepare(c,ss,"burn")
    v=await get(c,h)
    for act in ("talk","read_signal_track","depart","ridge_low","ridge_low","avoid","check_marks",
                "avoid","trace_tracks","avoid","read_ledger","avoid","inspect_tower","prepare_boss"):
        v=await go(c,h,v,act)
    clues=v["clues"]
    assert v["battle"]["enemy"]["id"]=="deaf_bellringer"
    for _ in range(30):
        if v["step"]!="battle":
            break
        v=await go(c,h,v,"guard")
    assert v["step"]=="return" and v["clues"]==clues
    assert v["outcome"]=={"kind":"defeat","enemyId":"deaf_bellringer"}
    assert (await get(c,h))["outcome"]==v["outcome"]
    v=await go(c,h,v,"home")
    assert v["step"]=="paused" and v["clues"]==clues
    assert (await post(c,h,v,"resume")).status_code==409
    assert (await items_by_code(ss,id))[ridge067.TROPHY["code"]]==0
    async with ss() as db:
        character=await db.get(Character,id)
        assert character.has_chill and character.narrative[mire063.KEY]==old


async def test_live_modes_keep_existing_journey_and_reject_new_runs(isolated, monkeypatch):
    c, ss = isolated
    # Acquire auth through the disposable fixture, then apply real production
    # access checks without introducing any alternate production credentials.
    monkeypatch.setattr(settings, "secret_key", "offline-integration-only-not-a-real-secret-076")
    monkeypatch.setattr(settings, "bot_token", "123456:LOCAL_TEST_BOT")
    hero, h, old = await prepare(c, ss, "restore")
    _, newcomer, _ = await prepare(c, ss, "burn")
    monkeypatch.setattr(settings, "app_env", "production")
    monkeypatch.setattr(settings, "enable_ridge067_live", True)
    monkeypatch.setattr(settings, "ridge067_mode", "off")
    assert (await c.get(PATH, headers=h)).status_code == 404
    monkeypatch.setattr(settings, "ridge067_mode", "on")
    v = await get(c, h)
    for act in ("talk", "read_signal_track", "depart", "ridge_low", "ridge_low"):
        v = await go(c, h, v, act)
    assert v["step"] == "markers"
    monkeypatch.setattr(settings, "ridge067_mode", "drain")
    assert (await c.get(PATH, headers=newcomer)).status_code == 404
    assert (await post(c, newcomer, {"revision": 0}, "talk")).status_code == 404
    assert (await c.get("/v030/snapshot", headers=h)).json()["ridgeStory"]["mustResume"]
    v = await go(c, h, v, "home")
    assert v["step"] == "paused"
    monkeypatch.setattr(settings, "ridge067_mode", "off")
    assert await get(c, h) == {**v, "applied": False}
    v = await go(c, h, v, "resume")
    assert v["away"] and v["step"] == "markers"
    async with ss() as db:
        character = await db.get(Character, hero)
        assert character.narrative[mire063.KEY] == old
