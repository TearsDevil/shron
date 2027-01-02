"""Real signed native craft/equip & P4 accessory route on disposable PG.
Materials, bench tier, craft level and initial deal are directed fixtures."""
import asyncio
from copy import deepcopy
from uuid import UUID
import pytest
from sqlalchemy import select
from app.core.config import settings
from app.core.game_data import game_data_manager
from app.domains.combat import mire_card714 as mire, mire_p4_accessory as accessory
from app.domains.crafting import service
from app.domains.world import fate200
from app.models.game import Item,ItemCategory,Character,HutRoom,ItemRarity
from .test_mire063 import isolated,get,post,run
from .test_package5_integration import test_client,fresh_hut_per_test
from .test_mire_card714 import signed_fixture
from .test_mire_card714_p3 import start

pytestmark=pytest.mark.asyncio
ACCESSORIES=("hearth_torch","rawhide_satchel","bark_sign","smith_hammer")

async def craft_kit(c,ss,mp,cid,h,*,coat=False,accessory_codes=ACCESSORIES):
    cfg=game_data_manager.current;materials={}
    codes=("knotted_cudgel",)+(("hide_coat",) if coat else ())+tuple(accessory_codes)
    async with ss() as db:
        ch=await db.get(Character,cid)
        ch.unlocked_recipes=list(codes)
        ch.skills={**(ch.skills or {}),"crafting":{"level":6}}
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
                row.quantity=8;materials[mat]=str(row.id)
        await db.commit()
    ids={}
    for code in codes:
        rec=cfg.recipes_riddles.recipes[code]
        with mp.context() as local:
            # Fixed legal manufacturing draws; ordinary canonical weapon seal
            # created once by real native service without active spell.
            roll=15 if code=="hide_coat" else 10 if code=="knotted_cudgel" else 4
            local.setattr(service.random,"randint",lambda *args:roll)
            local.setattr(service.random,"uniform",lambda *args:1.0)
            stable=fate200.stable_number
            local.setattr(fate200,"stable_number",lambda secret,*args:99 if args and args[0]=="incantation" else stable(secret,*args))
            book=(await c.get("/crafting/book",headers=h)).json()
            resp=await c.post("/crafting/craft",headers=h,json={
                "base_item_id":materials[rec.slots.base],"binding_item_id":materials.get(rec.slots.binding),
                "working_part_item_id":materials.get(rec.slots.working_part),"version":book["inventory_version"]})
            assert resp.status_code==200,(code,resp.text)
            item=resp.json()["result"]["item"]
            assert item["template_code"]==code
            ids[code]=UUID(item["id"])
    for uid in ids.values():
        resp=await c.post("/crafting/equip",headers=h,json={"item_id":str(uid),"equip":True})
        assert resp.status_code==200,resp.text
    return ids

@pytest.mark.parametrize("coat",[False,True])
async def test_p4_accessory_actual_craft_full_native_loadout_retreat(isolated,fresh_hut_per_test,monkeypatch,coat):
    c,ss=isolated
    cid,h=await signed_fixture(c,ss,monkeypatch,weapon=False,successor=True)
    monkeypatch.setattr(settings,"fate201_secret","p4-accessory-test-only-714-098-secret")
    monkeypatch.setattr(settings,"enable_card714_mire_v4_local",True)
    monkeypatch.setattr(settings,"enable_card714_mire_v4_accessory_local",True)
    ids=await craft_kit(c,ss,monkeypatch,cid,h,coat=coat)
    async with ss() as db:
        saved={code:await db.get(Item,i) for code,i in ids.items()}
        assert saved["knotted_cudgel"].rarity==ItemRarity.COMMON
        if coat:assert saved["hide_coat"].rarity==ItemRarity.FINE
        for code in ACCESSORIES:assert accessory.quote(saved[code]),(code,saved[code].rarity,saved[code].genetics)
        originals={code:(r.id,r.owner_char_id,r.equipped_slot,r.durability,r.quantity,deepcopy(r.genetics)) for code,r in saved.items() if code in ACCESSORIES}
    v=await start(c,h,monkeypatch,seed=1)
    card=v[mire.KEY]
    assert card["version"]==mire.VERSION4A and card["handLimit"]==5 and card["deckSize"]==24
    assert {x["uuid"] for x in card["accessories714"]}=={str(ids[code]) for code in ACCESSORIES}
    assert card["sources"]["weapon"]["uuid"]==str(ids["knotted_cudgel"])
    assert not card["sources"]["shield"]
    if coat:assert card["sources"]["armor"]["uuid"]==str(ids["hide_coat"])
    else:assert not card["sources"]["armor"]
    assert not any(r.get("sourceTemplate") in ACCESSORIES for r in card["hand"])
    async with ss() as db:
        ch=await db.get(Character,cid)
        saved=ch.narrative[mire.mire063.KEY];kit=saved["battle"]["loadout"];pin=saved[mire.KEY]
        pieces={r["slot"]:r for r in kit["armor"]}
        assert pieces["BACK"]["protection"]==pieces["NECK"]["protection"]==0
        assert set(pieces)==({"BACK","BODY","NECK"} if coat else {"BACK","NECK"})
        assert kit["armorPoints"]==(pieces["BODY"]["protection"] if coat else 0)
        from app.domains.combat import gear_062
        actual_rows=(await db.scalars(select(Item).where(Item.owner_char_id==cid,Item.equipped_slot.is_not(None)))).all()
        expected=gear_062.build_loadout(actual_rows,gear160=True)
        assert kit["weight"]==expected["weight"] and kit["initiative"]==expected["initiative"]
        assert kit["stamina"]==card["maxStamina"]==expected["stamina"]
        assert kit["armorPoints"]==expected["armorPoints"]
        assert set(pin["gear"])==({"weapon","armor"} if coat else {"weapon"})
    monkeypatch.setattr(settings,"enable_card714_mire_v4_accessory_local",False)
    monkeypatch.setattr(settings,"enable_card714_mire_v4_local",False)
    monkeypatch.setattr(settings,"enable_card714_mire_local",False)
    assert (await get(c,h))[mire.KEY]==card
    v=await run(c,h,v,"card_mire_end")
    pair=await asyncio.gather(post(c,h,v,"card_mire_end"),post(c,h,v,"card_mire_end"))
    assert all(r.status_code==200 for r in pair),[r.text for r in pair]
    assert sum(r.json()["commandApplied"] for r in pair)==1
    v=await get(c,h);receipt=v[mire.RECEIPT]
    assert receipt["rawIncoming"]>0
    assert {x["uuid"] for x in receipt["nativeArmorWear"]}==({str(ids["hide_coat"])} if coat else set())
    assert v[mire.KEY]["version"]==mire.VERSION4A
    v=await run(c,h,v,"card_mire_retreat")
    assert v["status"]=="return" and mire.KEY not in v
    await run(c,h,v,"home")
    async with ss() as db:
        for code,expected in originals.items():
            r=await db.get(Item,ids[code])
            assert (r.id,r.owner_char_id,r.equipped_slot,r.durability,r.quantity,r.genetics)==expected

async def test_p4_accessory_unknown_extension_stays_classic(isolated,fresh_hut_per_test,monkeypatch):
    c,ss=isolated
    cid,h=await signed_fixture(c,ss,monkeypatch,weapon=False,successor=True)
    monkeypatch.setattr(settings,"fate201_secret","p4-accessory-test-only-714-098-secret")
    monkeypatch.setattr(settings,"enable_card714_mire_v4_local",True)
    monkeypatch.setattr(settings,"enable_card714_mire_v4_accessory_local",True)
    ids=await craft_kit(c,ss,monkeypatch,cid,h)
    async with ss() as db:
        item=await db.get(Item,ids["smith_hammer"])
        item.genetics={**item.genetics,"unknown_trait":{"code":"not_proved"}}
        assert accessory.quote(item) is None
        await db.commit()
    v=await start(c,h,monkeypatch)
    assert mire.KEY not in v and v["combat"]["status"]=="active"
    await run(c,h,v,"guard")
