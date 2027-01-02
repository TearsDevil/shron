"""Directed synthetic PG/API proof for only the additional ambient Graveyard type.
Do not count deterministic route fixture as a naturally rolled encounter.
"""
import pytest
from app.core.config import settings
from app.domains.world import expedition
from app.domains.combat import release702c
from .test_package5_integration import test_client, fresh_hut_per_test
from .test_mire060 import make_hero, game_view, ok, command

@pytest.mark.asyncio
@pytest.mark.parametrize('admit', [False, True])
async def test_graveyard_fresh_gate_and_drain(test_client, fresh_hut_per_test, monkeypatch, admit):
    client, sessions = test_client
    monkeypatch.setattr(settings,'app_env','development')
    monkeypatch.setattr(settings,'bot_token','123456:TEST_BOT_TOKEN')
    monkeypatch.setattr(settings,'secret_key','synthetic-702c-only-test-secret-safe-scope')
    _, headers = await make_hero(client,sessions,roads=8,hp=100)
    monkeypatch.setattr(settings,'app_env','production')
    for flag in ('enable_card663_release','enable_card560_ambient','enable_card702_retained'):
        monkeypatch.setattr(settings,flag,True)
    monkeypatch.setattr(settings,'enable_card702_graveyard',admit)
    monkeypatch.setattr(expedition.saga,'offer',lambda *a,**kw:[])
    monkeypatch.setattr(expedition.progression222,'trace_event',lambda *a,**kw:None)
    state=await game_view(client,headers)
    state=await ok(client,headers,state,'depart:road:2:0')
    # Genuine path ingress and random event resolver (only probability fixed).
    monkeypatch.setattr(expedition.random,'random',lambda:0)
    state=await ok(client,headers,state,'path:2')
    edge=state['edge']
    if not admit:
        assert not edge.get('card431') and edge['enemy']==14
        state=await ok(client,headers,state,'retreat')
        assert not state['edge'].get('card431')
        return
    battle=edge['card431']
    assert 'Погостные упыри'==battle['enemyName'] and battle['enemyMaxHealth']==14
    assert len(battle['hand'])==5
    # Disable new admission: the existing pinned battle remains usable.
    monkeypatch.setattr(settings,'enable_card702_graveyard',False)
    monkeypatch.setattr(settings,'enable_card702_retained',False)
    same=await game_view(client,headers)
    assert same['edge']['card431']['hand']==battle['hand']
    previous=state['revision']
    state=await ok(client,headers,same,'card431:end')
    assert len(state['edge']['card431']['hand'])==5
    replay=await command(client,headers,previous,'card431:end')
    assert replay.status_code==200 and replay.json()['revision']==state['revision']
    state=await ok(client,headers,state,'card431:retreat')
    assert not state['edge'].get('card431')

@pytest.mark.asyncio
@pytest.mark.parametrize('defeat', [False, True])
async def test_graveyard_native_terminal_receipts(test_client, fresh_hut_per_test, monkeypatch, defeat):
    from copy import deepcopy
    from sqlalchemy import text
    from app.models.game import Character, User
    from app.domains.world import life153, survival
    from app.domains.combat import road431
    from .test_package5_integration import _build_signed_init_data
    from .test_mire060 import items_by_code

    client,sessions=test_client
    token='123456:TEST_BOT_TOKEN'
    monkeypatch.setattr(settings,'app_env','development')
    monkeypatch.setattr(settings,'bot_token',token)
    monkeypatch.setattr(settings,'secret_key','synthetic-702c-only-test-secret-safe-scope')
    cid,headers=await make_hero(client,sessions,roads=8,hp=100)
    async with sessions() as db:
        ch=await db.get(Character,cid)
        user=await db.get(User,ch.user_id)
        tg_id=user.tg_id
    monkeypatch.setattr(settings,'app_env','production')
    signed=await client.post('/auth/telegram',json={'init_data':_build_signed_init_data(tg_id,'QA702C',token)})
    assert signed.status_code==200,signed.text
    assert signed.json()['snapshot']['me']['id']==str(cid)
    headers={'Authorization':'Bearer '+signed.json()['access_token']}
    for flag in ('enable_card663_release','enable_card560_ambient','enable_card702_retained','enable_card702_graveyard','five_sparks153_enabled','enable_fate201'):
        monkeypatch.setattr(settings,flag,True)
    monkeypatch.setattr(expedition.saga,'offer',lambda *a,**kw:[])
    monkeypatch.setattr(expedition.progression222,'trace_event',lambda *a,**kw:None)
    state=await ok(client,headers,await game_view(client,headers),'depart:road:2:0')
    # Directed starting injury and old journey bag only, no pre-set terminal outcome.
    # Loss roll is a deterministic real normal-death branch, not a probability change.
    async with sessions() as db:
        ch=await db.get(Character,cid)
        raw=deepcopy(ch.narrative)
        survival.add_material(raw['edge'],'dry_branch',10)
        ch.narrative=raw
        ch.hp=1 if defeat else ch.max_hp
        await db.commit()
    counts=await items_by_code(sessions,cid)
    monkeypatch.setattr(expedition.random,'random',lambda:0)
    monkeypatch.setattr(road431.secrets,'randbits',lambda n:39)
    if defeat:monkeypatch.setattr(life153,'randbelow',lambda n:0)
    state=await ok(client,headers,state,'path:2')
    assert state['edge']['card431']['rulesVersion']=='702-retained-5x3-v1'
    for flag in ('enable_card702_graveyard','enable_card702_retained'):
        monkeypatch.setattr(settings,flag,False)
    for _ in range(40):
        card=state.get('edge',{}).get('card431') if state.get('edge') else None
        if not card:break
        def dmg(row):return next((x.get('value',0) for x in row.get('preview',[]) if x['label']=='Урон'),0)
        legal=[r for r in card['hand'] if r['enabled']]
        attack=max(legal,key=dmg) if legal else None
        # At full HP ordinary play; if no attack available, spend a legal card
        # to free a slot, otherwise end. Defeat fixture deliberately waits.
        action='card431:play:'+attack['id'] if attack and not defeat else 'card431:end'
        last=state['revision']
        state=await ok(client,headers,state,action)
    assert not (state.get('edge') or {}).get('card431')
    replay=await command(client,headers,last,action)
    assert replay.status_code in (200,409)
    observed=await game_view(client,headers)
    assert observed['revision']==state['revision']
    async with sessions() as db:
        ch=await db.get(Character,cid)
        raw=deepcopy(ch.narrative)
        grants=(await db.execute(text("SELECT grant_key,amount FROM public.shron_fate201_grant WHERE character_id=:c AND grant_key LIKE '203:enemy:road:%'"),{'c':cid})).all()
        if defeat:
            assert ch.hp==1 and raw['sparks153']['sparks']==4
            summary=raw['return_summary']
            assert summary['defeated'] and summary['lifeOutcome153']['lost_spark']
            assert summary['lifeOutcome153']['loss_percent']==20
            assert summary['lifeOutcome153']['loot'][0]['quantity']==2
            assert not grants and raw['card456Receipt']['outcome']=='loss'
            assert raw['card456Receipt']['hpAfter']==0
        else:
            assert ch.hp>0 and raw.get('sparks153',{}).get('sparks',5)==5
            assert len(grants)==1 and grants[0][0]=='203:enemy:road:REG_045_ABANDONED_GRAVEYARD'
            assert raw['card456Receipt']['xp']>0 and raw['card456Receipt']['outcome']=='win'
            assert raw['card456Receipt']['hpAfter']==ch.hp and raw['card456Receipt']['enemyAfter']==0
            assert raw['edge']['bag']['dry_branch']['qty']==10 and raw['edge']['encounter'].startswith('EVT_045_')
    next_counts=await items_by_code(sessions,cid)
    # No ambient combat loot grants; loss returns surviving old bag exactly once.
    assert next_counts['dry_branch']==counts['dry_branch']+(8 if defeat else 0)
