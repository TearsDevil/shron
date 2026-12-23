"""Chapter VIII uses native duo transport, real gear and personal settlement."""
import asyncio

import pytest
from sqlalchemy import select, text

from app.core.config import settings
from app.domains.combat import coop_battle157, duo157, leshy179 as rules
from app.domains.world import leshy179 as chapter, life153
from app.models.game import Character, Item
from app.ws.manager import ws_manager
from .test_coop156_integration import BackSocket
from .test_package5_integration import test_client
from .test_leshy179_http import (
    candidate_defaults, complete_vii, enable, challenge, get, step, act,
    material_qty, pg, state_and_items,
)


def bare(i,hp=100):
    return dict(id=str(i),name=str(i),hp=hp,maxHp=100,stamina=100,maxStamina=100,
                attack=15,armor=0,damageType="blunt",attackCost=9,aidCharges=1,aidPower=24)


def test_roots_and_coordinated_bark():
    b=duo157.initial(rules.ID,[bare(0),bare(1)],seed=0)
    b.update(phase=2,enemyHp=130,intent="leshy_root_grab")
    b=duo157.turn(b,["attack","attack"])
    bound=next(i for i,h in enumerate(b["heroes"]) if h["rooted"])
    assert b["intent"]=="leshy_root_crush"
    assert "free" in duo157.available(b,bound)
    actions=["defend","defend"]
    actions[1-bound]="free"
    b=duo157.turn(b,actions)
    assert not any(h["rooted"] for h in b["heroes"])
    assert any(e["type"]=="free" and e["target"]==bound for e in b["events"])
    b.update(phase=3,enemyHp=65,intent="rest",teamOpening=False)
    b=duo157.turn(b,["attack","attack"])
    assert b["enemyHp"]>=63
    b.update(intent="leshy_sweep")
    b=duo157.turn(b,["cover","attack"])
    assert b["teamOpening"]
    previous_hp=b["enemyHp"]
    b.update(intent="rest")
    b=duo157.turn(b,["attack","attack"])
    assert b["enemyHp"]<previous_hp-2
    assert "free" not in duo157.action_ids(duo157.initial("bog_wraith",[bare(0),bare(1)]))


def test_clues_open_real_team_windows_and_reduce_telegraph_cost():
    researched=[dict(bare(i),leshyClues=list(rules.CLUES)) for i in range(2)]
    base=duo157.initial(rules.ID,[bare(0),bare(1)],seed=0)
    known=duo157.initial(rules.ID,researched,seed=0)
    a=duo157.turn(base,["distract","attack"])
    b=duo157.turn(known,["distract","attack"])
    assert a["enemyHp"]==b["enemyHp"]
    assert a["intent"]=="leshy_cleave" and b["intent"]=="rest"
    assert b["supportInsightSpent"] and b["forcedBreath"]
    b=duo157.turn(b,["defend","attack"])
    assert b["intent"]=="leshy_cleave" and not b.get("forcedBreath")
    assert b["heroes"][0]["pauseOpening"] and b["heroes"][1]["pauseOpening"]
    assert duo157.action_cost(b,0,"cover")<duo157.action_cost(a,0,"cover")
    # Phase III memory can extend, but not create, the coordinated bark crack.
    for s in (a,b):
        s.update(phase=3,intent="rest",enemyHp=65,teamOpening=False)
    closed=duo157.turn(b,["defend","attack"])
    assert not closed["heroes"][0]["pauseOpening"]
    b["teamOpening"]=True
    opened=duo157.turn(b,["defend","attack"])
    assert opened["heroes"][1]["pauseOpening"]
    assert opened["enemyHp"]<closed["enemyHp"]

def test_down_rescue_spends_one_medicine():
    b=duo157.initial(rules.ID,[bare(0,3),bare(1)],seed=1)
    b=duo157.turn(b,["attack","defend"])
    assert b["heroes"][0]["down"]
    b.update(intent="rest")
    b=duo157.turn(b,[None,"aid"])
    assert b["heroes"][0]["hp"]==24 and not b["heroes"][0]["down"]
    assert b["heroes"][0]["rescued"] and b["heroes"][1]["aidUsed"]==1
    assert "aid" not in duo157.available(b,1)


async def pair(pg,monkeypatch,low=False):
    c,ss=pg
    async with ss() as db:
        if not await db.scalar(text("select to_regclass('public.shron_coop_battle157') IS NOT NULL")):
            pytest.skip("requires dedicated 179 PostgreSQL schema")
    hut,a,ha=await complete_vii(c,ss,monkeypatch,prepared=not low,low_hp=low)
    _,b,hb=await complete_vii(c,ss,monkeypatch)
    async with ss() as db:
        hero=await db.get(Character,b); hero.hut_id=hut
        for item in (await db.scalars(select(Item).where(Item.owner_char_id==b))).all():
            item.hut_id=hut
        await db.commit()
    enable(monkeypatch)
    await challenge(c,ha);await challenge(c,hb)
    monkeypatch.setattr(settings,"enable_coop157",True)
    orig=duo157.initial
    monkeypatch.setattr(duo157,"initial",lambda foe,heroes,**kw:orig(foe,heroes,**{**kw,"seed":1 if low else 0}))
    sockets=[(cid,await ws_manager.connect(hut,cid,BackSocket())) for cid in (a,b)]
    r=await c.post("/coop157/invite",json={"targetId":str(b)},headers=ha)
    assert r.status_code==200,r.text
    sid=r.json()["session"]["id"]
    async def cmd(h,round_no,action):
        r=await c.post("/coop157/command",headers=h,json={"sessionId":sid,"round":round_no,"action":action})
        assert r.status_code==200,r.text
        return r.json()["session"]
    async def read(h):
        r=await c.get("/coop157",headers=h);assert r.status_code==200,r.text
        return r.json()["session"]
    await cmd(hb,0,"accept")
    return hut,(a,b),(ha,hb),sockets,sid,cmd,read


def tactic(views):
    legal=[v["canAct"] for v in views]
    state=views[0]
    hs=state["heroes"]; result=[None,None]
    def pick(i,*xs):return next((x for x in xs if x in legal[i]),None)
    for i in range(2):
        if "aid" in legal[i] and (hs[1-i]["down"] or hs[1-i]["hp"]<=45):result[i]="aid"
        elif "free" in legal[i]:result[i]="free"
    candidates=[i for i in range(2) if legal[i] and result[i] is None]
    if state["intent"]=="rest":
        for i in candidates:result[i]=pick(i,"attack","defend")
    elif len(candidates)==2:
        i=max(candidates,key=lambda i:(hs[i]["stamina"],hs[i]["hp"],i==state["round"]%2))
        result[i]=pick(i,"cover","distract","defend") if state["intent"] in {"leshy_sweep","leshy_wood_shards"} else pick(i,"distract","cover","defend")
        result[1-i]=pick(1-i,"attack","defend")
    else:
        for i in candidates:result[i]=pick(i,"defend","attack")
    return result


@pytest.mark.asyncio
async def test_signed_joint_victory_personal_reports_once(pg,monkeypatch):
    c,ss=pg
    hut,ids,headers,sockets,sid,cmd,read=await pair(pg,monkeypatch)
    loot=[await material_qty(ss,cid,"ancient_heartwood") for cid in ids]
    try:
        phases=set()
        for _ in range(53):
            views=await asyncio.gather(*(read(h) for h in headers))
            s=views[0]
            if s["status"]!="active":break
            phases.add(s["phase"])
            assert s["barkDamaged"]==(s["phase"]==3)
            actions=tactic(views)
            await asyncio.gather(*(cmd(headers[i],s["round"],a) for i,a in enumerate(actions) if a))
        assert s["status"]=="victory" and phases=={1,2,3},s
        assert all(not x["down"] and not x["defeated"] and not x["retreated"] for x in s["heroes"]),s
        for i,(cid,h) in enumerate(zip(ids,headers)):
            p=await get(c,h)
            assert p["step"]=="aftermath" and p["sparks153"]["sparks"]==5
            assert await material_qty(ss,cid,"ancient_heartwood")==loot[i]
            p=await step(c,h,p,"preserve")
            before=p
            p=await step(c,h,p,"report_protect")
            assert p["complete"]
            assert (await act(c,h,before,"report_protect")).status_code==200
            assert await material_qty(ss,cid,"ancient_heartwood")==loot[i]+2
            raw,_=await state_and_items(ss,cid)
            assert chapter.saved(raw)["runeInquiryRight"] and not raw.get("_coopBattle157")
            if settings.enable_chronicle158:
                async with ss() as db:
                    assert await db.scalar(text("SELECT count(*) FROM public.shron_chronicle_entry158 WHERE hut_id=:hut AND source_key=:key"),{"hut":hut,"key":f"boss:{cid}:{rules.ID}"})==1
        if settings.enable_chronicle158:
            async with ss() as db:
                assert await db.scalar(text("SELECT count(*) FROM public.shron_chronicle_entry158 WHERE hut_id=:hut AND source_key=:key"),{"hut":hut,"key":f"victory:{sid}"})==1
    finally:
        for cid,socket in sockets:await ws_manager.close_session(hut,cid,socket)


@pytest.mark.asyncio
async def test_signed_defeat_then_timeout_and_no_repeat(pg,monkeypatch):
    c,ss=pg
    hut,ids,headers,sockets,sid,cmd,read=await pair(pg,monkeypatch,low=True)
    try:
        s=await read(headers[0])
        await asyncio.gather(cmd(headers[0],s["round"],"attack"),cmd(headers[1],s["round"],"defend"))
        s=await read(headers[0]);assert s["heroes"][0]["down"],s
        await cmd(headers[1],s["round"],"defend")
        s=await read(headers[0]);assert s["heroes"][0]["defeated"],s
        old_clock=coop_battle157.clock
        monkeypatch.setattr(coop_battle157,"clock",lambda:old_clock()+120)
        await read(headers[1])
        for i,cid in enumerate(ids):
            raw,_=await state_and_items(ss,cid)
            assert not raw.get("_coopBattle157")
            assert life153.public(raw)["sparks"]==(4 if i==0 else 5)
            assert not chapter.saved(raw).get("guardianVictory")
        await read(headers[0])
        raw,_=await state_and_items(ss,ids[0])
        assert life153.public(raw)["sparks"]==4
    finally:
        for cid,socket in sockets:await ws_manager.close_session(hut,cid,socket)


def test_179d_current_render_kit_is_read_only_and_respects_breakage():
    """The display must not reuse the intact entry props after actual wear."""
    from copy import deepcopy
    from .test_leshy179_solo import kit

    loadout = kit()
    actor = dict(bare(0), gearKit=loadout, weaponWear=0, armorWear=0)
    before = deepcopy(actor)
    initial = coop_battle157.leshy_render_kit179d(actor)
    assert initial["weapon"] and initial["weapon"]["condition"] > 0
    initial_coat = next(piece for piece in initial["armor"] if piece["slot"] == "BODY")
    assert initial_coat["code"] == "hide_coat" and initial_coat["condition"] > 0
    assert actor == before
    actor.update(weaponWear=100, armorWear=100)
    worn = deepcopy(actor)
    current = coop_battle157.leshy_render_kit179d(actor)
    assert current["weapon"]["code"] == initial["weapon"]["code"]
    assert current["weapon"]["condition"] == 0
    broken_coat = next(piece for piece in current["armor"] if piece["slot"] == "BODY")
    assert broken_coat["code"] == "hide_coat" and broken_coat["condition"] == 0
    assert actor == worn
    from app.domains.combat import gear_062
    empty_actor = dict(bare(0), gearKit=gear_062.build_loadout([], gear160=True), weaponWear=0, armorWear=0)
    assert coop_battle157.leshy_render_kit179d(empty_actor)["armor"] == []
    assert coop_battle157.leshy_render_kit179d(bare(0)) is None


@pytest.mark.parametrize(("code","name","variant","variant_name"), [
    ("bast_lapti", "Крепкие онучи и лапти", "160_firm_lapti", "Двойные ходовые лапти"),
    ("marsh_boots", "Болотные сапоги", "160_raven_boots", "Сапоги обходчика колоколов"),
])
@pytest.mark.parametrize("slot", ["BOOTS", "FEET"])
def test_179r1_current_footwear_duo_projection_is_read_only(code, name, variant, variant_name, slot):
    from copy import deepcopy
    from app.domains.combat import gear_062
    from .test_leshy179_solo import item

    shoes = item(code, "ARMOR", slot, 50)
    snap = gear_062.build_loadout([shoes], gear160=True, preparation166=True)
    actor = dict(bare(0), gearKit=snap, weaponWear=0, armorWear=0)
    before = deepcopy(actor)
    current = coop_battle157.leshy_render_kit179d(actor)
    assert [(p["code"], p["name"], p["slot"], p["condition"]) for p in current["armor"]] == [(code, name, slot, 100)]
    assert actor == before
    actor["armorWear"] = 100
    before = deepcopy(actor)
    assert coop_battle157.leshy_render_kit179d(actor)["armor"][0]["condition"] == 0
    assert actor == before
    shoes.genetics = {**shoes.genetics, "equipment160": variant, "custom_name": variant_name}
    actor["gearKit"] = gear_062.build_loadout([shoes], gear160=True, preparation166=True)
    actor["armorWear"] = 0
    shown = coop_battle157.leshy_render_kit179d(actor)
    assert shown["armor"][0]["code"] == code and shown["armor"][0]["name"] == variant_name
    shoes.equipped_slot = None
    actor["gearKit"] = gear_062.build_loadout([shoes], gear160=True, preparation166=True)
    assert coop_battle157.leshy_render_kit179d(actor)["armor"] == []
    assert coop_battle157.leshy_render_kit179d(bare(0)) is None


def test_179r1_current_accessory_projection_does_not_modify_native_kit():
    from copy import deepcopy
    from app.domains.combat import gear_062
    from app.domains.combat.appearance_120 import VISUAL_ACCESSORIES179D
    from .test_leshy179_solo import accessory_row179d

    rows=[accessory_row179d(code,slot,name=name) for slot,(code,name) in VISUAL_ACCESSORIES179D.items()]
    actor=dict(bare(0),gearKit=gear_062.build_loadout(rows,gear160=True,preparation166=True),
               weaponWear=0,armorWear=0)
    before=deepcopy(actor),deepcopy(rows)
    native=coop_battle157.leshy_render_kit179d(actor)
    shown=coop_battle157.leshy_render_kit179d(actor,rows)
    assert native["visualAccessories"]==[]
    assert shown["visualAccessories"]==[
        {"code":code,"name":name,"slot":slot,"condition":80}
        for slot,(code,name) in VISUAL_ACCESSORIES179D.items()]
    assert {k:v for k,v in shown.items() if k!="visualAccessories"}=={
        k:v for k,v in native.items() if k!="visualAccessories"}
    assert (actor,rows)==before
    rows[0].equipped_slot=None;rows[1].durability=0
    assert [p["code"] for p in coop_battle157.leshy_render_kit179d(actor,rows)["visualAccessories"]]==["rawhide_satchel"]
    assert coop_battle157.leshy_render_kit179d(bare(0),rows) is None


def test_182_duo_new_accessories_project_only_current_canonical_items():
    from copy import deepcopy
    from app.domains.combat import gear_062
    from app.domains.combat.appearance_120 import VISUAL_ACCESSORIES181
    from .test_leshy179_solo import accessory_row179d

    actor=dict(bare(0),gearKit=gear_062.build_loadout([],gear160=True,preparation166=True),
               weaponWear=0,armorWear=0)
    rows=[accessory_row179d(code,slot,name=name,category=category)
          for code,(slot,name,category) in VISUAL_ACCESSORIES181.items()]
    before=deepcopy(actor),deepcopy(rows)
    native=coop_battle157.leshy_render_kit179d(actor)
    shown=coop_battle157.leshy_render_kit179d(actor,rows)
    assert shown=={**native,"visualAccessories":[
        {"code":code,"name":name,"slot":slot,"condition":80}
        for code,(slot,name,_) in VISUAL_ACCESSORIES181.items()]}
    assert (actor,rows)==before
    rows[0].equipped_slot=None
    rows[1].durability=0
    rows.append(accessory_row179d("forest_snare","TRAP",category="TOOL"))
    assert coop_battle157.leshy_render_kit179d(actor,rows)==native
    assert actor==before[0]
    assert coop_battle157.leshy_render_kit179d(bare(0),rows) is None


@pytest.mark.asyncio
async def test_signed_duo_current_accessories_are_scoped_without_native_stat_changes(pg,monkeypatch):
    from app.models.game import Hut
    from app.domains.combat.appearance_120 import VISUAL_ACCESSORIES179D, VISUAL_ACCESSORIES181
    c,ss=pg
    hut,ids,headers,sockets,sid,cmd,read=await pair(pg,monkeypatch)
    try:
        before=await read(headers[0])
        def row(owner,hut_id,slot,code,name,condition=80,category="ARMOR"):
            return Item(owner_char_id=owner,hut_id=hut_id,template_code=code,category=category,
                        equipped_slot=slot,quantity=1,durability=condition,max_durability=100,
                        quality_score=80,genetics={"custom_name":name})
        async with ss() as db:
            for slot,(code,name) in VISUAL_ACCESSORIES179D.items():
                db.add(row(ids[0],hut,slot,code,name))
            # Each participant must independently expose the new NECK/TRAP
            # slots. The second has a different BELT item; neither outfit is
            # copied from the other participant or from the entry checkpoint.
            for code,(slot,name,category) in VISUAL_ACCESSORIES181.items():
                db.add(row(ids[1],hut,slot,code,name,category=category))
                if slot!="BELT":
                    db.add(row(ids[0],hut,slot,code,name,category=category))
            code,name=VISUAL_ACCESSORIES179D["CLOAK"]
            db.add(row(ids[1],hut,"CLOAK",code,name,0))
            db.add(row(ids[1],hut,None,code,name))
            # A legacy wrong-hut row for the same owner cannot suppress or
            # duplicate a legitimate accessory in this two-member session.
            other_hut=await db.scalar(select(Hut.id).where(Hut.id!=hut).limit(1))
            assert other_hut is not None
            db.add(row(ids[0],other_hut,"CLOAK",code,name))
            for item,(slot,title,category) in VISUAL_ACCESSORIES181.items():
                if slot!="BELT":
                    db.add(row(ids[0],other_hut,slot,item,title,category=category))
            # A bag item and zero-quantity row do not count as occupied slots.
            db.add(row(ids[1],hut,None,"amber_ward_talisman","Янтарный оберег межи"))
            empty=row(ids[1],hut,"TRAP","forest_snare","Лесной силок",category="TOOL");empty.quantity=0
            db.add(empty)
            await db.commit()
        one,two=await asyncio.gather(*(read(h) for h in headers))
        for view in (one,two):
            assert [p["code"] for p in view["heroes"][0]["renderKit"]["visualAccessories"]]==[
                v[0] for v in VISUAL_ACCESSORIES179D.values()]+[
                code for code,(slot,_,_) in VISUAL_ACCESSORIES181.items() if slot!="BELT"]
            assert [p["code"] for p in view["heroes"][1]["renderKit"]["visualAccessories"]]==list(VISUAL_ACCESSORIES181)
            assert all(p["condition"]==80 for h in view["heroes"] for p in h["renderKit"]["visualAccessories"])
            # The actor projection is additional pixels only: native turn,
            # HP, armor kit, attack conditions and legal actions remain pinned.
            for key in ("round","enemyHp","intent","phase"):
                assert view[key]==before[key]
            for i,h in enumerate(view["heroes"]):
                old=before["heroes"][i]
                assert (h["hp"],h["stamina"])==(old["hp"],old["stamina"])
                assert {k:v for k,v in h["renderKit"].items() if k!="visualAccessories"}=={
                    k:v for k,v in old["renderKit"].items() if k!="visualAccessories"}
        async with ss() as db:
            # Current condition, not entry kit: break one amulet, and create
            # ambiguity in the other participant's newly supported TRAP slot.
            talisman=await db.scalar(select(Item).where(Item.owner_char_id==ids[0],
                Item.hut_id==hut,Item.template_code=="amber_ward_talisman"))
            talisman.durability=0
            db.add(row(ids[1],hut,"TRAP","forest_snare","Лесной силок",category="TOOL"))
            await db.commit()
        one,two=await asyncio.gather(*(read(h) for h in headers))
        for view in (one,two):
            assert [p["code"] for p in view["heroes"][0]["renderKit"]["visualAccessories"]]==[
                v[0] for v in VISUAL_ACCESSORIES179D.values()]+["forest_snare"]
            assert [p["code"] for p in view["heroes"][1]["renderKit"]["visualAccessories"]]==[
                "smith_hammer","amber_ward_talisman"]
            for key in ("round","enemyHp","intent","phase"):
                assert view[key]==before[key]
            for i,h in enumerate(view["heroes"]):
                old=before["heroes"][i]
                assert (h["hp"],h["stamina"])==(old["hp"],old["stamina"])
                assert {k:v for k,v in h["renderKit"].items() if k!="visualAccessories"}=={
                    k:v for k,v in old["renderKit"].items() if k!="visualAccessories"}
    finally:
        for cid,socket in sockets:await ws_manager.close_session(hut,cid,socket)
