"""QA045: actual authenticated read/command consistency on a synthetic PG."""
import asyncio
from copy import deepcopy
import time
from types import SimpleNamespace

import pytest
from sqlalchemy import select

from app.core.config import settings
from app.domains.world import state223, survival, life153
from app.domains.world.navigation_030 import LIVING_IZBA_NAVMESH
from app.models.game import Character, CharacterStatus, Hut, Item
from .test_mire060 import command, game_view, make_hero, items_by_code
from .test_package5_integration import test_client


def pair(story):
    return story['selfVitals']['hp'], story['selfVitals']['stamina']


async def setup(client, sessions, *, hp, stamina, elapsed, interrupted=False, room='izba'):
    cid, headers = await make_hero(client, sessions, hp=hp)
    async with sessions() as db:
        hero = await db.get(Character, cid)
        house = await db.get(Hut, hero.hut_id)
        house.world_flags = {}
        hero.stamina = stamina
        hero.max_stamina = 105
        hero.has_chill = False
        hero.room_location = room
        raw = {**hero.narrative, 'room':room,'rest':int(time.time())-elapsed,
               'rest_h':0,'rest_s':0,'position':list(LIVING_IZBA_NAVMESH.waypoints['wp_bed'])}
        if interrupted:
            raw['bed_interrupted']=True
        hero.narrative=raw
        await db.commit()
    return cid, headers


@pytest.mark.asyncio
async def test_video_values_settle_on_first_snapshot_not_bed(test_client):
    client, sessions = test_client
    cid, headers = await setup(client,sessions,hp=75,stamina=53,elapsed=800,interrupted=True)
    before_items = await items_by_code(sessions,cid)
    before = await game_view(client,headers)
    assert before['bedRest']['interrupted']
    assert pair(before)==(100,105), before
    assert 'serverTime' in before
    hut = (await client.get('/hut/snapshot',headers=headers)).json()
    assert (hut['me']['hp'],hut['me']['stamina'])==(100,105)
    assert hut['serverTime']>before['serverTime']
    assert hut['me']['motion_rev']==before['revision']
    opened = await command(client,headers,before['revision'],'bed_open')
    assert opened.status_code==200,opened.text
    assert pair(opened.json())==pair(before)
    assert opened.json()['bedRest']['interrupted']
    async with sessions() as db:
        current = await db.get(Character,cid)
        assert (current.hp,current.stamina)==(100,105)
        assert int(time.time())-current.narrative['rest']<10
    assert await items_by_code(sessions,cid)==before_items


@pytest.mark.asyncio
async def test_parallel_snapshots_and_retry_do_not_pay_elapsed_twice(test_client):
    client,sessions=test_client
    cid,headers=await setup(client,sessions,hp=10,stamina=11,elapsed=60)
    before_items=await items_by_code(sessions,cid)
    responses=await asyncio.gather(*[
        client.get('/hut/snapshot' if i%2 else '/v030/snapshot',headers=headers)
        for i in range(12)])
    for response in responses:
        assert response.status_code==200,response.text
        payload=response.json()
        actual=payload.get('me') or payload['selfVitals']
        assert (actual['hp'],actual['stamina'])==(12,17)
    # A stale route revision must not replay a rest action/resource/claim.
    initial=await game_view(client,headers)
    assert initial['revision']==0
    await asyncio.gather(*[command(client,headers,0,'bed_open') for _ in range(2)])
    after=await game_view(client,headers)
    assert after['revision']==1
    assert pair(after)==(12,17)
    assert await items_by_code(sessions,cid)==before_items


@pytest.mark.asyncio
async def test_road_return_after_explicit_wake_and_no_outside_clock_credit(test_client):
    client,sessions=test_client
    cid,headers=await setup(client,sessions,hp=75,stamina=53,elapsed=0)
    initial=await game_view(client,headers)
    sleep=await command(client,headers,initial['revision'],'bed_sleep')
    assert sleep.status_code==200,sleep.text
    assert sleep.json()['bedRest']['sleepUntil']
    blocked=await command(client,headers,sleep.json()['revision'],'depart')
    assert blocked.status_code==409,blocked.text
    async with sessions() as db:
        hero=await db.get(Character,cid)
        hero.narrative={**hero.narrative,'bed_sleep_until':int(time.time())-1}
        await db.commit()
    wake=await command(client,headers,sleep.json()['revision'],'bed_collect')
    assert wake.status_code==200,wake.text
    depart=await command(client,headers,wake.json()['revision'],'depart')
    assert depart.status_code==200,depart.text
    assert depart.json()['edge']
    # Only fixture time changes while the character is actually away, not HP,
    # energy or the sleep key. The real return must establish its own boundary.
    async with sessions() as db:
        hero=await db.get(Character,cid)
        hp,energy=hero.hp,hero.stamina
        raw=deepcopy(hero.narrative)
        assert not raw.get('bed_interrupted') and not raw.get('bed_sleep_until')
        raw['rest']=int(time.time())-4000
        hero.narrative=raw
        await db.commit()
    hut=(await client.get('/hut/snapshot',headers=headers)).json()
    story=await game_view(client,headers)
    assert (hut['me']['hp'],hut['me']['stamina'])==pair(story)==(hp,energy)
    returned=await command(client,headers,story['revision'],'home')
    assert returned.status_code==200,returned.text
    assert not returned.json()['bedRest']['interrupted']
    assert not returned.json()['bedRest']['sleepUntil']
    after=await game_view(client,headers)
    assert pair(after)==pair(returned.json())
    assert pair(after)==(hp,energy)
    assert not after['edge']
    async with sessions() as db:
        current=await db.get(Character,cid)
        assert int(time.time())-current.narrative['rest']<10


@pytest.mark.asyncio
async def test_elapsed_sleep_still_requires_explicit_collect(test_client):
    client,sessions=test_client
    cid,headers=await setup(client,sessions,hp=30,stamina=10,elapsed=0)
    initial=await game_view(client,headers)
    assert (await command(client,headers,initial['revision'],'bed_sleep')).status_code==200
    async with sessions() as db:
        hero=await db.get(Character,cid)
        hero.narrative={**hero.narrative,'rest':int(time.time())-300,'bed_sleep_until':int(time.time())-1,
                        'rest_s':0,'rest_h':0}
        await db.commit()
    ready=await game_view(client,headers)
    assert ready['bedRest']['sleepSeconds']==0
    assert ready['bedRest']['sleepUntil']
    assert pair(ready)==(40,40)
    opened=await command(client,headers,ready['revision'],'bed_open')
    assert opened.status_code==200,opened.text
    assert pair(opened.json())==(40,40)
    # Arrival at the already-near bed point is effectively immediate.
    collected=(await command(client,headers,opened.json()['revision'],'bed_collect'))
    assert collected.status_code==200,collected.text
    assert pair(collected.json())==(100,105)
    assert not collected.json()['bedRest']['sleepUntil']
    assert (await command(client,headers,collected.json()['revision'],'bed_collect')).status_code==409


@pytest.mark.asyncio
@pytest.mark.parametrize('mode',['spirit','active_tale','expedition','raid','tunnel'])
async def test_nonresident_snapshot_does_not_recover(mode,test_client,monkeypatch):
    client,sessions=test_client
    monkeypatch.setattr(settings,'five_sparks153_enabled',True)
    cid,headers=await setup(client,sessions,hp=9,stamina=7,elapsed=1200)
    async with sessions() as db:
        hero=await db.get(Character,cid);raw=deepcopy(hero.narrative)
        if mode=='spirit':
            raw['sparks153']={'sparks':0,'return_at':int(time.time())+10000}
        elif mode=='active_tale':
            raw['fate201Presence']={'active':True}
        else:
            hero.status={'expedition':CharacterStatus.EXPEDITION,'raid':CharacterStatus.RAID,
                         'tunnel':CharacterStatus.TUNNEL_NIGHT}[mode]
        hero.narrative=raw
        await db.commit()
    hut=(await client.get('/hut/snapshot',headers=headers)).json()
    story=await game_view(client,headers)
    assert pair(story)==(9,7)
    assert (hut['me']['hp'],hut['me']['stamina'])==(9,7)
    async with sessions() as db:
        hero=await db.get(Character,cid)
        assert hero.narrative==raw


def test_snapshot_order_stamp_survives_wall_clock_rollback(monkeypatch):
    stamp=state223.server_time()
    monkeypatch.setattr(state223.time,'time_ns',lambda:1)
    assert state223.server_time()==stamp+1
    assert state223.server_time()==stamp+2


@pytest.mark.asyncio
@pytest.mark.parametrize("chapter",["mire","ridge","grave"])
async def test_direct_chapter_departure_settles_same_warm_clock_without_bed(chapter,test_client,monkeypatch):
    client,sessions=test_client
    monkeypatch.setattr(settings,"app_env","development")
    monkeypatch.setattr(settings,"mire063_mode","on")
    monkeypatch.setattr(settings,"enable_ridge067",True)
    monkeypatch.setattr(settings,"enable_floor172",True)
    monkeypatch.setattr(settings,"enable_grave173",True)
    monkeypatch.setattr(settings,"enable_coop156",False)
    monkeypatch.setattr(settings,"enable_coop157",False)
    if chapter == "mire":
        from .test_mire063 import player, get, post
        cid,headers=await player(client,sessions,hp=40)
        before=await get(client,headers)
        departure="investigate"
    elif chapter == "ridge":
        from .test_ridge067_integration import prepare,get,post,go
        cid,headers,_=await prepare(client,sessions,"restore")
        before=await get(client,headers)
        before=await go(client,headers,before,"talk")
        before=await go(client,headers,before,"read_signal_track")
        departure="depart"
    else:
        from .test_grave173 import fixture,observe as get,act as post,step
        _,cid,headers=await fixture(client,sessions)
        before=await get(client,headers)
        before=await step(client,headers,before,"copy_signature")
        departure="depart"
    # Fixture represents 5 minutes genuinely spent in a warm home since the
    # last recovery; no intervening hut or bed endpoint. Existing real chapter
    # action is the one that settles it (120% of 300 = 360 elapsed seconds).
    async with sessions() as db:
        hero=await db.get(Character,cid)
        house=await db.get(Hut,hero.hut_id)
        from app.domains.hut import hearth
        now=int(time.time())
        hero.hp=40;hero.stamina=15
        hero.narrative={**hero.narrative,"rest":now-300,"rest_s":0,"rest_h":0,"warm_fraction":0}
        house.world_flags={"stove044":{"until":now+hearth.BURN-300}}
        await db.commit()
    result=await post(client,headers,before,departure)
    assert result.status_code==200,result.text
    async with sessions() as db:
        char=await db.get(Character,cid)
        assert (char.hp,char.stamina)==(52,51)
        assert char.status==CharacterStatus.EXPEDITION

# Native auth keeps neighbors within this test but never reuses a prior test's hut.
from tests.test_package5_integration import fresh_hut_per_test
pytestmark = pytest.mark.usefixtures("fresh_hut_per_test")
