"""Real hunt transport and persistence on the explicitly isolated Ridge DB."""
import asyncio

import pytest

from app.api import hunt_087
from app.core.config import settings
from app.domains.world import hunt087, mire063, ridge067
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
    assert v["status"]=="tracks" and v["remaining"]==3
    assert (await get(c,h))["status"]=="tracks"
    v=await go(c,h,v,"ambush")
    assert v["status"]=="active" and v["combat"]["enemy"]["id"]==foe
    assert not (await get(c,h))["applied"]
    for _ in range(25):
        if v["status"]!="active":
            break
        prev=v
        combat=v["combat"]
        intent=combat["enemy"]["intent"]["id"]
        available={a["id"] for a in combat["actions"] if a["enabled"]}
        if hunt087.REGIONS[foe]=="mire":
            action=({"heavy":"dodge","brace":"guard" if foe=="pilot_marsh_hunter" else "heavy",
                     "strike":"heavy" if combat["enemy"].get("opening") else "attack"}.get(intent,"guard"))
        else:
            action=("heavy" if combat["opening"] else
                    {"pounce":"cover","circle":"flank","screech":"cover","dive":"guard","brace":"flank",
                     "thrust":"guard","freeze":"cover","feint":"flank","rest":"heavy"}.get(intent,"guard"))
        v=await go(c,h,v,action if action in available else "attack" if "attack" in available else "guard")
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
    for _ in range(3):
        v=await go(c,h,v,"start",enemyId="bog_wraith")
        v=await go(c,h,v,"abort")
        v=await go(c,h,v,"dismiss")
    assert v["remaining"]==0 and (await send(c,h,v,"start",enemyId="bog_wraith")).status_code==409
    monkeypatch.setattr(hunt087,"day",lambda:"2099-01-01")
    assert (await get(c,h))["remaining"]==4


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
    assert "отступил" in v["combat"]["lastEvent"].lower()
