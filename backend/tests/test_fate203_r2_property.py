"""Voluntary after-escape property routes, real native ASGI / PostgreSQL.

Uses the existing explicitly fenced local recovery fixture; no live database.
"""
from copy import deepcopy
import asyncio
import uuid
from collections import Counter
from unittest.mock import patch
import pytest
from sqlalchemy import select
from app.models.game import Character, Item, ItemCategory, ItemRarity
from app.domains.world import fate201, fate200, fate199
from .test_fate203_recovery_transport import local_recovery, actor, state, call, command, choose, sid

pytestmark=pytest.mark.asyncio

async def add_items(ss,cid,rows):
    async with ss() as db:
        ch=await db.get(Character,cid)
        for code,qty,category,slot in rows:
            db.add(Item(id=uuid.uuid4(),owner_char_id=cid,hut_id=ch.hut_id,template_code=code,quantity=qty,
                category=category,rarity=ItemRarity.COMMON,durability=21 if category==ItemCategory.WEAPON else 1,
                max_durability=35 if category==ItemCategory.WEAPON else 1,equipped_slot=slot,genetics={'custom_name':code,'test_native':True}))
        await db.commit()

async def leave_without_gear(c,h):
    v=await call(c,h,'/v201/tale');v,_=await command(c,h,v,'start')
    assert sid(v)=='P01'; assert not any(x['id'].endswith(':CP01_R2_PROPERTY') for x in v['stage']['choices'])
    if any(x['id'].endswith(':CP01_RETURN208') for x in v['stage']['choices']):
        v,_=await choose(c,h,v,'CP01_RETURN208')
        assert sid(v)=='P04'
    else:
        v,_=await choose(c,h,v,'CP01_A');v,_=await choose(c,h,v,'CP02_C')
        if sid(v)=='P03':v,_=await choose(c,h,v,'CP03_D')
    for key in ('CP04_C','C01_A','C02_A','C03_A','C04_D','C05_E'):v,_=await choose(c,h,v,key)
    assert not v['active'] and v['ending']['id'] in ('END_COMPANION_FREE','END_EMPTY_FREE')
    return v

async def property_start(c,h):
    view=await call(c,h,'/v201/tale');v,_=await command(c,h,view,'start')
    assert sid(v)=='P01'
    v,_=await choose(c,h,v,'CP01_R2_PROPERTY');assert sid(v)=='R01_PROPERTY'
    return v

async def xp(c,h):return (await call(c,h,'/v201/character'))['xp']

def ledger(s):return {e['item_id']:e['state'] for e in s['custody']}

def normal(s):return {r['id']:r for r in s['rows']}

async def test_voluntary_paid_return_partial_exact_and_slot_conflict(local_recovery):
    c,ss=local_recovery;cid,h=await actor(c,ss,gear=True)
    await add_items(ss,cid,[('ash_dust',1,ItemCategory.RESOURCE,None),('iron_strip',1,ItemCategory.RESOURCE,None)])
    original=await state(ss,cid);old=normal(original);left=await leave_without_gear(c,h)
    before=await state(ss,cid);assert set(ledger(before).values())=={'left'};assert set(ledger(before))==set(old)
    assert not left['availableItems']
    # Synthetic honest current possession fixture before the new voluntary run:
    # no old row is modified or re-created. Actual barter debits player stock.
    await add_items(ss,cid,[('bast',2,ItemCategory.RESOURCE,None),('dry_branch',2,ItemCategory.RESOURCE,None),('knotted_cudgel',1,ItemCategory.WEAPON,'MAIN_HAND')])
    before=await state(ss,cid);newmain=next(r for r in before['rows'] if r['equipped_slot']=='MAIN_HAND' and r['id'] not in old)
    score=await xp(c,h);v=await property_start(c,h);v,_=await choose(c,h,v,'CR01_A');assert sid(v)=='R02_PROPERTY'
    b={'revision':v['revision'],'operation':str(uuid.uuid4()),'action':next(x['id'] for x in v['stage']['choices'] if x['id'].endswith(':CR02_B'))}
    result,duplicate=await asyncio.gather(call(c,h,'/v201/tale/choice',b),call(c,h,'/v201/tale/choice',b))
    assert result==duplicate and result['ending']['id']=='END_R2_PROPERTY_HOME';after=await state(ss,cid)
    assert await xp(c,h)==score
    assert Counter(ledger(after).values())=={'returned':2,'left':1}
    facts=normal(after);assert set(facts)==set(normal(before))
    for ident,row in old.items():
        assert facts[ident]['genetics']==row['genetics'] and facts[ident]['durability']==row['durability'] and facts[ident]['quantity']==row['quantity']
    assert facts[newmain['id']]['equipped_slot']=='MAIN_HAND'
    assert sum(r['equipped_slot']=='MAIN_HAND' for r in facts.values())==1
    assert all(next(r['quantity'] for r in after['rows'] if r['template_code']==code)==1 for code in ('bast','dry_branch'))
    assert await call(c,h,'/v201/tale/choice',b)==result and await state(ss,cid)==after
    await call(c,h,'/v201/tale/choice',{**b,'operation':str(uuid.uuid4())},expect=409)
    assert await state(ss,cid)==after
    mem=await call(c,h,'/v201/tale/memory');assert mem['items'];assert any('Лука' in str(m) for m in mem['items'])

async def test_free_diplomacy_and_no_xp_or_duplicate(local_recovery):
    c,ss=local_recovery;cid,h=await actor(c,ss,gear=True);original=await state(ss,cid)
    await leave_without_gear(c,h);score=await xp(c,h);v=await property_start(c,h);v,_=await choose(c,h,v,'CR01_A')
    # Prior factual companion_saved creates past.helped; no materials exist.
    assert not any(x['id'].endswith(':CR02_B') for x in v['stage']['choices'])
    hidden="side164:"+fate201.STORY+':R02_PROPERTY:CR02_B'
    await call(c,h,'/v201/tale/choice',{'revision':v['revision'],'operation':str(uuid.uuid4()),'action':hidden},expect=409)
    r,b=await choose(c,h,v,'CR02_A');assert r['ending']['id']=='END_R2_PROPERTY_HOME'
    end=await state(ss,cid);assert set(ledger(end).values())=={'returned'};assert end['rows']==original['rows']
    assert await call(c,h,'/v201/tale/choice',b)==r;assert await xp(c,h)==score
    v,_=await command(c,h,await call(c,h,'/v201/tale'),'start');assert not any(x['id'].endswith(':CP01_R2_PROPERTY') for x in v['stage']['choices'])

@pytest.mark.parametrize('roll,wanted',[(0,'returned'),(2,'lost')])
async def test_free_cache_and_other_people_took_it(local_recovery,roll,wanted):
    c,ss=local_recovery;cid,h=await actor(c,ss,gear=True);original=await state(ss,cid);item=original['rows'][0]
    await leave_without_gear(c,h);score=await xp(c,h);v=await property_start(c,h);v,_=await choose(c,h,v,'CR01_C');assert sid(v)=='R03_PROPERTY'
    before=await state(ss,cid);assert await call(c,h,'/v201/tale')==v;assert await state(ss,cid)==before
    # Deterministic directed tier: choose either existing authored outcome;
    # no forced item/XP/HP or fake transport. Other stable domains unmodified.
    native=fate199.stable_number
    def seeded(secret,domain,*parts):
        if domain=='outcome' and parts[-1]=='CR03_A':return roll
        return native(secret,domain,*parts)
    with patch.object(fate199,'stable_number',seeded):
        r,b=await choose(c,h,v,'CR03_A')
    s=await state(ss,cid);assert ledger(s)=={item['id']:wanted};assert await xp(c,h)==score
    assert s['rows'][0]['genetics']==item['genetics'] and s['rows'][0]['durability']==item['durability']
    assert await call(c,h,'/v201/tale/choice',b)==r and await state(ss,cid)==s
    if wanted=='lost':
        # Never a new return route for LOST alone; deleted/hidden gear does not come back.
        assert not r['availableItems'];v,_=await command(c,h,await call(c,h,'/v201/tale'),'start')
        assert not any(x['id'].endswith(':CP01_R2_PROPERTY') for x in v['stage']['choices'])
        await call(c,h,'/v201/tale/choice',{'revision':v['revision'],'operation':str(uuid.uuid4()),'action':"side164:"+fate201.STORY+':P01:CP01_R2_PROPERTY'},expect=409)
        assert ledger(await state(ss,cid))=={item['id']:'lost'}
        # A later, newly captured UUID can come back without resurrecting the old tombstone.
        v,_=await choose(c,h,v,'CP01_D')
        await add_items(ss,cid,[('knotted_cudgel',1,ItemCategory.WEAPON,'MAIN_HAND')])
        mid=await state(ss,cid);other=next(row['id'] for row in mid['rows'] if row['id']!=item['id'])
        await leave_without_gear(c,h);v=await property_start(c,h);v,_=await choose(c,h,v,'CR01_A');v,_=await choose(c,h,v,'CR02_A')
        assert ledger(await state(ss,cid))=={item['id']:'lost',other:'returned'}
