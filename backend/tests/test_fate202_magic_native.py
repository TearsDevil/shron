"""Every existing seal paid through Mire and duo native resolvers, not synthetic combat."""
from copy import deepcopy
from types import SimpleNamespace
import uuid

import pytest
from app.core.config import settings
from app.domains.combat import fate202_mire_magic as mire, fate202_duo_magic as duo, sandbox_061 as solo, duo157, gear_062 as gear
from app.domains.world import fate201, fate200 as f
from .test_fate201_magic import setup, native_game_data, SECRET

class DB:
    async def delete(self,row): pass

def flags(mp):
    mp.setattr(settings,"enable_fate201",True);mp.setattr(settings,"fate201_secret",SECRET.decode())

@pytest.mark.asyncio
@pytest.mark.parametrize("code",[k for k,v in f.INCANTATIONS.items() if not v.get("exclusive")])
async def test_all_mire_seals_native(code,monkeypatch):
    flags(monkeypatch);c,_,items,_,w=setup(code);raw={}
    spec=f.INCANTATIONS[code]
    kit=gear.build_loadout(items,gear160=True,preparation166=True,trait169=True)
    b=solo.advance(solo.initial(),"start",kit,"bog_wraith")
    b.update(hp=c.hp,stamina=min(c.stamina,kit["stamina"]),intent="heavy" if spec["benefit"]=="ward" else "strike",opening=True)
    c.stamina=b["stamina"]
    mire.pin(b,str(w.id))
    before=f.resources(c,{},items);wear=w.durability
    assert mire.quote(c,fate201.condition_state(c),items,b),code
    n=await mire.advance(DB(),c,raw,items,b,"incantation")
    assert n["revision"]==b["revision"]+1 and n["incantationReceipt201"]["code"]==code
    assert all(f.resources(c,{},items)[k]==before[k]-v for k,v in spec["price"].items())
    assert wear-w.durability==n["incantationReceipt201"]["extraWear"]
    assert (raw[fate201.CONDITIONS]["step"])==1

@pytest.mark.asyncio
@pytest.mark.parametrize("code",[k for k,v in f.INCANTATIONS.items() if not v.get("exclusive")])
async def test_all_duo_leshy_seals_native(code,monkeypatch):
    flags(monkeypatch);c,_,items,_,w=setup(code);spec=f.INCANTATIONS[code]
    kit=gear.build_loadout(items,gear160=True,preparation166=True,trait169=True)
    companion=SimpleNamespace(id=uuid.uuid4(),hut_id=c.hut_id,hp=100,stamina=100,narrative={})
    def actor(x):return dict(id=str(x.id),name=str(x.id),hp=100,maxHp=100,stamina=100,maxStamina=100,attack=15,armor=0,damageType="blunt",attackCost=9,gearKit=kit,aidCharges=0,aidPower=0)
    b=duo157.initial("leshy_bonebreaker",[actor(c),actor(companion)],seed=0)
    b["intent"]="leshy_root_grab" if spec["benefit"]=="ward" else "rest" if spec["benefit"]=="break" else "leshy_sweep"
    b["heroes"][0]["opening"]=True
    duo.pin(b,[str(w.id),None])
    from app.api import mire_063
    async def owned(db,ident,**kw):return items if ident==c.id else []
    monkeypatch.setattr(mire_063,"owned",owned)
    assert duo.quote(c,items,b,0),code
    before=f.resources(c,{},items);wear=w.durability
    nxt=await duo.resolve(DB(),[c,companion],b,["incantation","defend"])
    receipt=nxt["magicReceipts201"][0]
    assert receipt["code"]==code and nxt["round"]==b["round"]+1
    assert all(f.resources(c,{},items)[k]==before[k]-v for k,v in spec["price"].items())
    assert wear-w.durability==receipt["extraWear"]
    assert nxt["magicReceipts201"][1] is None and fate201.condition_state(c)["step"]==1
