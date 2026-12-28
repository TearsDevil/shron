"""Both cross encounters use the native 164 scheduler and one character ledger."""
from copy import deepcopy
from collections import deque
import asyncio
import json
from pathlib import Path
import os
import pytest
from app.core.config import settings
from app.domains.world import adventure164 as adv, buffy245_stories as b, buffy246_stories as cross, marineris234w as mar, content232, expedition, survival, xp203, fate201
from app.models.game import Character, Item, ItemCategory
from .test_content232 import (test_client,fresh_hut_per_test, make_hero,game_view,ok,command,items_by_code,skills_for,PROFILES)

@pytest.fixture(autouse=True)
def flags(monkeypatch):
    for key in ('enable_buffy245','enable_buffy_marineris246','enable_marineris234w','enable_adventure164','enable_road_content232','five_sparks153_enabled','enable_fate201','enable_decision_memory196'):
        monkeypatch.setattr(settings,key,True)
    monkeypatch.setattr(settings,'app_env','development')


def prior():
    return {adv.STATE:{b.MEET:{'firstSeenAt':1,'endings':['E4'],'lastEnding':'E4'},mar.key('meet'):{'firstSeenAt':1,'endings':['E_paw_2'],'lastEnding':'E_paw_2'}},mar.STATE:{'trust':3,'flags':['known'],'gifts':['brooch']}}


def test_source_reachability_and_three_day_gate():
    old=adv._catalogue(True,True,True,True,True,False)
    new=adv._catalogue(True,True,True,True,True,True)
    assert {k:new[k] for k in old}==old
    assert set(new)-set(old)==set(cross.IDS)
    data=cross.source();assert len(data)==13 and sum(len(n['choices']) for n in data)==24
    seen=set();finals=set();queue=deque([(0,{'рыба':1})]);state_count=set()
    while queue:
        i,s=queue.popleft()
        identity=(i,tuple(sorted(s.items())))
        if identity in state_count:continue
        state_count.add(identity)
        n=data[i];choices=n['choices']
        if not choices:finals.add(i);continue
        available=[(j,c) for j,c in enumerate(choices) if b.requirement(None,{'stockBuffy245':s.get('рыба',0)},{b.LOCAL:s},{'buffy245':c})]
        assert available
        for j,c in available:
            seen.add((i,j));out=dict(s)
            for k,v in c['delta'].items():out[k]=out.get(k,0)+v
            queue.append((c['to'],out))
    assert len(seen)==24 and finals=={10,11,12}
    raw=prior()
    assert not cross.eligible({},new[cross.MEET],day=100)
    assert cross.eligible(raw,new[cross.MEET],day=100)
    assert not cross.eligible(raw,new[cross.SEA],day=100)
    raw[adv.STATE][cross.MEET]={'firstSeenAt':10,'lastEnding':'E4',cross.DAY:100}
    assert not cross.eligible(raw,new[cross.SEA],day=102)
    assert cross.eligible(raw,new[cross.SEA],day=103)
    raw[mar.STATE]['flags']=['hurt'];assert not cross.eligible(raw,new[cross.SEA],day=103)
    raw[adv.STATE][cross.SEA]={'firstSeenAt':12,'stage':'N5'}
    assert cross.eligible(raw,new[cross.SEA],day=103)


# Explicit author paths include both first-meeting outcomes, free and fish
# options, conditional inserts, bronze ownership clue, and all three finales.
PATHS=[
    ('E10',[(0,1),(1,2),(2,1),(3,1)],[(4,1),(5,1),(6,1),(8,1),(9,1)]),
    ('E11',[(0,2),(1,3),(2,2),(3,1)],[(4,2),(5,2),(7,1),(8,2),(9,2)]),
    ('E12',[(0,1),(1,1),(2,1),(3,2)],[(4,1),(5,3),(6,1),(8,3),(9,3)]),
]

@pytest.mark.asyncio
async def test_real_native_cross_encounters_all_finales(test_client,fresh_hut_per_test,monkeypatch):
    client,sessions=test_client
    current_day=[100]
    monkeypatch.setattr(xp203,'game_day',lambda *_:current_day[0])
    # Deterministic unrelated ordinary path for reproducibility. No changes to
    # 164 authored admission, hidden requirements, flags, outcomes or XP.
    monkeypatch.setattr(expedition.random,'random',lambda:0.95)
    monkeypatch.setattr(expedition.random,'choice',lambda seq:seq[0])
    monkeypatch.setattr(expedition.random,'choices',lambda seq,weights,**_: [seq[max(range(len(seq)),key=lambda i:weights[i])]])
    evidence=[]
    for end,first_path,second_path in PATHS:
        current_day[0]=100
        hero,h=await make_hero(client,sessions,roads=8,hp=100)
        async with sessions() as db:
            char=await db.get(Character,hero);char.skills=skills_for(PROFILES[0])
            raw=deepcopy(char.narrative);raw.update(prior());raw['journeys']=4
            raw['road_flags']=list(dict.fromkeys([*expedition.regions[0]['any'],*expedition.regions[1]['any']]))
            db.add(Item(owner_char_id=hero,hut_id=char.hut_id,category=ItemCategory.RESOURCE,template_code='fresh_fish',quantity=1))
            db.add(Item(owner_char_id=hero,hut_id=char.hut_id,category=ItemCategory.RESOURCE,template_code='story_marineris_brooch',quantity=1))
            char.narrative=raw;await db.commit()
        async def open_trip(state,sid,region):
            for attempt in range(12):
                state=await ok(client,h,state,f'depart:road:{region}:0')
                assert (await command(client,h,state['revision'],adv.OPEN+sid)).status_code==409
                state=await ok(client,h,state,f'path:{region}')
                stock=state['edge']['stock']
                c=next(x for x in state['edge']['event']['choices'] if all(stock.get(k,0)>=v for k,v in x.get('supplies',{}).items()))
                state=await ok(client,h,state,c['id'])
                if (state['edge'].get('adventureOffer164') or {}).get('id')==adv.OPEN+sid:
                    assert state['edge']['adventureOffer164']==(await game_view(client,h))['edge']['adventureOffer164']
                    return await ok(client,h,state,adv.OPEN+sid),attempt+1
                state=await ok(client,h,state,'home')
            pytest.fail(('no natural offer',sid))
        receipts=[]
        async def play(state,sid,route,region):
            for k,(i,j) in enumerate(route):
                meta=state['edge']['adventure164']
                assert meta['stage']==f'N{i}'
                if sid==cross.SEA and i==4:assert 'portrait245' not in meta
                if sid==cross.SEA and 5<=i<=9:assert meta['portrait245']=={'src':'/assets/buffy246/npc-luka.webp','name':'Лука'}
                if sid==cross.MEET and i==2 and end!='E12':assert 'Зорька уже вылизывала детёныша.' in state['edge']['event']['description']
                if sid==cross.SEA and i==9 and end in {'E10','E12'}:assert 'Узнаёшь голос из тумана.' in state['edge']['event']['description']
                action=adv.PREFIX+sid+f':N{i}:N{i}_{j}'
                assert action in {a['id'] for a in state['edge']['event']['choices']}
                before=state
                if k==len(route)-1:
                    a,retry=await asyncio.gather(command(client,h,state['revision'],action),command(client,h,state['revision'],action))
                    assert a.status_code==retry.status_code==200,(a.text,retry.text)
                    state=a.json();assert retry.json()['edge']['decisionResult163']==state['edge']['decisionResult163']
                else:state=await ok(client,h,state,action)
                r=state['edge']['decisionResult163'];receipts.append(r)
                assert cross.source()[i]['choices'][j-1]['result'] in r['text']
                assert all(d['after']-d['before']==d['delta'] for d in r['changes'])
                if k!=len(route)-1:
                    assert not any(d['kind']=='xp' for d in r['changes'])
                assert (await game_view(client,h))['edge']['decisionResult163']==r
                if k==0:
                    # Native pause/resume on the first choice of each story.
                    stage=state['edge']['adventure164']['stage']
                    state=await ok(client,h,state,'home')
                    if sid==cross.SEA and end=='E10':monkeypatch.setattr(settings,'enable_buffy_marineris246',False)
                    state,_=await open_trip(state,sid,region)
                    assert state['edge']['adventure164']['stage']==stage
                    if sid==cross.SEA and end=='E10':monkeypatch.setattr(settings,'enable_buffy_marineris246',True)
            assert (await command(client,h,state['revision'],action)).status_code==409
            return state
        state,visits1=await open_trip(await game_view(client,h),cross.MEET,0)
        state=await play(state,cross.MEET,first_path,0)
        assert state['edge']['decisionResult163']['endingId']=='E4'
        assert state['edge']['decisionResult163']['art165']['src']==cross.art(1)
        assert sum(d['delta'] for d in state['edge']['decisionResult163']['changes'] if d['kind']=='xp')==6
        state=await ok(client,h,state,'home')
        async with sessions() as db:
            char=await db.get(Character,hero);assert char.narrative[adv.STATE][cross.MEET][cross.DAY]==100
            assert not cross.eligible(char.narrative,adv.catalogue(char.narrative)[cross.SEA],day=102)
        current_day[0]=102
        state=await ok(client,h,state,'depart:road:1:0')
        state=await ok(client,h,state,'path:1')
        stock=state['edge']['stock'];c=next(x for x in state['edge']['event']['choices'] if all(stock.get(k,0)>=v for k,v in x.get('supplies',{}).items()))
        state=await ok(client,h,state,c['id'])
        assert (state['edge'].get('adventureOffer164') or {}).get('id')!=adv.OPEN+cross.SEA
        assert (await command(client,h,state['revision'],adv.OPEN+cross.SEA)).status_code==409
        state=await ok(client,h,state,'home')
        current_day[0]=103
        state,visits2=await open_trip(state,cross.SEA,1)
        state=await play(state,cross.SEA,second_path,1)
        assert state['edge']['decisionResult163']['endingId']==end
        assert state['edge']['decisionResult163']['art165']['src']==cross.art(cross.source()[int(end[1:])]['pic'])
        state=await ok(client,h,state,'home')
        async with sessions() as db:
            char=await db.get(Character,hero);row=char.narrative[adv.STATE][cross.SEA]
            assert row['endings']==[end] and row['rewarded'] and row[cross.DAY]==103
            from app.domains.world import buffy245_rewards
            reward_state=buffy245_rewards.read(char.narrative)
            assert reward_state['claims'].count('root:marineris246')==1
            assert reward_state['claims'].count('marineris246:'+end)==1
            assert buffy245_rewards.pending(char.narrative,{'E10':'safe_net','E11':'swallow','E12':'dunya_lodging'}[end])
            assert fate201.profile(char)['xp']>=sum(d['delta'] for r in receipts for d in r['changes'] if d['kind']=='xp' and d['name']=='Опыт героя')
        inventory=await items_by_code(sessions,hero)
        assert inventory['story_marineris_brooch']==1
        assert inventory.get('fresh_fish',0)==int(end!='E12')
        assert inventory.get('story_buffy_safe_net',0)==int(end=='E10')
        assert inventory.get('story_buffy_swallow',0)==int(end=='E11')
        evidence.append({'ending':end,'visits':[visits1,visits2],'receipts':receipts,'inventory':dict(inventory)})
        print('246 native cross',end,visits1,visits2,len(receipts),flush=True)
    if path:=os.getenv('SHRON_246_STORY_REPORT'):Path(path).write_text(json.dumps(evidence,ensure_ascii=False,indent=2),encoding='utf-8')
