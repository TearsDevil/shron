"""Small versioned elite adaptation plus native command/replay coverage."""
from copy import deepcopy
import pytest
from app.core.config import settings
from app.domains.combat import elite226, sandbox_061 as combat, hunt_tactics_088 as hunt, wear222
from .test_wear225 import weapon,state
from .test_mire063 import isolated,player,get,post,run
from .test_package5_integration import test_client

@pytest.mark.parametrize('seed',range(3))
def test_pinned_telegraphed_tactics(seed):
    row=weapon(35);s=state(row,True,elite226.FOE)
    assert elite226.pin(s,seed)
    assert s['intent']==elite226.PATTERNS[seed][0]
    for _ in range(6):
        assert combat.view(s)['enemy']['intent']['id']==elite226.intent(s)
        a='guard' if s['intent']=='brace' else 'dodge' if s['intent']=='heavy' and not combat.reason(s,'dodge') else 'attack' if not combat.reason(s,'attack') else 'guard'
        n= combat.advance(s,a);assert n==combat.advance(deepcopy(s),a)
        if s['intent']=='brace' and n['status']=='active': assert n['opening']
        if n['status']!='active':break
        assert n[elite226.KEY]==seed;s=n

def test_other_opponents_hunts_and_legacy_unchanged():
    for foe in ('bog_wraith','mavka','pilot_leech','pressure'):
        row=weapon(35);s=state(row,True,foe);b=deepcopy(s)
        assert not elite226.pin(s,2) and s==b
    legacy=state(weapon(35),False,elite226.FOE)
    assert elite226.KEY not in combat.advance(legacy,'guard')
    legacy[hunt.KEY]=1;b=deepcopy(legacy)
    assert not elite226.pin(legacy,2) and b==legacy

@pytest.mark.asyncio
async def test_real_road_elite_native_start_and_replay(isolated,monkeypatch):
    client,sessions=isolated
    monkeypatch.setattr(settings,'enable_elite226',True);monkeypatch.setattr(settings,'enable_gear160',True)
    _,headers=await player(client,sessions)
    v=await get(client,headers)
    for a in ('investigate','follow','read_tracks','track_hunter','fight'):
        v=await run(client,headers,v,a)
    intent=v['combat']['enemy']['intent']['id'];assert v['combat']['enemy']['id']==elite226.FOE
    assert (await get(client,headers))['combat']['enemy']['intent']['id']==intent
    action='guard' if intent=='brace' else 'dodge' if intent=='heavy' else 'attack'
    old=v;v=await run(client,headers,v,action)
    replay=await post(client,headers,old,action)
    assert replay.status_code==200 and replay.json()['revision']==v['revision']
    assert {k:x for k,x in replay.json()['combat'].items() if k!='commandApplied'}=={k:x for k,x in v['combat'].items() if k!='commandApplied'}
    assert replay.json()['combat']['commandApplied'] is False
    if v['status']=='combat':
        v=await run(client,headers,v,'retreat')
        assert v['status']!='combat'
