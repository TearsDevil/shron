"""Private teaching acknowledgement, server-observed context and feature flag."""
import asyncio
from copy import deepcopy
import pytest
from app.core.config import settings
from app.models.game import Character
from app.domains.world import wisdom266
from .test_package5_integration import test_client, fresh_hut_per_test
from .test_mire060 import make_hero, command, game_view
pytestmark=pytest.mark.usefixtures("fresh_hut_per_test")

@pytest.mark.asyncio
async def test_context_skip_read_owner_isolation(test_client,monkeypatch):
    c,dbs=test_client
    monkeypatch.setattr(settings,"app_env","development")
    monkeypatch.setattr(settings,"enable_wisdom266",True)
    monkeypatch.setattr(settings,"enable_cudgel266",True)
    monkeypatch.setattr(settings,"enable_relic252",True)
    monkeypatch.setattr(settings,"five_sparks153_enabled",False)
    cid,h=await make_hero(c,dbs,hp=50)
    cid2,h2=await make_hero(c,dbs,hp=50)
    assert (await c.get("/v030/wisdom266")).status_code in (401,403)
    initial=(await c.get("/v030/wisdom266",headers=h)).json()
    assert initial["enabled"] and initial["pending"] is None and len(initial["rules"])==17
    assert initial["versionStatus"]=="new"
    update={"id":"update266","disposition":"skipped"}
    responses=await asyncio.gather(*(c.post("/v030/wisdom266",json=update,headers=h) for _ in range(2)))
    assert all(r.status_code==200 and r.json()["versionStatus"]=="skipped" for r in responses)
    async with dbs() as db:
        from app.domains.world.navigation_030 import LIVING_IZBA_NAVMESH
        ch=await db.get(Character,cid);ch.narrative={**ch.narrative,"position":list(LIVING_IZBA_NAVMESH.waypoints["wp_bed"])};await db.commit()
    v=await game_view(c,h)
    assert v["wisdom266Trigger"] is None
    a=await command(c,h,v["revision"],"bed_sleep")
    assert a.status_code==200,a.text
    assert a.json()["wisdom266Trigger"]=="sleep"
    async with dbs() as db:
        ch=await db.get(Character,cid);before=deepcopy(ch.narrative);assert "sleep" in before[wisdom266.KEY]["seen"]
    w=(await c.get("/v030/wisdom266",headers=h)).json()
    assert w["pending"]["id"]=="sleep"
    skip={"id":"sleep","disposition":"skipped"}
    r=(await c.post("/v030/wisdom266",headers=h,json=skip))
    assert r.status_code==200 and r.json()["pending"] is None
    assert r.json()["history"][0]["status"]=="skipped"
    v=await game_view(c,h);assert v["wisdom266Trigger"] is None
    async with dbs() as db:
        ch=await db.get(Character,cid);now=deepcopy(ch.narrative)
        assert before["revision"]==now["revision"] and before["bed_sleep_until"]==now["bed_sleep_until"]
    read={"id":"sleep","disposition":"read"}
    r=(await c.post("/v030/wisdom266",headers=h,json=read)).json()
    assert r["history"][0]["status"]=="read"
    r=(await c.post("/v030/wisdom266",headers=h,json=skip)).json()
    assert r["history"][0]["status"]=="read"
    assert (await c.post("/v030/wisdom266",headers=h,json={"id":"secret","disposition":"read"})).status_code==404
    other=(await c.get("/v030/wisdom266",headers=h2)).json()
    assert other["versionStatus"]=="new" and not other["history"]

@pytest.mark.asyncio
async def test_gate_off_no_ack_no_writes(test_client,monkeypatch):
    c,dbs=test_client
    monkeypatch.setattr(settings,"app_env","development")
    monkeypatch.setattr(settings,"enable_wisdom266",False)
    cid,h=await make_hero(c,dbs)
    assert (await c.get("/v030/wisdom266",headers=h)).json()=={"enabled":False}
    assert (await c.post("/v030/wisdom266",headers=h,json={"id":"sleep","disposition":"skipped"})).status_code==409
    async with dbs() as db:
        ch=await db.get(Character,cid);assert wisdom266.KEY not in ch.narrative
