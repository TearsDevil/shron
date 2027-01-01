"""One private contextual spear gate; candidate, not an approved native rule.

The existing physical marked attack may use a proven local opening instead
of a mark. Never grants a mark, damage bonus, card, action, native admission
or global family mutation. No source state or hidden future hand is read.
"""
from hashlib import sha256
import json
from . import cards500_rules as base

PROTOTYPES=('marsh_leaper','narrow_causeway')
CONTRACT={'rules':'514-earned-reach-v1','base':base.VERSION,'card':'c454_038',
          'family':'long','prototypes':PROTOTYPES,
          'marsh_leaper':('completed heavy landing','actual earned counter still open'),
          'narrow_causeway':('actual anchor played this turn',),
          'requires':'actual physical weapon card in current hand, existing effort and once-turn gate, working weapon, not group',
          'no_mark':True,'no_extra_damage':True,'native':False}
VERSION=CONTRACT['rules']+':'+sha256(json.dumps(CONTRACT,sort_keys=True,ensure_ascii=False).encode()).hexdigest()[:16]

def active(s):return s.get('version')==VERSION and bool(s.get('six439'))

def applies(s):
 from . import cards530_rules as finite
 return active(s) or finite.uses_reach(s)

def init(s):
 from app.core.config import settings
 a=s['six439']
 if not (settings.enable_card514 and settings.enable_card500 and base.kind(s) in PROTOTYPES
         and a.get('family454')=='long' and not a.get('road454') and not s.get('sources') and not s.get('targets')):
  raise ValueError('Только закрытая копейная проба 514')

def open_window(s):
 if not applies(s) or s.get('weaponWear',0)<=0:return False
 a=s['six439'];p=base.state(s)
 return ((p['id']=='marsh_leaper' and p['landing'] and a['counter468'])
        or (p['id']=='narrow_causeway' and p['anchored']))

def earned(s,k,cid,target_id=None):
 if not applies(s) or s.get('targets') or target_id is not None or cid!=CONTRACT['card']:return False
 a=s['six439']
 return bool(a.get('family454')=='long' and type(k) is int and k in s['hand'] and a['roles'][k]=='weapon'
        and s['cards'][k]==cid and s.get('weaponWear',0)>0 and cid not in a['used454'] and not s['mark'] and open_window(s))

def requirement(s):
 if base.kind(s)=='marsh_leaper':return 'Нужна отмеченная цель или открытое окно после отражённого наскока.'
 return 'Нужна отмеченная цель или опора, полученная сыгранной защитой на гати.'

def description(s,cid,text):
 if cid!=CONTRACT['card']:return text
 return text.replace('Только по отмеченной цели.',requirement(s),1)

def tell(s,text):
 if open_window(s):return text+' Открылось окно для точного выпада копьём; сам приём всё ещё должен быть в руке.'
 return text

def details(s):
 return {'catalogVersion':'514-earned-reach-v1','earnedReachWindow':bool(open_window(s))}
