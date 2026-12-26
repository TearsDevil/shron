"""Directed native HTTP long-branch playthroughs with synthetic region prerequisites.

No progression, NPC state or rewards are fabricated after admission.
Later regions are directed fixtures, not a fresh campaign playthrough.
"""
import asyncio
from copy import deepcopy
import json
from pathlib import Path
import pytest
from app.core.config import settings
from app.domains.world import adventure164 as adv
from .test_adventure164 import _enabled, make, saved, seed_trip
from .test_mire060 import ok, game_view, command, items_by_code
from .test_package5_integration import test_client, fresh_hut_per_test

ROUTES=json.loads((Path(__file__).resolve().parents[2]/'qa/world227/routes.json').read_text())
CASES=[(entry,ending,route) for entry in ROUTES for ending,route in entry['ending_paths'].items()]

@pytest.fixture
def long_stories(monkeypatch):
    monkeypatch.setattr(settings,'enable_world_stories227',True)
    # Snapshot names/requirements must not leak classified outcomes even while
    # the 227 route is new. No extra DB or administrative grants.
    monkeypatch.setattr(settings,'enable_decision_memory196',True)

async def native_follow(client,headers,state,story,route):
    for i,(sid,cid) in enumerate(route):
        assert state['edge']['adventure164']['stage']==sid
        action=f"side164:{story['id']}:{sid}:{cid}"
        row=next(c for c in state['edge']['event']['choices'] if c['id']==action)
        assert not row.get('unavailable')
        assert set(row)<={'id','label','stamina_cost','unavailable'}
        assert 'END_164' not in json.dumps(state['edge']['event'])
        if i==len(route)-1:
            rev=state['revision']
            a,b=await asyncio.gather(*(command(client,headers,rev,action) for _ in range(2)))
            assert a.status_code==b.status_code==200,(action,a.text,b.text)
            state=a.json()
            assert state['revision']==b.json()['revision']==rev+1
            lhs=(state.get('edge') or state.get('returnSummary'))['decisionResult163']
            rhs=(b.json().get('edge') or b.json().get('returnSummary'))['decisionResult163']
            assert lhs==rhs
        else:
            state=await ok(client,headers,state,action)
        assert (await game_view(client,headers))['revision']==state['revision']
    return state

@pytest.mark.asyncio
@pytest.mark.parametrize('entry,ending,route',CASES,ids=[x[1] for x in CASES])
async def test_long_ending_native(test_client,long_stories,fresh_hut_per_test,entry,ending,route):
    client,sessions=test_client
    story=adv.catalogue()[entry['story']]
    hero,headers,state=await make(client,sessions,story,sparks=2)
    if ending.endswith('_J'):
        # Synthetic equipment-loss premise after native region admission; all
        # fifteen choices and their consequences are ordinary commands. No
        # item or progress is artificially awarded.
        from sqlalchemy import select
        from app.models.game import Item
        async with sessions() as db:
            items=(await db.scalars(select(Item).where(Item.owner_char_id==hero))).all()
            for item in items:item.equipped_slot=None
            await db.commit()
        state=await game_view(client,headers)
    state=await native_follow(client,headers,state,story,route)
    raw=await saved(sessions,hero)
    ledger=raw[adv.STATE][story['id']]
    assert ledger['lastEnding']==ending and ledger['endings']==[ending]
    assert len(ledger['lastDecisions'])==len(route) and 'stage' not in ledger
    if ending.endswith('_D'):
        assert state['sparks153']['sparks']==1
        assert state['returnSummary']['lifeOutcome153']['severity']=='death'
    else:
        assert state['sparks153']['sparks']==2
        assert not state['edge'].get('adventure164')
        receipt=state['edge']['decisionResult163']
        assert receipt['endingId']==ending
        if ending.endswith('_J'):
            assert len(route)==15
            assert any(r['kind']=='bag' and r['delta']>0 for r in receipt['changes'])

@pytest.mark.asyncio
async def test_pause_resume_and_flag_drain_reward_once(test_client,long_stories,fresh_hut_per_test,monkeypatch):
    client,sessions=test_client
    entry=ROUTES[0];story=adv.catalogue()[entry['story']]
    ending=next(k for k in entry['ending_paths'] if k.endswith('_J'))
    route=entry['ending_paths'][ending]
    hero,headers,state=await make(client,sessions,story,sparks=2)
    # Start with genuine played commands, then leave while mid-scene.
    for sid,cid in route[:4]:
        state=await ok(client,headers,state,f"side164:{story['id']}:{sid}:{cid}")
    assert state['edge']['adventure164']['stage']==route[4][0]
    state=await ok(client,headers,state,'home')
    assert (await saved(sessions,hero))[adv.STATE][story['id']]['stage']==route[4][0]
    monkeypatch.setattr(settings,'enable_world_stories227',False)
    from app.domains.world.expedition import regions
    idx=next(i for i,r in enumerate(regions) if r['id']==story['region'])
    state=await ok(client,headers,state,f'depart:road:{idx}:0')
    assert state['edge']['adventureOffer164']['id']==f"side164:open:{story['id']}"
    state=await ok(client,headers,state,state['edge']['adventureOffer164']['id'])
    assert state['edge']['adventure164']['stage']==route[4][0]
    state=await native_follow(client,headers,state,story,route[4:])
    claims=deepcopy((await saved(sessions,hero))[adv.STATE][story['id']])
    assert claims['rewarded'] and len(claims['lastDecisions'])==15
    state=await ok(client,headers,state,'home')
    # Deliberately force the previous region's legitimate alternate-replay
    # fixture. No new reward on repeated terminal command.
    monkeypatch.setattr(settings,'enable_world_stories227',True)
    await seed_trip(sessions,hero,story,preserve=True)
    state=await native_follow(client,headers,await game_view(client,headers),story,route)
    receipt=state['edge']['decisionResult163']
    assert not any(c['kind']=='bag' and c['delta']>0 for c in receipt['changes'])

def test_old_graph_preserved_and_gate(monkeypatch):
    monkeypatch.setattr(settings,'enable_world_stories227',False)
    plain=adv.catalogue()
    expected=json.loads((settings.game_data_dir/'road_stories_164.json').read_text())['stories']
    assert list(plain.values())==expected
    monkeypatch.setattr(settings,'enable_world_stories227',True)
    merged=adv.catalogue()
    for original in expected:
        story=merged[original['id']]
        for sc in original['scenes']:
            actual=next(s for s in story['scenes'] if s['id']==sc['id'])
            assert actual['choices'][:len(sc['choices'])]==sc['choices']
            assert actual['title']==sc['title'] and actual['text']==sc['text']
        assert story['endings'][:len(original['endings'])]==original['endings']
    assert sum(len(s['scenes']) for s in merged.values())==194
    assert sum(len(s['endings']) for s in merged.values())==98
    assert sum(sum(len(sc['choices']) for sc in s['scenes']) for s in merged.values())==623
    monkeypatch.setattr(settings,'enable_world_stories227',False)
    story=merged[ROUTES[0]['story']]
    gate=next(c for c in story['scenes'][0]['choices'] if c['id'].startswith('L227'))
    assert adv.requirement(None,{}, {},gate)


def test_long_art_current_stage_only(monkeypatch):
    from app.domains.world import adventure_art165 as art
    monkeypatch.setattr(settings,'enable_world_stories227',True)
    for story, scenes in art.LONG227.items():
        for stage,key in scenes.items():
            row=art.scene(story,stage)
            assert row and 'END_' not in row['src']
            assert (settings.game_data_dir.parent/'frontend/public'/row['src'].lstrip('/')).is_file()
            assert art.scene(story,stage.replace('L227','UNSEEN')) is None
            assert not art.result_key(story,stage,'nonexistent',None,{})

@pytest.mark.parametrize("stat",("strength","dexterity","intellect","charisma"))
def test_stat_gate_uses_canonical_allocation(monkeypatch,stat):
    from app.domains.world import fate201 as f, fate199 as base
    from .test_attributes203 import hero
    from .test_fate203_xp import activate
    activate(monkeypatch)
    h=hero()
    p=f.profile(h);p.update(xp=base.THRESHOLDS[12])
    p['allocated']={key:0 for key in base.STATS}
    f.set_profile(h,p)
    choice={'requirements':['STAT227_'+stat]}
    assert adv.requirement(h,{}, {},choice)
    p['allocated'][stat]=3;f.set_profile(h,p)
    assert not adv.requirement(h,{}, {},choice)
    p['allocated'][stat]=2;f.set_profile(h,p)
    assert adv.requirement(h,{}, {},choice)

def test_previous_fact_gate_depends_on_actual_conclusion():
    from types import SimpleNamespace
    previous='ADV_164_02_NAMING_WELL'
    choice={'requirements':['HISTORY227_WELL_WITNESS']}
    h=SimpleNamespace(narrative={adv.STATE:{previous:{'stage':'S01','endings':[]}}})
    assert adv.requirement(h,{}, {},choice)
    h.narrative[adv.STATE][previous]['endings']=['END_164_02_L227_R']
    assert adv.requirement(h,{}, {},choice)
    h.narrative[adv.STATE][previous]['endings']=['END_164_02_L227_J']
    assert not adv.requirement(h,{}, {},choice)

@pytest.mark.asyncio
async def test_history_is_real_previous_playthrough_not_synthetic_grant(test_client,long_stories,fresh_hut_per_test):
    client,sessions=test_client
    well_entry=ROUTES[0]; well=adv.catalogue()[well_entry['story']]
    merchant=adv.catalogue()[ROUTES[1]['story']]
    well_j=next(k for k in well_entry['ending_paths'] if k.endswith('_J'))
    hero,headers,state=await make(client,sessions,well,sparks=2)
    state=await native_follow(client,headers,state,well,well_entry['ending_paths'][well_j])
    state=await ok(client,headers,state,'home')
    assert well_j in (await saved(sessions,hero))[adv.STATE][well['id']]['endings']
    await seed_trip(sessions,hero,merchant)
    state=await game_view(client,headers)
    first=next(c for c in state['edge']['event']['choices'] if 'L227_04_C00' in c['id'])
    state=await ok(client,headers,state,first['id'])
    present=next(c for c in state['edge']['event']['choices'] if c['id'].endswith('L227_04_C01_2'))
    assert not present.get('unavailable')
    state=await ok(client,headers,state,present['id'])
    ledger=(await saved(sessions,hero))[adv.STATE]
    assert 'FLAG_164_L227_04_WITNESS' in ledger[merchant['id']]['flags']
    assert ledger[well['id']]['endings']==[well_j]
    # A different hero has no history and cannot forge the same command.
    _,other_headers,other=await make(client,sessions,merchant)
    other=await ok(client,other_headers,other,first['id'])
    row=next((c for c in other['edge']['event']['choices'] if c['id']==present['id']),None)
    assert row is None or row.get('unavailable')=='Недоступно'
    denied=await command(client,other_headers,other['revision'],present['id'])
    assert denied.status_code in {400,409}
    assert (await game_view(client,other_headers))['revision']==other['revision']


@pytest.mark.asyncio
async def test_stat_option_actual_native_state_rejects_forged_action(test_client,long_stories,fresh_hut_per_test,monkeypatch):
    from app.domains.world import fate201 as f, fate199 as base
    from app.models.game import Character
    from .test_fate203_xp import activate
    activate(monkeypatch)
    client,sessions=test_client
    entry=ROUTES[0];story=adv.catalogue()[entry['story']]
    route=next(seq for k,seq in entry['ending_paths'].items() if k.endswith('_J'))
    actual_opts=[]
    for dex in (0,3):
        h,headers,state=await make(client,sessions,story)
        async with sessions() as db:
            ch=await db.get(Character,h)
            profile=f.profile(ch);profile.update(xp=base.THRESHOLDS[12])
            profile['allocated']={key:(dex if key=='dexterity' else 0) for key in base.STATS}
            f.set_profile(ch,profile);await db.commit()
        state=await game_view(client,headers)
        # Native choices up to staircase. The alternative can skip a broken
        # obstruction if the actual effective dexterity is sufficient.
        for sid,cid in route:
            if sid=='L227_02_05':break
            state=await ok(client,headers,state,f"side164:{story['id']}:{sid}:{cid}")
        assert state['edge']['adventure164']['stage']=='L227_02_05'
        action=f"side164:{story['id']}:L227_02_05:L227_02_C05_1"
        row=next((c for c in state['edge']['event']['choices'] if c['id']==action),None)
        actual_opts.append(bool(row and not row.get('unavailable')))
        if dex==0:
            denied=await command(client,headers,state['revision'],action)
            assert denied.status_code in {400,409}
        else:
            state=await ok(client,headers,state,action)
            assert state['edge']['adventure164']['stage']=='L227_02_07'
    assert actual_opts==[False,True]
