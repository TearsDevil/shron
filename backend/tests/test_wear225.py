"""225C: QA022 only; reuses prior exact-unit proof, no origin or stove changes."""
from copy import deepcopy
from types import SimpleNamespace
import uuid
import pytest
from fastapi import HTTPException
from app.core.config import settings
from app.domains.combat import sandbox_061 as combat, gear_062 as gear, wear222, gatekeeper_063, ridge_067 as ridge
from app.domains.hut import hearth
from app.domains.crafting import mastery, economy167
from app.domains.world import origin222, survival
from app.models.game import CharacterStatus, ItemCategory, ItemRarity
from app.api import mire_063
from .test_prologue217 import auth, getstate, execute, BOT
from .test_mire063 import isolated, player, get, run, until_bolotnik
from .test_package5_integration import test_client

def weapon(cap,remaining=None):
    return SimpleNamespace(id=uuid.uuid4(),template_code="knotted_cudgel",category=ItemCategory.WEAPON,quantity=1,
     durability=cap if remaining is None else remaining,max_durability=cap,quality_score=45,
     equipped_slot="MAIN_HAND",genetics={},rarity=ItemRarity.COMMON)

def state(row,pinned,foe="bog_wraith"):
    kit=gear.build_loadout([row],gear160=True,preparation166=True)
    s=combat.advance(combat.initial(),"start",kit,foe)
    if pinned:wear222.pin(s,row)
    return s

def turn(row,s,action,rust=False):
    # State reset only of vitals/enemy intent for matched wear stress, not
    # a simulation of natural multi-fight survival. Actual attack resolver,
    # percentage transition and inventory adapter are used.
    s=deepcopy(s)
    s.update(hp=90,stamina=60,enemyHp=85,intent="strike",status="active",round=1,curse202=["rust_breath"] if rust else [])
    rec={"gearRows":{"weapon":str(row.id)}}
    wear222.reconcile(s,row,True)
    nxt=combat.advance(s,action)
    mire_063.apply_wear(rec,nxt,[row])
    return nxt

@pytest.mark.parametrize("cap",[21,35,60])
@pytest.mark.parametrize("action,base",[("attack",1),("heavy",2)])
@pytest.mark.parametrize("rust",[False,True])
@pytest.mark.parametrize("restart",[False,True])
def test_mire_units_no_rounding_inversion(cap,action,base,rust,restart):
    row=weapon(cap)
    s=state(row,True)
    assert s[wear222.KEY]==cap
    for i in range(1,(cap+base+int(rust)-1)//(base+int(rust))+1):
        if restart:s=state(row,True)
        s=turn(row,s,action,rust)
        assert row.durability==max(0,cap-i*(base+int(rust)))
        assert s[wear222.KEY]==row.durability
        assert s["condition"]["weapon"]==gear.condition(row)
        assert s["turnEvents"] and any(e.get("units222",0)>0 for e in s["turnEvents"])

def test_weapon_switch_repair_and_old_boss_guard():
    row=weapon(21,10)
    s=state(row,True)
    row.durability=21
    wear222.reconcile(s,row,True)
    assert s[wear222.KEY]==10
    wear222.reconcile(s,row,False)
    assert s[wear222.KEY]==0
    assert state(row,True,gatekeeper_063.ID).get(wear222.KEY) is None
    old=state(row,False)
    before=row.durability
    result=turn(row,old,"attack")
    assert wear222.KEY not in result
    assert row.durability<before
    assert wear222.KEY not in state(row,True,"pressure")
    # No wear on guard from exact model.
    before=row.durability
    s=state(row,True)
    result=turn(row,s,"guard")
    assert result[wear222.KEY]==row.durability==before

@pytest.mark.parametrize("cap",[21,35])
async def test_mire_native_hit_replay(isolated,monkeypatch,cap):
    client,sessions=isolated
    monkeypatch.setattr(settings,"enable_wear222",True)
    monkeypatch.setattr(settings,"enable_gear160",True)
    hero_id,headers=await player(client,sessions)
    from sqlalchemy import select
    from app.models.game import Item,Character
    async with sessions() as db:
        row=await db.scalar(select(Item).where(Item.owner_char_id==hero_id,Item.template_code=="knotted_cudgel"))
        row.max_durability=row.durability=cap
        await db.commit()
    v=await until_bolotnik(client,headers,await get(client,headers))
    previous=v
    v=await run(client,headers,v,"attack")
    async with sessions() as db:
        row=await db.scalar(select(Item).where(Item.owner_char_id==hero_id,Item.template_code=="knotted_cudgel"))
        assert row.durability==cap-1
    replay=await client.post("/v063/mire/command",headers=headers,json={"revision":previous["revision"],"action":"attack"})
    assert replay.status_code==200
    assert replay.json()["revision"]==v["revision"]
    async with sessions() as db:
        row=await db.scalar(select(Item).where(Item.owner_char_id==hero_id,Item.template_code=="knotted_cudgel"))
        assert row.durability==cap-1

@pytest.mark.parametrize("restart",[False,True])
@pytest.mark.parametrize("rust",[False,True])
def test_fractional_discount_preserves_value_across_fights(restart,rust):
    row=weapon(60)
    row.genetics={"stats":{"wear_reduction_pct":20}}
    s=state(row,True)
    for i in range(10):
        if restart:s=state(row,True)
        s=turn(row,s,"attack",rust)
    assert row.durability==60-(8+10*int(rust))
    assert row.genetics[wear222.CREDIT]==0
    # Other genetic fields retained; only physical row gets a credit.
    assert row.genetics["stats"]["wear_reduction_pct"]==20

@pytest.mark.parametrize("code",[k for k,v in __import__("app.domains.world.fate200",fromlist=["INCANTATIONS"]).INCANTATIONS.items() if not v.get("exclusive")])
async def test_exact_units_remain_consistent_with_paid_mire_magic(code,monkeypatch):
    from app.core.game_data import game_data_manager
    monkeypatch.setattr(game_data_manager,"_snapshot",game_data_manager._load_snapshot_from_disk()[0])
    from .test_fate202_magic_native import DB,flags
    from .test_fate201_magic import setup
    from app.domains.world import fate200 as f,fate201
    from app.domains.combat import fate202_mire_magic as magic
    flags(monkeypatch)
    c,_,items,_,w=setup(code);raw={}
    spec=f.INCANTATIONS[code]
    kit=gear.build_loadout(items,gear160=True,preparation166=True,trait169=True)
    b=combat.advance(combat.initial(),"start",kit,"bog_wraith")
    b.update(hp=c.hp,stamina=min(c.stamina,kit["stamina"]),intent="heavy" if spec["benefit"]=="ward" else "strike",opening=True)
    c.stamina=b["stamina"]
    magic.pin(b,str(w.id));wear222.pin(b,w)
    before=f.resources(c,{},items);old=w.durability
    assert magic.quote(c,fate201.condition_state(c),items,b)
    result=await magic.advance(DB(),c,raw,items,b,"incantation")
    receipt=result["incantationReceipt201"]
    assert old-w.durability==receipt["extraWear"]
    mire_063.apply_wear({"gearRows":{"weapon":str(w.id)}},result,items)
    assert result[wear222.KEY]==w.durability
    extra=sum(e.get("units222",0) for e in result["turnEvents"])
    assert old-w.durability==receipt["extraWear"]+extra
    assert all(f.resources(c,{},items)[k]==before[k]-v for k,v in spec["price"].items())


@pytest.mark.parametrize('pinned',[False,True])
@pytest.mark.parametrize('durability',[0,1])
def test_retreat_available_at_empty_stamina_with_broken_weapon(pinned,durability):
    row=weapon(21,durability);s=state(row,pinned)
    s['stamina']=0;s['hp']=1
    assert combat.reason(s,'retreat') is None
    result=combat.advance(s,'retreat')
    mire_063.apply_wear({'gearRows':{'weapon':str(row.id)}},result,[row])
    assert result['status']=='retreated' and result['hp']==1 and row.durability==durability

# Scope real synthetic auth allocation per case to avoid shared-hut state leakage.
from tests.test_package5_integration import fresh_hut_per_test
pytestmark = pytest.mark.usefixtures("fresh_hut_per_test")
