"""Release B: synthetic API/PG admission, legacy read, disabled admission drain."""
from copy import deepcopy
import asyncio,json
import pytest
from app.core.config import settings
from app.domains.world import adventure164 as a,survival
from app.models.game import Character
from .test_adventure164 import make,saved,action_for
from .test_mire060 import game_view,command
from .test_package5_integration import fresh_hut_per_test,test_client

@pytest.fixture(autouse=True)
def flags(monkeypatch):
    monkeypatch.setattr(settings,'app_env','development')
    for name in ('enable_adventure164','five_sparks153_enabled','enable_world_stories227','enable_wisdom266','enable_depth284','enable_equipment160','enable_depth288'):
        monkeypatch.setattr(settings,name,True)
    monkeypatch.setattr(settings,'enable_custody286',False)

def extensions():
    return json.loads((settings.game_data_dir/'road_stories_288.json').read_text())['extensions']

def test_release_content(monkeypatch):
    ext=extensions()
    assert (len(ext),sum(len(e['scenes']) for e in ext),sum(len(e['endings']) for e in ext))==(6,157,37)
    monkeypatch.setattr(settings,'enable_depth288',False)
    old=a.catalogue({})
    monkeypatch.setattr(settings,'enable_depth288',True)
    new=a.catalogue({})
    for e in ext:
        before,after=old[e['story']],new[e['story']]
        assert len(after['scenes'])==len(before['scenes'])+len(e['scenes'])
        assert after['endings'][:len(before['endings'])]==before['endings']
        for b,n in zip(before['scenes'],after['scenes']):
            assert b['id']==n['id'] and n['choices'][:len(b['choices'])]==b['choices']

@pytest.mark.asyncio
@pytest.mark.usefixtures('fresh_hut_per_test')
async def test_native_release_admission_and_drain(test_client,monkeypatch):
    client,dbs=test_client
    e=extensions()[0]; sid=e['story']; story=a.catalogue({})[sid]
    gate=e['entry']['choice']; action=action_for(story,e['entry']['scene'],gate)
    monkeypatch.setattr(settings,'enable_depth288',False)
    h0,headers0,v0=await make(client,dbs,story,open_scene=True)
    assert not any(c['id']==action for c in v0['edge']['event']['choices'])
    monkeypatch.setattr(settings,'enable_depth288',True)
    v0=await game_view(client,headers0)
    assert not any(c['id']==action and not c.get('unavailable') for c in v0['edge']['event']['choices'])
    hero,headers,_=await make(client,dbs,story,open_scene=False)
    async with dbs() as db:
        ch=await db.get(Character,hero); raw=deepcopy(ch.narrative); edge=raw['edge']
        a.start_scene(ch,raw,edge,story); a.refresh(await survival.inventory(db,ch),edge)
        ch.narrative=raw; await db.commit()
    assert a.progress(await saved(dbs,hero),sid)[a.DEPTH288] is True
    v=await game_view(client,headers)
    assert any(c['id']==action and not c.get('unavailable') for c in v['edge']['event']['choices'])
    monkeypatch.setattr(settings,'enable_depth288',False)
    v=await game_view(client,headers)
    assert any(c['id']==action and not c.get('unavailable') for c in v['edge']['event']['choices'])
    r1,r2=await asyncio.gather(*(command(client,headers,v['revision'],action) for _ in range(2)))
    assert r1.status_code==r2.status_code==200
    assert r1.json()['revision']==r2.json()['revision']==v['revision']+1
    state=a.progress(await saved(dbs,hero),sid)
    assert state['stage']==gate['next_scene'] and len(state['decisions'])==1
