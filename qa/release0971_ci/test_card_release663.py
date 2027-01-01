"""Synthetic signed production-like runtime, only isolated local PG.
No external data, authorization or host is touched. Admission fixtures are explicit.
"""
import asyncio,time,uuid,random,os
from copy import deepcopy
import pytest
from sqlalchemy import select
from app.core.config import settings
from app.core.game_data import game_data_manager
from app.models.game import Character,User,Item,ItemCategory,ItemRarity
from app.domains.world import fate200
from app.domains.combat import cards483,release560,gear663,gear631,cards389,road456
from .test_package5_integration import test_client,fresh_hut_per_test
from .test_mire060 import make_hero,game_view,ok,command
from .test_prologue217 import auth,BOT

# Only the explicit disposable runner may execute the new suite; ordinary
# all-tests jobs with unrelated DB settings must not run these fixtures.
pytestmark=pytest.mark.skipif(os.getenv("SHRON_CARD663_QA")!="1",reason="Run exact isolated card663 release suite")
@pytest.fixture(autouse=True)
def guarded_disposable_pg():
 from urllib.parse import urlsplit
 url=urlsplit(os.environ["SHRON_TEST_DATABASE_URL"])
 assert url.hostname in ("127.0.0.1","localhost","::1") and 55450<=url.port<=55469 and url.path.startswith("/shron_")

OLD=()

async def hero(c,ss,m,path,*,weapon='knotted_cudgel',wrap=False,other_supply=None,curse=False,spell=None,enabled=True,seed=17,main_tool=None):
 m.setattr(settings,'app_env','development');m.setattr(settings,'bot_token',BOT)
 for f in OLD:m.setattr(settings,f,False)
 for f in ('enable_fate201','five_sparks153_enabled','enable_wisdom266'):m.setattr(settings,f,True)
 m.setattr(settings,'enable_card560_ambient',enabled);m.setattr(settings,'enable_card663_release',enabled)
 for f in ('enable_card586_quality','enable_card603_quality','enable_card631_quality'):m.setattr(settings,f,False)
 cid,_=await make_hero(c,ss,roads=4,arm=bool(weapon),hp=75);wid=None;sid=None;aid=None
 async with ss() as db:
  char=await db.get(Character,cid);uid=(await db.get(User,char.user_id)).tg_id
  if weapon:
   w=await db.scalar(select(Item).where(Item.owner_char_id==cid,Item.equipped_slot=='MAIN_HAND'));w.template_code=weapon;w.quality_score=50;w.rarity=ItemRarity.COMMON;w.genetics={'stats':dict(game_data_manager.current.recipes_riddles.recipes[weapon].base_stats)};w.durability=w.max_durability=35;wid=w.id
   if spell:
    w.genetics={**w.genetics,'incantation090':{'version':fate200.RULES,'binding':str(w.id),'definition_id':spell},'active_skill':spell}
    mat='ash_dust' if spell=='ash_edge' else 'bast';i=Item(owner_char_id=cid,hut_id=char.hut_id,template_code=mat,category=ItemCategory.RESOURCE,quantity=3);db.add(i);await db.flush();sid=i.id
  if main_tool is not None:
   recipe=game_data_manager.current.recipes_riddles.recipes['bone_fishing_rod']
   assert not weapon and recipe.category=='TOOL' and recipe.equipped_slot=='MAIN_HAND'
   tool=Item(owner_char_id=cid,hut_id=char.hut_id,template_code='bone_fishing_rod',category=ItemCategory.TOOL,quantity=1,equipped_slot='MAIN_HAND',durability=main_tool,max_durability=recipe.base_durability,genetics={'stats':dict(recipe.base_stats)})
   db.add(tool);await db.flush();wid=tool.id
  if path==7 or path==4:
   armor=Item(owner_char_id=cid,hut_id=char.hut_id,template_code='hide_coat',category=ItemCategory.ARMOR,quantity=1,equipped_slot='BODY',durability=35,max_durability=35,quality_score=50,rarity=ItemRarity.COMMON,genetics={'stats':dict(game_data_manager.current.recipes_riddles.recipes['hide_coat'].base_stats)});db.add(armor);await db.flush();aid=armor.id
  if wrap or other_supply:
   row=Item(owner_char_id=cid,hut_id=char.hut_id,template_code=other_supply or 'field_wrap',category=ItemCategory.CONSUMABLE,quantity=1,genetics={'stats':{'heal':9,'energy':10}});db.add(row);await db.flush();wrapid=row.id
  else:wrapid=None
  if curse:
   char.narrative={**char.narrative,'fate201Conditions':{'step':0,'curses':{'ash_thirst':{'until_step':30,'until_at':int(time.time())+3600},'rust_breath':{'until_step':30,'until_at':int(time.time())+3600}},'cooldowns':{}}}
  if wrap:
   from app.domains.combat import cards390_sources
   rows=await cards390_sources.load(db,char)
   enemy='ordinary';rules=release560.SPECS['REG_045_BLACKWOODS'][-1]
   desired='spell_force' if spell=='ash_edge' else 'spell_guard' if spell=='knot_guard' else 'band'
   for seed in range(1,100):
    b=cards483.start(char,rows,seed,road=True,enemy=enemy,enemy_hp=10,enemy_rules=rules,magic=False)
    if any(b['cards'][k]==desired for k in b['hand']):break
   else:pytest.fail('no directed opening seed')
  await db.commit()
 m.setattr('app.domains.world.expedition.random.random',lambda:0)
 if path in (0,1,4,7):
  prefix={0:'BW',1:'RM',4:'SM',7:'RR'}[path];original=random.choice
  m.setattr('app.domains.world.expedition.random.choice',lambda seq:next((x for x in seq if isinstance(x,dict) and x.get('id','').startswith(('EVT_045_'+prefix+'_','EVT_045_R1A_'+prefix+'_'))),original(seq)))
 m.setattr('app.domains.combat.road431.secrets.randbits',lambda bits:seed)
 m.setattr(settings,'app_env','production')
 h,me=await auth(c,uid,'Синтетический 560');assert me['id']==str(cid)
 v=await game_view(c,h);v=await ok(c,h,v,f'depart:road:{path}:0')
 return cid,h,v,wid,aid,sid,wrapid

async def receipt(ss,cid):
 async with ss() as db:return deepcopy((await db.get(Character,cid)).narrative['card456Receipt'])


import json
from pathlib import Path
from collections import Counter
from app.models.game import HutRoom
from app.domains.crafting import mastery
from app.domains.world import survival,life153
from .test_mire060 import items_by_code
OUT=Path(__file__).resolve().parents[2]/"qa/663"
async def paid(c,ss,m,high,gear):
 m.setattr(settings,'app_env','development');m.setattr(settings,'bot_token',BOT);m.setattr(settings,'enable_card560_ambient',False);m.setattr(settings,'enable_card603_quality',False);m.setattr(settings,'enable_card631_quality',False);m.setattr(settings,'enable_card663_release',False)
 for f in ('enable_fate201','five_sparks153_enabled'):m.setattr(settings,f,True)
 cid,_=await make_hero(c,ss,roads=4,arm=False,hp=75)
 recipe=game_data_manager.current.recipes_riddles.recipes[gear];materials=[recipe.slots.base,recipe.slots.binding,recipe.slots.working_part];stock0={}
 async with ss() as db:
  ch=await db.get(Character,cid);ch.skills={**(ch.skills or {}),'crafting':{'level':7 if high else 1}};ch.unlocked_recipes=[gear];uid=(await db.get(User,ch.user_id)).tg_id
  room=await db.scalar(select(HutRoom).where(HutRoom.hut_id==ch.hut_id,HutRoom.room_code=='cellar_1'));room.is_unlocked=True;room.stations={**(room.stations or {}),'workbench':3}
  for code in set(materials):db.add(Item(owner_char_id=cid,hut_id=ch.hut_id,template_code=code,category=ItemCategory.RESOURCE,quantity=3))
  if gear!='polearm_pike':
   wr=game_data_manager.current.recipes_riddles.recipes['hunter_spear'];db.add(Item(owner_char_id=cid,hut_id=ch.hut_id,template_code='hunter_spear',category=ItemCategory.WEAPON,equipped_slot='MAIN_HAND',durability=35,max_durability=wr.base_durability,quality_score=50,rarity=ItemRarity.COMMON,genetics={'stats':dict(wr.base_stats)},quantity=1))
  if gear=='polearm_pike':
   coat=game_data_manager.current.recipes_riddles.recipes['hide_coat'];db.add(Item(owner_char_id=cid,hut_id=ch.hut_id,template_code='hide_coat',category=ItemCategory.ARMOR,equipped_slot='BODY',durability=35,max_durability=coat.base_durability,quality_score=50,rarity=ItemRarity.COMMON,genetics={'stats':dict(coat.base_stats)},quantity=1))
  await db.flush();ids=[str((await db.scalar(select(Item).where(Item.owner_char_id==cid,Item.template_code==code,Item.quantity>=3).limit(1))).id) for code in materials];await db.commit()
 h,_=await auth(c,uid,'Синтетический 603 защита');stock0=await items_by_code(ss,cid)
 with m.context() as mm:
  old=fate200.stable_number;mm.setattr(fate200,'stable_number',lambda secret,kind,*args:99 if kind=='incantation' else old(secret,kind,*args));mm.setattr('app.domains.crafting.service.random.randint',lambda a,b:b if high else a);mm.setattr('app.domains.crafting.service.random.uniform',lambda a,b:b if high else a)
  book=(await c.get('/crafting/book',headers=h)).json();r=await c.post('/crafting/craft',headers=h,json={'version':book['inventory_version'],'base_item_id':ids[0],'binding_item_id':ids[1],'working_part_item_id':ids[2]})
 assert r.status_code==200 and r.json()['result']['outcome']=='SUCCESS',r.text
 from collections import Counter
 stock1=await items_by_code(ss,cid);assert all(stock0[k]-stock1.get(k,0)==n for k,n in Counter(materials).items())
 wid=uuid.UUID(r.json()['result']['item']['id']);assert (await c.post('/crafting/equip',headers=h,json={'item_id':str(wid),'equip':True})).status_code==200
 return cid,h,wid

async def rift(c,ss,m,cid,h,*,seed=17,enable=True):
 m.setattr('app.domains.world.fate199.sealed_luck',lambda *_:0)
 m.setattr('app.domains.world.expedition.random.random',lambda:0)
 original=random.choice
 m.setattr('app.domains.world.expedition.random.choice',lambda seq,original=original:next((x for x in seq if isinstance(x,dict) and x.get('id','').startswith(('EVT_045_RR_','EVT_045_R1A_RR_'))),original(seq)))
 m.setattr('app.domains.combat.road431.secrets.randbits',lambda n:seed)
 m.setattr(settings,'app_env','production');m.setattr(settings,'enable_card560_ambient',True);m.setattr(settings,'enable_card631_quality',False);m.setattr(settings,'enable_card663_release',enable)
 v=await game_view(c,h);v=await ok(c,h,v,'depart:road:7:0');return await ok(c,h,v,'path:7')

async def craft_on(c,ss,m,cid,h,gear,high=True,equip=True):
 recipe=game_data_manager.current.recipes_riddles.recipes[gear]
 materials=[recipe.slots.base,recipe.slots.binding,recipe.slots.working_part]
 async with ss() as db:
  ch=await db.get(Character,cid)
  ch.skills={**(ch.skills or {}),'crafting':{'level':7 if high else 1}}
  ch.unlocked_recipes=list(dict.fromkeys([*(ch.unlocked_recipes or []),gear]))
  ids={}
  for code in set(materials)-{None}:
   row=Item(owner_char_id=cid,hut_id=ch.hut_id,template_code=code,category=ItemCategory.RESOURCE,quantity=3)
   db.add(row);await db.flush();ids[code]=str(row.id)
  await db.commit()
 before=await items_by_code(ss,cid)
 with m.context() as mm:
  old=fate200.stable_number
  mm.setattr(fate200,'stable_number',lambda secret,kind,*args:99 if kind=='incantation' else old(secret,kind,*args))
  mm.setattr('app.domains.crafting.service.random.randint',lambda a,b:b if high else a)
  mm.setattr('app.domains.crafting.service.random.uniform',lambda a,b:b if high else a)
  book=(await c.get('/crafting/book',headers=h)).json()
  r=await c.post('/crafting/craft',headers=h,json={'version':book['inventory_version'],'base_item_id':ids[materials[0]],'binding_item_id':ids.get(materials[1]),'working_part_item_id':ids.get(materials[2])})
 assert r.status_code==200 and r.json()['result']['outcome']=='SUCCESS',r.text
 after=await items_by_code(ss,cid);assert all(before[k]-after.get(k,0)==n for k,n in Counter(x for x in materials if x).items())
 itemid=uuid.UUID(r.json()['result']['item']['id'])
 if equip:
  r=await c.post('/crafting/equip',headers=h,json={'item_id':str(itemid),'equip':True});assert r.status_code==200,r.text
 return itemid

async def get_kit(c,ss,m):
 cid,h,pike=await paid(c,ss,m,True,'polearm_pike')
 coat=await craft_on(c,ss,m,cid,h,'hide_coat')
 shield=await craft_on(c,ss,m,cid,h,'bark_buckler')
 boots=await craft_on(c,ss,m,cid,h,'bast_lapti',high=False)
 wraps=[await craft_on(c,ss,m,cid,h,'field_wrap',high=True,equip=False) for _ in range(2)]
 return cid,h,{'pike':pike,'coat':coat,'shield':shield,'boots':boots,'wraps':wraps}

@pytest.mark.parametrize('path,kind,hp,weapon',[(0,'ordinary',10,'knotted_cudgel'),(1,'fast',14,'hunter_spear'),(4,'heavy',18,'iron_cleaver'),(7,'magic',22,'ember_brand')])
@pytest.mark.asyncio
async def test_663_four_actual_ambient_admissions(test_client,fresh_hut_per_test,monkeypatch,path,kind,hp,weapon):
 c,ss=test_client;cid,h,v,wid,_,_,_=await hero(c,ss,monkeypatch,path,weapon=weapon)
 v=await ok(c,h,v,f'path:{path}');assert v['edge'].get('card431'),v['edge'].get('event') or v['edge'].get('notice');b=v['edge']['card431'];assert b['nativeAdapterVersion']==gear663.VERSION and b['version']==cards483.VERSION and b['enemyKind']==kind and b['enemyMaxHealth']==hp and len(b['hand'])==6 and b['slotsRemaining']==3
 assert (await game_view(c,h))['edge']['card431']==b
 async with ss() as db:assert release560.scope(db) and not hasattr(settings,'enable_card431')
 monkeypatch.setattr(settings,'enable_card560_ambient',False);monkeypatch.setattr(settings,'enable_card663_release',False)
 costs=[]
 for _ in range(35):
  if not (b:=v['edge'].get('card431')):break
  attack=next((x for x in b['hand'] if x['enabled'] and x['sourceRole']=='weapon'),None)
  act='card431:play:'+attack['id'] if attack else 'card431:end'
  if attack:
   x,y=await asyncio.gather(command(c,h,v['revision'],act),command(c,h,v['revision'],act));assert x.status_code==y.status_code==200
   v=await game_view(c,h)
  else:v=await ok(c,h,v,act)
  r=await receipt(ss,cid);assert r['release560']['staminaQuoted']==r['release560']['staminaActual']==(attack['staminaCost'] if attack else 0);costs.append(r)
 assert not v['edge'].get('card431') and r['outcome']=='win' and r['xp']>0
 async with ss() as db:assert (await db.get(Item,wid)).durability==35-sum(x['debits']['weaponWear'] for x in costs)
 assert v['edge']['event'];await ok(c,h,v,'home')


def val(c,label):return next((x['value'] for x in c['preview'] if x['label']==label),0)

@pytest.mark.asyncio
async def test_664_actual_full_kit_armor_preview_brace_and_active_guard(test_client,fresh_hut_per_test,monkeypatch):
 c,ss=test_client;m=monkeypatch;cid,h,ids=await get_kit(c,ss,m)
 async with ss() as db:
  ch=await db.get(Character,cid)
  rows=list((await db.scalars(select(Item).where(Item.owner_char_id==cid))).all())
  assert mastery.benefits(rows)[1]==.35
  for seed in range(1,100):
   init=cards483.start(ch,rows,seed,road=True,enemy='magic',enemy_hp=22,enemy_rules=release560.SPECS['REG_045_ROOT_RIFT'][-1],magic=False)
   if any(init['cards'][i]=='ward' and cards389.legal(init,i) for i in init['hand']) and cards483.incoming(init)==14:break
  else:pytest.fail('no directed shield seed')
 v=await rift(c,ss,m,cid,h,seed=seed);view=v['edge']['card431'];assert view['nativeAdapterVersion']==gear663.VERSION
 async with ss() as db:
  ch=await db.get(Character,cid);state=deepcopy(ch.narrative['edge']['cardRoad431']['battle'])
 assert set(state['six439'][gear663.KEY]['rows'])==set(gear663.ROLES)
 assert gear663.residual(state,14)==9 and gear663.residual(state,6)==4 and gear663.residual(state,0)==0
 # Compare exact serialized prior A631 pin on the same given state.
 old=deepcopy(state);q=old['six439'].pop(gear663.KEY);q.pop('supplyQuotes');q['contract']=gear631.VERSION;old['six439'][gear631.KEY]=q
 assert cards483.end(deepcopy(old))['damageTaken']==14
 assert cards483.end(deepcopy(state))['damageTaken']==9
 card=next(x for x in view['hand'] if x['code']=='ward' and x['enabled'])
 assert val(card,'Защита')==8
 a=deepcopy(old);b=deepcopy(state);k=int(card['id'])
 assert cards483.play(a,k)['block']==cards483.play(b,k)['block']==8
 assert cards483.end(a)['damageTaken']==6 and cards483.end(b)['damageTaken']==4
 v=await ok(c,h,v,'card431:play:'+card['id']);v=await ok(c,h,v,'card431:end');r=await receipt(ss,cid)
 assert r['debits']['health']==4 and r['armorDefenseAdjustment']==-2 and r['debits']['armorWear']==1 and r['debits']['shieldWear']==1
 assert 'qualityDefenseAdjustment' not in r
 await ok(c,h,v,'card431:retreat');await ok(c,h,await game_view(c,h),'home')
 # Directed comparison of already present pike cards on brace, only ordering
 # quality before tactical attenuation has changed; same deck/seed/action.
 async with ss() as db:
  ch=await db.get(Character,cid);rows=list((await db.scalars(select(Item).where(Item.owner_char_id==cid))).all())
  for seed in range(1,100):
   s=cards483.start(ch,rows,seed,road=True,enemy='magic',enemy_hp=22,enemy_rules=release560.SPECS['REG_045_ROOT_RIFT'][-1],magic=False)
   if all(k in [s['cards'][i] for i in s['hand']] for k in ('stab','c454_031')):break
  # Pure diagnostic state; actual quoted supply and gear rows retained.
  q=gear663.profile(ch,rows);assert q
  for i,role in enumerate(s['six439']['roles']):
   if role=='supply':
    row=next(x for x in rows if str(x.id)==s['six439']['refs'][i]);w=gear663.quote_wrap(row,ch.narrative,'REG_045_ROOT_RIFT');q['supplyQuotes'][str(i)]=w;s['six439']['heals'][str(i)]=w['amount']
  s['six439'][gear663.KEY]=q;assert gear663.valid(s)
 out=[]
 for intent in ('strike','brace'):
  for code in ('stab','c454_031'):
   b=deepcopy(s);b['intent']=intent;k=next(i for i in b['hand'] if b['cards'][i]==code)
   old=deepcopy(b);q=old['six439'].pop(gear663.KEY);q.pop('supplyQuotes');q['contract']=gear631.VERSION;old['six439'][gear631.KEY]=q
   old_effect=cards483.play(old,k)['damage'];new_effect=cards483.play(deepcopy(b),k)['damage']
   preview=next(x for x in cards483.projection(b)['hand'] if x['id']==str(k));assert val(preview,'Урон')==new_effect
   out.append({'intent':intent,'card':code,'A634':old_effect,'A664':new_effect})
 assert next(x for x in out if x['intent']=='brace' and x['card']=='c454_031')['A664']==4
 assert next(x for x in out if x['intent']=='brace' and x['card']=='stab')['A664']==10
 if OUT.exists():(OUT/'armor-brace.json').write_text(json.dumps({'nativeShieldEnd':r,'directed':out},ensure_ascii=False,indent=2))

@pytest.mark.asyncio
async def test_665_exact_paid_heal_saga_curse_zero_and_reconnect(test_client,fresh_hut_per_test,monkeypatch):
 c,ss=test_client;m=monkeypatch;cid,h,ids=await get_kit(c,ss,m)
 async with ss() as db:
  ch=await db.get(Character,cid);rows=list((await db.scalars(select(Item).where(Item.owner_char_id==cid))).all())
  ch.hp=84
  # Directed legal-boundary saga healing bonus. Actual expedition resolver
  # computes quote with same raw and item (including exact rounding).
  from app.domains.world import saga
  for seed in range(1,100):
   init=cards483.start(ch,rows,seed,road=True,enemy='magic',enemy_hp=22,enemy_rules=release560.SPECS['REG_045_ROOT_RIFT'][-1],magic=False)
   if any(init['cards'][i]=='band' and cards389.legal(init,i) for i in init['hand']):break
  now=int(time.time())
  ch.narrative={**ch.narrative,'fate201Conditions':{'step':0,'curses':{'ash_thirst':{'until_step':30,'until_at':now+3600},'cold_blood':{'until_step':30,'until_at':now+3600},'rust_breath':{'until_step':30,'until_at':now+3600}},'cooldowns':{}}}
  await db.commit()
 # Change ONLY a legal observed heal bonus for directed reproducible rounding.
 original=saga.bonus;m.setattr(saga,'bonus',lambda raw,region,kind:.2 if kind=='heal' else original(raw,region,kind))
 v=await rift(c,ss,m,cid,h,seed=seed);b=v['edge']['card431'];assert b['nativeAdapterVersion']==gear663.VERSION
 card=next(x for x in b['hand'] if x['code']=='band' and x['enabled'])
 assert val(card,'Здоровье (восстановление)')==16 and card['staminaCost']==card['cost']+1
 async with ss() as db:
  ch=await db.get(Character,cid);pin=ch.narrative['edge']['cardRoad431'];quote=pin['battle']['six439'][gear663.KEY]['supplyQuotes'][card['id']];assert quote['amount']>=16
  wrapid=uuid.UUID(quote['uuid'])
 act='card431:play:'+card['id'];m.setattr(settings,'enable_card560_ambient',False);m.setattr(settings,'enable_card663_release',False)
 assert (await game_view(c,h))['edge']['card431']==b
 x,y=await asyncio.gather(command(c,h,v['revision'],act),command(c,h,v['revision'],act));assert x.status_code==y.status_code==200
 r=await receipt(ss,cid);assert r['hpAfter']-r['hpBefore']==val(card,'Здоровье (восстановление)') and r['debits']['wraps']==1 and r['sourceUUID']==str(wrapid)
 assert r['release560']['staminaActual']==card['staminaCost']
 async with ss() as db:
  assert await db.get(Item,wrapid) is None
  ch=await db.get(Character,cid);raw=deepcopy(ch.narrative);raw['edge']['cardRoad431']['stamina']=ch.stamina=0;ch.narrative=raw;await db.commit()
 v=await game_view(c,h);b=v['edge']['card431'];assert b['canEnd'] and b['canRetreat'] and not b['canRedraw'] and all(not x['enabled'] for x in b['hand'] if x['staminaCost'])
 assert (await game_view(c,h))['edge']['card431']==b
 v=await ok(c,h,v,'card431:end');end=await receipt(ss,cid);assert end['release560']['staminaActual']==0 and end['debits']['health']>=0
 v=await ok(c,h,v,'card431:retreat');v=await ok(c,h,v,'home');assert not v.get('edge')
 if OUT.exists():(OUT/'heal-zero.json').write_text(json.dumps({'heal':r,'quote':quote,'visible':val(card,'Здоровье (восстановление)'),'zeroEnd':end},ensure_ascii=False,indent=2))

@pytest.mark.asyncio
async def test_666_legacy_classic_not_converted_and_unsupported_fallback(test_client,fresh_hut_per_test,monkeypatch):
 c,ss=test_client;m=monkeypatch
 cid,h,v,*_=await hero(c,ss,m,0,enabled=False)
 v=await ok(c,h,v,'path:0');assert not v['edge'].get('card431') and v['edge']['enemy']==10
 m.setattr(settings,'enable_card560_ambient',True);m.setattr(settings,'enable_card663_release',True)
 v=await ok(c,h,v,'strike');assert not (v.get('edge') or {}).get('card431');await ok(c,h,v,'home')
 for path,supply,spell,main_tool in ((2,None,None,None),(0,'tonic',None,None),(0,None,'ash_edge',None),(0,None,None,40)):
  cid,h,v,*_=await hero(c,ss,m,path,other_supply=supply,spell=spell,main_tool=main_tool,weapon=None if main_tool else 'knotted_cudgel')
  v=await ok(c,h,v,f'path:{path}');assert not v['edge'].get('card431') and v['edge']['enemy']>0
  await ok(c,h,v,'home')
 cid,h,v,*_=await hero(c,ss,m,0,weapon=None)
 v=await ok(c,h,v,'path:0');b=v['edge']['card431'];assert b['nativeAdapterVersion']==gear663.VERSION and not b['sources']['weapon'] and b['canEnd'] and b['canRetreat']
 v=await ok(c,h,v,'card431:end');v=await ok(c,h,v,'card431:retreat');await ok(c,h,v,'home')

@pytest.mark.asyncio
async def test_666_exact_prior_pin_keeps_old_armor_rule(test_client,fresh_hut_per_test,monkeypatch):
 c,ss=test_client;m=monkeypatch;cid,h,ids=await get_kit(c,ss,m)
 v=await rift(c,ss,m,cid,h,seed=17)
 # Reconstruct the exact previously serialized A634 pin, not a conversion
 # path in runtime. Explicit old-save compatibility fixture only.
 async with ss() as db:
  ch=await db.get(Character,cid);raw=deepcopy(ch.narrative);pin=raw['edge']['cardRoad431'];a=pin['battle']['six439'];q=a.pop(gear663.KEY)
  q.pop('supplyQuotes');q['contract']=gear631.VERSION;a[gear631.KEY]=q;pin[release560.KEY]=gear631.VERSION
  rows=list((await db.scalars(select(Item).where(Item.owner_char_id==cid))).all())
  for k,ref in enumerate(a['refs']):
   if a['roles'][k]=='supply':a['heals'][str(k)]=int(mastery.stats(next(i for i in rows if str(i.id)==ref))['heal'])
  assert release560.valid(pin)
  assert cards483.end(deepcopy(pin['battle']))['damageTaken']==14
  ch.narrative=raw;await db.commit()
 m.setattr(settings,'enable_card560_ambient',False);m.setattr(settings,'enable_card663_release',False)
 v=await game_view(c,h);assert v['edge']['card431']['nativeAdapterVersion']==gear631.VERSION
 v=await ok(c,h,v,'card431:end');r=await receipt(ss,cid)
 assert r['debits']['health']==14 and r['release560']['contract']==gear631.VERSION and r['qualityDefenseAdjustment']==0 and 'armorDefenseAdjustment' not in r
 v=await ok(c,h,v,'card431:retreat');await ok(c,h,v,'home')

@pytest.mark.asyncio
async def test_666_broken_full_kit_and_three_actions(test_client,fresh_hut_per_test,monkeypatch):
 c,ss=test_client;m=monkeypatch;cid,h,ids=await get_kit(c,ss,m)
 # Directed near-break source identity, actual wear from native command.
 async with ss() as db:
  for role in ('pike','coat','shield'):(await db.get(Item,ids[role])).durability=1
  await db.commit()
 v=await rift(c,ss,m,cid,h,seed=17);b=v['edge']['card431'];assert b['nativeAdapterVersion']==gear663.VERSION
 card=next(x for x in b['hand'] if x['enabled'] and x['sourceRole']=='weapon' and val(x,'Урон')>0)
 v=await ok(c,h,v,'card431:play:'+card['id']);r=await receipt(ss,cid)
 assert r['sourceUUID']==str(ids['pike']) and r['debits']['weaponWear']==1 and r['enemyBefore']-r['enemyAfter']==val(card,'Урон')
 b=v['edge']['card431'];assert b['weaponCondition']==0 and not any(x.get('sourceRole')=='weapon' for x in b['hand'])
 v=await ok(c,h,v,'card431:end');r=await receipt(ss,cid);assert r['debits']['armorWear']==1 and v['edge']['card431']['armorCondition']==0
 assert not any(x.get('sourceRole')=='armor' for x in v['edge']['card431']['hand'])
 async with ss() as db:
  assert (await db.get(Item,ids['pike'])).durability==0 and (await db.get(Item,ids['coat'])).durability==0
  ch=await db.get(Character,cid);s=ch.narrative['edge']['cardRoad431']['battle']
  assert gear663.residual(s,14)==round(14*(1-min(.35,sum(q['armorActual'] for role,q in s['six439'][gear663.KEY]['rows'].items() if role in ('shield','boots'))*.035)))
 await ok(c,h,v,'card431:retreat');await ok(c,h,await game_view(c,h),'home')
 # Separate directed seed: three paid non-damaging actual controls fit one
 # hand. The fourth command must not consume anything or advance revision.
 cid,h,ids=await get_kit(c,ss,m)
 async with ss() as db:
  ch=await db.get(Character,cid);rows=list((await db.scalars(select(Item).where(Item.owner_char_id==cid))).all())
  for seed in range(1,100):
   s=cards483.start(ch,rows,seed,road=True,enemy='magic',enemy_hp=22,enemy_rules=release560.SPECS['REG_045_ROOT_RIFT'][-1],magic=False)
   if cards483.incoming(s)<=0:continue
   keys=[]
   for _ in range(3):
    a=[i for i in s['hand'] if cards389.legal(s,i) and s['six439']['roles'][i] in ('shield','armor','boots','skill') and s['cards'][i] not in ('c454_103',)]
    if not a:break
    k=min(a,key=lambda i:cards389.C[s['cards'][i]][1]);keys.append(k);cards483.play(s,k)
   if len(keys)==3:break
  else:pytest.fail('no directed three-card opening')
 v=await rift(c,ss,m,cid,h,seed=seed)
 for k in keys:v=await ok(c,h,v,'card431:play:'+str(k))
 b=v['edge']['card431'];assert b['slotsRemaining']==0 and all(not x['enabled'] for x in b['hand']) and b['canEnd'] and b['canRetreat']
 action='card431:play:'+b['hand'][0]['id'];x=await command(c,h,v['revision'],action);assert x.status_code==409
 reread=await game_view(c,h);assert reread['revision']==v['revision'] and reread['edge']['card431']==b
 v=await ok(c,h,v,'card431:end');await ok(c,h,v,'card431:retreat');await ok(c,h,await game_view(c,h),'home')

@pytest.mark.asyncio
async def test_666_two_server_restarts_off_resume_new_pin(test_client,fresh_hut_per_test,monkeypatch):
 import os,sys,subprocess,socket
 from httpx import AsyncClient
 from urllib.parse import urlsplit
 # Never launch against a non-loopback database. Hosted CI may instead
 # cover reconnect via same process, still safe to run directed suite.
 url=os.environ.get('SHRON_TEST_DATABASE_URL','')
 if urlsplit(url).hostname not in ('127.0.0.1','localhost','::1'):pytest.skip('requires a disposable loopback PostgreSQL')
 c,ss=test_client;m=monkeypatch;cid,h,ids=await get_kit(c,ss,m);v=await rift(c,ss,m,cid,h);b=v['edge']['card431']
 root=Path(__file__).resolve().parents[2]
 with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
 code="""import asyncio,sys,uvicorn
from app.core.game_data import game_data_manager
from app.main import app
async def go():
 await game_data_manager.reload(trigger='closed-release663-restart')
 await uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port=int(sys.argv[1]),lifespan='off',log_level='warning')).serve()
asyncio.run(go())
"""
 async with AsyncClient(base_url=f'http://127.0.0.1:{port}',timeout=5) as client:
  async def launch():
   env={**os.environ,'APP_ENV':'production','BOT_TOKEN':BOT,'FIVE_SPARKS153_ENABLED':'true','ENABLE_FATE201':'true','ENABLE_CARD560_AMBIENT':'false','ENABLE_CARD663_RELEASE':'false','ENABLE_CARD586_QUALITY':'false','ENABLE_CARD603_QUALITY':'false','ENABLE_CARD631_QUALITY':'false'}
   p=subprocess.Popen([sys.executable,'-c',code,str(port)],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,cwd=root/'backend')
   for _ in range(120):
    try:
     r=await client.get('/v030/snapshot',headers=h)
     if r.status_code==200:return p,r.json()
    except Exception:pass
    if p.poll() is not None:break
    await asyncio.sleep(.05)
   p.terminate();await asyncio.to_thread(p.wait,10);pytest.fail('isolated TCP server unavailable')
  async def stop(p):p.terminate();await asyncio.to_thread(p.wait,10)
  p,first=await launch()
  try:
   assert first['edge']['card431']==b
   attack=next(x for x in b['hand'] if x['enabled'] and x['sourceRole']=='weapon' and val(x,'Урон')>0)
   payload={'revision':v['revision'],'action':'card431:play:'+attack['id']};r=await client.post('/v030/command',headers=h,json=payload);assert r.status_code==200,r.text;committed=r.json()
  finally:await stop(p)
  p,after=await launch()
  try:
   assert after['revision']==committed['revision'] and after['edge']['card431']==committed['edge']['card431']
   x=await client.post('/v030/command',headers=h,json=payload);assert x.status_code==200 and x.json()['revision']==after['revision']
   assert (await client.get('/v030/snapshot',headers=h)).json()['edge']['card431']==after['edge']['card431']
   r=await receipt(ss,cid);assert r['release560']['contract']==gear663.VERSION and r['enemyBefore']-r['enemyAfter']==val(attack,'Урон') and r['sourceUUID']==str(ids['pike'])
   assert (await client.post('/v030/command',headers=h,json={'revision':after['revision'],'action':'card431:retreat'})).status_code==200
  finally:await stop(p)

def simulate663(start,ch,energy,mod,style):
 b=deepcopy(start);initial=energy;turns=actions=badA=badD=0;maxhand=maxplays=0
 while not b['result']:
  cards389.validate(b)
  def legal():return [x for x in cards483.projection(b)['hand'] if x['enabled'] and road456.debit(ch,x['cost'])<=energy]
  p=legal();badA+=not any(val(x,'Урон')>0 for x in p);badD+=not any(val(x,'Защита')>0 for x in p);turns+=1
  maxhand=max(maxhand,len(b['hand']))
  if energy==0 or style=='adaptive' and b['hp']<=10:cards483.retreat(b);break
  for _ in range(3):
   if b['result']:break
   p=[x for x in legal() if max(val(x,'Урон'),val(x,'Защита'),val(x,'Здоровье (восстановление)'))>0]
   if not p:break
   def score(x):
    d=val(x,'Урон');g=val(x,'Защита');heal=val(x,'Здоровье (восстановление)')
    if style=='attack':return d*3+g,-x['cost']
    if d>=b['enemy']:return 1000,-x['cost']
    return d+min(g,max(0,cards483.incoming(b)-b['block']))*2+heal*2,-x['cost']
   x=max(p,key=score);energy-=road456.debit(ch,x['cost']);cards483.play(b,int(x['id']));actions+=1
   cards389.validate(b);assert 0<=energy<=initial
   maxplays=max(maxplays,3-b['six439']['slots'])
  if b['result']:break
  r=cards483.end(b)
  if r['damageTaken'] and b['six439'][mod.KEY]['armorWear']>0:
   mod.sync_armor(b,max(0,b['six439'][mod.KEY]['armorWear']-1))
  if turns>=30 and not b['result']:cards483.retreat(b)
 cards389.validate(b)
 used=sum(b['six439']['roles'][k]=='supply' for k in b['used'])
 assert used<=len(start['sources']['supplies']) and maxhand<=6 and maxplays<=3
 return {'outcome':b['result'],'hp':b['hp'],'spent':initial-energy,'weaponWear':start['weaponWear']-b['weaponWear'],'armorWear':start['six439'][mod.KEY]['armorWear']-b['six439'][mod.KEY]['armorWear'],'shieldWear':start['six439']['shieldWear']-b['six439']['shieldWear'],'wraps':used,'turns':turns,'actions':actions,'badAttack':badA,'badDefense':badD,'maxHand':maxhand,'maxPlays':maxplays}

@pytest.mark.asyncio
async def test_667_paired_new_formula_finite_costs(test_client,fresh_hut_per_test,monkeypatch):
 c,ss=test_client;m=monkeypatch;cid,h,ids=await get_kit(c,ss,m);m.setattr(settings,'enable_card663_release',True)
 m.setattr('app.domains.world.fate199.sealed_luck',lambda *_:0)
 out=[]
 for kit in ('full','no_shield_boots'):
  if kit!='full':
   for k in ('shield','boots'):assert (await c.post('/crafting/equip',headers=h,json={'item_id':str(ids[k]),'equip':False})).status_code==200
  async with ss() as db:
   ch=await db.get(Character,cid);rows=list((await db.scalars(select(Item).where(Item.owner_char_id==cid))).all())
   q=gear663.profile(ch,rows);assert q
   for prep,hp,st,stock in [('hurt',24,18,0),('prepared',75,65,2)]:
    ch.hp=hp;ch.stamina=st;selected=[i for i in rows if stock or i.id not in ids['wraps']]
    for region,(enemy,enemyhp) in [*release560.REGIONS.items(),('teaching-gatekeeper',('gatekeeper',None))]:
     rules=release560.SPECS[region][-1] if region in release560.SPECS else None
     for seed in (5,13,29,47):
      original=cards483.start(ch,selected,seed,road=True,enemy=enemy,enemy_hp=enemyhp,enemy_rules=rules,magic=False)
      p=deepcopy(q)
      for k,role in enumerate(original['six439']['roles']):
       if role=='supply':
        row=next(i for i in selected if str(i.id)==original['six439']['refs'][k]);quote=gear663.quote_wrap(row,ch.narrative,region);assert quote
        p['supplyQuotes'][str(k)]=quote
        # Both training versions use the real native integer amount of
        # the same paid wrap, isolating defense/penetration from display fix.
        original['six439']['heals'][str(k)]=quote['amount']
      for mod in (gear631,gear663):
       start=deepcopy(original);pin=deepcopy(p);pin['contract']=mod.VERSION
       if mod is gear631:pin.pop('supplyQuotes')
       start['six439'][mod.KEY]=pin;assert mod.valid(start)
       for style in ('attack','adaptive'):
        r=simulate663(start,ch,st,mod,style)
        out.append({'kit':kit,'prep':prep,'region':region,'seed':seed,'version':'new' if mod is gear663 else 'old','style':style,'opening':[start['cards'][i] for i in start['hand']],**r})
 assert len(out)==320
 if OUT.exists():(OUT/'paired.json').write_text(json.dumps(out,ensure_ascii=False,separators=(',',':')))

@pytest.mark.asyncio
async def test_667_native_defeat_one_spark_and_retreat_once(test_client,fresh_hut_per_test,monkeypatch):
 c,ss=test_client;m=monkeypatch
 # Direct one valid fatal outcome of the unchanged Five Sparks classifier;
 # ordinary defeat may also be a nonfatal wound. No production randomness change.
 m.setattr(life153,'randbelow',lambda n:0)
 # Real old character, unarmed; explicit low HP fixture after admission.
 cid,h,v,*_=await hero(c,ss,m,0,weapon=None,seed=17)
 v=await ok(c,h,v,'path:0');assert v['edge']['card431']['nativeAdapterVersion']==gear663.VERSION
 async with ss() as db:
  ch=await db.get(Character,cid);raw=deepcopy(ch.narrative);pin=raw['edge']['cardRoad431'];assert cards483.incoming(pin['battle'])>0
  ch.hp=pin['hp']=pin['battle']['hp']=1;ch.narrative=raw
  before=life153.public(raw).get('sparks');await db.commit()
 assert before==5
 v=await game_view(c,h);x,y=await asyncio.gather(command(c,h,v['revision'],'card431:end'),command(c,h,v['revision'],'card431:end'));assert x.status_code==y.status_code==200
 v=await game_view(c,h);assert not v.get('edge')
 async with ss() as db:
  ch=await db.get(Character,cid);assert life153.public(ch.narrative).get('sparks')==4 and ch.hp==1
 # Independent retreat (no victory) with current pin and deliberately seeded bag.
 cid,h,v,*_=await hero(c,ss,m,0,weapon=None)
 v=await ok(c,h,v,'path:0')
 async with ss() as db:
  ch=await db.get(Character,cid);raw=deepcopy(ch.narrative)
  for code,n in {'wood_chips':5,'bast':5,'bog_amber':1}.items():survival.add_material(raw['edge'],code,n)
  ch.narrative=raw;await db.commit()
 stock0=await items_by_code(ss,cid)
 v=await game_view(c,h);x,y=await asyncio.gather(command(c,h,v['revision'],'card431:retreat'),command(c,h,v['revision'],'card431:retreat'));assert x.status_code==y.status_code==200
 v=await game_view(c,h);v=await ok(c,h,v,'home')
 stock1=await items_by_code(ss,cid);assert {k:stock1.get(k,0)-stock0.get(k,0) for k in ('wood_chips','bast','bog_amber')}=={'wood_chips':3,'bast':3,'bog_amber':0}
 async with ss() as db:assert life153.public((await db.get(Character,cid)).narrative).get('sparks')==5

@pytest.mark.asyncio
@pytest.mark.parametrize('ambient,release',[(True,False),(False,True)])
async def test_667_dual_gate_prevents_new_admission(test_client,fresh_hut_per_test,monkeypatch,ambient,release):
 c,ss=test_client;m=monkeypatch;cid,h,v,*_=await hero(c,ss,m,0,enabled=False)
 m.setattr(settings,'enable_card560_ambient',ambient);m.setattr(settings,'enable_card663_release',release)
 async with ss() as db:assert not release560.enabled(db)
 v=await ok(c,h,v,'path:0');assert not v['edge'].get('card431') and v['edge']['enemy']==10
 await ok(c,h,v,'home')

@pytest.mark.asyncio
async def test_667_low_budget_unarmed_and_starter_random_vs_tactical(test_client,fresh_hut_per_test,monkeypatch):
 from app.domains.combat import gear586
 c,ss=test_client;m=monkeypatch;cid,h,pike=await paid(c,ss,m,True,'polearm_pike')
 cudgel=await craft_on(c,ss,m,cid,h,'knotted_cudgel',high=False)
 wrap=await craft_on(c,ss,m,cid,h,'field_wrap',high=False,equip=False)
 async with ss() as db:
  coat=await db.scalar(select(Item).where(Item.owner_char_id==cid,Item.equipped_slot=='BODY'));coat_id=coat.id
 assert (await c.post('/crafting/equip',headers=h,json={'item_id':str(coat_id),'equip':False})).status_code==200
 m.setattr(settings,'enable_card663_release',True);m.setattr('app.domains.world.fate199.sealed_luck',lambda *_:0)
 out=[]
 for build in ('starter','bare'):
  if build=='bare':assert (await c.post('/crafting/equip',headers=h,json={'item_id':str(cudgel),'equip':False})).status_code==200
  async with ss() as db:
   ch=await db.get(Character,cid);rows=list((await db.scalars(select(Item).where(Item.owner_char_id==cid))).all());q=gear663.profile(ch,rows);assert q
   old=gear586.quote(next(i for i in rows if i.id==cudgel)) if build=='starter' else None
   if build=='starter':assert old
   for label,hp,budget,stock in [('critical',8,4,0),('wounded',24,12,0),('wounded_wrap',24,12,1),('zero',24,0,1)]:
    ch.hp=hp;ch.stamina=budget;selected=[i for i in rows if stock or i.id!=wrap]
    for region,(enemy,enemyhp) in release560.REGIONS.items():
     for seed in (2,19,43):
      original=cards483.start(ch,selected,seed,road=True,enemy=enemy,enemy_hp=enemyhp,enemy_rules=release560.SPECS[region][-1],magic=False);newq=deepcopy(q)
      for k,role in enumerate(original['six439']['roles']):
       if role=='supply':
        row=next(i for i in selected if str(i.id)==original['six439']['refs'][k]);w=gear663.quote_wrap(row,ch.narrative,region);newq['supplyQuotes'][str(k)]=w;original['six439']['heals'][str(k)]=w['amount']
      for new in (False,True):
       init=deepcopy(original)
       if new:init['six439'][gear663.KEY]=deepcopy(newq)
       elif old:init['six439'][gear586.KEY]=deepcopy(old)
       for style in ('random','tactical'):
        s=deepcopy(init);energy=budget;turns=actions=0;badA=badD=0;rng=random.Random(seed^0x663)
        while not s['result']:
         cards389.validate(s);turns+=1
         def legal():return [x for x in cards483.projection(s)['hand'] if x['enabled'] and road456.debit(ch,x['cost'])<=energy]
         a=legal();badA+=not any(val(x,'Урон')>0 for x in a);badD+=not any(val(x,'Защита')>0 for x in a)
         if energy==0 or style=='tactical' and s['hp']<=3:cards483.retreat(s);break
         for _ in range(3):
          if s['result']:break
          a=legal()
          if style=='tactical':a=[x for x in a if max(val(x,'Урон'),val(x,'Защита'),val(x,'Здоровье (восстановление)'))>0]
          if not a:break
          if style=='random':x=rng.choice(a)
          else:x=max(a,key=lambda k:(1000 if val(k,'Урон')>=s['enemy'] else val(k,'Урон')+min(val(k,'Защита'),max(0,cards483.incoming(s)-s['block']))*2+val(k,'Здоровье (восстановление)')*2,-k['cost']))
          energy-=road456.debit(ch,x['cost']);cards483.play(s,int(x['id']));actions+=1
          assert 0<=energy<=budget;cards389.validate(s)
         if not s['result']:cards483.end(s)
         if turns>=30 and not s['result']:cards483.retreat(s)
        used=sum(s['six439']['roles'][k]=='supply' for k in s['used']);assert used<=stock
        if budget==0:assert s['result']=='retreat' and energy==0
        out.append({'build':build,'condition':label,'region':region,'seed':seed,'version':'new' if new else 'old','style':style,'outcome':s['result'],'hp':s['hp'],'spent':budget-energy,'wear':init['weaponWear']-s['weaponWear'],'used':used,'turns':turns,'actions':actions,'badAttack':badA,'badDefense':badD})
 assert len(out)==384
 if OUT.exists():(OUT/'minimal-paired.json').write_text(json.dumps(out,ensure_ascii=False,separators=(',',':')))
