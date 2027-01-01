"""Four approved author-014 prototypes; never a canonical or native encounter.

These scalar observations follow completed turns and actually played cards.
No hidden draw/RNG inspection, new inventory, native death, or world effects.
"""
import json, hashlib

PROTOTYPES={
 'tag_guard':('ordinary','Бирочный сторож'),
 'boundary_debtor':('heavy','Межевой должник'),
 'marsh_leaper':('fast','Топник-прыгун'),
 'narrow_causeway':('ordinary','Узкая гать над чёрным омутом'),
}
CONTRACT={
 'rules':'500-prototypes-v1','base':'483-contact-v1:ac5ee2373367651c',
 'prototypes':PROTOTYPES,
 'tag_defensive_turns':2,'tag_pressure':4,'tag_extra_wear':1,'tag_worn_divisor':2,
 'tag_reach_opening':2,'stone_extra_wear':1,'stone_blunt_bonus':2,
 'leaper_wide_penalty':2,'leaper_landing_bonus':2,'leaper_unguarded_pressure':2,
 'causeway_balance_max':2,'causeway_wide_num':1,'causeway_wide_den':2,
 'causeway_incoming':3,'causeway_reach_bonus':2,
}
VERSION=CONTRACT['rules']+':'+hashlib.sha256(json.dumps(CONTRACT,sort_keys=True,ensure_ascii=False).encode()).hexdigest()[:16]
WIDE={'chop','finish','club','c454_002','c454_022'}
REACH={'c454_031','c454_038','stab'}
SHORT={'c454_021','c454_026'}
ANCHOR={'ward','c454_053','parry','duck'}
MOVE={'c454_081','sidestep'}
BLUNT={'c454_001','c454_002','c454_003','club'}

def active(s):return s.get('version')==VERSION and bool(s.get('six439'))
def state(s):return s['six439']['prototype500']
def kind(s):return state(s)['id']

def init(s):
 from app.core.config import settings
 a=s['six439'];v=a.get('prototype500')
 if not (settings.enable_card500 and isinstance(v,dict) and set(v)=={'id'} and v['id'] in PROTOTYPES
         and PROTOTYPES[v['id']][0]==s['enemyKind'] and not a.get('road454')
         and a.get('build') in ('balanced','attack','guard','survival') and not s.get('sources')):
  raise ValueError('Только закрытая учебная проба 500')
 v.update(patient=0,press=False,landing=False,nextLanding=False,anchored=False,imbalance=0,
          shieldStart=None,extraShield=0,extraWeapon=0,tagTurns=0,landingTurns=0,offBalanceTurns=0)

def reset(s):
 p=state(s);p['press']=p['patient']>=CONTRACT['tag_defensive_turns'];p['landing']=p['nextLanding'];p['nextLanding']=False
 p['anchored']=False
 p['imbalance']=max(0,p['imbalance']-1)
 if p['press']:p['tagTurns']+=1
 if p['landing']:p['landingTurns']+=1

def attack(s,cid,dmg,marked,counter):
 p=state(s);a=s['six439'];family=a.get('family454');first=a['attacks468']==1
 if not dmg:return 0
 if kind(s)=='tag_guard' and p['press'] and first and cid in REACH and family=='long':
  return dmg+CONTRACT['tag_reach_opening']
 if kind(s)=='boundary_debtor' and s['intent']=='brace' and cid in BLUNT and family=='blunt' and not counter:
  return dmg+CONTRACT['stone_blunt_bonus']
 if kind(s)=='marsh_leaper':
  if s['intent']=='heavy' and cid in WIDE and not (marked or counter or a['mobile468']):
   return max(0,dmg-CONTRACT['leaper_wide_penalty'])
  if p['landing'] and first and (cid in REACH or cid in SHORT and a['mobile468']):
   return dmg+CONTRACT['leaper_landing_bonus']
 if kind(s)=='narrow_causeway':
  if cid in WIDE and not (p['anchored'] or counter):
   return dmg*CONTRACT['causeway_wide_num']//CONTRACT['causeway_wide_den']
  if first and cid in REACH and p['anchored']:
   return dmg+CONTRACT['causeway_reach_bonus']
 return dmg

def after_play(s,cid):
 if kind(s)!='narrow_causeway':return
 p=state(s)
 if cid in ANCHOR:
  p['anchored']=True;p['imbalance']=max(0,p['imbalance']-1)
 elif cid in MOVE or cid in WIDE:
  if not p['anchored']:p['imbalance']=min(CONTRACT['causeway_balance_max'],p['imbalance']+1)

def incoming(s,base):
 p=state(s);a=s['six439']
 if s['intent']=='brace':return base
 if kind(s)=='tag_guard' and p['press'] and not a['attacks468']:return base+CONTRACT['tag_pressure']
 if kind(s)=='marsh_leaper' and s['intent']=='heavy' and a['attacks468'] and not (a['mobile468'] or a['guarded468']):
  return base+CONTRACT['leaper_unguarded_pressure']
 if kind(s)=='narrow_causeway':return base+CONTRACT['causeway_incoming']*p['imbalance']
 return base

def finish_turn(s,incoming,block):
 p=state(s);a=s['six439']
 if kind(s)=='tag_guard':
  # a completed defense-only turn, not selection of a defense card in the hand
  p['patient']=min(CONTRACT['tag_defensive_turns'],p['patient']+1) if not a['attacks468'] and block>0 else 0
 if kind(s)=='marsh_leaper':p['nextLanding']=s['intent']=='heavy'
 if kind(s)=='narrow_causeway' and p['imbalance']:p['offBalanceTurns']+=1

def weapon_wear(s,cid,wear):
 # Called only by the actual physical weapon wear path, after a damaging strike.
 p=state(s)
 if kind(s)=='boundary_debtor' and s['intent']=='brace' and cid not in BLUNT and cid!='jab':
  extra=min(max(0,s['weaponWear']-wear),CONTRACT['stone_extra_wear']);p['extraWeapon']+=extra
  return wear+extra
 return wear

def shield_wear(s,wear):
 # Existing shield absorber calls this only after real block was consumed.
 p=state(s);a=s['six439'];remaining=a['shieldWear']
 if p['shieldStart'] is None:p['shieldStart']=remaining
 if kind(s)=='tag_guard' and p['press'] and s['intent']!='brace' and remaining*CONTRACT['tag_worn_divisor']<=p['shieldStart']:
  extra=min(max(0,remaining-wear),CONTRACT['tag_extra_wear']);p['extraShield']+=extra
  return wear+extra
 return wear

INTENT={
 'tag_guard':{'strike':'Перебирает берестяные бирки, ведёт топор наискось.','heavy':'Присел, поднимая тяжёлый топор для широкого замаха.','brace':'Прижал топор к груди, выставил обух.'},
 'boundary_debtor':{'strike':'Стиснул обломок камня, толкает его от груди.','heavy':'Медленно поднимает межевой камень над головой.','brace':'Плотно выставил камень перед грудью; лезвие встретит каменный заслон.'},
 'marsh_leaper':{'strike':'Сжался на кочке, ищет другую опору.','heavy':'Подобрал колени под грудь, готовится к прыжку.','brace':'Отпрыгивает из-под замаха.'},
 'narrow_causeway':{'strike':'Прогнивший настил прогибается; враг целится в равновесие.','heavy':'Вода плещет под сапогами, враг собирается толкнуть.','brace':'Противник сместился к краю настила.'},
}

def tell(s,base):
 p=state(s);k=kind(s);parts=[INTENT[k][s['intent']]]
 if k=='tag_guard' and p['press']:parts.append('После затяжной обороны сторож перестал считать бирки и ищет слабое место в прикрытии.')
 if k=='marsh_leaper' and p['landing']:parts.append('Только что приземлился, коротко ищет опору.')
 if k=='narrow_causeway':
  parts.append('Широкий замах или резкая смена позиции раскачивают гать. Прикрытие даёт опору.')
  if p['imbalance']:parts.append('Настил шатается под ногами; равновесие ещё не восстановилось.')
 return ' '.join(parts+[base])

def description(s,cid,base):
 k=kind(s)
 if k=='boundary_debtor' and cid in BLUNT:return base+' Дробящий удар не встречает каменный заслон так, как лезвие.'
 if k=='narrow_causeway' and cid in ANCHOR:return base+' На настиле помогает вновь найти опору.'
 return base

def details(s):
 p=state(s)
 return {'catalogVersion':'500-prototypes-v1','prototype':p['id'],'prototypeName':PROTOTYPES[p['id']][1],
         'prototypePosture':'pressure' if p['press'] else 'landing' if p['landing'] else 'unstable' if p['imbalance'] else 'normal'}
