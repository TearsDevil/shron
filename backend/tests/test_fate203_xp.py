"""Directed 203 authority, cumulative XP and native action transport tests.
No external data. DB test uses existing fixture with exact local named DB.
"""
import asyncio

import pytest
from sqlalchemy import select,text
from app.core.config import settings
from app.domains.world import fate201, fate199, xp203, adventure164, saga
from app.domains.world.coop156_content import catalogue
from app.models.game import Character,HutRoom,Item,ItemCategory
from .test_package5_integration import test_client
from .test_ridge067_integration import isolated, test_old_saves_reach_ridge_once as ridge_route
from .test_hunt087 import local, actor, get, go, send, hunt_response
from .test_mire060 import make_hero


def activate(mp):
    mp.setattr(settings,"enable_fate201",True)
    mp.setattr(settings,"fate201_secret","203-private-directed-test-no-real-db"*2)
    mp.setattr(settings,"fate203_progression","moderate")


def test_catalogue_quality_and_tempo():
    ids={e for s in catalogue().values() for e in s['endings']}
    assert len(ids)==132 and (xp203.COOP_FULL|xp203.COOP_PARTIAL)<=ids
    assert not xp203.COOP_FULL&xp203.COOP_PARTIAL
    assert (xp203.SAGA_FULL|xp203.SAGA_PARTIAL)<=set(saga.endings) and not xp203.SAGA_FULL&xp203.SAGA_PARTIAL
    assert xp203.coop_quality('END_HEAVY_SILENCE') is None
    assert xp203.coop_quality('END_SAFE_PASSAGE') is None
    assert xp203.saga_quality('END_045_08_WALKER_REJECTED') is None
    for e in ['fatal','captured_fatal','cursed_fatal','costly_failure','ambiguous']:
        assert xp203.road_quality({'outcome_type':e}) is None
    assert all(xp203.road_quality({'id':e,'outcome_type':'bittersweet'}) is None for e in xp203.ROAD_ZERO)
    assert xp203.amount(100,mode='slow')==65 and xp203.amount(100,mode='moderate')==100 and xp203.amount(100,mode='intensive')==150
    assert fate199.THRESHOLDS[-1]==24500 and fate199.level_for(24500)==50


@pytest.mark.asyncio
async def test_atomic_grants_lifetime_repeat_caps_and_disable(isolated,monkeypatch):
    activate(monkeypatch);client,ss=isolated
    cid,header=await make_hero(client,ss)
    async def profile():
        r=await client.get('/v201/character',headers=header)
        assert r.status_code==200,r.text
        return r.json()['xp']
    assert await profile()==0 # Existing verified prologue credit does not make up XP.
    async def award(kind,ident,*,commit=True,**kw):
        async with ss() as db:
            char=await db.get(Character,cid,with_for_update=True,populate_existing=True)
            result=await xp203.award(db,char,kind,ident,**kw)
            if commit:await db.commit()
            else:await db.rollback()
            return result
    assert await award('chapter','rollback',commit=False)==100
    assert await profile()==0
    assert await award('chapter','rollback')==100
    # Simultaneous members of the same ledger actor must be serialized by row lock.
    assert sorted(await asyncio.gather(award('chapter','mire'),award('chapter','mire')))==[0,100]
    assert await award('hunt','bog_wraith',day=7)==41
    for _ in range(10):assert await award('hunt','bog_wraith',day=7)==0
    assert await award('hunt','mavka',day=7)==25 # new species, no second daily bonus
    assert await award('hunt','bog_wraith',day=8)==16
    assert await award('adventure','ADV_X',quality='partial',day=8)==40
    assert await award('adventure','ADV_X',quality='partial',day=8)==0
    assert await award('adventure','ADV_X',quality='full',day=8)==35
    assert await award('adventure','ADV_X',quality='partial',day=9)==5
    assert await award('craft','knotted_cudgel')==12
    monkeypatch.setattr(settings,'fate203_progression','intensive')
    assert await award('craft','knotted_cudgel')==0 # no repricing prior claim
    assert await award('craft','new-recipe')==18
    assert await award('rescue','onisim')==45
    assert await award('cleanse','mirror_flesh')==45
    assert await award('cleanse','mirror_flesh')==0
    total=100+100+41+25+16+40+35+5+12+18+45+45
    assert await profile()==total
    async with ss() as db:
        char=await db.get(Character,cid,with_for_update=True)
        assert await fate201.grant_once(db,char,'legacy:201',7)==7
        await db.commit()
    assert await profile()==total+7
    monkeypatch.setattr(settings,'enable_fate201',False)
    assert await award('boss','no-new-grant')==0
    async with ss() as db:
        char=await db.get(Character,cid)
        assert fate201.profile(char)['xp']==total+7
        rows=(await db.execute(text('SELECT grant_key,amount FROM shron_fate201_grant WHERE character_id=:c'),dict(c=cid))).all()
        assert sum(r[1] for r in rows)==total+7
        assert all(r[1]>0 for r in rows)


@pytest.mark.asyncio
async def test_real_hunt_victory_and_delayed_replay(local,monkeypatch):
    activate(monkeypatch);client,ss=local
    cid,h=await actor(client,ss)
    monkeypatch.setattr(xp203,'game_day',lambda:200)
    async def profile():
        r=await client.get('/v201/character',headers=h);assert r.status_code==200,r.text
        return r.json()['xp']
    assert await profile()==0
    v=await go(client,h,await get(client,h),'start',enemyId='bog_wraith')
    assert await profile()==0
    v=await go(client,h,v,'abort');assert await profile()==0
    v=await go(client,h,v,'dismiss');assert await profile()==0
    v=await go(client,h,v,'start',enemyId='bog_wraith');v=await go(client,h,v,'ambush')
    for _ in range(25):
        if v['status']!='active':break
        prev=v;action=hunt_response(v,'bog_wraith');v=await go(client,h,v,action)
    assert v['status']=='victory'
    assert await profile()==41
    monkeypatch.setattr(xp203,'game_day',lambda:201)
    rs=await asyncio.gather(send(client,h,prev,action),send(client,h,prev,action))
    assert all(r.status_code==200 and not r.json()['applied'] for r in rs)
    assert await profile()==41
    await go(client,h,v,'dismiss')
    assert await profile()==41
    async with ss() as db:
        rows=dict((await db.execute(text('SELECT grant_key,amount FROM shron_fate201_grant WHERE character_id=:c'),dict(c=cid))).all())
    assert rows=={'203:hunt:bog_wraith':25,'203:repeat:hunt:200':16}


@pytest.mark.asyncio
async def test_native_ridge_chapter_and_boss_once(isolated,monkeypatch):
    activate(monkeypatch);client,ss=isolated
    async with ss() as db:
        before=set((await db.scalars(select(Character.id))).all())
    # Full actual existing signed development route, first retreat, two craft
    # recipes, native victory, then two simultaneous report requests.
    await ridge_route(isolated,'restore',False,'ridge_high')
    async with ss() as db:
        chars=(await db.scalars(select(Character).where(Character.id.not_in(before)))).all()
        assert len(chars)==1
        char=chars[0]
        rows=dict((await db.execute(text('SELECT grant_key,amount FROM shron_fate201_grant WHERE character_id=:c'),dict(c=char.id))).all())
        assert rows['203:chapter:ridge']==100 and rows['203:boss:deaf_bellringer']==85
        assert rows['203:craft:ridge_trail_marker']==12
        assert any(k.startswith('203:craft:') and k!='203:craft:ridge_trail_marker' for k in rows)
        assert fate201.profile(char)['xp']==sum(rows.values())
        # Seeded old previous chapter is not fabricated as XP.
        assert '203:chapter:mire' not in rows


@pytest.mark.asyncio
async def test_real_provisions_repeat_not_xp_farm(isolated,monkeypatch):
    activate(monkeypatch);client,ss=isolated
    cid,h=await make_hero(client,ss)
    async with ss() as db:
        char=await db.get(Character,cid)
        room=await db.scalar(select(HutRoom).where(HutRoom.hut_id==char.hut_id,HutRoom.room_code=='cellar_1'))
        room.is_unlocked=True;room.stations={'workbench':1}
        db.add(Item(owner_char_id=cid,hut_id=char.hut_id,category=ItemCategory.RESOURCE,template_code='rags',quantity=8))
        await db.commit()
    async def craft():
        book=await client.get('/crafting/book',headers=h);assert book.status_code==200,book.text
        return await client.post('/crafting/provisions',headers=h,json={'recipe_id':'washed_rag_wrap','version':book.json()['inventory_version']})
    for _ in range(2):
        r=await craft();assert r.status_code==200,r.text
    p=await client.get('/v201/character',headers=h);assert p.json()['xp']==12,p.text
    async with ss() as db:
        assert await db.scalar(text("SELECT count(*) FROM shron_fate201_grant WHERE character_id=:c"),dict(c=cid))==1
        assert await db.scalar(text("SELECT sum(quantity) FROM items WHERE owner_char_id=:c AND template_code='rags'"),dict(c=cid))==4


@pytest.mark.asyncio
@pytest.mark.parametrize('ending,expected',[('END_164_13_J',75),('END_164_13_S',0),('END_164_13_D',0)])
async def test_real_road_ending_xp_and_fatal_zero(isolated,monkeypatch,ending,expected):
    from .test_adventure164 import get_story,make,follow,possible_paths
    activate(monkeypatch);client,ss=isolated
    monkeypatch.setattr(settings,'enable_adventure164',True)
    monkeypatch.setattr(settings,'five_sparks153_enabled',True)
    monkeypatch.setattr(settings,'enable_equipment160',True)
    monkeypatch.setattr(adventure164,'encounter_roll',lambda *_:0)
    monkeypatch.setattr(xp203,'game_day',lambda:220)
    story=get_story('ADV_164_13_THAW')
    cid,h,v=await make(client,ss,story,sparks=2)
    path=next(possible_paths(story,lambda _,c:c['ending_id']==ending))
    v=await follow(client,h,v,story,path,concur_last=True)
    receipt=(v.get('edge') or v.get('returnSummary'))['decisionResult163']
    assert receipt['endingId']==ending
    xp=[d for d in receipt['changes'] if d['kind']=='xp' and d['name']=='Опыт героя']
    assert (xp[0]['delta'] if xp else 0)==expected
    async with ss() as db:
        char=await db.get(Character,cid)
        assert fate201.profile(char)['xp']==expected
        assert (await db.scalar(text('SELECT count(*) FROM shron_fate201_grant WHERE character_id=:c'),dict(c=cid)))==(3 if expected else 0)
    if ending.endswith('_D'):assert v['sparks153']['sparks']==1
    if ending.endswith('_J'):assert v['sparks153']['sparks']==3


@pytest.mark.asyncio
async def test_real_coop_only_actual_completion_for_both(isolated,monkeypatch):
    from app.domains.world import coop156
    from app.ws.manager import ws_manager
    from .test_coop156_integration import BackSocket
    activate(monkeypatch);client,ss=isolated
    story=catalogue()['COOP_UN_01']
    monkeypatch.setattr(coop156,'stories',lambda:{story['id']:story})
    monkeypatch.setattr(settings,'enable_coop157',False)
    monkeypatch.setattr(xp203,'game_day',lambda:230)
    clock=[1800000000];monkeypatch.setattr(coop156,'clock',lambda:clock[0])
    rows=[await make_hero(client,ss) for _ in range(2)]
    sockets=[]
    async with ss() as db:
        # Synthetic pioneers of the same isolated hut, actual native entry
        # requirements and day/region checked by the real invite/choice commands.
        chars=[await db.get(Character,row[0]) for row in rows]
        if chars[0].hut_id!=chars[1].hut_id:
            chars[1].hut_id=chars[0].hut_id
            for it in (await db.scalars(select(Item).where(Item.owner_char_id==chars[1].id))).all():it.hut_id=chars[0].hut_id
        for char in chars:
            char.narrative={**char.narrative,'edge':{'area':'overgrown_edge'}}
            sock=BackSocket();sid=await ws_manager.connect(char.hut_id,char.id,sock)
            sockets.append((char.hut_id,char.id,sid))
        await db.commit()
    async def invite():
        r=await client.post('/coop156/invite',headers=rows[0][1],json={'targetId':str(rows[1][0]),'regionId':'overgrown_edge'});assert r.status_code==200,r.text
        return r.json()['session']['id']
    async def send_(idx,id_,stage,action,choice=None):
        body=dict(sessionId=id_,stage=stage,action=action)
        if choice:body['choice']=choice
        return await client.post('/coop156/command',headers=rows[idx][1],json=body)
    async def balances():
        async with ss() as db:return [fate201.profile(await db.get(Character,id_))['xp'] for id_,_ in rows]
    try:
        sid=await invite();r=await send_(1,sid,0,'decline');assert r.status_code==200,r.text
        assert await balances()==[0,0]
        clock[0]+=61;sid=await invite();r=await send_(1,sid,0,'accept');assert r.status_code==200,r.text
        assert await balances()==[0,0]
        pairs=[('show_ruts','read_note'),('agree_right','back_partner'),('keep_pace','share_coal')]
        for stage,pair in enumerate(pairs):
            r=await asyncio.gather(*(send_(i,sid,stage,'choose',choice) for i,choice in enumerate(pair)))
            assert all(x.status_code==200 for x in r),[x.text for x in r]
            if stage<2:assert await balances()==[0,0]
        assert await balances()==[60,60]
        monkeypatch.setattr(xp203,'game_day',lambda:231)
        r=await send_(1,sid,2,'choose',pairs[-1][1]);assert r.status_code==200,r.text
        assert await balances()==[60,60]
    finally:
        for hut,who,sid_ in sockets:await ws_manager.close_session(hut,who,sid_)


@pytest.mark.asyncio
async def test_real_floor_open_one_actor_not_reentry(isolated,monkeypatch):
    from .test_floor194 import seed,walk
    from .test_floor172 import command,read
    activate(monkeypatch);client,ss=isolated
    for flag in ('enable_floor172','enable_grave173','enable_floor174','enable_memory175','enable_floor176','enable_starosta177','enable_shrine178','enable_leshy179','enable_leshy179_art_ready','enable_rune193','enable_floor194','enable_floor194_charge'):
        monkeypatch.setattr(settings,flag,True)
    _,players=await seed(client,ss,'credit')
    a,b=players[:2];sa,sb=await read(client,a[1]),await read(client,b[1])
    rs=await asyncio.gather(*(command(client,p[1],s,'floor194:open:credit',floorQuote=s['sanctum194']['quote']) for p,s in [(a,sa),(b,sb)]))
    assert all(r.status_code==200 for r in rs),[r.text for r in rs]
    async def balances():
        async with ss() as db:return [fate201.profile(await db.get(Character,p[0]))['xp'] for p in (a,b)]
    before=await balances();assert sorted(before)==[0,45]
    for p,s in [(a,sa),(b,sb)]:
        s=await read(client,p[1]);s=await walk(client,ss,p,s,'down5')
        s=await walk(client,ss,p,s,'up5')
    assert await balances()==before
