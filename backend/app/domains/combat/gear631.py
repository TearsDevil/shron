"""Closed 631 parity pilot. Only the residual *quality differential* is new.
The existing 483 baseline already has active defense. Never add base armor
as an extra layer or add the quality differential to a played shield card.
This contract is pinned per fight; old pins and unrelated modes are unchanged.
"""
import hashlib,json,math
from types import SimpleNamespace
from app.core.config import settings
from app.core.game_data import game_data_manager
from app.models.game import ItemCategory,ItemRarity
from app.domains.world import fate200,curse202
from app.domains.crafting import mastery,cudgel266

KEY='gear631'
ROLES={'weapon':'MAIN_HAND','armor':'BODY','shield':'OFF_HAND','boots':'BOOTS'}
TEMPLATES={'knotted_cudgel':('weapon',('TRASH','COMMON')),
 'hunter_spear':('weapon',('COMMON','FINE')),'iron_cleaver':('weapon',('COMMON','FINE')),
 'ember_brand':('weapon',('COMMON','FINE')),'polearm_pike':('weapon',('COMMON','FINE')),
 'hide_coat':('armor',('COMMON','FINE')),'bark_buckler':('shield',('COMMON','FINE')),
 'bast_lapti':('boots',('TRASH','COMMON'))}
EXACT_PLAIN={'knotted_cudgel','hunter_spear','iron_cleaver','ember_brand','hide_coat'}
NEW={'polearm_pike','hide_coat','bark_buckler','bast_lapti'}
CONTRACT={'rules':'631-quality-residual-v1','damage':'positive weapon classic delta; never unarmed/zero or after break',
 'defense':'residual after existing tactical block; round(residual*(1-actual armor))-round(residual*(1-canonical armor)); no other extra defense',
 'armorCap':.35,'wear':'native wear; no active source after break','roles':TEMPLATES,'six':[6,3],'migrate':False}
VERSION=CONTRACT['rules']+':'+hashlib.sha256(json.dumps(CONTRACT,sort_keys=True).encode()).hexdigest()[:16]
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def _stats_obj(row,stats,genes):
 return SimpleNamespace(template_code=row.template_code,category=row.category,equipped_slot=row.equipped_slot,quantity=1,durability=1,genetics={'stats':stats,'perks':genes})

def quote(i, *, extension711=False):
 templates={**TEMPLATES,'spiked_club':('weapon',('COMMON','FINE'))} if extension711 else TEMPLATES
 if i is None or i.template_code not in templates:return None
 if type(i.durability) is not int or type(i.max_durability) is not int or not 0<=i.durability<=i.max_durability or i.max_durability<=0:return None
 role,grades=templates[i.template_code]
 expected_category=ItemCategory.WEAPON if role=='weapon' else ItemCategory.ARMOR
 if i.category!=expected_category or i.quantity!=1 or i.equipped_slot!=ROLES[role] or i.rarity is None or fate200.protected(i) or fate200.variant(i)!=i.template_code:return None
 g=i.genetics or {}
 if not isinstance(g,dict):return None
 hist=g.get(cudgel266.META,{})
 if not isinstance(hist,dict) or not isinstance(hist.get('journey443',{}),dict) or hist.get('journey443',{}).get('discovered') or cudgel266.named(i) or g.get('active_skill') or fate200.incantation(i):return None
 cfg=game_data_manager.current;recipe=cfg.recipes_riddles.recipes.get(i.template_code)
 if not recipe or recipe.category!=i.category.value or recipe.equipped_slot!=i.equipped_slot:return None
 base=dict(recipe.base_stats);stats=mastery.stats(i);grade=cfg.balance.crafting.rarity_tiers[i.rarity.value];q=i.quality_score
 if type(q) is not int or not grade.min_q<=q<=grade.max_q:return None
 if not isinstance(stats,dict) or set(stats)!=set(base) or any(type(x) not in (int,float) or not math.isfinite(x) for x in stats.values()):return None
 materials=[x for x in (recipe.slots.base,recipe.slots.binding,recipe.slots.working_part) if x]
 plain=i.template_code in EXACT_PLAIN and i.rarity==ItemRarity.COMMON and stats==base and not g.get('perks') and 'materials' not in g
 if plain:
  # Prior 572 supports canonical equipment independent of legacy max durability.
  genes=[]
 else:
  if i.rarity.value not in grades or g.get('materials')!=materials:return None
  genes=[{'code':k,'modifiers':dict(cfg.get_perk(k).modifiers)} for k in list(dict.fromkeys(cfg.get_material(code).gene_perk for code in (recipe.slots.base,recipe.slots.working_part,recipe.slots.binding) if code and cfg.get_material(code).gene_perk))[:grade.inherited_perks_count]]
  perks=g.get('perks',[])
  if not isinstance(perks,list) or any(not isinstance(p,dict) for p in perks) or [{'code':p.get('code'),'modifiers':p.get('modifiers')} for p in perks]!=genes:return None
  if any((p['code'],set(p['modifiers'])) not in [('plait_grip',{'stamina_cost_mult'}),('splinter_bite',{'melee_damage_pct'})] for p in genes):return None
  for k,v in base.items():
   def scaled(j):
    n=v*grade.stat_multiplier*j
    return round(n,2) if isinstance(v,float) or n<10 else round(n)
   lo,hi=sorted((scaled(.95),scaled(1.05)))
   if not lo<=stats[k]<=hi:return None
  if i.max_durability!=max(8,round(recipe.base_durability*grade.durability_multiplier)):return None
 actual=mastery.benefits([_stats_obj(i,stats,genes)]);baseline=mastery.benefits([_stats_obj(i,base,[])])
 if extension711 and i.template_code=='spiked_club':
  # The identical blunt-card family is anchored to the canonical cudgel.
  # Include the stronger club's actual native melee benefit once, not just
  # its quality differential within the club template.
  baseline=mastery.benefits([_stats_obj(i,dict(cfg.recipes_riddles.recipes['knotted_cudgel'].base_stats),[])])
 data={'uuid':str(i.id),'template':i.template_code,'rarity':i.rarity.value,'quality':q,'maxDurability':i.max_durability}
 return {**data,'fingerprint':digest({**data,'stats':stats,'genes':genes,'materials':g.get('materials'),'slot':i.equipped_slot}),
  'plain':plain,'armorActual':stats.get('armor',0),'armorBase':base.get('armor',0),
  'attackActual':round(actual[0]*45),'attackBase':round(baseline[0]*45)}

def profile(char,items):
 if not settings.enable_card631_quality:return None
 worn=[i for i in curse202.suppress_weapon(char,fate200.available_items(char,curse202.state(char),items)) if i.equipped_slot and i.durability>0]
 if len({i.equipped_slot for i in worn})!=len(worn):return None
 rows={}
 for i in worn:
  q=quote(i)
  if q is None:return None
  rows[TEMPLATES[i.template_code][0]]=q
 if not any(q['template'] in NEW and not q['plain'] for q in rows.values()):return None
 if any(q['attackActual'] or q['attackBase'] for role,q in rows.items() if role!='weapon'):return None
 return {'contract':VERSION,'rows':rows,'armorWear':next((i.durability for i in worn if i.equipped_slot=='BODY'),0)}

def active(b):return KEY in (b.get('six439') or {})

def valid(b):
 try:
  a=b['six439'];pin=a[KEY];rows=pin['rows']
  if set(pin)!= {'contract','rows','armorWear'} or pin['contract']!=VERSION or not isinstance(rows,dict) or not rows or set(rows)-set(ROLES):return False
  if not all((b['sources'].get(role) is not None)==(role in rows) for role in ROLES):return False
  for role,q in rows.items():
   source=b['sources'][role]
   if set(q)!={'uuid','template','rarity','quality','maxDurability','fingerprint','plain','armorActual','armorBase','attackActual','attackBase'}:return False
   if q['template'] not in TEMPLATES or TEMPLATES[q['template']][0]!=role or not all(q[k]==source[k] for k in ('uuid','template','rarity','quality','maxDurability')):return False
   if type(q['plain']) is not bool or len(q['fingerprint'])!=64:return False
   if any(type(q[k]) not in (int,float) or not math.isfinite(q[k]) or not 0<=q[k]<=20 for k in ('armorActual','armorBase')):return False
   if any(type(q[k]) is not int or not 0<=q[k]<=13 for k in ('attackActual','attackBase')):return False
   if role!='weapon' and (q['attackActual'] or q['attackBase']):return False
   if role not in a['roles'] or not all(ref==q['uuid'] for r,ref in zip(a['roles'],a['refs']) if role==r):return False
  if not any(q['template'] in NEW and not q['plain'] for q in rows.values()):return False
  return type(pin['armorWear']) is int and 0<=pin['armorWear']<=((rows.get('armor') or {}).get('maxDurability',0))
 except (KeyError,TypeError,AttributeError,ValueError):return False

def condition(b,role):
 a=b['six439']
 return {'weapon':b.get('weaponWear',0),'shield':a.get('shieldWear',0),'armor':a[KEY]['armorWear'],'boots':(b['sources'].get('boots') or {}).get('durability',0)}[role]

def _checked(b):
 if not valid(b):
  from .cards389 import RuleError
  raise RuleError('Закреплённое качество снаряжения изменилось')
 return b['six439'][KEY]['rows']

def damage(b,k,dmg):
 if not active(b):return dmg
 rows=_checked(b);q=rows.get('weapon')
 if q and dmg>0 and type(k) is int and b['six439']['roles'][k]=='weapon' and condition(b,'weapon')>0 and b['cards'][k]!='jab':
  return max(0,dmg+q['attackActual']-q['attackBase'])
 return dmg

def correction(b,residual):
 if not active(b) or residual<=0:return 0
 rows=_checked(b)
 actual=min(.35,sum(q['armorActual']*.035 for r,q in rows.items() if condition(b,r)>0))
 base=min(.35,sum(q['armorBase']*.035 for r,q in rows.items() if condition(b,r)>0))
 return round(residual*(1-actual))-round(residual*(1-base))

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
