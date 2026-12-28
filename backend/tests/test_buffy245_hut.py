"""Native signed ASGI commands on disposable PostgreSQL only."""
import asyncio,time
from copy import deepcopy
import pytest
from app.core.config import settings
from app.domains.world import adventure164 as adv, buffy245_stories as b, buffy245_hut as h
from app.domains.world.navigation_030 import LIVING_IZBA_NAVMESH
from app.models.game import Character, Item, ItemCategory
from .test_mire060 import make_hero, game_view, ok, command, items_by_code
from .test_package5_integration import test_client, fresh_hut_per_test

@pytest.fixture(autouse=True)
def flags(monkeypatch):
    for flag in ('enable_buffy245','enable_adventure164','enable_road_content232','five_sparks153_enabled','enable_fate201','enable_decision_memory196'):
        monkeypatch.setattr(settings,flag,True)
    monkeypatch.setattr(settings,'app_env','development')

@pytest.mark.asyncio
async def test_hut_visit_pause_resume_and_stale_tabs(test_client,fresh_hut_per_test):
    client,sessions=test_client
    no,headers=await make_hero(client,sessions,first_night=False,roads=0)
    state=await game_view(client,headers)
    assert 'buffy245Offer' not in state
    assert (await command(client,headers,state['revision'],h.OPEN)).status_code==409
    hero,headers=await make_hero(client,sessions,hp=85)
    state=await game_view(client,headers)
    assert state['buffy245Offer']['id']==h.OPEN
    initial=await items_by_code(sessions,hero)
    state=await ok(client,headers,state,h.OPEN)
    assert state['edge']['buffyHut245'] and state['edge']['adventure164']['stage']=='N0'
    act=state['edge']['event']['choices'][0]['id']
    prior=state['revision']
    a,c=await asyncio.gather(command(client,headers,prior,act),command(client,headers,prior,act))
    assert a.status_code==c.status_code==200
    assert a.json()['edge']['decisionResult163']==c.json()['edge']['decisionResult163']
    state=a.json()
    assert state['revision']==prior+1
    assert (await game_view(client,headers))['edge']['adventure164']['stage']=='N1'
    state=await ok(client,headers,state,state['edge']['event']['choices'][0]['id'])
    assert state['edge'].get('adventure164') is None
    state=await ok(client,headers,state,'home')
    assert 'buffy245Offer' not in state and not state['edge']
    # Native bed movement rests, without spending journey count or auto XP.
    state=await ok(client,headers,state,'bed_open')
    assert not state.get('buffy245Offer') or state['buffy245Offer']['id']==h.OPEN # arrival timer may still gate
    await asyncio.sleep(2)
    state=await game_view(client,headers)
    assert state['buffy245Offer']['id']==h.OPEN
    state=await ok(client,headers,state,h.OPEN)
    assert state['edge']['adventure164']['stage']=='N2'
    for _ in range(2):
        state=await ok(client,headers,state,state['edge']['event']['choices'][0]['id'])
        assert state['edge']['decisionResult163']['text']
    assert state['edge']['decisionResult163']['endingId']=='E4'
    final=state['edge']['decisionResult163']
    assert (await game_view(client,headers))['edge']['decisionResult163']==final
    state=await ok(client,headers,state,'home')
    assert not state['edge']
    async with sessions() as db:
        actor=await db.get(Character,hero)
        assert actor.narrative['road_count']==1 and actor.narrative.get('journeys',0)==0
        assert actor.narrative[adv.STATE][b.MEET]['endings']==['E4']
    assert await items_by_code(sessions,hero)==initial

@pytest.mark.asyncio
async def test_hut_pending_drains_when_disabled_and_no_forged_story(test_client,fresh_hut_per_test,monkeypatch):
    client,sessions=test_client
    hero,headers=await make_hero(client,sessions)
    state=await game_view(client,headers)
    assert (await command(client,headers,state['revision'],adv.OPEN+b.HOUSE)).status_code==409
    state=await ok(client,headers,state,h.OPEN)
    state=await ok(client,headers,state,state['edge']['event']['choices'][0]['id'])
    state=await ok(client,headers,state,'home')
    monkeypatch.setattr(settings,'enable_buffy245',False)
    state=await game_view(client,headers)
    assert state['buffy245Offer']['id']==h.OPEN
    state=await ok(client,headers,state,h.OPEN)
    assert state['edge']['adventure164']['stage']=='N1'

@pytest.mark.asyncio
async def test_hatch_cue_after_approach_and_other_story_poison_untouched(test_client,fresh_hut_per_test):
    client,sessions=test_client
    hero,headers=await make_hero(client,sessions)
    # Directed prior-meeting fixture; movement and story opening are real commands.
    async with sessions() as db:
        char=await db.get(Character,hero)
        raw=deepcopy(char.narrative)
        raw[adv.STATE]={b.MEET:{'firstSeenAt':1,'lastEnding':'E4','endings':['E4'],'lastTurn':0}}
        raw[adv.DEFER]={'poison':True}
        char.narrative=raw
        await db.commit()
    state=await game_view(client,headers)
    assert 'buffy245Offer' not in state
    goal=list(LIVING_IZBA_NAVMESH.waypoints['wp_hatch_stand'])
    res=await client.post('/v030/command',headers=headers,json={'revision':state['revision'],'action':'walk','goal':goal})
    assert res.status_code==200,res.text
    await asyncio.sleep(2)
    state=await game_view(client,headers)
    assert 'люк' in state['buffy245Offer']['name']
    state=await ok(client,headers,state,h.OPEN)
    assert state['edge']['adventure164']['storyId']==b.HOUSE
    state=await ok(client,headers,state,state['edge']['event']['choices'][0]['id'])
    async with sessions() as db:
        actor=await db.get(Character,hero)
        assert actor.narrative[adv.DEFER]['poison'] is True
        assert actor.narrative.get('poison',0)==0
    assert not state['edge']['sick']

@pytest.mark.asyncio
async def test_real_bed_penalty_only_once_and_receipt_reopened(test_client,fresh_hut_per_test):
    from app.domains.world import buffy245_rewards
    client,sessions=test_client
    hero,headers=await make_hero(client,sessions,hp=60)
    async with sessions() as db:
        char=await db.get(Character,hero)
        raw=deepcopy(char.narrative)
        raw['position']=list(LIVING_IZBA_NAVMESH.waypoints['wp_bed'])
        raw['rest']=int(time.time())
        buffy245_rewards.set_pending(raw,'insomnia')
        char.stamina=40
        char.narrative=raw
        await db.commit()
    state=await game_view(client,headers)
    assert state['selfVitals']['stamina']==40
    assert 'buffyNote245' not in state['bedRest']
    a,c=await asyncio.gather(command(client,headers,state['revision'],'bed_nap'),command(client,headers,state['revision'],'bed_nap'))
    assert a.status_code==c.status_code==200
    assert a.json()['revision']==c.json()['revision']==state['revision']+1
    assert a.json()['selfVitals']['stamina']==c.json()['selfVitals']['stamina']==55
    assert '5 сил меньше' in a.json()['bedRest']['buffyNote245']
    assert (await game_view(client,headers))['bedRest']['buffyNote245']==a.json()['bedRest']['buffyNote245']
    async with sessions() as db:
        actor=await db.get(Character,hero)
        assert not buffy245_rewards.pending(actor.narrative,'insomnia')
        assert len([r for r in actor.biography_log if '5 сил меньше' in r.get('text','')])==1
