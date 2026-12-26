"""One actual command + reopen in each native tale, using only disposable PG.

Fixture already knows the invitation (discovery has its own directed tests).
This asserts no new state/receipt/grant from the context read, and legacy GET
and operation replay remain byte-for-byte unchanged.
"""
from copy import deepcopy
import pytest
from app.core.config import settings
from app.domains.world import fate201 as f
from app.models.game import Character
from .test_fate203_recovery_transport import local_recovery,actor,state,call,command


@pytest.mark.asyncio
@pytest.mark.parametrize('story,choice',[(f.STORY,'CP01_A'),(f.FERRY,'V3_S01_1'),
    (f.FUNERAL,'C212F_F01_1'),(f.FELIX_MAP,'C212M_M01_1')])
async def test_resume_context_after_native_committed_choice(local_recovery,monkeypatch,story,choice):
    client,ss=local_recovery
    for flag in ('enable_fate209','enable_fate212','enable_decision_memory196','five_sparks153_enabled','enable_fate215_discovery'):
        monkeypatch.setattr(settings,flag,True)
    cid,h=await actor(client,ss)
    async with ss() as db:
        c=await db.get(Character,cid)
        c.narrative={**c.narrative,'taleDiscovery215':{'version':1,'known':[story]}}
        await db.commit()
    path='/v201/tale?story='+story
    start=await call(client,h,path+'&resume=true')
    assert not start.get('resumeContext')
    v,_=await command(client,h,start,'start',story=story)
    assert 'resumeContext' not in v and v['stage']
    action=next(x['id'] for x in v['stage']['choices'] if x['id'].endswith(':'+choice))
    v,body=await command(client,h,v,'choice',story=story,action=action)
    assert v['active'] and v['stage'] and v['result'] and 'resumeContext' not in v
    before=await state(ss,cid)
    known=await call(client,h,path+'&resume=true')
    assert 1<=len(known['resumeContext'])<=3 and max(map(len,known['resumeContext']))<=128
    assert any(s in v['result']['text'] for s in known['resumeContext'])
    projection=deepcopy(known);projection.pop('resumeContext')
    assert projection==v
    assert await call(client,h,path+'&resume=true')==known
    assert await call(client,h,path)==v
    assert await call(client,h,'/v201/tale/choice',body)==v
    assert await state(ss,cid)==before
    _,other=await actor(client,ss)
    unrelated=await call(client,other,'/v201/tale?resume=true')
    assert not unrelated.get('resumeContext') and not unrelated.get('stage')
