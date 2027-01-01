"""Versioned actual-weapon differential for standard spear, cleaver and staff crafts.

Uses the existing classic contribution rounded by the existing *45 formula,
relative to the plain canonical recipe already represented by 483. It never
adds a whole second weapon bonus, changes the card deck, or pays resources.
"""
import hashlib,json,math
from types import SimpleNamespace
from app.core.config import settings
from app.core.game_data import game_data_manager
from app.models.game import ItemCategory,ItemRarity
from app.domains.world import fate200,curse202
from app.domains.crafting import mastery,cudgel266

KEY='gear603'
RECIPES={'hunter_spear':('hazel_rod','wolf_sinew','wolf_fang'),'iron_cleaver':('bog_oak','rawhide_strap','iron_strip'),'ember_brand':('bog_oak','wolf_sinew','forged_spike')}
GRADES=(ItemRarity.COMMON,ItemRarity.FINE)
CONTRACT={'rules':'603-native-quality-v1','profile':'standard spear, cleaver and staff COMMON/FINE exact no-catalyst native craft','source':'one physical working weapon UUID','formula':'classic round(mastery.benefits([weapon]).attack*45) minus canonical plain recipe same formula','order':'after existing positive tactical damage, before wear; never body/skill/zero/broken','noNewStat':True,'noMigration':True}
VERSION=CONTRACT['rules']+':'+hashlib.sha256(json.dumps(CONTRACT,sort_keys=True).encode()).hexdigest()[:16]

def fingerprint(data):return hashlib.sha256(json.dumps(data,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def plain_stats(item,stats,perks):
 return SimpleNamespace(template_code=item.template_code,category=item.category,quantity=1,equipped_slot='MAIN_HAND',durability=1,genetics={'stats':stats,'perks':perks})

def quote(item):
 """Existing server-authored craft record, not a client quote. Strictly
 narrow: both observed grades of the exact native default recipe only."""
 if (item is None or item.template_code not in RECIPES or item.category!=ItemCategory.WEAPON or item.quantity!=1 or item.equipped_slot!='MAIN_HAND' or item.rarity not in GRADES or fate200.protected(item) or fate200.variant(item)!=item.template_code):return None
 g=item.genetics or {}
 if not isinstance(g,dict):return None
 carried=g.get(cudgel266.META,{})
 if not isinstance(carried,dict) or not isinstance(carried.get('journey443',{}),dict) or carried.get('journey443',{}).get('discovered') or cudgel266.named(item) or g.get('active_skill') or fate200.incantation(item):return None
 cfg=game_data_manager.current;recipe=cfg.recipes_riddles.recipes.get(item.template_code)
 materials=RECIPES[item.template_code]
 if not recipe or (recipe.slots.base,recipe.slots.binding,recipe.slots.working_part)!=materials or g.get('materials')!=list(materials):return None
 grade=cfg.balance.crafting.rarity_tiers[item.rarity.value];q=item.quality_score
 if not isinstance(q,int) or not grade.min_q<=q<=grade.max_q:return None
 # Native craft priority BASE then BINDING, with grade's inherited count.
 genes=list(dict.fromkeys(cfg.get_material(code).gene_perk for code in (materials[0],materials[2],materials[1]) if cfg.get_material(code).gene_perk))[:grade.inherited_perks_count]
 expected=[{'code':k,'modifiers':dict(cfg.get_perk(k).modifiers)} for k in genes]
 perks=g.get('perks',[])
 if not isinstance(perks,list) or any(not isinstance(p,dict) for p in perks) or [{'code':p.get('code'),'modifiers':p.get('modifiers')} for p in perks]!=expected:return None
 # Only classic attack-valued gene is covered by this measured pair.
 if any(p['code']!='splinter_bite' or set(p['modifiers'])!={'melee_damage_pct'} for p in expected):return None
 base=dict(recipe.base_stats);actual=mastery.stats(item)
 if not isinstance(actual,dict) or set(actual)!=set(base):return None
 for k,v in base.items():
  x=actual[k]
  if type(x) not in (int,float) or not math.isfinite(x):return None
  def scaled(j):
   n=v*grade.stat_multiplier*j
   return round(n,2) if isinstance(v,float) or n<10 else round(n)
  lo,hi=sorted((scaled(.95),scaled(1.05)))
  if not lo<=x<=hi:return None
 baseline=round(mastery.benefits([plain_stats(item,base,[])])[0]*45)
 actual_bonus=round(mastery.benefits([plain_stats(item,actual,expected)])[0]*45)
 # Both expected grades use only stat multiplier for durability. A real repair
 # preserves max; a different, unproved maximum is a classic fallback.
 if item.max_durability!=max(8,round(recipe.base_durability*grade.durability_multiplier)):return None
 data={'uuid':str(item.id),'template':item.template_code,'rarity':item.rarity.value,'quality':q,'stats':actual,'perks':expected,'materials':g['materials'],'maxDurability':item.max_durability}
 return {'contract':VERSION,'uuid':data['uuid'],'template':data['template'],'rarity':data['rarity'],'quality':q,'maxDurability':item.max_durability,'sourceFingerprint':fingerprint(data),'classicActual':actual_bonus,'classicBaseline':baseline,'delta':actual_bonus-baseline}

def profile(char,items):
 from . import parity572,gear586
 allowed,p=gear586.profile(char,items)
 if allowed:return allowed,p
 if not settings.enable_card603_quality:return False,None
 run=curse202.state(char);w=fate200.actual_weapon(char,run,items)
 if w is None or w.durability<=0:return False,None
 if len([i for i in fate200.available_items(char,run,items) if i.equipped_slot=='MAIN_HAND' and i.durability>0])!=1:return False,None
 p=quote(w)
 if not p or not parity572.compatible(char,[i for i in items if i.id!=w.id]):return False,None
 if p['classicActual']!=round(mastery.benefits([w])[0]*45):return False,None
 return True,p

def valid(b):
 try:
  a=b['six439'];p=a[KEY];w=b['sources']['weapon']
  return (set(p)=={'contract','uuid','template','rarity','quality','maxDurability','sourceFingerprint','classicActual','classicBaseline','delta'} and p['contract']==VERSION and p['template'] in RECIPES and p['rarity'] in ('COMMON','FINE') and all(p[k]==w[k] for k in ('uuid','template','rarity','quality','maxDurability')) and isinstance(p['sourceFingerprint'],str) and len(p['sourceFingerprint'])==64 and all(type(p[k]) is int and 0<=p[k]<=13 for k in ('classicActual','classicBaseline')) and type(p['delta']) is int and p['delta']==p['classicActual']-p['classicBaseline'] and all(ref==p['uuid'] for ref,role in zip(a['refs'],a['roles']) if role=='weapon'))
 except (KeyError,TypeError,AttributeError):return False

def damage(s,k,dmg):
 a=s.get('six439') or {}
 if KEY not in a:return dmg
 if not valid(s):
  from .cards389 import RuleError
  raise RuleError('Закреплённое качество оружия изменилось')
 if dmg>0 and type(k) is int and a['roles'][k]=='weapon' and s.get('weaponWear',0)>0 and s['cards'][k]!='jab':
  return max(0,dmg+a[KEY]['delta'])
 return dmg
