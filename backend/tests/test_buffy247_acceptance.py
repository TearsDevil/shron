"""Final directed 0.9.4 acceptance: actual physical price by profile and
zero-stock reachable graph including dependent episodes. Not a re-run of the
already accepted 245 and 246 full-route evidence; no live game commands.
"""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import json
import os
import pytest
from app.core.config import settings
from app.models.game import Character, Item, ItemCategory
from app.domains.world import adventure164 as adv, buffy245_stories as b, buffy246_stories as cross, content232, expedition, life153, survival
from .test_buffy245_stories import routes
from .test_content232 import test_client, fresh_hut_per_test, make_hero, game_view, ok, skills_for, PROFILES


@pytest.fixture(autouse=True)
def flags(monkeypatch):
    for key in ('enable_buffy245','enable_buffy_marineris246','enable_buffy_nights246','enable_marineris234w','enable_adventure164','enable_road_content232','five_sparks153_enabled','enable_fate201','enable_decision_memory196'):
        monkeypatch.setattr(settings,key,True)
    monkeypatch.setattr(settings,'app_env','development')


def test_zero_stock_and_real_memento_gates_no_trap():
    # Prior 245 full coverage started with three fish and actual court tokens.
    # Here every dependent story is evaluated with ZERO remaining fish and,
    # for the trade, no carryable badge or seal even if the historical facts
    # exist. The existing graph comparator uses actual server requirements.
    stories=b.extend({});counts={}
    source_profiles=[({},'empty'),({'свои':1},'trust')]
    for sid,story in stories.items():
        initial=[({**flags,'рыба':0},{}) for flags,_ in source_profiles]
        ends,choices,states=routes(story,initial)
        assert ends and choices and states
        counts[sid]=dict(endings=len(ends),choices=len(choices),terminal_states=len(states))
    # Source bridge state from every zero-fish first Marineris encounter.
    all_nodes=cross.extend({})
    first=routes(all_nodes[cross.MEET],[({'рыба':0},{})])
    eligible=[({k:v for k,v in state.items() if k in {'узел','свои','кобыла','сигнал','птица','бронза'}},{}) for state,_,_ in first[2]]
    second=routes(all_nodes[cross.SEA],eligible)
    assert set(second[0])=={'E10','E11','E12'}
    counts[cross.MEET]={'endings':len(first[0]),'choices':len(first[1])}
    counts[cross.SEA]={'endings':len(second[0]),'choices':len(second[1])}
    print('247 zero fish and no court tokens:',json.dumps(counts,ensure_ascii=False))


@pytest.mark.asyncio
async def test_native_physical_price_by_actual_hero_profile(test_client,fresh_hut_per_test):
    client,sessions=test_client
    cases=[(b.HOUSE,'buffy',6,1),(b.HOUSE,'buffy',8,1),(b.COURT,'b2r',10,2),
           (b.COURT,'b2r',12,0),(b.NINTH,'b3',14,1),(b.NINTH,'b3',18,3)]
    profiles=[('level1-empty',PROFILES[0],None,0),
              ('level5-artisan',PROFILES[1],'craftsman',1),
              ('level14-prepared',PROFILES[-1],'craftsman',2)]
    report=[]
    for sid,pack,node,ordinal in cases:
        author=b.source(pack)[node]['choices'][ordinal]
        expected=author['delta']['силы']
        assert expected<0
        for label,profile,origin,discount in profiles:
            # Directed prior-stage setup for the exact six affected existing
            # actions; the comparison starts before the actual command, with
            # equal health/energy and all branches otherwise identical.
            cid,h=await make_hero(client,sessions,roads=8,hp=30)
            async with sessions() as db:
                c=await db.get(Character,cid)
                c.skills=skills_for(profile);c.appearance={**(c.appearance or {}),**({'origin':origin} if origin else {})}
                c.stamina=25
                raw=deepcopy(c.narrative);raw['journeys']=8
                saved=dict(firstSeenAt=1,stage=f'N{node}',flags=[],decisions=[],endings=[],content232=True,buffy245State={})
                raw[adv.STATE]={sid:saved,b.MEET:dict(lastEnding='E4',endings=['E4'])}
                edge=dict(area='overgrown_edge',phase='day',visited=[],bag={},event=None,notice='',stock={},sick=False,wounds=0,stories164=True,sideUsed164=True,
                          adventure164={'id':sid,'stage':f'N{node}'},adventureAir164={'weather':'clear','part':'day','slot':1},journey094=dict(hpLost=0,staminaSpent=0,spent={}))
                if sid==b.NINTH:
                    region=next(i for i,row in enumerate(expedition.regions) if row['id']==b.MIRE)
                    edge.update(region=region,mode=0,limit=5,solved=1,camps=0,bleed=False,curse=0)
                    edge[content232.MARK]=True;life153.start_marker(edge)
                    raw['road_flags']=list(expedition.regions[region]['any'])
                    expedition.refresh(await survival.inventory(db,c),edge,c)
                else:edge['buffyHut245']=True
                raw['edge']=edge;c.narrative=raw
                await db.commit()
            state=await game_view(client,h)
            act=adv.PREFIX+sid+f':N{node}:N{node}_{ordinal+1}'
            assert act in {x['id'] for x in state['edge']['event']['choices']}
            after=await ok(client,h,state,act)
            rec=after['edge']['decisionResult163']
            delta=after['edge']['energy']-state['edge']['energy']
            assert delta==expected+discount,(label,node,expected,discount,delta,rec)
            assert sum(x['delta'] for x in rec['changes'] if x['kind']=='stamina')==delta
            assert author['result'] in rec['text']
            assert after['edge']['adventure164']['stage']==f"N{author['to']}"
            assert after['edge']['hp']==state['edge']['hp']
            report.append({'profile':label,'story':sid,'stage':node,'choice':ordinal,'stamina_delta':delta,'authored_delta':expected})
    assert len(report)==18
    print('247 profile actual command comparison:',json.dumps(report,ensure_ascii=False))
    if path:=os.getenv('SHRON_247_BALANCE_REPORT'):
        Path(path).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
