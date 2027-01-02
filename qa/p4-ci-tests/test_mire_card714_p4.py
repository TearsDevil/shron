"""Actual signed PG/API isolated P4 tests. Acquisition/arrival/rare severity
and seeds are directed fixtures; native card payment and outcomes are real."""
import asyncio
from copy import deepcopy
from uuid import UUID, uuid4
import pytest
from sqlalchemy import select
from app.core.config import settings
from app.domains.combat import mire_card714 as mire, mire_card714_p4 as p4
from app.domains.world import fate200,fate201,curse202
from app.domains.crafting import cudgel266
from app.models.game import Item,ItemCategory,Character,HutRoom
from .test_mire063 import isolated,get,post,run
from .test_package5_integration import test_client,fresh_hut_per_test
from .test_mire_card714 import signed_fixture,play_id
from .test_mire_card714_p3 import make_gear,start,preview

pytestmark=pytest.mark.asyncio

async def fixture(c,ss,mp,*,spell=None,curses=(),trait=None,gear=()):
    cid,h=await signed_fixture(c,ss,mp,weapon=True,successor=True)
    mp.setattr(settings,"enable_card714_mire_v4_local",True)
    mp.setattr(settings,"fate201_secret","p4-synthetic-only-test-secret-714-098")
    if gear:await make_gear(c,ss,mp,cid,h,gear)
    if trait:mp.setattr(settings,"enable_cudgel266",True)
    async with ss() as db:
        ch=await db.get(Character,cid)
        weapon=await db.scalar(select(Item).where(Item.owner_char_id==cid,Item.equipped_slot=="MAIN_HAND"))
        if spell:
            # Existing genuine native seal via controlled birth roll. No
            # client magic creation endpoint, no invented ability.
            assert fate200.roll_incantation(weapon,b"p4-test-secret"*4,"directed-birth-p4",force=spell)==spell
            for code,n in fate200.INCANTATIONS[spell]["price"].items():
                row=await db.scalar(select(Item).where(Item.owner_char_id==cid,Item.template_code==code))
                if row:row.quantity=3
                else:db.add(Item(owner_char_id=cid,hut_id=ch.hut_id,template_code=code,category=ItemCategory.RESOURCE,quantity=3))
        if trait:
            # Already-earned history fixture with authoritative native naming
            # metadata, not a fabricated stat override.
            hist=cudgel266.meta(weapon)
            hist.update(traitOrigin={"type":"donor","property":trait,"donors":["directed-donor-history"],"at":1},
                        repairs=1,uses=[{"id":f"past:{j}"} for j in range(3)])
            cudgel266._name(weapon,hist,trait)
            weapon.genetics={**weapon.genetics,mire.wear222.CREDIT:90}
        if curses:
            state=fate201.condition_state(ch)
            for curse in curses:assert fate200.inflict(state,curse)
            fate201.save_condition_state(ch,state)
        uid=weapon.id
        await db.commit()
    return cid,h,uid

@pytest.mark.parametrize("spell,seed",[("ash_edge",1),("knot_guard",2)])
async def test_p4_native_paid_cast_no_extra_response(isolated,fresh_hut_per_test,monkeypatch,spell,seed):
    c,ss=isolated
    cid,h,uid=await fixture(c,ss,monkeypatch,spell=spell)
    v=await start(c,h,monkeypatch,seed=seed)
    assert v[mire.KEY]["version"]==mire.VERSION4
    # Knot's actual passive guard exists only on a threatening response.
    if spell=="knot_guard":v=await run(c,h,v,"card_mire_end")
    cap=v[mire.KEY]
    cast=next(x for x in cap["hand"] if x.get("magicCode")==spell and x["enabled"])
    assert cast["sourceUUID"]==str(uid)
    spec=fate200.INCANTATIONS[spell]
    assert cast["staminaCost"]>=spec["stamina"]
    assert (await post(c,h,v,play_id(cast))).status_code==409 # no surprise automatic debit
    async with ss() as db:
        char=await db.get(Character,cid)
        before_step=fate201.condition_state(char)["step"]
        weapon=await db.get(Item,uid);before_wear=weapon.durability
        materials={code:await db.scalar(select(Item).where(Item.owner_char_id==cid,Item.template_code==code)) for code in spec["price"]}
        material_before={code:(item.id,item.quantity) for code,item in materials.items()}
    pair=await asyncio.gather(post(c,h,v,cast["castAction"]),post(c,h,v,cast["castAction"]))
    assert all(r.status_code==200 for r in pair),[r.text for r in pair]
    assert sum(r.json()["commandApplied"] for r in pair)==1
    after=await get(c,h)
    receipt=after[mire.RECEIPT];magic=receipt["magicReceipt714"]
    assert magic["weaponUUID"]==str(uid) and magic["code"]==spell and magic["staminaSurcharge"]==spec["stamina"]
    assert receipt["staminaBefore"]-receipt["staminaAfter"]==cast["staminaCost"]
    assert after[mire.KEY]["turn"]==cap["turn"] and after[mire.KEY]["slotsRemaining"]==cap["slotsRemaining"]-1
    assert receipt["hpBefore"]-receipt["hpAfter"]==spec["hp"]
    assert receipt["damage"]==preview(cast,"Урон")
    async with ss() as db:
        char=await db.get(Character,cid)
        assert fate201.condition_state(char)["step"]==before_step # no hidden enemy turn
        assert fate201.condition_state(char)["cooldowns"][str(uid)]==before_step+3
        assert before_wear-(await db.get(Item,uid)).durability==receipt["wear"]
        for code,(id,qty) in material_before.items():
            assert (await db.get(Item,id)).quantity==qty-spec["price"][code]
            assert any(r["uuid"]==str(id) and r["quantity"]==spec["price"][code] for r in magic["materials"])
    assert (await get(c,h))[mire.KEY]==after[mire.KEY]
    monkeypatch.setattr(settings,"enable_card714_mire_v4_local",False)
    monkeypatch.setattr(settings,"enable_card714_mire_local",False)
    assert (await get(c,h))[mire.KEY]==after[mire.KEY]
    v=await run(c,h,after,"card_mire_end")
    if spell=="knot_guard":assert v[mire.RECEIPT]["nativeGuardReduction"]==4
    async with ss() as db:
        char=await db.get(Character,cid);assert fate201.condition_state(char)["step"]==before_step+1
    assert (await post(c,h,v,cast["castAction"])).status_code==409 # cooldown/physical card gone
    await run(c,h,v,"card_mire_retreat")

async def test_p4_curse_spell_trait_native_wear_and_recovery(isolated,fresh_hut_per_test,monkeypatch):
    c,ss=isolated
    cid,h,uid=await fixture(c,ss,monkeypatch,spell="ash_edge",trait="long_service",
                          curses=("rust_breath","sleepless","cold_blood","ash_thirst"),
                          gear=("hide_coat","bast_lapti"))
    v=await start(c,h,monkeypatch,seed=1)
    assert v[mire.KEY]["version"]==mire.VERSION4
    cap=v[mire.KEY];cast=next(r for r in cap["hand"] if r.get("magicCode")=="ash_edge" and r["enabled"])
    v=await run(c,h,v,cast["castAction"])
    r=v[mire.RECEIPT]
    # Real ash_edge wear (ceil(3*0.85)+1 rust=4) plus actual native
    # weapon physical heavy wear (2 + rust - 1 fractional credit).
    assert r["magicReceipt714"]["extraWear"]==4 and r["wear"]==6
    assert r["staminaBefore"]-r["staminaAfter"]==cast["staminaCost"]
    async with ss() as db:
        row=await db.get(Item,uid)
        assert row.genetics[mire.wear222.CREDIT]==20
        assert cudgel266.trait_id(row)=="long_service"
        assert fate200.incantation(row)=="ash_edge"
    # Brace response has no damage; native sleepless ordinary recovery floor(5/2).
    v=await run(c,h,v,"card_mire_end")
    assert v[mire.RECEIPT]["staminaRecovered"]==2
    # Real heavy response: rust on armor as native; cold once after actual
    # native residual and intent modifiers. No hidden extra wear/death roll.
    # Independently compute expected damage from exact saved native source,
    # including one current cold modifier and no double application.
    from app.domains.world import mire063 as story
    from app.domains.combat import gear_062,mire_p4_intent
    async with ss() as db:
        saved=(await db.get(Character,cid)).narrative[story.KEY]
        pin=saved[mire.KEY];legacy=saved["battle"];b=pin["battle"]
        armor=gear_062.effective(legacy["loadout"],legacy["condition"])[1]
        raw=mire_p4_intent.incoming(pin,legacy,mire.raw_incoming(pin))
        residual=max(0,mire.rules.incoming(b,raw)-b["block"])
        residual=max(1,residual-armor) if residual else 0
        expected=curse202.combat_damage({"cold_blood"},residual)
        if expected and not b.get("luckUsed"):expected=max(0,expected-b["mods"].get("luck",0))
        expected=min(pin["hp"],expected)
        wear_budget=gear_062.wear_cost(legacy["loadout"],legacy["condition"],13)
    old=v;v=await run(c,h,v,"card_mire_end")
    r=v[mire.RECEIPT];assert r["rawIncoming"]>0 and r["damageTaken"]==expected and r["nativeArmorWear"]
    assert all(q["unitsBefore"]>=q["unitsAfter"] and q["before"]-q["after"]==min(wear_budget,q["before"]) for q in r["nativeArmorWear"])
    assert (await post(c,h,old,"card_mire_end")).json()["commandApplied"] is False
    await run(c,h,v,"card_mire_retreat")

async def test_p4_unsupported_curse_stays_classic(isolated,fresh_hut_per_test,monkeypatch):
    c,ss=isolated
    cid,h,uid=await fixture(c,ss,monkeypatch,curses=("dead_grip",))
    v=await start(c,h,monkeypatch)
    assert mire.KEY not in v and v["combat"]["status"]=="active"
    await run(c,h,v,"guard")

async def test_p4_native_named_donor_upgrade_used_exact_uuid(isolated,fresh_hut_per_test,monkeypatch):
    c,ss=isolated
    cid,h,uid=await fixture(c,ss,monkeypatch)
    monkeypatch.setattr(settings,"enable_cudgel266",True)
    monkeypatch.setattr(settings,"enable_cudgel266_new_naming",True)
    donor=(await make_gear(c,ss,monkeypatch,cid,h,("knotted_cudgel",)))["knotted_cudgel"]
    # Directed achieved-history fixture through the existing authoritative
    # observation hooks; donor dismantling, named upgrade and combat real API.
    async with ss() as db:
        ch=await db.get(Character,cid)
        target=await db.get(Item,uid);other=await db.get(Item,donor)
        for item in (target,other):
            item.equipped_slot="MAIN_HAND"
            for j in range(3):
                assert cudgel266.record_use(ch,f"directed-existing:{item.id}:{j}","дорога",item=item,opponent="Болотник")
            item.equipped_slot=None
        target.equipped_slot="MAIN_HAND"
        assert cudgel266.record_repair(target,target.durability-1)
        target.genetics={**target.genetics,mire.wear222.CREDIT:90}
        db.add(Item(owner_char_id=cid,hut_id=ch.hut_id,template_code="bog_amber",category=ItemCategory.RESOURCE,quantity=1))
        await db.commit()
    async def operate(action,i,parts=(),trait=None):
        book=(await c.get("/crafting/legacy266",headers=h)).json()
        payload={"action":action,"itemId":str(i),"partIds":list(parts),"version":book["version"],"requestId":str(uuid4()),"confirm":True}
        if trait:payload["traitId"]=trait
        response=await c.post("/crafting/legacy266",headers=h,json=payload)
        assert response.status_code==200,response.text
        return response.json()["result"]
    part=(await operate("donate",donor))["partId"]
    assert (await operate("upgrade",uid,[part],"long_service"))["itemId"]==str(uid)
    async with ss() as db:
        target=await db.get(Item,uid);meta=target.genetics[cudgel266.META]
        history=deepcopy(meta);before=target.durability
        assert await db.get(Item,donor) is None and meta["traitOrigin"]["donors"]==[str(donor)]
        assert cudgel266.trait_id(target)=="long_service" and p4.quote_item(target)
    v=await start(c,h,monkeypatch,seed=1)
    assert v[mire.KEY]["version"]==mire.VERSION4
    heavy=next(r for r in v[mire.KEY]["hand"] if r["enabled"] and r["sourceRole"]=="weapon" and r["code"] in mire.e.HEAVY)
    v=await run(c,h,v,play_id(heavy))
    assert v[mire.RECEIPT]["wear"]==1 # native fractional +15% and existing 90 credit
    async with ss() as db:
        target=await db.get(Item,uid)
        assert target.durability==before-1 and target.genetics[mire.wear222.CREDIT]==20
        assert target.genetics[cudgel266.META]==history
    await run(c,h,v,"card_mire_retreat")

async def test_p4_external_unsupported_affliction_allows_owned_retreat(isolated,fresh_hut_per_test,monkeypatch):
    c,ss=isolated
    cid,h,uid=await fixture(c,ss,monkeypatch,spell="ash_edge")
    v=await start(c,h,monkeypatch,seed=1)
    assert v[mire.KEY]["version"]==mire.VERSION4
    async with ss() as db:
        ch=await db.get(Character,cid);run_state=fate201.condition_state(ch)
        fate200.inflict(run_state,"dead_grip");fate201.save_condition_state(ch,run_state)
        row=await db.get(Item,uid);before=(ch.hp,ch.stamina,row.durability)
        await db.commit()
    v=await get(c,h);cap=v[mire.KEY]
    assert cap["canRetreat"] and not cap["canEnd"] and not any(x["enabled"] for x in cap["hand"])
    assert (await post(c,h,v,"card_mire_end")).status_code==409
    v=await run(c,h,v,"card_mire_retreat")
    assert v["status"]=="return" and mire.KEY not in v
    async with ss() as db:
        ch=await db.get(Character,cid);row=await db.get(Item,uid)
        assert (ch.hp,ch.stamina,row.durability)==before
