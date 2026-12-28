"""Author graph gates AND real signed native commands in disposable PostgreSQL.
Only directed predecessor facts are seeded; every target choice is native.
No RNG manipulation, resets, or live character data.
"""
from copy import deepcopy
from collections import deque
from pathlib import Path
from types import SimpleNamespace
import asyncio
import json
import os
import pytest
from app.core.config import settings
from app.domains.world import adventure164 as adv, buffy245_stories as b, content232, felix212, survival, expedition, fate201, decision_receipt163
from app.models.game import Character, Item, ItemCategory
from .test_content232 import (test_client,fresh_hut_per_test, make_hero,game_view,ok,command,items_by_code,skills_for,PROFILES)

@pytest.fixture(autouse=True)
def flags(monkeypatch):
    for key in ('enable_buffy245','enable_adventure164','enable_road_content232','five_sparks153_enabled','enable_fate201','enable_decision_memory196'):
        monkeypatch.setattr(settings,key,True)
    monkeypatch.setattr(settings,'app_env','development')


def routes(story,initial):
    """Exhaustive future predicate equivalence (not probability sampling)."""
    nodes={n['id']:n for n in story['scenes']}
    future={}
    for stage,node in reversed(list(nodes.items())):
        needed=set()
        for c in node['choices']:
            needed.update(c['buffy245']['need'])
            if c['buffy245']['delta'].get('рыба',0)<0:needed.add('рыба')
            if c['next_scene']:needed.update(future[c['next_scene']])
        future[stage]=needed
    q=deque((story['start_scene'],dict(s),[],source) for s,source in initial)
    seen=set(); ends={}; transitions=set(); finishstates=[]
    while q:
        stage,s,path,source=q.popleft()
        key=(stage,tuple(sorted((k,s.get(k,0)) for k in future[stage])))
        if key in seen:continue
        seen.add(key)
        candidates=[c for c in nodes[stage]['choices'] if b.requirement(None,{'stockBuffy245':s.get('рыба',0),'stockBuffyItems245':{'story_buffy_service':s.get('служу',0),'story_buffy_seal':s.get('суд',0)}},{b.LOCAL:s},c)]
        assert candidates,(story['id'],stage,s)
        for c in candidates:
            transitions.add(c['id'])
            out={**s}
            for k,v in c['buffy245']['delta'].items():out[k]=out.get(k,0)+v
            p=[*path,(stage,c)]
            if end:=c['ending_id']:
                ends.setdefault(end,(p,source));finishstates.append((out,end,p))
            else:q.append((c['next_scene'],out,p,source))
    return ends,transitions,finishstates


def route_cover():
    stories=b.extend({}); output={}
    meet=routes(stories[b.MEET],[({'рыба':3}, {})]);output[b.MEET]=meet
    # Enumerate *all* four-step meeting states (future-pruned routes for the
    # meeting itself ignore clues used only by the separately admitted HOUSE).
    mn={n['id']:n for n in stories[b.MEET]['scenes']}
    def meets(stage,s):
        for c in mn[stage]['choices']:
            if b.requirement(None,{'stockBuffy245':s.get('рыба',0),'stockBuffyItems245':{'story_buffy_service':s.get('служу',0),'story_buffy_seal':s.get('суд',0)}},{b.LOCAL:s},c):
                out=dict(s)
                for k,v in c['buffy245']['delta'].items():out[k]=out.get(k,0)+v
                if c['ending_id']:yield out
                else:yield from meets(c['next_scene'],out)
    # House inherits only committed clue counters and the actual fish ledger.
    meet_states=[(s,{'meet':{k:v for k,v in s.items() if k not in {'рыба','здоровье','силы','опыт'}}}) for s in meets('N0',{'рыба':3})]
    output[b.HOUSE]=routes(stories[b.HOUSE],meet_states)
    output[b.COURT]=routes(stories[b.COURT],[({'рыба':3,'свои':v},{'trust':v}) for v in (0,1)])
    trade_states=[]
    for f,ending,_ in output[b.COURT][2]:
        values={k:v for k,v in f.items() if k in {'служу','суд','рядом','ночлег'}}
        trade_states.append(({'рыба':3,'свои':1,**values},{'court':values,'courtEnd':ending}))
    output[b.TRADE]=routes(stories[b.TRADE],trade_states)
    output[b.NINTH]=routes(stories[b.NINTH],[({'рыба':3,'свои':v},{'trust':v}) for v in (0,1)])
    return output


def test_exact_authored_graph_and_hidden_gates():
    old=adv._catalogue(True,True,True,True,False)
    new=adv._catalogue(True,True,True,True,True)
    assert {k:new[k] for k in old}==old
    assert set(new)-set(old)==set(b.IDS)
    source_counts=[(len(b.source(part)),sum(len(n['choices']) for n in b.source(part))) for part in ('buffy','b2r','b3')]
    assert source_counts==[(22,54),(36,75),(25,48)]
    count=0;ends_count=0
    for sid,(ends,choices,_) in route_cover().items():
        story=new[sid]
        expected_ends={end['id'] for end in story['endings'] if end['id']!=b.ABSENT}
        expect_choices={c['id'] for n in story['scenes'] for c in n['choices']}
        assert set(ends)==expected_ends,(sid,expected_ends-set(ends))
        assert choices==expect_choices,(sid,expect_choices-choices)
        count+=len(choices);ends_count+=len(ends)
    assert count==173 # four authored court-to-trade bridge actions occur as admission cues
    assert ends_count==20 # 19 authored story endings + meeting completion
    for end in range(19,23):
        raw={b.LEDGER:{b.COURT:{'lastEnding':f'E{end}'}}}
        assert b.trade_cue(raw)==b.source('b2r')[end]['choices'][0]
    c=new[b.MEET]['scenes'][1]['choices'][0]
    assert not b.requirement(None,{}, {b.LOCAL:{}},c)
    assert b.requirement(None,{'stockBuffy245':1},{b.LOCAL:{}},c)
    sign=new[b.TRADE]['scenes'][0]['choices'][1]
    state={b.LOCAL:{'служу':1}}
    assert not b.requirement(None,{},state,sign)
    assert b.requirement(None,{'stockBuffyItems245':{'story_buffy_service':1}},state,sign)
    from app.domains.world import buffy245_rewards,xp203
    raw={};buffy245_rewards.set_pending(raw,'service_until',xp203.game_day()+30)
    assert b.resolve(raw,new[b.TRADE],sign)==sign
    assert 'Срок вышел' in b.resolve({},new[b.TRADE],sign)['result_text']


def prior(raw,sid,pre):
    ledger=raw.setdefault(adv.STATE,{})
    if sid!=b.MEET:
        ledger[b.MEET]={'firstSeenAt':1,'endings':['E4'],'lastEnding':'E4','lastTurn':0,b.LOCAL:pre.get('meet',{})}
    if sid==b.TRADE:
        end=pre['courtEnd'];ledger[b.COURT]={'firstSeenAt':1,'endings':[end],'lastEnding':end,'lastTurn':0,b.LOCAL:pre['court']}
        raw[felix212.KEY]={'seen':['prior']}
    if pre.get('trust'):
        from app.domains.world import buffy245
        raw.update(buffy245.adjust(raw,2,'synthetic-prior-relationship'))


@pytest.mark.asyncio
async def test_all_authored_endings_real_native_commands(test_client,fresh_hut_per_test):
    client,sessions=test_client
    stories=adv.catalogue({})
    evidence=[]
    for sid,(ends,_,_) in route_cover().items():
        # Meeting is tested as an actual rest-separated home encounter by its
        # dedicated suite. Here cover the nineteen authored story finals only.
        if sid==b.MEET:continue
        story=stories[sid]
        for end,(path,pre) in ends.items():
            hero,h=await make_hero(client,sessions,roads=8,hp=100)
            async with sessions() as db:
                char=await db.get(Character,hero)
                char.skills=skills_for(PROFILES[0]);char.hp=char.max_hp;char.stamina=char.max_stamina
                raw=deepcopy(char.narrative);raw.update(journeys=13,road_turn=13)
                prior(raw,sid,pre)
                if sid==b.HOUSE:raw["position"]=[285,735]
                db.add(Item(owner_char_id=hero,hut_id=char.hut_id,category=ItemCategory.RESOURCE,template_code=b.FISH,quantity=3))
                if sid==b.TRADE:
                    from app.domains.world import buffy245_rewards,xp203
                    for gate,code in [('служу','story_buffy_service'),('суд','story_buffy_seal')]:
                        if pre['court'].get(gate):db.add(Item(owner_char_id=hero,hut_id=char.hut_id,category=ItemCategory.RESOURCE,template_code=code,quantity=1))
                    if pre['court'].get('служу'):buffy245_rewards.set_pending(raw,'service_until',xp203.game_day()+30)
                if story['region']!=b.HUT:
                    idx=next(i for i,r in enumerate(expedition.regions) if r['id']==story['region'])
                    raw['road_flags']=list(expedition.regions[idx]['any'])
                    edge=dict(area='overgrown_edge',phase='day',visited=['PROP_042_EVT_OE_04'],bag={},event=None,journey094=dict(hpLost=0,staminaSpent=0,spent={}),stock={},sick=False,notice='',wounds=0,resolved232=1,region=idx,mode=0,limit=5,solved=1,camps=0,bleed=False,curse=0,stories164=True,adventureAir164={'weather':'clear','part':'day','slot':1})
                    from app.domains.world import life153
                    life153.start_marker(edge)
                    edge[content232.MARK]=True
                    await db.flush();items=await survival.inventory(db,char)
                    expedition.refresh(items,edge,char)
                    # Server admission marker and genuine open command: no
                    # story-local facts or target stage are fabricated.
                    edge[content232.PIN]={'id':sid,'region':story['region']}
                    raw['edge']=edge
                char.narrative=raw
                await db.commit()
            state=await game_view(client,h)
            state=await ok(client,h,state,'buffy245:story' if story['region']==b.HUT else adv.OPEN+sid)
            receipts=[]
            for ordinal,(stage,c) in enumerate(path):
                action=adv.PREFIX+sid+':'+stage+':'+c['id']
                assert state['edge']['adventure164']['stage']==stage,(sid,end,stage,state['edge'])
                assert action in {a['id'] for a in state['edge']['event']['choices']},(sid,end,stage,c['label'],state['edge']['event'])
                before=state
                if ordinal==len(path)-1:
                    pair=await asyncio.gather(command(client,h,state['revision'],action),command(client,h,state['revision'],action))
                    assert all(p.status_code==200 for p in pair),(sid,end,[p.text for p in pair])
                    state=pair[0].json();assert pair[1].json()['edge']['decisionResult163']==state['edge']['decisionResult163']
                else:state=await ok(client,h,state,action)
                receipt=state['edge']['decisionResult163'];assert c['result_text'] in receipt['text']
                assert all(d['after']-d['before']==d['delta'] for d in receipt['changes'])
                for kind,key in [('hp','hp'),('stamina','energy')]:
                    assert sum(d['delta'] for d in receipt['changes'] if d['kind']==kind)==state['edge'][key]-before['edge'][key]
                receipts.append(receipt)
                assert (await game_view(client,h))['edge']['decisionResult163']==receipt
            assert receipts[-1]['endingId']==end
            assert not state['edge'].get('adventure164')
            assert (await command(client,h,state['revision'],action)).status_code==409
            async with sessions() as db:
                char=await db.get(Character,hero);saved=char.narrative[adv.STATE][sid]
                assert saved['endings']==[end] and saved['rewarded'] and len(saved['lastDecisions'])==len(path)
                assert fate201.profile(char)['xp']==sum(d['delta'] for r in receipts for d in r['changes'] if d['kind']=='xp' and d['name']=='Опыт героя')
            evidence.append({'story':sid,'ending':end,'decisions':len(path),'receipts':receipts})
            print('245 native',sid,end,len(path),flush=True)
    assert len(evidence)==19
    if path:=os.getenv('SHRON_245_STORY_REPORT'):Path(path).write_text(json.dumps(evidence,ensure_ascii=False,indent=2))

@pytest.mark.asyncio
@pytest.mark.parametrize('sid,region',[(b.TRADE,0),(b.NINTH,1)])
async def test_natural_road_admission_pause_and_resume(test_client,fresh_hut_per_test,monkeypatch,sid,region):
    client,sessions=test_client
    hero,h=await make_hero(client,sessions,roads=8,hp=100)
    async with sessions() as db:
        char=await db.get(Character,hero)
        char.skills=skills_for(PROFILES[-1]);raw=deepcopy(char.narrative)
        raw.update(journeys=4)
        pre={'courtEnd':'E19','court':{'служу':1}} if sid==b.TRADE else {}
        prior(raw,sid,pre)
        raw['road_flags']=list(expedition.regions[region]['any'])
        char.narrative=raw
        await db.commit()
    # Directed ordinary-world RNG avoids testing unrelated combat balance. No
    # authored admission, branch or story flags are manipulated after start.
    monkeypatch.setattr(expedition.random,'random',lambda:0.95)
    monkeypatch.setattr(expedition.random,'choice',lambda seq:seq[0])
    monkeypatch.setattr(expedition.random,'choices',lambda seq,weights,**_: [seq[max(range(len(seq)),key=lambda i:weights[i])]])
    async def open_trip(state):
        for attempt in range(10):
            state=await ok(client,h,state,f'depart:road:{region}:0')
            assert (await command(client,h,state['revision'],adv.OPEN+sid)).status_code==409
            state=await ok(client,h,state,f'path:{region}')
            stock=state['edge']['stock']
            c=next(x for x in state['edge']['event']['choices'] if all(stock.get(k,0)>=v for k,v in x.get('supplies',{}).items()))
            state=await ok(client,h,state,c['id'])
            offer=state['edge'].get('adventureOffer164')
            if offer and offer['id']==adv.OPEN+sid:
                assert offer==(await game_view(client,h))['edge']['adventureOffer164']
                return await ok(client,h,state,offer['id']),attempt+1
            state=await ok(client,h,state,'home')
        pytest.fail(('no natural offer',sid))
    state=await game_view(client,h)
    state,first=await open_trip(state)
    c=state['edge']['event']['choices'][0]
    state=await ok(client,h,state,c['id'])
    stage=state['edge']['adventure164']['stage']
    assert stage!='N23' if sid==b.TRADE else stage!='N0'
    state=await ok(client,h,state,'home')
    state,second=await open_trip(state)
    assert state['edge']['adventure164']['stage']==stage
    # Confirm the disabled admission flag still drains accepted story stages.
    monkeypatch.setattr(settings,'enable_buffy245',False)
    assert (await game_view(client,h))['edge']['adventure164']['stage']==stage
    if sid==b.TRADE:
        async with sessions() as db:
            char=await db.get(Character,hero);raw=deepcopy(char.narrative)
            felix212.apply_raw(raw,['felix212_dead:synthetic-test'])
            char.narrative=raw;await db.commit()
        state=await game_view(client,h)
        event=state['edge']['event']
        assert 'Несостоявшаяся' in event['title'] and not event['art'].endswith(('b2r-2.webp','b2r-3.webp'))
        assert len(event['choices'])==1
        state=await ok(client,h,state,event['choices'][0]['id'])
        result=state['edge']['decisionResult163'];assert result['endingId']==b.ABSENT and not result['changes']
    else:
        state=await ok(client,h,state,state['edge']['event']['choices'][0]['id'])
        assert state['edge']['adventure164']['stage']!=stage
    print('245 natural admission',sid,first,second,flush=True)

@pytest.mark.asyncio
async def test_real_fish_once_and_nonlethal_scratches(test_client,fresh_hut_per_test):
    client,sessions=test_client
    hero,h=await make_hero(client,sessions,roads=2,hp=1)
    async with sessions() as db:
        char=await db.get(Character,hero)
        db.add(Item(owner_char_id=hero,hut_id=char.hut_id,category=ItemCategory.RESOURCE,template_code=b.FISH,quantity=1))
        await db.commit()
    state=await game_view(client,h)
    state=await ok(client,h,state,'buffy245:story')
    action=adv.PREFIX+b.MEET+':N0:N0_2'
    state=await ok(client,h,state,action)
    assert state['edge']['hp']==1
    assert not any(d['kind']=='hp' for d in state['edge']['decisionResult163']['changes'])
    fish=adv.PREFIX+b.MEET+':N1:N1_1'
    assert fish in {c['id'] for c in state['edge']['event']['choices']}
    pair=await asyncio.gather(command(client,h,state['revision'],fish),command(client,h,state['revision'],fish))
    assert all(r.status_code==200 for r in pair)
    assert pair[0].json()['edge']['decisionResult163']==pair[1].json()['edge']['decisionResult163']
    rec=pair[0].json()['edge']['decisionResult163'];assert sum(r['delta'] for r in rec['changes'] if r.get('code')==b.FISH)==-1
    assert (await items_by_code(sessions,hero)).get(b.FISH,0)==0
    hero2,h2=await make_hero(client,sessions,roads=2)
    state2=await game_view(client,h2);state2=await ok(client,h2,state2,'buffy245:story')
    state2=await ok(client,h2,state2,adv.PREFIX+b.MEET+':N0:N0_3')
    assert fish not in {c['id'] for c in state2['edge']['event']['choices']}
    assert (await command(client,h2,state2['revision'],fish)).status_code==409
    assert (await game_view(client,h2))['revision']==state2['revision']
