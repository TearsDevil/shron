"""A previous escape is not an implicit re-admission to the stockade."""
import uuid
import pytest
from app.domains.world import fate201 as f, fate203_prison as prison, fate200 as rules
from .test_fate203_recovery_transport import local_recovery, actor, state, call, command, choose, sid
from .test_fate203_r2_property import leave_without_gear


def test_gate_visible_only_after_fact_and_old_gearless_evidence():
    assert not prison.known_captivity({"captivity":"released","ending":"END_TURNED_ROAD"})
    assert prison.known_captivity({"captivity":"released","decisions":[{"stageId":"D12"}]})
    assert prison.known_captivity({"captivity":"released","past":{"captured_stockade":True}})
    cat=f.catalogue()
    for was in (False,True):
        facts=rules.Facts({"state.voice":True,"flag."+prison.RETURN_GATE:was,"custody.left":True},0)
        visible={x["id"] for x in rules.visible_choices(cat,{"stage":"P01"},facts)}
        assert ("CP01_RETURN208" in visible)==was
        assert ("CP01_A" in visible)==(not was)
        assert "CP01_D" in visible and "CP01_R2_PROPERTY" in visible


@pytest.mark.asyncio
async def test_real_gate_decline_and_replay_no_capture_no_gear_or_xp_change(local_recovery):
    c,ss=local_recovery;cid,h=await actor(c,ss,gear=True)
    await leave_without_gear(c,h)
    old=await state(ss,cid);xp=(await call(c,h,'/v201/character'))['xp']
    v=await call(c,h,'/v201/tale');v,op=await command(c,h,v,'start')
    assert sid(v)=='P01' and v['stage']['title']=='Знакомая развилка'
    before=await state(ss,cid)
    assert before['rows']==old['rows'] and before['custody']==old['custody']
    assert await call(c,h,'/v201/tale/start',op)==v
    incorrect={"revision":v["revision"],"operation":str(uuid.uuid4()),
               "action":"side164:"+f.STORY+":P01:CP01_A"}
    await call(c,h,'/v201/tale/choice',incorrect,expect=409)
    assert await state(ss,cid)==before
    v,b=await choose(c,h,v,'CP01_D')
    assert not v['active'] and v['ending']['id']=='END_TURNED_ROAD'
    after=await state(ss,cid)
    assert after['rows']==before['rows'] and after['custody']==before['custody']
    assert await call(c,h,'/v201/tale/choice',b)==v
    assert (await call(c,h,'/v201/character'))['xp']==xp
    v,_=await command(c,h,v,'start');assert any(x['id'].endswith(':CP01_RETURN208') for x in v['stage']['choices'])
    v,_=await choose(c,h,v,'CP01_RETURN208');assert sid(v)=='P04'
    assert (await state(ss,cid))['custody']==after['custody']
