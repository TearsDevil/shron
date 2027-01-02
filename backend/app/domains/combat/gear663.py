"""Release 663: one native armor calculation on remaining incoming damage.
Pinned new ambient encounters only. 560/586/603/631 continue their old rules.
No relic effects, hidden deck adjustments, new cards, or stat/rarity changes.
"""
import hashlib,json,math
from app.core.config import settings
from app.domains.world import fate200,curse202
from . import gear631

KEY='gear663'
ROLES=gear631.ROLES
CONTRACT={'rules':'663-native-residual-v1','sources':'exact gear631 recipes/canonical roles, including empty kit; exact wraps',
 'attack':'existing classic weapon delta before tactical brace/penetration; only positive armed attacks',
 'defense':'active block first, native armor once on residual: round(residual*(1-min(.35,sum(armor)*.035)))',
 'healing':'native field_wrap amount with saga bonus, integer round, cap current missing HP; exact UUID',
 'wear':'actual native condition; broken source has no contribution','limits':[6,3],'migrate':False}
VERSION=CONTRACT['rules']+':'+hashlib.sha256(json.dumps(CONTRACT,sort_keys=True).encode()).hexdigest()[:16]

CONTRACT711={**CONTRACT,'rules':'711-spiked-club-v1','only':'Blackwoods retained-hand ambient; canonical COMMON/FINE crafted spiked_club','attack':'actual native club melee contribution relative to canonical blunt cudgel anchor, once','cudgelAttackAnchor':4,'limits':[5,3]}
VERSION711=CONTRACT711['rules']+':'+hashlib.sha256(json.dumps(CONTRACT711,sort_keys=True).encode()).hexdigest()[:16]

def profile(char,items,*,extension711=False):
 if not settings.enable_card663_release:return None
 worn=[i for i in curse202.suppress_weapon(char,fate200.available_items(char,curse202.state(char),items)) if i.equipped_slot and i.durability>0]
 if len({i.equipped_slot for i in worn})!=len(worn):return None
 rows={}
 use711=extension711 and any(i.template_code=='spiked_club' for i in worn)
 for i in worn:
  q=gear631.quote(i,extension711=use711)
  if q is None:return None
  rows[('weapon' if use711 and i.template_code=='spiked_club' else gear631.TEMPLATES[i.template_code][0])]=q
 if any(q['attackActual'] or q['attackBase'] for role,q in rows.items() if role!='weapon'):return None
 return {'contract':VERSION711 if use711 else VERSION,'rows':rows,'armorWear':next((i.durability for i in worn if i.equipped_slot=='BODY'),0),'supplyQuotes':{}}

def quote_wrap(i,raw,region):
 from app.models.game import ItemCategory
 from app.domains.crafting import mastery
 from app.domains.world.expedition import field_heal_amount
 if (i is None or i.template_code!='field_wrap' or i.category!=ItemCategory.CONSUMABLE or
     i.quantity!=1 or i.equipped_slot or fate200.protected(i)):return None
 heal=mastery.stats(i).get('heal')
 if type(heal) not in (int,float) or not math.isfinite(heal) or not 0<heal<=100:return None
 amount=field_heal_amount(i,raw,region)
 if not 0<=amount<=120:return None
 return {'uuid':str(i.id),'amount':amount,'fingerprint':gear631.digest({'uuid':str(i.id),'baseHeal':heal,'quantity':i.quantity,'template':i.template_code})}

def active(b):return KEY in (b.get('six439') or {})

def valid(b):
 try:
  a=b['six439'];pin=a[KEY];rows=pin['rows'];quotes=pin['supplyQuotes']
  if set(pin)!={'contract','rows','armorWear','supplyQuotes'} or pin['contract'] not in (VERSION,VERSION711) or not isinstance(rows,dict) or set(rows)-set(ROLES):return False
  use711=pin['contract']==VERSION711
  templates={**gear631.TEMPLATES,'spiked_club':('weapon',('COMMON','FINE'))} if use711 else gear631.TEMPLATES
  if use711 and (rows.get('weapon',{}).get('template')!='spiked_club' or rows['weapon']['rarity'] not in ('COMMON','FINE') or rows['weapon'].get('plain') is not False or rows['weapon'].get('attackBase')!=CONTRACT711['cudgelAttackAnchor']):return False
  if not all((b['sources'].get(role) is not None)==(role in rows) for role in ROLES):return False
  for role,q in rows.items():
   source=b['sources'][role]
   if set(q)!={'uuid','template','rarity','quality','maxDurability','fingerprint','plain','armorActual','armorBase','attackActual','attackBase'}:return False
   if q['template'] not in templates or templates[q['template']][0]!=role or not all(q[k]==source[k] for k in ('uuid','template','rarity','quality','maxDurability')):return False
   if type(q['plain']) is not bool or len(q['fingerprint'])!=64:return False
   if any(type(q[k]) not in (int,float) or not math.isfinite(q[k]) or not 0<=q[k]<=20 for k in ('armorActual','armorBase')):return False
   if any(type(q[k]) is not int or not 0<=q[k]<=13 for k in ('attackActual','attackBase')):return False
   if role!='weapon' and (q['attackActual'] or q['attackBase']):return False
   if role not in a['roles'] or not all(ref==q['uuid'] for r,ref in zip(a['roles'],a['refs']) if role==r):return False
  if not type(pin['armorWear']) is int or not 0<=pin['armorWear']<=((rows.get('armor') or {}).get('maxDurability',0)):return False
  supply_indices={str(k) for k,role in enumerate(a['roles']) if role=='supply'}
  if not isinstance(quotes,dict) or set(quotes)!=supply_indices or set(a['heals'])!=supply_indices:return False
  if len(quotes)>4 or len({q['uuid'] for q in quotes.values()})!=len(quotes):return False
  if {q['uuid'] for q in quotes.values()}!={s['uuid'] for s in b['sources']['supplies']}:return False
  return all(set(q)=={'uuid','amount','fingerprint'} and q['uuid']==a['refs'][int(k)] and type(q['amount']) is int and 0<=q['amount']<=120 and q['amount']==a['heals'][k] and len(q['fingerprint'])==64 for k,q in quotes.items())
 except (KeyError,TypeError,AttributeError,ValueError):return False

def condition(b,role):
 a=b['six439']
 return {'weapon':b.get('weaponWear',0),'shield':a.get('shieldWear',0),'armor':a[KEY]['armorWear'],'boots':(b['sources'].get('boots') or {}).get('durability',0)}[role]

def _checked(b):
 if not valid(b):
  from .cards389 import RuleError
  raise RuleError('Закреплённое снаряжение изменилось')
 return b['six439'][KEY]['rows']

def damage(b,k,dmg):
 if not active(b):return dmg
 q=_checked(b).get('weapon')
 if q and dmg>0 and type(k) is int and b['six439']['roles'][k]=='weapon' and condition(b,'weapon')>0 and b['cards'][k]!='jab':
  return max(0,dmg+q['attackActual']-q['attackBase'])
 return dmg

def residual(b,harm):
 if not active(b) or harm<=0:return harm
 rows=_checked(b)
 # Exact existing native ambient armor formula, only on still unblocked
 # damage. No parallel differential, no shield-quality block addition.
 native_armor=min(.35,sum(q['armorActual'] for r,q in rows.items() if condition(b,r)>0)*.035)
 return round(harm*(1-native_armor))

def sync_armor(b,n):
 if not active(b):return
 rows=_checked(b)
 if 'armor' not in rows:return
 if type(n) is not int or n<0 or n>b['six439'][KEY]['armorWear']:
  from .cards389 import RuleError
  raise RuleError('Некорректный износ брони')
 b['six439'][KEY]['armorWear']=n
 if not n:
  for k,role in enumerate(b['six439']['roles']):
   if role=='armor':b['cards'][k]='duck'
