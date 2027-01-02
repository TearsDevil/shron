"""007-character 6×3; shares native 440 ownership and existing engine effects."""
from copy import deepcopy
from . import cards439 as core, cards389 as e,cards454_rules as r
from .cards392_enemies import args
VERSION=r.VERSION
WEAPON={'blunt':('c454_001','c454_002','c454_003'), 'short':('c454_021','c454_022','c454_026'), 'long':('c454_031','stab','c454_038'), 'staff':('oak',), 'none':('jab',)}
DEFENSE={'shield':('ward','c454_053'),'armor':('parry',),'boots':('c454_081',),'body':('duck',)}
TACTIC=('c454_103','c454_101')

def tactic_pool(family,policy='useful-v1'):
 # Mark has a payoff only for the spear's marked attack in this slice.
 # Draft policy remains replayable for benchmark reproduction, never a native
 # admission option; a saved physical deck is already pinned in state.
 if policy=='draft':return TACTIC
 if policy!='useful-v1':raise e.RuleError('Неизвестный учебный набор')
 return TACTIC if family=='long' else ('duck','c454_101')

def remap(codes,meta,family):
 counts={};out=[]
 for card,role in zip(codes,meta['roles']):
  options=WEAPON.get(family,WEAPON['none']) if role=='weapon' else DEFENSE.get(role) if role not in ('skill','magic','supply') else tactic_pool(family) if role=='skill' else None
  if role=='body' and card in ('jab','duck'):
   # 440's unarmed source interleaves jab and duck in its attack allocation;
   # keep these as distinct cards, not hybrid, no phantom weapon.
   options=(card,)
  if options:
   n=counts.get(role,0);card=options[n%len(options)];counts[role]=n+1
  out.append(card)
 return out

def start_fixture(build='balanced',enemy='ordinary',seed=1,size=24,retain=False,hp=None,power=None,*,supplies=True,mods=None,deck_policy='useful-v1',_rules=None,_family=None,_prototype=None,_finite=None,hand_rules=None):
 counts=core.scaled(build,size);family={'balanced':'blunt','attack':'short','guard':'blunt','survival':'long'}[build] if _family is None else _family
 if family not in WEAPON:raise e.RuleError('Неизвестный физический источник')
 defense={'balanced':('ward','c454_053','parry','c454_081'),'attack':('parry','duck'),'guard':('ward','c454_053','parry'),'survival':('c454_081','duck','parry')}[build]
 codes=[];roles=[];tactics=tactic_pool(family,deck_policy)
 for pool,n,role in zip((WEAPON[family] if family!='none' else ('jab','duck'),defense,tactics,('band',) if supplies else tactics),counts,('weapon' if family!='none' else 'body','defense','skill','supply' if supplies else 'skill')):
  codes.extend(pool[i%len(pool)] for i in range(n));roles.extend([role]*n)
 return e.start((1,0,0),seed,card_codes=codes,max_hp=72 if hp is None else hp,power=4 if power is None else power,mods=mods or {},**args(enemy),six={'rule':_rules or VERSION,'retain':retain,'roles':roles,'build':build,'refs':[None]*size,'deckPolicy454':deck_policy,**({core.HAND_KEY:hand_rules} if hand_rules is not None else {}),**({'family454':family} if _rules else {}),**({'prototype500':{'id':_prototype}} if _prototype is not None else {}),**({'finite530':_finite} if _finite is not None else {})})

def build(char,items,size=24,*,magic=True,road=False,_rules=None):
 from .cards440_catalog import build as old_build
 from app.domains.world import fate200
 codes,meta,sources=old_build(char,items,size)
 weap=next((i for i in items if str(i.id)==(sources.get('weapon') or {}).get('uuid')),None)
 family=fate200.family(weap) if weap else 'none'
 if not magic or (road and not _rules):
  for k,role in enumerate(meta['roles']):
   if role=='magic':meta['roles'][k]='weapon';codes[k]='jab'
  sources['magic']=None
 if road:
  for k,code in enumerate(codes):
   if code=='tonic440':
    codes[k]='c454_103';meta['roles'][k]='skill';meta['refs'][k]=None;meta['heals'].pop(str(k),None)
  sources['supplies']=[s for s in sources['supplies'] if s['template']=='field_wrap']
 codes=remap(codes,meta,family)
 meta['rule']=VERSION;meta['family454']=family;meta['deckPolicy454']='useful-v1'
 return codes,meta,sources

def start(char,items,seed,*,size=24,retain=False,enemy='ordinary',enemy_hp=None,enemy_rules=None,magic=True,road=False,_rules=None,hand_rules=None,_body_parry714=False,_mire_layout714=None):
 from .cards391_stats import derive
 from .appearance_120 import combat_appearance
 from .visual186 import combat_kit186
 from app.domains.world import fate200,curse202,life153
 if road and enemy!='ordinary' and not _rules:raise e.RuleError('Нативная арена пока только обычная дорожная')
 codes,meta,sources=build(char,items,size,magic=magic,road=road,_rules=_rules)
 if _body_parry714:
  # Only the isolated Mire P2 successor requests this. Replace every other
  # pre-shuffle body slot with the already-existing 440 parry; never consult
  # RNG or the dealt hand and do not touch any old/native ambient admission.
  body=[i for i,role in enumerate(meta['roles']) if role=='body' and codes[i]=='duck']
  for i in body[1::2]:codes[i]='parry'
  meta['bodyParry714']=True
 if _mire_layout714 is not None:_mire_layout714(codes,meta,sources)
 stats,conditions=derive(char);capacity=max(0,min(4,stats['power']+1))
 profile=args(enemy).copy()
 if enemy_hp is not None:profile['enemy_hp']=enemy_hp
 if enemy_rules is not None:profile['enemy_rules']=deepcopy(enemy_rules)
 s=e.start((1,0,0),seed,card_codes=codes,max_hp=max(1,char.max_hp if road else min(72,char.max_hp)),power=capacity,mods=stats['mods'],sources=sources,**profile,six={**meta,'rule':_rules or VERSION,'retain':retain,'build':'native','road454':road,**({core.HAND_KEY:hand_rules} if hand_rules is not None else {})})
 s['hp']=max(1,min(s['maxHp'],char.hp));s['conditions']=conditions
 s['weaponWear']=(sources['weapon'] or {}).get('durability',0);s['magic']=deepcopy(sources['magic'])
 if sources['magic']:sources['magic']={k:v for k,v in sources['magic'].items() if k not in ('allocations','staminaAvailable','spent')}
 s['hero']=combat_appearance(char);s['heroKit']=combat_kit186(char,fate200.available_items(char,curse202.state(char),items),(sources['weapon'] or {}).get('uuid'),s['weaponWear'])
 life=life153.public(char.narrative);s['sparksAtStart']=life.get('sparks') if life.get('enabled') else None
 return s

play=core.play
end=core.end
redraw=core.redraw
retreat=core.retreat
legal=core.legal
incoming=core.incoming
projection=core.projection
