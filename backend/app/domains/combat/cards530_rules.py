"""Finite local teaching ledger, with existing road stamina price.

This is not inventory or a native character resource system. Only isolated
fresh fixture admission; old 483/500/514 and native road/coop never upgraded.
Physical composition is normalized before first shuffle, not from its hand.
"""
import json,hashlib
from . import cards483_rules as contact,cards500_rules as proto,cards514_rules as reach

KEY='finite530'
BASES={'483':contact.VERSION,'500':proto.VERSION,'514':reach.VERSION}
CONTRACT={'rules':'530-finite-teaching-v1','base_versions':BASES,'native':False,
          'resource_formula':'curse202.combat_stamina','slot_limit':3,'hand_limit':6,
          'debit':['confirmed card effort (incl ash surcharge)','confirmed redraw effort1'],
          'no_persistent_recovery_in_combat':True,'pre_draw_gear':['weapon','shield','armor','boots','physical band stock'],
          'fallback':'existing jab/duck; retag body on break','gear_wear':'existing core weapon/shield (no new armor wear)',
          'default_effort':'cards391 derived ceiling from explicit stamina and ash_thirst',
          'unsupported_sources':['magic','memory','native equipment UUID','group']}
VERSION=CONTRACT['rules']+':'+hashlib.sha256(json.dumps(CONTRACT,sort_keys=True,ensure_ascii=False).encode()).hexdigest()[:16]
def active(s):return s.get('version')==VERSION and bool(s.get('six439'))
def state(s):return s['six439'][KEY]
def mode(s):return state(s).get('base')
def uses_prototype(s):return active(s) and mode(s) in ('500','514')
def uses_reach(s):return active(s) and mode(s)=='514'
def number(v,cap):return type(v) is int and 0<=v<=cap

def prepare(codes,roles,family,config):
 """Normalize the existing full physical deck from known fixture gear.
 No hand, draw indices, RNG or enemy decision are provided to this routine."""
 wear=config['weaponWear'];shield=config['shieldWear'];armor=config['armor'];boots=config['boots'];limit=config['supplyLimit']
 from .cards454 import tactic_pool
 out=list(codes);newroles=list(roles);supplies=0
 tactics=tactic_pool(family)
 for i,(code,role) in enumerate(zip(codes,roles)):
  if role=='weapon' and not wear:out[i]='jab';newroles[i]='body'
  elif role=='defense':
   if code in ('ward','c454_053'):
    if shield:newroles[i]='shield'
    else:out[i]='duck';newroles[i]='body'
   elif code=='parry':
    if armor:newroles[i]='armor'
    else:out[i]='duck';newroles[i]='body'
   elif code=='c454_081':
    if boots:newroles[i]='boots'
    else:out[i]='duck';newroles[i]='body'
   else:newroles[i]='body'
  elif role=='supply':
   if supplies<limit:supplies+=1
   else:out[i]=tactics[i%len(tactics)];newroles[i]='skill'
 return out,newroles,supplies

def init(s):
 from app.core.config import settings
 a=s['six439'];p=a.get(KEY)
 if not (settings.enable_card530 and isinstance(p,dict) and set(p)=={'base','stamina','maxStamina','weaponWear','shieldWear','armor','boots','supplyLimit','curses'}
         and p['base'] in BASES and number(p['stamina'],1000) and number(p['maxStamina'],1000) and p['stamina']<=p['maxStamina']
         and number(p['weaponWear'],1000) and number(p['shieldWear'],1000) and number(p['supplyLimit'],6)
         and type(p['armor']) is bool and type(p['boots']) is bool and isinstance(p['curses'],list)
         and all(x in ('ash_thirst','rust_breath','cold_blood') for x in p['curses']) and len(set(p['curses']))==len(p['curses'])
         and number(s['powerEach'],4) and type(s['maxHp']) is int and s['maxHp']>0
         and not any(cid.startswith(('spell_','memory')) for cid in s['cards'])
         and a.get('family454') in ('blunt','short','long','staff','none') and not a.get('road454') and not s.get('sources')
         and a.get('build') in ('balanced','attack','guard','survival') and not s.get('targets') and s.get('enemyKind')!='group'):
  raise ValueError('Только закрытая конечная учебная проба 530')
 if mode(s)=='483' and 'prototype500' in a:raise ValueError('Неверная учебная версия')
 if mode(s) in ('500','514') and not settings.enable_card500:raise ValueError('Прототип 500 закрыт')
 if mode(s)=='514' and not settings.enable_card514:raise ValueError('Прототип 514 закрыт')
 if a['family454']=='none' and p['weaponWear']:raise ValueError('Нет оружия для прочности')
 s['cards'],a['roles'],supplies=prepare(s['cards'],a['roles'],a['family454'],p)
 s['weaponWear']=p['weaponWear'];a['shieldWear']=p['shieldWear']
 p.update(initialStamina=p['stamina'],initialSupplies=supplies)

def price(s,cid):
 from . import cards389 as e,traits489_rules as learned
 from app.domains.world.curse202 import combat_stamina
 effort=1 if cid=='redraw' else learned.stamina(s,cid,e.C[cid][1])
 return max(0,-combat_stamina(set(state(s)['curses']),-effort)) if effort else 0

def can_pay(s,cid):return not cid.startswith(('spell_','memory')) and state(s)['stamina']>=price(s,cid)

def spend(s,cid):
 if not can_pay(s,cid):
  from .cards389 import RuleError
  raise RuleError('Не хватает постоянных сил')
 state(s)['stamina']-=price(s,cid)

def retag_broken(s):
 # Reuse the already assigned jab/duck fallback after physical break.
 # A broken tool no longer represents source weapon/shield contribution.
 a=s['six439']
 if not s.get('weaponWear'):
  for i,role in enumerate(a['roles']):
   if role=='weapon' and s['cards'][i]=='jab':a['roles'][i]='body'
 if not a.get('shieldWear'):
  for i,role in enumerate(a['roles']):
   if role=='shield' and s['cards'][i]=='duck':a['roles'][i]='body'

def supplies_remaining(s):
 a=s['six439'];used=set(s['used'])
 return sum(role=='supply' and i not in used for i,role in enumerate(a['roles']))

def details(s):
 p=state(s);remain=supplies_remaining(s)
 return {'catalogVersion':'530-finite-teaching-v1','finiteTeaching':True,'baseRules':p['base'],
         'stamina':p['stamina'],'maxStamina':p['maxStamina'],'initialStamina':p['initialStamina'],
         'staminaSpent':p['initialStamina']-p['stamina'],'suppliesRemaining':remain,
         'suppliesSpent':p['initialSupplies']-remain,'redrawStamina':price(s,'redraw')}

def validate(s):
 p=state(s);a=s['six439'];remaining=supplies_remaining(s)
 assert 0<=p['stamina']<=p['initialStamina']<=p['maxStamina']
 assert 0<=remaining<=p['initialSupplies'] and 0<=s['weaponWear']<=p['weaponWear'] and 0<=a['shieldWear']<=p['shieldWear']
 assert all(role!='weapon' or s['cards'][i]!='jab' or s['weaponWear']>0 for i,role in enumerate(a['roles']))
 assert all(role!='shield' or s['cards'][i]!='duck' or a['shieldWear']>0 for i,role in enumerate(a['roles']))
