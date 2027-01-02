"""Closed version-pinned 6×3 training using existing 389 resolution.
No inventory or campaign mutations. Native adapter remains unchanged.
"""
from copy import deepcopy
from . import cards389 as e, cards454_rules as rules454, cards468_rules as tempo, cards500_rules as prototype, cards530_rules as finite
from .cards392_enemies import args
VERSION='439-training-6x3-v1:'+e.VERSION.split(':')[-1]
HAND702='702-retained-5x3-v1'
HAND_KEY='handRules702'

def retained(s):return s.get('six439',{}).get(HAND_KEY)==HAND702
def hand_limit(s):return 5 if retained(s) else 6
# Ordered physical multiset: Python engine's existing verified effects.
BUILDS={
 'balanced': ('knock oak club','ward parry rip','aim counter breath439','band'),
 'attack': ('cut chop nick','parry duck','aim rush breath439','band'),
 'guard': ('oak knock','ward rip parry sidestep','counter aim breath439','band'),
 'survival': ('stab thrust aim','duck parry sidestep','counter aim breath439','band'),
}
COUNTS={'balanced':(9,8,4,3),'attack':(13,5,3,3),'guard':(6,10,5,3),'survival':(7,6,6,5)}

def scaled(build,size):
 if build not in BUILDS or size not in (18,24,30):raise e.RuleError('Неизвестный учебный комплект')
 counts=COUNTS[build]; out=[n*size//24 for n in counts]
 for i in sorted(range(4),key=lambda j:(-(counts[j]*size%24),j))[:size-sum(out)]:out[i]+=1
 return out

def start_fixture(build='balanced',enemy='ordinary',seed=1,size=24,retain=False,hp=None,power=None):
 counts=scaled(build,size); codes=[];roles=[]
 for row,num,role in zip(BUILDS[build],counts,('weapon','defense','skill','supply')):
  pool=row.split();codes.extend(pool[j%len(pool)] for j in range(num));roles.extend([role]*num)
 initial=72 if hp is None else hp; capacity=4 if power is None else power
 return e.start((1,0,0),seed,card_codes=codes,max_hp=initial,power=capacity,**args(enemy),six={'retain':retain,'roles':roles,'build':build,'refs':[None]*size})

def init(s,data,seed):
 s['version']=data.get('rule') if data.get('rule') in (rules454.VERSION,*tempo.VERSIONS) else VERSION;s['six439']={**deepcopy(data),'deckSeed':(seed^0x13a41f)&0xffffffff or 1,'kept':None,'slots':3,'redrew':False,'shieldBlock':0,'redraws':0,'maxHand':0,'maxPlays':0,'noAttack':0,'noDefense':0,'noSupply':0,'turns':0}

 if tempo.active(s):tempo.init(s)

def deck_rand(s):
 a=s['six439'];x=a['deckSeed'];x^=(x<<13)&0xffffffff;x^=x>>17;x^=(x<<5)&0xffffffff;a['deckSeed']=x&0xffffffff;return a['deckSeed']/4294967296

def draw(s,n):
 for _ in range(n):
  if len(s['hand'])>=hand_limit(s):break
  if not s['draw']:
   s['draw'],s['discard']=s['discard'],[]
   for i in range(len(s['draw'])-1,0,-1):
    j=int(deck_rand(s)*(i+1));s['draw'][i],s['draw'][j]=s['draw'][j],s['draw'][i]
  if not s['draw']:break
  s['hand'].append(s['draw'].pop())

def deal(s):
 a=s['six439'];s['guard']=False;a['slots']=3;a['redrew']=False;a['shieldBlock']=0
 if rules454.compatible(s):rules454.reset(s)
 if tempo.active(s):tempo.reset(s)
 if a['kept'] is not None:s['hand'].append(a['kept']);a['kept']=None
 draw(s,hand_limit(s)-len(s['hand']));a['turns']+=1;a['maxHand']=max(a['maxHand'],len(s['hand']))
 cs=[s['cards'][k] for k in s['hand']]
 if rules454.compatible(s):
  cs=[s['cards'][k] for k in s['hand'] if e.legal(s,k)]
  a['noAttack']+=int(not any(c in ATTACK or c in rules454.DAMAGE for c in cs));a['noDefense']+=int(not any(e.BLOCK.get(c) for c in cs));a['noSupply']+=int(not any(c in ('band','tonic440') for c in cs));return
 a['noAttack']+=int(not any(c in ATTACK for c in cs));a['noDefense']+=int(not any(e.BLOCK.get(c) for c in cs));a['noSupply']+=int(not any(c in ('band','tonic440') for c in cs))

ATTACK=set('cut chop nick club knock oak stab thrust rip counter rush finish jab blood hex frost spark spell_force'.split())

def legal_slot(s,k):return type(k) is int and s['six439']['slots']>0

def legal(s,k,target=None):return e.legal(s,k,target)

def on_play(s,cid):
 a=s['six439'];a['slots']-=1;a['maxPlays']=max(a['maxPlays'],3-a['slots'])
 if cid=='breath439':s['power']=min(4,s['power']+1)

def after_play(s,k,cid,block):
 a=s['six439'];s['power']=min(s['power'],4)
 if type(k) is int and a['roles'][k]=='shield':a['shieldBlock']+=block

def after_enemy(s,absorb):
 a=s['six439']
 if a.get('shieldWear',0)>0 and a['shieldBlock'] and absorb>0:
  a['shieldWear']=max(0,a['shieldWear']-(prototype.shield_wear(s,1) if tempo.uses_prototype(s) else 1))
  if a['shieldWear']==0:
   for k,role in enumerate(a['roles']):
    if role=='shield':s['cards'][k]='duck'
 if finite.active(s):finite.retag_broken(s)

def play(s,index,target=None):return e.play(s,index,target)

def redraw(s,index):
 a=s['six439']
 if retained(s) or s['result'] or type(index) is not int or index not in s['hand'] or not a['slots'] or not s['power'] or a['redrew'] or not s['draw']:raise e.RuleError('Смена хвата недоступна')
 if finite.active(s):finite.spend(s,'redraw')
 s['hand'].remove(index);s['discard'].append(index);s['power']-=1;a['redrew']=True;a['redraws']+=1;on_play(s,'redraw');draw(s,1)
 return {'card':'redraw'}

def end(s,keep=None):
 a=s['six439']
 if keep is not None:
  if retained(s) or s['result'] or not a['retain'] or s['turn']>=30 or type(keep) is not int or keep not in s['hand']:raise e.RuleError('Сохранить карту нельзя')
  block=tempo.effective_block(s,s['block']) if tempo.active(s) else s['block']
  if e.incoming(s)-block>=s['hp']: # still resolve; keep remains in hand on terminal loss
   keep=None
  else:s['hand'].remove(keep);a['kept']=keep
 r=e.end(s)
 if a['kept'] is not None: # terminal after modifiers: retained card not lost
  s['hand'].append(a['kept']);a['kept']=None
 return r

def retreat(s):
 if s['result']:raise e.RuleError('Бой завершён')
 s['result']='retreat';return {}

def incoming(s):return e.incoming(s)

def details(s):
 a=s['six439'];kit=deepcopy(s.get('heroKit'))
 if kit and isinstance(s.get('sources'),dict):
  for slot,condition in (('weapon',s.get('weaponWear',0)),('shield',a.get('shieldWear',0))):
   row=s['sources'].get(slot) or {}
   if kit.get(slot):kit[slot]['condition']=min(kit[slot].get('condition') or 0,100*condition//max(1,row.get('maxDurability') or 1))
 more={'catalogVersion':'454-character-v1','targets':[{k:v for k,v in row.items() if k!='mark'} for row in s.get('targets',[])],'family':a.get('family454')} if rules454.compatible(s) else {}
 if tempo.active(s):more.update(tempo.details(s))
 return {**more,**({'rulesVersion':HAND702,'drawCount':len(s['draw']),'discardCount':len(s['discard']),'spentCount':len(s['used'])} if retained(s) else {}),'trainingRules':'5x3' if retained(s) else '6x3','slotsRemaining':a['slots'],'handLimit':hand_limit(s),'playLimit':3,'keepOne':a['retain'] and not retained(s),'canRedraw':bool(not retained(s) and not s['result'] and a['slots'] and s['power'] and not a['redrew'] and s['draw'] and (not finite.active(s) or finite.can_pay(s,'redraw'))),'deckSize':len(s['cards']),'shieldCondition':a.get('shieldWear'),'hero':s.get('hero'),'heroKit186':kit,'sparks':s.get('sparksAtStart'), 'deckSources':[{'code':code,'name':e.C[code][0],'source':role,'count':sum(c==code and r==role for c,r in zip(s['cards'],a['roles']))} for code,role in sorted(set(zip(s['cards'],a['roles'])))]}

def projection(s):return e.projection(s)

def validate(s):
 a=s['six439'];assert (s['version']==VERSION or rules454.compatible(s)) and 0<=a['slots']<=3 and len(s['hand'])<=hand_limit(s) and (HAND_KEY not in a or (retained(s) and not a['retain'] and not a['redraws'])) and not s['guard'] and len(s['cards'])==len(a['roles'])==len(a['refs']) and a['kept'] is None
 if finite.active(s):finite.validate(s)
