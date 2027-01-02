"""Directed isolated native 045 admission/settlement for four new region gates."""
from copy import deepcopy
import pytest
from sqlalchemy import text
from app.core.config import settings
from app.core.game_data import game_data_manager
from app.domains.world import expedition, life153, survival, tikhovodie268_region
from app.domains.combat import release702e, release560, road431, gear631
from app.models.game import Character, User, Item, ItemCategory, ItemRarity
from .test_package5_integration import test_client, fresh_hut_per_test, _build_signed_init_data
from .test_mire060 import make_hero, game_view, ok, command, items_by_code

@pytest.mark.parametrize('region',list(release702e.SPECS))
def test_exact_region_catalogue_and_scope(monkeypatch,region):
    spec=release702e.SPECS[region]
    actual=next(r for r in expedition.regions if r['id']==region)
    assert actual['tier']==spec[1] and actual['enemy'].lower()==spec[3].lower()
    # No generic prefix workaround: every accepted event has actual same region.
    prefix=release702e.allowed_prefix(region,spec[2])
    events=[x for x in expedition.events.values() if x['region_id']==region]
    assert events and any(x['id'].startswith(prefix) for x in events)
    for flag in release702e.FLAGS.values():monkeypatch.setattr(settings,flag,False)
    monkeypatch.setattr(settings,'enable_card702_retained',True)
    monkeypatch.setattr(settings,release702e.FLAGS[region],True)
    eid=next(x['id'] for x in events if x['id'].startswith(prefix))
    edge={'encounter':eid,'visited':[eid],'foe':release702e.ENEMY[region][1]}
    assert release560.spec_for(edge,actual)==spec
    for marker in ('wolf341',road431.KEY):
        assert release560.spec_for({**edge,marker:True},actual) is None
    assert release560.spec_for({**edge,'encounter':'ADV_268_TIKHOVODIE','visited':['ADV_268_TIKHOVODIE']},actual) is None
    assert all(release702e.enabled(r)==(r==region) for r in release702e.FLAGS)
    if region==tikhovodie268_region.REGION:
        assert not release702e.city_admitted({},edge,region)
        assert release702e.city_admitted({tikhovodie268_region.KEY:{'unlocked':True}},{**edge,tikhovodie268_region.PIN:True},region)

@pytest.mark.asyncio
@pytest.mark.parametrize('region',list(release702e.SPECS))
@pytest.mark.parametrize('outcome',['off','win','loss'])
async def test_region_native_terminal(test_client,fresh_hut_per_test,monkeypatch,region,outcome):
    client,sessions=test_client
    token='123456:TEST_BOT_TOKEN'
    monkeypatch.setattr(settings,'app_env','development')
    monkeypatch.setattr(settings,'bot_token',token)
    monkeypatch.setattr(settings,'secret_key','synthetic-702e-only-test-secret-safe-scope')
    cid,headers=await make_hero(client,sessions,roads=8,hp=100)
    owned={}
    # Canonical existing legacy-quality item fixtures. No fake expedition progress
    # advertised as natural; exact UUID and wear must persist across settlement.
    async with sessions() as db:
        ch=await db.get(Character,cid)
        user=await db.get(User,ch.user_id);tg_id=user.tg_id
        for code,cat,slot in [('hunter_spear',ItemCategory.WEAPON,'MAIN_HAND'),('hide_coat',ItemCategory.ARMOR,'BODY')]:
            recipe=game_data_manager.current.recipes_riddles.recipes[code]
            item=Item(owner_char_id=cid,hut_id=ch.hut_id,category=cat,equipped_slot=slot,template_code=code,rarity=ItemRarity.COMMON,quality_score=50,durability=recipe.base_durability,max_durability=recipe.base_durability,quantity=1,genetics={'stats':dict(recipe.base_stats)})
            db.add(item);await db.flush();assert gear631.quote(item);owned[code]=item.id
        raw=deepcopy(ch.narrative)
        if region=='REG_045_SHATTERED_IDOL_SHRINE':
            raw['road_flags']=['FLAG_045_MEZHA_CLUE_FOUND']
        ch.narrative=raw
        await db.commit()
    monkeypatch.setattr(settings,'app_env','production')
    signed=await client.post('/auth/telegram',json={'init_data':_build_signed_init_data(tg_id,'QA702E',token)})
    assert signed.status_code==200,signed.text
    headers={'Authorization':'Bearer '+signed.json()['access_token']}
    for flag in ('enable_card663_release','enable_card560_ambient','enable_card702_retained','five_sparks153_enabled','enable_fate201','enable_tikhovodie268'):
        monkeypatch.setattr(settings,flag,True)
    for flag in release702e.FLAGS.values():monkeypatch.setattr(settings,flag,False)
    monkeypatch.setattr(settings,release702e.FLAGS[region],outcome!='off')
    monkeypatch.setattr(expedition.saga,'offer',lambda *a,**kw:[])
    monkeypatch.setattr(expedition.progression222,'trace_event',lambda *a,**kw:None)
    index=next(i for i,r in enumerate(expedition.regions) if r['id']==region)
    depart=f'depart:road:{index}:0'
    if region==tikhovodie268_region.REGION:
        pre=await game_view(client,headers)
        assert (await command(client,headers,pre['revision'],depart)).status_code==409
        async with sessions() as db:
            ch=await db.get(Character,cid)
            ch.narrative={**ch.narrative,tikhovodie268_region.KEY:{'unlocked':True}}
            await db.commit()
    state=await ok(client,headers,await game_view(client,headers),depart)
    async with sessions() as db:
        ch=await db.get(Character,cid);raw=deepcopy(ch.narrative)
        survival.add_material(raw['edge'],'dry_branch',10);ch.narrative=raw
        ch.hp=1 if outcome=='loss' else ch.max_hp;await db.commit()
        before_gear={code:(await db.get(Item,uid)).durability for code,uid in owned.items()}
    counts=await items_by_code(sessions,cid)
    monkeypatch.setattr(expedition.random,'random',lambda:0)
    monkeypatch.setattr(road431.secrets,'randbits',lambda n:39)
    if outcome=='loss':monkeypatch.setattr(life153,'randbelow',lambda n:0)
    state=await ok(client,headers,state,f'path:{index}')
    if outcome=='off':
        assert not state['edge'].get('card431') and state['edge']['enemy']==release702e.ENEMY[region][1]
        await ok(client,headers,state,'retreat')
        return
    card=state['edge']['card431']
    assert card['rulesVersion']=='702-retained-5x3-v1' and len(card['hand'])==5
    assert card['enemyName']==release702e.SPECS[region][3] and card['enemyMaxHealth']==release702e.ENEMY[region][1]
    assert card['sources']['weapon']['uuid']==str(owned['hunter_spear'])
    # Validate the exact independently pinned region contract under all flags OFF.
    async with sessions() as db:
        ch=await db.get(Character,cid)
        pinned=deepcopy(ch.narrative['edge'][road431.KEY])
    assert release560.valid(pinned)
    for wrong in ({**pinned,release702e.KEY:'unknown'}, {**pinned,'enemyName':'Неверный'}, {**pinned,'encounter':'ADV_268_TIKHOVODIE'}):
        assert not release560.valid(wrong)
    wrong=deepcopy(pinned);wrong['battle']['enemyRules'][1]+=1
    assert not release560.valid(wrong)
    for flag in (release702e.FLAGS[region],'enable_card702_retained'):monkeypatch.setattr(settings,flag,False)
    assert (await game_view(client,headers))['edge']['card431']==card
    for _ in range(60):
        card=(state.get('edge') or {}).get('card431')
        if not card:break
        def damage(row):return next((x.get('value',0) for x in row.get('preview',[]) if x['label']=='Урон'),0)
        legal=[r for r in card['hand'] if r['enabled']]
        attack=max(legal,key=damage) if legal else None
        action='card431:play:'+attack['id'] if attack and outcome=='win' else 'card431:end'
        previous=state['revision'];state=await ok(client,headers,state,action)
    assert not (state.get('edge') or {}).get('card431')
    retry=await command(client,headers,previous,action);assert retry.status_code in (200,409)
    assert (await game_view(client,headers))['revision']==state['revision']
    async with sessions() as db:
        ch=await db.get(Character,cid);raw=deepcopy(ch.narrative)
        grants=(await db.execute(text("SELECT grant_key,amount FROM public.shron_fate201_grant WHERE character_id=:c AND grant_key LIKE '203:enemy:road:%'"),{'c':cid})).all()
        for code,uid in owned.items():
            row=await db.get(Item,uid);assert row.owner_char_id==cid and 0<=row.durability<=before_gear[code]
        if outcome=='loss':
            assert ch.hp==1 and raw['card456Receipt']['hpAfter']==0 and raw['sparks153']['sparks']==4
            summary=raw['return_summary'];assert summary['defeated'] and summary['lifeOutcome153']['lost_spark']
            assert summary['lifeOutcome153']['loss_percent']==20 and summary['lifeOutcome153']['loot'][0]['quantity']==2
            assert not grants and raw['card456Receipt']['outcome']=='loss'
        else:
            assert ch.hp>0 and raw.get('sparks153',{}).get('sparks',5)==5
            assert len(grants)==1 and grants[0][0]=='203:enemy:road:'+region
            assert raw['card456Receipt']['xp']>0 and raw['card456Receipt']['outcome']=='win'
            assert raw['card456Receipt']['hpAfter']==ch.hp and raw['card456Receipt']['enemyAfter']==0
            assert raw['edge']['bag']['dry_branch']['qty']==10 and raw['edge']['encounter'].startswith(release702e.allowed_prefix(region,release702e.SPECS[region][2]))
            assert (await db.get(Item,owned['hunter_spear'])).durability<before_gear['hunter_spear']
    next_counts=await items_by_code(sessions,cid)
    assert next_counts['dry_branch']==counts['dry_branch']+(8 if outcome=='loss' else 0)
