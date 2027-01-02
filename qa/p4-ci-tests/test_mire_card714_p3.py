"""P3 directed, signed, isolated PostgreSQL integration. Old 060 arrival,
resources and workshop unlocked are fixtures. Craft, equip, route, real turn,
debit, settlement and retries use actual endpoints. No injected victory."""
import asyncio
from copy import deepcopy
from uuid import UUID
import pytest
from sqlalchemy import select
from app.core.config import settings
from app.core.game_data import game_data_manager
from app.domains.combat import mire_card714 as p3, gear_062, supplies_062
from app.domains.crafting import service
from app.domains.world import curse202, fate201, fate200
from app.models.game import Character, HutRoom, Item, ItemCategory
from .test_mire_card714 import signed_fixture, play_id, public_tactics
from .test_mire063 import isolated, get, post, run
from .test_package5_integration import test_client, fresh_hut_per_test

pytestmark=pytest.mark.asyncio

async def make_gear(c,ss,mp,cid,h,codes):
    # Material arrival and workshop tier fixture, real randomized formula
    # at deterministic in-range seed and real crafted UUIDs.
    cfg=game_data_manager.current
    materials={}
    async with ss() as db:
        ch=await db.get(Character,cid)
        ch.unlocked_recipes=list(codes)
        room=await db.scalar(select(HutRoom).where(HutRoom.hut_id==ch.hut_id,HutRoom.room_code=="cellar_1"))
        room.is_unlocked=True;room.stations={"workbench":3}
        for code in codes:
            rec=cfg.recipes_riddles.recipes[code]
            for mat in (rec.slots.base,rec.slots.binding,rec.slots.working_part):
                if not mat or mat in materials:continue
                row=await db.scalar(select(Item).where(Item.owner_char_id==cid,Item.template_code==mat))
                if not row:
                    row=Item(owner_char_id=cid,hut_id=ch.hut_id,category=ItemCategory.RESOURCE,template_code=mat)
                    db.add(row);await db.flush()
                row.quantity=8
                materials[mat]=str(row.id)
        await db.commit()
    ids={}
    with mp.context() as local:
        local.setattr(service.random,"randint",lambda *args:4)
        local.setattr(service.random,"uniform",lambda *args:1.0)
        # Test the ordinary nonmagical manufacture cohort without deleting any
        # item metadata. A real sealed no-magic result is retained by creation.
        stable=fate200.stable_number
        local.setattr(fate200,"stable_number",lambda secret,*args:99 if args and args[0]=="incantation" else stable(secret,*args))
        for code in codes:
            rec=cfg.recipes_riddles.recipes[code]
            book=(await c.get("/crafting/book",headers=h)).json()
            response=await c.post("/crafting/craft",headers=h,json={
                "base_item_id":materials[rec.slots.base],
                "binding_item_id":materials.get(rec.slots.binding),
                "working_part_item_id":materials.get(rec.slots.working_part),
                "version":book["inventory_version"]})
            assert response.status_code==200,(code,response.text)
            row=response.json()["result"]["item"]
            assert row["template_code"]==code,row
            ids[code]=UUID(row["id"])
            if code!="field_wrap":
                res=await c.post("/crafting/equip",headers=h,json={"item_id":row["id"],"equip":True})
                assert res.status_code==200,res.text
    return ids

async def start(c,h,mp,ids=(),seed=5):
    v=await get(c,h)
    for act in ("investigate","follow","read_tracks","inspect_patrol","approach_bolotnik"):
        v=await run(c,h,v,act)
    with mp.context() as local:
        local.setattr(p3.secrets,"randbits",lambda _:seed)
        return await run(c,h,v,"fight",itemIds=[str(i) for i in ids])

def preview(card, label):
    return next((q.get("value",0) or 0 for q in card["preview"] if q["label"]==label),0)

async def test_p3_crafted_gear_real_wrap_replay_and_retreat(isolated,fresh_hut_per_test,monkeypatch):
    c,ss=isolated
    cid,h=await signed_fixture(c,ss,monkeypatch,weapon=False,hp=71,successor=True)
    monkeypatch.setattr(settings,"enable_card714_mire_v3_local",True)
    monkeypatch.setattr(settings,"fate201_secret","synthetic-test-only-fate-secret-714-p3")
    ids=await make_gear(c,ss,monkeypatch,cid,h,("hunter_spear","hide_coat","bark_buckler","bast_lapti","field_wrap"))
    async with ss() as db:
        before={code:await db.get(Item,uid) for code,uid in ids.items()}
        originals={code:(r.durability,deepcopy(r.genetics),r.rarity,r.quality_score) for code,r in before.items()}
        for k,r in before.items():
            if k!="field_wrap":assert p3.gear631.quote(r),(k,r.rarity,r.quality_score,r.genetics)
        assert before["field_wrap"].quantity==1
    v=await start(c,h,monkeypatch,[ids["field_wrap"]],seed=5)
    assert v[p3.KEY]["version"]==p3.VERSION3,v
    assert v[p3.KEY]["handLimit"]==5
    # Visibility comes from true physical source. Churn cards to find the
    # selected wrap, not hidden RNG state. Healing happens only when wounded.
    spent=0;seen_source=False
    for _ in range(70):
        cap=v.get(p3.KEY)
        if not cap:break
        legal=[r for r in cap["hand"] if r["enabled"]]
        wrap=next((r for r in legal if r["code"]=="band"),None)
        attacks=[r for r in legal if preview(r,"Урон")>0]
        defend=[r for r in legal if preview(r,"Защита")>0]
        if wrap:
            old=v;expected=min(16,cap["maxHealth"]-cap["health"])
            assert preview(wrap,"Лечение")==expected
            # Two concurrent identical requests: one committed debit.
            pair=await asyncio.gather(post(c,h,old,play_id(wrap)),post(c,h,old,play_id(wrap)))
            assert all(r.status_code==200 for r in pair),[r.text for r in pair]
            assert sum(r.json()["commandApplied"] for r in pair)==1
            v=await get(c,h)
            receipt=v[p3.RECEIPT]
            assert receipt["supplyUUID"]==str(ids["field_wrap"]) and receipt["healed"]==expected
            assert receipt["hpAfter"]-receipt["hpBefore"]==expected
            assert await get(c,h)==v
            async with ss() as db:assert await db.get(Item,ids["field_wrap"]) is None
            spent+=1
            # Covered is granted next turn; cannot spend same physical card again.
            old=v; v=await run(c,h,v,"card_mire_end")
            assert p3.KEY in v and any("защищает" in t for t in v[p3.KEY]["conditions"])
            assert (await post(c,h,old,play_id(wrap))).json()["commandApplied"] is False
            break
        if attacks and not seen_source:
            chosen=attacks[0];seen_source=True
        elif defend:chosen=defend[0]
        else:chosen=next((r for r in legal if not preview(r,"Урон")),legal[0] if legal else None)
        v=await run(c,h,v,play_id(chosen) if chosen else "card_mire_end")
    assert spent==1 and seen_source
    monkeypatch.setattr(settings,"enable_card714_mire_v3_local",False)
    monkeypatch.setattr(settings,"enable_card714_mire_local",False)
    assert (await get(c,h))[p3.KEY]==v[p3.KEY]
    v=await run(c,h,v,"card_mire_retreat")
    assert v["status"]=="return" and p3.KEY not in v
    assert v[p3.RECEIPT]["result"]=="retreat"
    term=v.get("cardMireTerminal714")
    assert term and term["experience"]==0 and term["presentation714"]["wraps"]==1
    v=await run(c,h,v,"home")
    async with ss() as db:
        for code,uid in ids.items():
            if code=="field_wrap":continue
            now=await db.get(Item,uid);dur,gen,rar,q=originals[code]
            assert now.rarity==rar and now.quality_score==q and now.durability<=dur
            assert {k:x for k,x in (now.genetics or {}).items() if k!=p3.wear222.CREDIT}==gen
        assert (await db.get(Character,cid)).narrative["mire060"]["state"]=="goal"

@pytest.mark.parametrize("mode",["broken","unapproved","curse","unsupported_supply","bare","magic","memory"])
async def test_p3_fresh_unsupported_uses_classic(isolated,fresh_hut_per_test,monkeypatch,mode):
    c,ss=isolated
    cid,h=await signed_fixture(c,ss,monkeypatch,weapon=True,successor=True)
    monkeypatch.setattr(settings,"enable_card714_mire_v3_local",True)
    monkeypatch.setattr(settings,"fate201_secret","synthetic-test-only-fate-secret-714-p3")
    ids=[]
    async with ss() as db:
        ch=await db.get(Character,cid)
        row=await db.scalar(select(Item).where(Item.owner_char_id==cid,Item.template_code=="knotted_cudgel"))
        if mode=="broken":row.durability=0
        elif mode=="unapproved":row.genetics={**row.genetics,"active_skill":{"code":"candidate"}}
        elif mode=="bare":await db.delete(row)
        elif mode=="memory":
            from app.domains.crafting import cudgel266
            row.genetics={**row.genetics,cudgel266.META:{"journey443":{"discovered":["memory457_stone"]}}}
        elif mode=="magic":
            fate200.roll_incantation(row,b"synthetic-test-only-fate-secret-714-p3","test714",force="ash_edge")
            reagent=Item(owner_char_id=cid,hut_id=ch.hut_id,template_code="ash_dust",category=ItemCategory.RESOURCE,quantity=1)
            db.add(reagent);await db.flush()
            assert fate200.ready_magic(ch,curse202.state(ch),[row,reagent])=="ash_edge"

        elif mode=="curse":
            # Explicit directed condition fixture; no invented curse effect.
            import time
            from app.domains.world import fate201
            ch.narrative={**ch.narrative,fate201.CONDITIONS:{"step":0,"curses":{"rust_breath":{"until_step":100,"until_at":int(time.time())+3600}}}}
        else:
            row=Item(owner_char_id=cid,hut_id=ch.hut_id,category=ItemCategory.CONSUMABLE,
                     template_code="trail_ration",quantity=1)
            db.add(row);await db.flush();ids=[row.id]
        await db.commit()
    if mode=="curse":
        # Assert the fixture is recognized by the real condition projection.
        async with ss() as db:assert "rust_breath" in curse202.active_codes(await db.get(Character,cid))
    v=await start(c,h,monkeypatch,ids)
    assert p3.KEY not in v and v["combat"]["status"]=="active"
    assert (await post(c,h,v,"card_mire_end")).status_code==409
    v=await run(c,h,v,"guard")
    assert p3.KEY not in v

async def test_p3_signed_replay_native_victory_once(isolated,fresh_hut_per_test,monkeypatch):
    from sqlalchemy import text
    from .test_mire060 import items_by_code
    c,ss=isolated
    cid,h=await signed_fixture(c,ss,monkeypatch,weapon=False,hp=100,successor=True)
    monkeypatch.setattr(settings,"enable_card714_mire_v3_local",True)
    monkeypatch.setattr(settings,"fate201_secret","synthetic-test-only-fate-secret-714-p3")
    ids=await make_gear(c,ss,monkeypatch,cid,h,("iron_cleaver","hide_coat","bast_lapti"))
    bog_before=(await items_by_code(ss,cid))["bog_oak"]
    v=await start(c,h,monkeypatch,seed=11)
    assert v[p3.KEY]["version"]==p3.VERSION3
    for _ in range(120):
        if p3.KEY not in v:break
        old=v
        act=public_tactics(v)
        v=await run(c,h,v,act)
    assert v["status"]=="aftermath",v
    assert v["defeated"].count("bog_wraith")==1
    duplicate=await post(c,h,old,act)
    assert duplicate.status_code==200 and not duplicate.json()["commandApplied"]
    assert duplicate.json()["cardMireTerminal714"]==v["cardMireTerminal714"]
    receipt=v["cardMireTerminal714"]
    assert receipt["kind"]=="victory" and receipt["experience"]>0
    assert receipt["loot"]==[{"code":"bog_oak","name":receipt["loot"][0]["name"],"quantity":1}]
    async with ss() as db:
        ch=await db.get(Character,cid)
        assert ch.bestiary084["bog_wraith"]=={"encounters":1,"wins":1}
        count=await db.scalar(text("SELECT count(*) FROM public.shron_fate201_grant WHERE character_id=:c AND grant_key='203:enemy:bog_wraith'"),{"c":cid})
        assert count==1
        assert (await db.get(Item,ids["iron_cleaver"])).durability<95
    assert (await items_by_code(ss,cid))["bog_oak"]==bog_before
    home=v
    v=await run(c,h,v,"home")
    assert (await items_by_code(ss,cid))["bog_oak"]==bog_before+1
    assert (await post(c,h,home,"home")).status_code==200
    assert (await items_by_code(ss,cid))["bog_oak"]==bog_before+1

@pytest.mark.parametrize("roll",[None,0,99])
async def test_p3_directed_low_hp_defeat_once(isolated,fresh_hut_per_test,monkeypatch,roll):
    from app.domains.world import life153
    if roll is not None:monkeypatch.setattr(life153,"randbelow",lambda _:roll) # directed severity branch
    c,ss=isolated
    cid,h=await signed_fixture(c,ss,monkeypatch,weapon=True,hp=4,successor=True)
    monkeypatch.setattr(settings,"enable_card714_mire_v3_local",True)
    monkeypatch.setattr(settings,"fate201_secret","synthetic-test-only-fate-secret-714-p3")
    v=await start(c,h,monkeypatch,seed=7)
    assert v[p3.KEY]["version"]==p3.VERSION3
    # Real native defeat by accepting enemy turns, low HP was explicit fixture.
    for _ in range(10):
        if p3.KEY not in v:break
        old=v;v=await run(c,h,v,"card_mire_end")
    assert v["status"]=="return" and v[p3.RECEIPT]["result"]=="loss"
    terminal=v["cardMireTerminal714"]
    outcome=v[life153.RECEIPT]
    expected=5-int(outcome["lost_spark"])
    if roll==0:assert outcome["severity"]=="death" and expected==4
    if roll==99:assert outcome["severity"]=="wound" and expected==5
    assert terminal["kind"]=="defeat" and terminal["experience"]==0 and terminal["presentation714"]["sparks"]==expected
    twice=await post(c,h,old,"card_mire_end")
    assert twice.status_code==200 and not twice.json()["commandApplied"]
    async with ss() as db:
        ch=await db.get(Character,cid);assert life153.public(ch.narrative)["sparks"]==expected
    assert "bog_wraith" not in v["defeated"]

async def test_p3_break_in_fight_and_old_pin_drain(isolated,fresh_hut_per_test,monkeypatch):
    c,ss=isolated
    cid,h=await signed_fixture(c,ss,monkeypatch,weapon=True,successor=True)
    monkeypatch.setattr(settings,"fate201_secret","synthetic-test-only-fate-secret-714-p3")
    monkeypatch.setattr(settings,"enable_card714_mire_v3_local",True)
    async with ss() as db:
        row=await db.scalar(select(Item).where(Item.owner_char_id==cid,Item.template_code=="knotted_cudgel"))
        uid=row.id;row.durability=1;await db.commit() # directed wear-at-entry fixture
    v=await start(c,h,monkeypatch,seed=3)
    assert v[p3.KEY]["version"]==p3.VERSION3
    for _ in range(18):
        card=v[p3.KEY]
        if card["weaponCondition"]==0:break
        hits=[r for r in card["hand"] if r["enabled"] and r["sourceRole"]=="weapon" and preview(r,"Урон")>0]
        v=await run(c,h,v,play_id(hits[0]) if hits else "card_mire_end")
    assert v[p3.KEY]["weaponCondition"]==0
    async with ss() as db:assert (await db.get(Item,uid)).durability==0
    for _ in range(5):
        if any(r["code"]=="jab" and r["sourceRole"]=="body" for r in v[p3.KEY]["hand"]):break
        cap=v[p3.KEY];legal=[r for r in cap["hand"] if r["enabled"]]
        v=await run(c,h,v,play_id(legal[0]) if legal else "card_mire_end")
    assert any(r["code"]=="jab" and r["sourceRole"]=="body" for r in v[p3.KEY]["hand"])
    v=await run(c,h,v,"card_mire_retreat");assert v["status"]=="return"
    # Separate older active P2 / classic saves, newly enabled P3 does not convert either.
    for variant in (False,True):
        oldcid,oldh=await signed_fixture(c,ss,monkeypatch,enabled=variant,weapon=True,successor=variant)
        monkeypatch.setattr(settings,"enable_card714_mire_v3_local",False)
        oldv=await start(c,oldh,monkeypatch,seed=3)
        assert (oldv[p3.KEY]["version"]==p3.VERSION2) if variant else p3.KEY not in oldv
        async with ss() as db:
            before=deepcopy((await db.get(Character,oldcid)).narrative[p3.mire063.KEY])
        monkeypatch.setattr(settings,"enable_card714_mire_local",True)
        monkeypatch.setattr(settings,"enable_card714_mire_v3_local",True)
        same=await get(c,oldh)
        assert same["revision"]==oldv["revision"] and same.get(p3.KEY)==oldv.get(p3.KEY)
        async with ss() as db:
            assert (await db.get(Character,oldcid)).narrative[p3.mire063.KEY]==before
        oldv=await run(c,oldh,oldv,"card_mire_end" if variant else "guard")
        assert (oldv[p3.KEY]["version"]==p3.VERSION2) if variant else p3.KEY not in oldv

async def test_p3_full_health_selected_wrap_not_debited(isolated,fresh_hut_per_test,monkeypatch):
    c,ss=isolated
    cid,h=await signed_fixture(c,ss,monkeypatch,weapon=True,hp=100,successor=True)
    monkeypatch.setattr(settings,"fate201_secret","synthetic-test-only-fate-secret-714-p3")
    monkeypatch.setattr(settings,"enable_card714_mire_v3_local",True)
    ids=await make_gear(c,ss,monkeypatch,cid,h,("field_wrap",))
    v=await start(c,h,monkeypatch,[ids["field_wrap"]],seed=1)
    card=v[p3.KEY];assert card["health"]==card["maxHealth"]
    wrap=next(r for r in card["hand"] if r["code"]=="band")
    assert not wrap["enabled"]
    assert (await post(c,h,v,play_id(wrap))).status_code==409
    saved=await get(c,h);assert saved["revision"]==v["revision"] and saved[p3.KEY]==card
    async with ss() as db:assert (await db.get(Item,ids["field_wrap"])).quantity==1
    await run(c,h,v,"card_mire_retreat")
