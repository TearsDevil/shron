"""Native accepted prison continuity and source catalogue invariants (private)."""
from copy import deepcopy
import uuid
import pytest
from sqlalchemy import select,text
from app.models.game import Character
from app.domains.world import fate201 as f, fate200 as rules, fate203_prison as prison
from app.core.config import settings
from .test_fate203_recovery_transport import local_recovery,actor,state,call,command,choose,sid,capture,age


def test_legacy_and_active_prison_inputs_are_not_retroactively_counted():
    cat=f.catalogue()
    run={'stage':'P01','captivity':'outside','flags':[]}
    prev={'stage':'S03','captivity':'held','ending':None,'decisions':[]}
    original=deepcopy(prev)
    prison.resume(run,prev,cat)
    assert run['stage']=='P01' and prev==original
    prev={'stage':None,'captivity':'held','ending':'END_CAUGHT','decisions':[]}
    prison.resume(run,prev,cat)
    assert run['stage']=='S03' and run[prison.STATE]['failures']==0
    prev['decisions']=[{'choiceId':'C04_C','stageId':'S04'}]
    prison.resume(run,prev,cat)
    assert run['stage']=='S03' and run[prison.STATE]['failures']==1
    assert run[prison.STATE]['choices']=={'C04_C':1}
    next_run={'stage':'P01','captivity':'outside','flags':[]}
    second={**prev,prison.STATE:deepcopy(run[prison.STATE])}
    prison.resume(next_run,second,cat)
    assert next_run['stage']=='D01' and next_run[prison.STATE]['failures']==2
    assert next_run[prison.STATE]['choices']=={'C04_C':2}
    assert 'prison_prior_betrayal' in next_run['flags']
    # The next accepted start must not consume a pause, repeated preview, or
    # previous released episode. Input terminal state is never mutated.
    old=deepcopy(second);another={'stage':'P01','captivity':'outside','flags':[]}
    prison.resume(another,second,cat)
    assert another==next_run and second==old
    second['captivity']='released'
    fresh={'stage':'P01','captivity':'outside','flags':[]}
    prison.resume(fresh,second,cat)
    assert fresh=={'stage':'P01','captivity':'outside','flags':[]}


def test_explicit_roots_and_terminal_gearsafe_choices():
    cat=f.catalogue()
    assert tuple(cat['continuation_roots'])==prison.ROOTS
    lookup={s['id']:s for s in cat['scenes']}
    assert len(lookup)>=34
    rules.validate(cat,rules_version=f.VERSION)
    other=deepcopy(cat);other['scenes'].append({**deepcopy(lookup['D01']),'id':'orphan','choices':[{'id':'orphan-choice','label':'...','outcomes':[{'id':'unreachable','priority':0,'weight':1,'ending_id':'END_CAUGHT','effects':[]}]}]})
    with pytest.raises(rules.RuleError,match='unreachable'):rules.validate(other,rules_version=f.VERSION)
    # The twelve events are real distinct scene bodies. No pre-choice user
    # metadata carries conditions, probability or future effects. Native
    # terminal D12 never creates any further authored held outcome: survival
    # branches do not damage HP (even HP1) and explicit execution uses boss.
    assert len({lookup[r]['text'] for r in prison.ROOTS})==12
    assert len({lookup[r]['title'] for r in prison.ROOTS})==12
    for root in prison.ROOTS:
        sc=lookup[root]
        assert len(sc['choices'])>=3 and all(c['id'].startswith('C'+root) for c in sc['choices'])
        for c in sc['choices']:
            for o in c['outcomes']:
                assert o.get('xp',0)==0
                assert not any(e['type'] in ('find','spark') for e in o['effects'])
                if root=='D12':
                    assert o['ending_id'] not in rules.CAPTIVE_ENDINGS
                    assert not any(e['type']=='hp' and e['delta']<0 for e in o['effects'])
                    if o['ending_id']=='END_DEATH':assert any(e['type']=='death' and e['encounter']=='boss' for e in o['effects'])
    # Genuine gearless, mute, HP1 and no stamina can make a choice on every
    # continuation: no guarded-only scene, no intentional forced release or
    # forced death before D12, and two surviving fallbacks in the final scene.
    values={'state.hp':1,'state.stamina':0,'state.voice':False,'state.trust':0,'state.wounds':8,'state.poison':True}
    facts=rules.Facts(values,0)
    for root in prison.ROOTS:
        visible=rules.visible_choices(cat,{'stage':root},facts)
        assert visible
    final=rules.visible_choices(cat,{'stage':'D12'},facts)
    can_survive=set(); can_die=set()
    for c in final:
        for k in range(32):
            o=rules.resolve(c,facts,b'private-test-secret'*2,uuid.UUID(int=1),'test',1,roll_override=k)
            if o['ending_id']=='END_DEATH':can_die.add(c['id'])
            else:can_survive.add(c['id'])
    assert {'CD12_A','CD12_B'}<=can_survive and {'CD12_A','CD12_B','CD12_C'}<=can_die


async def memory_count(ss,cid):
    async with ss() as db:
        c=await db.get(Character,cid)
        return await db.scalar(text("SELECT COALESCE(sum(repeat_count),0) FROM shron_memory196 WHERE user_id=:u AND story_id=:s"),{'u':c.user_id,'s':f.STORY})


@pytest.mark.asyncio
async def test_real_transport_repeated_capture_advances_all_twelve_no_idle_no_replay_penalty(local_recovery,monkeypatch):
    c,ss=local_recovery
    monkeypatch.setattr(settings,'enable_decision_memory196',True)
    monkeypatch.setattr(settings,'five_sparks153_enabled',True)
    cid,h=await actor(c,ss,gear=True)
    original=(await state(ss,cid))['rows'][0]
    v,b=await capture(c,h)
    # First reentry stays with the original 203 route.
    v,_=await command(c,h,v,'start');assert sid(v)=='S03'
    v,_=await choose(c,h,v,'C03_A');v,_=await choose(c,h,v,'C04_C')
    assert v['active'] and v['canStart']
    xp0=(await call(c,h,'/v201/character'))['xp']
    mem0=await memory_count(ss,cid)
    # The exact same impatient force-first behavior now visits new
    # circumstances. Inauthored force outcomes and death are authoritative.
    for idx,root in enumerate(prison.ROOTS,1):
        await age(ss,cid,1800)
        pre=await state(ss,cid)
        # Time and GET do not progress the world or write personal book.
        for _ in range(3):assert (await call(c,h,'/v201/tale'))['revision']==v['revision']
        assert await state(ss,cid)==pre
        assert await memory_count(ss,cid)==mem0+idx-1
        v,op=await command(c,h,v,'start')
        assert sid(v)==root, (idx,v)
        p=await state(ss,cid)
        assert p['run']['state'][prison.STATE]['phase']==idx
        assert p['run']['state'][prison.STATE]['failures']==idx+1
        assert p['rows']==pre['rows'] and p['custody']==pre['custody']
        # Exact replay is read-only and stale new operation is rejected.
        assert await call(c,h,'/v201/tale/start',op)==v and await state(ss,cid)==p
        await call(c,h,'/v201/tale/start',{**op,'operation':str(uuid.uuid4()),'revision':v['revision']},expect=409)
        assert all(set(x)=={'id','label'} for x in v['stage']['choices'])
        assert prison.STATE not in v and prison.STATE not in v['stage'] and 'phase' not in v['stage']
        old_sparks=v['sparks']
        # On the final choice only, weaken the already committed hero to HP1,
        # stamina0 and mute. Choice C must use real native death instead of an
        # implicit HP-only collapse, with exactly one lost spark.
        if idx==12:await age(ss,cid,1800,mute=True,weak=True)
        v,op=await choose(c,h,v,'C'+root+'_C')
        p=await state(ss,cid)
        assert await memory_count(ss,cid)==mem0+idx
        assert await call(c,h,'/v201/tale/choice',op)==v and await state(ss,cid)==p
        assert await memory_count(ss,cid)==mem0+idx
        assert (await call(c,h,'/v201/character'))['xp']==xp0
        assert len(p['rows'])==1 and p['rows'][0]['id']==original['id'] and p['rows'][0]['genetics']==original['genetics']
        if idx<12:
            assert v['active'] and v['canStart'] and not v['stage'],(idx,v)
            assert p['custody'][0]['state']=='held'
        else:
            assert not v['active'] and not v['stage'] and v['ending']['id']=='END_DEATH' and v['sparks']==old_sparks-1
            assert p['custody'][0]['state']=='left'
            assert not v['availableItems']
    print('203R2 authored active imprisonment reached D01-D12, actual Five Sparks execution; exact op replays and 12 memory entries')


@pytest.mark.asyncio
async def test_real_gearless_final_survival_then_recapture_starts_new_episode(local_recovery):
    c,ss=local_recovery
    cid,h=await actor(c,ss,gear=False,weak=True)
    async def initial(before,*,silent=False):
        vv,_=await command(c,h,before,'start')
        assert sid(vv)=='P01'
        if silent:
            # After the genuine prior release, a new start is only a crossroads.
            # A stale first-visit action cannot cross the repeat gate.
            assert vv['stage']['title']=='Знакомая развилка'
            before=await state(ss,cid)
            await call(c,h,'/v201/tale/choice',{'revision':vv['revision'],'operation':str(uuid.uuid4()),
                'action':"side164:"+f.STORY+":P01:CP01_B"},expect=409)
            assert await state(ss,cid)==before
            vv,_=await choose(c,h,vv,'CP01_RETURN208')
            assert sid(vv)=='P04'
        else:
            for k in ('CP01_A','CP02_C'):vv,_=await choose(c,h,vv,k)
            if sid(vv)=='P03':vv,_=await choose(c,h,vv,'CP03_D')
        for k in ('CP04_C',('C01_B' if silent else 'C01_A'),'C02_C','C03_A',('C04_G' if silent else 'C04_D'),'C05_C'):
            vv,_=await choose(c,h,vv,k)
        assert vv['ending']['id']=='END_CAUGHT' and vv['active'];return vv
    v=await initial(await call(c,h,'/v201/tale'))
    await age(ss,cid,1800);v,_=await command(c,h,v,'start')
    assert sid(v)=='S03'
    for k in ('C03_A','C04_D','C05_C'):
        v,_=await choose(c,h,v,k)
    assert v['ending']['id']=='END_CAUGHT'
    # These are actual choices. Taking the work offer (D05_A) records Luca's
    # familiarity even if the hero remains captive; no artificial immunity.
    for idx,root in enumerate(prison.ROOTS,1):
        await age(ss,cid,1800);v,_=await command(c,h,v,'start');assert sid(v)==root
        if idx==12:
            await age(ss,cid,1800,mute=True,weak=True)
            before=await state(ss,cid);assert 'prison_luka_work' in before['run']['state']['flags']
            assert 'prison_prior_betrayal' not in before['run']['state']['flags']
            old_sparks=v['sparks'];v,_=await choose(c,h,v,'CD12_B')
            assert v['ending']['id']=='END_EMPTY_FREE' and not v['active'] and v['hp']==1 and v['sparks']==old_sparks
            assert not v['availableItems']
            break
        k='CD05_A' if idx==5 else 'C'+root+'_C'
        v,_=await choose(c,h,v,k)
        assert v['active'] and v['canStart'] and not v['stage'],(idx,v)
    # Legitimate release never resets the old history or grants items, but a
    # subsequent actual capture is a distinct new prison episode.
    await age(ss,cid,3600)
    home=await call(c,h,'/v030/snapshot');await call(c,h,'/v030/command',{'revision':home['revision'],'action':'rest'})
    assert (await call(c,h,'/v201/tale'))['canStart']
    v=await initial(await call(c,h,'/v201/tale'),silent=True)
    pre=await state(ss,cid);assert not pre['rows'] and prison.STATE not in pre['run']['state']
    v,_=await command(c,h,v,'start');assert sid(v)=='S03'
    p=await state(ss,cid);assert p['run']['state'][prison.STATE]['phase']==0 and p['run']['state'][prison.STATE]['failures']==1
    assert not p['rows']
    print('203R2 native HP1 gearless mute D12 survival; real recapture starts new episode without inventory grant')
