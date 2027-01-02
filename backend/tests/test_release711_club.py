"""Closed exact crafted spiked club pilot, actual isolated PG/API transactions.

Starting resident, materials and unlocked bench/recipe are explicit directed
fixtures; crafting/equip/route/battle/reward are real endpoints. Encounter and
craft seeds are held for reproducibility, never force a terminal outcome.
"""
from copy import deepcopy
from pathlib import Path
from uuid import UUID
import pytest
from sqlalchemy import select, text
from app.core.config import settings
from app.domains.world import expedition
from app.domains.combat import gear631, gear663, release560, road431
from app.domains.crafting import mastery, service
from app.models.game import Character, HutRoom, Item, User, ItemCategory
from .test_package5_integration import test_client, fresh_hut_per_test, _build_signed_init_data
from .test_mire060 import make_hero, game_view, ok, command


@pytest.mark.asyncio
@pytest.mark.parametrize('mode,rng',[('off',0),('win',0),('retreat',15)])
async def test_actual_club_craft_and_blackwoods(test_client,fresh_hut_per_test,monkeypatch,mode,rng):
    client,sessions=test_client
    token='123456:TEST_BOT_TOKEN'
    monkeypatch.setattr(settings,'app_env','development')
    monkeypatch.setattr(settings,'bot_token',token)
    monkeypatch.setattr(settings,'secret_key','synthetic-711-only-test-secret-safe-scope')
    cid,headers=await make_hero(client,sessions,roads=8,hp=100)
    material_ids={}
    async with sessions() as db:
        ch=await db.get(Character,cid)
        user=await db.get(User,ch.user_id);tg_id=user.tg_id
        ch.unlocked_recipes=['spiked_club']
        if mode=='retreat':ch.skills={**(ch.skills or {}),'crafting':{'level':6}}
        room=await db.scalar(select(HutRoom).where(HutRoom.hut_id==ch.hut_id,HutRoom.room_code=='cellar_1'))
        room.is_unlocked=True
        room.stations={'workbench':2}
        for material in ('dry_branch','rawhide_strap','forged_spike'):
            item=await db.scalar(select(Item).where(Item.owner_char_id==cid,Item.template_code==material))
            if item is None:
                item=Item(owner_char_id=cid,hut_id=ch.hut_id,category=ItemCategory.RESOURCE,template_code=material,quantity=1)
                db.add(item);await db.flush()
            item.quantity=1
            material_ids[material]=str(item.id)
        await db.commit()
    with monkeypatch.context() as local:
        local.setattr(service.random,'randint',lambda *args:rng)
        local.setattr(service.random,'uniform',lambda *args:1.0)
        book=(await client.get('/crafting/book',headers=headers)).json()
        crafted=await client.post('/crafting/craft',headers=headers,json={
            'base_item_id':material_ids['dry_branch'],'binding_item_id':material_ids['rawhide_strap'],
            'working_part_item_id':material_ids['forged_spike'],'version':book['inventory_version']})
        assert crafted.status_code==200,crafted.text
    result=crafted.json()['result']['item']
    uid=UUID(result['id'])
    assert result['template_code']=='spiked_club'
    res=await client.post('/crafting/equip',headers=headers,json={'item_id':str(uid),'equip':True})
    assert res.status_code==200,res.text
    async with sessions() as db:
        row=await db.get(Item,uid); wear=row.durability
        assert row.equipped_slot=='MAIN_HAND'
        assert row.rarity.value==('FINE' if mode=='retreat' else 'COMMON')
        assert [x['code'] for x in row.genetics['perks']]==['splinter_bite']
        for material in material_ids.values():assert await db.get(Item,UUID(material)) is None
        assert gear631.quote(row) is None
        q=gear631.quote(row,extension711=True)
        assert q and q['attackActual']==round(mastery.benefits([row])[0]*45)
        assert q['attackActual']>q['attackBase']==4
        # A foreign inherited modifier is not a valid quote.
        saved=deepcopy(row.genetics)
        row.genetics={**saved,'perks':[{'code':'rust_sting','modifiers':{'armor_pierce_pct':.99}}]}
        assert gear631.quote(row,extension711=True) is None
        row.genetics=saved
        await db.rollback()
    monkeypatch.setattr(settings,'app_env','production')
    signed=await client.post('/auth/telegram',json={'init_data':_build_signed_init_data(tg_id,'QA711',token)})
    assert signed.status_code==200,signed.text
    headers={'Authorization':'Bearer '+signed.json()['access_token']}
    for flag in ('enable_card663_release','enable_card560_ambient','enable_card702_retained','five_sparks153_enabled','enable_fate201'):
        monkeypatch.setattr(settings,flag,True)
    monkeypatch.setattr(settings,'enable_card711_spiked_club',mode!='off')
    monkeypatch.setattr(expedition.saga,'offer',lambda *a,**kw:[])
    monkeypatch.setattr(expedition.progression222,'trace_event',lambda *a,**kw:None)
    health=(await client.get('/health')).json()
    assert health['card711SpikedClub']==(mode!='off')
    async with sessions() as db:
        count_sql=Path(__file__).resolve().parents[2].joinpath('ops/shron711_spiked_club_rollback_preflight.sql').read_text().split('BEGIN TRANSACTION READ ONLY;')[1].split('COMMIT;')[0].strip()
        count_before=await db.scalar(text(count_sql))
    state=await ok(client,headers,await game_view(client,headers),'depart:road:0:0')
    monkeypatch.setattr(expedition.random,'random',lambda:0)
    monkeypatch.setattr(road431.secrets,'randbits',lambda n:39)
    state=await ok(client,headers,state,'path:0')
    if mode=='off':
        assert state['edge']['enemy']==10 and not state['edge'].get('card431')
        # Turning ON never migrates an existing classic encounter.
        monkeypatch.setattr(settings,'enable_card711_spiked_club',True)
        assert not (await game_view(client,headers))['edge'].get('card431')
        await ok(client,headers,state,'retreat')
        async with sessions() as db:assert await db.scalar(text(count_sql))==count_before
        return
    assert len(state['edge']['card431']['hand'])==5
    assert state['edge']['card431']['rulesVersion']=='702-retained-5x3-v1'
    async with sessions() as db:
        ch=await db.get(Character,cid)
        pin=deepcopy(ch.narrative['edge'][road431.KEY])
        assert pin[release560.KEY]==gear663.VERSION711 and release560.valid(pin)
        assert await db.scalar(text(count_sql))==count_before+1
        assert pin['battle']['six439'][gear663.KEY]['rows']['weapon']['uuid']==str(uid)
        corrupt={**pin,release560.KEY:gear663.VERSION}
        assert not release560.valid(corrupt)
        assert not release560.valid({**pin,'region':'REG_045_ROTTEN_MIRE'})
    # Existing/versioned pin drains even OFF; snapshots must never alter.
    monkeypatch.setattr(settings,'enable_card711_spiked_club',False)
    assert (await client.get('/health')).json()['card711SpikedClub'] is False
    previous=await game_view(client,headers)
    assert previous['edge']['card431']['hand']==state['edge']['card431']['hand']
    state=previous
    if mode=='retreat':
        state=await ok(client,headers,state,'card431:retreat')
        assert not state['edge'].get('card431')
        async with sessions() as db:
            assert (await db.get(Item,uid)).durability==wear
            assert await db.scalar(text(count_sql))==count_before
        return
    action=last=None; committed_wear=0
    for _ in range(40):
        card=state['edge'].get('card431')
        if not card:break
        assert len(card['hand'])<=5
        def dmg(c):return next((x.get('value',0) or 0 for x in c.get('preview',[]) if x['label']=='Урон'),0)
        legal=[r for r in card['hand'] if r['enabled']]
        attack=max(legal,key=dmg) if legal else None
        action='card431:play:'+attack['id'] if attack else 'card431:end'
        last=state['revision']
        state=await ok(client,headers,state,action)
        async with sessions() as db:
            ch=await db.get(Character,cid);receipt=ch.narrative['card456Receipt']
            committed_wear+=receipt['debits']['weaponWear']
            if attack and dmg(attack):assert receipt['enemyBefore']-receipt['enemyAfter']==min(dmg(attack),receipt['enemyBefore'])
            if receipt['debits']['weaponWear']:assert receipt['sourceUUID']==str(uid)
        retry=await command(client,headers,last,action)
        assert retry.status_code in (200,409)
        assert (await game_view(client,headers))['revision']==state['revision']
    assert not state['edge'].get('card431') and state['edge'].get('enemy',0)==0
    async with sessions() as db:
        ch=await db.get(Character,cid);row=await db.get(Item,uid)
        assert row.durability==wear-committed_wear and committed_wear>0
        assert ch.narrative['card456Receipt']['outcome']=='win'
        assert await db.scalar(text(count_sql))==count_before
        grants=(await db.execute(text("SELECT grant_key,amount FROM public.shron_fate201_grant WHERE character_id=:c AND grant_key LIKE '203:enemy:road:%'"),{'c':cid})).all()
        assert len(grants)==1 and grants[0][0]=='203:enemy:road:REG_045_BLACKWOODS'
