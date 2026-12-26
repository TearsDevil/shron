"""Directed 215 variants: graph contract + signed server choices, no real data."""
import json,uuid
from copy import deepcopy
from pathlib import Path
import pytest
from app.core.config import settings
from app.models.game import Character
from app.domains.world import fate201 as f,fate200 as r,fate199 as old
from app.domains.crafting import mastery
from .test_fate203_recovery_transport import local_recovery,actor,state,call,command,sid

def test_additive_choices_catalogue():
    for story in f.STORIES:
        cat=f.catalogue(story)
        r.validate(cat,rules_version=f.VERSION)
        new=[c for s in cat['scenes'] for c in s['choices'] if c['id'].startswith('C215_')]
        assert len(new)==6
        for c in new:
            assert c.get('guard') and not old.matches(c['guard'],r.Facts({},0))
            assert all(o['xp']==0 and not any(e['type'] in ('find','spark') for e in o['effects']) for o in c['outcomes'])
            assert not any(t in c['label'] for t in ('%','вероятность','гарантия','характеристик'))
            def facts(pred):
                op,arg=next(iter(pred.items()))
                if op in ('all','any'):
                    d={}
                    for part in arg:d.update(facts(part))
                    return d
                if op=='not':return {}
                return {arg[0]:arg[1]}
            v=facts(c['guard'])
            base=old.resolve(c,r.Facts(v,0),b'test-secret'*4,uuid.UUID(int=1),'test',1)
            assert base['id'].endswith('_BASE'),(c['id'],base)
            for o in c['outcomes']:
                if o.get('when'):
                    adverse={**v,**facts(o['when'])}
                    actual=old.resolve(c,r.Facts(adverse,0),b'test-secret'*4,uuid.UUID(int=1),'test',1)
                    assert actual['id']==o['id']

@pytest.mark.asyncio
@pytest.mark.parametrize('story,path,new,prof,expected',[
    (f.STORY,['CP01_A','CP02_C','CP03_D'],'C215_P04_TRACK','hunter','N02'),
    (f.FERRY,['V3_S01_2'],'C215_S03_HERBS','herbalist','S06'),
    (f.FUNERAL,['C212F_F01_1','C212F_F02_1'],'C215_F03_SEAL','smith','F04'),
    (f.FELIX_MAP,['C212M_M01_1','C212M_M02_1','C212M_M03_1'],'C215_M04_HUNTER','hunter','M05'),
])
async def test_actual_story_new_choice(local_recovery,monkeypatch,story,path,new,prof,expected):
    client,ss=local_recovery
    for name in ('enable_fate209','enable_fate212','enable_decision_memory196','five_sparks153_enabled'):
        monkeypatch.setattr(settings,name,True)
    cid,h=await actor(client,ss)
    async with ss() as db:
        c=await db.get(Character,cid)
        c.skills={**(c.skills or {}),'profession_'+prof:{'exp':mastery.thresholds[2],'level':3}}
        await db.commit()
    async def lookup():return await call(client,h,'/v201/tale?story='+story)
    async def choose(v,k):
        assert all(set(x)=={'id','label'} for x in v['stage']['choices'])
        return await command(client,h,v,'choice',story=story,action=next(x['id'] for x in v['stage']['choices'] if x['id'].endswith(':'+k)))
    v=await lookup();v,_=await command(client,h,v,'start',story=story)
    for k in path:
        # Some Wolf P02_C routes skip P03; only use P03_D if present.
        if k=='CP03_D' and sid(v)!='P03':continue
        v,_=await choose(v,k)
    assert any(x['id'].endswith(':'+new) for x in v['stage']['choices']),v
    before=await state(ss,cid);v,b=await choose(v,new);after=await state(ss,cid)
    assert sid(v)==expected
    assert after['rows']==before['rows']
    assert after['custody']==before['custody']
    assert await call(client,h,'/v201/tale/choice',b)==v
    assert await state(ss,cid)==after
    assert await lookup()==v

@pytest.mark.asyncio
async def test_paid_magic_native_bypasses_capture_without_duplication(local_recovery,monkeypatch):
    from app.models.game import Item,ItemCategory,ItemRarity
    c,ss=local_recovery
    for name in ('enable_fate212','enable_decision_memory196','five_sparks153_enabled','enable_equipment160','enable_gear160'):
        monkeypatch.setattr(settings,name,True)
    cid,h=await actor(c,ss)
    async with ss() as db:
        char=await db.get(Character,cid)
        w=Item(id=uuid.uuid4(),owner_char_id=cid,hut_id=char.hut_id,template_code='iron_cleaver',quantity=1,category=ItemCategory.WEAPON,rarity=ItemRarity.COMMON,durability=50,max_durability=50,equipped_slot='MAIN_HAND',genetics={})
        r.roll_incantation(w,f.secret(),'test215-bound',force='silence_step')
        db.add(w);db.add(Item(owner_char_id=cid,hut_id=char.hut_id,template_code='wolf_sinew',quantity=2,category=ItemCategory.RESOURCE,genetics={}))
        await db.commit()
    story=f.FELIX_MAP
    async def lookup():return await call(c,h,'/v201/tale?story='+story)
    async def choose(v,k):
        return await command(c,h,v,'choice',story=story,action=next(x['id'] for x in v['stage']['choices'] if x['id'].endswith(':'+k)))
    v=await lookup();v,_=await command(c,h,v,'start',story=story)
    for i in range(1,15):v,_=await choose(v,f'C212M_M{i:02}_1')
    assert sid(v)=='M15'
    before=await state(ss,cid);v,b=await choose(v,'C215_M15_SILENCE');after=await state(ss,cid)
    assert sid(v)=='M17_FREE' and after['custody']==before['custody']==[]
    def find(rows,code):return next(x for x in rows if x['template_code']==code)
    assert find(after['rows'],'wolf_sinew')['quantity']==find(before['rows'],'wolf_sinew')['quantity']-1
    assert find(after['rows'],'iron_cleaver')['durability']==find(before['rows'],'iron_cleaver')['durability']-3
    assert before['stamina']>after['stamina'] # net server recovery may occur before the command
    assert await call(c,h,'/v201/tale/choice',b)==v and await state(ss,cid)==after
