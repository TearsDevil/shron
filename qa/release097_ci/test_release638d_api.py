"""Directed synthetic API/PG city unlock boundary, native debit/replay/drain."""
import pytest
from app.core.config import settings
from app.models.game import Character,Item,ItemCategory
from app.domains.world import expedition,tikhovodie268_region as city,road_difficulty260
from .test_mire060 import make_hero,game_view,command,ok,items_by_code
from .test_package5_integration import test_client,fresh_hut_per_test

@pytest.mark.asyncio
@pytest.mark.usefixtures('fresh_hut_per_test')
async def test_city_native_gate_and_drain(test_client,monkeypatch):
    c,sessions=test_client
    for name,val in [('app_env','development'),('enable_tikhovodie268',True),('enable_depth288',True),('enable_difficulty260',False),('enable_tikhovodie273_art',False),('fate201_secret','synthetic-test-local-only-city-admission-secret')]:monkeypatch.setattr(settings,name,val)
    hero,h=await make_hero(c,sessions,roads=4,arm=True)
    before=await game_view(c,h);assert city.REGION not in {r['id'] for r in before['roads']['regions']}
    assert (await command(c,h,before['revision'],'depart:road:8:0')).status_code==409
    async with sessions() as db:
        ch=await db.get(Character,hero)
        # Directed post-ending fixture only; no claim of natural unlock.
        ch.narrative={**ch.narrative,city.KEY:{'unlocked':True}}
        db.add(Item(owner_char_id=hero,hut_id=ch.hut_id,template_code='rope261',category=ItemCategory.CONSUMABLE,quantity=1))
        await db.commit()
    target=['EVT_268_TIKH_08'];config=expedition.random.choice
    monkeypatch.setattr(expedition.random,'choice',lambda rows:next((x for x in rows if isinstance(x,dict) and x.get('id')==target[0]),None) or config(rows))
    monkeypatch.setattr(expedition.random,'random',lambda:.99)
    monkeypatch.setattr('app.domains.world.difficulty260.stable_d20',lambda *a:20)
    v=await game_view(c,h);v=await ok(c,h,v,'depart:road:8:0');v=await ok(c,h,v,'path:8')
    assert v['edge']['event']['id']==target[0]
    r=await command(c,h,v['revision'],'c1');q=await command(c,h,v['revision'],'c1')
    assert r.status_code==q.status_code==200 and r.json()['revision']==q.json()['revision']==v['revision']+1
    v=r.json();assert v['edge']['bag']['tikh_wax']['qty']==1
    monkeypatch.setattr(settings,'enable_tikhovodie268',False);target[0]='EVT_268_TIKH_01'
    v=await ok(c,h,v,'path:8');assert v['edge']['event']['id']==target[0]
    v=await ok(c,h,v,'c1'+road_difficulty260.PREP_SUFFIX261)
    assert (await items_by_code(sessions,hero))['rope261']==0 and v['edge']['bag']['tikh_iron']['qty']==1
    target[0]='EVT_268_TIKH_03';v=await ok(c,h,v,'path:8');v=await ok(c,h,v,'c1');v=await ok(c,h,v,'home')
    assert await items_by_code(sessions,hero) is not None
    after=await items_by_code(sessions,hero);assert after['tikh_wax']==after['tikh_iron']==after['tikh_alder']==1
    assert city.REGION not in {r['id'] for r in v['roads']['regions']}
    assert (await command(c,h,v['revision'],'depart:road:8:0')).status_code==409
