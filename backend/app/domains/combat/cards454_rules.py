"""Version-pinned, explicit COMBAT-007 subset. No dynamic gate strings."""
import hashlib,json
from . import traits489_rules as memory489
# id: name, effort, damage, block, gate, once per turn, weak, mark, effort back
RULES={
 'c454_001':('Короткий тычок',1,6,0,'always',False,0,0,0),
 'c454_002':('Разгон сучком',2,14,0,'always',False,0,0,0),
 'c454_003':('Сбить кисть',1,4,0,'heavy',True,2,0,0),
 'c454_021':('Хват у обуха',1,7,0,'always',False,0,0,0),
 'c454_022':('Наискось',2,15,0,'always',False,0,0,0),
 'c454_026':('Подрубить стойку',1,6,0,'heavy',True,2,0,0),
 'c454_031':('Короткое древко',1,5,0,'always',False,0,0,0),
 'c454_038':('Наконечник в щель',2,17,0,'marked',True,0,0,0),
 'c454_053':('Встреча тяжести',2,0,15,'heavy',True,0,0,0),
 'c454_081':('Выйти из-под удара',1,0,7,'always',False,0,0,0),
 'c454_101':('Перехватить дыхание',0,0,0,'power_room',True,0,0,1),
 'c454_103':('Нащупать слабое место',1,0,0,'always',False,0,1,0),
 # memory contract 457: only actual admitted UUID; flag and proof checked by separate module.
 'memory457_stone':('Камень под пятой',1,0,10,'memory',False,0,0,0),
}
VERSION='454-character-v1:'+hashlib.sha256(json.dumps(RULES,ensure_ascii=False,sort_keys=True).encode()).hexdigest()[:16]

def description(r):
 _,_,d,b,g,once,w,m,p=r
 terms=[]
 if d:terms.append(f'{d} урона')
 if b:terms.append(f'{b} защиты до ответа врага')
 if w:terms.append(f'Следующий прямой удар цели слабее на {w}')
 if m:terms.append(f'Метка +{m} (до 3, до конца хода)')
 if p:terms.append(f'Усилие +{p} (до потолка 4)')
 gate={'heavy':'Только при тяжёлом замахе врага','marked':'Только по отмеченной цели','power_room':'Только если усилие ниже 4','memory':'Один раз за бой на подтверждённой Каменной меже'}
 if g in gate:terms.append(gate[g])
 if once:terms.append('Один раз за ход для всех копий этого приёма')
 return '. '.join(terms)+'.'

C={k:[r[0],r[1],description(r)] for k,r in RULES.items()}
DAMAGE={k:r[2] for k,r in RULES.items() if r[2]}
DAMAGE.update(memory489.DAMAGE)
BLOCK={k:r[3] for k,r in RULES.items() if r[3]}
HEAVY={'c454_002','c454_022','c454_038'}

def active(s):return s.get('version')==VERSION and bool(s.get('six439'))

def compatible(s):
 from .cards468_rules import active as successor
 return active(s) or successor(s)

def target(s,target=None):
 rows=s.get('targets')
 if not rows:return None
 return next((r for r in rows if r['hp']>0 and (target is None or r['id']==target)),None)

def gate(s,k,cid,target_id=None):
 if cid in memory489.RULES:return compatible(s) and memory489.legal(s,k,cid)
 if cid not in RULES:
  full=compatible(s) and cid in ('band','tonic440') and s['hp']>=s['maxHp']
  return not full or bool(s['six439'].get('road454') and cid=='band' and s['six439'].get('healAllowed456'))
 if not compatible(s):return False
 row=target(s,target_id)
 if s.get('targets') and row is None:return False
 _,_,_,_,g,once,_,_,_=RULES[cid]
 if once and cid in s['six439']['used454']:return False
 if g=='heavy':return s['intent']=='heavy'
 if g=='marked':
  if (row['mark'] if row else s['mark'])>0:return True
  from . import cards514_rules as reach
  return reach.earned(s,k,cid,target_id)
 if g=='power_room':return s['power']<4
 if g=='memory':
  from . import traits457
  return traits457.legal(s,k)
 return g=='always'

def reset(s):
 a=s['six439'];a['used454']=[];a['weak454']={}

def applied(s,k,cid,row):
 r=RULES.get(cid)
 if not r:return
 _,_,_,_,_,once,w,m,p=r
 a=s['six439']
 if once:a['used454'].append(cid)
 if w:
  key=row['id'] if row else 'single';a['weak454'][key]=min(4,a['weak454'].get(key,0)+w)
 if m:
  if row:row['mark']=min(3,row['mark']+m)
  else:s['mark']=min(3,s['mark']+m)
 if p:s['power']=min(4,s['power']+p)
 if cid=='memory457_stone':
  from . import traits457
  traits457.consume(s,k)

def incoming(s,base):
 a=s['six439'];recoil=s['recoil'];direct=base-recoil
 if s.get('targets'):
  return recoil+sum(max(0,direct-a['weak454'].get(r['id'],0)) for r in s['targets'] if r['hp']>0)
 return recoil+max(0,direct-a['weak454'].get('single',0))
