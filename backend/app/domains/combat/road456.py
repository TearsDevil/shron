"""Release A: exact pinned 560 physical budget and old 0961 native settlement.
Derived from prior road456, no private experimental traits/rituals/history or
separate reward/inventory service. Active unrecognized pins fail closed.
"""
from fastapi import HTTPException
from app.domains.world import fate200,pack261,curse202,injuries261
from . import cards389 as engine,cards439 as six,road431,release560,gear586,gear603,gear631,gear663,outcome714

def token(value):
 if not value.isdecimal() or len(value)>3 or str(int(value))!=value:raise engine.RuleError('Карта недоступна')
 return int(value)
def debit(char,n):return max(0,-curse202.stamina(char,-n)) if n else 0
def public(edge,char=None):
 pin=edge[road431.KEY];b=pin['battle'];view=engine.projection(b)
 ash=int('ash_thirst' in curse202.active_codes(char)) if char is not None else int(bool(b['six439'].get('ashThirst456')))
 for card in view['hand']:
  k=int(card['id']);role=b['six439']['roles'][k];cost=card['cost'];card['staminaCost']=cost+ash if cost else 0
  card['enabled']=bool(card['enabled'] and card['staminaCost']<=pin['stamina'])
  if role=='supply':card['description']='Перевязь из личной сумы. Расходует один настоящий припас; лечит рану по штатным правилам. Карта не возвращается.'
  heal_needed=bool(pin['hp']<b['maxHp'] or edge.get('bleed') or (char is not None and injuries261.can_treat(char.narrative or {},edge,'field_wrap',char)))
  if role=='supply' and not heal_needed:card['enabled']=False
  mod=gear663 if gear663.active(b) else gear631
  if mod.active(b) and role in ('weapon','shield','armor') and b['sources'].get(role) and mod.condition(b,role)==0:
   card['sourceRole']='body';card.pop('sourceName',None);card.pop('sourceTemplate',None)
  from .cards497_preview import apply_native
  apply_native(card,stamina=pin['stamina'],stamina_cost=card['staminaCost'],role=role,pay_magic=False,heal_needed=heal_needed,ash=ash,exact_heal=min(b['maxHp']-pin['hp'],b['six439']['heals'][str(k)]) if gear663.active(b) and role=='supply' else None)
 view.update(enemyName=pin['enemyName'],stamina=pin['stamina'],native6x3=True,canRedraw=view.get('canRedraw',False) and pin['stamina']>=1+ash,redrawStamina=1+ash,nativeAdapterVersion=pin[release560.KEY],preBattleActions=release560.pre_battle(char,edge,pin))
 if char is not None:view['maxStamina']=char.max_stamina
 mod=gear663 if gear663.active(b) else gear631
 if mod.active(b):view['armorCondition']=mod.condition(b,'armor') if b['sources'].get('armor') else None
 view.pop('virtualCosts',None);return view
def exact_ref(items,char,ref,*,equipped=None):
 row=next((x for x in items if str(x.id)==ref and x.owner_char_id==char.id and x.quantity>0),None)
 if row is None or fate200.protected(row) or (equipped and row.equipped_slot!=equipped):raise HTTPException(409,'Припас или снаряжение изменились')
 return row
async def advance(db,char,raw,edge,items,action,region):
 from app.domains.world import expedition,survival as core,life153,xp203,voids266
 from app.domains.crafting import cudgel266
 from app.domains.world.decision_receipt163 import PROSE
 pin=edge[road431.KEY];b=pin['battle'];a=b['six439']
 if not release560.drain(db,pin) or pin['encounter']!=edge.get('encounter') or pin['region']!=region['id']:raise HTTPException(409,'Закреплённая встреча недоступна')
 if action in ('retreat','home','card431:retreat'):
  view=outcome714.snapshot(char,raw,edge,pin,items,'retreat')
  edge.pop(road431.KEY);await expedition.advance(db,char,raw,edge,'home' if action=='home' else 'retreat',items=items)
  if life153.enabled():
   outcome714.settled_retreat(view,edge)
   outcome={'kind':'retreat','enemyName':pin['enemyName'],'loot':[],'presentation714':view}
   if raw.get('edge') is None:raw['return_summary']['battleOutcome153']=outcome
   else:edge['battleOutcome153']=outcome
  return
 if b['result'] or pin['hp']!=char.hp or pin['stamina']!=char.stamina or b['enemy']!=edge['foe'] or pin['gearPin']!=road431.gear_pin(items):raise HTTPException(409,'Состояние изменилось. Сверь бой или отступи.')
 for key,slot,expected in (('weapon','MAIN_HAND',b.get('weaponWear',0)),('shield','OFF_HAND',a.get('shieldWear',0))):
  if source:=b['sources'].get(key):
   row=exact_ref(items,char,source['uuid'],equipped=slot)
   if row.durability!=expected:raise HTTPException(409,'Снаряжение изменилось')
   if key=='weapon':
    for mod in (gear586,gear603):
     if mod.KEY in a and mod.quote(row)!=a[mod.KEY]:raise HTTPException(409,'Качество оружия изменилось. Сверь бой или отступи.')
 mod=gear663 if gear663.active(b) else gear631
 if mod.active(b):
  for role,q in a[mod.KEY]['rows'].items():
   row=exact_ref(items,char,q['uuid'],equipped=mod.ROLES[role])
   if gear631.quote(row,extension711=(mod is gear663 and a[mod.KEY]['contract']==gear663.VERSION711))!=q or row.durability!=mod.condition(b,role):raise HTTPException(409,'Качество снаряжения изменилось. Сверь бой или отступи.')
 if action.startswith('card431:evade:'):
  allowed=next((x for x in release560.pre_battle(char,edge,pin) if x['id']==action and x['enabled']),None)
  if not allowed:raise HTTPException(409,'Так пройти уже нельзя')
  edge.pop(road431.KEY);await expedition.advance(db,char,raw,edge,action.removeprefix('card431:evade:'),items=items);return
 hp0,st0,foe0=char.hp,char.stamina,b['enemy']; w0=b.get('weaponWear',0);s0=a.get('shieldWear',0);received0=b['received'];card_name=role=ref=supply=None;quality_adjustment=None;armor_adjustment=None;budget=0;slots=a['slots']
 a['ashThirst456']='ash_thirst' in curse202.active_codes(char);a['healAllowed456']=bool(edge.get('bleed') or injuries261.can_treat(raw,edge,'field_wrap',char))
 try:
  if action.startswith('card431:play:'):
   k=token(action.removeprefix('card431:play:'))
   if not engine.legal(b,k):raise engine.RuleError('Карта недоступна')
   code=engine.code(b,k);card_name,cost,_=engine.C[code];role=a['roles'][k];ref=a['refs'][k];budget=debit(char,cost)
   if budget>char.stamina:raise engine.RuleError('Не хватает сил')
   if role=='supply':
    supply=exact_ref(pack261.items_available(edge,items),char,ref)
    if code!='band' or supply.template_code!='field_wrap' or supply.equipped_slot or supply.quantity!=1:raise engine.RuleError('Припас недоступен')
    if gear663.active(b) and gear663.quote_wrap(supply,raw,region['id'])!=a[gear663.KEY]['supplyQuotes'][str(k)]:raise HTTPException(409,'Свойства перевязи изменились. Сверь бой или отступи.')
    if not (char.hp<char.max_hp or edge.get('bleed') or injuries261.can_treat(raw,edge,supply.template_code,char)):raise engine.RuleError('Лечение не нужно')
   six.play(b,k);char.stamina-=budget
  elif action.startswith('card431:redraw:'):
   if six.retained(b):raise engine.RuleError('В этой схватке карты остаются в руке до розыгрыша')
   k=token(action.removeprefix('card431:redraw:'));budget=debit(char,1)
   if budget>char.stamina:raise engine.RuleError('Не хватает сил')
   six.redraw(b,k);char.stamina-=budget;card_name='Смена хвата'
  elif action=='card431:end':
   end_result=six.end(b);quality_adjustment=end_result.get('qualityAdjustment');armor_adjustment=end_result.get('armorAdjustment')
  else:raise engine.RuleError('Сначала закончи карточный бой')
 except (engine.RuleError,ValueError) as exc:raise HTTPException(409,str(exc)) from exc
 delta={'weaponWear':w0-b.get('weaponWear',0),'shieldWear':s0-a.get('shieldWear',0),'health':b['received']-received0,'wraps':int(supply is not None),'armorWear':0}
 if role=='weapon' and w0>0 and foe0>b['enemy']:
  contributor=voids266.credited_strike(char,edge,items,foe0-b['enemy'],region)
  if contributor is not None:pin['contribution']=str(contributor.id)
 for field,key,slot in (('weaponWear','weapon','MAIN_HAND'),('shieldWear','shield','OFF_HAND')):
  if delta[field]<0:raise HTTPException(409,'Некорректный износ')
  if delta[field]:
   row=exact_ref(items,char,b['sources'][key]['uuid'],equipped=slot)
   if delta[field]>row.durability:raise HTTPException(409,'Некорректный износ')
   row.durability-=delta[field]
 if supply is not None:
  await expedition.use(db,char,raw,edge,items,'use:'+str(supply.id))
  if gear663.active(b) and b['hp']!=char.hp:raise HTTPException(409,'Лечение не совпало. Сверь бой или отступи.')
  b['healed']+=char.hp-b['hp'];b['hp']=char.hp
 armor_before={str(i.id):i.durability for i in items if i.equipped_slot=='BODY' and i.durability>0}
 if action=='card431:end' and delta['health']:expedition.wear(items,char=char,slots=('BODY',),edge=edge)
 delta['armorWear']=sum(max(0,armor_before.get(str(i.id),i.durability)-i.durability) for i in items if i.equipped_slot=='BODY')
 if mod.active(b) and (q:=a[mod.KEY]['rows'].get('armor')):mod.sync_armor(b,exact_ref(items,char,q['uuid'],equipped='BODY').durability)
 char.hp=b['hp'];edge['foe']=b['enemy']
 receipt={'revision':raw.get('revision',0)+1,'action':action,'version':b['version'],'hpBefore':hp0,'hpAfter':char.hp,'staminaBefore':st0,'staminaAfter':char.stamina,'enemyBefore':foe0,'enemyAfter':b['enemy'],'debits':delta,'sourceUUID':ref,'outcome':b['result'],'xp':0}
 if quality_adjustment is not None:receipt['qualityDefenseAdjustment']=quality_adjustment
 if armor_adjustment is not None:receipt['armorDefenseAdjustment']=armor_adjustment
 receipt[release560.KEY]=release560.verify(pin,st0,char.stamina,budget,slots,action,b);raw['card456Receipt']=receipt
 prose=[f'Приём «{card_name}».' if card_name else 'Противник завершил своё действие.']
 if quality_adjustment:prose.append(f'Качество снаряжения изменило вред от удара на {quality_adjustment:+d}.')
 if armor_adjustment:prose.append(f'Целая экипировка смягчила прошедший удар на {-armor_adjustment}.')
 for label,change in (('Здоровье',char.hp-hp0),('Силы',char.stamina-st0),('Здоровье противника',b['enemy']-foe0)):
  if change:prose.append(f'{label} {change:+d}.')
 for label,key in (('Износ оружия','weaponWear'),('Износ щита','shieldWear'),('Износ брони','armorWear'),('Перевязь','wraps')):
  if delta[key]:prose.append(f'{label} −{delta[key]}.')
 a['healAllowed456']=bool(edge.get('bleed') or injuries261.can_treat(raw,edge,'field_wrap',char));message=' '.join(prose);engine.validate(b);pin.update(hp=char.hp,stamina=char.stamina,gearPin=road431.gear_pin(items))
 if b['result']=='win':
  edge.pop(road431.KEY)
  if pin.get('contribution') and (row:=next((x for x in items if str(x.id)==pin['contribution']),None)) is not None:cudgel266.record_result(char,row,voids266.encounter_context(edge,edge['encounter']),'victory',opponent=region['enemy'])
  receipt['xp']=await xp203.award(db,char,'enemy','road:'+region['id']);edge['notice']='Путь свободен. '+message;edge[PROSE]='Путь снова открыт.'
  if life153.enabled():edge['battleOutcome153']={'kind':'victory','enemyName':pin['enemyName'],'loot':[],'experience':receipt['xp'],'presentation714':outcome714.snapshot(char,raw,edge,pin,items,'victory')}
 elif b['result']=='loss':
  edge.pop(road431.KEY)
  if life153.enabled():
   view=outcome714.snapshot(char,raw,edge,pin,items,'defeat')
   edge['defeatContext153']={'kind':'normal','cause':pin['enemyName'],'event':edge.get('encounter')}
   edge['battleOutcome153']={'kind':'defeat','enemyName':pin['enemyName'],'loot':[],'presentation714':view}
  await core.finish(db,char,raw,edge,True)
  if life153.enabled():outcome714.settled_defeat(view,raw)
  return
 elif b['result']=='draw':
  view=outcome714.snapshot(char,raw,edge,pin,items,'retreat')
  edge.pop(road431.KEY);await expedition.advance(db,char,raw,edge,'retreat',items=items)
  if life153.enabled():
   outcome714.settled_retreat(view,edge)
   edge['battleOutcome153']={'kind':'retreat','enemyName':pin['enemyName'],'loot':[],'presentation714':view}
  return
 else:edge['notice']=message
 expedition.refresh(items,edge,char)
