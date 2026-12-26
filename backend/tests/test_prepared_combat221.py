"""Directed native regression: preparation and enabled tactics, no formula tuning."""
import pytest
from sqlalchemy import select
from app.models.game import Character, Item, ItemCategory
from . import test_mire063 as mire
from . import test_ridge067_integration as ridge
from . import test_hunt087 as hunt
from .test_package5_integration import test_client
from .test_ridge067_integration import isolated
from .test_hunt087 import local

from ._prepared_combat221 import equip, choose

@pytest.mark.asyncio
async def test_mire_prepared_native(isolated,monkeypatch):
    monkeypatch.setattr(mire.battle.gatekeeper_063,"randbits",lambda _:42)
    monkeypatch.setattr(mire.settings,"mire063_mode","on")
    c,ss=isolated
    cid,h=await mire.player(c,ss)
    await equip(ss,cid)
    v=await mire.until_bolotnik(c,h,await mire.get(c,h))
    for _ in range(30):
        if v["status"]!="combat": break
        v=await mire.run(c,h,v,choose(v["combat"],"mire"))
    assert v["status"]=="aftermath", v
    v=await mire.run(c,h,v,"proceed")
    for action in ("read_marks","examine_order","discover","home"):
        v=await mire.run(c,h,v,action)
    await equip(ss,cid,repair=True)
    for action in ("resume","prepare_boss","fight"):
        v=await mire.run(c,h,v,action)
    phases=set()
    for _ in range(30):
        if v["status"]!="combat":break
        phases.add(v["combat"]["enemy"]["phase"]["number"])
        v=await mire.run(c,h,v,choose(v["combat"],"mire"))
    assert v["status"]=="decision" and phases=={1,2,3},v

@pytest.mark.asyncio
async def test_ridge_prepared_native(isolated):
    c,ss=isolated
    cid,h,_=await ridge.prepare(c,ss,"restore")
    v=await ridge.get(c,h)
    for action in ("talk","read_signal_track","depart","ridge_high","avoid","take_slate","check_marks","avoid","home","craft_marker","resume","take_felt","trace_tracks","avoid","take_bronze","read_ledger","avoid","inspect_tower","home"):
        v=await ridge.go(c,h,v,action)
    await equip(ss,cid)
    for action in ("resume","prepare_boss"):
        v=await ridge.go(c,h,v,action)
    phases=set()
    for _ in range(30):
        if v["step"]!="battle":break
        phases.add(v["battle"]["enemy"]["phase"]["number"])
        v=await ridge.go(c,h,v,choose(v["battle"],"bell"))
    assert v["step"]=="decision" and phases=={1,2,3},v

@pytest.mark.asyncio
async def test_hunt_prepared_native(local):
    c,ss=local
    cid,h=await hunt.actor(c,ss)
    await equip(ss,cid)
    v=await hunt.go(c,h,await hunt.get(c,h),"start",enemyId="pilot_leech")
    v=await hunt.go(c,h,v,"ambush")
    for _ in range(25):
        if v["status"]!="active": break
        v=await hunt.go(c,h,v,choose(v["combat"],"hunt"))
    assert v["status"]=="victory",v
