"""Five additional authored branches, same signed server transaction and ledger."""
from copy import deepcopy
from collections import Counter

import pytest
from sqlalchemy import select

from app.domains.world import adventure164 as adv, adventure_art165 as art, life153, expedition
from app.models.game import Character, Item
from .test_adventure164 import _enabled, stories, make, follow, saved, possible_paths, seed_trip
from .test_mire060 import game_view, ok, items_by_code
from .test_package5_integration import test_client

NEW = [s for s in stories() if s['id'].split('_')[2] in {'09','10','11','12','13'}]

@pytest.mark.asyncio
@pytest.mark.parametrize('story,ending', [(s,e) for s in NEW for e in s['endings']], ids=[e['id'] for s in NEW for e in s['endings']])
async def test_every_new_ending(test_client, story, ending):
    client, sessions = test_client
    hero, headers, state = await make(client, sessions, story, sparks=2)
    before = await items_by_code(sessions, hero)
    path = next(possible_paths(story, lambda _, c: c['ending_id'] == ending['id']))
    initial_hp = state['edge']['hp']
    if ending['outcome_type'] == 'fatal':
        # Catalogued warnings remain private, and follow() checks no spoilers before the command.
        assert path[-1][1].get('warning')
    state = await follow(client, headers, state, story, path, concur_last=True)
    raw = await saved(sessions, hero)
    ledger = raw[adv.STATE][story['id']]
    assert ledger['endings'] == [ending['id']] and ledger['rewarded'] and 'stage' not in ledger
    receipt = (state.get('edge') or state.get('returnSummary'))['decisionResult163']
    assert ending['description'] in receipt['text']
    assert receipt['endingId'] == ending['id']
    expected_art = art.descriptor(art.FINAL195.get((story['id'], ending['id'])))
    assert receipt.get('art165') == expected_art
    reopened = await game_view(client,headers)
    reopened_receipt = (reopened.get('edge') or reopened.get('returnSummary'))['decisionResult163']
    assert reopened_receipt.get('art165') == expected_art
    assert reopened_receipt['id'] == receipt['id']
    assert 'art165' not in ledger

    if ending['outcome_type'] == 'fatal':
        assert state['returnSummary']['lifeOutcome153']['severity'] == 'death'
        assert state['sparks153']['sparks'] == 1 and len(raw[life153.REMAINS]) == 1
        return
    assert state['edge'] and not state['edge'].get('adventure164')
    reward = ending.get('reward', {})
    expected = reward.get('materials', {})
    if 'spark' in reward:
        assert state['sparks153']['sparks'] == 3
    else:
        assert state['sparks153']['sparks'] == 2
    actual = {r['code']: r['delta'] for r in receipt['changes'] if r['kind']=='bag' and r['delta']>0}
    assert actual == expected
    for effect in ending['effects']:
        if effect['type']=='injury':
            assert state['edge']['hp'] < initial_hp
        elif effect['type']=='gear_damage':
            assert any(r['kind']=='gear' and r['delta']==-effect['amount'] for r in receipt['changes'])
        elif effect['type']=='supply_loss':
            assert any(r['kind'] in {'bag','inventory'} and r['delta']==-effect['quantity'] for r in receipt['changes'])
        elif effect['type']=='delayed':
            assert raw[adv.DEFER]['echoes'][story['id']+':'+effect['id']]['text']==effect['text']
    state = await ok(client, headers, state, 'home')
    after = await items_by_code(sessions, hero)
    for code, count in expected.items():
        assert after[code] == before[code] + count
    if reward:
        # Real departure delivers delayed hook once; replay preserves all durable claims.
        region = next(i for i, r in enumerate(expedition.regions) if r['id']==story['region'])
        state = await ok(client, headers, state, f'depart:road:{region}:0')
        assert any(e['text'] in state['edge']['notice'] for e in ending['effects'] if e['type']=='delayed')
        state = await ok(client, headers, state, 'home')
        await seed_trip(sessions, hero, story, preserve=True)
        state = await follow(client, headers, await game_view(client,headers), story, path, concur_last=True)
        assert not any(r['kind'] in {'bag','inventory'} and r['delta']>0 for r in state['edge']['decisionResult163']['changes'])
        assert state['sparks153']['sparks'] == (3 if 'spark' in reward else 2)
        await ok(client, headers, state, 'home')
        assert await items_by_code(sessions, hero) == after

@pytest.mark.asyncio
@pytest.mark.parametrize('count',[1,3,5])
async def test_thaw_spark_cap_and_fallback(test_client,count):
    client,sessions=test_client
    story=next(s for s in NEW if s['id'].endswith('THAW'))
    hero,headers,state=await make(client,sessions,story,sparks=count)
    path=next(possible_paths(story,lambda _,c:c['ending_id']=='END_164_13_J'))
    state=await follow(client,headers,state,story,path,concur_last=True)
    assert state['sparks153']['sparks']==(count+1 if count<3 else count)
    actual={r['code']:r['delta'] for r in state['edge']['decisionResult163']['changes'] if r['kind']=='bag' and r['delta']>0}
    assert actual==({'bog_amber':2,'bog_oak':1} if count>=3 else {})

@pytest.mark.asyncio
async def test_new_offer_priority_persistent_resume_and_cooldown(test_client):
    client,sessions=test_client
    story=NEW[0]
    hero,headers,state=await make(client,sessions,story,open_scene=False)
    async with sessions() as db:
        char=await db.get(Character,hero)
        raw=deepcopy(char.narrative)
        old=[s for s in stories() if s['region']==story['region'] and s['id']!=story['id']]
        raw[adv.STATE]={s['id']:{'firstSeenAt':1,'lastTurn':0,'endings':[]} for s in old}
        char.narrative=raw
        await db.commit()
    state=await game_view(client,headers)
    offer=state['edge']['adventureOffer164']; assert offer=={'id':'side164:open:'+story['id'],'name':adv.CUES[story['id']]}
    assert (await game_view(client,headers))['edge']['adventureOffer164']==offer
    state=await ok(client,headers,state,offer['id'])
    path=next(possible_paths(story,lambda _,c:c['ending_id']=='END_164_09_G'))
    state=await follow(client,headers,state,story,path[:1],concur_last=True)
    assert (await game_view(client,headers))['edge']['adventure164']['stage']==path[1][0]
    state=await ok(client,headers,state,'home')
    region=next(i for i,r in enumerate(expedition.regions) if r['id']==story['region'])
    state=await ok(client,headers,state,f'depart:road:{region}:0')
    assert state['edge']['adventureOffer164']['id']==offer['id']
    state=await ok(client,headers,state,offer['id'])
    state=await follow(client,headers,state,story,path[1:],concur_last=True)
    assert not state['edge'].get('adventureOffer164')
    # Completed story is ineligible for a repeat until 8 actual new trips.
    assert not adv.offer(type('Hero',(),{'id':'test'})(),{'road_count':8,'journeys':10,adv.STATE:{story['id']:{'firstSeenAt':1,'lastTurn':9,'endings':['END_164_09_G']},**{s['id']:{'firstSeenAt':1,'lastTurn':9,'endings':[]} for s in old}}},{adv.MARK:True,'solved':1},story['region'])
