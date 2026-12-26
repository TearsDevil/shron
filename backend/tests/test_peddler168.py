"""Daily communal stock and actual HTTP trades on a disposable PostgreSQL."""
import asyncio
from types import SimpleNamespace
import uuid

import pytest
from sqlalchemy import select
from app.core.config import settings
from app.core.game_data import game_data_manager
from app.domains.crafting import equipment160, mastery, workshop125
from app.domains.hut import peddler168
from app.domains.hut.stores import depositable
from app.models.game import Character, Hut, HutPhase, Item, ItemCategory
from .test_package5_integration import test_client,fresh_hut_per_test


@pytest.mark.asyncio
async def test_catalogue_and_rotation_legacy_stock(monkeypatch):
    monkeypatch.setattr(settings, "enable_peddler168", True)
    cfg = await game_data_manager.reload("test-peddler168")
    offers = peddler168.catalogue(cfg)
    assert len(offers) == 21
    assert set.union(*(set(peddler168.stock_for_day(day, cfg)) for day in range(1,13))) == set(offers)
    for day in range(1,13):
        stock = peddler168.stock_for_day(day, cfg)
        assert peddler168.LEGACY <= set(stock)
        assert len([c for c in stock if offers[c].rotation is not None]) == 2
        assert ("160_firm_lapti" in stock) == (day % 4 == 0)
        assert stock == peddler168.stock_for_day(day, cfg)
    for offer in offers.values():
        code = offer.template_code
        assert cfg.get_material(offer.price_code) and offer.price_qty >= 2
        if offer.reward_category == "RESOURCE":
            assert cfg.get_material(code).name == offer.name
            assert depositable(SimpleNamespace(category=ItemCategory.RESOURCE, quantity=1, equipped_slot=None,
                              template_code=code, genetics={"custom_name":offer.name}))
        elif offer.reward_category == "RIDDLE":
            assert cfg.get_riddle(code)
        elif offer.reward_category == "ARMOR":
            entry = equipment160.rows(cfg)[code]
            assert not entry.unique and not entry.drop and entry.rarity=="UNCOMMON"
            assert offer.price_qty > sum(entry.craft.cost.values())
        elif offer.reward_category == "CONSUMABLE":
            recipe = cfg.recipes_riddles.recipes[code]
            assert recipe.category=="CONSUMABLE"
    # Trade consumes >=2 real resources for 1 unit; even every material cycle
    # cannot increase total units. Craft salvage/patches cannot multiply such
    # units through output (legacy cut p%, component exactly 1, variant 1 scrap).
    for code, recipe, slots in mastery.patterns(cfg):
        paid = [c for c in slots if c]
        if paid:
            assert mastery.salvage_limit(len(paid), .6) < len(paid)
    assert all(sum(r["cost"].values()) > r.get("qty",1)
               for r in (workshop125.RECIPES | workshop125.PRACTICE_RECIPES).values())
    from app.domains.hut.service import synchronize_hut_phase
    monkeypatch.setattr("app.domains.hut.service.compute_msk_cycle", lambda:(HutPhase.DAY,44,""))
    old = {code: offer for code, offer in peddler168.stock_for_day(44,cfg).items() if code in peddler168.LEGACY}
    old["rusty_nails"]["stock"]=0
    hut = SimpleNamespace(phase=HutPhase.DAY,day_number=44,peddler_stock=old,world_flags={"other":True})
    assert synchronize_hut_phase(hut)
    assert hut.peddler_stock["rusty_nails"]["stock"]==0 and hut.world_flags["other"]
    assert set(hut.peddler_stock)==peddler168.LEGACY and "160_firm_lapti" in peddler168.merged_stock(hut)
    # Tariff stays the one shown on the current day's quote after reload.
    row=offers["rawhide_strap"]
    previous=row.price_qty
    try:
        row.price_qty=8
        assert peddler168.merged_stock(hut)["rawhide_strap"]["price_qty"]==2
    finally:
        row.price_qty=previous
    hut.world_flags[peddler168.KEY]["counts"]["160_firm_lapti"]=0
    assert not synchronize_hut_phase(hut)
    monkeypatch.setattr(settings,"enable_peddler168",False)
    assert not synchronize_hut_phase(hut)
    monkeypatch.setattr(settings,"enable_peddler168",True)
    assert not synchronize_hut_phase(hut) and peddler168.merged_stock(hut)["160_firm_lapti"]["stock"]==0
    assert not peddler168.region_open({}, "mire")
    assert peddler168.region_open({"road_count":1}, "mire")
    assert not peddler168.region_open({"road_count":999}, "ridge")
    monkeypatch.setattr(settings,"enable_peddler168",False)
    assert set(peddler168.stock_for_day(44,cfg))==peddler168.LEGACY


@pytest.mark.asyncio
async def test_native_stock_trust_gear_supplies_and_shared_race(test_client,fresh_hut_per_test,monkeypatch):
    client, ss = test_client
    monkeypatch.setattr(settings,"app_env","development")
    monkeypatch.setattr(settings,"enable_peddler168",True)
    monkeypatch.setattr(settings,"enable_equipment160",True)
    date = [44,HutPhase.DAY]
    def cycle(): return date[1],date[0],""
    monkeypatch.setattr("app.api.hut.compute_msk_cycle",cycle)
    monkeypatch.setattr("app.domains.hut.service.compute_msk_cycle",cycle)
    from app.domains.hut.service import synchronize_hut_phase
    players=[]
    for _ in range(2):
        response=await client.post("/auth/telegram",json={"dev_tg_id":uuid.uuid4().int%2**51})
        assert response.status_code==200
        auth=response.json()
        players.append((uuid.UUID(auth["snapshot"]["me"]["id"]), {"Authorization":"Bearer "+auth["access_token"]}))
    a,b=players
    async with ss() as db:
        x=await db.get(Character,a[0]); y=await db.get(Character,b[0])
        y.hut_id=x.hut_id
        hut=await db.get(Hut,x.hut_id)
        hut.phase=HutPhase.DAY;hut.day_number=44;hut.peddler_stock={code:o for code,o in peddler168.stock_for_day(44).items() if code in peddler168.LEGACY};peddler168.initialize_day(hut,44)
        for char in (x,y):
            char.onboarding_step=5; char.room_location="izba"; char.narrative={}
            for code,n,genes in (("bast",30,{}),("wolf_sinew",7,{}),("wolf_sinew",20,{"unique":True})):
                db.add(Item(owner_char_id=char.id,hut_id=hut.id,template_code=code,
                            category=ItemCategory.RESOURCE,quantity=n,genetics=genes))
        await db.commit()
    async def snap(player): return (await client.get("/hut/snapshot",headers=player[1])).json()
    async def buy(player,code,stock,day=44):
        return await client.post("/hut/peddler/trade",headers=player[1],
                 json={"template_code":code,"expected_day":day,"expected_stock":stock})
    start=await snap(a)
    stock=start["hut"]["peddler_stock"]
    assert "160_firm_lapti" not in stock and "bog_oak" not in stock and "forged_spike" not in stock
    assert peddler168.KEY not in start["hut"]["world_flags"]
    assert stock["rawhide_strap"]["owned"]==7
    assert (await buy(a,"160_firm_lapti",1)).status_code==409

    async with ss() as db:
        for p in players:
            char=await db.get(Character,p[0]);char.narrative={"road_count":1}
        await db.commit()
    assert "доверие" in (await snap(a))["hut"]["peddler_stock"]["160_firm_lapti"]["locked_reason"]
    assert (await buy(a,"160_firm_lapti",1)).status_code==409
    async with ss() as db:
        for p in players:
            char=await db.get(Character,p[0])
            char.narrative={**char.narrative,"residents124":{"version":1,"people":{"elder":{"intro":"listen","accepted_at":0,"errand":"private"}}}}
        await db.commit()
    gear=(await snap(a))["hut"]["peddler_stock"]["160_firm_lapti"]
    assert not gear["locked_reason"] and gear["item"]["stats"]["armor"]==2
    race=await asyncio.gather(*[buy(p,"160_firm_lapti",1) for p in players])
    assert sorted(r.status_code for r in race)==[200,409]
    winner=players[next(i for i,r in enumerate(race) if r.status_code==200)]
    result=await snap(winner)
    item=next(i for i in result["me"]["inventory"] if i["genetics"].get("equipment160")=="160_firm_lapti")
    assert item["template_code"]=="bast_lapti" and item["durability"]==60 and item["display_rarity"]=="UNCOMMON"
    assert result["hut"]["peddler_stock"]["160_firm_lapti"]["stock"]==0
    assert (await buy(winner,"160_firm_lapti",1)).status_code==409

    # One legitimate payment uses only ordinary material; protected stack stays.
    res=await buy(a,"rawhide_strap",4);assert res.status_code==200,res.text
    assert (await buy(a,"rawhide_strap",4)).status_code==409
    now=await snap(a)
    sinew=[i for i in now["me"]["inventory"] if i["template_code"]=="wolf_sinew"]
    assert sum(i["quantity"] for i in sinew if not i["genetics"].get("unique"))==5
    assert sum(i["quantity"] for i in sinew if i["genetics"].get("unique"))==20
    for qty in (3,2):
        result=await buy(a,"field_wrap",qty);assert result.status_code==200,result.text
    supplies=[i for i in (await snap(a))["me"]["inventory"] if i["template_code"]=="field_wrap"]
    assert len(supplies)==2 and all(i["quantity"]==1 and i["genetics"]["stats"]["heal"]==15 for i in supplies)
    async with ss() as db:
        ch=await db.get(Character,a[0]);ch.hp=60;await db.commit()
    for supply in supplies:
        answer=await client.post("/crafting/use",headers=a[1],json={"item_id":supply["id"]})
        assert answer.status_code==200,answer.text
    assert (await snap(a))["me"]["hp"]==90
    assert not [i for i in (await snap(a))["me"]["inventory"] if i["template_code"]=="field_wrap"]

    # Real restart/update calls are idempotent within same phase/day, then
    # regenerate only on following DAY. Stale old-day quote stays invalid.
    async with ss() as db:
        ch=await db.get(Character,a[0]);hut=await db.get(Hut,ch.hut_id)
        assert not synchronize_hut_phase(hut)
        assert peddler168.merged_stock(hut)["160_firm_lapti"]["stock"]==0
        date[:]=[44,HutPhase.NIGHT]
        assert synchronize_hut_phase(hut) and hut.peddler_stock=={}
        await db.commit()
    assert not (await snap(a))["hut"]["peddler_stock"]
    assert (await buy(a,"rags",5)).status_code==409
    async with ss() as db:
        ch=await db.get(Character,a[0]);hut=await db.get(Hut,ch.hut_id)
        date[:]=[45,HutPhase.DAY]
        assert synchronize_hut_phase(hut)
        assert "160_firm_lapti" not in peddler168.merged_stock(hut)
        await db.commit()
    assert (await buy(a,"rags",5)).status_code==409  # old quote
    assert (await buy(a,"rags",5,45)).status_code==400 # not enough branches
