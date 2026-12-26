"""Closed experimental service, real authenticated hunt transaction with controlled roll.
Only a separately named loopback DB is permitted. Nothing queries Production.
"""
import asyncio, os, time, uuid
from urllib.parse import urlsplit
from copy import deepcopy
from types import SimpleNamespace
import pytest
from sqlalchemy import select
from app.core.config import settings
from app.domains.world import hunt087, life153, sparks153, last_ferry210 as lf, relic209, fate201, fate200
from app.domains.combat import ridge_067
from app.models.game import Character, CharacterStatus, Item, ItemCategory
from .test_package5_integration import test_client

@pytest.fixture
def isolated(test_client,monkeypatch):
    url=urlsplit(os.environ.get("SHRON_TEST_DATABASE_URL",""))
    assert url.hostname in {"localhost","127.0.0.1"} and url.path=="/shron_candidate210_debt" and not url.query
    assert settings.app_env=="development" and not settings.bot_token
    monkeypatch.setattr(settings,"enable_fate201",True)
    monkeypatch.setattr(settings,"enable_fate210_last_ferry",True)
    monkeypatch.setattr(settings,"five_sparks153_enabled",True)
    monkeypatch.setattr(settings,"fate201_secret","local-210-closed-debt-test-no-production-000")
    return test_client

async def actor(client,ss,sparks=5):
    tg=uuid.uuid4().int%2**51+1
    r=await client.post("/auth/telegram",json={"dev_tg_id":tg})
    assert r.status_code==200,r.text
    cid=uuid.UUID(r.json()["snapshot"]["me"]["id"]);headers={"Authorization":"Bearer "+r.json()["access_token"]}
    async with ss() as db:
        char=await db.get(Character,cid)
        char.onboarding_step=5;char.status=CharacterStatus.IDLE;char.hp=char.max_hp;char.stamina=char.max_stamina
        char.room_location="izba";char.customization_completed=True;char.narrative={"resident":True,"room":"izba","onboarding_completed":True,"position":[185,765]}
        stamp=life153.now()
        for n in range(5-sparks):
            char.narrative=sparks153.resolve_defeat(char.narrative,now=stamp,outcome_id=f"seed:{n}",encounter="boss",roll=0)[0]
        if sparks:
            item=await relic209.settle(db,char,{"story":relic209.STORY},{"id":relic209.ENDING,"relic209":True},[])
            item.equipped_slot="MAIN_HAND";wid=item.id
        else:wid=None
        for k in set(lf.USE_COST)|set(lf.DEBT_COST):
            db.add(Item(owner_char_id=cid,hut_id=char.hut_id,template_code=k,category=ItemCategory.RESOURCE,
                       quantity=lf.USE_COST.get(k,0)+lf.DEBT_COST.get(k,0)))
        await db.commit()
    return cid,headers,wid,tg

async def state(ss,cid,wid):
    async with ss() as db:
        char=await db.get(Character,cid);weapon=await db.get(Item,wid) if wid else None
        rows=(await db.scalars(select(Item).where(Item.owner_char_id==cid))).all()
        materials={code:sum(i.quantity for i in rows if i.template_code==code) for code in set(lf.USE_COST)|set(lf.DEBT_COST)}
        return deepcopy(char.narrative),weapon.durability if weapon else None,materials,char.hp,char.stamina

async def profile(c,h):
    r=await c.get("/v201/character",headers=h);assert r.status_code==200,r.text;return r.json()

async def cmd(c,h,v,action,expect=200,op=None):
    body={"revision":v["revision"],"operation":op or str(uuid.uuid4()),"action":action}
    r=await c.post("/v201/character/last_ferry",headers=h,json=body)
    assert r.status_code==expect,r.text
    return r.json(),body

async def seed_battle(ss,cid,wid,rev=101):
    # Match the existing authoritative integration fixture: next command deals
    # the actual final strike in native combat. No direct rescue helper call.
    async with ss() as db:
        ch=await db.get(Character,cid);weapon=await db.get(Item,wid) if wid else None
        battle=ridge_067.start("slope_wolf",hp=1,stamina=80,route="main",seed=0,style="balanced",supplies={},weapon_condition=weapon.durability if weapon else 0)
        ch.narrative={**ch.narrative,hunt087.KEY:{**hunt087.current({}),"status":"active","revision":rev,"region":"ridge",
            "enemy":"slope_wolf","gearRows":{"weapon":str(wid)} if weapon else {},"selected":{},life153.MARK:True,"battle":battle}}
        ch.status=CharacterStatus.EXPEDITION
        await db.commit()

async def defeat(c,h,rev=101):
    body={"revision":rev,"action":"attack"}
    copies=await asyncio.gather(*(c.post("/v087/hunt/command",headers=h,json=body) for _ in range(2)))
    assert all(r.status_code==200 for r in copies),[r.text for r in copies]
    assert sum(r.json()["applied"] for r in copies)==1
    first,second=(r.json() for r in copies)
    assert first["lifeOutcome153"]==second["lifeOutcome153"]
    assert first["status"]==second["status"]=="defeat" and first["receipt"]["loot"]==[]
    return first

@pytest.mark.asyncio
@pytest.mark.parametrize("spark_count",[5,1])
async def test_real_hunt_fatal_replay_debt_and_last_spark(isolated,monkeypatch,spark_count):
    c,ss=isolated;monkeypatch.setattr(life153,"randbelow",lambda _:0)
    cid,h,wid,tg=await actor(c,ss,sparks=spark_count)
    initial=await state(ss,cid,wid);v=await profile(c,h)
    assert v["lastFerry210"]["canArm"] and v["magic"]["name"]=="Зарок последнего берега"
    v,body=await cmd(c,h,v,"arm")
    assert v["lastFerry210"]["status"]=="armed" and (await state(ss,cid,wid))[2]==initial[2]
    assert (await c.post("/v201/character/last_ferry",headers=h,json=body)).json()==v
    await seed_battle(ss,cid,wid)
    out=await defeat(c,h)
    rec=out["lifeOutcome153"];assert rec["lastFerry210"]["cost"]==lf.USE_COST and rec["lastFerry210"]["wear"]==41
    assert out["sparks153"]["sparks"]==spark_count and not out["sparks153"]["spirit"]
    assert rec["severity"]=="heavy_wound" and not rec["lost_spark"]
    raw,dur,mat,hp,sta=await state(ss,cid,wid)
    assert raw[lf.KEY]["uses"]==1 and raw[lf.KEY]["status"]=="owed" and "oath_bind" in raw[fate201.CONDITIONS]["curses"]
    assert not raw.get(life153.REMAINS) and dur<=90-41-8 and sta==0 and hp==1
    assert all(mat[k]==initial[2][k]-lf.USE_COST.get(k,0) for k in mat)
    # Reauthentication against actual database, not local UI history.
    login=await c.post("/auth/telegram",json={"dev_tg_id":tg});h={"Authorization":"Bearer "+login.json()["access_token"]}
    v=await profile(c,h);assert v["lastFerry210"]["status"]=="owed" and not v["lastFerry210"]["canArm"]
    await cmd(c,h,v,"arm",expect=409)
    # Even simulated sale/loss of the item row cannot erase personal debt.
    async with ss() as db:
        item=await db.get(Item,wid);await db.delete(item);await db.commit()
    v=await profile(c,h);assert v["lastFerry210"]["status"]=="owed" and v["lastFerry210"]["canPay"]
    await seed_battle(ss,cid,None,rev=103)
    out=await defeat(c,h,103);assert out["lifeOutcome153"]["lost_spark"] and not out["lifeOutcome153"].get("lastFerry210")
    assert out["sparks153"]["sparks"]==spark_count-1
    assert (await state(ss,cid,wid))[0][lf.KEY]["status"]=="owed"
    if spark_count==1:
        assert out["sparks153"]["spirit"]
        v=await profile(c,h);await cmd(c,h,v,"pay",expect=409)
        # Actual timed resurrection persists the debt; move server clock forward.
        t=life153.now()+24*3600+1;monkeypatch.setattr(life153,"now",lambda:t)
        returned=await c.post("/sparks153/action",headers=h,json={"revision":out["sparks153"]["commandRev"],"action":"resurrect"})
        assert returned.status_code==200 and returned.json()["applied"]
    # Kill switch disables rescues but an already incurred debt can be paid.
    monkeypatch.setattr(settings,"enable_fate210_last_ferry",False)
    v=await profile(c,h);assert not v["lastFerry210"]["enabled"] and v["lastFerry210"]["canPay"]
    v,pay=await cmd(c,h,v,"pay");assert v["lastFerry210"]["status"]=="idle" and v["lastFerry210"]["paid"]==1
    assert (await c.post("/v201/character/last_ferry",headers=h,json=pay)).json()==v
    assert all(n==0 for n in (await state(ss,cid,wid))[2].values())
    await cmd(c,h,v,"pay",expect=409)

@pytest.mark.asyncio
@pytest.mark.parametrize("block",["off","not_armed","cancelled","broken","missing_price","forbidden_weapon","mandatory_story","mandatory_boss","unequipped","transferred"])
async def test_exclusion_no_spend_even_if_fatal(isolated,monkeypatch,block):
    c,ss=isolated;monkeypatch.setattr(life153,"randbelow",lambda _:0)
    cid,h,wid,_=await actor(c,ss,sparks=1)
    v=await profile(c,h)
    if block not in {"not_armed","off"}:v,_=await cmd(c,h,v,"arm")
    if block=="cancelled":v,_=await cmd(c,h,v,"cancel")
    if block=="off":
        monkeypatch.setattr(settings,"enable_fate210_last_ferry",False)
        assert "lastFerry210" not in await profile(c,h)
        await cmd(c,h,v,"arm",expect=409)
    async with ss() as db:
        char=await db.get(Character,cid)
        if block=="broken":(await db.get(Item,wid)).durability=1
        elif block=="unequipped":(await db.get(Item,wid)).equipped_slot=None
        elif block=="transferred":
            # Exact authentic item is no longer owned, no automatic rescue.
            (await db.get(Item,wid)).owner_char_id=None
        elif block=="missing_price":
            for i in (await db.scalars(select(Item).where(Item.owner_char_id==cid,Item.template_code=="bog_amber"))).all():await db.delete(i)
        elif block=="forbidden_weapon":
            cs=fate201.condition_state(char);fate200.inflict(cs,"dead_grip");fate201.save_condition_state(char,cs)
        await db.commit()
    before=await state(ss,cid,wid)
    if block in {"mandatory_story","mandatory_boss"}:
        async with ss() as db:
            char=await db.get(Character,cid,with_for_update=True);raw=dict(char.narrative)
            out=await life153.defeat(db,char,raw,{life153.MARK:True},key="story:1",encounter="boss" if block=="mandatory_boss" else "story",place="Тест",cause="Сюжетная гибель",roll_override=0)
            assert out["lost_spark"] and not out.get("lastFerry210")
            char.narrative=raw;await db.commit()
    else:
        await seed_battle(ss,cid,wid);out=await defeat(c,h)
        assert out["lifeOutcome153"]["lost_spark"] and out["sparks153"]["spirit"] and not out["lifeOutcome153"].get("lastFerry210")
    raw,_,stock,*_=await state(ss,cid,wid)
    assert stock==before[2] and sparks153.public(raw,now=life153.now())["sparks"]==0
    assert lf.record(raw)["status"]!="owed"

@pytest.mark.asyncio
async def test_nonfatal_and_unaccepted_do_not_spend(isolated,monkeypatch):
    c,ss=isolated;monkeypatch.setattr(life153,"randbelow",lambda _:99)
    cid,h,wid,_=await actor(c,ss)
    v=await profile(c,h);await cmd(c,h,v,"arm")
    initial=await state(ss,cid,wid)
    await seed_battle(ss,cid,wid)
    r=await c.post("/v087/hunt/command",headers=h,json={"revision":100,"action":"attack"});assert r.status_code==200 and not r.json()["applied"]
    staged=await state(ss,cid,wid);assert staged[1:3]==initial[1:3] and lf.record(staged[0])["status"]=="armed"
    v=await defeat(c,h);assert not v["lifeOutcome153"].get("lastFerry210") and v["sparks153"]["sparks"]==5
    raw,_,stock,*_=await state(ss,cid,wid);assert stock==initial[2] and lf.record(raw)["status"]=="armed"
