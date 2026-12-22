import asyncio
import uuid
from types import SimpleNamespace as Obj

from sqlalchemy import select
from app.core.config import settings
from app.domains.crafting import mastery as m
from app.models.game import Character, HutRoom, Item, ItemCategory
from tests.test_package5_integration import test_client


def test_limits_and_old_character():
    old = Obj(skills={"crafting": {"level": 6}})
    for job in m.rules["names"]:
        assert m.experience(old, job) == 0
        m.train(old, job, 8)
        assert m.level(m.experience(old, job)) == 2
    assert old.skills["crafting"]["level"] == 6
    for count in range(1, 5):
        for ratio in [.3, .5, .6, 1]:
            assert 0 <= m.salvage_limit(count, ratio) <= count * .6
    coat = Obj(durability=4, equipped_slot="BODY", genetics={"stats":{"armor":6}})
    assert 0 < m.benefits([coat])[1] == m.benefits([coat,coat])[1] < 1
    coat.genetics["perks"]=[{"modifiers":{"morok_resist_pct":.15,"stamina_cost_mult":-.1}}]
    assert m.benefits([coat,coat])[2:]==(.15,.1)
    coat.durability = 0
    assert m.benefits([coat])[1] == 0


async def test_variants_and_single_treatment(test_client, monkeypatch):
    client, sessions = test_client
    monkeypatch.setattr(settings, "app_env", "development")
    auth = (await client.post("/auth/telegram",json={"dev_tg_id":uuid.uuid4().int%2**51})).json()
    headers = {"Authorization":"Bearer "+auth["access_token"]}
    cid = uuid.UUID(auth["snapshot"]["me"]["id"])
    ids = {}
    async with sessions() as db:
        char = await db.get(Character, cid)
        char.onboarding_step = 5
        char.hp = 31
        char.narrative = {"resident":True, "trail_due":{"old":7}, "revision":9}
        room = await db.scalar(select(HutRoom).where(HutRoom.hut_id==char.hut_id,HutRoom.room_code=="cellar_1"))
        room.is_unlocked = True
        for code,qty in [("dry_branch",1),("hazel_rod",1),("bast",5)]:
            item=await db.scalar(select(Item).where(Item.owner_char_id==cid,Item.template_code==code))
            if not item:
                item=Item(owner_char_id=cid,hut_id=char.hut_id,category=ItemCategory.RESOURCE,template_code=code)
                db.add(item)
            item.quantity=qty
            await db.flush()
            ids[code]=str(item.id)
        await db.commit()

    async def make(base, expected=200):
        book=(await client.get("/crafting/book",headers=headers)).json()
        body=dict(base_item_id=ids[base],binding_item_id=ids["bast"],version=book["inventory_version"])
        res=await client.post("/crafting/craft",headers=headers,json=body)
        assert res.status_code==expected, res.text[:160]
        if expected==200:
            return res.json()["result"]

    first = await make("dry_branch")
    second = await make("hazel_rod")
    assert first["item"]["template_code"] == second["item"]["template_code"] == "knotted_cudgel"
    assert first["quality_breakdown"]["b_mat"] < second["quality_breakdown"]["b_mat"]
    wrap = (await make("bast"))["item"]
    await make("bast",400)
    async def use():
        return await client.post("/crafting/use",headers=headers,json={"item_id":wrap["id"]})
    async with sessions() as db:
        char=await db.get(Character,cid)
        char.narrative={**char.narrative,"edge":{"visited":[],"area":"overgrown_edge"}}
        await db.commit()
    assert (await use()).status_code==409
    async with sessions() as db:
        char=await db.get(Character,cid)
        char.narrative={**char.narrative,"edge":None}
        await db.commit()
    assert sorted(r.status_code for r in await asyncio.gather(use(),use()))==[200,409]
    async with sessions() as db:
        char=await db.get(Character,cid)
        assert char.hp==31+round(wrap["genetics"]["stats"]["heal"])
        assert char.narrative["trail_due"]=={"old":7}
        assert m.experience(char,"herbalist")==4
        assert m.experience(char,"carpenter")==8

    uid = first["item"]["id"]
    async def act(command, **kwargs):
        return await client.post("/crafting/"+command, headers=headers, json=dict(item_id=uid, **kwargs))
    assert (await act("equip",equip=True)).status_code == 200
    assert (await act("salvage")).status_code == 400
    async with sessions() as db:
        gear=await db.get(Item,uuid.UUID(uid))
        assert gear.equipped_slot == "MAIN_HAND"
        gear.durability -= 3
        await db.commit()
    # SHR-DEV-167: three points of wear cost only the remaining single bast.
    assert (await act("maintain")).status_code == 200
    async with sessions() as db:
        gear=await db.get(Item,uuid.UUID(uid))
        assert gear.durability == gear.max_durability
        assert not await db.get(Item,uuid.UUID(ids["bast"]))
        gear.durability=1
        await db.commit()
    assert (await act("maintain")).status_code == 409
    async with sessions() as db:
        gear=await db.get(Item,uuid.UUID(uid))
        assert gear.durability==1
        for code in ("dry_branch","bast"):
            db.add(Item(owner_char_id=cid,hut_id=gear.hut_id,category=ItemCategory.RESOURCE,template_code=code,quantity=2))
        await db.commit()
    assert sorted(r.status_code for r in await asyncio.gather(act("maintain"),act("maintain")))==[200,409]
    async with sessions() as db:
        gear=await db.get(Item,uuid.UUID(uid))
        assert gear.durability == gear.max_durability
        for code in ("dry_branch","bast"):
            assert await db.scalar(select(Item.quantity).where(Item.owner_char_id==cid,Item.template_code==code)) == 1
    assert (await act("equip",equip=False)).status_code == 200
    responses=await asyncio.gather(act("salvage"),act("salvage"))
    assert sorted(r.status_code for r in responses)==[200,404]
    result=next(r.json()["result"] for r in responses if r.status_code==200)
    assert sum(i["quantity"] for i in result["scrap_gained"]+result["recovered_rare"]) <= 1
    async with sessions() as db:
        assert not await db.get(Item,uuid.UUID(uid))
        assert m.experience(await db.get(Character,cid),"carpenter")==8


def test_catalog_paths():
    import json
    data=lambda name: json.loads((settings.game_data_dir/name).read_text())
    recipes=data("recipes_riddles.json")["recipes"]
    mats=data("materials_genes.json")["materials"]
    assert set(recipes)==set(m.rules["recipes"])
    paths=set()
    for code,recipe in recipes.items():
        job,rank=m.rules["recipes"][code]
        assert job in m.rules["names"] and 1 <= rank <= len(m.thresholds)
        assert 1 <= recipe["required_workbench_level"] <= 3
        for base in [recipe["slots"]["base"],*m.rules["variants"].get(code,[])]:
            slots={**recipe["slots"],"base":base}
            key=tuple(slots[k] for k in ("base","binding","working_part"))
            assert key not in paths
            paths.add(key)
            for slot,mat in slots.items():
                if mat:
                    assert not mats[mat]["is_scrap"] and slot.upper() in mats[mat]["allowed_slots"]
        assert all(mat in mats and n>0 for mat,n in recipe["repair_cost"].items())
    for job in m.rules["names"]:
        assert any(pair==[job,1] and recipes[code]["required_workbench_level"]==1
                   for code,pair in m.rules["recipes"].items())
    assert len(paths)==29
    survival=data("survival_042.json")
    tables=data("drops.json")["tables"]
    found={k for event in survival["events"] for c in event["choices"]
           for o in c["possible_outcomes"] if o["chance"] for k in o.get("loot_gain",[])}
    for area in survival["regional_drops"].values():
        for table,codes in area.items():
            found.update(x["template_code"] for x in tables[table] if x["chance"] and x["template_code"] in codes)
    assert 0 < m.rules["iron_chance"] < m.rules["iron_chance"]+m.rules["ash_chance"] <= 1
    found.update(["iron_strip","ash_dust","rags"])
    for tool,(_,food,_) in m.rules["foraging"].items():
        assert all(k in found for k in recipes[tool]["slots"].values() if k)
        found.add(food)
    for path in paths:
        assert all(k in found for k in path if k)
    assert all(set(recipe["repair_cost"]) <= found for recipe in recipes.values())
    for code,(area,food,stat) in m.rules["foraging"].items():
        item=Obj(template_code=code,durability=5,equipped_slot="MAIN_HAND",genetics={"stats":{stat:12}})
        assert m.forage(item,area,.4)==food and not m.forage(item,"other",0)
        item.durability=0
        assert not m.forage(item,area,0)
