"""Real hunt transport and persistence on the explicitly isolated Ridge DB."""
import asyncio

import pytest

from app.api import hunt_087
from app.core.config import settings
from app.domains.combat import hunt_tactics_088
from app.domains.world import hunt087, hunt_trophies088, mire063, ridge067
from app.models.game import Character, CharacterStatus, Item, ItemCategory
from .test_mire060 import items_by_code, make_hero
from .test_package5_integration import test_client
from .test_ridge067_integration import isolated

PATH = "/v087/hunt"
pytestmark = pytest.mark.asyncio


@pytest.fixture
def local(isolated, monkeypatch):
    monkeypatch.setattr(settings, "mire063_mode", "on")
    monkeypatch.setattr(hunt_087, "randbelow", lambda _: 99)
    monkeypatch.setattr(hunt_trophies088, "roll_percent", lambda: 99)
    return isolated


async def actor(client, sessions, *, mire=True, ridge=True, hp=100):
    ident, headers = await make_hero(client, sessions, arm=True, hp=hp)
    async with sessions() as db:
        char = await db.get(Character, ident)
        raw = dict(char.narrative)
        if mire:
            saved = mire063.initial()
            saved.update(status="complete", rewardStatus="granted", atHut=True, readyForNext=True,
                         defeated=[mire063.BOSS], decision="restore")
            raw[mire063.KEY] = saved
        if ridge:
            saved = ridge067.initial("restore")
            saved.update(step="complete", bossDefeated=True, rewardGranted=True, choice="silent")
            raw[ridge067.KEY] = saved
        char.narrative = raw
        await db.commit()
    return ident, headers


async def get(c, h):
    r = await c.get(PATH, headers=h)
    assert r.status_code == 200 and r.headers["cache-control"] == "private, no-store", r.text
    return r.json()


async def send(c,h,v,action,**kw):
    return await c.post(PATH+"/command", headers=h, json={"revision":v["revision"],"action":action,**kw})


async def go(c,h,v,action,**kw):
    r=await send(c,h,v,action,**kw)
    assert r.status_code==200, (action,r.text)
    result=r.json()
    assert result["applied"] and result["revision"]==v["revision"]+1
    return result


def hunt_response(v, foe):
    combat = v["combat"]
    intent = combat["enemy"]["intent"]["id"]
    special, counter, _ = hunt_tactics_088.PROFILES[foe]
    allowed = {a["id"] for a in combat["actions"] if a["enabled"]}
    if combat.get("opening") or combat["enemy"].get("opening") or intent == "rest" or (
        intent == "brace" and foe in {"bog_wraith", "mavka", "pilot_leech"}
    ):
        choices = ("heavy", "attack", "guard")
    elif intent == special:
        choices = (counter, "guard")
    elif hunt087.REGIONS[foe] == "mire":
        choices = ("attack", "guard") if foe == "pilot_marsh_hunter" and intent == "strike" else ("guard",)
    else:
        choices = ({"pounce":"cover", "circle":"flank", "screech":"cover", "dive":"guard",
                    "brace":"flank", "thrust":"guard", "freeze":"cover", "feint":"flank"}.get(intent,"guard"),
                   "guard", "attack")
    return next(x for x in choices if x in allowed)


@pytest.mark.parametrize("foe", list(hunt087.REGIONS))
async def test_all_nine_real_fights_resume_and_no_story_mutation(local, foe):
    c, ss = local
    ident,h = await actor(c,ss)
    async with ss() as db:
        char=await db.get(Character,ident)
        old={key:char.narrative[key] for key in (mire063.KEY,ridge067.KEY)}
    baseline=await items_by_code(ss,ident)
    v=await get(c,h)
    assert set(row["id"] for row in v["enemies"]) == set(hunt087.REGIONS)
    v=await go(c,h,v,"start",enemyId=foe)
    assert v["status"]=="tracks" and v["dailyCap"]==10 and v["remaining"]==9
    assert (await get(c,h))["status"]=="tracks"
    v=await go(c,h,v,"ambush")
    assert v["status"]=="active" and v["combat"]["enemy"]["id"]==foe
    assert not (await get(c,h))["applied"]
    for _ in range(25):
        if v["status"]!="active":
            break
        prev=v
        v=await go(c,h,v,hunt_response(v,foe))
    assert v["status"]=="victory", v
    assert v["receipt"]["loot"]==hunt087.cap_receipt(foe,"victory")
    code=hunt087.REWARDS[foe][0]
    assert (await items_by_code(ss,ident))[code]==baseline[code]+1
    replay=(await send(c,h,prev,"heavy")).json()
    assert not replay["applied"] and replay["receipt"]==v["receipt"]
    assert (await items_by_code(ss,ident))[code]==baseline[code]+1
    book=await c.get("/v084/bestiary",headers=h)
    entry=next(row for row in book.json()["entries"] if row["id"]==foe)
    assert entry["hunt"]["encounters"]==entry["hunt"]["wins"]==1
    async with ss() as db:
        char=await db.get(Character,ident)
        assert {key:char.narrative[key] for key in old}==old
        assert char.status==CharacterStatus.IDLE
    assert (await go(c,h,v,"dismiss"))["status"]=="idle"


async def test_access_exclusion_and_daily_limit(local, monkeypatch):
    c,ss=local
    id,h=await actor(c,ss,mire=True,ridge=False)
    assert (await c.get(PATH)).status_code==401
    v=await get(c,h)
    assert v["regions"]=={"mire":True,"ridge":False}
    for target in ("slope_wolf", "shishiga", "story_gatekeeper", "deaf_bellringer"):
        assert (await send(c,h,v,"start",enemyId=target)).status_code==409
    _,old=await actor(c,ss,mire=False,ridge=False)
    assert (await get(c,old))["regions"]=={"mire":False,"ridge":False}
    out=await asyncio.gather(*(send(c,h,v,"start",enemyId="bog_wraith") for _ in range(2)))
    assert all(r.status_code==200 for r in out)
    assert sum(r.json()["applied"] for r in out)==1
    v=await get(c,h)
    assert (await c.post("/v030/command", headers=h, json={"revision":0,"action":"depart:overgrown_edge"})).status_code==409
    assert (await c.post("/v063/mire/command", headers=h, json={"revision":0,"action":"investigate"})).status_code==409
    assert (await c.post("/v067/ridge/command", headers=h, json={"revision":0,"action":"talk"})).status_code==409
    v=await go(c,h,v,"abort")
    assert v["receipt"]=={"loot":[]}
    v=await go(c,h,v,"dismiss")
    for _ in range(8):
        v=await go(c,h,v,"start",enemyId="bog_wraith")
        v=await go(c,h,v,"abort")
        v=await go(c,h,v,"dismiss")
    assert v["remaining"]==1
    tenth = await asyncio.gather(*(send(c,h,v,"start",enemyId="bog_wraith") for _ in range(3)))
    assert all(r.status_code==200 for r in tenth)
    assert sum(r.json()["applied"] for r in tenth)==1
    assert all(r.json()["remaining"]==0 for r in tenth)
    v=await go(c,h,await get(c,h),"abort")
    v=await go(c,h,v,"dismiss")
    quota_denial = await send(c,h,v,"start",enemyId="bog_wraith")
    assert quota_denial.status_code==409 and "Дневной предел" in quota_denial.text
    assert (await get(c,h))["revision"]==v["revision"]
    monkeypatch.setattr(hunt087,"day",lambda:"2099-01-01")
    assert (await get(c,h))["remaining"]==10


async def test_saved_four_attempts_left_six_after_cutover_and_msk_day_rolls(local, monkeypatch):
    from datetime import UTC, datetime, timedelta
    c, ss = local
    who, h = await actor(c, ss)
    before_midnight = datetime(2032, 1, 25, 20, 59, 59, tzinfo=UTC)
    after_midnight = before_midnight + timedelta(seconds=1)
    real_day = hunt087.day
    assert real_day(before_midnight) == "2032-01-25"
    assert real_day(after_midnight) == "2032-01-26"
    async with ss() as db:
        char = await db.get(Character, who)
        char.narrative = {**char.narrative, hunt087.KEY: {
            "status":"idle","revision":32,"dailyDay":real_day(before_midnight),"dailyUsed":4,
        }}
        await db.commit()
    monkeypatch.setattr(hunt087, "day", lambda: real_day(before_midnight))
    v=await get(c,h)
    assert v["revision"]==32 and v["remaining"]==6
    v=await go(c,h,v,"start",enemyId="bog_wraith")
    assert v["remaining"]==5
    monkeypatch.setattr(hunt087, "day", lambda: real_day(after_midnight))
    v=await get(c,h)
    assert v["status"]=="tracks" and v["remaining"]==10
    v=await go(c,h,v,"abort")
    v=await go(c,h,v,"dismiss")
    v=await go(c,h,v,"start",enemyId="bog_wraith")
    assert v["remaining"]==9



async def test_found_lost_forced_and_supply_are_truthful(local, monkeypatch):
    c,ss=local
    ident,h=await actor(c,ss,hp=95)
    async with ss() as db:
        char=await db.get(Character,ident)
        bit=Item(owner_char_id=ident,hut_id=char.hut_id,category=ItemCategory.CONSUMABLE,
                 template_code="field_wrap",quantity=2)
        db.add(bit)
        await db.flush()
        item_id=str(bit.id)
        await db.commit()
    monkeypatch.setattr(hunt_087,"randbelow",lambda _:10)
    idle=await get(c,h)
    v=await go(c,h,idle,"start",enemyId="bog_wraith")
    v=await go(c,h,v,"cautious")
    assert v["status"]=="found" and len(v["receipt"]["loot"])==1
    v=await go(c,h,v,"dismiss")
    v=await go(c,h,v,"start",enemyId="bog_wraith")
    v=await go(c,h,v,"quick")
    assert v["status"]=="lost" and not v["receipt"]["loot"]
    v=await go(c,h,v,"dismiss")
    monkeypatch.setattr(hunt_087,"randbelow",lambda _:25)
    v=await go(c,h,v,"start",enemyId="slope_wolf",itemIds=[item_id])
    v=await go(c,h,v,"quick")
    assert v["combat"]["player"]["hp"]==91
    concurrent=await asyncio.gather(*(send(c,h,v,"use",itemId=item_id) for _ in range(2)))
    assert all(r.status_code==200 for r in concurrent)
    assert sum(r.json()["applied"] for r in concurrent)==1
    assert (await items_by_code(ss,ident))["field_wrap"]==1
    v=await get(c,h)
    assert (await send(c,h,v,"use",itemId=item_id)).status_code==409
    v=await go(c,h,v,"retreat")
    assert v["status"]=="retreated" and not v["receipt"]["loot"]
    assert v["combat"]["lastEvent"] == "Отступление без добычи."


async def test_defeat_preserves_story_and_missing_loot_and_requires_recovery(local, monkeypatch):
    from time import time
    c, ss = local
    who, h = await actor(c, ss, hp=7)
    before = await items_by_code(ss, who)
    async with ss() as db:
        char = await db.get(Character, who)
        story = {k:char.narrative[k] for k in (mire063.KEY,ridge067.KEY)}
    monkeypatch.setattr(hunt_087, "randbelow", lambda _: 25)
    v = await go(c,h,await get(c,h),"start",enemyId="boundary_guard")
    v = await go(c,h,v,"quick")
    assert v["status"] == "active" and v["combat"]["player"]["hp"] == 3
    for _ in range(6):
        if v["status"] != "active":
            break
        prev = v
        v = await go(c,h,v,"attack")
    assert v["status"] == "defeat" and v["receipt"] == {"loot":[]}
    assert "здоровье закончилось" in v["note"] and "печи" in v["note"]
    assert v["trophyProgress"]["misses"] == 0
    assert (await items_by_code(ss,who)) == before
    stale = (await send(c,h,prev,"attack")).json()
    assert not stale["applied"] and stale["receipt"] == v["receipt"]
    async with ss() as db:
        char = await db.get(Character,who)
        assert char.hp == 1 and char.has_chill and char.status == CharacterStatus.IDLE
        assert char.narrative["recover_until"] > time()
        assert {k:char.narrative[k] for k in story} == story
    book = (await c.get("/v084/bestiary",headers=h)).json()
    entry = next(row for row in book["entries"] if row["id"] == "boundary_guard")
    assert entry["hunt"]["encounters"] == 1 and entry["hunt"]["wins"] == 0
    v = await go(c,h,v,"dismiss")
    assert (await send(c,h,v,"start",enemyId="boundary_guard")).status_code == 409


async def test_mire_preserves_equipped_armor_when_resuming_then_spends_only_selected_supply(local):
    c, ss = local
    who, h = await actor(c, ss, hp=67)
    async with ss() as db:
        char = await db.get(Character, who)
        armor=Item(owner_char_id=who,hut_id=char.hut_id,category=ItemCategory.ARMOR,
                   template_code="hide_coat",equipped_slot="BODY",quantity=1,durability=50,max_durability=50)
        bit=Item(owner_char_id=who,hut_id=char.hut_id,category=ItemCategory.CONSUMABLE,
                 template_code="field_wrap",quantity=2)
        db.add_all([armor,bit])
        await db.flush()
        item_id, armor_id = str(bit.id), armor.id
        await db.commit()
    v=await go(c,h,await get(c,h),"start",enemyId="bog_wraith",itemIds=[item_id])
    v=await go(c,h,v,"cautious")
    v=await get(c,h)
    assert v["status"]=="active"
    # Home-only commands must not change the inventory/equipment of an active
    # expedition. Genuine selected supply use remains available via the hunt.
    assert (await c.post("/crafting/equip", headers=h,
                         json={"item_id":str(armor_id),"equip":False})).status_code == 409
    assert (await c.post("/crafting/salvage", headers=h,
                         json={"item_id":str(armor_id)})).status_code == 409
    snapshot=(await c.get("/hut/snapshot", headers=h)).json()
    rev=snapshot["hut"]["world_flags"].get("community_rev", 0)
    assert (await c.post("/hut/community", headers=h,
                         json={"code":"dry_branch","revision":rev})).status_code == 409

    # Taking an ordinary turn must not debit the armor as if it were a supply.
    v=await go(c,h,v,"attack")
    assert (await items_by_code(ss,who))["field_wrap"] == 2
    v=await go(c,h,v,"use",itemId=item_id)
    assert (await items_by_code(ss,who))["field_wrap"] == 1
    async with ss() as db:
        armor = await db.get(Item,armor_id)
        assert armor is not None and armor.quantity == 1 and armor.equipped_slot == "BODY"
    v=await go(c,h,v,"retreat")
    assert v["status"]=="retreated"
    assert (await c.post("/crafting/equip", headers=h,
                         json={"item_id":str(armor_id),"equip":False})).status_code == 200
    assert (await c.post("/crafting/equip", headers=h,
                         json={"item_id":str(armor_id),"equip":True})).status_code == 200
