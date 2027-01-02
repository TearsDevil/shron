import asyncio
from collections import Counter
from types import SimpleNamespace
import uuid

import pytest
from sqlalchemy import select

from app.core.config import settings
from app.core.game_data import game_data_manager
from app.domains.crafting import mastery, workshop125 as w
from app.domains.narrative import residents124 as npc
from app.domains.world import hunt087
from app.models.game import Character, HutRoom, Item, ItemCategory
from tests.test_package5_integration import test_client


async def test_recipe_contract_and_resource_sinks():
    cfg = await game_data_manager.reload("workshop125")
    results = set()
    used_trophies = Counter()
    assert len(w.RECIPES) >= 15
    normal = set()
    story = {}
    for key, row in w.RECIPES.items():
        out = cfg.recipes_riddles.recipes[row["out"]]
        assert out.category == ItemCategory.CONSUMABLE and not out.repair_cost
        assert row["out"] not in row["cost"]
        assert sum(row["cost"].values()) > row.get("qty", 1)
        assert all(type(v) is int and v > 0 for v in row["cost"].values())
        combination = frozenset(row["cost"].items())
        assert combination not in results
        results.add(combination)
        assert not any(Counter(code for code in slots if code) == row["cost"] for _,_,slots in mastery.patterns(cfg))
        for code in row["cost"]:
            assert code in w.TROPHIES or cfg.get_material(code)
        special = w.TROPHIES.keys() & row["cost"].keys()
        if special:
            assert row["resident"] in w.PEOPLE and len(special) == 1
            used_trophies.update(special)
        else:
            assert "resident" not in row
            if row.get("story251"):
                story[key] = row["story251"]
            else:
                normal.add(key)
    assert used_trophies == Counter(w.TROPHIES.keys())
    # Six ordinary preparations plus the two existing story-gated recipes.
    # Preserve the exact authored catalogue instead of silently counting the
    # latter as ordinary recipes (the old hard-coded count failed on 0.9.16).
    assert normal == {"washed_rag_wrap", "sinew_wrap", "charcoal_filter",
                      "bone_filter", "hearth_game", "fish_on_chips"}
    assert story == {"seam251": "ADV_232_EGG", "stove251": "ADV_232_STOVE"}
    # Salvage always destroys one actual crafted item and recovers less than paid.
    # No recipe can disassemble a prepared consumable or turn it back into resources.
    for code, recipe, slots in mastery.patterns(cfg):
        paid = [c for c in slots if c]
        item = SimpleNamespace(template_code=code, category=ItemCategory(recipe.category),
                               equipped_slot=None, quantity=1, genetics={"materials":paid})
        part = w.recovered_component(item,cfg)
        if part:
            assert part["code"] in paid and 0 < part["quantity"] < len(paid)
            assert not cfg.get_material(part["code"]).is_catalyst
        if item.category == ItemCategory.CONSUMABLE:
            assert part is None
        item.genetics = {}
        assert w.recovered_component(item,cfg) is None


async def test_real_workshop_transactions(test_client, monkeypatch):
    client, sessions = test_client
    monkeypatch.setattr(settings, "app_env", "development")
    auth = await client.post("/auth/telegram",json={"dev_tg_id": uuid.uuid4().int % 2**51})
    assert auth.status_code == 200
    user = auth.json()
    headers = {"Authorization": "Bearer " + user["access_token"]}
    cid = uuid.UUID(user["snapshot"]["me"]["id"])
    stock = {}
    gear = {}
    trophy = "hunt_trophy_guard_shard"
    async with sessions() as db:
        char = await db.get(Character,cid)
        char.onboarding_step = 5
        char.narrative = {"resident": True, "revision": 7, "unchanged": "126"}
        room = await db.scalar(select(HutRoom).where(HutRoom.hut_id==char.hut_id,HutRoom.room_code=="cellar_1"))
        room.is_unlocked = True
        room.stations = {"workbench":1}
        for k,n in {"rags":8,"bast":8,"dry_branch":3,"wood_chips":5}.items():
            item=await db.scalar(select(Item).where(Item.owner_char_id==cid,Item.template_code==k))
            if item is None:
                item=Item(owner_char_id=cid,hut_id=char.hut_id,template_code=k,category=ItemCategory.RESOURCE)
                db.add(item)
            item.quantity=n
            await db.flush()
            stock[k]=str(item.id)
        for label, slot in {"work":"MAIN_HAND","spare":None}.items():
            item=Item(owner_char_id=cid,hut_id=char.hut_id,category=ItemCategory.WEAPON,template_code="knotted_cudgel",
                      equipped_slot=slot,durability=10,max_durability=40,quantity=1,
                      genetics={"materials":["dry_branch","bast"],"custom_name":label})
            db.add(item)
            await db.flush()
            gear[label]=str(item.id)
        t=Item(owner_char_id=cid,hut_id=char.hut_id,category=ItemCategory.QUEST,template_code=trophy,
                 genetics={"huntTrophy":"boundary_guard"},quantity=1)
        db.add(t)
        await db.commit()
    async def book():
        res = await client.get("/crafting/book",headers=headers)
        assert res.status_code==200,res.text[:300]
        return res.json()
    async def mutate(path, **body):
        return await client.post("/crafting/"+path, headers=headers,json=body)
    async def latest(path, **body):
        return await mutate(path,version=(await book())["inventory_version"],**body)
    def qty(s,code):
        return sum(i["quantity"] for i in s["me"]["inventory"] if i["template_code"]==code)
    b = await book()
    assert b["workshop125"]["materials"]["rags"]["source"]
    assert b["workshop125"]["patches"][gear["work"]]["target"] == 18
    assert b["workshop125"]["salvage"][gear["spare"]]["code"] == "dry_branch"
    assert (await latest("provisions",recipe_id="guard_press")).status_code == 409
    assert (await latest("salvage",component=True,item_id=gear["work"])).status_code == 409
    requests = await asyncio.gather(*[mutate("provisions",recipe_id="washed_rag_wrap",version=b["inventory_version"]) for _ in range(2)])
    assert sorted(r.status_code for r in requests)==[200,409]
    prepared=next(r.json() for r in requests if r.status_code==200)
    assert prepared["result"]["items"][0]["genetics"]["stats"]=={"heal":15}
    assert qty(prepared["snapshot"],"rags")==6
    assert qty(prepared["snapshot"],"bast")==7
    version=(await book())["inventory_version"]
    requests=await asyncio.gather(*[mutate("salvage",component=True,item_id=gear["spare"],version=version) for _ in range(2)])
    assert sorted(r.status_code for r in requests)==[200,409]
    result=next(r.json() for r in requests if r.status_code==200)
    assert qty(result["snapshot"],"dry_branch")==4
    res=await latest("maintain",patch=True,item_id=gear["work"])
    assert res.status_code==200,res.text[:400]
    assert qty(res.json()["snapshot"],"wood_chips")==3
    assert (await latest("maintain",patch=True,item_id=gear["work"])).status_code == 409
    assert (await mutate("maintain",item_id=gear["work"])).status_code == 200
    async with sessions() as db:
        char=await db.get(Character,cid)
        assert char.narrative["unchanged"]=="126" and char.narrative["revision"]==7
        char.narrative={**char.narrative, npc.KEY:{"version":1,"people":{"elder":{
            "intro":"listen","accepted_at":0,"errand":"private","trusted":True}}},hunt087.KEY:{"status":"tracks"}}
        working=await db.get(Item,uuid.UUID(gear["work"]))
        assert not working.genetics.get("workshop125Patched")
        working.durability=10
        await db.commit()
    assert (await latest("provisions",recipe_id="guard_press")).status_code == 409
    assert (await latest("maintain",item_id=gear["work"],patch=True)).status_code == 409
    async with sessions() as db:
        char=await db.get(Character,cid)
        char.narrative={**char.narrative,hunt087.KEY:{"status":"retreated"}}
        await db.commit()
    assert (await book())["workshop125"]["patches"][gear["work"]]["target"] == 24
    b=await book()
    requests=await asyncio.gather(*[mutate("provisions",recipe_id="guard_press",version=b["inventory_version"]) for _ in range(2)])
    assert sorted(r.status_code for r in requests)==[200,409]
    result=next(r.json() for r in requests if r.status_code==200)
    assert qty(result["snapshot"],trophy)==0
    assert qty(result["snapshot"],"rags")==4
    items=result["result"]["items"]
    assert len(items)==2 and len({i["id"] for i in items})==2
    assert all(i["template_code"]=="field_wrap" and i["quantity"]==1 for i in items)
