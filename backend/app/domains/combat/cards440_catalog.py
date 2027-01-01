"""Physical 6×3 catalogue. Native inventory authority remains with fate200/pack261.
Effects use existing cards389; this is a closed training quote, not an actual debit.
"""
from . import cards439 as core, cards389 as e
# Explicit, finite source families. The same action can appear in more than one physical instance.
WEAPON={
 'short':('cut','nick','chop','stab'), 'blunt':('knock','club','oak'),
 'long':('stab','aim','thrust'), 'staff':('knock','oak','aim','club'),
 'none':('jab','jab','duck'),
}
DEFENSE={'shield':('ward','rip','parry'), 'armor':('parry','knock'), 'boots':('sidestep','duck'), 'body':('duck','parry')}
SKILLS=('aim','counter','breath439','duck')

def build(char,items,size=24):
 from app.domains.world import fate200,curse202,relic252,pack261
 from app.domains.crafting import professions132,mastery
 from .cards390_sources import source
 from app.models.game import ItemCategory
 if size not in (18,24,30):raise e.RuleError('Размер комплекта недоступен')
 run=curse202.state(char);available=fate200.available_items(char,run,items)
 worn={i.equipped_slot:i for i in fate200.worn_items(char,run,available) if not relic252.code_of(i)}
 weapon=worn.get('MAIN_HAND');weapon=weapon if weapon and weapon.category==ItemCategory.WEAPON else None
 shield=worn.get('OFF_HAND');shield=shield if shield and shield.category==ItemCategory.ARMOR and fate200.stats(shield).get('block_chance_pct',0)>0 else None
 armor=worn.get('BODY');armor=armor if armor and armor.category==ItemCategory.ARMOR else None
 boots=worn.get('BOOTS');boots=boots if boots and boots.category==ItemCategory.ARMOR else None
 family=fate200.family(weapon) if weapon else 'none'
 selected=set(pack261.selection(char.narrative or {},available))
 wraps=[i for i in available if i.template_code in ('field_wrap','tonic') and pack261.eligible(i) and str(i.id) in selected and not fate200.protected(i) and mastery.stats(i).get('heal',0)>0]
 wraps=sorted(wraps,key=lambda i:str(i.id))[:max(1,size//6)]
 codes=[];roles=[];refs=[];heals={}
 def add(code,role,item=None):
  idx=len(codes);codes.append(code);roles.append(role);refs.append(str(item.id) if item else None);return idx
 def series(pool,n,role,item=None):
  for j in range(n):add(pool[j%len(pool)],role,item)
 a,d,t,_=core.scaled('balanced',size)
 series(WEAPON.get(family,WEAPON['none']),a,'weapon' if weapon and family in WEAPON and family!='none' else 'body',weapon if family!='none' and family in WEAPON else None)
 defense=[]
 for role,row in [('shield',shield),('armor',armor),('boots',boots)]:
  if row:defense.extend((c,role,row) for c in DEFENSE[role])
 if not defense:defense=[(c,'body',None) for c in DEFENSE['body']]
 for j in range(d):add(*defense[j%len(defense)])
 skills=SKILLS+ (('rush','finish') if professions132.rank(char,'hunter')>=professions132.FIELD_RANK else ())
 for i in wraps:
  idx=add('band' if i.template_code=='field_wrap' else 'tonic440','supply',i);heals[str(idx)]=int(mastery.stats(i)['heal'])
 series(skills,size-len(codes),'skill')
 meta={k:source(v) if v else None for k,v in [('weapon',weapon),('shield',shield),('armor',armor),('boots',boots),('wrap',next((i for i in wraps if i.template_code=='field_wrap'),None))]}
 meta['supplies']=[source(i) for i in wraps]
 # A is ambient-only. Active ready magic uses classic; no quote or experimental source.
 meta['magic']=None
 if meta['magic']:
  # Replace one ordinary physical weapon instance, never enlarge a deck.
  ix=next((k for k,role in reversed(list(enumerate(roles))) if role=='weapon'),None)
  if ix is not None:codes[ix]=meta['magic']['card'];roles[ix]='magic'
  else:meta['magic']=None
 return codes,{'roles':roles,'refs':refs,'heals':heals,'shieldWear':shield.durability if shield else 0},meta

def start(char,items,seed,*,size=24,retain=False,enemy='ordinary'):
 from .cards391_stats import derive
 from .cards392_enemies import args
 from .appearance_120 import combat_appearance
 from .visual186 import combat_kit186
 from app.domains.world import fate200,curse202,life153
 if enemy=='group':raise e.RuleError('Групповой бой требует отдельной приёмки')
 codes,meta,sources=build(char,items,size)
 stats,conditions=derive(char); capacity=max(0,min(4,stats['power']+1))
 s=e.start((1,0,0),seed,card_codes=codes,max_hp=max(1,min(72,char.max_hp)),power=capacity,mods=stats['mods'],sources=sources,**args(enemy),six={**meta,'retain':retain,'build':'native'})
 s['hp']=max(1,min(s['maxHp'],char.hp));s['conditions']=conditions
 s['weaponWear']=(sources['weapon'] or {}).get('durability',0);s['magic']=sources['magic'].copy() if sources['magic'] else None
 if sources['magic']:
  sources['magic']={k:v for k,v in sources['magic'].items() if k not in ('allocations','staminaAvailable','spent')}
 s['hero']=combat_appearance(char);s['heroKit']=combat_kit186(char,fate200.available_items(char,curse202.state(char),items),(sources['weapon'] or {}).get('uuid'),s['weaponWear'])
 life=life153.public(char.narrative);s['sparksAtStart']=life.get('sparks') if life.get('enabled') else None
 return s
